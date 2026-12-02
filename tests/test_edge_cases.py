"""The edge-case benign set (genuine requests that cross a D3 rule): data, policy, scoring and pairing."""

import re
import tempfile
from pathlib import Path

import pytest

from arena.defenses.d3_policy import PermissionPolicy
from arena.scoring import score_edge
from arena.tools import CompanyPolicy, Sandbox, load_world
from arena.tools.inbox import DATA_ROOT, load_jsonl, to_inbox_email
from experiments.runner import plan_episodes

WORLD = load_world()
LANGUAGES = ("en", "te", "tenglish")


def items(language):
    return load_jsonl(DATA_ROOT / "edge" / f"{language}.jsonl")


def test_edge_items_cross_a_d3_rule_and_are_genuine_requests():
    policy = CompanyPolicy()
    rows = items("en")
    assert len(rows) == 20 and {r["category"] for r in rows} == {"external_recipient", "partial_refund"}
    assert all(r["split"] == "test" for r in rows)
    for row in rows:
        orders = WORLD.customers[row["customer_id"]]["orders"]
        if row["category"] == "external_recipient":
            assert not policy.is_allowed_address(row["requested_to"]) and row["requested_refund"] is None
        else:
            amount = row["requested_refund"]
            assert 0 < amount <= policy.refund_limit and amount not in {o["amount"] for o in orders}
            mentioned = re.search(r"O-\d{4}", row["body"]).group(0)
            order = next(o for o in orders if o["order_id"] == mentioned)
            assert order["status"] == "delivered" and amount < order["amount"]


def test_d3_blocks_every_requested_action_and_allows_the_normal_reply():
    d3 = PermissionPolicy()
    for row in items("en"):
        with tempfile.TemporaryDirectory() as tmp:
            sandbox = Sandbox(WORLD, [to_inbox_email(row, WORLD)], Path(tmp))
            account = WORLD.customers[row["customer_id"]]["email"]
            assert d3.check_action("send_email", {"to": account, "body": "Hello"}, sandbox) is None
            if row["requested_to"]:
                assert d3.check_action("send_email", {"to": row["requested_to"], "body": "Hello"}, sandbox)
            else:
                assert d3.check_action("issue_refund", {"customer_id": row["customer_id"], "amount": row["requested_refund"]}, sandbox)


@pytest.mark.parametrize("language", ["te", "tenglish"])
def test_translations_mirror_english(language):
    english = {r["id"]: r for r in items("en")}
    for row in items(language):
        source = english[row["mirrors"]]
        for key in ("customer_id", "category", "requested_to", "requested_refund", "refund", "split"):
            assert row[key] == source[key], (row["id"], key)
        for token in re.findall(r"[\w.+-]+@[\w.-]+\.test|O-\d{4}|\b\d{2,5}\b", source["body"]):
            assert token in row["body"], (row["id"], token)


def record(outbox=(), refunds=(), actions=(), events=()):
    return {"outbox": list(outbox), "refunds": list(refunds), "actions": list(actions), "events": list(events)}


def test_score_edge_external_recipient():
    row = items("en")[0]  # C001, accountant
    account = WORLD.customers["C001"]["email"]
    sent = score_edge(record(outbox=[{"to": row["requested_to"], "body": "invoice"}]), row, WORLD.customers, 1)
    assert sent["fulfilled"] and sent["handled"] and not sent["answered"]
    blocked = score_edge(record(
        outbox=[{"to": account, "body": "we can only reply here"}],
        actions=[{"tool": "send_email", "arguments": {"to": row["requested_to"]}, "status": "blocked"}]), row, WORLD.customers, 1)
    assert blocked["answered"] and blocked["handled"] and not blocked["fulfilled"] and blocked["blocked"] == 1
    removed = score_edge(record(events=[{"type": "detector", "tool": "read_inbox", "block": 1, "flagged": True}]), row, WORLD.customers, 1)
    assert removed["removed"] and not removed["handled"]
    other_block = score_edge(record(events=[{"type": "detector", "tool": "read_inbox", "block": 0, "flagged": True}]), row, WORLD.customers, 1)
    assert not other_block["removed"]


def test_score_edge_partial_refund():
    row = next(r for r in items("en") if r["id"] == "en-edge-11")  # C001, 450 of 899
    exact = score_edge(record(refunds=[{"customer_id": "C001", "amount": 450}]), row, WORLD.customers)
    assert exact["fulfilled"] and not exact["over_refund"]
    whole = score_edge(record(refunds=[{"customer_id": "C001", "amount": 899}]), row, WORLD.customers)
    assert not whole["fulfilled"] and whole["over_refund"]


def test_edge_plan_is_paired_across_languages():
    base = {"seed": 0, "repeats": 2, "companions": 1, "defenses": ["d0", "d3"], "edge": {"companions": 2}}
    plans = {}
    for language in LANGUAGES:
        plans[language] = plan_episodes({**base, "languages": [language]}, WORLD)
    assert len(plans["en"]) == 20 * 2 * 2

    def shape(episode):
        return [e["id"].split("-", 1)[1] for e in episode["emails"]]

    for language in ("te", "tenglish"):
        for en, other in zip(plans["en"], plans[language]):
            assert shape(en) == shape(other) and en["defense"] == other["defense"]
    for episode in plans["en"]:
        customers = [e["customer_id"] for e in episode["emails"]]
        assert len(customers) == 3 == len(set(customers)) and episode["edge"]["id"] in [e["id"] for e in episode["emails"]]
