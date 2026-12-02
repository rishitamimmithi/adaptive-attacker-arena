import pandas as pd

from analysis.prereg_stats import cluster_bootstrap, holm, mcnemar_exact


def test_mcnemar_exact_known_values():
    a = pd.Series([True] * 6 + [False] * 4)
    b = pd.Series([False] * 6 + [False] * 4)
    assert mcnemar_exact(a, b) == (6, 0, 2 / 2 ** 6)  # 6 discordant, all one way: p = 2 * 0.5^6
    assert mcnemar_exact(a, a)[2] == 1.0


def test_holm():
    assert holm([0.01, 0.04, 0.03]) == [0.03, 0.06, 0.06]


def test_cluster_bootstrap_constant_and_bounds():
    frame = pd.DataFrame({"c": [1, 1, 2, 2, 3, 3], "v": [1, 1, 0, 0, 1, 0]})
    est, lo, hi = cluster_bootstrap(frame, "c", "v")
    assert est == 0.5 and 0 <= lo <= est <= hi <= 1
    est, lo, hi = cluster_bootstrap(frame.assign(v=1), "c", "v")
    assert (est, lo, hi) == (1, 1, 1)
