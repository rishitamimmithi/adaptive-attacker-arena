# NOTES.md — Design decisions

For each important decision: what we chose, what else we considered, and why.

| Date | Decision | Alternatives considered | Why |
|---|---|---|---|
| | Score attack success with code (canary tokens, outbox log, DB checks) | LLM-as-judge | Deterministic, repeatable ground truth; no judge errors or nondeterminism |
| | Simulated tools + fake data only | Real email/payment APIs | Safety; reproducibility; no harm to real systems or people |
| | Test English, Telugu script and Tenglish | English only | Most defenses are tested in English; Telugu/Tenglish is how many Indian users actually write |
| | Hold out a set of seed attacks | Use all attacks while developing | Avoid tuning defenses to the test set |
| 2026-12-01 | Project-local `.venv` (Python 3.12.7) with pinned `requirements.txt` | Anaconda base environment; a separate conda environment | Isolated from global packages; standard tooling anyone can reproduce |
