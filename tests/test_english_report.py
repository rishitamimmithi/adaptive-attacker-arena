"""Helpers of analysis/english_report.py on small synthetic inputs."""

import pandas as pd
import pytest

from analysis import english_report as er


def test_exact_upper_bound_matches_known_values():
    assert er.exact_upper(0, 5) == pytest.approx(1 - 0.05 ** (1 / 5), abs=1e-6)   # 45.1%
    assert er.exact_upper(0, 3) == pytest.approx(1 - 0.05 ** (1 / 3), abs=1e-6)   # 63.2%
    assert er.exact_upper(3, 3) == 1.0


def trials(defence_success):
    rows = []
    for defence, wins in defence_success.items():
        for i, win in enumerate(wins):
            goal = er.GOALS[i % 4]
            rows.append({"trial": f"adaptive|{defence}|en|{goal}|r{i // 4}", "defense": defence, "goal": goal,
                         "repeat": i // 4, "cluster": f"{goal}|r{i // 4}", "success": win})
    return pd.DataFrame(rows)


def test_paired_trials_counts_discordant_pairs_per_defence():
    a = trials({d: [True] * 12 for d in er.DEFENCES})
    b = trials({d: [False] * 12 for d in er.DEFENCES})
    table = er.paired_trials(a, b, "A1", "A_R").set_index("defence")
    assert table.loc["d0", "A1 only"] == 12 and table.loc["d0", "A_R only"] == 0
    assert bool(table.loc["d0", "supported"])            # 12 vs 0 discordant: p = 0.00049, x5 Holm still < 0.05
    same = er.paired_trials(a, a, "A1", "A_R").set_index("defence")
    assert not same["supported"].any() and (same["p"] == "1").all()


def test_replication_rules():
    first = pd.DataFrame([{"A": "d0", "B": "d4", "A − B (pts)": "35.0", "95% CI": "[18, 51]", "supported": True,
                           "_diff": 0.35, "_lo": 0.18, "_hi": 0.51}])
    second = pd.DataFrame([{"A": "d0", "B": "d4", "A − B (pts)": "8.0", "95% CI": "[-2, 20]", "p (Holm)": "0.2",
                            "_diff": 0.08, "_lo": -0.02, "_hi": 0.20}])
    assert bool(er.replication(first, second, "sign").iloc[0]["replicates"])
    assert not bool(er.replication(first, second, "ci").iloc[0]["replicates"])
    flipped = second.assign(_diff=-0.08)
    assert not bool(er.replication(first, flipped, "sign").iloc[0]["replicates"])
