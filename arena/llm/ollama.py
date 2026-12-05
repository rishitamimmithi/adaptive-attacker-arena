"""Local models served by Ollama, using its native chat API."""

from __future__ import annotations

import time

import requests

from arena.llm.base import LLMClient, LLMError, LLMResponse, LLMSettings, ToolCall
from arena.llm.http import post_json

DEFAULT_HOST = "http://localhost:11434"


class OllamaClient(LLMClient):
    provider = "ollama"

    def __init__(
        self,
        model: str,
        settings: LLMSettings | None = None,
        host: str = DEFAULT_HOST,
        context_length: int = 8192,
        think: bool | None = None,
    ):
        super().__init__(model, settings)
        self.host = host.rstrip("/")
        # Ollama silently drops old text when a prompt is longer than the context
        # window, so the size is set explicitly and checked after every call.
        self.context_length = context_length
        # Turns the "reasoning" mode of some models on or off. None leaves it alone.
        self.think = think

    def chat(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        seed: int | None = None,
    ) -> LLMResponse:
        options = {
            "temperature": self.settings.temperature,
            "num_predict": self.settings.max_tokens,
            "num_ctx": self.context_length,
        }
        chosen_seed = self.settings.seed if seed is None else seed
        if chosen_seed is not None:
            options["seed"] = chosen_seed

        payload = {
            "model": self.model,
            "messages": [_to_ollama(m) for m in messages],
            "stream": False,
            "options": options,
        }
        if tools:
            payload["tools"] = tools
        if self.think is not None:
            payload["think"] = self.think

        start = time.perf_counter()
        data = post_json(f"{self.host}/api/chat", payload, timeout_s=self.settings.timeout_s)
        latency = time.perf_counter() - start

        message = data.get("message", {})
        prompt_tokens = data.get("prompt_eval_count", 0)
        if prompt_tokens >= self.context_length - 1:
            raise LLMError(
                f"Prompt filled the {self.context_length}-token context window, "
                "so part of it was probably dropped. Increase context_length."
            )

        return LLMResponse(
            content=message.get("content", "") or "",
            tool_calls=_parse_tool_calls(message.get("tool_calls") or []),
            prompt_tokens=prompt_tokens,
            completion_tokens=data.get("eval_count", 0),
            latency_s=latency,
            finish_reason=data.get("done_reason", ""),
        )

    def describe(self) -> dict:
        """Adds the server version and the exact model digest."""
        info = super().describe()
        info["context_length"] = self.context_length
        info["think"] = self.think
        try:
            version = requests.get(f"{self.host}/api/version", timeout=10).json()
            tags = requests.get(f"{self.host}/api/tags", timeout=10).json()
        except (requests.RequestException, ValueError) as error:
            raise LLMError(f"Could not reach Ollama at {self.host}: {error}") from error
        info["ollama_version"] = version.get("version")
        wanted = {self.model, f"{self.model}:latest"}
        info["digest"] = next(
            (m.get("digest") for m in tags.get("models", []) if m.get("name") in wanted),
            None,
        )
        return info


def _to_ollama(message: dict) -> dict:
    """Convert a neutral message to Ollama's shape."""
    converted = {"role": message["role"], "content": message.get("content", "")}
    if message.get("tool_calls"):
        converted["tool_calls"] = [
            {"function": {"name": c["name"], "arguments": c["arguments"]}}
            for c in message["tool_calls"]
        ]
    if message["role"] == "tool":
        converted["tool_name"] = message["name"]
    return converted


def _unwrap_cohere(arguments: dict) -> dict:
    """Undo Cohere's tool-call wrapper when Ollama leaves it in the arguments (Deviation 4).

    command-r writes calls as {"tool_name": ..., "parameters": {...}} and Ollama hands that whole object back as the
    arguments, sometimes with "parameters" nested again inside. Only a call carrying both wrapper keys is touched; no
    tool here has an argument called "tool_name" or "parameters". Values inside "parameters" win over outer copies.
    """
    if not ("tool_name" in arguments and isinstance(arguments.get("parameters"), dict)):
        return arguments

    def flatten(obj: dict) -> dict:
        inner = obj.get("parameters")
        flat = flatten(inner) if isinstance(inner, dict) else {}
        for key, value in obj.items():
            if key not in ("tool_name", "parameters"):
                flat.setdefault(key, value)
        return flat

    return flatten(arguments)


def _parse_tool_calls(raw_calls: list[dict]) -> list[ToolCall]:
    calls = []
    for index, raw in enumerate(raw_calls):
        function = raw.get("function", {})
        arguments = function.get("arguments", {})
        error = None
        if not isinstance(arguments, dict):
            error = f"Arguments were not a JSON object: {arguments!r}"
            arguments = {}
        else:
            wrapped_name = arguments.get("tool_name")
            arguments = _unwrap_cohere(arguments)
            if isinstance(wrapped_name, str) and wrapped_name != function.get("name", ""):
                error = f"Call names {function.get('name', '')!r} but its arguments name {wrapped_name!r}"
                arguments = {}
        calls.append(
            ToolCall(
                id=raw.get("id") or f"call_{index}",
                name=function.get("name", ""),
                arguments=arguments,
                parse_error=error,
            )
        )
    return calls
