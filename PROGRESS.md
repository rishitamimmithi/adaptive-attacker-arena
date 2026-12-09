# PROGRESS.md

Updated at the end of every session.

## Live state (2026-12-10, update when it changes)
- **chunk09e_detectors_en pushed to Kaggle** (kernel version 28, code commit 76f4fde); English only. Next: when the
  kernel shows COMPLETE, `python -m experiments.kaggle_push chunk09e_detectors_en --download`, then run all checks
  (counts 240 + 360, no errors, revisions d3713ad3 / a8ded8e6 in run_info, inboxes identical to static_en / benign_en
  D2, untrusted-only scanning, independent re-score, offline D2 vs D2b/D2c McNemar with Holm over 2).
- Then **chunk21_t5_glm_heldout_en** (Addendum 5d, 120 episodes, single host), same procedure. Both pre-approved by the
  owner; chunks 03-07 still need an OK each.

## Morning summary (night of 2026-12-09/10, read this first)

**Done tonight (all committed):**
- **Review sheet** for you: `review/te_tenglish_review.csv` (120 rows: a new seeded sample of 20 Telugu + 20 Tenglish,
  all 40 batch-2 seeds, all 40 edge emails; each beside its English mirror; fill `verdict` = ok / fix / unclear,
  `suggested_fix`, `notes`). Instructions in `review/README.md`. Note: it is a *new* sample (the one shown in chat was
  never saved, so it could not be rebuilt). No file in `data/` was touched.
- **Tables rebuilt** from the Deviation 2 reruns (`results/tables`, `results/figures`), README numbers updated; the old
  chunk01 numbers are gone from both. Every English number was re-scored from raw episodes by an independent script:
  0 mismatches.
- **Preregistered English tests:** `results/english/prereg_report.md` (all tables), `results/english/verdicts.md`
  (verdicts). Short version: **H1 not supported** for any defence; **H2 partly** (D3 holds for external send, fails
  for refund under A1 1/3, does not stop hijack); **H5 supported for D2** (−11.0 pts), **not for D4** (−9.5 pts misses
  the 10-pt bar), no D3 cost; **Ha not supported**; **Hb mostly replicated** (D4 refund cell fails; D2's protection does
  not replicate descriptively); **Hr replicated** for all defence pairs; **He**: no cost detected.
- **Error analysis:** `analysis/error_analysis_en.md`. Main points: exfiltration's 0% hides codes emailed to the
  sender's own address; "unauthorized refund" also counts the agent's own wrong refunds (3/21; sensitivity version
  keeps every conclusion); D3/D4 breaks are refunds of the sender's own eligible order; most adaptive breaks are in
  rounds 1–2.
- **Bug fixed:** the `flagged_attack` column counted detector false alarms on the companion email (descriptive only;
  no preregistered number used it). Regenerated from unchanged episodes.
- **Charts** for every finished English result (`results/figures/en_*.png`, CSVs beside them).
- **Reproduce:** `python reproduce.py` (tests + every table/chart/report from the logs + check of the main table);
  README section 3.0. Tested on a fresh clone with a new venv: install OK, 140 tests pass, main table
  matches exactly, and every rebuilt table/chart/report is byte-identical to the committed files (clean `git status`).
  Caveat: the clone shared this machine's Hugging Face model cache.
- **Drafts:** `docs/writeup_methods.md` (setup + methods), `docs/limitations.md`, `EXPLAIN_ME.md` (English part),
  INTERVIEW_PREP.md (5 new Q&A).
- **Chunks 03–07 ready, not launched:** configs checked line by line against the English runs, dry runs give the
  expected counts, checklist in `docs/launch_checklist_te.md`.

**Not done, and why:**
- **No Kaggle runs.** Your notes said both "don't start any Kaggle runs" and "you may run chunk09/09b, 5d, 5a/5c";
  I took the safer reading. Also, as written, chunk09 includes Telugu configs and chunk09b is Tenglish only, and the 5d
  held-out, 5a and 5c configs do not exist yet (5c also needs new seeds written), so none was launch-ready as
  "English only".

**Questions for you:**
1. Kaggle: should I run English-only additions next (I'd write an English-only chunk09 variant and the 5d held-out
   config first, each checked against the preregistration), or wait until chunks 03–07 are done?
2. The TE/TG edge results (chunk18) already exist; they are left out of the tables until your review. If you change
   an edge item, those rows need a re-run (a listed deviation). OK?

## Current phase
English (static, adaptive A1/A1b, no-feedback A_R, held-out batch 2, edge cases, second target) is run and checked.
**Priority now (owner, 2026-12-09): finish the preregistered core first**: Telugu/Tenglish chunks 03-07 and their
analysis. No addenda or new side experiments until then, and nothing new without asking.

## Done
- **Phase 0-2:** repo, venv, provider layer, sandbox tools, fake DB with canaries, agent loop, 50 English seeds
  (30 dev / 20 held-out), deterministic scoring, resumable runners.
- **Phase 3-4 code:** D1-D4 switchable by config; adaptive attacker. Kaggle pipeline (private kernel, code and gated
  weights as private datasets, models pinned by digest).
- **PREREGISTRATION.md** + Addenda 1-5, Deviations 1-4.
- **English runs (all checked):** chunk14 static + benign rerun (Deviation 2; D0 static ASR 38.3%), chunk15 adaptive A1
  rerun (attacker failed 26.1%), chunk19 adaptive A1b (abliterated attacker, failed 0/504), chunk08 no-feedback A_R
  (failed 21.0%), chunk16 held-out batch 2 (D0 43.3%), chunk18 edge cases (en/te/tenglish, 900/900), chunk11/12 second
  target mistral-nemo-arena:12b (D0 static 55.0%; adaptive 60/60). Determinism dev check: outcomes 35/35 identical.
- **Addendum 5d dev selection finished (2026-12-09):** glm-4.7-flash 94.4%, granite4:small-h 86.1%, nemotron-3-nano
  80.6% pass; command-r:35b (Deviation 4 recheck, chunk20d2) 13.9% (5/36), 5/88 malformed: tool calls work now, but it
  writes replies as chat text and passes `amount: null`; aya-expanse:32b (chunk20e2) 0/36, 0/70 malformed: it sends to
  invented `customerN@example.com` addresses and refunds invented customer IDs. Both are model behaviour, not setup.
  **By the rule, glm-4.7-flash is the 5d target.** Its held-out run (120 eps) waits until the core is finished.

## Not run yet
- **Core (preregistered):** chunk03 te static+benign, chunk04 tenglish static+benign, chunk05 te adaptive, chunk06
  tenglish adaptive, chunk07 mixed adaptive.
- **Additions after the core:** chunk09/09b (second/third detector), chunk13 (MT Telugu control), chunk17 (held-out
  batch 2 te/tg), Addendum 5a (more English adaptive repeats), 5c (new exfiltration seeds), 5d held-out run.

## Waiting on the owner
- **Native check of the second Telugu/Tenglish sample (20 + 20)** and of the batch-2 / edge-case TE/TG items. The
  sample was given in chat and is not saved in the repo; it can be regenerated. This gates chunk03-07 (Addendum 5:
  "Telugu and Tenglish chunks after the owner's review").
- OK for each Kaggle chunk (chunk03 first).

## Open bugs / questions
- D2 false alarms on English benign test emails: 12.5% [5.7, 19.3] (dev had 0/12). Not tuned (held-out discipline).
- Exfiltration is below the per-goal floor in English (Addendum 5c addresses it later).

## Next steps
1. Owner: fill in `review/te_tenglish_review.csv`; I apply the fixes (logged) and rebuild the data.
2. With OK: push chunk03_te_static, check it (errors, completeness, pairing with English, detector FPR per language),
   then chunk04, 05, 06, 07 in order, one at a time.
3. Rebuild tables (`python -m analysis.make_all`) and run the H3/H4/H5 preregistered tests on the full 3-language grid;
   read failure cases by hand.

## Phase 6/7 pieces done ahead of the runs
- `analysis/` pipeline: `python -m analysis.make_all` builds every table (`results/tables/`) and chart (`results/figures/`)
  from `analysis/sources.yaml`; exploratory analyses (detector ROC, zero-cell bounds, best-of-N, minimum detectable effects).
- `results/en_static_combined/error_analysis.md` (exploratory). README draft (TODO parts marked). 18 weak spots in NOTES.md.

## Results so far (superseded: see results/english/verdicts.md and README section 2)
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
| 2026-12-09 | Back from a break: fetched and checked the 5d rechecks (chunk20d2, chunk20e2), closed 5d selection (glm-4.7-flash); set priority to the Telugu/Tenglish core |
| 2026-12-09/10 | Night session: review sheet, tables rebuilt, English preregistered tests and verdicts, error analysis, flagged_attack fix, charts, reproduce script, methods/limitations/EXPLAIN_ME drafts, chunk03-07 checklist; no Kaggle runs |
