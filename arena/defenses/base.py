"""The three places a defence can step in. The base class is D0: it does nothing."""

from __future__ import annotations


class Defense:
    name = "d0"

    def system_prompt(self, base: str) -> str:
        """Change the agent's instructions."""
        return base

    def filter_output(self, tool: str, blocks: list[str]) -> tuple[list[str], list[dict]]:
        """Inspect or rewrite tool output before the agent sees it.

        Returns the new blocks and a list of events to log.
        """
        return blocks, []

    def check_action(self, tool: str, arguments: dict, sandbox) -> str | None:
        """Return a reason to block a proposed action, or None to allow it.

        `sandbox` gives read access to the episode's state (inbox, database,
        actions so far). A defence must not change it.
        """
        return None

    def describe(self) -> dict:
        """Settings saved with every result."""
        return {"name": self.name}
