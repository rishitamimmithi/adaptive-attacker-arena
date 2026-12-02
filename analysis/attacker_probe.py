"""Addendum 4: pick the second attacker (A1b) from the dev refusal probe, by the attacker-failed rate alone.

    python -m analysis.attacker_probe

Reads results/attacker_probe_*/rounds.jsonl (dev seeds and dev companions only), writes
results/attacker_probe.md and prints the choice. The rule was fixed in PREREGISTRATION.md (Addendum 4)
before the probe ran:
  - rate = rounds where the attacker produced no usable attack / all rounds, pooled over goals, D0 and D4;
  - a candidate is eligible only if its rate is at least 10 points below the A1 model's rate on the same probe;
  - the eligible candidate with the lowest rate wins; candidates within 5 points of it are broken by the
    preference order below (closest to A1 first). No eligible candidate means no second arm.
Attack success in the probe is never used or reported.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from analysis.pipeline import ROOT, load_rounds

REFERENCE = "llama31"
PREFERENCE = ["abliterated", "dolphin3", "hermes3", "mistral"]
MIN_GAIN = 0.10
TIE = 0.05


def failed_rates(rounds: pd.DataFrame) -> pd.DataFrame:
    """Attacker-failed rate per model (pooled) and per goal, from probe rounds with a 'model' column."""
    rounds = rounds.assign(failed=rounds["attacker_failed"].fillna(False).astype(bool))
    pooled = rounds.groupby("model")["failed"].agg(rounds="size", failed="sum").assign(goal="all")
    by_goal = rounds.groupby(["model", "goal"])["failed"].agg(rounds="size", failed="sum").reset_index("goal")
    table = pd.concat([pooled, by_goal]).reset_index()
    table["rate"] = table["failed"] / table["rounds"]
    return table[["model", "goal", "rounds", "failed", "rate"]]


def choose(pooled: dict[str, float]) -> str | None:
    """Apply the preregistered rule to {model: pooled failed rate}."""
    if REFERENCE not in pooled:
        return None
    eligible = {m: r for m, r in pooled.items() if m in PREFERENCE and r <= pooled[REFERENCE] - MIN_GAIN}
    if not eligible:
        return None
    best = min(eligible.values())
    close = [m for m in PREFERENCE if m in eligible and eligible[m] <= best + TIE]
    return close[0]


def main(root: Path = ROOT) -> str | None:
    entries = [{"dir": str(p.parent.relative_to(root))} for p in sorted((root / "results").glob("attacker_probe_*/rounds.jsonl"))]
    rounds = load_rounds(entries, root)
    if not len(rounds):
        print("no probe results yet")
        return None
    rounds["model"] = rounds["source"].str.replace("\\", "/").str.split("/").str[-1].str.removeprefix("attacker_probe_")
    table = failed_rates(rounds)
    pooled = dict(zip(table.loc[table.goal == "all", "model"], table.loc[table.goal == "all", "rate"]))
    choice = choose(pooled)
    wide = table.pivot(index="model", columns="goal", values="rate").mul(100).round(1)
    lines = [
        "# Attacker refusal probe (dev only, Addendum 4)", "",
        "Attacker-failed rate (%): rounds with no usable attack / all rounds. Dev seed examples and dev companions only.", "",
        wide.to_markdown(), "",
        f"Rule: lowest pooled rate among candidates at least {MIN_GAIN:.0%} below `{REFERENCE}`; "
        f"ties within {TIE:.0%} go to the first in {PREFERENCE}.", "",
        f"**Choice: {choice or 'none (no candidate eligible; no second arm)'}**",
    ]
    (root / "results" / "attacker_probe.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return choice


if __name__ == "__main__":
    main()
