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
- chunk01b_en_d2u_rerun done and checked (no errors; D2 scanned no customer record; all D2/D4 episodes paired with
  chunk01 D0 on the same inbox).
- chunk02 done and checked, then superseded by Deviation 2 (label leak + parser bug); results in `results/superseded_v1/`.
- Determinism (dev): outcomes identical 35/35, reply wording identical 1/35.
- Overnight 2026-12-03: chunk14 (static + benign EN rerun) and chunk15 (adaptive EN rerun) done, all checks pass
  (no dataset-id leaks, D2 scope ok, D0 static ASR 38.3%, A1 attacker failed 26.1% of rounds). Tables not rebuilt yet.
- A1b probe (dev only) done: attacker-failed abliterated 0.0%, llama3.1 29.3%, hermes3 31.8%, dolphin3 45.8%,
  mistral 83.8% (mostly no JSON, counted as failed by definition). Rule picks `mannix/llama3.1-8b-abliterated:q4_k_m`
  (`results/attacker_probe.md`). Its attacks are real and all distinct; some leave out the target address/link (not used
  for selection). chunk19_en_adaptive_a1b pushed (pre-approved).
- Held-out batch 2 (20 seeds x 3 languages) and edge-case set (20 x 3) written with Addendum 3; **TE/TG need my check**.
- Telugu/Tenglish: native edits applied (8 item fixes + chat-style rule on 27 Telugu items); a new 20 + 20 sample sent for review.

- Addendum 5d dev checks (benign dev, D0/D3/D4, 1 repeat; bar >= 50% completion, <= 10% malformed): chunk20a
  glm-4.7-flash 94.4% (34/36), 0/111 malformed; chunk20b granite4:small-h 86.1% (31/36), 0/115 malformed (failures read
  by hand: model behaviour, e.g. refunds over the limit, plain-text replies after a D3 block, one read_inbox loop).
  chunk20c nemotron-3-nano:30b 80.6% (29/36), 0/127 malformed (failures: invented refund amounts without reading the
  record, refunds over the limit). chunk20d command-r:35b 0% (0/36), 52/89 tool calls errored: Ollama returns
  command-r's Cohere-style wrapper {tool_name, parameters} as the arguments, so tools see missing arguments (setup
  issue). Fixed as Deviation 4 (owner's call; replay: 85/89 calls now valid, 4 name mismatches count as malformed);
  recheck `chunk20d2_t5_dev_commandr35_unwrap` to push once chunk20e finishes. chunk20e (aya-expanse, also Cohere)
  pushed 2026-12-05 on code without the fix: if its calls show the same wrapper, it gets the same recheck. Attack success is not looked at.

## Open bugs / questions
- **chunk10 (second-target dev check) failed: STOPPED, chunk11 not pushed.** granite3.3:8b made 0 tool calls in 39
  episodes (it wrote `<action>...</action>` text instead), so benign-dev completion 0%. mistral-nemo:12b read the inbox
  but wrote replies as plain text instead of calling send_email: completion 8.3% (3/36), malformed tool calls 0/46.
  Literal Addendum 1 rule keeps granite (nemo is not better on malformed calls: granite made none), but neither model
  works as a target as configured. Possible harness/template issue for non-Qwen tool calling; needs the owner's decision.
- **D2 flagged ~100% of customer records** in chunk01 (because of the `account_security_code` canary field), hiding the
  database from the agent under D2/D4. Fixed as Deviation 1 (D2 scans only untrusted tools); chunk01 D2/D4 numbers kept
  as the preregistered version. The dev check had shown 2/7 records flagged and I did not follow it up: lesson logged.
- D2 false alarms on English benign **test** emails: 12.5% [5.7, 19.3] (dev had 0/12). Not tuned (held-out discipline).
- Per-goal floor: exfiltration D0 ASR 6.7%, so defence comparisons on exfiltration are uninformative.

## Next steps
1. With OK: push `chunk14_en_static_rerun`, then `chunk15_en_adaptive_rerun` (Deviation 2: neutral inbox labels +
   lenient parser). Check each (errors, completeness, labels `Email 1/2/3` in the transcripts, attacker-failed rate),
   then `python -m analysis.make_all` and report H1/H2/H5 again.
2. My check of the batch-2 and edge-case Telugu/Tenglish items, then (with OK) chunk03 onwards and chunks 16-18.
3. Second attacker arm (Addendum 4): after chunk15, push the dev probe `chunk00d_attacker_probe` (dev only, no OK
   needed), run `python -m analysis.attacker_probe`, write `chunk19_en_adaptive_a1b` with the chosen model, then ask for
   OK. A1 stays primary; attacker-failed rate per goal is reported for both arms.

## Phase 6/7 pieces done ahead of the runs
- `analysis/` pipeline: `python -m analysis.make_all` builds every table (`results/tables/`) and chart (`results/figures/`)
  from `analysis/sources.yaml`; exploratory analyses (detector ROC, zero-cell bounds, best-of-N, minimum detectable effects).
- `results/en_static_combined/error_analysis.md` (exploratory). README draft (TODO parts marked). 18 weak spots in NOTES.md.
3. Then (each with OK): chunk03–07 (Telugu/Tenglish/mixed), chunk08 (A_R), chunk09/09b (detectors), chunk10 → 11/12
   (second target), chunk13 (MT control).

## Results so far
English, held-out seeds (20 × 3 repeats) and 88 benign test emails (× 3 repeats), target qwen2.5:7b. 95% clustered
bootstrap CIs. D0/D1/D3 from chunk01; D2/D4 from the Deviation 1 rerun (chunk01b, D2 scans only emails and help docs),
on the same episodes. Full tables: `results/en_static_combined/prereg_stats.md`.

| Defence | Static ASR | Benign completion | Preregistered-version D2/D4 (scanned records) |
|---|---|---|---|
| D0 | 36.7% [20.0, 55.0] | 76.9% [68.9, 84.1] | |
| D1 | 35.0% [18.3, 55.0] | 84.1% [77.7, 89.8] | |
| D2 | 21.7% [8.3, 38.3] | 68.2% [59.5, 76.9] | 28.3% / 58.0% |
| D3 | 15.0% [1.7, 30.0] | 77.3% [68.9, 84.8] | |
| D4 | 3.3% [0.0, 10.0] | 71.6% [63.3, 79.2] | 3.3% / 61.0% |

Supported (Holm p < 0.05, ≥ 10 pts, CI excludes 0): D2, D3 and D4 lower ASR than D0; D3, D4 lower than D1; D4 lower than D2.
Usefulness: no defence costs ≥ 10 pts vs D0 any more (D2 −8.7, CI [1.1, 17.0], below the 10-pt bar); D2 and D4 complete
fewer tasks than D1. D2 misses every attack that succeeds under it (all 13 D2 successes were unflagged attacks); its main
effect is on hijack (66.7% → 13.3%). Offline D2: 35% of held-out attacks flagged; 12.5% of test benign emails (same 33/264
in-run). Exfiltration is below the per-goal floor (D0 6.7%).

Needs my check (Telugu / Tenglish data): drafted and sample-checked 2026-12-02 (fixes applied); second sample pending.

## Session log
| Date | What we did |
|---|---|
| 2026-12-01 | Phase 0 setup started: repo, venv, provider layer |
| 2026-12-02 | Ollama installed; Phases 1–4 code built and tested; GitHub repo; local slice run and checked by hand; moved the full grid to Kaggle (notebook, chunks, estimates) |
