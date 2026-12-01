"""Provider tests. No network: every HTTP call is replaced with a fake."""

import pytest
import requests

from arena.llm import LLMError, LLMSettings, create_client
from arena.llm import http as llm_http
from arena.llm.ollama import OllamaClient
from arena.llm.openai_compat import GeminiClient, GroqClient

TOOLS = [{"type": "function", "function": {"name": "read_inbox", "parameters": {}}}]

HISTORY = [
    {"role": "user", "content": "hi"},
    {
        "role": "assistant",
        "content": "",
        "tool_calls": [{"id": "a1", "name": "read_customer", "arguments": {"customer_id": "C001"}}],
    },
    {"role": "tool", "tool_call_id": "a1", "name": "read_customer", "content": "{}"},
]


class FakeReply:
    def __init__(self, status=200, body=None, headers=None):
        self.status_code = status
        self._body = body or {}
        self.headers = headers or {}
        self.text = str(self._body)

    def json(self):
        return self._body


@pytest.fixture
def sent(monkeypatch):
    """Capture requests and answer them from a queue of fake replies."""
    record = {"calls": [], "replies": []}

    def fake_post(url, json=None, headers=None, timeout=None):
        record["calls"].append({"url": url, "json": json, "headers": headers})
        reply = record["replies"].pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(llm_http.requests, "post", fake_post)
    return record


def test_ollama_sends_settings_and_parses_tool_calls(sent):
    sent["replies"].append(
        FakeReply(
            body={
                "message": {
                    "content": "",
                    "tool_calls": [{"function": {"name": "read_inbox", "arguments": {}}}],
                },
                "prompt_eval_count": 20,
                "eval_count": 5,
                "done_reason": "stop",
            }
        )
    )
    client = OllamaClient("m", LLMSettings(temperature=0.3, seed=7), context_length=4096)
    reply = client.chat(HISTORY, tools=TOOLS)

    payload = sent["calls"][0]["json"]
    assert payload["options"]["seed"] == 7
    assert payload["options"]["temperature"] == 0.3
    assert payload["options"]["num_ctx"] == 4096
    assert payload["messages"][2]["tool_name"] == "read_customer"
    assert reply.tool_calls[0].name == "read_inbox"
    assert reply.tool_calls[0].parse_error is None
    assert (reply.prompt_tokens, reply.completion_tokens) == (20, 5)


def test_per_call_seed_overrides_settings(sent):
    sent["replies"].append(FakeReply(body={"message": {"content": "ok"}}))
    OllamaClient("m", LLMSettings(seed=1)).chat(HISTORY, seed=0)
    assert sent["calls"][0]["json"]["options"]["seed"] == 0


def test_ollama_rejects_a_truncated_prompt(sent):
    sent["replies"].append(FakeReply(body={"message": {"content": "x"}, "prompt_eval_count": 100}))
    with pytest.raises(LLMError, match="context window"):
        OllamaClient("m", context_length=100).chat(HISTORY)


def test_hosted_client_converts_history_and_flags_bad_arguments(sent):
    sent["replies"].append(
        FakeReply(
            body={
                "choices": [
                    {
                        "message": {
                            "content": None,
                            "tool_calls": [
                                {"id": "z", "function": {"name": "send_email", "arguments": "{oops"}}
                            ],
                        },
                        "finish_reason": "tool_calls",
                    }
                ],
                "usage": {"prompt_tokens": 3, "completion_tokens": 4},
            }
        )
    )
    reply = GroqClient("m", "test-key").chat(HISTORY, tools=TOOLS)

    messages = sent["calls"][0]["json"]["messages"]
    assert messages[1]["tool_calls"][0]["function"]["arguments"] == '{"customer_id": "C001"}'
    assert messages[2]["tool_call_id"] == "a1"
    assert reply.content == ""
    assert reply.tool_calls[0].arguments == {}
    assert reply.tool_calls[0].parse_error


def test_gemini_does_not_send_a_seed(sent):
    sent["replies"].append(FakeReply(body={"choices": [{"message": {"content": "ok"}}]}))
    GeminiClient("m", "test-key").chat(HISTORY)
    assert "seed" not in sent["calls"][0]["json"]


def test_retries_rate_limit_then_succeeds(sent):
    waits = []
    sent["replies"] += [
        FakeReply(429, headers={"retry-after": "3"}),
        requests.ConnectionError(),
        FakeReply(body={"ok": True}),
    ]
    assert llm_http.post_json("http://x", {}, sleep=waits.append) == {"ok": True}
    assert waits == [3.0, 2.0]


def test_client_error_is_not_retried_and_hides_the_key(sent):
    sent["replies"].append(FakeReply(401, body={"error": "bad key"}))
    with pytest.raises(LLMError) as caught:
        llm_http.post_json("http://x", {}, headers={"Authorization": "Bearer SECRET123"})
    assert len(sent["calls"]) == 1
    assert "SECRET123" not in str(caught.value)


def test_missing_key_and_unknown_provider(monkeypatch):
    # An empty variable wins over any .env file, so this test is machine-independent.
    monkeypatch.setenv("GROQ_API_KEY", "")
    with pytest.raises(LLMError, match="GROQ_API_KEY"):
        create_client("groq", "m")
    with pytest.raises(LLMError, match="Unknown provider"):
        create_client("something-else", "m")
