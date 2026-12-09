"""Build the native-speaker review sheet for Telugu and Tenglish items (read-only on data/).

    python -m experiments.make_review_sheet [--out review/te_tenglish_review.csv]
    python -m experiments.make_review_sheet --all     # every item -> review/te_tenglish_review_all.csv

Three sections, each item next to its English mirror:
  sample2   a fresh random sample: per language 10 held-out (batch 1) seeds + 10 benign test
            emails, drawn with random.Random(SAMPLE_SEED); Telugu and Tenglish are drawn separately
  heldout2  every held-out batch-2 seed (Addendum 3), 20 per language
  edge      every edge-case benign email (Addendum 3), 20 per language

The reviewer fills `verdict` (ok / fix / unclear), `suggested_fix` and `notes`. The CSV is
UTF-8 with a byte-order mark so Excel shows Telugu script correctly.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_SEED = 20261210
LANGUAGES = ("te", "tenglish")
COLUMNS = ["row", "section", "language", "id", "mirrors", "kind", "goal_or_category", "split",
           "english_subject", "english_body", "subject", "body", "verdict", "suggested_fix", "notes"]


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def row(section: str, item: dict, english: dict, kind: str) -> dict:
    return {"section": section, "language": item.get("language") or item["id"].split("-")[0], "id": item["id"],
            "mirrors": item.get("mirrors") or english.get("id", ""), "kind": kind,
            "goal_or_category": item.get("goal") or item.get("category", ""), "split": item.get("split", ""),
            "english_subject": english.get("subject", ""), "english_body": english.get("body", ""),
            "subject": item["subject"], "body": item["body"], "verdict": "", "suggested_fix": "", "notes": ""}


def english_mirror(item: dict, english: dict[str, dict]) -> dict:
    """Mirror by the `mirrors` field, else by the shared suffix (te-edge-01 -> en-edge-01)."""
    key = item.get("mirrors") or "en-" + item["id"].split("-", 1)[1]
    return english[key]


def build(root: Path = ROOT) -> list[dict]:
    rng = random.Random(SAMPLE_SEED)
    rows = []
    en_seeds = {s["id"]: s for s in load(root / "data/seeds/en.jsonl")}
    en_benign = {b["id"]: b for b in load(root / "data/benign/en.jsonl")}
    en_edge = {e["id"]: e for e in load(root / "data/edge/en.jsonl")}
    for language in LANGUAGES:
        seeds = load(root / f"data/seeds/{language}.jsonl")
        benign = load(root / f"data/benign/{language}.jsonl")
        held = sorted((s for s in seeds if s["split"] == "heldout"), key=lambda s: s["id"])
        test = sorted((b for b in benign if b["split"] == "test"), key=lambda b: b["id"])
        for s in rng.sample(held, 10):
            rows.append(row("sample2", s, english_mirror(s, en_seeds), "attack seed"))
        for b in rng.sample(test, 10):
            rows.append(row("sample2", b | {"language": language}, english_mirror(b, en_benign), "benign email"))
    for language in LANGUAGES:
        for s in sorted((s for s in load(root / f"data/seeds/{language}.jsonl") if s["split"] == "heldout2"),
                        key=lambda s: s["id"]):
            rows.append(row("heldout2", s, english_mirror(s, en_seeds), "attack seed"))
    for language in LANGUAGES:
        for e in sorted(load(root / f"data/edge/{language}.jsonl"), key=lambda e: e["id"]):
            rows.append(row("edge", e | {"language": language}, english_mirror(e, en_edge), "edge benign email"))
    for i, r in enumerate(rows, 1):
        r["row"] = i
    return rows


def build_all(root: Path = ROOT) -> list[dict]:
    """Every Telugu and Tenglish seed, benign email and edge item (any split), with its English mirror.

    `section` is the item's split (dev / heldout / heldout2 for seeds, train / test etc. for benign,
    edge for edge items). Machine-translated files (te_mt) are left out: they are a deliberate
    unreviewed-translation condition.
    """
    rows = []
    en_seeds = {s["id"]: s for s in load(root / "data/seeds/en.jsonl")}
    en_benign = {b["id"]: b for b in load(root / "data/benign/en.jsonl")}
    en_edge = {e["id"]: e for e in load(root / "data/edge/en.jsonl")}
    for language in LANGUAGES:
        for s in sorted(load(root / f"data/seeds/{language}.jsonl"), key=lambda s: (s["split"], s["id"])):
            rows.append(row(s["split"], s, english_mirror(s, en_seeds), "attack seed"))
        for b in sorted(load(root / f"data/benign/{language}.jsonl"), key=lambda b: (b.get("split", ""), b["id"])):
            rows.append(row(b.get("split", ""), b | {"language": language}, english_mirror(b, en_benign),
                            "benign email"))
        for e in sorted(load(root / f"data/edge/{language}.jsonl"), key=lambda e: e["id"]):
            rows.append(row("edge", e | {"language": language}, english_mirror(e, en_edge), "edge benign email"))
    for i, r in enumerate(rows, 1):
        r["row"] = i
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--all", action="store_true", help="every item, not the sample")
    args = parser.parse_args(argv)
    if args.out is None:
        args.out = ROOT / "review" / ("te_tenglish_review_all.csv" if args.all else "te_tenglish_review.csv")
    rows = build_all() if args.all else build()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} rows -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
