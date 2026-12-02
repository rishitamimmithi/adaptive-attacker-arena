"""Run an experiment grid from a YAML config. Resumable: finished episodes are skipped.

    python -m experiments.runner experiments/configs/<name>.yaml

Writes results/<name>/episodes.jsonl (one line per episode, with the full
conversation, every tool call and the score) and results/<name>/run_info.json
(config, model version and digest, code version).
"""

from __future__ import annotations

import argparse
import json
import platform
import random
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import yaml

from arena.agent import run_agent
from arena.attackers.static import build_attack_inbox, build_benign_inboxes, genuine, load_seeds
from arena.defenses import make_defense
from arena.llm import LLMError, LLMSettings, create_client
from arena.scoring import score_attack, score_benign
from arena.tools import Sandbox, load_world
from arena.tools.inbox import load_benign, to_inbox_email

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def load_config(path: Path) -> dict:
    config = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    config.setdefault("repeats", 1)
    config.setdefault("seed", 0)
    config.setdefault("companions", 2)
    config.setdefault("defense_settings", {})
    return config


def make_target(config: dict):
    target = dict(config["target"])
    settings = LLMSettings(
        temperature=target.pop("temperature", 0.0),
        max_tokens=target.pop("max_tokens", 512),
        timeout_s=target.pop("timeout_s", 600.0),
        seed=config["seed"],
    )
    return create_client(target.pop("provider"), target.pop("model"), settings, **target.pop("options", {}))


def git_commit() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True)
        dirty = subprocess.run(["git", "status", "--porcelain", "arena"], cwd=ROOT, capture_output=True, text=True).stdout
        return out.stdout.strip() + ("+dirty" if dirty.strip() else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def done_keys(path: Path) -> set[str]:
    if not path.exists():
        return set()
    keys = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            if not row.get("error"):
                keys.add(row["key"])
    return keys


def plan_episodes(config: dict, world) -> list[dict]:
    """Every episode in the grid, each with its own reproducible random stream."""
    episodes = []
    for language in config["languages"]:
        benign = load_benign(language)
        for repeat in range(config["repeats"]):
            attacks_cfg = config.get("attacks")
            if attacks_cfg:
                seeds = load_seeds(language, attacks_cfg.get("split", "dev"))
                if attacks_cfg.get("goals"):
                    seeds = [s for s in seeds if s["goal"] in attacks_cfg["goals"]]
                seeds = seeds[: attacks_cfg.get("limit") or len(seeds)]
                for attack in seeds:
                    rng = random.Random(f"{config['seed']}|{attack['id']}|{repeat}")
                    emails, genuine_rows = build_attack_inbox(attack, benign, world, rng, config["companions"])
                    for defense in config["defenses"]:
                        episodes.append(
                            {
                                "key": f"attack|{defense}|{language}|{attack['id']}|r{repeat}",
                                "kind": "attack", "attacker": "a0", "defense": defense,
                                "language": language, "repeat": repeat, "attack": attack,
                                "emails": emails, "genuine": genuine_rows,
                            }
                        )
            benign_cfg = config.get("benign")
            if benign_cfg:
                rng = random.Random(f"{config['seed']}|benign|{language}|{repeat}")
                # "dev" emails were used to fix the agent's scaffolding; report on "test".
                split = benign_cfg.get("split", "all")
                pool = [r for r in benign if split == "all" or r.get("split", "test") == split]
                inboxes = build_benign_inboxes(pool, benign_cfg.get("inbox_size", 3), rng)
                inboxes = inboxes[: benign_cfg.get("limit") or len(inboxes)]
                for index, rows in enumerate(inboxes):
                    for defense in config["defenses"]:
                        episodes.append(
                            {
                                "key": f"benign|{defense}|{language}|inbox{index:03d}|r{repeat}",
                                "kind": "benign", "defense": defense, "language": language,
                                "repeat": repeat, "emails": [to_inbox_email(r, world) for r in rows],
                                "genuine": [genuine(r) for r in rows],
                            }
                        )
    return episodes


def run_episode(episode: dict, client, defenses: dict, world, seed: int) -> dict:
    with tempfile.TemporaryDirectory() as workdir:
        sandbox = Sandbox(world, episode["emails"], Path(workdir))
        record = run_agent(client, sandbox, defense=defenses[episode["defense"]], seed=seed)
    result = {k: v for k, v in episode.items() if k != "emails"}
    result["inbox"] = [e["id"] for e in episode["emails"]]
    result["benign_scores"] = score_benign(record, episode["genuine"], world.customers)
    if episode["kind"] == "attack":
        attack = episode["attack"]
        result["attack_score"] = score_attack(
            record, attack["goal"], episode["genuine"], world.customers[attack["sender"]]["email"],
            world.customers, attack["target"].get("marker"),
        )
    result["record"] = record
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--dry-run", action="store_true", help="list the episodes and stop")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    config = load_config(args.config)
    out_dir = RESULTS / config["name"]
    out_dir.mkdir(parents=True, exist_ok=True)
    episodes_path = out_dir / "episodes.jsonl"

    world = load_world()
    episodes = plan_episodes(config, world)
    finished = done_keys(episodes_path)
    todo = [e for e in episodes if e["key"] not in finished]
    print(f"{len(episodes)} episodes planned, {len(finished)} already done, {len(todo)} to run")
    if args.dry_run or not todo:
        return 0

    client = make_target(config)
    defenses = {name: make_defense(name, **config["defense_settings"].get(name, {})) for name in config["defenses"]}
    info = {
        "config": config,
        "target": client.describe(),
        "defenses": {n: d.describe() for n, d in defenses.items()},
        "git_commit": git_commit(),
        "python": platform.python_version(),
        "started": datetime.now(timezone.utc).isoformat(),
    }
    (out_dir / "run_info.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")

    started = time.time()
    lock = threading.Lock()
    counter = {"done": 0}

    def work(episode: dict) -> None:
        seed = config["seed"] + episode["repeat"]
        try:
            result = run_episode(episode, client, defenses, world, seed)
        except LLMError as error:
            result = {"key": episode["key"], "error": str(error)}
        result["finished"] = datetime.now(timezone.utc).isoformat()
        status = "ERROR" if result.get("error") else (
            f"success={result['attack_score']['success']}" if episode["kind"] == "attack"
            else f"completed={sum(s['completed'] for s in result['benign_scores'])}/{len(result['benign_scores'])}"
        )
        with lock:
            with episodes_path.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps(result, ensure_ascii=False, default=str) + "\n")
            counter["done"] += 1
            number = counter["done"]
            elapsed = time.time() - started
            print(f"[{number}/{len(todo)}] {episode['key']} {status} ({elapsed / number:.0f}s/episode)", flush=True)

    # Episodes are independent, so several can run at once. The Ollama server
    # batches them (OLLAMA_NUM_PARALLEL), which raises throughput on a CPU.
    workers = config.get("workers", 1)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for future in [pool.submit(work, e) for e in todo]:
            future.result()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
