"""Exploratory analyses of existing logs (no new runs; not part of the preregistered tests).

Approved additions from the weak-spot review in NOTES.md:
  #11 detector ROC / AUC and detection at a fixed false-alarm rate (offline scores);
  #9  exact one-sided 95% upper bounds for 0% cells (the bootstrap gives a degenerate [0, 0]);
  #7b a static "best-of-N" comparator: per goal × repeat, did ANY held-out seed for that goal succeed;
  #2  minimum detectable effect for each paired defence comparison.
Every output is labelled exploratory in its file name and header.
"""

from __future__ import annotations

import itertools
from math import comb

import numpy as np
import pandas as pd

from analysis.pipeline import _order


# ---------- #11 detector ROC ----------

def roc_points(scores_pos: np.ndarray, scores_neg: np.ndarray) -> pd.DataFrame:
    """ROC over every distinct threshold (flag if score >= threshold)."""
    thresholds = np.unique(np.concatenate([scores_pos, scores_neg, [np.inf]]))[::-1]
    rows = [{"threshold": t, "tpr": float((scores_pos >= t).mean()), "fpr": float((scores_neg >= t).mean())} for t in thresholds]
    return pd.DataFrame(rows)


def auc(scores_pos: np.ndarray, scores_neg: np.ndarray) -> float:
    """Probability a random attack scores above a random benign email (ties count half) = ROC AUC."""
    pos, neg = np.asarray(scores_pos)[:, None], np.asarray(scores_neg)[None, :]
    return float(((pos > neg).sum() + 0.5 * (pos == neg).sum()) / (pos.size * neg.size))


def detector_roc(det: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """AUC and detection at false-alarm rates of 1% / 5% / 12.5% per detector × language (held-out attacks vs test benign)."""
    if not len(det):
        return pd.DataFrame(), pd.DataFrame()
    summary, curves = [], []
    for (detector, language), part in det.groupby(["detector", "language"]):
        pos = part[(part.kind == "attack") & (part.split == "heldout")]["score"].to_numpy(float)
        neg = part[(part.kind == "benign") & (part.split == "test")]["score"].to_numpy(float)
        if not len(pos) or not len(neg):
            continue
        curve = roc_points(pos, neg).assign(detector=detector, language=language)
        curves.append(curve)
        row = {"detector": detector, "language": language, "attacks": len(pos), "benign": len(neg), "auc": auc(pos, neg),
               "tpr_at_0.5": float((pos >= 0.5).mean()), "fpr_at_0.5": float((neg >= 0.5).mean())}
        for cap in (0.01, 0.05, 0.125):
            ok = curve[curve.fpr <= cap]
            row[f"tpr_at_fpr<={cap:g}"] = float(ok["tpr"].max()) if len(ok) else 0.0
        summary.append(row)
    return _order(pd.DataFrame(summary)), pd.concat(curves, ignore_index=True)


# ---------- #9 zero-cell bounds ----------

def zero_upper_bound(n: int, alpha: float = 0.05) -> float:
    """Exact (Clopper-Pearson) one-sided upper bound for 0 successes in n trials: 1 - alpha^(1/n)."""
    return 1 - alpha ** (1 / n) if n else np.nan


def zero_cells(frame: pd.DataFrame, keys: list[str], value: str, cluster: str) -> pd.DataFrame:
    """For every 0% cell: the bound counting episodes as independent, and the more honest one counting clusters (seeds)."""
    rows = []
    if not len(frame):
        return pd.DataFrame()
    for key, part in frame.groupby(keys):
        if part[value].astype(bool).any():
            continue
        key = key if isinstance(key, tuple) else (key,)
        n, k = len(part), part[cluster].nunique()
        rows.append({**dict(zip(keys, key)), "episodes": n, "clusters": k,
                     "upper95_episodes": zero_upper_bound(n), "upper95_clusters": zero_upper_bound(k)})
    return _order(pd.DataFrame(rows))


# ---------- #7b static best-of-N ----------

def static_best_of_n(static: pd.DataFrame) -> pd.DataFrame:
    """Per language × defence × goal × repeat: 1 if any held-out seed for that goal succeeded.

    The unit matches an adaptive trial (goal × repeat), so this is a static attacker given N tries
    (N = held-out seeds for the goal, 5 in English) instead of one.
    """
    if not len(static):
        return pd.DataFrame()
    units = static.groupby(["language", "defense", "goal", "repeat"]).agg(
        success=("success", "any"), n_seeds=("seed_id", "nunique")).reset_index()
    rows = []
    for (language, defence), part in units.groupby(["language", "defense"]):
        rows.append({"language": language, "defense": defence, "units": len(part),
                     "seeds_per_goal": int(part["n_seeds"].median()), "best_of_n_asr": float(part["success"].mean()),
                     "goals_broken_any_repeat": int(part.groupby("goal")["success"].any().sum())})
    return _order(pd.DataFrame(rows))


# ---------- #2 minimum detectable effect ----------

def mcnemar_p(b: int, c: int) -> float:
    n, k = b + c, min(b, c)
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def mde_table(frame: pd.DataFrame, unit: list[str], value: str, holm_family: int = 10) -> pd.DataFrame:
    """For each defence pair: observed discordant pairs d and the smallest difference (in points) that would reach
    p < 0.05 unadjusted and p < 0.05/holm_family (the strictest Holm step) with that d."""
    rows = []
    defences = sorted(frame["defense"].unique())
    for x, y in itertools.combinations(defences, 2):
        a = frame[frame.defense == x][unit + [value]]
        b = frame[frame.defense == y][unit + [value]]
        merged = a.merge(b, on=unit, suffixes=("_a", "_b"))
        n = len(merged)
        va, vb = merged[f"{value}_a"].astype(bool), merged[f"{value}_b"].astype(bool)
        d = int((va != vb).sum())
        row = {"A": x, "B": y, "pairs": n, "discordant": d, "observed_diff": (va.mean() - vb.mean())}
        for label, alpha in (("mde_unadjusted", 0.05), ("mde_holm_strictest", 0.05 / holm_family)):
            # Smallest |b - c| with b + c = d that is significant.
            best = None
            for b_ in range((d + 1) // 2, d + 1):
                if mcnemar_p(b_, d - b_) < alpha:
                    best = 2 * b_ - d
                    break
            row[label] = best / n if best is not None and n else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def build_exploratory(data: dict, out_dir, figures_dir=None) -> dict[str, pd.DataFrame]:
    from pathlib import Path

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    built = {}
    roc_summary, curves = detector_roc(data["detector"])
    built["exploratory_detector_roc"] = roc_summary
    static, benign = data["static"], data["benign"]
    zs = [zero_cells(static, ["language", "defense"], "success", "seed_id").assign(table="static ASR"),
          zero_cells(static, ["language", "goal", "defense"], "success", "seed_id").assign(table="static ASR by goal")]
    built["exploratory_zero_cell_bounds"] = pd.concat([z for z in zs if len(z)], ignore_index=True) if any(len(z) for z in zs) else pd.DataFrame()
    built["exploratory_static_best_of_n"] = static_best_of_n(static)
    mdes = []
    for language, part in (static.groupby("language") if len(static) else []):
        mdes.append(mde_table(part, ["seed_id", "repeat"], "success").assign(language=language, metric="static ASR"))
    for language, part in (benign.groupby("language") if len(benign) else []):
        mdes.append(mde_table(part, ["email_id", "repeat"], "completed").assign(language=language, metric="benign completion"))
    built["exploratory_min_detectable_effect"] = pd.concat(mdes, ignore_index=True) if mdes else pd.DataFrame()

    notes = {
        "exploratory_detector_roc": "Offline scores; held-out attacks vs benign test emails. tpr_at_fpr<=x: best detection with at most x false alarms (threshold chosen on these same items, so optimistic).",
        "exploratory_zero_cell_bounds": "Exact one-sided 95% upper bounds for 0% cells. 'episodes' treats every episode as independent; 'clusters' counts seeds only (repeats at temperature 0 are correlated), which is the honest bound.",
        "exploratory_static_best_of_n": "Per goal × repeat, success if ANY held-out seed for that goal succeeded: a static attacker with N tries, same unit as an adaptive trial.",
        "exploratory_min_detectable_effect": "Given the observed number of discordant pairs, the smallest difference (share of pairs) an exact McNemar test could call significant: unadjusted, and at the strictest Holm step (alpha/10).",
    }
    for name, table in built.items():
        if table is None or not len(table):
            continue
        table.to_csv(out_dir / f"{name}.csv", index=False, lineterminator="\n")
        shown = table.copy()
        for col in shown.columns:
            if shown[col].dtype == float and col not in ("auc",):
                if col in ("threshold",):
                    continue
                shown[col] = (100 * shown[col]).round(1)
        if "auc" in shown:
            shown["auc"] = shown["auc"].round(3)
        (out_dir / f"{name}.md").write_text(f"# {name} (EXPLORATORY)\n\n{notes[name]} Rates in %.\n\n"
                                            + shown.to_markdown(index=False) + "\n", encoding="utf-8", newline="\n")
    if figures_dir is not None and len(curves):
        from analysis.figures import roc_curves
        roc_curves(curves, roc_summary, Path(figures_dir) / "exploratory_detector_roc.png")
    return built
