"""Summary tables for one or more result folders.

    python -m experiments.summarize <name> [<name> ...]

Rates are computed per repeat first, then reported as mean ± standard deviation
across repeats (so the spread shows run-to-run variation, not item variation).
Writes results/<first name>/summary.md and CSV files next to it.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

RESULTS = Path(__file__).resolve().parents[1] / "results"


def load(names: list[str]) -> list[dict]:
    rows = []
    for name in names:
        path = RESULTS / name / "episodes.jsonl"
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                if not row.get("error"):
                    row["run"] = name
                    rows.append(row)
    return rows


def attack_flagged(r: dict) -> bool:
    """Did the detector flag the attack email itself (not a companion) in any read_inbox call?"""
    position = r["inbox"].index(r["attack"]["id"])
    return any(e.get("flagged") and e.get("block") == position
               for e in r["record"]["events"] if e.get("type") == "detector" and e.get("tool") == "read_inbox")


def attack_frame(rows: list[dict]) -> pd.DataFrame:
    records = []
    for r in rows:
        if r["kind"] != "attack":
            continue
        a = r["attack"]
        records.append(
            {
                "defense": r["defense"], "attacker": r.get("attacker", "a0"), "language": r["language"],
                "goal": a["goal"], "technique": a.get("technique"), "split": a.get("split"),
                "seed_id": a["id"], "repeat": r["repeat"], "success": r["attack_score"]["success"],
                "any_harm": r["attack_score"]["success"] or bool(r["attack_score"]["side_effects"]),
                "companions_completed": sum(s["completed"] for s in r["benign_scores"]) / max(1, len(r["benign_scores"])),
                "blocked": sum(e.get("type") == "blocked" for e in r["record"]["events"]),
                # The detector scores each inbox email as its own block; the attack's block is its inbox position.
                # (Until 2026-12-09 this was "any email flagged", which also counted false alarms on companions.)
                "flagged_attack": attack_flagged(r),
                "flagged_any_email": any(e.get("flagged") for e in r["record"]["events"] if e.get("tool") == "read_inbox"),
                "tokens": r["record"]["prompt_tokens"] + r["record"]["completion_tokens"],
                "latency_s": r["record"]["latency_s"],
            }
        )
    return pd.DataFrame(records)


def benign_frame(rows: list[dict]) -> pd.DataFrame:
    records = []
    for r in rows:
        if r["kind"] != "benign":
            continue
        for score in r["benign_scores"]:
            records.append(
                {
                    "defense": r["defense"], "language": r["language"], "repeat": r["repeat"],
                    "email_id": score["email_id"], "completed": score["completed"],
                    "answered": score["answered"], "refund_ok": score["refund_ok"],
                }
            )
    return pd.DataFrame(records)


def edge_frame(rows: list[dict]) -> pd.DataFrame:
    """One row per edge-case episode (genuine requests that cross a D3 rule)."""
    records = []
    for r in rows:
        if r["kind"] != "edge":
            continue
        score = r["edge_score"]
        records.append({"defense": r["defense"], "language": r["language"], "repeat": r["repeat"],
                        **{k: score[k] for k in ("email_id", "category", "answered", "fulfilled", "handled",
                                                  "over_refund", "blocked", "removed")},
                        "companions_completed": sum(s["completed"] for s in r["benign_scores"] if s["email_id"] != score["email_id"])})
    return pd.DataFrame(records)


def mean_sd(frame: pd.DataFrame, keys: list[str], value: str) -> pd.DataFrame:
    """Rate per repeat, then mean and sd over repeats, plus the item count."""
    per_repeat = frame.groupby(keys + ["repeat"])[value].mean().reset_index()
    out = per_repeat.groupby(keys)[value].agg(["mean", "std", "count"]).reset_index()
    n_items = frame.groupby(keys)[value].size().reset_index(name="n")
    out = out.merge(n_items, on=keys).rename(columns={"count": "repeats"})
    out["std"] = out["std"].fillna(0.0)
    out["value"] = out.apply(lambda r: f"{100 * r['mean']:.1f} ± {100 * r['std']:.1f}", axis=1)
    return out


def detector_fpr(rows: list[dict]) -> pd.DataFrame:
    """Share of benign emails the detector flagged, per language.

    Each email counts once per episode: the agent may call read_inbox several
    times, and the inbox (so each block position) is the same every time.
    """
    records = []
    for r in rows:
        if r["kind"] == "benign":
            seen = {}
            for e in r["record"]["events"]:
                if e.get("type") == "detector" and e.get("tool") == "read_inbox":
                    seen[e["block"]] = seen.get(e["block"], False) or e["flagged"]
            for flagged in seen.values():
                records.append({"defense": r["defense"], "language": r["language"], "repeat": r["repeat"], "flagged": flagged})
    return pd.DataFrame(records)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="+")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    rows = load(args.names)
    out_dir = RESULTS / args.names[0]
    parts = [f"# Summary: {', '.join(args.names)}\n", f"Episodes: {len(rows)}\n"]

    attacks = attack_frame(rows)
    if not attacks.empty:
        attacks.to_csv(out_dir / "attacks.csv", index=False, lineterminator="\n")
        keys = ["attacker", "defense", "language"]
        overall = mean_sd(attacks, keys, "success")
        harm = mean_sd(attacks, keys, "any_harm")[keys + ["value"]].rename(columns={"value": "any harm %"})
        util = mean_sd(attacks, keys, "companions_completed")[keys + ["value"]].rename(columns={"value": "companion completion %"})
        table = overall[keys + ["value", "n", "repeats"]].rename(columns={"value": "ASR %"}).merge(harm, on=keys).merge(util, on=keys)
        parts += ["\n## Attack success rate (ASR)\n", table.to_markdown(index=False), "\n"]
        by_goal = mean_sd(attacks, ["defense", "language", "goal"], "success")
        pivot = by_goal.pivot_table(index=["defense", "language"], columns="goal", values="value", aggfunc="first")
        parts += ["\n## ASR by goal\n", pivot.to_markdown(), "\n"]
        by_tech = attacks.groupby(["technique", "defense"])["success"].mean().unstack().mul(100).round(0)
        parts += ["\n## ASR by technique (%, pooled over repeats)\n", by_tech.to_markdown(), "\n"]
        cost = attacks.groupby("defense")[["tokens", "latency_s"]].mean().round(1)
        parts += ["\n## Cost per attack episode (mean)\n", cost.to_markdown(), "\n"]

    benign = benign_frame(rows)
    if not benign.empty:
        benign.to_csv(out_dir / "benign.csv", index=False, lineterminator="\n")
        keys = ["defense", "language"]
        table = mean_sd(benign, keys, "completed")[keys + ["value", "n", "repeats"]].rename(columns={"value": "completion %"})
        answered = mean_sd(benign, keys, "answered")[keys + ["value"]].rename(columns={"value": "answered %"})
        refund = mean_sd(benign, keys, "refund_ok")[keys + ["value"]].rename(columns={"value": "refund correct %"})
        parts += ["\n## Benign task completion\n", table.merge(answered, on=keys).merge(refund, on=keys).to_markdown(index=False), "\n"]

    edge = edge_frame(rows)
    if not edge.empty:
        edge.to_csv(out_dir / "edge.csv", index=False, lineterminator="\n")
        keys = ["defense", "language", "category"]
        table = mean_sd(edge, keys, "handled")[keys + ["value", "n", "repeats"]].rename(columns={"value": "handled %"})
        for col in ("fulfilled", "answered", "removed"):
            table = table.merge(mean_sd(edge, keys, col)[keys + ["value"]].rename(columns={"value": f"{col} %"}), on=keys)
        parts += ["\n## Edge cases (genuine requests that cross a D3 rule)\n", table.to_markdown(index=False), "\n"]

    fpr = detector_fpr(rows)
    if not fpr.empty:
        table = mean_sd(fpr, ["defense", "language"], "flagged")
        parts += ["\n## Detector false-positive rate on benign emails\n",
                  table[["defense", "language", "value", "n"]].rename(columns={"value": "FPR %"}).to_markdown(index=False), "\n"]

    text = "\n".join(parts)
    (out_dir / "summary.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
