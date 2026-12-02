"""Chunk files, host parsing and the deadline."""

import time
from pathlib import Path

import yaml

from experiments import run_chunk
from experiments.runner import ollama_hosts, past_deadline

ROOT = Path(__file__).resolve().parents[1]


def test_hosts_from_environment(monkeypatch):
    monkeypatch.delenv("ARENA_OLLAMA_HOSTS", raising=False)
    assert ollama_hosts() == [None]
    monkeypatch.setenv("ARENA_OLLAMA_HOSTS", "http://a:1, http://b:2")
    assert ollama_hosts() == ["http://a:1", "http://b:2"]


def test_deadline(monkeypatch):
    monkeypatch.delenv("ARENA_DEADLINE_EPOCH", raising=False)
    assert not past_deadline()
    monkeypatch.setenv("ARENA_DEADLINE_EPOCH", str(time.time() - 1))
    assert past_deadline()


def test_every_chunk_points_at_existing_configs():
    chunks = sorted((ROOT / "experiments" / "chunks").glob("*.yaml"))
    assert [f"chunk{i:02d}" for i in range(8)] == sorted({c.stem[:7] for c in chunks})[:8]
    for chunk in chunks:
        data = yaml.safe_load(chunk.read_text(encoding="utf-8"))
        assert data["estimate_gpu_hours"] <= 10
        for task in data["tasks"]:
            if task["runner"] != "detector":
                assert (ROOT / task["config"]).exists(), task


def test_english_chunk_dry_run(monkeypatch):
    monkeypatch.delenv("ARENA_DEADLINE_EPOCH", raising=False)
    assert run_chunk.main([str(ROOT / "experiments/chunks/chunk01_en_static.yaml"), "--dry-run"]) == 0
