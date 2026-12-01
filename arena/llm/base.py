"""Types shared by every model provider.

The rest of the project only sees these types, so swapping a model never changes
the agent, the defences or the scoring code.

Messages are plain dictionaries in one neutral shape:

    {"role": "system" | "user", "content": str}
    {"role": "assistant", "content": str, "tool_calls": [ToolCall.to_dict(), ...]}
    {"role": "tool", "tool_call_id": str, "name": str, "content": str}

Tools are described with the JSON-schema "function" format that all three
providers accept.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field


class LLMError(Exception):
    """A model call failed and retrying did not help."""


@dataclass
class ToolCall:
    """One tool the model asked to run."""

    id: str
    name: str
    arguments: dict
    # Set when the model produced arguments that are not a valid JSON object.
    parse_error: str | None = None
    # Provider-specific data that must be sent back unchanged on the next turn.
    extra: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class LLMResponse:
    """What came back from one model call."""

    content: str
    tool_calls: list[ToolCall]
    prompt_tokens: int
    completion_tokens: int
    latency_s: float
    finish_reason: str

    def to_message(self) -> dict:
        """The assistant message to append to the conversation history."""
        message = {"role": "assistant", "content": self.content}
        if self.tool_calls:
            message["tool_calls"] = [call.to_dict() for call in self.tool_calls]
        return message


@dataclass
class LLMSettings:
    """Sampling settings. They are saved with every result."""

    temperature: float = 0.0
    seed: int | None = 0
    max_tokens: int = 512
    timeout_s: float = 600.0


class LLMClient(ABC):
    """Interface that every provider implements."""

    provider: str

    def __init__(self, model: str, settings: LLMSettings | None = None):
        self.model = model
        self.settings = settings or LLMSettings()

    @abstractmethod
    def chat(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        seed: int | None = None,
    ) -> LLMResponse:
        """Send a conversation and return the reply.

        `seed` overrides the configured seed for this one call.
        """

    def describe(self) -> dict:
        """Everything needed to say which model produced a result."""
        return {
            "provider": self.provider,
            "model": self.model,
            "settings": asdict(self.settings),
        }
