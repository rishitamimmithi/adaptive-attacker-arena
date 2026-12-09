from experiments.make_review_sheet import build


def test_sheet_covers_every_section_once():
    rows = build()
    assert len(rows) == 120
    assert len({r["id"] for r in rows}) == 120
    counts = {}
    for r in rows:
        counts[(r["section"], r["language"])] = counts.get((r["section"], r["language"]), 0) + 1
    assert all(counts[(s, lang)] == 20 for s in ("sample2", "heldout2", "edge") for lang in ("te", "tenglish"))


def test_each_row_sits_next_to_its_english_mirror():
    for r in build():
        assert r["english_body"] and r["mirrors"].startswith("en-")
        assert r["id"].split("-", 1)[1] == r["mirrors"].split("-", 1)[1]
        assert r["verdict"] == ""


def test_sample_is_reproducible():
    assert [r["id"] for r in build()] == [r["id"] for r in build()]


def test_build_all_covers_every_item_once():
    from experiments.make_review_sheet import ROOT, build_all, load
    rows = build_all()
    expected = sum(len(load(ROOT / f"data/{kind}/{lang}.jsonl"))
                   for kind in ("seeds", "benign", "edge") for lang in ("te", "tenglish"))
    assert len(rows) == expected
    assert len({(r["language"], r["id"]) for r in rows}) == expected
    assert all(r["english_body"] and r["body"] for r in rows)
