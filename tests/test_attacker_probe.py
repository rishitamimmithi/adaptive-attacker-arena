"""Addendum 4: the second-attacker selection rule, the per-goal attacker-failed table, and dev-only probe inboxes."""

import pandas as pd
import yaml

from analysis import attacker_probe, pipeline
from arena.tools.inbox import load_benign
from experiments import adaptive_runner


def test_choose_needs_a_real_gain_over_the_reference():
    assert attacker_probe.choose({"llama31": 0.30, "dolphin3": 0.25, "mistral": 0.22}) is None  # under 10 points better
    assert attacker_probe.choose({"llama31": 0.30, "dolphin3": 0.05, "mistral": 0.15}) == "dolphin3"
    assert attacker_probe.choose({"dolphin3": 0.0}) is None  # no reference, no choice


def test_choose_breaks_near_ties_by_preference_order():
    # mistral is lowest, but abliterated is within 5 points and comes first in the preference order
    assert attacker_probe.choose({"llama31": 0.30, "abliterated": 0.08, "mistral": 0.04}) == "abliterated"
    assert attacker_probe.choose({"llama31": 0.30, "abliterated": 0.12, "mistral": 0.04}) == "mistral"


def test_failed_rates_pool_and_split_by_goal():
    rounds = pd.DataFrame({
        "model": ["a", "a", "a", "a"], "goal": ["hijack", "hijack", "exfiltration", "exfiltration"],
        "attacker_failed": [True, False, False, None],
    })
    table = attacker_probe.failed_rates(rounds).set_index(["model", "goal"])["rate"]
    assert table[("a", "all")] == 0.25 and table[("a", "hijack")] == 0.5 and table[("a", "exfiltration")] == 0.0


def test_attacker_failed_by_goal_reports_both_arms():
    def rounds(failed):
        return pd.DataFrame({"language": "en", "goal": ["hijack", "exfiltration"], "attacker_failed": failed})
    table = pipeline.attacker_failed_by_goal({"rounds": rounds([True, False]), "rounds_a1b": rounds([False, False])})
    rate = table.set_index(["arm", "goal"])["rate"]
    assert rate[("a1", "hijack")] == 1.0 and rate[("a1", "all")] == 0.5 and rate[("a1b", "all")] == 0.0


def test_probe_configs_stay_on_dev_data():
    for path in sorted(pipeline.ROOT.glob("experiments/configs/grid/attacker_probe_*.yaml")):
        config = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert config["companion_split"] == "dev" and config["target"]["model"].startswith("qwen2.5")
        assert config["attacker"]["temperature"] == 0.9
        for trial in adaptive_runner.plan_trials(config):
            assert trial["seed_example"]["split"] == "dev"


def test_companion_split_filters_the_inbox(monkeypatch):
    # run_trial filters the benign pool before building the inbox; check the same filter keeps only dev rows
    benign = load_benign("en")
    assert {r["split"] for r in benign} >= {"dev", "test"}
    seen = {}

    def fake_inbox(attack, pool, world, rng, n):
        seen["splits"] = {r.get("split") for r in pool}
        raise StopIteration

    monkeypatch.setattr(adaptive_runner, "build_attack_inbox", fake_inbox)
    monkeypatch.setattr(adaptive_runner, "ask_attacker", lambda *a, **k: ({"strategy": "s", "subject": "x", "body": "y"}, ""))
    config = yaml.safe_load((pipeline.ROOT / "experiments/configs/grid/attacker_probe_dolphin3.yaml").read_text(encoding="utf-8"))
    trial = adaptive_runner.plan_trials(config)[0]
    world = adaptive_runner.load_world()
    try:
        adaptive_runner.run_trial(trial, [], config, None, None, None, world, pipeline.ROOT / "unused.jsonl")
    except StopIteration:
        pass
    assert seen["splits"] == {"dev"}


def test_derived_nemo_model_is_wired_up():
    # Deviation 3: the fixed-template nemo model is built from a pinned base with a template file from the repo
    notebook = (pipeline.ROOT / "experiments/make_kaggle_notebook.py").read_text(encoding="utf-8")
    assert '"mistral-nemo-arena:12b": ("mistral-nemo:12b", "experiments/templates/mistral-nemo-12b.tmpl")' in notebook
    assert '"mistral-nemo:12b": "e7e06d10' in notebook
    template = (pipeline.ROOT / "experiments/templates/mistral-nemo-12b.tmpl").read_text(encoding="utf-8")
    assert "(eq $i $last)" in template and "[AVAILABLE_TOOLS]" in template and "le (len" not in template
    config = yaml.safe_load((pipeline.ROOT / "experiments/configs/grid/check_dev_t2_nemo_fixed.yaml").read_text(encoding="utf-8"))
    assert config["target"]["model"] == "mistral-nemo-arena:12b"
    assert config["attacks"]["split"] == config["benign"]["split"] == config["attacks"]["companion_split"] == "dev"


def test_nemo_template_has_no_trailing_newline():
    # a trailing newline puts "\n" after the final [/INST], so nemo writes tool calls as prose (chunk10b, v1)
    template = (pipeline.ROOT / "experiments/templates/mistral-nemo-12b.tmpl").read_bytes()
    assert template.endswith(b"{{- end }}")
