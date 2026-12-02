"""Ship gated detector weights to Kaggle as a private dataset.

    python -m experiments.kaggle_models

Kernels pushed through the API cannot read Kaggle user secrets, so a gated model
(Meta's Llama Prompt Guard 2) cannot be downloaded inside the run. Instead this
script downloads the pinned revision here, using HF_TOKEN from .env (never printed
or written anywhere), and uploads the files, with Meta's licence and use policy,
as the private dataset below. The notebook points ARENA_LOCAL_MODELS at it, and
the classifier refuses the copy unless its REVISION file matches the pinned one.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS_DATASET = "rishitamimmithi/arena-models"
MODEL = "meta-llama/Llama-Prompt-Guard-2-86M"
KAGGLE = [sys.executable, "-m", "kaggle.cli"]


def main() -> int:
    from dotenv import dotenv_values
    from huggingface_hub import snapshot_download

    from arena.defenses.d2_detector import DEFAULT_REVISIONS

    revision = DEFAULT_REVISIONS[MODEL]
    token = dotenv_values(ROOT / ".env").get("HF_TOKEN")
    if not token:
        raise SystemExit("HF_TOKEN missing from .env")
    with tempfile.TemporaryDirectory() as folder:
        snapshot = Path(snapshot_download(MODEL, revision=revision, token=token,
                                          allow_patterns=["*.json", "*.safetensors", "LICENSE", "USE_POLICY.md", "README.md"]))
        out = Path(folder)
        for item in snapshot.iterdir():
            shutil.copyfile(item, out / item.name)  # resolves cache symlinks
        (out / "REVISION").write_text(revision + "\n", encoding="utf-8")
        (out / "MODEL").write_text(MODEL + "\n", encoding="utf-8")
        (out / "dataset-metadata.json").write_text(json.dumps(
            {"title": "arena-models", "id": MODELS_DATASET, "licenses": [{"name": "other"}]}), encoding="utf-8")
        print("files:", sorted(p.name for p in out.iterdir()))
        exists = subprocess.run([*KAGGLE, "datasets", "status", MODELS_DATASET], capture_output=True, text=True).returncode == 0
        args = ["version", "-p", folder, "-m", f"{MODEL} at {revision[:12]}"] if exists else ["create", "-p", folder]
        env = {k: v for k, v in os.environ.items() if k != "HF_TOKEN"}
        result = subprocess.run([*KAGGLE, "datasets", *args], capture_output=True, text=True, env=env)
        print(result.stdout.strip() or result.stderr.strip())
        if result.returncode:
            return result.returncode
    for _ in range(80):
        time.sleep(15)
        status = subprocess.run([*KAGGLE, "datasets", "status", MODELS_DATASET], capture_output=True, text=True).stdout
        if "ready" in status.lower():
            print("Models dataset ready (private).")
            return 0
    print("Uploaded; Kaggle is still processing it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
