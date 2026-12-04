"""Addendum 5d: larger-target candidates are pinned, run on dev data only, and use one server across both GPUs."""

import yaml

from analysis import pipeline

CANDIDATES = {"glm47flash": "glm-4.7-flash:latest", "granite4small": "granite4:small-h",
              "nemotron3nano": "nemotron-3-nano:30b", "commandr35": "command-r:35b", "ayaexpanse32": "aya-expanse:32b"}


def test_candidates_are_pinned_and_dev_only():
    notebook = (pipeline.ROOT / "experiments/make_kaggle_notebook.py").read_text(encoding="utf-8")
    for slug, model in CANDIDATES.items():
        assert f'"{model}": "' in notebook
        config = yaml.safe_load((pipeline.ROOT / f"experiments/configs/grid/check_dev_t5_{slug}.yaml").read_text(encoding="utf-8"))
        assert config["target"]["model"] == model and config["target"]["options"]["think"] is False
        assert config["benign"]["split"] == "dev" and "attacks" not in config
        assert config["defenses"] == ["d0", "d3", "d4"] and config["repeats"] == 1
        chunk = next(pipeline.ROOT.glob(f"experiments/chunks/chunk20*_t5_dev_{slug}.yaml"))
        assert yaml.safe_load(chunk.read_text(encoding="utf-8"))["single_host"] is True


def test_notebook_supports_one_server_across_gpus():
    notebook = (pipeline.ROOT / "experiments/make_kaggle_notebook.py").read_text(encoding="utf-8")
    assert 'get("single_host", False)' in notebook and "WORKERS_PER_GPU * len(HOSTS)" in notebook
