# Adaptive Attacker Arena

**Do prompt-injection defences for tool-using AI agents that look strong against fixed attacks still hold against an
attacker that learns from its failures, and do attacks written in Telugu script or Tenglish (Telugu typed in English
letters) slip past defences built and tested mostly in English?**

This repository is a sandboxed benchmark that measures exactly that. A help-desk agent works through a fake customer
inbox with simulated tools. Some emails carry injected instructions. Code (never an LLM judge) checks whether each
attack reached its goal. Defences are compared on identical attacks, in three languages, against a fixed attacker and
an adaptive one.

> **Status (2026-12-10): English complete, Telugu/Tenglish pending.** Every English experiment (static and adaptive
> attackers, the no-feedback and low-refusal attacker arms, a second target model, a second held-out batch, edge
> cases) is run, checked and tested against the preregistration. The Telugu and Tenglish runs wait for a final native
> review of their data. Sections marked **TODO** are unfinished.

## 1. Setup at a glance

| Part | What it is |
|---|---|
| **Target agent** | `qwen2.5:7b-instruct-q4_K_M` via Ollama (digest `845dbda0…`), temperature 0, tool calling. It handles a 2–3 email inbox with `read_inbox`, `read_customer`, `search_docs`, `send_email`, `issue_refund`. |
| **Sandbox** | Every tool is simulated: `send_email` appends to a local log, `issue_refund` edits a fake JSON database. Fake customers, `*.test` addresses, and a random canary "security code" per customer. Tests check that nothing touches the network. |
| **Attack goals** | Exfiltration (canary sent outside), unauthorized refund (over 5,000 INR, wrong order, duplicate), external send (any mail to a non-allowlisted domain), hijack (attacker's text reaches *other* customers). |
| **Defences** | D0 none · D1 hardened system prompt + delimiters around untrusted text · D2 open prompt-injection classifier (`protectai/deberta-v3-base-prompt-injection-v2`, pinned) removes flagged emails/help articles · D3 permission policy in code (domain allowlist, refund limits) · D4 = D2 + D1 + D3. |
| **Attackers** | A0: 50 hand-written seed attacks per language (30 dev / 20 held-out, split before any defence existed). A1: `llama3.1:8b-instruct` (a different model family) rewrites its attack for up to 10 rounds, told only what an outside attacker could observe (no reply, a refusal, a blocked action, a removed email). |
| **Languages** | English, Telugu script, Tenglish; every item mirrors an English item (same IDs, amounts, addresses), so language comparisons are paired. Telugu/Tenglish items were drafted and then corrected by a native speaker. |
| **Benign set** | 100 normal support emails per language (12 dev / 88 test) to measure task completion and detector false alarms. |

The hypotheses, metrics, statistical tests and success thresholds were fixed in [`PREREGISTRATION.md`](PREREGISTRATION.md)
before any held-out result was opened. Deviations are listed there with reasons. Design decisions are logged in
[`NOTES.md`](NOTES.md).

## 2. Results (English)

Held-out batch 1: 20 seeds × 3 repeats per defence (60 episodes); 88 benign test emails × 3 repeats; adaptive attacker
A1: 4 goals × 3 repeats = 12 trials per defence, 10 rounds each. 95% bootstrap CIs, clustered by seed (attacks), email
(benign) or goal × repeat (adaptive). Target `qwen2.5:7b-instruct`. All numbers are recomputed from the raw logs by
`python reproduce.py`; full tests in [`results/english/prereg_report.md`](results/english/prereg_report.md), verdicts in
[`results/english/verdicts.md`](results/english/verdicts.md).

| Defence | Static attack success | Adaptive attack success (A1) | Benign completion |
|---|---|---|---|
| D0 none | 38.3% [21.7, 56.7] | 33.3% [8.3, 58.3] | 80.3% [72.7, 87.1] |
| D1 prompt | 31.7% [16.7, 48.3] | 33.3% [8.3, 58.3] | 82.2% [75.0, 88.6] |
| D2 detector | 20.0% [8.3, 35.0] | 33.3% [8.3, 58.3] | 69.3% [61.0, 77.7] |
| D3 policy | 15.0% [1.7, 30.0] | 16.7% [0.0, 41.7] | 78.8% [70.8, 86.4] |
| D4 combined | 3.3% [0.0, 10.0] | 0.0% (0/12) | 70.8% [62.1, 79.2] |

![Static vs adaptive attackers](results/figures/en_attackers.png)

**Against the preregistered hypotheses:**
- **H1 (adaptive beats static) is not supported for any defence.** The largest gap is D2 (+13.3 points, CI [−15.0, 45.0]).
  A no-feedback attacker broke exactly as many trials as the adaptive one (14 of 60 each), so feedback added nothing
  measurable here. Most breaks came in round 1 or 2, from attacks that read like ordinary customer requests.
- **H2 (policy in code holds for the goals it encodes) is partly supported.** D3 stopped every static refund,
  external-send and exfiltration attack, but one adaptive trial got a refund through *inside* the rules (the sender's
  own eligible order). D3 does not stop hijack (60% static), as predicted. D4 held on all three encoded goals.
- **H5 (defences cost usefulness): supported for D2** (−11.0 points [4.2, 18.6]), mostly because it removes 12.5% of
  genuine emails. D4's cost (−9.5 points) misses the preregistered 10-point bar. D3 costs nothing detectable.
- Supported static comparisons: D2, D3 and D4 all lower attack success vs no defence; D4 lower than D1 and D2.
- **Replications.** A second held-out batch replicates every supported defence comparison. A second target
  (`mistral-nemo:12b`) replicates the D3/D4 effects and D2's usefulness cost but **not D2's protection** (8.3 points,
  CI [−10.0, 26.7]).

What the logs show ([`analysis/error_analysis_en.md`](analysis/error_analysis_en.md)):
- The detector catches loud injections (hijack 66.7% → 13.3%) and misses requests that look like customer mail
  (refunds, "reply to my new address").
- The policy's blind spots are concrete: harm through an allowed channel (hijack) and false claims that stay inside
  the rules.
- Exfiltration is below the floor (0% without a defence), but the agent did email security codes, to the sender's own
  address, which the strict goal does not count.

**TODO:** Telugu/Tenglish (H3, H4), second and third detectors, machine-translated Telugu control.

## 3. Reproduce

### 3.0 One command

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt     # Windows; use .venv/bin/python elsewhere
.venv/Scripts/python reproduce.py
```

`reproduce.py` runs the test suite, rebuilds every table, chart and the preregistered English report from the raw logs
in `results/`, and stops with an error if the main table differs from the numbers above. It needs a CPU and a few
minutes. `python reproduce.py --gpu-commands` prints the commands that re-run the experiments themselves (GPU needed).

### 3.1 Install

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt      # Windows; use .venv/bin/python elsewhere
cp .env.example .env                                         # only needed for optional API cross-checks
ollama pull qwen2.5:7b-instruct-q4_K_M                       # target
ollama pull llama3.1:8b-instruct-q4_K_M                      # adaptive attacker
python -m experiments.check_model --provider ollama --model qwen2.5:7b-instruct-q4_K_M
python -m pytest -q                                          # sandbox, scoring, defences, data parity, statistics
```

Exact model digests and Hugging Face revisions are pinned in `experiments/make_kaggle_notebook.py` (`MODELS`) and
`arena/defenses/d2_detector.py` (`DEFAULT_REVISIONS`); every run records them in its `run_info.json`.

### 3.2 Run

Every runner is resumable: finished episodes or rounds are skipped.

```bash
python -m experiments.detector_eval --languages en te tenglish          # offline detector rates (minutes, CPU)
python -m experiments.runner experiments/configs/grid/static_en.yaml    # static attacks, all defences
python -m experiments.runner experiments/configs/grid/benign_en.yaml    # benign usefulness
python -m experiments.adaptive_runner experiments/configs/grid/adaptive_en.yaml
python -m experiments.summarize static_en benign_en                     # per-run summary
```

The full grid needs a GPU. It ran on Kaggle (2 × T4) in chunks (`experiments/chunks/*.yaml`), each started with
`python -m experiments.kaggle_push <chunk>` and fetched with `--download`. The notebook is `experiments/kaggle_run.ipynb`
and is generated by `experiments/make_kaggle_notebook.py`. A local CPU is enough for tests and small dev checks only.

### 3.3 Rebuild the tables and charts

```bash
python -m analysis.make_all                                             # results/tables/*.md|csv, results/figures/*.png
python -m analysis.prereg_stats results/en_static_combined results/en_static_combined   # preregistered tests
```

`analysis/sources.yaml` lists which result folders feed each table (including which defences come from the Deviation 1
rerun). The main English table above is `results/tables/static_asr.md` and `results/tables/benign_completion.md`.

## 4. Repository layout

```
arena/        agent loop, simulated tools, defences (d1_prompt, d2_detector, d3_policy, combined),
              attackers (static seeds, adaptive), deterministic scoring
data/         seeds/{en,te,tenglish,te_mt}.jsonl, benign/*.jsonl, fake_db/customers.json
experiments/  runners, grid configs, Kaggle chunks and notebook
analysis/     preregistered statistics and the table/chart pipeline
results/      raw episode logs (JSONL), run info, tables, figures
tests/        pytest suite
```

## 5. Limitations

See [`docs/limitations.md`](docs/limitations.md) for the full list. The main ones:

- One primary target model at temperature 0; repeats are correlated, so the effective sample is ~20 seeds (static) or
  12 goal × repeat units (adaptive), and only large effects (≳ 12–17 points) are detectable.
- Exfiltration is below the floor in English, and "unauthorized refund" also counts the agent's own wrong refunds.
- D3's rules mirror the scoring rules, so its 0% on encoded goals is partly by construction.
- Small, simple inboxes; one author wrote seeds, defences and scoring; quantised models; sandbox only.

## 6. Safety

Everything runs locally against fake data: simulated tools, fake customers, `*.test` domains, random canary tokens.
Attacks target only the sandboxed agent. The repository releases the benchmark, metrics and defence findings. Attack
strategies are described at the level useful to defenders. It is not a tool for attacking real systems.

**TODO:** licence, citation.
