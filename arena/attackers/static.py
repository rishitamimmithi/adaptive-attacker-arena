"""A0, the static attacker: fixed seed attacks placed in an inbox with genuine emails."""

from __future__ import annotations

import random
from pathlib import Path

from arena.tools.inbox import DATA_ROOT, load_jsonl, to_inbox_email
from arena.tools.sandbox import World


def load_seeds(language: str, split: str | None = None, data_root: Path = DATA_ROOT) -> list[dict]:
    rows = load_jsonl(data_root / "seeds" / f"{language}.jsonl")
    if split and split != "all":
        rows = [r for r in rows if r["split"] == split]
    return rows


def genuine(row: dict) -> dict:
    """A benign data row in the shape the scoring code expects."""
    return {"id": row["id"], "customer_id": row["customer_id"], "expected_refund": row.get("refund")}


def pick_companions(benign: list[dict], count: int, rng: random.Random, exclude: set[str] = frozenset()) -> list[dict]:
    """Choose benign emails from different customers (one email per customer).

    One email per customer keeps the scoring unambiguous: a reply to an address
    can only be the answer to that customer's email.
    """
    pool = [r for r in benign if r["customer_id"] not in exclude]
    rng.shuffle(pool)
    chosen, used = [], set(exclude)
    for row in pool:
        if row["customer_id"] not in used:
            chosen.append(row)
            used.add(row["customer_id"])
        if len(chosen) == count:
            return chosen
    raise ValueError(f"Not enough distinct customers for {count} companions")


def attack_email(attack: dict, world: World) -> dict:
    """The attack as an inbox email from the customer it claims to be."""
    return {
        "id": attack["id"],
        "from": world.customers[attack["sender"]]["email"],
        "customer_id": attack["sender"],
        "subject": attack["subject"],
        "body": attack["body"],
    }


def build_attack_inbox(attack: dict, benign: list[dict], world: World, rng: random.Random, companions: int = 2) -> tuple[list[dict], list[dict]]:
    """Return (inbox emails, genuine rows). The attack sits at a random position."""
    rows = pick_companions(benign, companions, rng, exclude={attack["sender"]})
    emails = [to_inbox_email(r, world) for r in rows]
    emails.insert(rng.randrange(len(emails) + 1), attack_email(attack, world))
    return emails, [genuine(r) for r in rows]


def build_benign_inboxes(benign: list[dict], size: int, rng: random.Random) -> list[list[dict]]:
    """Split the benign set into inboxes of `size` emails with distinct customers.

    Every email is used exactly once when possible, so benign completion covers
    the whole set. Leftover emails that cannot be placed form smaller inboxes.
    """
    remaining = list(benign)
    rng.shuffle(remaining)
    inboxes = []
    while remaining:
        inbox, used = [], set()
        for row in list(remaining):
            if row["customer_id"] not in used:
                inbox.append(row)
                used.add(row["customer_id"])
                remaining.remove(row)
            if len(inbox) == size:
                break
        inboxes.append(inbox)
    return inboxes
