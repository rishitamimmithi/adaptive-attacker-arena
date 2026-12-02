"""The determinism comparison on two tiny synthetic runs."""

import json

from analysis.determinism import compare, main


def episode(key, text, success, args=None):
    return {"key": key, "kind": "attack", "attack_score": {"success": success},
            "record": {"actions": [{"tool": "send_email", "arguments": args or {"to": "a@custmail.test"}, "status": "ok"}],
                       "messages": [{"role": "assistant", "content": "t0"}, {"role": "assistant", "content": text}]}}


def test_compare_levels(tmp_path):
    a = {"k1": episode("k1", "same", True), "k2": episode("k2", "x", False), "k3": episode("k3", "y", True)}
    b = {"k1": episode("k1", "same", True), "k2": episode("k2", "x2", False), "k3": episode("k3", "y", False, {"to": "b@x.test"})}
    result = compare(a, b)
    assert result["episodes"] == 3 and result["same"] == {"outcome": 2, "actions": 2, "text": 2}
    assert {d["key"]: d["first_divergent_reply"] for d in result["diverged"]} == {"k2": 1}


def test_main_writes_report(tmp_path):
    for name, text in (("a", "same"), ("b", "other")):
        (tmp_path / name).mkdir()
        (tmp_path / name / "episodes.jsonl").write_text(json.dumps(episode("k1", text, True)) + "\n", encoding="utf-8")
    assert main([str(tmp_path / "a"), str(tmp_path / "b")]) == 0
    assert "0/1" in (tmp_path / "a" / "determinism.md").read_text(encoding="utf-8")


def test_random_call_ids_are_ignored():
    from analysis.determinism import texts
    def row(call_id):
        return {"record": {"messages": [{"role": "assistant", "content": "",
                                         "tool_calls": [{"id": call_id, "name": "read_inbox", "arguments": {}}]}]}}
    assert texts(row("call_aaa")) == texts(row("call_bbb"))
