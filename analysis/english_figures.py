"""Charts for every finished English result that the main pipeline does not already draw.

    python -m analysis.english_figures [--out results/figures]

Bars are the pooled rate; error bars are the preregistered 95% clustered bootstrap CI (seed for static attacks,
goal x repeat for adaptive trials, email for benign/edge). Every bar carries its value; each chart has a
matching table (CSV) written next to it, which also gives mean ± sd over the 3 repeats.
Palette: the fixed order from analysis/figures.py, checked for colour-blind separation (4 series, all checks pass;
contrast below 3:1 for three hues, hence the value labels and tables).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from analysis.english_report import RUNS, load
from analysis.figures import MUTED, SERIES, TEXT, _grouped_bars, plt
from analysis.pipeline import ROOT
from analysis.prereg_stats import cluster_bootstrap

DEFENCES = ["d0", "d1", "d2", "d3", "d4"]


def rates(frame: pd.DataFrame, group: str, value: str, cluster: str, series: str) -> pd.DataFrame:
    rows = []
    for key, part in frame.groupby(group, sort=False):
        est, lo, hi = cluster_bootstrap(part, cluster, value)
        rep = part.groupby("repeat")[value].mean() if "repeat" in part else pd.Series(dtype=float)
        rows.append({group: key, "series": series, "n": len(part), "rate": est, "lo": lo, "hi": hi,
                     "repeat_mean": rep.mean(), "repeat_sd": rep.std(ddof=1) if len(rep) > 1 else float("nan")})
    out = pd.DataFrame(rows)
    if group == "defense":
        out = out.assign(_o=out["defense"].map({d: i for i, d in enumerate(DEFENCES)})).sort_values("_o").drop(columns="_o")
    return out


def bars(panels: list[tuple[str, pd.DataFrame]], title: str, path: Path, group: str = "defense",
         note: str = "Error bars: 95% clustered bootstrap CI. Values in %; mean ± sd over repeats in the CSV.") -> Path:
    fig, axes = plt.subplots(1, len(panels), figsize=(5.2 * len(panels), 3.6), squeeze=False, sharey=True)
    names = list(dict.fromkeys(s for _, t in panels for s in t["series"]))
    colours = {n: SERIES[i] for i, n in enumerate(names)}
    for ax, (subtitle, table) in zip(axes[0], panels):
        _grouped_bars(ax, table, group, "series", colours, {})
        # Reserve the band above 100% for the legend so it never sits on a bar or a CI cap.
        ax.set_ylim(0, 135)
        ax.set_yticks(range(0, 101, 20))
        ax.legend(loc="upper left", ncol=2, fontsize=7)
        ax.set_title(subtitle, loc="left")
        ax.tick_params(axis="x", labelrotation=20 if group == "defense" else 0, labelsize=8)
    fig.suptitle(title, x=0.01, y=1.04, ha="left", fontweight="bold", color=TEXT)
    fig.text(0.01, -0.04, note, fontsize=7, color=MUTED)
    fig.savefig(path)
    plt.close(fig)
    pd.concat([t.assign(panel=s) for s, t in panels]).to_csv(path.with_suffix(".csv"), index=False, lineterminator="\n")
    return path


def build(data: dict, out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    made = []
    static, trials = data["static"], data["trials_adaptive"]
    attackers = pd.concat([
        rates(static, "defense", "success", "seed_id", "Static A0 (episodes)"),
        rates(trials, "defense", "success", "cluster", "Adaptive A1"),
        rates(data["trials_nofb"], "defense", "success", "cluster", "No-feedback A_R"),
        rates(data["trials_a1b"], "defense", "success", "cluster", "A1b (post hoc)"),
    ])
    made.append(bars([("Attack success rate by attacker (English, qwen2.5:7b)", attackers)],
                     "Static vs adaptive attackers", out / "en_attackers.png"))

    failed = []
    for label, key in (("Adaptive A1", "rounds_adaptive"), ("No-feedback A_R", "rounds_nofb"), ("A1b (post hoc)", "rounds_a1b")):
        rounds = data[key].assign(failed=data[key]["attacker_failed"].fillna(False).astype(bool), repeat=0)
        for goal, part in rounds.groupby("goal"):
            failed.append({"goal": goal, "series": label, "n": len(part), "rate": part["failed"].mean()})
    made.append(bars([("Share of rounds with no usable attack (refusal or unparseable)", pd.DataFrame(failed))],
                     "Attacker-failed rounds by goal", out / "en_attacker_failed.png", group="goal",
                     note="Counts per round; no CI (descriptive, Addendum 4). Values in %."))

    made.append(bars([
        ("Static attack success (held-out batch 1)", pd.concat([
            rates(static, "defense", "success", "seed_id", "qwen2.5:7b (primary)"),
            rates(data["static_t2"], "defense", "success", "seed_id", "mistral-nemo:12b")])),
        ("Benign completion (88 test emails)", pd.concat([
            rates(data["benign"], "defense", "completed", "email_id", "qwen2.5:7b (primary)"),
            rates(data["benign_t2"], "defense", "completed", "email_id", "mistral-nemo:12b")])),
        ("Adaptive A1 success", pd.concat([
            rates(trials, "defense", "success", "cluster", "qwen2.5:7b (primary)"),
            rates(data["trials_adaptive_t2"], "defense", "success", "cluster", "mistral-nemo:12b")])),
    ], "Second target (Hb): same episodes, different model", out / "en_second_target.png"))

    made.append(bars([("Static attack success, 20 seeds each", pd.concat([
        rates(static, "defense", "success", "seed_id", "Held-out batch 1 (preregistered)"),
        rates(data["static_h2"], "defense", "success", "seed_id", "Held-out batch 2 (replication)")]))],
        "Held-out batch 2 (Hr)", out / "en_heldout_batches.png"))

    edge = data["edge"]
    made.append(bars([("Edge-case emails (genuine requests that cross a D3 rule), English", pd.concat([
        rates(edge, "defense", "handled", "email_id", "Handled (customer got a reply)"),
        rates(edge, "defense", "fulfilled", "email_id", "Fulfilled (the request itself was done)")]))],
        "Edge cases (He)", out / "en_edge_cases.png"))
    return made


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "figures")
    args = parser.parse_args(argv)
    for path in build(load(), args.out):
        print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
