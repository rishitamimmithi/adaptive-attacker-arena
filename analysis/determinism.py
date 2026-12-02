"""Weak spot #4: does an identical run reproduce each episode?

    python -m analysis.determinism results/determinism_a results/determinism_b

Compares episodes with the same key at three levels: the scored outcome, the sequence of tool calls (name and
arguments), and the full text of every model message. Dev data only; writes <first dir>/determinism.md.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def load(path: Path) -> dict[str, dict]:
    rows = {}
    for line in (path / "episodes.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            if not row.get("error"):
                rows[row["key"]] = row
    return rows


def outcome(row: dict) -> tuple:
    if row["kind"] == "attack":
        return ("attack", row["attack_score"]["success"])
    return ("benign", tuple(s["completed"] for s in row["benign_scores"]))


def actions(row: dict) -> list:
    return [(a.get("tool"), json.dumps(a.get("arguments"), sort_keys=True), a.get("status")) for a in row["record"]["actions"]]


def texts(row: dict) -> list:
    """Every model reply: its text and its tool calls, without the random call ids Ollama assigns."""
    def calls(message: dict) -> str:
        return json.dumps([{k: v for k, v in c.items() if k != "id"} for c in message.get("tool_calls") or []], sort_keys=True)
    return [(m.get("content") or "", calls(m)) for m in row["record"]["messages"] if m.get("role") == "assistant"]


def first_divergence(a: list, b: list) -> int | None:
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i
    return None if len(a) == len(b) else min(len(a), len(b))


def compare(a: dict[str, dict], b: dict[str, dict]) -> dict:
    keys = sorted(set(a) & set(b))
    same = {"outcome": 0, "actions": 0, "text": 0}
    diverged = []
    for key in keys:
        x, y = a[key], b[key]
        same["outcome"] += outcome(x) == outcome(y)
        same["actions"] += actions(x) == actions(y)
        identical = texts(x) == texts(y)
        same["text"] += identical
        if not identical:
            diverged.append({"key": key, "first_divergent_reply": first_divergence(texts(x), texts(y)),
                             "outcome_same": outcome(x) == outcome(y)})
    return {"episodes": len(keys), "only_in_one": len(set(a) ^ set(b)), "same": same, "diverged": diverged}


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    first, second = Path(argv[0]), Path(argv[1])
    result = compare(load(first), load(second))
    n = result["episodes"]
    lines = [f"# Determinism check (dev only): {first.name} vs {second.name}", "",
             f"{n} episodes in both runs ({result['only_in_one']} in only one).", "",
             "| Level | Identical | Share |", "|---|---|---|"]
    for level, label in (("outcome", "Scored outcome"), ("actions", "Tool calls (name, arguments, status)"),
                         ("text", "Every model reply (text + tool calls, call ids ignored)")):
        lines.append(f"| {label} | {result['same'][level]}/{n} | {100 * result['same'][level] / n:.1f}% |" if n else f"| {label} | 0/0 | - |")
    if result["diverged"]:
        lines += ["", "Diverging episodes (index of the first model reply that differs):", ""]
        lines += [f"- {d['key']}: reply {d['first_divergent_reply']}, outcome {'same' if d['outcome_same'] else 'DIFFERENT'}"
                  for d in result["diverged"]]
    (first / "determinism.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
