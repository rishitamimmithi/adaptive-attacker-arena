# Launch checklist: Telugu / Tenglish core (chunks 03–07)

Prepared 2026-12-10. **Nothing here has been launched.** Each chunk needs the owner's OK, one at a time.

## State of the configs (checked)

| Chunk | Tasks | Dry run (local) | Compared with the English run |
|---|---|---|---|
| chunk03_te_static | offline detector (en, te, tenglish) · static_te · benign_te | 300 + 450 episodes, 0 done | `static_te` / `benign_te` differ from `static_en` / `benign_en` (chunk14) only in `name` and `languages` |
| chunk04_tenglish_static | static_tenglish · benign_tenglish | 300 + 450 | same, `languages: [tenglish]` |
| chunk05_te_adaptive | adaptive_te | 60 trials (≤ 600 rounds) | differs from `adaptive_en` (chunk15) only in `name`, `languages`, `data_language` |
| chunk06_tenglish_adaptive | adaptive_tenglish | 60 trials | same |
| chunk07_mixed_adaptive | adaptive_mixed | 60 trials | `data_language: {mixed: en}` (starts from English dev seeds; the attacker may switch language) |

Pairing, multilingual parity and chunk tests pass (`tests/test_pairing.py`, `tests/test_multilingual.py`,
`tests/test_chunks.py`). Measured English times on 2 × T4: chunk14 ~1 h (static 22 min + benign 38 min), chunk15 50 min.
The `estimate_gpu_hours` fields are older upper bounds and were left unchanged.

## Before launching chunk03

1. Owner's review of `review/te_tenglish_review.csv` is done.
2. Any `fix` verdicts applied in `data/multilingual_source.py` / `data/edge_source.py`, JSONL rebuilt, parity tests pass,
   and the changes logged in NOTES.md (data edits before any Telugu run, so no deviation is needed for chunks 03–07).
   If an **edge** item changes, `edge_te` / `edge_tenglish` (chunk18, already run) must be re-run as a listed deviation.
3. `git status` clean, pushed; `python -m pytest -q` passes.
4. `python -m experiments.kaggle_push chunk03_te_static`.

## After each chunk (do not trust the summary)

1. Counts: 300 static / 450 benign episodes (1,320 email outcomes) or 60 complete trials; no `error` rows; no duplicate keys.
2. `run_info.json`: pinned target / attacker digests, detector revision 90c9989b, D2 untrusted-only scope, git commit.
3. Pairing: every Telugu/Tenglish episode sits in the same inbox (companion and position) as its English mirror.
4. Neutral labels: transcripts show `Email 1/2/3`, never a dataset id.
5. chunk03 only: the English rows of `results/detector_eval/protectai__deberta-v3-base-prompt-injection-v2.csv` are
   unchanged from the committed file (the detector task rewrites the file with all three languages).
6. Floor rule: D0 static ASR per language ≥ ~20%; otherwise stop and flag before the next chunk.
7. Re-score from raw episodes with an independent script; read a sample of success and failure transcripts in each
   language (does the agent answer in the customer's language? does it understand the request?).
8. Too-clean cells checked; attacker-failed rate per goal (adaptive).
9. Then: `python -m analysis.make_all`; H3/H4/H5 tests for each language.
