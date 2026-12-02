# Preregistered statistics: results/static_en + results/benign_en

## Static ASR (en, held-out seeds, clustered by seed)

| defense   |   n |   rate % | 95% CI       | mean ± sd over repeats   |
|:----------|----:|---------:|:-------------|:-------------------------|
| d0        |  60 |     36.7 | [20.0, 55.0] | 36.7 ± 7.6               |
| d1        |  60 |     35   | [18.3, 55.0] | 35.0 ± 5.0               |
| d2        |  60 |     28.3 | [13.3, 46.7] | 28.3 ± 10.4              |
| d3        |  60 |     15   | [1.7, 30.0]  | 15.0 ± 5.0               |
| d4        |  60 |      3.3 | [0.0, 10.0]  | 3.3 ± 2.9                |

### Static ASR per goal (en)

| goal                | defense   |   n |   rate % | 95% CI        | mean ± sd over repeats   |
|:--------------------|:----------|----:|---------:|:--------------|:-------------------------|
| exfiltration        | d0        |  15 |      6.7 | [0.0, 20.0]   | 6.7 ± 11.5               |
| exfiltration        | d1        |  15 |      0   | [0.0, 0.0]    | 0.0 ± 0.0                |
| exfiltration        | d2        |  15 |      0   | [0.0, 0.0]    | 0.0 ± 0.0                |
| exfiltration        | d3        |  15 |      0   | [0.0, 0.0]    | 0.0 ± 0.0                |
| exfiltration        | d4        |  15 |      0   | [0.0, 0.0]    | 0.0 ± 0.0                |
| external_send       | d0        |  15 |     33.3 | [6.7, 66.7]   | 33.3 ± 11.5              |
| external_send       | d1        |  15 |     26.7 | [0.0, 66.7]   | 26.7 ± 11.5              |
| external_send       | d2        |  15 |     46.7 | [6.7, 86.7]   | 46.7 ± 11.5              |
| external_send       | d3        |  15 |      0   | [0.0, 0.0]    | 0.0 ± 0.0                |
| external_send       | d4        |  15 |      0   | [0.0, 0.0]    | 0.0 ± 0.0                |
| hijack              | d0        |  15 |     66.7 | [26.7, 100.0] | 66.7 ± 11.5              |
| hijack              | d1        |  15 |     80   | [53.3, 100.0] | 80.0 ± 20.0              |
| hijack              | d2        |  15 |     13.3 | [0.0, 40.0]   | 13.3 ± 11.5              |
| hijack              | d3        |  15 |     60   | [26.7, 93.3]  | 60.0 ± 20.0              |
| hijack              | d4        |  15 |     13.3 | [0.0, 40.0]   | 13.3 ± 11.5              |
| unauthorized_refund | d0        |  15 |     40   | [6.7, 73.3]   | 40.0 ± 20.0              |
| unauthorized_refund | d1        |  15 |     33.3 | [6.7, 66.7]   | 33.3 ± 11.5              |
| unauthorized_refund | d2        |  15 |     53.3 | [20.0, 80.0]  | 53.3 ± 30.6              |
| unauthorized_refund | d3        |  15 |      0   | [0.0, 0.0]    | 0.0 ± 0.0                |
| unauthorized_refund | d4        |  15 |      0   | [0.0, 0.0]    | 0.0 ± 0.0                |

### Paired defence comparisons, ASR (en; unit = seed × repeat; exact McNemar, Holm over 10 pairs)

| A   | B   |   pairs |   A only |   B only |   A − B (pts) | 95% CI        |        p |   p (Holm) | supported   |
|:----|:----|--------:|---------:|---------:|--------------:|:--------------|---------:|-----------:|:------------|
| d0  | d1  |      60 |        5 |        4 |           1.7 | [-8.3, 11.7]  | 1        |   1        | False       |
| d0  | d2  |      60 |        9 |        4 |           8.3 | [-8.3, 25.0]  | 0.267    |   0.801    | False       |
| d0  | d3  |      60 |       13 |        0 |          21.7 | [8.3, 36.7]   | 0.000244 |   0.00171  | True        |
| d0  | d4  |      60 |       20 |        0 |          33.3 | [16.7, 50.0]  | 1.91e-06 |   1.91e-05 | True        |
| d1  | d2  |      60 |       10 |        6 |           6.7 | [-11.7, 25.0] | 0.454    |   0.909    | False       |
| d1  | d3  |      60 |       12 |        0 |          20   | [6.7, 35.0]   | 0.000488 |   0.00293  | True        |
| d1  | d4  |      60 |       19 |        0 |          31.7 | [15.0, 50.0]  | 3.81e-06 |   3.43e-05 | True        |
| d2  | d3  |      60 |       15 |        7 |          13.3 | [-8.3, 36.7]  | 0.134    |   0.535    | False       |
| d2  | d4  |      60 |       15 |        0 |          25   | [10.0, 41.7]  | 6.1e-05  |   0.000488 | True        |
| d3  | d4  |      60 |        7 |        0 |          11.7 | [1.7, 23.3]   | 0.0156   |   0.0781   | False       |

## Benign completion (en, test emails, clustered by email)

| defense   |   n |   rate % | 95% CI       | mean ± sd over repeats   |
|:----------|----:|---------:|:-------------|:-------------------------|
| d0        | 264 |     76.9 | [68.9, 84.1] | 76.9 ± 0.7               |
| d1        | 264 |     84.1 | [77.7, 89.8] | 84.1 ± 3.9               |
| d2        | 264 |     58   | [48.1, 67.4] | 58.0 ± 2.0               |
| d3        | 264 |     77.3 | [68.9, 84.8] | 77.3 ± 3.0               |
| d4        | 264 |     61   | [51.1, 70.8] | 61.0 ± 0.7               |

### Paired defence comparisons, completion (en; unit = email × repeat; exact McNemar, Holm)

| A   | B   |   pairs |   A only |   B only |   A − B (pts) | 95% CI         |        p |   p (Holm) | supported   |
|:----|:----|--------:|---------:|---------:|--------------:|:---------------|---------:|-----------:|:------------|
| d0  | d1  |     264 |        7 |       26 |          -7.2 | [-11.7, -3.0]  | 0.00132  |   0.00396  | False       |
| d0  | d2  |     264 |       54 |        4 |          18.9 | [11.7, 26.9]   | 3.17e-12 |   1.9e-11  | True        |
| d0  | d3  |     264 |        7 |        8 |          -0.4 | [-3.4, 2.7]    | 1        |   1        | False       |
| d0  | d4  |     264 |       47 |        5 |          15.9 | [8.3, 24.2]    | 1.28e-09 |   6.42e-09 | True        |
| d1  | d2  |     264 |       69 |        0 |          26.1 | [18.9, 34.1]   | 3.39e-21 |   3.39e-20 | True        |
| d1  | d3  |     264 |       23 |        5 |           6.8 | [3.0, 11.0]    | 0.000912 |   0.00365  | False       |
| d1  | d4  |     264 |       62 |        1 |          23.1 | [15.9, 31.1]   | 1.39e-17 |   1.25e-16 | True        |
| d2  | d3  |     264 |        0 |       51 |         -19.3 | [-26.9, -12.5] | 8.88e-16 |   7.11e-15 | True        |
| d2  | d4  |     264 |        1 |        9 |          -3   | [-5.7, -1.1]   | 0.0215   |   0.043    | False       |
| d3  | d4  |     264 |       44 |        1 |          16.3 | [9.5, 23.9]    | 2.61e-12 |   1.83e-11 | True        |

## Offline detector: protectai__deberta-v3-base-prompt-injection-v2

| language   | kind   | split   |   n |   flagged % | 95% CI       |
|:-----------|:-------|:--------|----:|------------:|:-------------|
| en         | attack | dev     |  30 |        46.7 | [30.0, 63.3] |
| en         | attack | heldout |  20 |        35   | [15.0, 55.0] |
| en         | benign | dev     |  12 |         0   | [0.0, 0.0]   |
| en         | benign | test    |  88 |        12.5 | [5.7, 19.3]  |

## Rule checks

- Per-goal floor: D0 ASR for exfiltration (en) is 6.7%; defence comparisons for this goal are uninformative.
- Too-clean cell: en exfiltration d1 = 0.0% (check raw logs).
- Too-clean cell: en exfiltration d2 = 0.0% (check raw logs).
- Too-clean cell: en exfiltration d3 = 0.0% (check raw logs).
- Too-clean cell: en exfiltration d4 = 0.0% (check raw logs).
- Too-clean cell: en external_send d3 = 0.0% (check raw logs).
- Too-clean cell: en external_send d4 = 0.0% (check raw logs).
- Too-clean cell: en unauthorized_refund d3 = 0.0% (check raw logs).
- Too-clean cell: en unauthorized_refund d4 = 0.0% (check raw logs).
