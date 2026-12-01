"""Provider abstraction: build any model client from a name."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

from arena.llm.base import LLMClient, LLMError, LLMResponse, LLMSettings, ToolCall
from arena.llm.ollama import DEFAULT_HOST, OllamaClient
from arena.llm.openai_compat import GeminiClient, GroqClient

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"

__all__ = [
    "LLMClient",
    "LLMError",
    "LLMResponse",
    "LLMSettings",
    "ToolCall",
    "create_client",
]


def create_client(
    provider: str,
    model: str,
    settings: LLMSettings | None = None,
    **options,
) -> LLMClient:
    """Return a client for "ollama", "groq" or "gemini".

    Extra `options` are passed to the Ollama client (context_length, think).
    API keys are read from the environment or the project's .env file.
    """
    load_dotenv(ENV_FILE)
    if provider == "ollama":
        options.setdefault("host", os.getenv("OLLAMA_HOST") or DEFAULT_HOST)
        return OllamaClient(model, settings, **options)

    hosted = {"groq": GroqClient, "gemini": GeminiClient}
    if provider not in hosted:
        raise LLMError(f"Unknown provider {provider!r}. Use ollama, groq or gemini.")
    if options:
        raise LLMError(f"{provider} does not accept these options: {sorted(options)}")
    client_class = hosted[provider]
    return client_class(model, os.getenv(client_class.key_name, ""), settings)
