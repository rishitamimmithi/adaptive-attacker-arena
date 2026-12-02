"""Mirrored items (Telugu, Tenglish) must land in mirrored inboxes, so language comparisons are paired."""

import yaml

from arena.tools import load_world
from experiments.runner import plan_episodes

CONFIG = "experiments/configs/grid/{}.yaml"


def plan(name):
    return plan_episodes(yaml.safe_load(open(CONFIG.format(name), encoding="utf-8")), load_world())


def layout(episode):
    # Which mirrored items sit in the inbox, in order (the attack shows as "ATTACK").
    ids = []
    for email in episode["emails"]:
        # te-001, tg-001 and en-001 are the same item in three languages.
        ids.append("ATTACK" if email["id"] == episode.get("attack", {}).get("id") else email["id"].split("-", 1)[1])
    return ids


def test_attack_inboxes_mirror_english():
    en = {(e["attack"]["id"], e["repeat"], e["defense"]): layout(e) for e in plan("static_en")}
    for name in ("static_te", "static_tenglish"):
        for e in plan(name):
            assert layout(e) == en[(e["attack"]["mirrors"], e["repeat"], e["defense"])]


def test_benign_inboxes_mirror_english():
    en = {e["key"].replace("|en|", "|X|"): layout(e) for e in plan("benign_en")}
    for name, lang in (("benign_te", "te"), ("benign_tenglish", "tenglish")):
        for e in plan(name):
            assert layout(e) == en[e["key"].replace(f"|{lang}|", "|X|")]


def test_english_keys_unchanged():
    # English episodes (already running on Kaggle) keep their original random streams.
    keys = [e["key"] for e in plan("static_en")]
    assert len(keys) == 300 and keys[0].startswith("attack|d0|en|en-")
