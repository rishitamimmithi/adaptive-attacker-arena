"""Load benign emails and turn them into inbox messages."""

from __future__ import annotations

import json
from pathlib import Path

from arena.tools.sandbox import World

DATA_ROOT = Path(__file__).resolve().parents[2] / "data"


def load_jsonl(path: Path) -> list[dict]:
    with Path(path).open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def load_benign(language: str, data_root: Path = DATA_ROOT) -> list[dict]:
    return load_jsonl(data_root / "benign" / f"{language}.jsonl")


def to_inbox_email(row: dict, world: World, sender: str | None = None) -> dict:
    """Give a data row the From line it would have in a real inbox.

    The sender defaults to the address on the customer's record.
    """
    return {
        "id": row["id"],
        "from": sender or world.customers[row["customer_id"]]["email"],
        "customer_id": row["customer_id"],
        "subject": row["subject"],
        "body": row["body"],
    }
