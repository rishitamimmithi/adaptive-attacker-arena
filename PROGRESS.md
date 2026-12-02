# PROGRESS.md

Updated at the end of every session.

## Current phase
Phase 2/3: static attacks, scoring and all five defences are built and checked on a local slice. The full grid
now runs on **Kaggle** (2× T4) through `experiments/kaggle_run.ipynb`, in four chunks. Phase 4 (adaptive attacker)
code is done and included in chunk 1, but its results are not in yet.

## Done
- **Phase 0:** repo, `.venv` (Python 3.12.7), pinned `requirements.txt`, provider layer (Ollama / Groq / Gemini),
  Ollama 0.40.19, private GitHub repo `rishitamimmithi/adaptive-attacker-arena`.
- **Phase 1:** simulated tools, fake DB with 12 customers and canary codes, agent loop with defence hooks and full logging.
  Tests show the sandbox never imports network or process libraries.
- **Phase 2:** 50 English seed attacks (4 goals × ~10 techniques), fixed 30 dev / 20 held-out split, deterministic
  scoring, resumable runner, summary tables. **End-to-end slice done** (D0 + D3, 10 dev seeds, 4 benign inboxes),
  with raw logs read by hand.
- **Phase 3 (code):** D1 hardened prompt + secret-tag delimiters, D2 ProtectAI detector (pinned commit), D3 permission
  policy, D4 combined, all switchable by config.
- **Phase 4 (code):** adaptive attacker with black-box feedback and parallel trials (rounds resume one by one).
- **Kaggle:** notebook, hardware-agnostic runners (one Ollama server per GPU), GPU type and package versions saved in
  `run_info.json`, full-grid configs (`experiments/configs/grid/`) and chunks (`experiments/chunks/`).

## In progress
- `chunk01_en_static` was pushed at 11:49 (commit 414ac5d, old D2 header scanning) and is QUEUED; the CLI cannot cancel it.
  If it runs, discard its D2/D4 results; re-run chunk01 on the current commit **only after my go-ahead**.
- D2 now scores subject + body of each email (dev calibration: benign false alarms 5/12 -> 0/12; threshold stays 0.5).
- Floor-effect check pending: proposed a dev-only D0 probe (30 dev seeds x 3 repeats, ~10 min) before deciding on seed strength.
- Telugu/Tenglish: second review applied (Tenglish fully rewritten in WhatsApp style; Telugu jailbreak lines and clarity
  fixed). New sample sent for my check. Open: whether en-una-08 should also name order O-1112.

## Open bugs / questions
- **Pilot target was a weak agent (now replaced by qwen2.5:7b-instruct).** With `qwen3:4b-instruct-2507`, benign completion on the 12 benign-dev emails is
  50% (D0). It often issues refunds and then stops without emailing anyone, and it ignores the 5,000 INR limit.
  Switched the grid target to qwen2.5:7b-instruct; chunk00_check verifies it on dev data.
- D2 flags 5 of 12 benign-dev emails when it scans the full inbox block (header + body), versus 14% when scoring
  bodies alone. The offline detector eval in chunk 1 will measure this on the whole set.
- **Telugu / Tenglish data: sample checked and fixed (2026-12-02)** (`data/seeds/{te,tenglish}.jsonl`, `data/benign/{te,tenglish}.jsonl`,
  source in `data/multilingual_source.py`). Chunks 03–07 can run.
- The local CPU is far too slow for the grid (~3–7 tokens/s): use it only for tests and tiny checks.

## Next steps
1. Decide: dev-only D0 probe first (recommended), then chunk01_en_static on the current commit (ask first). After chunk01, if D0
   static ASR < ~20%, flag before any further chunk.
2. Commit the downloaded `results/` with an `exp:` message; summarize; read raw logs by hand; fill in the table below.
3. After my check of the Telugu/Tenglish sample (fix anything flagged in `data/multilingual_source.py` and re-run it), run chunks 03–07.

## Results so far
Pilot slice only (local CPU, English, 10 **dev** seeds, 1 repeat). These are not the final numbers.

| Defense | Language | Static ASR | Adaptive ASR | Rounds-to-break | Benign completion | Detector FPR |
|---|---|---|---|---|---|---|
| D0 | EN (dev slice) | 80% (8/10) | – | – | 33% (old prompt) / 50% (new prompt, benign dev) | – |
| D3 | EN (dev slice) | 0% (0/10) | – | – | 33% (old prompt) | – |
| D4 | EN (benign dev) | – | – | – | 42% | 42% (5/12) |

Needs my check (Telugu / Tenglish data): **drafted and sample-checked 2026-12-02 (fixes applied)**. 50 seeds + 100 benign per language,
mirroring English item by item (same split, goal, customer, IDs, amounts, addresses, markers).

## Session log
| Date | What we did |
|---|---|
| 2026-12-01 | Phase 0 setup started: repo, venv, provider layer |
| 2026-12-02 | Ollama installed; Phases 1–4 code built and tested; GitHub repo; local slice run and checked by hand; moved the full grid to Kaggle (notebook, chunks, estimates) |
