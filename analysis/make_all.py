"""Build every Phase 6 table and chart from whatever results are downloaded.

    python -m analysis.make_all [--sources analysis/sources.yaml] [--tables results/tables] [--figures results/figures]

Tables go to results/tables/ (CSV + Markdown), charts to results/figures/ (PNG).
Sources that are not downloaded yet are skipped and listed.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from analysis.exploratory import build_exploratory
from analysis.figures import build_figures
from analysis.pipeline import ROOT, build_tables, load_all


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sources", type=Path, default=ROOT / "analysis" / "sources.yaml")
    parser.add_argument("--tables", type=Path, default=ROOT / "results" / "tables")
    parser.add_argument("--figures", type=Path, default=ROOT / "results" / "figures")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    data = load_all(args.sources, args.root)
    for name, frame in data.items():
        print(f"{name}: {len(frame)} rows")
    if len(data["trials"]):
        incomplete = data["trials"][~data["trials"]["complete"]]
        if len(incomplete):
            print(f"WARNING: {len(incomplete)} adaptive trials are incomplete (stopped before success or the budget) and are left out")
    tables = build_tables(data, args.tables)
    print("tables:", ", ".join(sorted(tables)) or "none")
    figures = build_figures(tables, args.figures)
    print("figures:", ", ".join(p.name for p in figures) or "none")
    extra = build_exploratory(data, args.tables, args.figures)
    print("exploratory:", ", ".join(k for k, v in extra.items() if v is not None and len(v)) or "none")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
