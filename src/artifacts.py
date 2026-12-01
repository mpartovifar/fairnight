"""Integrity of the saved model files.

The models are pickles, and loading a tampered pickle can run arbitrary code. Training therefore writes
models/SHA256SUMS (one "<hash>  <file>" line per .pkl), the demo checks the hash before it loads a model, and
a test fails when a committed model changes without its checksum. This guards against accidental or malicious
edits to the files; it does not make an untrusted pickle safe to open.
"""
import hashlib
from pathlib import Path

CHECKSUMS = "SHA256SUMS"


class ArtifactIntegrityError(RuntimeError):
    """A model file is missing from the checksum list, or its content does not match."""


def sha256_of(path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def write_checksums(models_dir) -> Path:
    """Write models/SHA256SUMS for every .pkl in the folder, sorted by name."""
    models_dir = Path(models_dir)
    lines = [f"{sha256_of(p)}  {p.name}" for p in sorted(models_dir.glob("*.pkl"))]
    path = models_dir / CHECKSUMS
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return path


def read_checksums(models_dir) -> dict:
    path = Path(models_dir) / CHECKSUMS
    if not path.is_file():
        raise ArtifactIntegrityError(f"{path} not found: cannot verify the model files")
    pairs = (line.split("  ", 1) for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
    return {name.strip(): digest for digest, name in pairs}


def verify(models_dir, names=None) -> list:
    """Check the named files (default: every file in the list). Raise on a mismatch; return the names checked."""
    models_dir = Path(models_dir)
    expected = read_checksums(models_dir)
    names = list(expected) if names is None else list(names)
    for name in names:
        if name not in expected:
            raise ArtifactIntegrityError(f"{name} is not in {CHECKSUMS}")
        if not (models_dir / name).is_file():
            raise ArtifactIntegrityError(f"{name} is listed in {CHECKSUMS} but missing")
        if sha256_of(models_dir / name) != expected[name]:
            raise ArtifactIntegrityError(f"{name} does not match its checksum: the file was changed")
    return names
