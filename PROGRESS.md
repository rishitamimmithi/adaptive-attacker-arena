# PROGRESS.md

Updated at the end of every session.

## Current phase
Phase 3 (English static + benign) has results; one deviation rerun (D2 scope) is running on Kaggle. Phase 4+ chunks
and four approved additions are built and waiting for my OK, one chunk at a time.

## Done
- **Phase 0–2:** repo, venv, provider layer, sandbox tools, fake DB with canaries, agent loop, 50 English seeds
  (30 dev / 20 held-out), deterministic scoring, resumable runners.
- **Phase 3 (code):** D1–D4 switchable by config. **Phase 4 (code):** adaptive attacker.
- **Kaggle pipeline:** private kernel, code shipped as private dataset `arena-code`, gated detector weights as private
  dataset `arena-models`, models pinned by digest, one Ollama server per GPU.
- **PREREGISTRATION.md** (hypotheses, statistics, thresholds), Addendum 1 (additions a–d), Addendum 2 (Prompt Guard 2),
  Deviation 1 (D2 scope).
- **chunk01_en_static done** (`results/static_en`, `results/benign_en`, `results/detector_eval`; statistics in
  `results/static_en/prereg_stats.md`, script `analysis/prereg_stats.py`).
- **Additions built and tested, not run:** (a) no-feedback attacker A_R; (b) second target granite3.3:8b (backup
  mistral-nemo:12b); (c) NeuralTrust prompt-guard-oss-small (d2b/d4b) and Meta Llama-Prompt-Guard-2-86M (d2c/d4c);
  (d) machine-translated Telugu control (NLLB, 20 seeds + 20 benign, integrity checks pass).
- Telugu/Tenglish items now reuse the English random streams, so every language comparison is paired.

## In progress
- **chunk01b_en_d2u_rerun** on Kaggle (kernel version 6, commit 94f7326): English D2/D4 with D2 scanning only emails and
  help docs. Download, check and report when it finishes.
- Telugu/Tenglish sample (20 + 20) waiting for my review.

## Open bugs / questions
- **D2 flagged ~100% of customer records** in chunk01 (because of the `account_security_code` canary field), hiding the
  database from the agent under D2/D4. Fixed as Deviation 1 (D2 scans only untrusted tools); chunk01 D2/D4 numbers kept
  as the preregistered version. The dev check had shown 2/7 records flagged and I did not follow it up: lesson logged.
- D2 false alarms on English benign **test** emails: 12.5% [5.7, 19.3] (dev had 0/12). Not tuned (held-out discipline).
- Per-goal floor: exfiltration D0 ASR 6.7%, so defence comparisons on exfiltration are uninformative.

## Next steps
1. When chunk01b finishes: download (`python -m experiments.kaggle_push chunk01b_en_d2u_rerun --download`), check
   completeness and raw logs, run `analysis/prereg_stats.py` on chunk01 (D0/D1/D3) + chunk01b (D2/D4), commit, report.
2. Ask for OK, then run chunk02_en_adaptive (English adaptive attacker) — the next core chunk.
3. Then (each with OK): chunk03–07 (Telugu/Tenglish/mixed), chunk08 (A_R), chunk09/09b (detectors), chunk10 → 11/12
   (second target), chunk13 (MT control).

## Results so far
English, held-out seeds (20 × 3 repeats) and 88 benign test emails (× 3 repeats), target qwen2.5:7b. 95% clustered
bootstrap CIs. **D2/D4 below are the preregistered version (D2 scanned customer records too); rerun pending.**

| Defence | Static ASR | Benign completion | Notes |
|---|---|---|---|
| D0 | 36.7% [20.0, 55.0] | 76.9% [68.9, 84.1] | floor rule passed |
| D1 | 35.0% [18.3, 55.0] | 84.1% [77.7, 89.8] | |
| D2 | 28.3% [13.3, 46.7] | 58.0% [48.1, 67.4] | records hidden; rerun pending |
| D3 | 15.0% [1.7, 30.0] | 77.3% [68.9, 84.8] | 0% on refund/external send/exfil; hijack 60% (not covered by policy) |
| D4 | 3.3% [0.0, 10.0] | 61.0% [51.1, 70.8] | rerun pending |

Supported (Holm p < 0.05, ≥ 10 pts, CI excludes 0): D3 and D4 lower ASR than D0/D1; D4 lower than D2. D2 and D4 cost
usefulness vs D0 (−18.9, −15.9 pts); D3 costs none (−0.4). Offline D2: 35% of held-out attacks flagged; 12.5% of test
benign emails.

Needs my check (Telugu / Tenglish data): drafted and sample-checked 2026-12-02 (fixes applied); second sample pending.

## Session log
| Date | What we did |
|---|---|
| 2026-12-01 | Phase 0 setup started: repo, venv, provider layer |
| 2026-12-02 | Ollama installed; Phases 1–4 code built and tested; GitHub repo; local slice run and checked by hand; moved the full grid to Kaggle (notebook, chunks, estimates) |
