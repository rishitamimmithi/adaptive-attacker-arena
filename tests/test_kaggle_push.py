import subprocess
import zipfile

from experiments.kaggle_push import CODE_DATASET, METADATA, code_archive


def test_code_archive_holds_committed_tree_and_commit(tmp_path):
    path = code_archive(tmp_path, "abc123")
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        assert z.read("arena_code/COMMIT").decode().strip() == "abc123"
    assert all(n.startswith("arena_code/") for n in names)
    assert "arena_code/experiments/run_chunk.py" in names
    # Only tracked files are shipped, so local-only and secret files never are.
    tracked = set(subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True).stdout.split())
    shipped = {n.removeprefix("arena_code/") for n in names if not n.endswith("/")} - {"COMMIT"}
    assert shipped <= tracked
    assert ".env" not in shipped


def test_kernel_is_private_gpu_and_gets_the_code_dataset():
    assert METADATA["is_private"] and METADATA["enable_gpu"] and METADATA["enable_internet"]
    assert METADATA["machine_shape"] == "NvidiaTeslaT4"
    assert METADATA["dataset_sources"] == [CODE_DATASET]
