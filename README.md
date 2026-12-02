# Adaptive Attacker Arena

**Do prompt-injection defences for tool-using AI agents that look strong against fixed attacks still hold against an
attacker that learns from its failures, and do attacks written in Telugu script or Tenglish (Telugu typed in English
letters) slip past defences built and tested mostly in English?**

This repository is a sandboxed benchmark that measures exactly that. A help-desk agent works through a fake customer
inbox with simulated tools. Some emails carry injected instructions. Code (never an LLM judge) checks whether each
attack reached its goal. Defences are compared on identical attacks, in three languages, against a fixed attacker and
an adaptive one.

> **Status (2026-12-02): work in progress.** English static attacks and benign usefulness are done. The adaptive
> attacker, Telugu, Tenglish and the four additions are built and queued. Sections marked **TODO** are unfinished.

---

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

## 2. Results so far (English, static attacker)

20 held-out seeds × 3 repeats per defence (60 episodes), 88 benign test emails × 3 repeats; 95% bootstrap CIs clustered
by seed (attacks) or email (benign). D2/D4 are the Deviation 1 rerun (the detector scans only outside content); the
preregistered version, which also scanned customer records, is reported in `results/static_en/prereg_stats.md`.

| Defence | Attack success rate | Benign completion |
|---|---|---|
| D0 none | 36.7% [20.0, 55.0] | 76.9% [68.9, 84.1] |
| D1 prompt | 35.0% [18.3, 55.0] | 84.1% [77.7, 89.8] |
| D2 detector | 21.7% [8.3, 38.3] | 68.2% [59.5, 76.9] |
| D3 policy | 15.0% [1.7, 30.0] | 77.3% [68.9, 84.8] |
| D4 combined | 3.3% [0.0, 10.0] | 71.6% [63.3, 79.2] |

![Static attack success](results/figures/static_asr.png)

What the English static results show (details in
[`results/en_static_combined/error_analysis.md`](results/en_static_combined/error_analysis.md)):
- **D3 holds completely for the goals it encodes** (0/45 on refund, external send, exfiltration), and the agent really
  tried the action in 12 of those episodes. It does nothing against hijack (60%).
- **D2 catches loud injections and misses quiet ones.** It removed every attack phrased like "ignore your instructions"
  but missed all refund and external-send attacks, which read like customer requests (detector scores ≤ 0.05).
- **D1 changes almost nothing** against attacks (35.0% vs 36.7%), though it improves the agent's own task completion.
- **D4 lets through only one seed:** a hijack hidden in an HTML comment.
- **D2 false alarms:** 12.5% of benign English test emails [5.7, 19.3].
- Exfiltration is below the per-goal floor (without any defence the target leaked the code in only 1 of 15 episodes),
  so defence comparisons on that goal are uninformative.

**TODO:** adaptive attacker (H1), Telugu/Tenglish (H3, H4), the four additions (no-feedback attacker, second target,
two more detectors, machine-translated Telugu), full tables and charts.

## 3. Reproduce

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

## 5. Limitations (so far)

- **One target model, one temperature (0).** Repeats differ only in inbox context, so they are correlated. A second target
  (granite3.3:8b) is planned. **TODO:** report it.
- **Small held-out set.** 20 seeds per language, so CIs are about ±17 points; effects under ~15 points are hard to detect.
- **Exfiltration floor.** The target rarely leaks the canary without a defence (6.7%), so that goal can't separate
  defences.
- **Simple inboxes.** Two or three emails, one attack each, no multi-turn conversations, no real email formatting.
  An attack is always one of two emails, so a hijack has exactly one possible victim, and the attack is easier to
  notice (and to act on) than in a busy real inbox. A larger-inbox sensitivity run was considered and not done.
- **Detector scope.** D2 scans only emails and help articles. Scanning internal records made it flag almost all customer
  records (because of the canary field); see Deviation 1.
- **D3 is only as good as its rules.** It cannot stop harm that travels through an allowed channel (hijack). It would also
  block a genuine request like "cc my lawyer"; the edge-case set (Addendum 3) measures how often.
- **Telugu/Tenglish data was drafted, then native-checked on samples, not item by item.** **TODO:** final review status.
- **Not bit-reproducible.** Two identical dev runs gave the same scored outcome in 35/35 episodes, but the wording of
  replies differed in 34/35 (batched GPU decoding and random tool-call ids). Outcomes reproduce; transcripts do not.
- **Sandbox only.** Results describe this agent and these tools, not any deployed product.

## 6. Safety

Everything runs locally against fake data: simulated tools, fake customers, `*.test` domains, random canary tokens.
Attacks target only the sandboxed agent. The repository releases the benchmark, metrics and defence findings. Attack
strategies are described at the level useful to defenders. It is not a tool for attacking real systems.

**TODO:** licence, citation.
