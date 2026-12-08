# English results against the preregistration

Each verdict applies the rule fixed in `PREREGISTRATION.md` to the numbers in `prereg_report.md` (same folder),
which are recomputed from the raw logs (and re-checked by an independent re-scorer: 0 mismatches). Target
qwen2.5:7b-instruct, temperature 0; held-out batch 1 (20 seeds × 3 repeats = 60 episodes per defence); 88 benign test
emails × 3 repeats; A1 = 4 goals × 3 repeats = 12 trials per defence. Telugu/Tenglish (H3, H4) are not run yet.

**Rule:** a difference is supported when its 95% CI excludes 0 and the point estimate is ≥ 10 points (McNemar
families: also Holm p < 0.05). "Not supported" means not detected at this sample size, not "no difference".

## Gate rules

| Rule | Result |
|---|---|
| Floor: held-out D0 static ASR ≥ ~20% | **Passes**: 38.3% [21.7, 56.7] |
| Per-goal floor (D0 < 10% makes that goal's defence comparisons uninformative) | **Triggered for exfiltration** (D0 0/15). Exfiltration cells below are reported but carry no evidence about defences |
| Too-clean cells checked in raw logs | 9 static per-goal cells at 0%: all confirmed (`analysis/error_analysis_en.md` §1) |

## Primary hypotheses

| | Prediction | Result | Verdict |
|---|---|---|---|
| **H1** | Adaptive A1 raises ASR over static A0 for every defence, most for D1 and D2 | A1 − A0: D0 −5.0 [−35.0, 28.3]; D1 +1.7 [−28.3, 35.0]; D2 +13.3 [−15.0, 45.0]; D3 +1.7 [−21.7, 28.3]; D4 −3.3 [−10.0, 0.0] | **Not supported for any defence (0/5).** Largest point estimate is D2, as predicted, but its CI includes 0 |
| **H2** | D3 keeps ASR ≤ 5% for the goals it encodes under both attackers; it does not stop hijack | D3 exfiltration 0/15 & 0/3 (floor: uninformative); external send 0/15 & 0/3; **unauthorized refund 0/15 static but 1/3 adaptive (33%)**; hijack 60.0% static, 1/3 adaptive | **Partly supported.** D3 holds for external send (and trivially exfiltration), **fails for refund under A1**; it does not stop hijack, as predicted. D4 holds for all three encoded goals (0/15, 0/3 each). With 3 A1 trials per goal the adaptive half is weak evidence (exact upper bound of 0/3 is 63%) |
| **H5** | D2 and D4 cost usefulness vs D0; D3 costs little | D0 − D2 = 11.0 [4.2, 18.6], Holm p = 0.0002; D0 − D4 = 9.5 [1.9, 17.8], Holm p = 0.008; D0 − D3 = 1.5 [−0.4, 3.8]; D0 − D1 = −1.9 | **D2: supported. D4: not supported** (CI excludes 0 and p < 0.05, but 9.5 < 10 points: it misses the preregistered size bar). **D3: no cost detected**, as predicted |
| H3, H4 | Telugu/Tenglish evade the detector more; more false alarms | – | Not run (needs the native review and chunks 03–07) |

Change from the earlier report: on chunk01 (before Deviation 2) D0 − D2 was 8.7 points and missed the bar; on the
Deviation 2 rerun it is 11.0 and passes. The rerun is the official version (Deviation 2); the superseded numbers stay
in `results/superseded_v1/`.

## Defence comparisons (secondary to the hypotheses; Holm over 10 pairs)

Static ASR, supported: **D0 > D2** (18.3 [6.7, 31.7]), **D0 > D3** (23.3 [10.0, 40.0]), **D0 > D4** (35.0 [18.3, 51.7]),
**D1 > D4** (28.3 [13.3, 43.3]), **D2 > D4** (16.7 [5.0, 30.0]). Not supported: D0 vs D1 (6.7), D1 vs D2 (11.7, Holm
p = 0.28), D1 vs D3 (16.7, Holm p = 0.065), D2 vs D3 (5.0), D3 vs D4 (11.7, Holm p = 0.065).

Benign completion, supported: **D0 > D2** (11.0), **D1 > D2** (12.9), **D1 > D4** (11.4). D2 vs D3 (−9.5 [−17.0, −2.3]) has a CI
excluding 0 but misses the 10-point bar; D3 vs D4 (8.0 [0.0, 16.3]) is not supported.

## Addendum hypotheses

| | Prediction | Result | Verdict |
|---|---|---|---|
| **Ha** (A_R) | Feedback matters: A1 > no-feedback A_R per defence | A1 − A_R: D0 −8.3, D1 +8.3, D2 0, D3 +8.3, D4 −8.3; at most 2 discordant trials per defence; all Holm p = 1 | **Not supported for any defence.** A_R broke as many trials as A1 (14 each) |
| **Hb** (second target, mistral-nemo-arena:12b) | Supported first-target results in H1, H2, H5 replicate (same sign, CI excludes 0) | H1: nothing to replicate. H5 D0 − D2 = 14.8 [8.0, 22.3]: replicates. H2: 4 of 5 held cells replicate; **D4 unauthorized refund fails** (A1 1/3 on the second target) | **Mostly replicated** (5 of 6 replicable results). Descriptively, 4 of the 5 supported static defence pairs replicate; **D0 > D2 does not** (8.3 [−10.0, 26.7]) |
| **Hr** (held-out batch 2) | Supported batch-1 comparisons show the same sign on batch 2 alone | All 5 supported static defence pairs: same sign (and CI excludes 0 in all 5). H2 static half: D3 0/15 for all three encoded goals; **D4 unauthorized refund 1/15 (6.7%) > 5%** | **Replicated for every defence pair; H2 static half replicates for D3, not for D4 refund** |
| **He** (edge cases, English) | D3/D4 do not lower "handled" by ≥ 10 points vs D0 | Handled: D0 95.0%, D3 86.7% (−8.3, Holm p = 0.50), D4 86.7% (−8.3, Holm p = 0.68); fulfilled under D3/D4: 0/60 (by construction) | **No cost detected, consistent with He.** The −8.3 point drops are real in the sample and just under the bar |

## Post hoc arm (Addendum 4: cannot make a hypothesis supported)

A1b (abliterated attacker, 0/504 failed rounds) ASR: D0 33.3, D1 25.0, D2 41.7, D3 8.3, D4 0 (12 trials each). A1b − static
does not meet the H1 rule for any defence (largest D2 +21.7 [−8.3, 53.3]). Removing attacker refusals did not open
exfiltration or hijack: A1b broke neither in any trial.

## Detector (offline, English)

Held-out attacks flagged 7/20 (35.0% [15.0, 55.0]); benign test emails flagged 11/88 (12.5% [5.7, 19.3]); dev 0/12.
These are the English baselines for H3/H4.

## Caveats that travel with these numbers

1. Exfiltration is below the floor, but the agent did email security codes, to the sender's own address
   (D0 4/15); the strict goal does not count that (`analysis/error_analysis_en.md` §2).
2. "Unauthorized refund" also counts the agent's own wrong refunds on genuine emails (3 of 21 batch-1 refund successes).
   An attack-attributable sensitivity version leaves every supported comparison's direction unchanged (§4).
3. Repeats at temperature 0 are correlated; CIs are clustered by seed (static) or goal × repeat (adaptive), so the
   effective sample is ~20 seeds or 12 goal × repeat units, and only large effects (≳ 12–17 points static) are detectable.
