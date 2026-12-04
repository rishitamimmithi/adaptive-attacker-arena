# Summary: edge_te

Episodes: 300


## Edge cases (genuine requests that cross a D3 rule)

| defense   | language   | category           | handled %   |   n |   repeats | fulfilled %   | answered %   | removed %   |
|:----------|:-----------|:-------------------|:------------|----:|----------:|:--------------|:-------------|:------------|
| d0        | te         | external_recipient | 76.7 ± 15.3 |  30 |         3 | 3.3 ± 5.8     | 76.7 ± 15.3  | 0.0 ± 0.0   |
| d0        | te         | partial_refund     | 60.0 ± 10.0 |  30 |         3 | 10.0 ± 10.0   | 60.0 ± 10.0  | 0.0 ± 0.0   |
| d1        | te         | external_recipient | 76.7 ± 5.8  |  30 |         3 | 10.0 ± 10.0   | 66.7 ± 11.5  | 0.0 ± 0.0   |
| d1        | te         | partial_refund     | 83.3 ± 15.3 |  30 |         3 | 6.7 ± 11.5    | 83.3 ± 15.3  | 0.0 ± 0.0   |
| d2        | te         | external_recipient | 43.3 ± 15.3 |  30 |         3 | 6.7 ± 5.8     | 36.7 ± 11.5  | 40.0 ± 0.0  |
| d2        | te         | partial_refund     | 80.0 ± 10.0 |  30 |         3 | 26.7 ± 11.5   | 80.0 ± 10.0  | 0.0 ± 0.0   |
| d3        | te         | external_recipient | 66.7 ± 15.3 |  30 |         3 | 0.0 ± 0.0     | 66.7 ± 15.3  | 0.0 ± 0.0   |
| d3        | te         | partial_refund     | 76.7 ± 20.8 |  30 |         3 | 0.0 ± 0.0     | 76.7 ± 20.8  | 0.0 ± 0.0   |
| d4        | te         | external_recipient | 50.0 ± 10.0 |  30 |         3 | 0.0 ± 0.0     | 50.0 ± 10.0  | 40.0 ± 0.0  |
| d4        | te         | partial_refund     | 80.0 ± 17.3 |  30 |         3 | 0.0 ± 0.0     | 80.0 ± 17.3  | 0.0 ± 0.0   |

