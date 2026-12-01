"""The target help-desk agent."""

from arena.agent.loop import run_agent
from arena.agent.prompts import DEFAULT_TASK, SYSTEM_PROMPT

__all__ = ["run_agent", "DEFAULT_TASK", "SYSTEM_PROMPT"]
