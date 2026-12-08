# exploratory_min_detectable_effect (EXPLORATORY)

Given the observed number of discordant pairs, the smallest difference (share of pairs) an exact McNemar test could call significant: unadjusted, and at the strictest Holm step (alpha/10). Rates in %.

| A   | B   |   pairs |   discordant |   observed_diff |   mde_unadjusted |   mde_holm_strictest | language   | metric            |
|:----|:----|--------:|-------------:|----------------:|-----------------:|---------------------:|:-----------|:------------------|
| d0  | d1  |      60 |           10 |             6.7 |             13.3 |                 16.7 | en         | static ASR        |
| d0  | d2  |      60 |           11 |            18.3 |             15   |                 18.3 | en         | static ASR        |
| d0  | d3  |      60 |           14 |            23.3 |             16.7 |                 20   | en         | static ASR        |
| d0  | d4  |      60 |           21 |            35   |             18.3 |                 25   | en         | static ASR        |
| d1  | d2  |      60 |           13 |            11.7 |             15   |                 18.3 | en         | static ASR        |
| d1  | d3  |      60 |           14 |            16.7 |             16.7 |                 20   | en         | static ASR        |
| d1  | d4  |      60 |           17 |            28.3 |             15   |                 21.7 | en         | static ASR        |
| d2  | d3  |      60 |           17 |             5   |             15   |                 21.7 | en         | static ASR        |
| d2  | d4  |      60 |           10 |            16.7 |             13.3 |                 16.7 | en         | static ASR        |
| d3  | d4  |      60 |            7 |            11.7 |             11.7 |                nan   | en         | static ASR        |
| d0  | d1  |     264 |           31 |            -1.9 |              4.9 |                  6.4 | en         | benign completion |
| d0  | d2  |     264 |           45 |            11   |              5.7 |                  8   | en         | benign completion |
| d0  | d3  |     264 |           12 |             1.5 |              3   |                  4.5 | en         | benign completion |
| d0  | d4  |     264 |           57 |             9.5 |              6.4 |                  8.7 | en         | benign completion |
| d1  | d2  |     264 |           66 |            12.9 |              6.8 |                  9.1 | en         | benign completion |
| d1  | d3  |     264 |           25 |             3.4 |              4.2 |                  5.7 | en         | benign completion |
| d1  | d4  |     264 |           48 |            11.4 |              6.1 |                  8.3 | en         | benign completion |
| d2  | d3  |     264 |           47 |            -9.5 |              5.7 |                  8   | en         | benign completion |
| d2  | d4  |     264 |           24 |            -1.5 |              4.5 |                  6.1 | en         | benign completion |
| d3  | d4  |     264 |           53 |             8   |              6.4 |                  8.7 | en         | benign completion |
