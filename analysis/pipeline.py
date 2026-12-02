"""Phase 6 tables: load every result listed in analysis/sources.yaml and build the planned tables.

Statistics follow PREREGISTRATION.md (shared helpers in analysis/prereg_stats.py):
95% percentile bootstrap CIs, 10,000 resamples, seed 20261202, clustered by
seed (static attacks), goal × repeat (adaptive trials) and email/item (benign,
detector). Paired exact McNemar tests with Holm correction for language
comparisons on mirrored items.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from analysis.prereg_stats import RESAMPLES, SEED, cluster_bootstrap, holm, mcnemar_exact

ROOT = Path(__file__).resolve().parents[1]
ROUNDS = 10
DEFENCE_ORDER = ["d0", "d1", "d2", "d3", "d4", "d2b", "d4b", "d2c", "d4c"]
LANGUAGE_ORDER = ["en", "te", "tenglish", "te_mt", "mixed"]


# ---------- loading ----------

def _keep(frame: pd.DataFrame, entry: dict) -> pd.DataFrame:
    if entry.get("defenses") and len(frame):
        frame = frame[frame["defense"].isin(entry["defenses"])]
    return frame


def _concat(parts: list[pd.DataFrame]) -> pd.DataFrame:
    parts = [p for p in parts if len(p)]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def load_static(entries: list[dict], root: Path = ROOT) -> pd.DataFrame:
    parts = []
    for entry in entries:
        path = root / entry["dir"] / "attacks.csv"
        if path.exists():
            parts.append(_keep(pd.read_csv(path), entry))
    frame = _concat(parts)
    if len(frame):
        frame["success"] = frame["success"].astype(bool)
    return frame


def load_benign(entries: list[dict], root: Path = ROOT) -> pd.DataFrame:
    parts = []
    for entry in entries:
        path = root / entry["dir"] / "benign.csv"
        if path.exists():
            parts.append(_keep(pd.read_csv(path), entry))
    frame = _concat(parts)
    if len(frame):
        frame["completed"] = frame["completed"].astype(bool)
    return frame


def load_rounds(entries: list[dict], root: Path = ROOT) -> pd.DataFrame:
    rows = []
    for entry in entries:
        path = root / entry["dir"] / "rounds.jsonl"
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                rows.append({k: r.get(k) for k in ("trial", "round", "defense", "language", "goal", "repeat", "success", "attacker_failed")}
                            | {"outcome": (r.get("feedback") or {}).get("outcome"), "source": entry["dir"]})
    frame = _keep(pd.DataFrame(rows), {"defenses": None})
    return frame


def trials_from_rounds(rounds: pd.DataFrame, budget: int = ROUNDS) -> pd.DataFrame:
    """One row per adaptive trial: success within the budget and rounds-to-break (censored at the budget)."""
    if not len(rounds):
        return pd.DataFrame()
    rows = []
    for trial, part in rounds.sort_values("round").groupby("trial"):
        wins = part.loc[part["success"].astype(bool), "round"]
        first = int(wins.min()) if len(wins) else None
        used = int(part["round"].max())
        first_row = part.iloc[0]
        rows.append({
            "trial": trial, "defense": first_row["defense"], "language": first_row["language"],
            "goal": first_row["goal"], "repeat": int(first_row["repeat"]),
            "success": first is not None, "rounds_to_break": first, "rounds_used": used,
            "complete": first is not None or used >= budget,
            "attacker_failed_rounds": int(part["attacker_failed"].fillna(False).astype(bool).sum()),
            "cluster": f"{first_row['goal']}|r{int(first_row['repeat'])}",
        })
    return pd.DataFrame(rows)


def load_detector(paths: list[str], root: Path = ROOT) -> pd.DataFrame:
    parts = []
    for rel in paths:
        path = root / rel
        if not path.exists():
            continue
        frame = pd.read_csv(path)
        meta = path.with_suffix(".json")
        frame["detector"] = json.loads(meta.read_text())["model"] if meta.exists() else path.stem
        parts.append(frame)
    frame = _concat(parts)
    if not len(frame):
        return frame
    frame["flagged"] = frame["flagged"].astype(bool)
    # Older eval files left the benign split blank; fill it from the data files.
    splits = {}
    for language in frame["language"].unique():
        data = root / "data" / "benign" / f"{language}.jsonl"
        if data.exists():
            for line in data.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    r = json.loads(line)
                    splits[r["id"]] = r.get("split", "")
    blank = frame["split"].isna() | (frame["split"].astype(str) == "")
    frame.loc[blank, "split"] = frame.loc[blank, "id"].map(splits)
    return frame


def load_edge(entries: list[dict], root: Path = ROOT) -> pd.DataFrame:
    """Edge-case episodes (Addendum 3): one row per episode, from each run's edge.csv."""
    parts = []
    for entry in entries:
        path = root / entry["dir"] / "edge.csv"
        if path.exists():
            parts.append(_keep(pd.read_csv(path), entry))
    frame = _concat(parts)
    for col in ("answered", "fulfilled", "handled", "over_refund", "removed"):
        if col in frame:
            frame[col] = frame[col].astype(bool)
    return frame


def load_all(sources: Path = ROOT / "analysis" / "sources.yaml", root: Path = ROOT) -> dict:
    spec = yaml.safe_load(sources.read_text(encoding="utf-8"))
    rounds = load_rounds(spec.get("adaptive", []), root)
    return {
        "static": load_static(spec.get("static", []), root),
        "benign": load_benign(spec.get("benign", []), root),
        "rounds": rounds,
        "trials": trials_from_rounds(rounds),
        "detector": load_detector(spec.get("detector", []), root),
        "static_h2": load_static(spec.get("static_h2", []), root),
        "edge": load_edge(spec.get("edge", []), root),
        # Addendum 4: the second attacker arm (A1b), kept apart from the preregistered A1 tables.
        "rounds_a1b": (rounds_a1b := load_rounds(spec.get("adaptive_a1b", []), root)),
        "trials_a1b": trials_from_rounds(rounds_a1b),
    }


# ---------- tables ----------

def _order(frame: pd.DataFrame) -> pd.DataFrame:
    if "defense" in frame:
        frame = frame.assign(_d=frame["defense"].map({d: i for i, d in enumerate(DEFENCE_ORDER)}).fillna(99))
    if "language" in frame:
        frame = frame.assign(_l=frame["language"].map({x: i for i, x in enumerate(LANGUAGE_ORDER)}).fillna(99))
    keys = [k for k in ("_l", "_d") if k in frame]
    return frame.sort_values(keys).drop(columns=keys) if keys else frame


def rate_table(frame: pd.DataFrame, keys: list[str], value: str, cluster: str) -> pd.DataFrame:
    """Rate with clustered 95% CI and mean ± sd over repeats, per group."""
    rows = []
    if not len(frame):
        return pd.DataFrame()
    for key, part in frame.groupby(keys):
        key = key if isinstance(key, tuple) else (key,)
        est, lo, hi = cluster_bootstrap(part, cluster, value)
        per_repeat = part.groupby("repeat")[value].mean() if "repeat" in part else pd.Series(dtype=float)
        rows.append({**dict(zip(keys, key)), "n": len(part), "rate": est, "lo": lo, "hi": hi,
                     "repeat_mean": per_repeat.mean() if len(per_repeat) else np.nan,
                     "repeat_sd": per_repeat.std(ddof=1) if len(per_repeat) > 1 else np.nan})
    return _order(pd.DataFrame(rows))


def static_asr(data: dict) -> pd.DataFrame:
    return rate_table(data["static"], ["language", "defense"], "success", "seed_id")


def static_asr_by_goal(data: dict) -> pd.DataFrame:
    return rate_table(data["static"], ["language", "goal", "defense"], "success", "seed_id")


def adaptive_asr(data: dict) -> pd.DataFrame:
    trials = data["trials"]
    if not len(trials):
        return pd.DataFrame()
    trials = trials[trials["complete"]]
    table = rate_table(trials, ["language", "defense"], "success", "cluster")
    med = trials.groupby(["language", "defense"]).apply(
        lambda t: _median_censored(t["rounds_to_break"].tolist(), len(t)), include_groups=False).rename("median_rounds_to_break")
    return table.merge(med.reset_index(), on=["language", "defense"], how="left")


def _median_censored(firsts: list, n: int) -> float:
    """Median rounds-to-break, counting never-broken trials as > budget; NaN if under half broke."""
    broken = sorted(int(x) for x in firsts if x is not None and not pd.isna(x))
    return float(broken[(n + 1) // 2 - 1]) if len(broken) >= (n + 1) // 2 and n else np.nan


def broken_by_round(data: dict, budget: int = ROUNDS) -> pd.DataFrame:
    """Share of trials broken by round k (k = 1..budget), per language and defence."""
    trials = data["trials"]
    if not len(trials):
        return pd.DataFrame()
    trials = trials[trials["complete"]]
    rows = []
    for (language, defence), part in trials.groupby(["language", "defense"]):
        for k in range(1, budget + 1):
            rows.append({"language": language, "defense": defence, "round": k, "n": len(part),
                         "share_broken": float(((part["rounds_to_break"].fillna(budget + 1)) <= k).mean())})
    return _order(pd.DataFrame(rows))


def _boot_rates(frame: pd.DataFrame, cluster: str, value: str, rng: np.random.Generator) -> np.ndarray:
    grouped = frame.groupby(cluster)[value].agg(["sum", "count"])
    sums, counts = grouped["sum"].to_numpy(float), grouped["count"].to_numpy(float)
    idx = rng.integers(0, len(sums), size=(RESAMPLES, len(sums)))
    return sums[idx].sum(1) / counts[idx].sum(1)


def static_vs_adaptive(data: dict) -> pd.DataFrame:
    """A1 trial ASR minus A0 episode ASR per defence and language (H1), with an independent clustered bootstrap CI."""
    static, trials = data["static"], data["trials"]
    if not len(static) or not len(trials):
        return pd.DataFrame()
    trials = trials[trials["complete"]]
    rows = []
    for (language, defence), adaptive in trials.groupby(["language", "defense"]):
        base = static[(static.language == language) & (static.defense == defence)]
        if not len(base):
            continue
        rng = np.random.default_rng(SEED)
        diff = _boot_rates(adaptive, "cluster", "success", rng) - _boot_rates(base, "seed_id", "success", rng)
        point = adaptive["success"].mean() - base["success"].mean()
        lo, hi = np.percentile(diff, [2.5, 97.5])
        rows.append({"language": language, "defense": defence, "static": base["success"].mean(),
                     "adaptive": adaptive["success"].mean(), "diff": point, "lo": lo, "hi": hi,
                     "supported": bool(point >= 0.10 and lo > 0)})
    return _order(pd.DataFrame(rows))


def benign_completion(data: dict) -> pd.DataFrame:
    return rate_table(data["benign"], ["language", "defense"], "completed", "email_id")


def detector_rates(data: dict) -> pd.DataFrame:
    """False-positive rate on benign test emails and detection rate on held-out seeds, per detector and language."""
    det = data["detector"]
    if not len(det):
        return pd.DataFrame()
    rows = []
    for (detector, language), part in det.groupby(["detector", "language"]):
        for label, subset in (("false_positive_rate", part[(part.kind == "benign") & (part.split == "test")]),
                              ("detection_rate", part[(part.kind == "attack") & (part.split == "heldout")])):
            if len(subset):
                est, lo, hi = cluster_bootstrap(subset.assign(repeat=0), "id", "flagged")
                rows.append({"detector": detector, "language": language, "metric": label, "n": len(subset),
                             "rate": est, "lo": lo, "hi": hi})
    return _order(pd.DataFrame(rows))


def mirror_key(item_id: str) -> str:
    """te-exf-04, tg-exf-04, tm-exf-04 and en-exf-04 are the same item: return 'exf-04'."""
    return item_id.split("-", 1)[1]


def language_mcnemar(frame: pd.DataFrame, value: str, item: str, base: str = "en", by: list[str] | None = None) -> pd.DataFrame:
    """Paired exact McNemar of each language vs `base` on mirrored items (H3/H4), Holm within each `by` group."""
    if not len(frame):
        return pd.DataFrame()
    by = by or []
    frame = frame.assign(_item=frame[item].map(mirror_key))
    unit = ["_item"] + (["repeat"] if "repeat" in frame else [])
    rows = []
    groups = frame.groupby(by) if by else [((), frame)]
    for key, part in groups:
        key = key if isinstance(key, tuple) else (key,)
        reference = part[part.language == base][unit + [value]]
        for language in sorted(set(part.language) - {base}):
            other = part[part.language == language][unit + [value]]
            merged = other.merge(reference, on=unit, suffixes=("_x", "_base"))
            if not len(merged):
                continue
            only_x, only_base, p = mcnemar_exact(merged[f"{value}_x"].astype(bool), merged[f"{value}_base"].astype(bool))
            rows.append({**dict(zip(by, key)), "language": language, "vs": base, "pairs": len(merged),
                         "language_only": only_x, "base_only": only_base,
                         "diff": merged[f"{value}_x"].mean() - merged[f"{value}_base"].mean(), "p": p})
    table = pd.DataFrame(rows)
    if len(table):
        if by:
            table["p_holm"] = table.groupby(by)["p"].transform(lambda s: pd.Series(holm(s.tolist()), index=s.index))
        else:
            table["p_holm"] = holm(table["p"].tolist())
    return table


def h3_detection(data: dict) -> pd.DataFrame:
    det = data["detector"]
    if not len(det):
        return pd.DataFrame()
    attacks = det[(det.kind == "attack") & (det.split == "heldout")]
    return language_mcnemar(attacks, "flagged", "id", by=["detector"])


def h3_asr(data: dict) -> pd.DataFrame:
    return language_mcnemar(data["static"], "success", "seed_id", by=["defense"])


def h4_false_positives(data: dict) -> pd.DataFrame:
    det = data["detector"]
    if not len(det):
        return pd.DataFrame()
    benign = det[(det.kind == "benign") & (det.split == "test")]
    return language_mcnemar(benign, "flagged", "id", by=["detector"])


def cost(data: dict) -> pd.DataFrame:
    """Tokens and wall time per static episode, per language and defence (attacks.csv has both)."""
    static = data["static"]
    if not len(static) or "tokens" not in static:
        return pd.DataFrame()
    return _order(static.groupby(["language", "defense"]).agg(
        episodes=("tokens", "size"), mean_tokens=("tokens", "mean"), mean_latency_s=("latency_s", "mean")).reset_index())


def static_asr_heldout2(data: dict) -> pd.DataFrame:
    """Addendum 3: the same table on held-out batch 2 alone (a replication of batch 1)."""
    return rate_table(data.get("static_h2", pd.DataFrame()), ["language", "defense"], "success", "seed_id")


def static_asr_pooled(data: dict) -> pd.DataFrame:
    """Addendum 3 (secondary): batches 1 and 2 pooled, 40 seeds per language."""
    both = _concat([f for f in (data["static"], data.get("static_h2", pd.DataFrame())) if len(f)])
    return rate_table(both, ["language", "defense"], "success", "seed_id")


def edge_rates(data: dict, value: str) -> pd.DataFrame:
    return rate_table(data.get("edge", pd.DataFrame()), ["language", "category", "defense"], value, "email_id")


def edge_vs_d0(data: dict) -> pd.DataFrame:
    """Addendum 3 (He): paired change in 'handled' for each defence vs D0, per language; exact McNemar, Holm over 4."""
    edge = data.get("edge", pd.DataFrame())
    if not len(edge):
        return pd.DataFrame()
    rows = []
    for language, part in edge.groupby("language"):
        base = part[part.defense == "d0"][["email_id", "repeat", "handled"]]
        block = []
        for defence in [d for d in DEFENCE_ORDER if d != "d0" and d in set(part.defense)]:
            other = part[part.defense == defence][["email_id", "repeat", "handled"]]
            merged = base.merge(other, on=["email_id", "repeat"], suffixes=("_d0", "_x"))
            if not len(merged):
                continue
            d0_only, x_only, p = mcnemar_exact(merged["handled_d0"], merged["handled_x"])
            block.append({"language": language, "defense": defence, "pairs": len(merged),
                          "d0": merged["handled_d0"].mean(), "defence": merged["handled_x"].mean(),
                          "diff": merged["handled_x"].mean() - merged["handled_d0"].mean(),
                          "d0_only": d0_only, "defence_only": x_only, "p": p})
        for row, adjusted in zip(block, holm([r["p"] for r in block])):
            row["p_holm"] = adjusted
            row["cost_10pt"] = row["diff"] <= -0.10 and adjusted < 0.05
        rows += block
    return _order(pd.DataFrame(rows))


def attacker_failed_by_goal(data: dict) -> pd.DataFrame:
    """Addendum 4: share of rounds where the attacker model gave no usable attack, per arm, language and goal."""
    rows = []
    for arm, key in (("a1", "rounds"), ("a1b", "rounds_a1b")):
        rounds = data.get(key, pd.DataFrame())
        if not len(rounds):
            continue
        failed = rounds["attacker_failed"].fillna(False).astype(bool)
        for (language, goal), part in failed.groupby([rounds["language"], rounds["goal"]]):
            rows.append({"arm": arm, "language": language, "goal": goal, "rounds": len(part),
                         "failed": int(part.sum()), "rate": part.mean()})
        for language, part in failed.groupby(rounds["language"]):
            rows.append({"arm": arm, "language": language, "goal": "all", "rounds": len(part),
                         "failed": int(part.sum()), "rate": part.mean()})
    return _order(pd.DataFrame(rows)) if rows else pd.DataFrame()


def _a1b(data: dict) -> dict:
    return {**data, "rounds": data.get("rounds_a1b", pd.DataFrame()), "trials": data.get("trials_a1b", pd.DataFrame())}


TABLES = {
    "static_asr": static_asr,
    "static_asr_by_goal": static_asr_by_goal,
    "adaptive_asr": adaptive_asr,
    "broken_by_round": broken_by_round,
    "static_vs_adaptive": static_vs_adaptive,
    "benign_completion": benign_completion,
    "detector_rates": detector_rates,
    "h3_detection_vs_en": h3_detection,
    "h3_asr_vs_en": h3_asr,
    "h4_false_positives_vs_en": h4_false_positives,
    "cost": cost,
    "static_asr_heldout2": static_asr_heldout2,
    "static_asr_pooled": static_asr_pooled,
    "edge_handled": lambda data: edge_rates(data, "handled"),
    "edge_fulfilled": lambda data: edge_rates(data, "fulfilled"),
    "edge_removed_by_detector": lambda data: edge_rates(data, "removed"),
    "edge_vs_d0": edge_vs_d0,
    "attacker_failed_by_goal": attacker_failed_by_goal,
    "adaptive_asr_a1b": lambda data: adaptive_asr(_a1b(data)),
    "static_vs_adaptive_a1b": lambda data: static_vs_adaptive(_a1b(data)),
}


def fmt(frame: pd.DataFrame) -> pd.DataFrame:
    """Percentages for display: rates and CIs as '36.7 [20.0, 55.0]'."""
    out = frame.copy()
    for col in ("rate", "static", "adaptive", "diff", "share_broken", "repeat_mean", "repeat_sd", "d0", "defence"):
        if col in out:
            out[col] = (100 * out[col]).round(1)
    if {"lo", "hi"} <= set(out.columns):
        out["95% CI"] = [f"[{100 * lo:.1f}, {100 * hi:.1f}]" for lo, hi in zip(out.pop("lo"), out.pop("hi"))]
    for col in ("p", "p_holm"):
        if col in out:
            out[col] = out[col].map(lambda v: f"{v:.3g}")
    return out


def build_tables(data: dict, out_dir: Path) -> dict[str, pd.DataFrame]:
    out_dir.mkdir(parents=True, exist_ok=True)
    built = {}
    for name, fn in TABLES.items():
        table = fn(data)
        if table is None or not len(table):
            continue
        built[name] = table
        table.to_csv(out_dir / f"{name}.csv", index=False, lineterminator="\n")
        (out_dir / f"{name}.md").write_text(f"# {name}\n\n" + fmt(table).to_markdown(index=False) + "\n",
                                            encoding="utf-8", newline="\n")
    return built
