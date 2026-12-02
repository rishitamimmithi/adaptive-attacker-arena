"""Push the Kaggle runner notebook as a private kernel, set to run one chunk.

    python -m experiments.kaggle_push chunk00_check
    python -m experiments.kaggle_push chunk00_check --download   # fetch the output zip into results/

Needs the Kaggle CLI token in ~/.kaggle/kaggle.json (never in this repo). The
kernel is private, GPU T4 x2, internet on. The GH_TOKEN secret must be attached
to the kernel once in the Kaggle web UI; it stays attached across pushes.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "experiments" / "kaggle_run.ipynb"
KERNEL_ID = "rishitamimmithi/notebook4a2de9befc"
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
    "dataset_sources": [],
    "kernel_sources": [],
    "competition_sources": [],
    "model_sources": [],
}


def kaggle(*args: str) -> str:
    result = subprocess.run([*KAGGLE, *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit(f"kaggle {' '.join(args)} failed:\n{result.stdout}\n{result.stderr}")
    return result.stdout


def push(chunk: str) -> None:
    if not (ROOT / "experiments" / "chunks" / f"{chunk}.yaml").exists():
        raise SystemExit(f"No chunk called {chunk}")
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    settings = notebook["cells"][1]
    source = "".join(settings["source"])
    source, count = re.subn(r'^CHUNK = "[^"]*"', f'CHUNK = "{chunk}"', source, flags=re.M)
    if count != 1:
        raise SystemExit("Could not find the CHUNK line in the settings cell")
    settings["source"] = source.splitlines(keepends=True)
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "kaggle_run.ipynb").write_text(json.dumps(notebook, indent=1), encoding="utf-8")
        Path(folder, "kernel-metadata.json").write_text(json.dumps(METADATA, indent=1), encoding="utf-8")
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
