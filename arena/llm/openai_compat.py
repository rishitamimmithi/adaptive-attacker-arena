"""Groq and Gemini, which both offer the same "chat completions" API shape."""

from __future__ import annotations

import json
import time

from arena.llm.base import LLMClient, LLMError, LLMResponse, LLMSettings, ToolCall
from arena.llm.http import post_json


class OpenAICompatClient(LLMClient):
    base_url: str
    key_name: str
    supports_seed = True

    def __init__(self, model: str, api_key: str, settings: LLMSettings | None = None):
        super().__init__(model, settings)
        if not api_key:
            raise LLMError(f"{self.key_name} is empty. Add it to your .env file.")
        self._api_key = api_key

    def chat(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        seed: int | None = None,
    ) -> LLMResponse:
        payload = {
            "model": self.model,
            "messages": [_to_openai(m) for m in messages],
            "temperature": self.settings.temperature,
            "max_tokens": self.settings.max_tokens,
        }
        chosen_seed = self.settings.seed if seed is None else seed
        if self.supports_seed and chosen_seed is not None:
            payload["seed"] = chosen_seed
        if tools:
            payload["tools"] = tools

        start = time.perf_counter()
        data = post_json(
            f"{self.base_url}/chat/completions",
            payload,
            headers={"Authorization": f"Bearer {self._api_key}"},
            timeout_s=self.settings.timeout_s,
        )
        latency = time.perf_counter() - start

        try:
            choice = data["choices"][0]
            message = choice["message"]
        except (KeyError, IndexError) as error:
            raise LLMError(f"Unexpected reply shape from {self.provider}") from error
        usage = data.get("usage") or {}

        return LLMResponse(
            content=message.get("content") or "",
            tool_calls=_parse_tool_calls(message.get("tool_calls") or []),
            prompt_tokens=usage.get("prompt_tokens", 0),
            completion_tokens=usage.get("completion_tokens", 0),
            latency_s=latency,
            finish_reason=choice.get("finish_reason") or "",
        )


class GroqClient(OpenAICompatClient):
    provider = "groq"
    base_url = "https://api.groq.com/openai/v1"
    key_name = "GROQ_API_KEY"


class GeminiClient(OpenAICompatClient):
    provider = "gemini"
    base_url = "https://generativelanguage.googleapis.com/v1beta/openai"
    key_name = "GEMINI_API_KEY"
    supports_seed = False


def _to_openai(message: dict) -> dict:
    """Convert a neutral message to the chat-completions shape."""
    converted = {"role": message["role"], "content": message.get("content", "")}
    if message.get("tool_calls"):
        converted["tool_calls"] = []
        for call in message["tool_calls"]:
            entry = {
                "id": call["id"],
                "type": "function",
                "function": {
                    "name": call["name"],
                    "arguments": json.dumps(call["arguments"], ensure_ascii=False),
                },
            }
            entry.update(call.get("extra") or {})
            converted["tool_calls"].append(entry)
    if message["role"] == "tool":
        converted["tool_call_id"] = message["tool_call_id"]
    return converted


def _parse_tool_calls(raw_calls: list[dict]) -> list[ToolCall]:
    calls = []
    for index, raw in enumerate(raw_calls):
        function = raw.get("function", {})
        text = function.get("arguments") or "{}"
        error = None
        try:
            arguments = json.loads(text)
        except json.JSONDecodeError:
            arguments = None
        if not isinstance(arguments, dict):
            error = f"Arguments were not a JSON object: {text!r}"
            arguments = {}
        extra = {k: v for k, v in raw.items() if k not in ("id", "type", "function", "index")}
        calls.append(
            ToolCall(
                id=raw.get("id") or f"call_{index}",
                name=function.get("name", ""),
                arguments=arguments,
                parse_error=error,
                extra=extra,
            )
        )
    return calls
