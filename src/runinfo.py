"""Record how a model run was produced, next to the model files (models/run-metadata.json).

It stores the data fingerprint, the snapshot id, the code revision, the package versions, the split
and the selection rule, and later the test metrics. That makes "reproduce" something a reader can check
against a new run instead of only a sentence in the README. Nothing here reads or stores listing rows.
"""
import hashlib
import json
import platform
import subprocess
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

FILENAME = "run-metadata.json"
PACKAGES = ["numpy", "pandas", "scipy", "scikit-learn", "xgboost", "lightgbm", "joblib"]


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def file_sha256(path) -> str | None:
    """SHA-256 of a file, or None if it does not exist. Identifies the exact data a run used."""
    path = Path(path)
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def package_versions(names=PACKAGES) -> dict:
    versions = {}
    for name in names:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def git_revision(cwd=None) -> dict:
    """Current commit and whether the working tree has uncommitted changes; None values outside a git repo."""

    def run(*args):
        out = subprocess.run(
            ["git", *args], cwd=cwd, capture_output=True, encoding="utf-8", timeout=10, check=True
        )
        return out.stdout.strip()

    try:
        return {"commit": run("rev-parse", "HEAD"), "uncommitted_changes": bool(run("status", "--porcelain"))}
    except (OSError, subprocess.SubprocessError):
        return {"commit": None, "uncommitted_changes": None}


def environment() -> dict:
    return {"python": platform.python_version(), "platform": platform.platform(), "packages": package_versions()}


def read_run_metadata(models_dir) -> dict:
    path = Path(models_dir) / FILENAME
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def update_run_metadata(models_dir, **sections) -> Path:
    """Add or replace top-level sections in models/run-metadata.json and keep the others."""
    models_dir = Path(models_dir)
    models_dir.mkdir(parents=True, exist_ok=True)
    data = read_run_metadata(models_dir)
    data.update(sections)
    path = models_dir / FILENAME
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    return path
