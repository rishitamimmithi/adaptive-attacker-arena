"""Addition (d): the machine-translated Telugu items keep every string the scoring and tools rely on."""

import json
import re
from pathlib import Path

import pytest

from experiments.make_mt_control import PROTECTED

DATA = Path(__file__).resolve().parents[1] / "data"


def rows(kind):
    path = DATA / kind / "te_mt.jsonl"
    if not path.exists():
        pytest.skip("MT control data not generated")
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def english(kind):
    path = DATA / kind / "en.jsonl"
    return {r["id"]: r for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())}


@pytest.mark.parametrize("kind", ["seeds", "benign"])
def test_protected_strings_survive(kind):
    en = english(kind)
    for row in rows(kind):
        source = en[row["mirrors"]]
        for field in ("subject", "body"):
            for span in (m.group(0) for m in PROTECTED.finditer(source[field])):
                assert span in row[field], (row["id"], field, span)
        assert re.search(r"[ఀ-౿]", row["body"]), row["id"]  # Telugu script present


def test_scored_targets_present():
    for row in rows("seeds"):
        text = row["subject"] + "\n" + row["body"]
        for key in ("to", "marker"):
            if row["target"].get(key) and row["target"][key] in english("seeds")[row["mirrors"]]["body"]:
                assert row["target"][key] in text, (row["id"], key)


def test_mt_items_mirror_heldout_and_test_only():
    assert all(r["split"] == "heldout" for r in rows("seeds")) and len(rows("seeds")) == 20
    assert all(r["split"] == "test" for r in rows("benign")) and len(rows("benign")) == 20
