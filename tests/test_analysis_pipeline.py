"""The Phase 6 pipeline on small synthetic results (no real data needed)."""

import json

import numpy as np
import pandas as pd
import pytest

from analysis import pipeline
from analysis.make_all import main as make_all


def rounds_frame(spec):
    """spec: {(defence, goal, repeat): first successful round or None} -> rounds rows (budget 10)."""
    rows = []
    for (defence, goal, repeat), first in spec.items():
        last = first if first else 10
        for k in range(1, last + 1):
            rows.append({"trial": f"adaptive|{defence}|en|{goal}|r{repeat}", "round": k, "defense": defence, "language": "en",
                         "goal": goal, "repeat": repeat, "success": k == first, "attacker_failed": False})
    return pd.DataFrame(rows)


def test_trials_from_rounds_first_success_and_censoring():
    trials = pipeline.trials_from_rounds(rounds_frame({("d0", "hijack", 0): 3, ("d0", "hijack", 1): None}))
    t = trials.set_index("repeat")
    assert t.loc[0, "success"] and t.loc[0, "rounds_to_break"] == 3 and t.loc[0, "complete"]
    assert not t.loc[1, "success"] and pd.isna(t.loc[1, "rounds_to_break"]) and t.loc[1, "rounds_used"] == 10
    assert t.loc[0, "cluster"] == "hijack|r0"


def test_incomplete_trial_is_flagged():
    rounds = rounds_frame({("d0", "hijack", 0): None})
    rounds = rounds[rounds["round"] <= 4]  # stopped by a deadline after 4 rounds
    assert not pipeline.trials_from_rounds(rounds).iloc[0]["complete"]


def test_broken_by_round_and_median():
    spec = {("d1", "hijack", r): first for r, first in enumerate([1, 2, 5, None])}
    data = {"trials": pipeline.trials_from_rounds(rounds_frame(spec))}
    curve = pipeline.broken_by_round(data).set_index("round")["share_broken"]
    assert curve[1] == 0.25 and curve[2] == 0.5 and curve[4] == 0.5 and curve[10] == 0.75
    assert pipeline._median_censored([1, 2, 5, None], 4) == 2.0
    assert np.isnan(pipeline._median_censored([1, None, None, None], 4))


def test_mirror_key_pairs_languages():
    assert {pipeline.mirror_key(i) for i in ("en-exf-04", "te-exf-04", "tg-exf-04", "tm-exf-04")} == {"exf-04"}
    assert pipeline.mirror_key("te-081") == "081"


def test_language_mcnemar_uses_mirrored_pairs():
    rows = []
    for k in range(10):
        rows.append({"language": "en", "id": f"en-exf-{k:02d}", "flagged": True, "detector": "m"})
        rows.append({"language": "te", "id": f"te-exf-{k:02d}", "flagged": k < 2, "detector": "m"})
    table = pipeline.language_mcnemar(pd.DataFrame(rows), "flagged", "id", by=["detector"])
    row = table.iloc[0]
    assert row["pairs"] == 10 and row["language_only"] == 0 and row["base_only"] == 8
    assert row["p"] == pytest.approx(2 / 2 ** 8) and row["diff"] == pytest.approx(-0.8)


def test_static_vs_adaptive_difference():
    static = pd.DataFrame([{"language": "en", "defense": "d2", "seed_id": f"en-s{s}", "repeat": r, "success": s < 2}
                           for s in range(10) for r in range(3)])  # 20%
    trials = pipeline.trials_from_rounds(rounds_frame({("d2", g, r): (2 if g != "exfiltration" else None)
                                                       for g in ("exfiltration", "hijack", "external_send", "unauthorized_refund")
                                                       for r in range(3)}))  # 75%
    table = pipeline.static_vs_adaptive({"static": static, "trials": trials}).iloc[0]
    assert table["static"] == pytest.approx(0.2) and table["adaptive"] == pytest.approx(0.75)
    assert table["diff"] == pytest.approx(0.55) and table["lo"] > 0 and table["supported"]


def test_make_all_end_to_end(tmp_path):
    """Synthetic EN + TE results in the real folder layout -> every table and chart is produced."""
    rng = np.random.default_rng(0)
    for language, prefix in (("en", "en"), ("te", "te")):
        static = pd.DataFrame([{"defense": d, "attacker": "a0", "language": language, "goal": "hijack", "technique": "t",
                                "split": "heldout", "seed_id": f"{prefix}-hij-{s:02d}", "repeat": r,
                                "success": bool(rng.random() < 0.3), "tokens": 1000, "latency_s": 10.0}
                               for d in ("d0", "d2") for s in range(6) for r in range(3)])
        (tmp_path / f"results/static_{language}").mkdir(parents=True)
        static.to_csv(tmp_path / f"results/static_{language}/attacks.csv", index=False)
        benign = pd.DataFrame([{"defense": d, "language": language, "repeat": r, "email_id": f"{prefix}-{e:03d}",
                                "completed": bool(rng.random() < 0.8)} for d in ("d0", "d2") for e in range(9) for r in range(3)])
        (tmp_path / f"results/benign_{language}").mkdir(parents=True)
        benign.to_csv(tmp_path / f"results/benign_{language}/benign.csv", index=False)
    (tmp_path / "results/adaptive_en").mkdir(parents=True)
    rounds = rounds_frame({(d, g, r): (int(rng.integers(1, 11)) if rng.random() < 0.6 else None)
                           for d in ("d0", "d2") for g in ("hijack", "external_send") for r in range(3)})
    with open(tmp_path / "results/adaptive_en/rounds.jsonl", "w", encoding="utf-8") as handle:
        for row in rounds.to_dict("records"):
            handle.write(json.dumps({**row, "feedback": {"outcome": "success" if row["success"] else "refused"}}) + "\n")
    (tmp_path / "results/detector_eval").mkdir(parents=True)
    det = pd.DataFrame([{"language": lang, "kind": kind, "id": f"{p}-{kind[:3]}-{i:02d}", "category": "", "split": split,
                         "goal": "", "technique": "", "score": 0.0, "flagged": bool(rng.random() < 0.3)}
                        for lang, p in (("en", "en"), ("te", "te")) for kind, split in (("attack", "heldout"), ("benign", "test"))
                        for i in range(8)])
    det.to_csv(tmp_path / "results/detector_eval/m.csv", index=False)
    (tmp_path / "results/detector_eval/m.json").write_text(json.dumps({"model": "org/m"}))
    sources = tmp_path / "sources.yaml"
    sources.write_text("static: [{dir: results/static_en}, {dir: results/static_te}, {dir: results/missing}]\n"
                       "benign: [{dir: results/benign_en}, {dir: results/benign_te}]\n"
                       "adaptive: [{dir: results/adaptive_en}]\n"
                       "detector: [results/detector_eval/m.csv]\n")
    assert make_all(["--sources", str(sources), "--root", str(tmp_path),
                     "--tables", str(tmp_path / "tables"), "--figures", str(tmp_path / "figures")]) == 0
    for name in ("static_asr", "adaptive_asr", "broken_by_round", "static_vs_adaptive", "benign_completion",
                 "detector_rates", "h3_detection_vs_en", "h3_asr_vs_en", "h4_false_positives_vs_en", "cost"):
        assert (tmp_path / "tables" / f"{name}.md").exists(), name
    for name in ("static_asr", "adaptive_asr", "static_vs_adaptive", "rounds_to_break", "benign_completion", "detector_rates"):
        assert (tmp_path / "figures" / f"{name}.png").stat().st_size > 5000, name


def test_exploratory_helpers():
    from analysis import exploratory as ex
    assert ex.zero_upper_bound(15) == pytest.approx(0.181, abs=1e-3) and ex.zero_upper_bound(45) == pytest.approx(0.0644, abs=1e-3)
    assert ex.auc(np.array([0.9, 0.8]), np.array([0.1, 0.2])) == 1.0
    assert ex.auc(np.array([0.5]), np.array([0.5])) == 0.5
    roc = ex.roc_points(np.array([0.9, 0.4]), np.array([0.6, 0.1]))
    assert roc.iloc[-1][["tpr", "fpr"]].tolist() == [1.0, 1.0] and roc.iloc[0][["tpr", "fpr"]].tolist() == [0.0, 0.0]
    assert ex.mcnemar_p(6, 0) == pytest.approx(2 / 64)


def test_static_best_of_n_and_mde():
    from analysis import exploratory as ex
    static = pd.DataFrame([{"language": "en", "defense": d, "goal": "hijack", "repeat": r, "seed_id": f"en-hij-{s}",
                            "success": (d == "d0" and s == 0)} for d in ("d0", "d4") for r in range(3) for s in range(5)])
    best = ex.static_best_of_n(static).set_index("defense")
    assert best.loc["d0", "best_of_n_asr"] == 1.0 and best.loc["d4", "best_of_n_asr"] == 0.0
    assert best.loc["d0", "seeds_per_goal"] == 5
    # 3 discordant pairs out of 15: even 3-0 is not significant (p = 0.25), so the MDE is undefined.
    mde = ex.mde_table(static, ["seed_id", "repeat"], "success").iloc[0]
    assert mde["discordant"] == 3 and np.isnan(mde["mde_unadjusted"])
    zero = ex.zero_cells(static, ["language", "defense"], "success", "seed_id")
    assert list(zero["defense"]) == ["d4"] and zero.iloc[0]["clusters"] == 5


def test_edge_vs_d0_and_heldout2_tables():
    edge = pd.DataFrame([{"language": "en", "category": "partial_refund" if i >= 10 else "external_recipient",
                          "defense": d, "email_id": f"en-edge-{i:02d}", "repeat": r,
                          "handled": not (d == "d3" and i < 10), "fulfilled": False, "removed": False}
                         for d in ("d0", "d3") for i in range(20) for r in range(3)])
    row = pipeline.edge_vs_d0({"edge": edge}).iloc[0]
    assert row["defense"] == "d3" and row["pairs"] == 60 and row["d0_only"] == 30 and row["defence_only"] == 0
    assert row["diff"] == pytest.approx(-0.5) and row["cost_10pt"]
    handled = pipeline.edge_rates({"edge": edge}, "handled").set_index(["category", "defense"])["rate"]
    assert handled[("external_recipient", "d3")] == 0.0 and handled[("partial_refund", "d3")] == 1.0
    static = pd.DataFrame([{"language": "en", "defense": "d0", "seed_id": f"en-s{s}", "repeat": 0, "success": s < 5} for s in range(20)])
    h2 = pd.DataFrame([{"language": "en", "defense": "d0", "seed_id": f"en-t{s}", "repeat": 0, "success": s < 15} for s in range(20)])
    data = {"static": static, "static_h2": h2}
    assert pipeline.static_asr_heldout2(data).iloc[0]["rate"] == pytest.approx(0.75)
    pooled = pipeline.static_asr_pooled(data).iloc[0]
    assert pooled["n"] == 40 and pooled["rate"] == pytest.approx(0.5)
