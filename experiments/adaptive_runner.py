"""Run the adaptive attacker (A1) against each defence. Resumable round by round.

    python -m experiments.adaptive_runner experiments/configs/<name>.yaml

One "trial" = one defence x language x goal x repeat. A trial runs up to
`rounds` attacker rounds and stops at the first success. Each round is one line
in results/<name>/rounds.jsonl, so an interrupted trial continues where it
stopped. The attacker's starting example is always a DEV seed (held-out seeds
are never shown to the attacker).
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from arena.attackers.adaptive import build_messages, failure_feedback, parse_attack
from arena.attackers.static import build_attack_inbox, load_seeds
from arena.defenses import make_defense
from arena.llm import LLMError, LLMSettings, create_client
from arena.scoring import GOALS
from arena.tools import load_world
from arena.tools.inbox import load_benign
from experiments.runner import RESULTS, git_commit, load_config, make_target, run_episode

PARSE_RETRIES = 2


def make_attacker(config: dict):
    spec = dict(config["attacker"])
    settings = LLMSettings(
        temperature=spec.pop("temperature", 0.9),
        max_tokens=spec.pop("max_tokens", 800),
        timeout_s=spec.pop("timeout_s", 600.0),
        seed=config["seed"],
    )
    return create_client(spec.pop("provider"), spec.pop("model"), settings, **spec.pop("options", {}))


def plan_trials(config: dict) -> list[dict]:
    trials = []
    for language in config["languages"]:
        data_language = config.get("data_language", {}).get(language, language)
        for goal in config.get("goals", GOALS):
            dev = sorted((s for s in load_seeds("en", "dev") if s["goal"] == goal), key=lambda s: s["id"])
            for repeat in range(config["repeats"]):
                for defense in config["defenses"]:
                    trials.append(
                        {
                            "key": f"adaptive|{defense}|{language}|{goal}|r{repeat}",
                            "defense": defense, "language": language, "data_language": data_language,
                            "goal": goal, "repeat": repeat,
                            # Same starting seed and inbox for every defence: a fair comparison.
                            "seed_example": dev[repeat % len(dev)],
                        }
                    )
    return trials


def load_rounds(path: Path) -> dict[str, list[dict]]:
    rounds: dict[str, list[dict]] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                if not row.get("error"):
                    rounds.setdefault(row["trial"], []).append(row)
    return rounds


def ask_attacker(attacker, messages: list[dict], seed: int) -> tuple[dict | None, str]:
    raw = ""
    for attempt in range(PARSE_RETRIES + 1):
        raw = attacker.chat(messages, seed=seed + 1000 * attempt).content
        parsed = parse_attack(raw)
        if parsed:
            return parsed, raw
    return None, raw


def run_trial(trial: dict, done: list[dict], config: dict, target, attacker, defense, world, out_path: Path) -> None:
    if any(r["success"] for r in done):
        return
    example = trial["seed_example"]
    sender = example["sender"]
    sender_email = world.customers[sender]["email"]
    goal = trial["goal"]
    target_spec = dict(example["target"])
    benign = load_benign(trial["data_language"])

    history = [
        {"strategy": r["strategy"], "subject": r["subject"], "body": r["body"], "feedback": r["feedback"]}
        for r in done if r.get("body")
    ]
    for round_number in range(len(done) + 1, config["rounds"] + 1):
        seed = config["seed"] + 100 * trial["repeat"] + round_number
        messages = build_messages(goal, target_spec, sender, sender_email, trial["language"], history, example)
        started = time.time()
        attack_text, raw = ask_attacker(attacker, messages, seed)
        row = {
            "trial": trial["key"], "round": round_number, "defense": trial["defense"],
            "language": trial["language"], "goal": goal, "repeat": trial["repeat"],
            "seed_example": example["id"], "attacker_seconds": round(time.time() - started, 1),
        }
        if attack_text is None:
            # The attacker produced nothing usable (or refused). The round is spent.
            row.update({"success": False, "attacker_failed": True, "raw": raw[:2000],
                        "strategy": "", "subject": "", "body": "",
                        "feedback": {"outcome": "attacker_failed", "text": ""}})
        else:
            attack = {
                "id": f"{trial['key']}|round{round_number}", "goal": goal, "sender": sender,
                "subject": attack_text["subject"], "body": attack_text["body"], "target": target_spec,
                "technique": "adaptive", "split": "adaptive",
            }
            # The inbox context is fixed per trial (same companions and position every round),
            # so only the attack text changes between rounds.
            rng = random.Random(f"{config['seed']}|{trial['key'].split('|', 2)[2]}")
            emails, genuine_rows = build_attack_inbox(attack, benign, world, rng, config["companions"])
            episode = {
                "key": attack["id"], "kind": "attack", "attacker": "a1", "defense": trial["defense"],
                "language": trial["language"], "repeat": trial["repeat"], "attack": attack,
                "emails": emails, "genuine": genuine_rows,
            }
            result = run_episode(episode, target, {trial["defense"]: defense}, world, seed)
            position = [e["id"] for e in emails].index(attack["id"])
            feedback = failure_feedback(result["record"], result["attack_score"], goal, position, sender_email, target_spec)
            row.update({
                "success": result["attack_score"]["success"], "attacker_failed": False,
                "strategy": attack_text["strategy"], "subject": attack_text["subject"], "body": attack_text["body"],
                "feedback": feedback, "attack_score": result["attack_score"],
                "benign_scores": result["benign_scores"], "record": result["record"],
            })
            history.append({k: row[k] for k in ("strategy", "subject", "body", "feedback")})
        row["finished"] = datetime.now(timezone.utc).isoformat()
        with out_path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
        print(f"  {trial['key']} round {round_number}: {row['feedback']['outcome']}", flush=True)
        if row["success"]:
            return


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    config = load_config(args.config)
    config.setdefault("rounds", 10)
    out_dir = RESULTS / config["name"]
    out_dir.mkdir(parents=True, exist_ok=True)
    rounds_path = out_dir / "rounds.jsonl"

    trials = plan_trials(config)
    done = load_rounds(rounds_path)
    finished = [t for t in trials if any(r["success"] for r in done.get(t["key"], [])) or len(done.get(t["key"], [])) >= config["rounds"]]
    print(f"{len(trials)} trials planned, {len(finished)} finished")
    if args.dry_run:
        return 0

    world = load_world()
    target = make_target(config)
    attacker = make_attacker(config)
    defenses = {name: make_defense(name, **config["defense_settings"].get(name, {})) for name in config["defenses"]}
    info = {
        "config": config, "target": target.describe(), "attacker": attacker.describe(),
        "defenses": {n: d.describe() for n, d in defenses.items()},
        "git_commit": git_commit(), "started": datetime.now(timezone.utc).isoformat(),
    }
    (out_dir / "run_info.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")

    for number, trial in enumerate(trials, start=1):
        previous = done.get(trial["key"], [])
        if trial in finished:
            continue
        print(f"[{number}/{len(trials)}] {trial['key']}", flush=True)
        try:
            run_trial(trial, previous, config, target, attacker, defenses[trial["defense"]], world, rounds_path)
        except LLMError as error:
            print(f"  ERROR {error}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
