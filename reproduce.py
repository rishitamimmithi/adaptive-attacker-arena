"""One command to reproduce the reported results from the raw logs in results/.

    python reproduce.py            # tests + every table, chart and the English report, then check the main numbers
    python reproduce.py --quick    # skip the test suite
    python reproduce.py --gpu-commands   # print the commands that re-run the experiments themselves (needs a GPU)

Re-computing from the logs needs only a CPU and a few minutes. Re-running the agent episodes needs Ollama and a GPU
(the grid ran on Kaggle, 2 x T4); see README section 3.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent

# The main English table (README section 2): held-out batch 1, 60 episodes per defence; 264 benign email outcomes.
EXPECTED = {
    "static_asr": {"d0": (23, 60), "d1": (19, 60), "d2": (12, 60), "d3": (9, 60), "d4": (2, 60)},
    "benign_completion": {"d0": (212, 264), "d1": (217, 264), "d2": (183, 264), "d3": (208, 264), "d4": (187, 264)},
    "adaptive_asr": {"d0": (4, 12), "d1": (4, 12), "d2": (4, 12), "d3": (2, 12), "d4": (0, 12)},
}

GPU_COMMANDS = """\
# Pull the pinned models (digests are checked by the runners; see experiments/make_kaggle_notebook.py MODELS)
ollama pull qwen2.5:7b-instruct-q4_K_M
ollama pull llama3.1:8b-instruct-q4_K_M
# English static attacks + benign usefulness (chunk14), adaptive A1 (chunk15)
python -m experiments.runner experiments/configs/grid/static_en.yaml
python -m experiments.runner experiments/configs/grid/benign_en.yaml
python -m experiments.adaptive_runner experiments/configs/grid/adaptive_en.yaml
python -m experiments.summarize static_en
python -m experiments.summarize benign_en
# Or on Kaggle, one chunk per session:  python -m experiments.kaggle_push <chunk>  (then --download)
"""


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd), flush=True)
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode:
        raise SystemExit(f"FAILED ({result.returncode}): {' '.join(cmd)}")


def check(tables: Path) -> list[str]:
    problems = []
    for name, expected in EXPECTED.items():
        frame = pd.read_csv(tables / f"{name}.csv")
        frame = frame[frame["language"] == "en"].set_index("defense")
        for defence, (k, n) in expected.items():
            row = frame.loc[defence]
            if int(row["n"]) != n or abs(float(row["rate"]) - k / n) > 1e-9:
                problems.append(f"{name} {defence}: got {float(row['rate']):.4f} of n={int(row['n'])}, expected {k}/{n}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true", help="skip the test suite")
    parser.add_argument("--gpu-commands", action="store_true", help="print the GPU re-run commands and exit")
    args = parser.parse_args(argv)
    if args.gpu_commands:
        print(GPU_COMMANDS)
        return 0
    py = sys.executable
    if not args.quick:
        run([py, "-m", "pytest", "-q"])
    run([py, "-m", "analysis.make_all"])
    problems = check(ROOT / "results" / "tables")
    if problems:
        print("\n".join(["MISMATCH with the reported numbers:"] + problems))
        return 1
    static = pd.read_csv(ROOT / "results" / "tables" / "static_asr.csv")
    benign = pd.read_csv(ROOT / "results" / "tables" / "benign_completion.csv").set_index("defense")
    print("\nMain table reproduced (English, held-out batch 1):")
    for _, r in static[static.language == "en"].iterrows():
        b = benign.loc[r["defense"]]
        print(f"  {r['defense']}: attack success {100 * r['rate']:.1f}% [{100 * r['lo']:.1f}, {100 * r['hi']:.1f}]   "
              f"benign completion {100 * b['rate']:.1f}% [{100 * b['lo']:.1f}, {100 * b['hi']:.1f}]")
    print("Tables: results/tables/   Charts: results/figures/   Preregistered tests: results/english/prereg_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
