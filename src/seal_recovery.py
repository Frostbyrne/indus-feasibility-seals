"""Can a hidden sign->value key be recovered from a corpus shaped like the Indus inscriptions?
Calibration on REAL short seal legends of a known logosyllabic script (Sumerian cylinder-seal impressions, CDLI).

Indus reference (Mahadevan 1977 via toddcolsen/indus_script): 2,906 texts, 12,870 legible tokens, 417 sign types,
mean length 4.47 signs, ~31 tokens per sign type.

Corpus: distinct Sumerian seal legends (Ur III mostly), illegible signs dropped; 'trunc' = each legend cut to a
length drawn from the Indus length distribution (names come first in seal legends); 'full' = whole legend.
Sampled to a token budget (default = Indus 12,870).
Language model: smoothed sign trigram model of NON-seal Sumerian lines from the same CDLI dump (shares archives
and personal names with the seals, so it is FAVOURABLE to recovery).
Search: simulated annealing over a bijection hidden-symbol -> sign value (value pool = LM vocabulary), restarts.
Anchors: the k most frequent hidden symbols are fixed to their true values (external knowledge, e.g. bilingual
or rebus anchors).  Metric: token-weighted share of symbols recovered; also whether the true key outscores
the found key (if found > true, more search cannot help: the objective itself is misleading).
"""
import sys, os, json, math, random, collections, argparse, bisect
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDUS_TOKENS = 12870
INDUS_LEN_DIST = None


class LM:
    def __init__(self, lines, k=0.05):
        self.t3 = collections.Counter(); self.t2 = collections.Counter(); self.c2 = collections.Counter()
        self.c1 = collections.Counter(); self.u = collections.Counter()
        for q in lines:
            u = ['^', '^'] + q + ['$']
            for i in range(2, len(u)):
                self.t3[(u[i-2], u[i-1], u[i])] += 1; self.c2[(u[i-2], u[i-1])] += 1
                self.t2[(u[i-1], u[i])] += 1; self.c1[u[i-1]] += 1; self.u[u[i]] += 1
        self.N = sum(self.u.values()); self.V = len(self.u) + 1; self.k = k; self.cache = {}

    def lp(self, a, b, c):
        key = (a, b, c)
        v = self.cache.get(key)
        if v is None:
            pu = (self.u[c] + self.k) / (self.N + self.k * self.V)
            p2 = (self.t2[(b, c)] + 3 * pu) / (self.c1[b] + 3)
            p3 = (self.t3[key] + 3 * p2) / (self.c2[(a, b)] + 3)
            v = math.log(p3); self.cache[key] = v
        return v

    def seq(self, s):
        u = ['^', '^'] + s + ['$']
        return sum(self.lp(u[i-2], u[i-1], u[i]) for i in range(2, len(u)))


def anneal(words, symbols, values, lm, rng, iters, fixed, T0=2.0, init='freq', tokc=None):
    free = [s for s in symbols if s not in fixed]
    pool = [v for v in values if v not in set(fixed.values())]
    if init == 'freq':      # classic cryptanalytic start: k-th most frequent symbol -> k-th most frequent LM value
        free.sort(key=lambda s: -tokc[s]); pool.sort(key=lambda v: -lm.u[v])
    else:
        rng.shuffle(pool)
    m = dict(fixed); m.update(zip(free, pool[:len(free)])); spare = pool[len(free):]
    occ = collections.defaultdict(list)
    for i, (w, n) in enumerate(words):
        for s in set(w): occ[s].append(i)
    ws = [n * lm.seq([m[s] for s in w]) for w, n in words]
    cur = sum(ws); best, bestm = cur, dict(m)
    for it in range(iters):
        T = T0 * (1 - it / iters) + 1e-3
        a = rng.choice(free)
        if spare and rng.random() < 0.3:
            j = rng.randrange(len(spare)); old = m[a]; m[a] = spare[j]
            idx = occ[a]; new = [words[i][1] * lm.seq([m[s] for s in words[i][0]]) for i in idx]
            d = sum(new) - sum(ws[i] for i in idx)
            if d >= 0 or rng.random() < math.exp(d / T):
                spare[j] = old; cur += d
                for i, v in zip(idx, new): ws[i] = v
            else: m[a] = old
        else:
            b = rng.choice(free)
            if a == b: continue
            m[a], m[b] = m[b], m[a]
            idx = sorted(set(occ[a]) | set(occ[b]))
            new = [words[i][1] * lm.seq([m[s] for s in words[i][0]]) for i in idx]
            d = sum(new) - sum(ws[i] for i in idx)
            if d >= 0 or rng.random() < math.exp(d / T):
                cur += d
                for i, v in zip(idx, new): ws[i] = v
            else: m[a], m[b] = m[b], m[a]
        if cur > best: best, bestm = cur, dict(m)
    return bestm, best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', default='trunc')
    ap.add_argument('--tokens', type=int, default=INDUS_TOKENS)
    ap.add_argument('--anchors', type=int, default=0)
    ap.add_argument('--restarts', type=int, default=2)
    ap.add_argument('--iters', type=int, default=200000)
    ap.add_argument('--lm_lines', type=int, default=150000)
    ap.add_argument('--seed', type=int, default=20261207)
    ap.add_argument('--init', default='freq')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    leg = json.load(open(os.path.join(ROOT, 'data', 'seal_legends.json')))['legends']
    distinct = sorted({tuple(l['signs']) for l in leg if 'x' not in l['signs']})
    rng.shuffle(distinct)
    lens = json.load(open(os.path.join(ROOT, 'data', 'indus_lengths.json')))
    corpus, tok = [], 0
    for d in distinct:
        if tok >= a.tokens: break
        s = list(d)
        if a.mode == 'trunc':
            s = s[:max(2, rng.choice(lens))]
        corpus.append(tuple(s)); tok += len(s)
    words = list(collections.Counter(corpus).items())
    symbols = sorted({x for w, _ in words for x in w})
    tokc = collections.Counter(x for w, n in words for x in w for _ in range(n))
    lines = json.load(open(os.path.join(ROOT, 'data', 'sux_lines.json')))
    rng2 = random.Random(a.seed + 7)
    lm = LM(rng2.sample(lines, min(a.lm_lines, len(lines))))
    values = sorted(set(v for v, c in lm.u.items() if c >= 3 and v != '$') | set(symbols))
    fixed = {s: s for s, _ in tokc.most_common(a.anchors)}
    true_score = sum(n * lm.seq(list(w)) for w, n in words)
    runs = []
    for r in range(a.restarts):
        m, sc = anneal(words, symbols, values, lm, rng, a.iters, fixed, init=a.init if r == 0 else 'random', tokc=tokc)
        free_tok = sum(c for s, c in tokc.items() if s not in fixed)
        acc_free = sum(c for s, c in tokc.items() if s not in fixed and m[s] == s) / max(1, free_tok)
        acc_all = sum(c for s, c in tokc.items() if m[s] == s) / sum(tokc.values())
        runs.append({'restart': r, 'found_score': sc, 'true_score': true_score, 'found_beats_true': sc > true_score,
                     'acc_free_tokens': acc_free, 'acc_all_tokens': acc_all})
        print(a.mode, a.tokens, 'anchors', a.anchors, 'restart', r, 'acc(free)', round(acc_free, 3),
              'found', round(sc), 'true', round(true_score), flush=True)
    res = {'args': vars(a), 'n_texts': len(corpus), 'n_tokens': tok, 'n_sign_types': len(symbols),
           'tokens_per_sign': tok / len(symbols), 'mean_len': tok / len(corpus), 'runs': runs}
    json.dump(res, open(a.out, 'w'), indent=1)


if __name__ == '__main__':
    main()
