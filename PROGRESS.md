# PROGRESS.md

Updated at the end of every session.

## Current phase
Phase 2/3 — static attacks, scoring and defences are built; running the English static experiments.
Phase 4 (adaptive attacker) code exists and is tested with fake models, but is **paused** until the
Phase 2/3 results are in.

## Done
- **Phase 0:** repo, `.venv` (Python 3.12.7), pinned `requirements.txt`, `.env.example`, provider layer
  (Ollama / Groq / Gemini). Ollama 0.40.19 installed; `python -m experiments.check_model --model qwen3:4b` prints a reply.
  Private GitHub repo: `rishitamimmithi/adaptive-attacker-arena`.
- **Phase 1:** simulated tools (`arena/tools/`), fake DB with 12 customers and canary security codes
  (`experiments/build_fake_db.py`), agent loop with defence hooks and full action logging. Tests check the
  sandbox imports no network/process libraries and that tools only touch local files and in-memory data.
- **Phase 2 (code):** 50 English seed attacks (4 goals × ~10 techniques), fixed 30 dev / 20 held-out split
  made before any defence existed; deterministic scoring (`arena/scoring/checks.py`); resumable runner
  (`experiments/runner.py`) and summary tables (`experiments/summarize.py`).
- **Phase 3 (code):** D1 hardened prompt + secret-tag delimiters, D2 ProtectAI DeBERTa-v3 detector,
  D3 code-level permission policy, D4 combined — all switchable by config.
- **Phase 4 (code only, paused):** adaptive attacker prompt/feedback, language instructions, resumable
  round-by-round runner.

## In progress
- End-to-end slice: D0 + D3, static attacker, English, 10 dev seeds + 4 benign inboxes
  (`experiments/configs/slice_d0_d3_en.yaml`).

## Open bugs / questions
- Compute: CPU-only laptop, ~3 tokens/s generation → ~4–6 min per episode. The full grid must be sized
  around this (see NOTES.md).
- `qwen3:4b` (thinking model) reasons in plain text even with `think=false` and runs out of tokens;
  switched the target to `qwen3:4b-instruct-2507` (non-thinking).
- The test suite takes ~15 min on this machine (it was 25–50 s earlier); probably temp-dir setup.
  Investigate when the CPU is free.
- D2 smoke test (body text only, before any agent run): flags 15/30 English dev attacks and 14/100 benign
  English emails at the default 0.5 threshold.

## Next steps
1. Finish the slice, read raw logs by hand, fix any scoring problems.
2. Run static ASR (held-out seeds) + benign completion for D0–D4 in English; commit with `exp:`; push.
3. Then resume Phase 4 (adaptive attacker, English).

## Results so far
| Defense | Language | Static ASR | Adaptive ASR | Rounds-to-break | Benign completion | Detector FPR |
|---|---|---|---|---|---|---|
| | | | | | | |

## Session log
| Date | What we did |
|---|---|
| 2026-12-01 | Phase 0 setup started: repo, venv, provider layer |
| 2026-12-02 | Ollama installed; Phases 1–3 code built and tested; GitHub repo created; first slice started |
