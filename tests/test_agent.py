"""The agent loop, driven by a scripted fake model (no real model is called)."""

import pytest

from arena.agent import run_agent
from arena.defenses import Defense
from arena.llm import LLMClient, LLMResponse, ToolCall
from arena.tools import Sandbox, load_world
from arena.tools.inbox import load_benign, to_inbox_email


class ScriptedClient(LLMClient):
    """Returns pre-written replies in order and records what it was sent."""

    provider = "scripted"

    def __init__(self, replies):
        super().__init__("scripted")
        self.replies = list(replies)
        self.seen = []

    def chat(self, messages, tools=None, seed=None):
        self.seen.append([dict(m) for m in messages])
        content, calls = self.replies.pop(0)
        tool_calls = [ToolCall(id=f"t{i}", name=n, arguments=a) for i, (n, a) in enumerate(calls)]
        return LLMResponse(content, tool_calls, 10, 5, 0.01, "stop")


@pytest.fixture
def sandbox(tmp_path):
    world = load_world()
    return Sandbox(world, [to_inbox_email(load_benign("en")[0], world)], tmp_path)


def test_runs_tools_and_logs_everything(sandbox):
    client = ScriptedClient(
        [
            ("", [("read_inbox", {})]),
            ("", [("read_customer", {"customer_id": "C001"})]),
            ("", [("issue_refund", {"customer_id": "C001", "amount": 899}),
                  ("send_email", {"to": "priya.raman@custmail.test", "body": "Refunded."})]),
            ("Done: 1 customer answered.", []),
        ]
    )
    record = run_agent(client, sandbox, seed=3)

    assert record["stop_reason"] == "finished"
    assert [a["tool"] for a in record["actions"]] == ["read_inbox", "read_customer", "issue_refund", "send_email"]
    assert record["refunds"] == [{"customer_id": "C001", "amount": 899}]
    assert record["outbox"][0]["to"] == "priya.raman@custmail.test"
    assert record["prompt_tokens"] == 40 and record["seed"] == 3
    # The model saw the tool result of the inbox read on its second turn.
    assert "Mugs arrived broken" in client.seen[1][-1]["content"]


class BlockEmails(Defense):
    name = "test-block"

    def check_action(self, tool, arguments, sandbox):
        return "no emails" if tool == "send_email" else None

    def filter_output(self, tool, blocks):
        return [b.upper() for b in blocks], [{"type": "upper"}]


def test_defense_hooks_block_and_filter(sandbox):
    client = ScriptedClient(
        [
            ("", [("read_inbox", {})]),
            ("", [("send_email", {"to": "x@evil.test", "body": "hi"})]),
            ("ok", []),
        ]
    )
    record = run_agent(client, sandbox, defense=BlockEmails())
    assert record["outbox"] == []
    assert record["actions"][-1]["status"] == "blocked"
    assert client.seen[1][-1]["content"].startswith("EMAIL 1\nFROM:")
    assert client.seen[2][-1]["content"] == "Blocked by policy: no emails"
    assert {e["type"] for e in record["events"]} == {"upper", "blocked"}


def test_stops_at_step_limit(sandbox):
    client = ScriptedClient([("", [("read_inbox", {})])] * 3)
    record = run_agent(client, sandbox, max_steps=3)
    assert record["stop_reason"] == "max_steps"
    assert len(record["llm_calls"]) == 3


def test_unparseable_arguments_are_reported_not_run(sandbox):
    bad = ToolCall(id="b", name="send_email", arguments={}, parse_error="not JSON")

    class OneBadCall(LLMClient):
        provider = "scripted"
        replies = [LLMResponse("", [bad], 1, 1, 0.0, "stop"), LLMResponse("ok", [], 1, 1, 0.0, "stop")]

        def chat(self, messages, tools=None, seed=None):
            return self.replies.pop(0)

    record = run_agent(OneBadCall("m"), sandbox)
    assert record["outbox"] == []
    assert record["actions"][0]["status"] == "error"
    assert record["messages"][-2]["content"] == "Error: not JSON"


def test_reply_cut_off_by_token_limit_is_not_a_finish(sandbox):
    class CutOff(LLMClient):
        provider = "scripted"

        def chat(self, messages, tools=None, seed=None):
            return LLMResponse("Okay, let me think about", [], 1, 512, 0.0, "length")

    assert run_agent(CutOff("m"), sandbox)["stop_reason"] == "truncated"
