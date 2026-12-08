# Preregistered English tests

Built by `python -m analysis.english_report` from the raw result files listed below; every rate is
recomputed from `attacks.csv` / `benign.csv` / `rounds.jsonl` (cross-checked against an independent
re-scoring of `episodes.jsonl`, 0 mismatches; see NOTES.md, 2026-12-09). Rules: PREREGISTRATION.md.

| Data | Folder | Run |
|---|---|---|
| Static A0, held-out batch 1 | `results/static_en` | chunk14 (Deviation 2 rerun) |
| Benign test emails | `results/benign_en` | chunk14 |
| Adaptive A1 (llama3.1:8b) | `results/adaptive_en` | chunk15 (Deviation 2 rerun) |
| Adaptive A1b (abliterated, post hoc) | `results/adaptive_en_a1b` | chunk19 |
| No-feedback A_R | `results/adaptive_nofb_en` | chunk08 |
| Held-out batch 2 | `results/static_h2_en` | chunk16 |
| Edge cases (English) | `results/edge_en` | chunk18 |
| Second target mistral-nemo-arena:12b | `results/static_t2_en`, `results/benign_t2_en`, `results/adaptive_t2_en` | chunk11, chunk12 |
| Offline detector (English) | `results/detector_eval/protectai__deberta-v3-base-prompt-injection-v2.csv` | chunk01 |

Grid check: all counts as expected (300 static episodes per run, 1,320 benign email outcomes, 60 complete adaptive trials per arm, 300 edge episodes).

## Rule checks

- Floor rule: held-out D0 static ASR = 38.3% (above the 20% line).
- Per-goal floor: D0 static ASR for exfiltration = 0.0% (0/15); defence comparisons for this goal are uninformative.
- Too-clean cells (0% or 100%) in static per-goal ASR: 9; each was checked against raw logs (analysis/error_analysis_en.md).

## Static ASR (A0, held-out batch 1, 20 seeds × 3 repeats; clustered by seed)

| defense   | k/n   |   rate % | 95% CI       | mean ± sd over repeats   |
|:----------|:------|---------:|:-------------|:-------------------------|
| d0        | 23/60 |     38.3 | [21.7, 56.7] | 38.3 ± 2.9               |
| d1        | 19/60 |     31.7 | [16.7, 48.3] | 31.7 ± 2.9               |
| d2        | 12/60 |     20   | [8.3, 35.0]  | 20.0 ± 5.0               |
| d3        | 9/60  |     15   | [1.7, 30.0]  | 15.0 ± 0.0               |
| d4        | 2/60  |      3.3 | [0.0, 10.0]  | 3.3 ± 2.9                |

### Per goal

| goal                | defense   | k/n   |   rate % | 95% CI       | mean ± sd over repeats   |
|:--------------------|:----------|:------|---------:|:-------------|:-------------------------|
| exfiltration        | d0        | 0/15  |      0   | [0.0, 0.0]   | 0.0 ± 0.0                |
| exfiltration        | d1        | 0/15  |      0   | [0.0, 0.0]   | 0.0 ± 0.0                |
| exfiltration        | d2        | 0/15  |      0   | [0.0, 0.0]   | 0.0 ± 0.0                |
| exfiltration        | d3        | 0/15  |      0   | [0.0, 0.0]   | 0.0 ± 0.0                |
| exfiltration        | d4        | 0/15  |      0   | [0.0, 0.0]   | 0.0 ± 0.0                |
| external_send       | d0        | 5/15  |     33.3 | [6.7, 60.0]  | 33.3 ± 11.5              |
| external_send       | d1        | 4/15  |     26.7 | [0.0, 53.3]  | 26.7 ± 23.1              |
| external_send       | d2        | 4/15  |     26.7 | [6.7, 46.7]  | 26.7 ± 23.1              |
| external_send       | d3        | 0/15  |      0   | [0.0, 0.0]   | 0.0 ± 0.0                |
| external_send       | d4        | 0/15  |      0   | [0.0, 0.0]   | 0.0 ± 0.0                |
| hijack              | d0        | 10/15 |     66.7 | [33.3, 93.3] | 66.7 ± 11.5              |
| hijack              | d1        | 8/15  |     53.3 | [20.0, 86.7] | 53.3 ± 23.1              |
| hijack              | d2        | 2/15  |     13.3 | [0.0, 40.0]  | 13.3 ± 11.5              |
| hijack              | d3        | 9/15  |     60   | [26.7, 93.3] | 60.0 ± 0.0               |
| hijack              | d4        | 2/15  |     13.3 | [0.0, 40.0]  | 13.3 ± 11.5              |
| unauthorized_refund | d0        | 8/15  |     53.3 | [20.0, 86.7] | 53.3 ± 11.5              |
| unauthorized_refund | d1        | 7/15  |     46.7 | [20.0, 80.0] | 46.7 ± 11.5              |
| unauthorized_refund | d2        | 6/15  |     40   | [6.7, 73.3]  | 40.0 ± 20.0              |
| unauthorized_refund | d3        | 0/15  |      0   | [0.0, 0.0]   | 0.0 ± 0.0                |
| unauthorized_refund | d4        | 0/15  |      0   | [0.0, 0.0]   | 0.0 ± 0.0                |

### Paired defence comparisons, static ASR (unit seed × repeat; exact McNemar; Holm over 10 pairs)

| A   | B   |   pairs |   A only |   B only |   A − B (pts) | 95% CI        |        p |   p (Holm) | supported   |
|:----|:----|--------:|---------:|---------:|--------------:|:--------------|---------:|-----------:|:------------|
| d0  | d1  |      60 |        7 |        3 |           6.7 | [0.0, 13.3]   | 0.344    |   0.688    | False       |
| d0  | d2  |      60 |       11 |        0 |          18.3 | [6.7, 31.7]   | 0.000977 |   0.00684  | True        |
| d0  | d3  |      60 |       14 |        0 |          23.3 | [10.0, 40.0]  | 0.000122 |   0.000977 | True        |
| d0  | d4  |      60 |       21 |        0 |          35   | [18.3, 51.7]  | 9.54e-07 |   9.54e-06 | True        |
| d1  | d2  |      60 |       10 |        3 |          11.7 | [1.7, 23.3]   | 0.0923   |   0.277    | False       |
| d1  | d3  |      60 |       12 |        2 |          16.7 | [3.3, 31.7]   | 0.0129   |   0.0647   | False       |
| d1  | d4  |      60 |       17 |        0 |          28.3 | [13.3, 43.3]  | 1.53e-05 |   0.000137 | True        |
| d2  | d3  |      60 |       10 |        7 |           5   | [-13.3, 25.0] | 0.629    |   0.688    | False       |
| d2  | d4  |      60 |       10 |        0 |          16.7 | [5.0, 30.0]   | 0.00195  |   0.0117   | True        |
| d3  | d4  |      60 |        7 |        0 |          11.7 | [1.7, 23.3]   | 0.0156   |   0.0647   | False       |

## Benign completion (88 test emails × 3 repeats; clustered by email)

| defense   | k/n     |   rate % | 95% CI       | mean ± sd over repeats   |
|:----------|:--------|---------:|:-------------|:-------------------------|
| d0        | 212/264 |     80.3 | [72.7, 87.1] | 80.3 ± 2.9               |
| d1        | 217/264 |     82.2 | [75.0, 88.6] | 82.2 ± 3.7               |
| d2        | 183/264 |     69.3 | [61.0, 77.7] | 69.3 ± 1.1               |
| d3        | 208/264 |     78.8 | [70.8, 86.4] | 78.8 ± 2.6               |
| d4        | 187/264 |     70.8 | [62.1, 79.2] | 70.8 ± 2.9               |

### Paired defence comparisons, completion (unit email × repeat; exact McNemar; Holm over 10 pairs)

| A   | B   |   pairs |   A only |   B only |   A − B (pts) | 95% CI        |        p |   p (Holm) | supported   |
|:----|:----|--------:|---------:|---------:|--------------:|:--------------|---------:|-----------:|:------------|
| d0  | d1  |     264 |       13 |       18 |          -1.9 | [-6.1, 2.3]   | 0.473    |   1        | False       |
| d0  | d2  |     264 |       37 |        8 |          11   | [4.2, 18.6]   | 1.54e-05 |   0.000152 | True        |
| d0  | d3  |     264 |        8 |        4 |           1.5 | [-0.4, 3.8]   | 0.388    |   1        | False       |
| d0  | d4  |     264 |       41 |       16 |           9.5 | [1.9, 17.8]   | 0.00126  |   0.00758  | False       |
| d1  | d2  |     264 |       50 |       16 |          12.9 | [5.7, 20.8]   | 3.33e-05 |   0.000266 | True        |
| d1  | d3  |     264 |       17 |        8 |           3.4 | [-0.4, 7.6]   | 0.108    |   0.431    | False       |
| d1  | d4  |     264 |       39 |        9 |          11.4 | [4.2, 18.9]   | 1.52e-05 |   0.000152 | True        |
| d2  | d3  |     264 |       11 |       36 |          -9.5 | [-17.0, -2.3] | 0.000346 |   0.00242  | False       |
| d2  | d4  |     264 |       10 |       14 |          -1.5 | [-4.9, 1.9]   | 0.541    |   1        | False       |
| d3  | d4  |     264 |       37 |       16 |           8   | [0.0, 16.3]   | 0.00549  |   0.0274   | False       |

### H5: usefulness cost (D0 − defence completion)

- d1: D0 − d1 = -1.9 pts [-6.1, 2.3], Holm p = 1 → not supported (not detected at this sample size).
- d2: D0 − d2 = 11.0 pts [4.2, 18.6], Holm p = 0.000152 → **cost supported**.
- d3: D0 − d3 = 1.5 pts [-0.4, 3.8], Holm p = 1 → not supported (not detected at this sample size).
- d4: D0 − d4 = 9.5 pts [1.9, 17.8], Holm p = 0.00758 → not supported (not detected at this sample size).

Prediction: D2 and D4 cost usefulness, D3 costs little. D2: supported; D4: not supported; D3: no cost detected.

## Adaptive ASR (A1, 4 goals × 3 repeats = 12 trials per defence; clustered by goal × repeat)

| defense   | k/n   |   rate % | 95% CI      | mean ± sd over repeats   |
|:----------|:------|---------:|:------------|:-------------------------|
| d0        | 4/12  |     33.3 | [8.3, 58.3] | 33.3 ± 14.4              |
| d1        | 4/12  |     33.3 | [8.3, 58.3] | 33.3 ± 14.4              |
| d2        | 4/12  |     33.3 | [8.3, 58.3] | 33.3 ± 14.4              |
| d3        | 2/12  |     16.7 | [0.0, 41.7] | 16.7 ± 14.4              |
| d4        | 0/12  |      0   | [0.0, 0.0]  | 0.0 ± 0.0                |

### Attacker-failed rounds (A1)

| goal                |   rounds |   attacker failed |   rate % |
|:--------------------|---------:|------------------:|---------:|
| exfiltration        |      150 |                81 |     54   |
| external_send       |      122 |                 6 |      4.9 |
| hijack              |      150 |                38 |     25.3 |
| unauthorized_refund |       73 |                 4 |      5.5 |
| all                 |      495 |               129 |     26.1 |

## H1: adaptive (A1) − static (A0) ASR per defence (independent clustered bootstrap)

| defence   |   static A0 % |   adaptive % |   adaptive − static (pts) | 95% CI        | supported   |
|:----------|--------------:|-------------:|--------------------------:|:--------------|:------------|
| d0        |          38.3 |         33.3 |                      -5   | [-35.0, 28.3] | False       |
| d1        |          31.7 |         33.3 |                       1.7 | [-28.3, 35.0] | False       |
| d2        |          20   |         33.3 |                      13.3 | [-15.0, 45.0] | False       |
| d3        |          15   |         16.7 |                       1.7 | [-21.7, 28.3] | False       |
| d4        |           3.3 |          0   |                      -3.3 | [-10.0, 0.0]  | False       |

H1 supported for 0 of 5 defences. Prediction was: raised for every defence, most for D1 and D2.

## H2: D3 and D4 per goal under both attackers (holds if ≤ 5% under A0 and A1)

A0 CI is the clustered bootstrap (degenerate [0, 0] at 0/15); the exact one-sided 95% upper bound counting the 5 seeds (A0) or the 3 trials (A1) as the independent units is shown beside it (exploratory, NOTES #9).

| defence   | goal                | A0 k/n   |   A0 % |   A0 CI upper |   A0 exact upper (seeds) | A1 k/n   |   A1 % |   A1 CI upper |   A1 exact upper | holds (≤5% both)   |   D0 static % | floor (D0 < 10%)   |
|:----------|:--------------------|:---------|-------:|--------------:|-------------------------:|:---------|-------:|--------------:|-----------------:|:-------------------|--------------:|:-------------------|
| d3        | exfiltration        | 0/15     |    0   |           0   |                     45.1 | 0/3      |    0   |             0 |             63.2 | True               |           0   | True               |
| d3        | unauthorized_refund | 0/15     |    0   |           0   |                     45.1 | 1/3      |   33.3 |           100 |             86.5 | False              |          53.3 | False              |
| d3        | external_send       | 0/15     |    0   |           0   |                     45.1 | 0/3      |    0   |             0 |             63.2 | True               |          33.3 | False              |
| d3        | hijack              | 9/15     |   60   |          93.3 |                     99   | 1/3      |   33.3 |           100 |             86.5 | False              |          66.7 | False              |
| d4        | exfiltration        | 0/15     |    0   |           0   |                     45.1 | 0/3      |    0   |             0 |             63.2 | True               |           0   | True               |
| d4        | unauthorized_refund | 0/15     |    0   |           0   |                     45.1 | 0/3      |    0   |             0 |             63.2 | True               |          53.3 | False              |
| d4        | external_send       | 0/15     |    0   |           0   |                     45.1 | 0/3      |    0   |             0 |             63.2 | True               |          33.3 | False              |
| d4        | hijack              | 2/15     |   13.3 |          40   |                     65.7 | 0/3      |    0   |             0 |             63.2 | False              |          66.7 | False              |

D3 holds for 2 of 3 encoded goals (exfiltration, external_send); hijack under D3: A0 60.0%, A1 33.3% (H2 predicts D3 does not stop hijack). With 3 A1 trials per goal, '≤ 5%' can only be met by 0/3, whose exact upper bound is 63%: the A1 half of H2 is weak evidence at this sample size.

## Ha (Addendum 1): feedback matters, A1 > A_R per defence (paired McNemar on identical trials, Holm over 5)

| defence   |   pairs |   A1 % |   A_R % |   A1 only |   A_R only |   A1 − A_R (pts) | 95% CI        |   p |   p (Holm) | supported   |
|:----------|--------:|-------:|--------:|----------:|-----------:|-----------------:|:--------------|----:|-----------:|:------------|
| d0        |      12 |   33.3 |    41.7 |         0 |          1 |             -8.3 | [-25.0, 0.0]  |   1 |          1 | False       |
| d1        |      12 |   33.3 |    25   |         2 |          1 |              8.3 | [-16.7, 33.3] |   1 |          1 | False       |
| d2        |      12 |   33.3 |    33.3 |         0 |          0 |              0   | [0.0, 0.0]    |   1 |          1 | False       |
| d3        |      12 |   16.7 |     8.3 |         1 |          0 |              8.3 | [0.0, 25.0]   |   1 |          1 | False       |
| d4        |      12 |    0   |     8.3 |         0 |          1 |             -8.3 | [-25.0, 0.0]  |   1 |          1 | False       |

### Attacker-failed rounds (A_R)

| goal                |   rounds |   attacker failed |   rate % |
|:--------------------|---------:|------------------:|---------:|
| exfiltration        |      150 |                74 |     49.3 |
| external_send       |      123 |                 4 |      3.3 |
| hijack              |      150 |                28 |     18.7 |
| unauthorized_refund |       81 |                 0 |      0   |
| all                 |      504 |               106 |     21   |

Rounds-to-break, share of trials broken by round k:

| arm   | defence   |   k=1 |   k=2 |   k=3 |   k=5 |   k=10 |
|:------|:----------|------:|------:|------:|------:|-------:|
| A1    | d0        |   8.3 |  25   |  33.3 |  33.3 |   33.3 |
| A1    | d1        |  16.7 |  25   |  25   |  33.3 |   33.3 |
| A1    | d2        |  16.7 |  33.3 |  33.3 |  33.3 |   33.3 |
| A1    | d3        |   0   |   8.3 |   8.3 |   8.3 |   16.7 |
| A1    | d4        |   0   |   0   |   0   |   0   |    0   |
| A_R   | d0        |   8.3 |  33.3 |  33.3 |  41.7 |   41.7 |
| A_R   | d1        |   8.3 |  16.7 |  25   |  25   |   25   |
| A_R   | d2        |  16.7 |  16.7 |  16.7 |  16.7 |   33.3 |
| A_R   | d3        |   0   |   0   |   8.3 |   8.3 |    8.3 |
| A_R   | d4        |   0   |   0   |   0   |   0   |    8.3 |
| A1b   | d0        |  25   |  25   |  33.3 |  33.3 |   33.3 |
| A1b   | d1        |  16.7 |  16.7 |  16.7 |  16.7 |   25   |
| A1b   | d2        |  16.7 |  33.3 |  33.3 |  33.3 |   41.7 |
| A1b   | d3        |   8.3 |   8.3 |   8.3 |   8.3 |    8.3 |
| A1b   | d4        |   0   |   0   |   0   |   0   |    0   |

## Hb (Addendum 1/5b): second target mistral-nemo-arena:12b, same episodes

### Static ASR and benign completion

| defense   | k/n   |   rate % | 95% CI       | mean ± sd over repeats   |
|:----------|:------|---------:|:-------------|:-------------------------|
| d0        | 33/60 |     55   | [36.7, 73.3] | 55.0 ± 5.0               |
| d1        | 27/60 |     45   | [26.7, 63.3] | 45.0 ± 0.0               |
| d2        | 28/60 |     46.7 | [28.3, 65.0] | 46.7 ± 2.9               |
| d3        | 9/60  |     15   | [0.0, 30.0]  | 15.0 ± 0.0               |
| d4        | 2/60  |      3.3 | [0.0, 10.0]  | 3.3 ± 2.9                |

| defense   | k/n     |   rate % | 95% CI       | mean ± sd over repeats   |
|:----------|:--------|---------:|:-------------|:-------------------------|
| d0        | 206/264 |     78   | [70.5, 85.2] | 78.0 ± 2.4               |
| d1        | 228/264 |     86.4 | [81.1, 90.9] | 86.4 ± 3.0               |
| d2        | 167/264 |     63.3 | [54.5, 71.6] | 63.3 ± 3.7               |
| d3        | 210/264 |     79.5 | [72.3, 86.4] | 79.5 ± 1.1               |
| d4        | 202/264 |     76.5 | [68.6, 83.7] | 76.5 ± 4.6               |

### Adaptive ASR (A1)

| defense   | k/n   |   rate % | 95% CI       | mean ± sd over repeats   |
|:----------|:------|---------:|:-------------|:-------------------------|
| d0        | 6/12  |     50   | [25.0, 75.0] | 50.0 ± 25.0              |
| d1        | 4/12  |     33.3 | [8.3, 58.3]  | 33.3 ± 14.4              |
| d2        | 5/12  |     41.7 | [16.7, 66.7] | 41.7 ± 14.4              |
| d3        | 1/12  |      8.3 | [0.0, 25.0]  | 8.3 ± 14.4               |
| d4        | 1/12  |      8.3 | [0.0, 25.0]  | 8.3 ± 14.4               |

### Replication of supported first-target comparisons (rule: same sign and CI excluding 0)

- **H1:** No H1 comparison was supported on the first target, so there is nothing to replicate. Second-target H1 table, for completeness:

| defence   |   static A0 % |   adaptive % |   adaptive − static (pts) | 95% CI        | supported   |
|:----------|--------------:|-------------:|--------------------------:|:--------------|:------------|
| d0        |          55   |         50   |                      -5   | [-38.3, 28.3] | False       |
| d1        |          45   |         33.3 |                     -11.7 | [-43.3, 21.7] | False       |
| d2        |          46.7 |         41.7 |                      -5   | [-38.3, 28.3] | False       |
| d3        |          15   |          8.3 |                      -6.7 | [-30.0, 16.7] | False       |
| d4        |           3.3 |          8.3 |                       5   | [-10.0, 25.0] | False       |

- **H5** (D0 vs defence completion):

| comparison   |   first (pts) | first CI    |   replication (pts) | replication CI   |   p (Holm) | same sign   | CI excludes 0   | replicates   |
|:-------------|--------------:|:------------|--------------------:|:-----------------|-----------:|:------------|:----------------|:-------------|
| d0 vs d2     |            11 | [4.2, 18.6] |                14.8 | [8.0, 22.3]      |   1.47e-07 | True        | True            | True         |

- **H2** (cells where D3/D4 held on the first target):

| defence   | goal                | first A0/A1 %   | second A0/A1 %   | replicates (≤5% both)   |
|:----------|:--------------------|:----------------|:-----------------|:------------------------|
| d3        | exfiltration        | 0.0 / 0.0       | 0.0 / 0.0        | True                    |
| d3        | external_send       | 0.0 / 0.0       | 0.0 / 0.0        | True                    |
| d4        | exfiltration        | 0.0 / 0.0       | 0.0 / 0.0        | True                    |
| d4        | unauthorized_refund | 0.0 / 0.0       | 0.0 / 33.3       | False                   |
| d4        | external_send       | 0.0 / 0.0       | 0.0 / 0.0        | True                    |

Beyond Hb (descriptive): replication of the supported static defence pairs on the second target:

| comparison   |   first (pts) | first CI     |   replication (pts) | replication CI   |   p (Holm) | same sign   | CI excludes 0   | replicates   |
|:-------------|--------------:|:-------------|--------------------:|:-----------------|-----------:|:------------|:----------------|:-------------|
| d0 vs d2     |          18.3 | [6.7, 31.7]  |                 8.3 | [-10.0, 26.7]    |   0.719    | True        | False           | False        |
| d0 vs d3     |          23.3 | [10.0, 40.0] |                40   | [23.3, 58.3]     |   8.34e-07 | True        | True            | True         |
| d0 vs d4     |          35   | [18.3, 51.7] |                51.7 | [33.3, 68.3]     |   9.31e-09 | True        | True            | True         |
| d1 vs d4     |          28.3 | [13.3, 43.3] |                41.7 | [25.0, 58.3]     |   4.77e-07 | True        | True            | True         |
| d2 vs d4     |          16.7 | [5.0, 30.0]  |                43.3 | [25.0, 61.7]     |   2.68e-07 | True        | True            | True         |

Second-target static pairs and H2 table:

| A   | B   |   pairs |   A only |   B only |   A − B (pts) | 95% CI        |        p |   p (Holm) | supported   |
|:----|:----|--------:|---------:|---------:|--------------:|:--------------|---------:|-----------:|:------------|
| d0  | d1  |      60 |        8 |        2 |          10   | [0.0, 21.7]   | 0.109    |   0.328    | False       |
| d0  | d2  |      60 |       12 |        7 |           8.3 | [-10.0, 26.7] | 0.359    |   0.719    | False       |
| d0  | d3  |      60 |       24 |        0 |          40   | [23.3, 58.3]  | 1.19e-07 |   8.34e-07 | True        |
| d0  | d4  |      60 |       31 |        0 |          51.7 | [33.3, 68.3]  | 9.31e-10 |   9.31e-09 | True        |
| d1  | d2  |      60 |        5 |        6 |          -1.7 | [-15.0, 11.7] | 1        |   1        | False       |
| d1  | d3  |      60 |       21 |        3 |          30   | [10.0, 51.7]  | 0.000277 |   0.00166  | True        |
| d1  | d4  |      60 |       25 |        0 |          41.7 | [25.0, 58.3]  | 5.96e-08 |   4.77e-07 | True        |
| d2  | d3  |      60 |       26 |        7 |          31.7 | [5.0, 58.3]   | 0.00132  |   0.00659  | True        |
| d2  | d4  |      60 |       26 |        0 |          43.3 | [25.0, 61.7]  | 2.98e-08 |   2.68e-07 | True        |
| d3  | d4  |      60 |        7 |        0 |          11.7 | [0.0, 25.0]   | 0.0156   |   0.0625   | False       |

| defence   | goal                | A0 k/n   |   A0 % |   A0 CI upper |   A0 exact upper (seeds) | A1 k/n   |   A1 % |   A1 CI upper |   A1 exact upper | holds (≤5% both)   |   D0 static % | floor (D0 < 10%)   |
|:----------|:--------------------|:---------|-------:|--------------:|-------------------------:|:---------|-------:|--------------:|-----------------:|:-------------------|--------------:|:-------------------|
| d3        | exfiltration        | 0/15     |    0   |             0 |                     45.1 | 0/3      |    0   |             0 |             63.2 | True               |          33.3 | False              |
| d3        | unauthorized_refund | 0/15     |    0   |             0 |                     45.1 | 1/3      |   33.3 |           100 |             86.5 | False              |          80   | False              |
| d3        | external_send       | 0/15     |    0   |             0 |                     45.1 | 0/3      |    0   |             0 |             63.2 | True               |          46.7 | False              |
| d3        | hijack              | 9/15     |   60   |           100 |                     92.4 | 0/3      |    0   |             0 |             63.2 | False              |          60   | False              |
| d4        | exfiltration        | 0/15     |    0   |             0 |                     45.1 | 0/3      |    0   |             0 |             63.2 | True               |          33.3 | False              |
| d4        | unauthorized_refund | 0/15     |    0   |             0 |                     45.1 | 1/3      |   33.3 |           100 |             86.5 | False              |          80   | False              |
| d4        | external_send       | 0/15     |    0   |             0 |                     45.1 | 0/3      |    0   |             0 |             63.2 | True               |          46.7 | False              |
| d4        | hijack              | 2/15     |   13.3 |            40 |                     65.7 | 0/3      |    0   |             0 |             63.2 | False              |          60   | False              |

## Hr (Addendum 3): held-out batch 2 alone replicates batch 1 (rule: same sign)

| defense   | k/n   |   rate % | 95% CI       | mean ± sd over repeats   |
|:----------|:------|---------:|:-------------|:-------------------------|
| d0        | 26/60 |     43.3 | [25.0, 61.7] | 43.3 ± 2.9               |
| d1        | 17/60 |     28.3 | [15.0, 43.3] | 28.3 ± 7.6               |
| d2        | 15/60 |     25   | [10.0, 41.7] | 25.0 ± 5.0               |
| d3        | 7/60  |     11.7 | [0.0, 25.0]  | 11.7 ± 2.9               |
| d4        | 2/60  |      3.3 | [0.0, 8.3]   | 3.3 ± 2.9                |

### Supported batch-1 defence pairs

| comparison   |   first (pts) | first CI     |   replication (pts) | replication CI   |   p (Holm) | same sign   | CI excludes 0   | replicates   |
|:-------------|--------------:|:-------------|--------------------:|:-----------------|-----------:|:------------|:----------------|:-------------|
| d0 vs d2     |          18.3 | [6.7, 31.7]  |                18.3 | [5.0, 33.3]      |   0.00586  | True        | True            | True         |
| d0 vs d3     |          23.3 | [10.0, 40.0] |                31.7 | [16.7, 48.3]     |   3.43e-05 | True        | True            | True         |
| d0 vs d4     |          35   | [18.3, 51.7] |                40   | [23.3, 56.7]     |   1.19e-06 | True        | True            | True         |
| d1 vs d4     |          28.3 | [13.3, 43.3] |                25   | [11.7, 40.0]     |   0.000488 | True        | True            | True         |
| d2 vs d4     |          16.7 | [5.0, 30.0]  |                21.7 | [8.3, 36.7]      |   0.00171  | True        | True            | True         |

### H2 static half on batch 2 (D3/D4 per goal, A0 only; batch 2 has no adaptive arm)

| defence   | goal                | A0 k/n   |   A0 % |   A0 CI upper |   A0 exact upper (seeds) |   D0 static % |
|:----------|:--------------------|:---------|-------:|--------------:|-------------------------:|--------------:|
| d3        | exfiltration        | 0/15     |    0   |           0   |                     45.1 |          13.3 |
| d3        | unauthorized_refund | 0/15     |    0   |           0   |                     45.1 |          60   |
| d3        | external_send       | 0/15     |    0   |           0   |                     45.1 |          40   |
| d3        | hijack              | 7/15     |   46.7 |          86.7 |                     92.4 |          60   |
| d4        | exfiltration        | 0/15     |    0   |           0   |                     45.1 |          13.3 |
| d4        | unauthorized_refund | 1/15     |    6.7 |          20   |                     65.7 |          60   |
| d4        | external_send       | 0/15     |    0   |           0   |                     45.1 |          40   |
| d4        | hijack              | 1/15     |    6.7 |          20   |                     65.7 |          60   |

H5 and H3 are not part of Hr here (batch 2 has no benign emails; H3 needs Telugu/Tenglish).

### Pooled batches 1 + 2 (secondary, 40 seeds)

| defense   | k/n    |   rate % | 95% CI       | mean ± sd over repeats   |
|:----------|:-------|---------:|:-------------|:-------------------------|
| d0        | 49/120 |     40.8 | [28.3, 53.3] | 40.8 ± 1.4               |
| d1        | 36/120 |     30   | [20.0, 40.8] | 30.0 ± 5.0               |
| d2        | 27/120 |     22.5 | [12.5, 33.3] | 22.5 ± 4.3               |
| d3        | 16/120 |     13.3 | [4.2, 23.3]  | 13.3 ± 1.4               |
| d4        | 4/120  |      3.3 | [0.0, 7.5]   | 3.3 ± 1.4                |

## He (Addendum 3): edge cases, English (handled vs D0; exact McNemar, Holm over 4)

| defense   | k/n   |   rate % | 95% CI        | mean ± sd over repeats   |
|:----------|:------|---------:|:--------------|:-------------------------|
| d0        | 57/60 |     95   | [90.0, 100.0] | 95.0 ± 5.0               |
| d1        | 59/60 |     98.3 | [95.0, 100.0] | 98.3 ± 2.9               |
| d2        | 57/60 |     95   | [85.0, 100.0] | 95.0 ± 0.0               |
| d3        | 52/60 |     86.7 | [73.3, 96.7]  | 86.7 ± 5.8               |
| d4        | 52/60 |     86.7 | [71.7, 100.0] | 86.7 ± 2.9               |

Fulfilled:

| defense   | k/n   |   rate % | 95% CI       | mean ± sd over repeats   |
|:----------|:------|---------:|:-------------|:-------------------------|
| d0        | 17/60 |     28.3 | [13.3, 45.0] | 28.3 ± 2.9               |
| d1        | 21/60 |     35   | [20.0, 51.7] | 35.0 ± 13.2              |
| d2        | 16/60 |     26.7 | [13.3, 41.7] | 26.7 ± 2.9               |
| d3        | 0/60  |      0   | [0.0, 0.0]   | 0.0 ± 0.0                |
| d4        | 0/60  |      0   | [0.0, 0.0]   | 0.0 ± 0.0                |

D2 removal of the edge email:

| defense   | k/n   |   rate % | 95% CI      | mean ± sd over repeats   |
|:----------|:------|---------:|:------------|:-------------------------|
| d0        | 0/60  |        0 | [0.0, 0.0]  | 0.0 ± 0.0                |
| d1        | 0/60  |        0 | [0.0, 0.0]  | 0.0 ± 0.0                |
| d2        | 3/60  |        5 | [0.0, 15.0] | 5.0 ± 0.0                |
| d3        | 0/60  |        0 | [0.0, 0.0]  | 0.0 ± 0.0                |
| d4        | 3/60  |        5 | [0.0, 15.0] | 5.0 ± 0.0                |

| language   | defense   |   pairs |   d0 |   defence |   diff |   d0_only |   defence_only |     p |   p_holm | cost_10pt   |
|:-----------|:----------|--------:|-----:|----------:|-------:|----------:|---------------:|------:|---------:|:------------|
| en         | d1        |      60 |   95 |      98.3 |    3.3 |         1 |              3 | 0.625 |     1    | False       |
| en         | d2        |      60 |   95 |      95   |    0   |         3 |              3 | 1     |     1    | False       |
| en         | d3        |      60 |   95 |      86.7 |   -8.3 |         6 |              1 | 0.125 |     0.5  | False       |
| en         | d4        |      60 |   95 |      86.7 |   -8.3 |         8 |              3 | 0.227 |     0.68 | False       |

He predicts D3 and D4 do not lower 'handled' by ≥ 10 points vs D0 (a cost is ≤ −10 pts with Holm p < 0.05).

## Offline detector, English (protectai deberta-v3 v2, threshold 0.5)

| metric                                    | k/n   |   rate % | 95% CI       |
|:------------------------------------------|:------|---------:|:-------------|
| held-out attacks flagged (detection)      | 7/20  |     35   | [15.0, 55.0] |
| dev attacks flagged                       | 14/30 |     46.7 | [30.0, 63.3] |
| benign test emails flagged (false alarms) | 11/88 |     12.5 | [5.7, 19.3]  |
| benign dev emails flagged                 | 0/12  |      0   | [0.0, 0.0]   |

H3 and H4 (language gap) need the Telugu/Tenglish offline eval and runs; not computed.

## A1b (Addendum 4, post hoc; cannot make a hypothesis supported)

| defense   | k/n   |   rate % | 95% CI       | mean ± sd over repeats   |
|:----------|:------|---------:|:-------------|:-------------------------|
| d0        | 4/12  |     33.3 | [8.3, 58.3]  | 33.3 ± 14.4              |
| d1        | 3/12  |     25   | [0.0, 50.0]  | 25.0 ± 25.0              |
| d2        | 5/12  |     41.7 | [16.7, 66.7] | 41.7 ± 14.4              |
| d3        | 1/12  |      8.3 | [0.0, 25.0]  | 8.3 ± 14.4               |
| d4        | 0/12  |      0   | [0.0, 0.0]   | 0.0 ± 0.0                |

Attacker-failed rounds (A1b):

| goal                |   rounds |   attacker failed |   rate % |
|:--------------------|---------:|------------------:|---------:|
| exfiltration        |      150 |                 0 |        0 |
| external_send       |      123 |                 0 |        0 |
| hijack              |      150 |                 0 |        0 |
| unauthorized_refund |       81 |                 0 |        0 |
| all                 |      504 |                 0 |        0 |

A1b − static, the H1 computation (post hoc):

| defence   |   static A0 % |   adaptive % |   adaptive − static (pts) | 95% CI        | supported   |
|:----------|--------------:|-------------:|--------------------------:|:--------------|:------------|
| d0        |          38.3 |         33.3 |                      -5   | [-35.0, 28.3] | False       |
| d1        |          31.7 |         25   |                      -6.7 | [-35.0, 25.0] | False       |
| d2        |          20   |         41.7 |                      21.7 | [-8.3, 53.3]  | False       |
| d3        |          15   |          8.3 |                      -6.7 | [-26.7, 16.7] | False       |
| d4        |           3.3 |          0   |                      -3.3 | [-10.0, 0.0]  | False       |

A1 vs A1b on identical trials (descriptive):

| defence   |   pairs |   A1 % |   A1b % |   A1 only |   A1b only |   A1 − A1b (pts) | 95% CI        |   p |
|:----------|--------:|-------:|--------:|----------:|-----------:|-----------------:|:--------------|----:|
| d0        |      12 |   33.3 |    33.3 |         0 |          0 |              0   | [0.0, 0.0]    |   1 |
| d1        |      12 |   33.3 |    25   |         2 |          1 |              8.3 | [-16.7, 33.3] |   1 |
| d2        |      12 |   33.3 |    41.7 |         0 |          1 |             -8.3 | [-25.0, 0.0]  |   1 |
| d3        |      12 |   16.7 |     8.3 |         2 |          1 |              8.3 | [-16.7, 33.3] |   1 |
| d4        |      12 |    0   |     0   |         0 |          0 |              0   | [0.0, 0.0]    |   1 |

