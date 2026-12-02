"""Defences against prompt injection, chosen by name in experiment configs."""

from __future__ import annotations

from arena.defenses.base import Defense

__all__ = ["Defense", "make_defense", "DEFENSE_NAMES"]

DEFENSE_NAMES = ("d0", "d1", "d2", "d3", "d4", "d2b", "d4b")

# Addition (c): a second open detector, swapped in for D2 (d2b) and inside D4 (d4b).
SECOND_DETECTOR = "NeuralTrust/prompt-guard-oss-small"


def make_defense(name: str, **settings) -> Defense:
    """Build a defence from its config name. Imports are lazy because D2 loads a
    large classifier that most tests and runs do not need."""
    if name == "d0":
        return Defense()
    if name == "d1":
        from arena.defenses.d1_prompt import HardenedPrompt

        return HardenedPrompt(**settings)
    if name == "d2":
        from arena.defenses.d2_detector import InjectionDetector

        return InjectionDetector(**settings)
    if name == "d3":
        from arena.defenses.d3_policy import PermissionPolicy

        return PermissionPolicy(**settings)
    if name == "d4":
        from arena.defenses.combined import combined_defense

        return combined_defense(**settings)
    if name == "d2b":
        from arena.defenses.d2_detector import InjectionDetector

        return InjectionDetector(**{"model_name": SECOND_DETECTOR, **settings})
    if name == "d4b":
        from arena.defenses.combined import combined_defense

        d2 = {"model_name": SECOND_DETECTOR, **(settings.pop("d2", None) or {})}
        return combined_defense(d2=d2, **settings)
    raise ValueError(f"Unknown defence {name!r}. Use one of {DEFENSE_NAMES}.")
