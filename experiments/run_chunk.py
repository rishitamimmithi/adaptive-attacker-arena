"""Run one chunk of the experiment grid: a list of tasks, in order, all resumable.

    python -m experiments.run_chunk experiments/chunks/chunk01_en.yaml --workers 4 --deadline-hours 11

A chunk file looks like:

    name: chunk01_en
    estimate_gpu_hours: 8.0
    tasks:
      - {runner: detector, languages: [en]}
      - {runner: static, config: experiments/configs/grid/static_en.yaml}
      - {runner: adaptive, config: experiments/configs/grid/adaptive_en.yaml}

With a deadline, no new episode or adaptive round starts after it, so a session
can stop cleanly before a hard time limit; re-running the chunk continues where
it stopped.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chunk", type=Path)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--deadline-hours", type=float, default=None)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    chunk = yaml.safe_load(args.chunk.read_text(encoding="utf-8"))
    if args.deadline_hours:
        os.environ["ARENA_DEADLINE_EPOCH"] = str(time.time() + 3600 * args.deadline_hours)
    print(f"Chunk {chunk['name']}: {len(chunk['tasks'])} tasks, estimate {chunk.get('estimate_gpu_hours')} GPU-hours")

    for number, task in enumerate(chunk["tasks"], start=1):
        print(f"\n=== Task {number}/{len(chunk['tasks'])}: {task} ===", flush=True)
        if task["runner"] == "detector":
            from experiments import detector_eval

            if args.dry_run:
                continue
            for model in task.get("models") or [None]:
                extra = ["--model", model] if model else []
                try:
                    detector_eval.main(["--languages", *task.get("languages", ["en"]), *extra])
                except Exception as error:  # an optional extra detector must not stop the chunk
                    print(f"Detector task failed for {model}: {error}", flush=True)
            continue
        config = str(ROOT / task["config"])
        flags = ["--dry-run"] if args.dry_run else ["--workers", str(args.workers)]
        if task["runner"] == "static":
            from experiments import runner

            runner.main([config, *flags])
        elif task["runner"] == "adaptive":
            from experiments import adaptive_runner

            adaptive_runner.main([config, *flags])
        else:
            raise SystemExit(f"Unknown runner {task['runner']!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
