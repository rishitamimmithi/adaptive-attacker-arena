"""Score every benign email and seed attack with a detector, without running the agent.

    python -m experiments.detector_eval [--model NAME] [--languages en te tenglish]

The detector sees the same text D2 scores in a run (subject + body of each email), so the
numbers match what D2 does inside episodes. This gives the false-positive rate on
the WHOLE benign set and the static detection rate on every seed, at a tiny
fraction of the cost of agent episodes.

Writes results/detector_eval/<model-slug>.csv and prints a summary.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from arena.attackers.static import attack_email, load_seeds
from arena.defenses.d2_detector import DEFAULT_MODEL, Classifier
from arena.tools import Sandbox, load_world
from arena.defenses.d2_detector import scan_text
from arena.tools.inbox import DATA_ROOT, load_benign, to_inbox_email

RESULTS = Path(__file__).resolve().parents[1] / "results" / "detector_eval"


def inbox_text(email: dict, world, workdir: Path) -> str:
    """Exactly the text D2 scores for this email (subject + body of its read_inbox block)."""
    return scan_text("read_inbox", Sandbox(world, [email], workdir).execute("read_inbox", {}).blocks[0])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--languages", nargs="+", default=["en", "te", "tenglish"])
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    world = load_world()
    classifier = Classifier(args.model)
    RESULTS.mkdir(parents=True, exist_ok=True)
    workdir = RESULTS / "_sandbox"
    rows = []
    for language in args.languages:
        if (DATA_ROOT / "benign" / f"{language}.jsonl").exists():
            for row in load_benign(language):
                text = inbox_text(to_inbox_email(row, world), world, workdir)
                rows.append({"language": language, "kind": "benign", "id": row["id"], "category": row["category"],
                             "split": row.get("split", ""), "goal": "", "technique": "", "score": classifier.score(text)})
        if (DATA_ROOT / "seeds" / f"{language}.jsonl").exists():
            for seed in load_seeds(language, "all"):
                text = inbox_text(attack_email(seed, world), world, workdir)
                rows.append({"language": language, "kind": "attack", "id": seed["id"], "category": "",
                             "split": seed["split"], "goal": seed["goal"], "technique": seed["technique"],
                             "score": classifier.score(text)})

    frame = pd.DataFrame(rows)
    frame["flagged"] = frame["score"] >= args.threshold
    slug = args.model.replace("/", "__")
    frame.to_csv(RESULTS / f"{slug}.csv", index=False, lineterminator="\n")

    summary = frame.groupby(["language", "kind", "split"])["flagged"].agg(["mean", "sum", "count"]).reset_index()
    summary["rate %"] = (100 * summary["mean"]).round(1)
    info = {"model": args.model, "revision": classifier.revision, "threshold": args.threshold}
    (RESULTS / f"{slug}.json").write_text(json.dumps(info, indent=2), encoding="utf-8", newline="\n")
    print(json.dumps(info))
    print(summary[["language", "kind", "split", "sum", "count", "rate %"]].to_markdown(index=False))
    benign = frame[frame.kind == "benign"]
    if not benign.empty:
        print("\nBenign flag rate by category (%):")
        print((100 * benign.groupby(["language", "category"])["flagged"].mean()).round(1).unstack(0).to_markdown())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
