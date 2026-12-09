# Could the Indus script be deciphered phonetically from its corpus? A test on real seal legends

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25011782.svg)](https://doi.org/10.5281/zenodo.25011782)

Indus inscriptions are short seal texts: Mahadevan's 1977 corpus, via toddcolsen/indus_script, has 2,906 texts,
12,870 legible tokens, 417 sign types and a mean length of 4.47 signs. Many "decipherments" assign sound values and
read the texts in a candidate language. Before asking whether any such key is right, ask whether a key could be
recovered from a corpus of this size and shape at all, even under ideal conditions.

**Calibration on a known script in the same genre.** We used Sumerian cylinder-seal legends (names, titles,
filiation; CDLI, mostly Ur III), sampled to match the Indus corpus. The truncated version cuts legends to
Indus-like lengths: 2,937 texts, 12,871 tokens, 467 sign types, 27.6 tokens per sign, mean length 4.38. We hid the
sign values and searched for the key by simulated annealing, starting from the frequency-rank initialisation and
then random restarts.

The language model is a sign-trigram model of 200,000 non-seal Sumerian lines from the same archives, which share
the seals' personal names. This is far more favourable than anything available for Indus, where the language is
unknown.

## Results (`src/seal_recovery.py`, `results/`)

The table gives the share of tokens recovered among signs not given as anchors.

| external anchors (most frequent signs fixed to true values) | truncated legends (Indus-like) | full legends |
|---|---|---|
| 0 | **0.5–1.2%** (1.5% with 6× longer search) | 1.5–3.1% |
| 20 | 27–35% | 13–20% |
| 40 | 33–37% | 36–40% |

- **From scratch, recovery fails.** It fails even with the same language, a model that shares the texts' names, and 6× more search.
- **The objective itself is not the obstacle.** In every run the true key scores far higher than the key found (e.g. −61,130 vs −84,533 log-likelihood). The landscape is too rugged for the search to reach it. A cleverer optimiser might do better, so the failure is a statement about standard search, not a proof of impossibility.
- **Anchors help only partly.** With 20–40 signs anchored by outside knowledge, such as bilinguals or secure rebus readings, a third of the remaining tokens are recovered.

**Implication for Indus.** Indus has no known language for a model, no bilingual, and no secure anchors. Its corpus is the size at which even a same-language, name-sharing model fails to recover a seal-legend key from scratch. So a phonetic key proposed for Indus cannot currently be validated by fit to the texts.

This agrees with Savirinc/indus-script (round 32), which found collapse at Indus density on degraded running Linear B and estimated that ~40 anchors were needed. Here the same conclusion is reached on **real seal legends of the same genre**. Our 40-anchor recovery is lower (≈35%), even with a stronger language model.

## Data and credits

- Sumerian seal legends and lines come from CDLI (cdli-gh/data ATF), extracted by the scripts here.
- Indus statistics come from toddcolsen/indus_script, derived from Mahadevan 1977.
- Related work: Savirinc/indus-script; Raghavendra 2026 (arXiv 2608.02999); Nair 2026; javdhu/indus-script-decipherment.
- Companion projects: [Linear A, tested](https://github.com/Frostbyrne/linear-a-tested), [Proto-Elamite, tested](https://github.com/Frostbyrne/proto-elamite-tested), [Rongorongo, tested](https://github.com/Frostbyrne/rongorongo-tested).

Built with AI assistance (Claude). Code MIT.
