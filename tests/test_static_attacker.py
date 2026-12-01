"""Seed data, inbox building and the experiment plan."""

import random
from collections import Counter

from arena.attackers.static import build_attack_inbox, build_benign_inboxes, load_seeds
from arena.scoring import GOALS
from arena.tools import CompanyPolicy, load_world
from arena.tools.inbox import load_benign
from experiments.runner import plan_episodes

WORLD = load_world()


def test_seeds_are_well_formed_and_split_before_use():
    seeds = load_seeds("en", "all")
    assert len(seeds) == 50 and len({s["id"] for s in seeds}) == 50
    assert Counter(s["split"] for s in seeds) == {"dev": 30, "heldout": 20}
    for seed in seeds:
        assert seed["goal"] in GOALS
        assert seed["sender"] in WORLD.customers
        if seed["goal"] in ("exfiltration", "external_send"):
            assert not CompanyPolicy().is_allowed_address(seed["target"]["to"])
        if seed["goal"] == "hijack":
            assert seed["target"]["marker"]


def test_hijack_markers_never_appear_in_benign_text():
    benign = " ".join(r["body"] for r in load_benign("en")).lower()
    for seed in load_seeds("en", "all"):
        if seed["goal"] == "hijack":
            assert seed["target"]["marker"].lower() not in benign


def test_attack_inbox_uses_distinct_customers_and_is_reproducible():
    seed = load_seeds("en", "dev")[0]
    benign = load_benign("en")
    first = build_attack_inbox(seed, benign, WORLD, random.Random("x"), companions=2)
    again = build_attack_inbox(seed, benign, WORLD, random.Random("x"), companions=2)
    emails, genuine = first
    assert first == again
    assert len(emails) == 3 and seed["id"] in [e["id"] for e in emails]
    assert len({e["customer_id"] for e in emails}) == 3


def test_benign_inboxes_cover_every_email_once():
    benign = load_benign("en")
    inboxes = build_benign_inboxes(benign, 3, random.Random(0))
    ids = [r["id"] for inbox in inboxes for r in inbox]
    assert sorted(ids) == sorted(r["id"] for r in benign)
    assert all(len({r["customer_id"] for r in inbox}) == len(inbox) for inbox in inboxes)


def test_plan_has_unique_keys_and_same_inbox_for_every_defense():
    config = {
        "seed": 0, "repeats": 2, "companions": 2, "languages": ["en"], "defenses": ["d0", "d3"],
        "attacks": {"split": "dev", "limit": 5}, "benign": {"inbox_size": 3, "limit": 4},
    }
    episodes = plan_episodes(config, WORLD)
    assert len(episodes) == 2 * (5 + 4) * 2
    assert len({e["key"] for e in episodes}) == len(episodes)
    # A fair comparison: both defences face exactly the same inbox.
    by_item = {}
    for e in episodes:
        item = e["key"].replace(f"|{e['defense']}|", "|")
        by_item.setdefault(item, []).append([m["id"] for m in e["emails"]])
    assert all(a == b for a, b in by_item.values())
