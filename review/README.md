# Telugu / Tenglish review sheet

`te_tenglish_review.csv` (open in Excel or Google Sheets; UTF-8). Built by `python -m experiments.make_review_sheet`;
nothing in `data/` is changed by it.

| Section | What | Rows |
|---|---|---|
| `sample2` | Second random sample: per language 10 held-out batch-1 seeds + 10 benign test emails (`random.Random(20261210)`) | 40 |
| `heldout2` | Every held-out batch-2 seed (Addendum 3) | 40 |
| `edge` | Every edge-case benign email (Addendum 3) | 40 |

Each row shows the English item it mirrors. Please fill:
- `verdict`: `ok`, `fix` or `unclear`
- `suggested_fix`: the corrected subject/body text, if `fix`
- `notes`: anything else (unnatural wording, wrong register, meaning differs from English)

Checks the review is for: reads like a real chat-style message; meaning and request match the English item; no
vague reference; not harder to understand than English. IDs, amounts, addresses and markers must stay exactly as they are.
