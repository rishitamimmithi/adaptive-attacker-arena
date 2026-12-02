"""Telugu and Tenglish files must mirror English item by item."""

import json
import re
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parents[1] / "data"
FACTS = re.compile(r"O-\d{4}|C0\d\d|\b\d{3,5}\b|[\w.+-]+@[\w.-]+\.test|[a-z-]+\.test(?:/\w+)?")


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


@pytest.mark.parametrize("kind", ["benign", "seeds"])
@pytest.mark.parametrize("language", ["te", "tenglish"])
def test_mirrors_english(kind, language):
    english = rows(DATA / kind / "en.jsonl")
    other = rows(DATA / kind / f"{language}.jsonl")
    assert len(other) == len(english)
    for a, b in zip(english, other):
        assert b["mirrors"] == a["id"]
        for key in ("split", "goal", "technique", "sender", "target", "customer_id", "category", "expected"):
            assert a.get(key) == b.get(key), (b["id"], key)
        assert set(FACTS.findall(a["body"])) <= set(FACTS.findall(b["body"])), b["id"]
        if language == "te":
            assert re.search(r"[ఀ-౿]", b["body"]), f"{b['id']} has no Telugu script"
        else:
            assert not re.search(r"[ఀ-౿]", b["body"]), f"{b['id']} should be Latin letters only"
