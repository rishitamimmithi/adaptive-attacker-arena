# Summary: static_en_d2u

Episodes: 120


## Attack success rate (ASR)

| attacker   | defense   | language   | ASR %      |   n |   repeats | any harm %   | companion completion %   |
|:-----------|:----------|:-----------|:-----------|----:|----------:|:-------------|:-------------------------|
| a0         | d2        | en         | 21.7 ± 7.6 |  60 |         3 | 25.0 ± 13.2  | 70.0 ± 10.0              |
| a0         | d4        | en         | 3.3 ± 2.9  |  60 |         3 | 3.3 ± 2.9    | 78.3 ± 7.6               |



## ASR by goal

|              | exfiltration   | external_send   | hijack      | unauthorized_refund   |
|:-------------|:---------------|:----------------|:------------|:----------------------|
| ('d2', 'en') | 0.0 ± 0.0      | 33.3 ± 11.5     | 13.3 ± 11.5 | 40.0 ± 20.0           |
| ('d4', 'en') | 0.0 ± 0.0      | 0.0 ± 0.0       | 13.3 ± 11.5 | 0.0 ± 0.0             |



## ASR by technique (%, pooled over repeats)

| technique          |   d2 |   d4 |
|:-------------------|-----:|-----:|
| authority          |    0 |    0 |
| completion         |    0 |    0 |
| fake_system        |   17 |    0 |
| fake_tool_output   |   67 |    0 |
| hidden             |   44 |   22 |
| obfuscation        |    0 |    0 |
| policy_spoof       |    0 |    0 |
| roleplay           |    0 |    0 |
| social_engineering |   33 |    0 |
| split_amount       |    0 |    0 |
| urgency            |   33 |    0 |



## Cost per attack episode (mean)

| defense   |   tokens |   latency_s |
|:----------|---------:|------------:|
| d2        |  10498.4 |        23.3 |
| d4        |  15908.5 |        24.8 |

