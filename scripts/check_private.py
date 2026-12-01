"""Fail if machine paths reach git or a private folder is tracked.

Run from the repo root:  python scripts/check_private.py   (or: make privacy)
"""
import re
import subprocess
import sys
from pathlib import Path

PATH_PATTERN = re.compile(r"/home/[A-Za-z]|/Users/[A-Za-z]|C:\\Users")
PRIVATE_PREFIXES = ("data/", "academic/")  # raw data, and local copies of copyrighted books and papers
KEEP_FILES = (".gitkeep",)
# files that legitimately contain the patterns (this script, its tests, the workflow)
SKIP_PREFIXES = ("scripts/check_private.py", "tests/", ".github/")


def find_machine_paths(text: str) -> list:
    """Return the lines of `text` that contain a machine-specific path."""
    return [line.strip() for line in text.splitlines() if PATH_PATTERN.search(line)]


def tracked_private_files(paths: list) -> list:
    """Return tracked paths that belong to a private folder (placeholder files are fine)."""
    return [p for p in paths if p.startswith(PRIVATE_PREFIXES) and not p.endswith(KEEP_FILES)]


def tracked_files() -> list:
    out = subprocess.run(["git", "ls-files", "-z"], check=True, capture_output=True, encoding="utf-8")
    return [p for p in out.stdout.split("\0") if p]


def main() -> int:
    paths = tracked_files()
    problems = [f"private folder tracked: {p}" for p in tracked_private_files(paths)]
    for path in paths:
        if path.startswith(SKIP_PREFIXES):
            continue
        try:
            text = Path(path).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue  # binary files (models, decks, images) are not text-searched
        problems += [f"machine path in {path}: {line[:100]}" for line in find_machine_paths(text)]
    for problem in problems:
        print(problem)
    if not problems:
        print("privacy check passed: no machine paths and no private folders in git")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
