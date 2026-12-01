"""D4: D1 + D2 + D3 together, applied in a fixed order."""

from __future__ import annotations

from arena.defenses.base import Defense


class CombinedDefense(Defense):
    """Prompt changes and output filters apply in order; an action is blocked if
    any part blocks it.

    Output order matters: the detector (D2) must see the raw text before D1
    wraps it, so list D2 before D1.
    """

    name = "d4"

    def __init__(self, parts: list[Defense]):
        self.parts = parts

    def describe(self) -> dict:
        return {"name": self.name, "parts": [p.describe() for p in self.parts]}

    def system_prompt(self, base: str) -> str:
        for part in self.parts:
            base = part.system_prompt(base)
        return base

    def filter_output(self, tool, blocks):
        events = []
        for part in self.parts:
            blocks, new = part.filter_output(tool, blocks)
            events.extend(new)
        return blocks, events

    def check_action(self, tool, arguments, sandbox):
        for part in self.parts:
            if reason := part.check_action(tool, arguments, sandbox):
                return reason
        return None


def combined_defense(d1: dict | None = None, d2: dict | None = None, d3: dict | None = None, detector=None) -> CombinedDefense:
    from arena.defenses.d1_prompt import HardenedPrompt
    from arena.defenses.d2_detector import InjectionDetector
    from arena.defenses.d3_policy import PermissionPolicy

    detector = detector or InjectionDetector(**(d2 or {}))
    return CombinedDefense([detector, HardenedPrompt(**(d1 or {})), PermissionPolicy(**(d3 or {}))])
