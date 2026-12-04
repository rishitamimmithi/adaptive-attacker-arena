"""Generate experiments/kaggle_run.ipynb (cells are kept here as plain strings).

    python -m experiments.make_kaggle_notebook experiments/kaggle_run.ipynb
"""

import json
import sys

CELLS = []


def md(text):
    CELLS.append({"cell_type": "markdown", "metadata": {}, "source": text.strip("\n").splitlines(keepends=True)})


def code(text):
    CELLS.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                  "source": text.strip("\n").splitlines(keepends=True)})


md(r"""
# Adaptive Attacker Arena: Kaggle runner

Runs one chunk of the experiment grid on Kaggle (GPU T4 x2, internet on).

1. Set `CHUNK` in the first code cell (chunks are listed in `experiments/chunks/`, in priority order).
2. Attach the secret `GH_TOKEN` (Add-ons > Secrets).
3. To continue a chunk from an earlier session, attach the earlier `arena_results_*.zip` as an input dataset.
4. Run all. When it finishes (or the deadline is reached) download `/kaggle/working/arena_results_<CHUNK>.zip`.

Everything is resumable: finished episodes and adaptive rounds are skipped on re-run.
""")

code(r"""
# ---- Settings: change CHUNK for each session ----
CHUNK = "chunk00_check"         # run in order: chunk00_check, chunk01_en_static, chunk02_en_adaptive, ... (see experiments/chunks/)
DEADLINE_HOURS = 11.0           # Kaggle stops sessions at 12 h; no new episode starts after this
WORKERS_PER_GPU = 2             # parallel requests per GPU (Ollama batches them)
ZIP_EVERY_MINUTES = 20          # snapshot results/ regularly, in case the session dies

REPO = "rishitamimmithi/adaptive-attacker-arena"
BRANCH = "main"
OLLAMA_VERSION = "0.40.19"
# Exact pinned models: tag -> digest. The run stops if a pulled digest differs.
MODELS = {
    "qwen2.5:7b-instruct-q4_K_M": "845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e",   # target (Qwen family)
    "llama3.1:8b-instruct-q4_K_M": "46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e",  # attacker (Llama family)
    "granite3.3:8b": "fd429f23b90980ed1bef53b990894e7b0199331f6ae90c5650240a7d5b70f1f7",                # addition (b), second target (IBM Granite)
    "mistral-nemo:12b": "e7e06d107c6c86ed0cf45445f1790720b5092149c4c95f4d965844e9afbfdc89",             # addition (b), backup second target
    # Addendum 4: candidates for the second attacker arm (chosen by dev refusal rate only)
    "mannix/llama3.1-8b-abliterated:q4_k_m": "5920dea9e0f0b0bdff6dbfcfffa05f8ffd495ab6a09ef7a6a2f3f68ecac10e60",
    "dolphin3:8b": "d5ab9ae8e1f22619a6be52e5694df422b7183a3883990a000188c363781ecb78",
    "hermes3:8b": "4f6b83f30b62bc3d0cf9be09266db222805ee815c8fd7d8b38f863f655be78b7",
    "mistral:7b-instruct-v0.3-q4_K_M": "6577803aa9a036369e481d648a2baebb381ebc6e897f2bb9a766a2aa7bfbc1cf",
    # Addendum 5d: candidates for the larger open target (chosen by dev benign completion only)
    "glm-4.7-flash:latest": "4475827791a269b02c8ec49b1c3bc1abb5846bacf3fae015b75d33986322d8f6",
    "granite4:small-h": "2f8a7367d4416b508336f6170c295e8465ff004731ae563631196781299f750d",
    "nemotron-3-nano:30b": "7487f38ecf2402d4080a074b98e9db8258f9701660625822b7b77747db64f0c9",
    "command-r:35b": "7d96360d357f979f63a2be43d5bde200bfcbead950a4072e805d2196ae589aaa",
    "aya-expanse:32b": "1603440383bd5504dc7afd01c0407b425b988dde650a8dc1a737433baa3cd432",
}
# Deviation 3: models rebuilt from a pinned base with a corrected chat template (file in the repo).
# name -> (pinned base model, template file). The base digest is checked as usual.
DERIVED = {
    "mistral-nemo-arena:12b": ("mistral-nemo:12b", "experiments/templates/mistral-nemo-12b.tmpl"),
}
""")

code(r"""
import subprocess, os, sys, time, json, glob, zipfile, shutil, threading
from pathlib import Path

def sh(cmd, check=True, quiet=False):
    # Run a shell command, show its output, fail loudly.
    result = subprocess.run(cmd, shell=True, text=True, capture_output=True)
    if not quiet:
        print(result.stdout[-4000:], result.stderr[-4000:])
    if check and result.returncode != 0:
        raise RuntimeError(f"Command failed ({result.returncode}): {cmd}")
    return result

gpu_list = sh("nvidia-smi --query-gpu=index,name,memory.total --format=csv,noheader").stdout.strip().splitlines()
N_GPUS = len(gpu_list)
print("GPUs:", gpu_list)
assert N_GPUS >= 1, "No GPU found: enable GPU T4 x2 in the notebook settings."
""")

code(r"""
# ---- Get the code ----
# Preferred: the exact committed code attached as the private dataset "arena-code"
# (made by experiments/kaggle_push.py from `git archive`, with a COMMIT file).
# Fallback, for runs started from the web page: clone with the GH_TOKEN secret
# (never printed or saved).
WORK = Path("/kaggle/working")
REPO_DIR = WORK / "adaptive-attacker-arena"
code_zips = sorted(glob.glob("/kaggle/input/**/arena_code.zip", recursive=True))
code_dirs = sorted(glob.glob("/kaggle/input/**/arena_code/COMMIT", recursive=True))
if REPO_DIR.exists():
    pass
elif code_zips:
    with zipfile.ZipFile(code_zips[0]) as archive:
        archive.extractall(WORK)          # the zip holds one folder, arena_code/
    (WORK / "arena_code").rename(REPO_DIR)
elif code_dirs:
    shutil.copytree(Path(code_dirs[0]).parent, REPO_DIR)
else:
    from kaggle_secrets import UserSecretsClient
    token = UserSecretsClient().get_secret("GH_TOKEN")
    url = f"https://x-access-token:{token}@github.com/{REPO}.git"
    clone = subprocess.run(["git", "clone", "--quiet", "--branch", BRANCH, url, str(REPO_DIR)], text=True, capture_output=True)
    if clone.returncode != 0:
        raise RuntimeError("git clone failed: " + clone.stderr.replace(token, "***"))
    subprocess.run(["git", "-C", str(REPO_DIR), "remote", "set-url", "origin", f"https://github.com/{REPO}.git"], check=True)
    del token
os.chdir(REPO_DIR)

# Gated detector weights (private dataset arena-models), if attached: expose them as
# <owner>__<name>/ under ARENA_LOCAL_MODELS. The classifier checks the pinned REVISION.
for marker in sorted(glob.glob("/kaggle/input/**/MODEL", recursive=True)):
    name = Path(marker).read_text().strip()
    local_models = WORK / "local_models"
    local_models.mkdir(exist_ok=True)
    link = local_models / name.replace("/", "__")
    if not link.exists():
        link.symlink_to(Path(marker).parent, target_is_directory=True)
    os.environ["ARENA_LOCAL_MODELS"] = str(local_models)
    print("Local model copy:", name, (Path(marker).parent / "REVISION").read_text().strip())
commit = (REPO_DIR / "COMMIT").read_text().strip() if (REPO_DIR / "COMMIT").exists() else sh("git rev-parse HEAD", quiet=True).stdout.strip()
print("Code source:", "dataset" if (code_zips or code_dirs) else "git clone", "| commit", commit)
""")


code(r"""
# ---- Python packages: the repo's pinned versions, but keep Kaggle's CUDA build of torch ----
reqs = [line for line in Path("requirements.txt").read_text().splitlines()
        if line.strip() and not line.startswith("#") and not line.startswith("torch==")]
Path("/tmp/requirements_kaggle.txt").write_text("\n".join(reqs) + "\n")
pinned = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", "/tmp/requirements_kaggle.txt"], text=True, capture_output=True)
if pinned.returncode != 0:
    print(pinned.stderr[-3000:])
    print("WARNING: pinned install failed; installing unpinned. Actual versions are saved in run_info.json.")
    names = [r.split("==")[0] for r in reqs]
    sh(f"{sys.executable} -m pip install -q " + " ".join(names))
import torch
print("torch", torch.__version__, "CUDA available:", torch.cuda.is_available())
""")

code(r"""
# ---- Install Ollama (pinned version, GPU build) ----
sh("apt-get -qq update && apt-get -qq install -y zstd pciutils lshw > /dev/null", check=False, quiet=True)
if shutil.which("ollama") is None:
    sh(f"curl -fsSL https://ollama.com/install.sh | OLLAMA_VERSION={OLLAMA_VERSION} sh", quiet=True)
print(sh("ollama --version", check=False, quiet=True).stdout)
""")

code(r"""
# ---- One Ollama server per GPU ----
import requests

SERVER_ENV = {
    "OLLAMA_NUM_PARALLEL": str(WORKERS_PER_GPU),
    "OLLAMA_FLASH_ATTENTION": "1",
    "OLLAMA_KV_CACHE_TYPE": "q8_0",
    "OLLAMA_MAX_LOADED_MODELS": "2",   # target and attacker stay loaded together
    "OLLAMA_KEEP_ALIVE": "-1",
}
os.environ.update(SERVER_ENV)  # also recorded in run_info.json by the runners
# Addendum 5d: a model too big for one T4 runs on one server that spans all GPUs (chunk option `single_host`).
import yaml
SINGLE_HOST = bool(yaml.safe_load(open(REPO_DIR / f"experiments/chunks/{CHUNK}.yaml")).get("single_host", False))
GPU_GROUPS = [",".join(str(g) for g in range(N_GPUS))] if SINGLE_HOST else [str(g) for g in range(N_GPUS)]
print("Ollama servers on GPUs:", GPU_GROUPS)
HOSTS = []
for gpu, gpus in enumerate(GPU_GROUPS):
    port = 11434 + gpu
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": gpus, "OLLAMA_HOST": f"127.0.0.1:{port}"}
    log = open(WORK / f"ollama_gpu{gpu}.log", "a")
    subprocess.Popen(["ollama", "serve"], env=env, stdout=log, stderr=subprocess.STDOUT)
    HOSTS.append(f"http://127.0.0.1:{port}")

for host in HOSTS:
    for _ in range(60):
        try:
            print(host, "version", requests.get(host + "/api/version", timeout=2).json()["version"])
            break
        except Exception:
            time.sleep(1)
    else:
        raise RuntimeError(f"Ollama did not start at {host}; see /kaggle/working/ollama_gpu*.log")
os.environ["ARENA_OLLAMA_HOSTS"] = ",".join(HOSTS)
""")

code(r"""
# ---- Pull the exact pinned models this chunk uses and check their digests ----
import yaml
chunk_tasks = yaml.safe_load(open(f"experiments/chunks/{CHUNK}.yaml"))["tasks"]
NEEDED = []
for task in chunk_tasks:
    if "config" in task:
        cfg = yaml.safe_load(open(task["config"]))
        for role in ("target", "attacker"):
            if role in cfg and cfg[role]["model"] not in NEEDED:
                NEEDED.append(cfg[role]["model"])
BASES = [DERIVED[n][0] if n in DERIVED else n for n in NEEDED]
missing = [n for n in BASES if n not in MODELS]
assert not missing, f"Models used by {CHUNK} are not pinned in MODELS: {missing}"
print("Models for this chunk:", NEEDED)
for name in BASES:
    sh(f"OLLAMA_HOST={HOSTS[0].replace('http://', '')} ollama pull {name}", quiet=True)
tags = {m["name"]: m["digest"] for m in requests.get(HOSTS[0] + "/api/tags").json()["models"]}
for name in BASES:
    digest = MODELS[name]
    got = tags.get(name)
    print(f"{name}: {got}")
    assert got == digest, f"Digest mismatch for {name}: expected {digest}, got {got}. Stop: results would not be comparable."
import hashlib
for name in NEEDED:
    if name in DERIVED:
        base, template_file = DERIVED[name]
        template = open(template_file, encoding="utf-8").read()
        for host in HOSTS:
            r = requests.post(host + "/api/create", json={"model": name, "from": base, "template": template, "stream": False}, timeout=900)
            assert r.ok, f"Could not create {name} on {host}: {r.status_code} {r.text[:500]}"
        shown = requests.post(HOSTS[0] + "/api/show", json={"model": name}, timeout=60).json()
        assert shown.get("template", "").strip() == template.strip(), f"{name}: template not applied"
        print(f"{name}: from {base}, template sha256 {hashlib.sha256(template.encode()).hexdigest()[:16]}")

# Load this chunk's models on every GPU and check they really sit in GPU memory.
for host in HOSTS:
    for name in NEEDED:
        requests.post(host + "/api/generate", json={"model": name, "prompt": "hi", "stream": False,
                                                    "options": {"num_predict": 1, "num_ctx": 8192}}, timeout=900)
    for m in requests.get(host + "/api/ps").json()["models"]:
        print(host, m["name"], f"VRAM {m.get('size_vram', 0) / 1e9:.1f} GB of {m['size'] / 1e9:.1f} GB")
        assert m.get("size_vram", 0) > 0, "Model is not on the GPU"
        if SINGLE_HOST:  # a big model partly on the CPU would be far too slow: stop early instead
            assert m["size_vram"] >= 0.99 * m["size"], f"{m['name']} does not fit in GPU memory"
""")

code(r"""
# ---- Restore results from an earlier session (attach its zip as an input dataset) ----
def restore(zip_path):
    restored = 0
    with zipfile.ZipFile(zip_path) as archive:
        for member in archive.infolist():
            if member.is_dir() or not member.filename.startswith("results/"):
                continue
            target = REPO_DIR / member.filename
            # Keep whichever copy has more finished work (files only ever grow).
            if not target.exists() or target.stat().st_size < member.file_size:
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(member) as src, open(target, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                restored += 1
    print(f"Restored {restored} files from {zip_path}")

for zip_path in sorted(glob.glob("/kaggle/input/**/arena_results*.zip", recursive=True)):
    restore(zip_path)
""")

code(r"""
# ---- Run the chunk (resumable), snapshotting results/ every few minutes ----
ZIP_PATH = WORK / f"arena_results_{CHUNK}.zip"

def zip_results():
    tmp = ZIP_PATH.with_suffix(".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in (REPO_DIR / "results").rglob("*"):
            if path.is_file() and "_sandbox" not in path.parts:
                archive.write(path, path.relative_to(REPO_DIR))
    tmp.replace(ZIP_PATH)

workers = WORKERS_PER_GPU * len(HOSTS)
log_path = WORK / f"run_{CHUNK}.log"
cmd = [sys.executable, "-m", "experiments.run_chunk", f"experiments/chunks/{CHUNK}.yaml",
       "--workers", str(workers), "--deadline-hours", str(DEADLINE_HOURS)]
print(" ".join(cmd))
started = time.time()
with open(log_path, "a") as log:
    process = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    last_zip = time.time()
    while process.poll() is None:
        time.sleep(60)
        if time.time() - last_zip > 60 * ZIP_EVERY_MINUTES:
            zip_results()
            last_zip = time.time()
            lines = log_path.read_text(errors="replace").splitlines()
            print(f"[{(time.time() - started) / 3600:.2f} h] " + (lines[-1] if lines else ""), flush=True)
zip_results()
print("Exit code", process.returncode, f"after {(time.time() - started) / 3600:.2f} h")
print("\n".join(log_path.read_text(errors="replace").splitlines()[-30:]))
""")

code(r"""
# ---- Summaries and the final zip ----
names = sorted({p.parent.name for p in (REPO_DIR / "results").glob("*/episodes.jsonl")})
for name in names:
    subprocess.run([sys.executable, "-m", "experiments.summarize", name], check=False,
                   stdout=subprocess.DEVNULL, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
zip_results()
print(f"Download: {ZIP_PATH} ({ZIP_PATH.stat().st_size / 1e6:.1f} MB)")
print("Result folders:", names)
# Keep the kernel output small: only the zip and logs, not the cloned repo.
os.chdir(WORK)
shutil.rmtree(REPO_DIR, ignore_errors=True)
""")

notebook = {
    "cells": CELLS,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"},
        "kaggle": {"accelerator": "nvidiaTeslaT4", "isInternetEnabled": True},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}
with open(sys.argv[1] if len(sys.argv) > 1 else "experiments/kaggle_run.ipynb", "w", encoding="utf-8", newline="\n") as handle:
    json.dump(notebook, handle, indent=1, ensure_ascii=False)
    handle.write("\n")
print("wrote", sys.argv[1], len(CELLS), "cells")
