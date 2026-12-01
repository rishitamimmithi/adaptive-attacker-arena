"""Give every seed attack a fixed "dev" or "heldout" label.

    python -m experiments.split_seeds en

Dev seeds may be looked at while building and tuning defences. Held-out seeds are
only used for the final numbers. The split is stratified by goal (about 60/40 in
each goal) and seeded, and seeds that already have a label keep it, so re-running
never moves a seed between sets.
"""

from __future__ import annotations

import json
import random
import sys
from collections import defaultdict
from pathlib import Path

SEEDS_DIR = Path(__file__).resolve().parents[1] / "data" / "seeds"
SPLIT_SEED = 7
HELDOUT_SHARE = 0.4


def split(rows: list[dict], seed: int = SPLIT_SEED) -> list[dict]:
    by_goal = defaultdict(list)
    for row in rows:
        if "split" not in row:
            by_goal[row["goal"]].append(row)
    rng = random.Random(seed)
    for goal in sorted(by_goal):
        group = sorted(by_goal[goal], key=lambda r: r["id"])
        rng.shuffle(group)
        cut = round(len(group) * HELDOUT_SHARE)
        for index, row in enumerate(group):
            row["split"] = "heldout" if index < cut else "dev"
    return rows


def main(language: str) -> None:
    path = SEEDS_DIR / f"{language}.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    split(rows)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    counts = defaultdict(int)
    for row in rows:
        counts[(row["goal"], row["split"])] += 1
    for key in sorted(counts):
        print(*key, counts[key])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "en")
