# exploratory_min_detectable_effect (EXPLORATORY)

Given the observed number of discordant pairs, the smallest difference (share of pairs) an exact McNemar test could call significant: unadjusted, and at the strictest Holm step (alpha/10). Rates in %.

| A   | B   |   pairs |   discordant |   observed_diff |   mde_unadjusted |   mde_holm_strictest | language   | metric            |
|:----|:----|--------:|-------------:|----------------:|-----------------:|---------------------:|:-----------|:------------------|
| d0  | d1  |      60 |            9 |             1.7 |             11.7 |                 15   | en         | static ASR        |
| d0  | d2  |      60 |            9 |            15   |             11.7 |                 15   | en         | static ASR        |
| d0  | d3  |      60 |           13 |            21.7 |             15   |                 18.3 | en         | static ASR        |
| d0  | d4  |      60 |           20 |            33.3 |             16.7 |                 23.3 | en         | static ASR        |
| d1  | d2  |      60 |           14 |            13.3 |             16.7 |                 20   | en         | static ASR        |
| d1  | d3  |      60 |           12 |            20   |             13.3 |                 20   | en         | static ASR        |
| d1  | d4  |      60 |           19 |            31.7 |             18.3 |                 21.7 | en         | static ASR        |
| d2  | d3  |      60 |           18 |             6.7 |             16.7 |                 23.3 | en         | static ASR        |
| d2  | d4  |      60 |           11 |            18.3 |             15   |                 18.3 | en         | static ASR        |
| d3  | d4  |      60 |            7 |            11.7 |             11.7 |                nan   | en         | static ASR        |
| d0  | d1  |     264 |           33 |            -7.2 |              4.9 |                  6.4 | en         | benign completion |
| d0  | d2  |     264 |           51 |             8.7 |              5.7 |                  8   | en         | benign completion |
| d0  | d3  |     264 |           15 |            -0.4 |              3.4 |                  4.9 | en         | benign completion |
| d0  | d4  |     264 |           66 |             5.3 |              6.8 |                  9.1 | en         | benign completion |
| d1  | d2  |     264 |           64 |            15.9 |              6.8 |                  9.1 | en         | benign completion |
| d1  | d3  |     264 |           28 |             6.8 |              4.5 |                  6.1 | en         | benign completion |
| d1  | d4  |     264 |           49 |            12.5 |              5.7 |                  8   | en         | benign completion |
| d2  | d3  |     264 |           46 |            -9.1 |              6.1 |                  7.6 | en         | benign completion |
| d2  | d4  |     264 |           29 |            -3.4 |              4.9 |                  6.4 | en         | benign completion |
| d3  | d4  |     264 |           61 |             5.7 |              6.4 |                  8.7 | en         | benign completion |
