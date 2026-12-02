"""Defences against prompt injection, chosen by name in experiment configs."""

from __future__ import annotations

from arena.defenses.base import Defense

__all__ = ["Defense", "make_defense", "DEFENSE_NAMES"]

DEFENSE_NAMES = ("d0", "d1", "d2", "d3", "d4", "d2b", "d4b", "d2c", "d4c")

# Addition (c): a second open detector, swapped in for D2 (d2b) and inside D4 (d4b).
SECOND_DETECTOR = "NeuralTrust/prompt-guard-oss-small"
# A third, gated detector (needs the owner's HF access; shipped to Kaggle as a private dataset).
THIRD_DETECTOR = "meta-llama/Llama-Prompt-Guard-2-86M"
DETECTORS = {"b": SECOND_DETECTOR, "c": THIRD_DETECTOR}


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
    if name in ("d2b", "d2c"):
        from arena.defenses.d2_detector import InjectionDetector

        detector = InjectionDetector(**{"model_name": DETECTORS[name[-1]], **settings})
        detector.name = name
        return detector
    if name in ("d4b", "d4c"):
        from arena.defenses.combined import combined_defense

        d2 = {"model_name": DETECTORS[name[-1]], **(settings.pop("d2", None) or {})}
        combined = combined_defense(d2=d2, **settings)
        combined.name = name
        return combined
    raise ValueError(f"Unknown defence {name!r}. Use one of {DEFENSE_NAMES}.")
