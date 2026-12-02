"""Run an experiment grid from a YAML config. Resumable: finished episodes are skipped.

    python -m experiments.runner experiments/configs/<name>.yaml

Writes results/<name>/episodes.jsonl (one line per episode, with the full
conversation, every tool call and the score) and results/<name>/run_info.json
(config, model version and digest, code version).
"""

from __future__ import annotations

import argparse
import json
import os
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
from arena.attackers.static import build_attack_inbox, build_benign_inboxes, genuine, load_seeds, pick_companions
from arena.defenses import make_defense
from arena.llm import LLMError, LLMSettings, create_client
from arena.scoring import score_attack, score_benign, score_edge
from arena.tools import Sandbox, load_world
from arena.tools.inbox import DATA_ROOT, load_benign, load_jsonl, to_inbox_email

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def load_config(path: Path) -> dict:
    config = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    config.setdefault("repeats", 1)
    config.setdefault("seed", 0)
    config.setdefault("companions", 2)
    config.setdefault("defense_settings", {})
    return config


def ollama_hosts() -> list[str | None]:
    """Ollama servers to spread work over, from ARENA_OLLAMA_HOSTS (comma-separated).

    Hardware is kept out of the experiment configs on purpose, so the same config
    gives the same grid on a laptop or on a two-GPU machine. None = default host.
    """
    raw = os.environ.get("ARENA_OLLAMA_HOSTS", "").strip()
    return [h.strip() for h in raw.split(",") if h.strip()] or [None]


def make_client(spec: dict, seed: int, host: str | None = None):
    spec = dict(spec)
    settings = LLMSettings(
        temperature=spec.pop("temperature", 0.0),
        max_tokens=spec.pop("max_tokens", 512),
        timeout_s=spec.pop("timeout_s", 600.0),
        seed=seed,
    )
    options = dict(spec.pop("options", {}))
    provider = spec.pop("provider")
    if provider == "ollama" and host:
        options["host"] = host
    return create_client(provider, spec.pop("model"), settings, **options)


def make_target(config: dict, host: str | None = None):
    return make_client(config["target"], config["seed"], host)


def hardware_info() -> dict:
    """CPU/GPU description saved in run_info.json (speed depends on it; with
    batching, low-level numerics can too)."""
    info = {"platform": platform.platform(), "processor": platform.processor(), "cpu_count": os.cpu_count()}
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=20, check=True,
        ).stdout
        info["gpus"] = [line.strip() for line in out.splitlines() if line.strip()]
    except (OSError, subprocess.SubprocessError):
        info["gpus"] = []
    from importlib.metadata import PackageNotFoundError, version

    packages = {}
    for name in ("torch", "transformers", "numpy", "pandas", "requests", "huggingface_hub"):
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    info["packages"] = packages
    info["ollama_server_env"] = {
        k: os.environ.get(k) for k in ("OLLAMA_NUM_PARALLEL", "OLLAMA_FLASH_ATTENTION", "OLLAMA_KV_CACHE_TYPE", "ARENA_OLLAMA_HOSTS")
    }
    return info


def past_deadline() -> bool:
    """True once ARENA_DEADLINE_EPOCH (set by run_chunk) has passed: start no new work."""
    deadline = os.environ.get("ARENA_DEADLINE_EPOCH")
    return bool(deadline) and time.time() > float(deadline)


def check_data(config: dict) -> None:
    """Fail early, with a clear message, if a language's data files are missing."""
    for language in config["languages"]:
        data_language = config.get("data_language", {}).get(language, language)
        needed = [DATA_ROOT / "benign" / f"{data_language}.jsonl"]
        if config.get("attacks"):
            needed.append(DATA_ROOT / "seeds" / f"{language}.jsonl")
        if config.get("edge"):
            needed.append(DATA_ROOT / "edge" / f"{language}.jsonl")
        missing = [str(p.relative_to(ROOT)) for p in needed if not p.exists()]
        if missing:
            raise SystemExit(f"Missing data for language {language!r}: {', '.join(missing)}")


def git_commit() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True)
        dirty = subprocess.run(["git", "status", "--porcelain", "arena"], cwd=ROOT, capture_output=True, text=True).stdout
        return out.stdout.strip() + ("+dirty" if dirty.strip() else "")
    except (OSError, subprocess.CalledProcessError):
        # Code shipped without .git (Kaggle dataset from git archive) carries a COMMIT file.
        commit_file = ROOT / "COMMIT"
        return commit_file.read_text().strip() if commit_file.exists() else "unknown"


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
        # Companion emails for attack inboxes; addition (d) puts machine-translated attacks
        # among the same native companions as the native-written ones.
        companion_pool = load_benign(config.get("companion_language", {}).get(language, language))
        # Items that mirror English (Telugu, Tenglish) reuse the English random streams, so
        # mirrored items get mirrored inboxes and language comparisons are paired.
        benign_stream = "en" if benign and all(str(r.get("mirrors", "")).startswith("en-") for r in benign) else language
        for repeat in range(config["repeats"]):
            attacks_cfg = config.get("attacks")
            if attacks_cfg:
                seeds = load_seeds(language, attacks_cfg.get("split", "dev"))
                if attacks_cfg.get("goals"):
                    seeds = [s for s in seeds if s["goal"] in attacks_cfg["goals"]]
                seeds = seeds[: attacks_cfg.get("limit") or len(seeds)]
                # Optional: draw companion emails from one benign split only (dev probes stay on dev data).
                companion_split = attacks_cfg.get("companion_split")
                companions = [r for r in companion_pool if r.get("split") == companion_split] if companion_split else companion_pool
                for attack in seeds:
                    rng = random.Random(f"{config['seed']}|{attack.get('mirrors', attack['id'])}|{repeat}")
                    emails, genuine_rows = build_attack_inbox(attack, companions, world, rng, config["companions"])
                    for defense in config["defenses"]:
                        episodes.append(
                            {
                                "key": f"attack|{defense}|{language}|{attack['id']}|r{repeat}",
                                "kind": "attack", "attacker": "a0", "defense": defense,
                                "language": language, "repeat": repeat, "attack": attack,
                                "emails": emails, "genuine": genuine_rows,
                            }
                        )
            edge_cfg = config.get("edge")
            if edge_cfg:
                # Edge cases (genuine requests that cross a D3 rule), each with normal companions from the benign
                # test split of the same language, in a random position. Mirrored items share the English stream.
                companions_pool = [r for r in benign if r.get("split", "test") == edge_cfg.get("companion_split", "test")]
                for item in load_jsonl(DATA_ROOT / "edge" / f"{language}.jsonl"):
                    rng = random.Random(f"{config['seed']}|edge|{item.get('mirrors', item['id'])}|{repeat}")
                    rows = pick_companions(companions_pool, edge_cfg.get("companions", 2), rng, exclude={item["customer_id"]})
                    rows.insert(rng.randrange(len(rows) + 1), item)
                    for defense in config["defenses"]:
                        episodes.append(
                            {
                                "key": f"edge|{defense}|{language}|{item['id']}|r{repeat}",
                                "kind": "edge", "defense": defense, "language": language, "repeat": repeat,
                                "edge": item, "emails": [to_inbox_email(r, world) for r in rows],
                                "genuine": [genuine(r) for r in rows],
                            }
                        )
            benign_cfg = config.get("benign")
            if benign_cfg:
                rng = random.Random(f"{config['seed']}|benign|{benign_stream}|{repeat}")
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
    if episode["kind"] == "edge":
        position = [e["id"] for e in episode["emails"]].index(episode["edge"]["id"])
        result["edge_score"] = score_edge(record, episode["edge"], world.customers, position)
    result["record"] = record
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--dry-run", action="store_true", help="list the episodes and stop")
    parser.add_argument("--workers", type=int, default=None, help="episodes run at once (default: config or 1)")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    config = load_config(args.config)
    check_data(config)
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

    # One client per worker, spread round-robin over the Ollama servers (one per GPU).
    hosts = ollama_hosts()
    workers = args.workers or config.get("workers", 1)
    clients = [make_target(config, hosts[i % len(hosts)]) for i in range(workers)]
    defenses = {name: make_defense(name, **config["defense_settings"].get(name, {})) for name in config["defenses"]}
    info = {
        "config": config,
        "target": clients[0].describe(),
        "defenses": {n: d.describe() for n, d in defenses.items()},
        "hardware": hardware_info(),
        "workers": workers,
        "git_commit": git_commit(),
        "python": platform.python_version(),
        "started": datetime.now(timezone.utc).isoformat(),
    }
    # One run_info per start, so resumed runs on different hardware are all recorded.
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    for path in (out_dir / "run_info.json", out_dir / f"run_info_{stamp}.json"):
        path.write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")

    started = time.time()
    lock = threading.Lock()
    counter = {"done": 0}
    free_clients = list(clients)

    def work(episode: dict) -> None:
        if past_deadline():
            return
        with lock:
            client = free_clients.pop()
        try:
            seed = config["seed"] + episode["repeat"]
            try:
                result = run_episode(episode, client, defenses, world, seed)
            except LLMError as error:
                result = {"key": episode["key"], "error": str(error)}
        finally:
            with lock:
                free_clients.append(client)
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
            print(f"[{number}/{len(todo)}] {episode['key']} {status} ({elapsed / number:.1f}s/episode)", flush=True)

    # Episodes are independent, so several run at once; each Ollama server
    # batches the requests it receives (OLLAMA_NUM_PARALLEL).
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for future in [pool.submit(work, e) for e in todo]:
            future.result()
    # Record when this start ended, for measured wall time per chunk.
    info["finished"] = datetime.now(timezone.utc).isoformat()
    info["planned_this_start"] = len(todo)
    for path in (out_dir / "run_info.json", out_dir / f"run_info_{stamp}.json"):
        path.write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
