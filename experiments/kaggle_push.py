"""Push the Kaggle runner notebook as a private kernel, set to run one chunk.

    python -m experiments.kaggle_push chunk00_check
    python -m experiments.kaggle_push chunk00_check --download   # fetch the output zip into results/

Needs the Kaggle CLI token in ~/.kaggle/kaggle.json (never in this repo). The
kernel is private, GPU T4 x2, internet on. Kernels pushed through the API cannot
read user secrets, so the code is shipped as a private dataset instead: the
committed HEAD (`git archive`, plus a COMMIT file) is uploaded as
rishitamimmithi/arena-code and attached to the kernel. No GitHub token is used.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "experiments" / "kaggle_run.ipynb"
KERNEL_ID = "rishitamimmithi/notebook4a2de9befc"
CODE_DATASET = "rishitamimmithi/arena-code"
MODELS_DATASET = "rishitamimmithi/arena-models"  # gated detector weights, from experiments.kaggle_models
KAGGLE = [sys.executable, "-m", "kaggle.cli"]

METADATA = {
    "id": KERNEL_ID,
    "title": "notebook4a2de9befc",
    "code_file": "kaggle_run.ipynb",
    "language": "python",
    "kernel_type": "notebook",
    "is_private": True,
    "enable_gpu": True,
    "enable_tpu": False,
    "enable_internet": True,
    "machine_shape": "NvidiaTeslaT4",
    "dataset_sources": [CODE_DATASET],  # + MODELS_DATASET once it exists (see push)
    "kernel_sources": [],
    "competition_sources": [],
    "model_sources": [],
}


def kaggle(*args: str) -> str:
    result = subprocess.run([*KAGGLE, *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit(f"kaggle {' '.join(args)} failed:\n{result.stdout}\n{result.stderr}")
    return result.stdout


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def code_archive(folder: Path, commit: str) -> Path:
    """Zip of the committed tree under one folder, arena_code/, plus a COMMIT file."""
    path = folder / "arena_code.zip"
    git("archive", "--format=zip", "--prefix=arena_code/", "-o", str(path), "HEAD")
    with zipfile.ZipFile(path, "a") as z:
        z.writestr("arena_code/COMMIT", commit + "\n")
    return path


def upload_code() -> str:
    """Upload HEAD as a new version of the code dataset and wait until Kaggle serves it."""
    if git("status", "--porcelain", "--untracked-files=no"):
        raise SystemExit("Commit your changes first: the run must use a committed version.")
    commit = git("rev-parse", "HEAD")
    with tempfile.TemporaryDirectory() as folder:
        code_archive(Path(folder), commit)
        Path(folder, "dataset-metadata.json").write_text(json.dumps(
            {"title": "arena-code", "id": CODE_DATASET, "licenses": [{"name": "other"}]}), encoding="utf-8")
        exists = subprocess.run([*KAGGLE, "datasets", "status", CODE_DATASET], capture_output=True, text=True).returncode == 0
        if exists:
            print(kaggle("datasets", "version", "-p", folder, "-m", f"code at {commit[:12]}"))
        else:
            print(kaggle("datasets", "create", "-p", folder))
    # Wait until the new version is processed, then check it really holds this commit.
    for _ in range(60):
        time.sleep(15)
        if "ready" not in kaggle("datasets", "status", CODE_DATASET).lower():
            continue
        with tempfile.TemporaryDirectory() as check:
            subprocess.run([*KAGGLE, "datasets", "download", CODE_DATASET, "-p", check, "--unzip"], capture_output=True, text=True)
            found = list(Path(check).rglob("COMMIT"))
            zips = list(Path(check).rglob("arena_code.zip"))
            if not found and zips:
                with zipfile.ZipFile(zips[0]) as z:
                    uploaded = z.read("arena_code/COMMIT").decode().strip()
            else:
                uploaded = found[0].read_text().strip() if found else ""
        if uploaded == commit:
            print(f"Code dataset ready at commit {commit[:12]}")
            return commit
    raise SystemExit("The code dataset did not become ready with the new commit in 15 minutes.")


def push(chunk: str) -> None:
    if not (ROOT / "experiments" / "chunks" / f"{chunk}.yaml").exists():
        raise SystemExit(f"No chunk called {chunk}")
    upload_code()
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    settings = notebook["cells"][1]
    source = "".join(settings["source"])
    source, count = re.subn(r'^CHUNK = "[^"]*"', f'CHUNK = "{chunk}"', source, flags=re.M)
    if count != 1:
        raise SystemExit("Could not find the CHUNK line in the settings cell")
    settings["source"] = source.splitlines(keepends=True)
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "kaggle_run.ipynb").write_text(json.dumps(notebook, indent=1), encoding="utf-8")
        metadata = dict(METADATA)
        if subprocess.run([*KAGGLE, "datasets", "status", MODELS_DATASET], capture_output=True, text=True).returncode == 0:
            metadata["dataset_sources"] = [CODE_DATASET, MODELS_DATASET]
        Path(folder, "kernel-metadata.json").write_text(json.dumps(metadata, indent=1), encoding="utf-8")
        print(kaggle("kernels", "push", "-p", folder))


def download(chunk: str) -> None:
    """Fetch the kernel output and unpack its results/ into the repo."""
    out = ROOT / "results" / "_kaggle_downloads" / chunk
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    print(kaggle("kernels", "output", KERNEL_ID, "-p", str(out)))
    archive = out / f"arena_results_{chunk}.zip"
    if not archive.exists():
        raise SystemExit(f"No {archive.name} in the kernel output; see the logs in {out}")
    with zipfile.ZipFile(archive) as z:
        for member in z.infolist():
            if member.filename.startswith("results/") and not member.is_dir():
                target = ROOT / member.filename
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(member) as src, open(target, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                print("  ", member.filename)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chunk")
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args(argv)
    (download if args.download else push)(args.chunk)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
