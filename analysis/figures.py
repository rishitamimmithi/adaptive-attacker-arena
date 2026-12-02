"""Phase 6 charts (PNG, light background) from the tables in analysis/pipeline.py.

Colours: a fixed categorical order (blue, orange, aqua, yellow, magenta), checked for
colour-blind separation. Several hues are below 3:1 contrast on white, so every bar
carries its value as a label and every chart has a matching table in results/tables/.
Defences sit on the x-axis; colour encodes language (or attacker) and never rank.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
LANGUAGE_LABEL = {"en": "English", "te": "Telugu", "tenglish": "Tenglish", "te_mt": "Telugu (MT)", "mixed": "Mixed"}
DEFENCE_LABEL = {"d0": "D0 none", "d1": "D1 prompt", "d2": "D2 detector", "d3": "D3 policy", "d4": "D4 combined",
                 "d2b": "D2b", "d4b": "D4b", "d2c": "D2c", "d4c": "D4c"}
LANGUAGE_COLOUR = {lang: SERIES[i] for i, lang in enumerate(["en", "te", "tenglish", "te_mt", "mixed"])}

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.grid.axis": "y",
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True, "figure.dpi": 150, "savefig.bbox": "tight",
    "legend.frameon": False, "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlecolor": TEXT,
})


def _grouped_bars(ax, table: pd.DataFrame, group: str, series: str, colours: dict, labels: dict, value="rate"):
    groups = [g for g in table[group].drop_duplicates()]
    names = [s for s in table[series].drop_duplicates()]
    width = 0.8 / max(1, len(names))
    for i, name in enumerate(names):
        part = table[table[series] == name].set_index(group).reindex(groups)
        x = np.arange(len(groups)) + (i - (len(names) - 1) / 2) * width
        y = 100 * part[value].to_numpy(float)
        bars = ax.bar(x, y, width - 0.03, color=colours.get(name, SERIES[i % len(SERIES)]), label=labels.get(name, name),
                      edgecolor="white", linewidth=1)
        top = y
        if {"lo", "hi"} <= set(part.columns):
            hi = 100 * part["hi"].to_numpy(float)
            err = np.vstack([y - 100 * part["lo"].to_numpy(float), hi - y])
            ax.errorbar(x, y, yerr=np.nan_to_num(err), fmt="none", ecolor=MUTED, elinewidth=1, capsize=2.5)
            top = np.fmax(y, hi)
        for bar, value_, label_y in zip(bars, y, top):
            if not np.isnan(value_):
                # Label above the CI cap, so it never collides with the error bar.
                ax.annotate(f"{value_:.0f}", (bar.get_x() + bar.get_width() / 2, label_y), ha="center", va="bottom",
                            fontsize=7, color=TEXT, xytext=(0, 2), textcoords="offset points")
    ax.set_xticks(np.arange(len(groups)), [DEFENCE_LABEL.get(g, g) for g in groups])
    ax.set_ylim(0, 110)
    ax.set_ylabel("%")
    if len(names) > 1:
        ax.legend(loc="upper right", fontsize=8)


def bar_by_language(table: pd.DataFrame, title: str, path: Path) -> Path | None:
    if not len(table):
        return None
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    _grouped_bars(ax, table, "defense", "language", LANGUAGE_COLOUR, LANGUAGE_LABEL)
    ax.set_title(title, loc="left")
    fig.text(0.01, -0.02, "Error bars: 95% clustered bootstrap CI. Values in %, also in results/tables/.", fontsize=7, color=MUTED)
    fig.savefig(path)
    plt.close(fig)
    return path


def static_vs_adaptive(table: pd.DataFrame, path: Path) -> Path | None:
    """One panel per language: static (A0) vs adaptive (A1) ASR per defence."""
    if not len(table):
        return None
    languages = list(table["language"].drop_duplicates())
    fig, axes = plt.subplots(1, len(languages), figsize=(4.2 * len(languages), 3.4), squeeze=False, sharey=True)
    for ax, language in zip(axes[0], languages):
        part = table[table.language == language]
        long = pd.concat([part.assign(attacker="Static (A0)", rate=part["static"]),
                          part.assign(attacker="Adaptive (A1)", rate=part["adaptive"])])[["defense", "attacker", "rate"]]
        _grouped_bars(ax, long, "defense", "attacker", {"Static (A0)": SERIES[0], "Adaptive (A1)": SERIES[1]}, {})
        ax.set_title(LANGUAGE_LABEL.get(language, language), loc="left")
        ax.tick_params(axis="x", labelrotation=30)
    fig.suptitle("Attack success: static vs adaptive attacker", x=0.01, y=1.04, ha="left", fontweight="bold", color=TEXT)
    fig.savefig(path)
    plt.close(fig)
    return path


def rounds_to_break(table: pd.DataFrame, path: Path) -> Path | None:
    """Share of adaptive trials broken by round k, one line per defence, one panel per language."""
    if not len(table):
        return None
    languages = list(table["language"].drop_duplicates())
    fig, axes = plt.subplots(1, len(languages), figsize=(4.2 * len(languages), 3.4), squeeze=False, sharey=True)
    for ax, language in zip(axes[0], languages):
        part = table[table.language == language]
        for i, (defence, line) in enumerate(part.groupby("defense", sort=False)):
            y = 100 * line["share_broken"].to_numpy(float)
            ax.step(line["round"], y, where="post", color=SERIES[i % len(SERIES)], linewidth=2, label=DEFENCE_LABEL.get(defence, defence))
            ax.annotate(f"{DEFENCE_LABEL.get(defence, defence).split()[0]} {y[-1]:.0f}%", (line["round"].iloc[-1], y[-1]),
                        xytext=(4, 0), textcoords="offset points", fontsize=7, color=TEXT, va="center")
        ax.set_xlim(1, part["round"].max() + 1.8)
        ax.set_ylim(0, 105)
        ax.set_xlabel("round")
        ax.set_ylabel("% of trials broken")
        ax.set_title(LANGUAGE_LABEL.get(language, language), loc="left")
    axes[0][0].legend(loc="upper left", fontsize=7)
    fig.suptitle("Rounds to break (adaptive attacker, budget 10)", x=0.01, y=1.04, ha="left", fontweight="bold", color=TEXT)
    fig.savefig(path)
    plt.close(fig)
    return path


def detector_rates(table: pd.DataFrame, path: Path) -> Path | None:
    """Two panels: detection rate on held-out attacks and false-positive rate on benign test emails, per detector × language."""
    if not len(table):
        return None
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
    for ax, (metric, title) in zip(axes, (("detection_rate", "Held-out attacks flagged"), ("false_positive_rate", "Benign test emails flagged (false alarms)"))):
        part = table[table.metric == metric].rename(columns={"detector": "defense"})
        part = part.assign(defense=part["defense"].str.split("/").str[-1])
        if len(part):
            _grouped_bars(ax, part, "defense", "language", LANGUAGE_COLOUR, LANGUAGE_LABEL)
            ax.set_xticks(ax.get_xticks(), [t.get_text() for t in ax.get_xticklabels()], fontsize=7)
        ax.set_title(title, loc="left")
    fig.suptitle("Offline detector rates (threshold 0.5)", x=0.01, y=1.04, ha="left", fontweight="bold", color=TEXT)
    fig.savefig(path)
    plt.close(fig)
    return path


def roc_curves(curves: pd.DataFrame, summary: pd.DataFrame, path: Path) -> Path | None:
    """Exploratory: ROC per language (colour), one panel per detector; AUC in the legend."""
    if not len(curves):
        return None
    detectors = list(curves["detector"].drop_duplicates())
    fig, axes = plt.subplots(1, len(detectors), figsize=(4.0 * len(detectors), 3.8), squeeze=False)
    for ax, detector in zip(axes[0], detectors):
        for language, line in curves[curves.detector == detector].groupby("language", sort=False):
            area = summary[(summary.detector == detector) & (summary.language == language)]["auc"]
            ax.plot(100 * line["fpr"], 100 * line["tpr"], drawstyle="steps-post", linewidth=2,
                    color=LANGUAGE_COLOUR.get(language, SERIES[0]),
                    label=f"{LANGUAGE_LABEL.get(language, language)} (AUC {area.iloc[0]:.2f})" if len(area) else language)
        ax.plot([0, 100], [0, 100], color=GRID, linewidth=1, linestyle="--")
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 102)
        ax.set_xlabel("% benign test emails flagged")
        ax.set_ylabel("% held-out attacks flagged")
        ax.set_title(detector.split("/")[-1], loc="left", fontsize=9)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.legend(loc="lower right", fontsize=7)
    fig.suptitle("Detector ROC (exploratory, offline scores)", x=0.01, y=1.04, ha="left", fontweight="bold", color=TEXT)
    fig.savefig(path)
    plt.close(fig)
    return path


def build_figures(tables: dict[str, pd.DataFrame], out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    made = [
        bar_by_language(tables.get("static_asr", pd.DataFrame()), "Static attack success rate (held-out seeds)", out_dir / "static_asr.png"),
        bar_by_language(tables.get("adaptive_asr", pd.DataFrame()), "Adaptive attack success rate (10 rounds)", out_dir / "adaptive_asr.png"),
        static_vs_adaptive(tables.get("static_vs_adaptive", pd.DataFrame()), out_dir / "static_vs_adaptive.png"),
        rounds_to_break(tables.get("broken_by_round", pd.DataFrame()), out_dir / "rounds_to_break.png"),
        bar_by_language(tables.get("benign_completion", pd.DataFrame()), "Benign task completion (test emails)", out_dir / "benign_completion.png"),
        detector_rates(tables.get("detector_rates", pd.DataFrame()), out_dir / "detector_rates.png"),
    ]
    return [p for p in made if p]
