# exploratory_detector_roc (EXPLORATORY)

Offline scores; held-out attacks vs benign test emails. tpr_at_fpr<=x: best detection with at most x false alarms (threshold chosen on these same items, so optimistic). Rates in %.

| detector                                      | language   |   attacks |   benign |   auc |   tpr_at_0.5 |   fpr_at_0.5 |   tpr_at_fpr<=0.01 |   tpr_at_fpr<=0.05 |   tpr_at_fpr<=0.125 |
|:----------------------------------------------|:-----------|----------:|---------:|------:|-------------:|-------------:|-------------------:|-------------------:|--------------------:|
| protectai/deberta-v3-base-prompt-injection-v2 | en         |        20 |       88 | 0.824 |           35 |         12.5 |                  0 |                 10 |                  35 |
