"""Generate CHANGELOG.md from the conventional commit subjects of the current branch.

Run from the repo root:  python scripts/make_changelog.py   (or: make changelog)
"""
import re
import subprocess
from pathlib import Path

SECTIONS = [
    ("feat", "Features"), ("fix", "Fixes"), ("refactor", "Refactoring"), ("test", "Tests"),
    ("docs", "Documentation"), ("ci", "Continuous integration"), ("chore", "Chores"), ("other", "Other"),
]
PATTERN = re.compile(r"^(?P<type>[a-z]+)(\([^)]+\))?!?: (?P<text>.+)$")
KNOWN = {name for name, _ in SECTIONS}
OUT_PATH = Path("CHANGELOG.md")


def parse_subject(subject: str) -> tuple:
    """'feat: add x' -> ('feat', 'add x'); anything else -> ('other', subject)."""
    match = PATTERN.match(subject.strip())
    if match and match["type"] in KNOWN:
        return match["type"], match["text"]
    return "other", subject.strip()


def group_commits(subjects: list) -> dict:
    """Group subjects by type, keeping the given order inside each group and skipping merge commits."""
    groups = {}
    for subject in subjects:
        if not subject.strip() or subject.startswith("Merge "):
            continue
        kind, text = parse_subject(subject)
        groups.setdefault(kind, []).append(text)
    return groups


def render(subjects: list) -> str:
    groups = group_commits(subjects)
    lines = [
        "# Changelog", "",
        "## Unreleased", "",
    ]
    for kind, title in SECTIONS:
        if kind in groups:
            lines += [f"### {title}", ""] + [f"- {text}" for text in groups[kind]] + [""]
    return "\n".join(lines).rstrip("\n") + "\n"


def main() -> None:
    log = subprocess.run(["git", "log", "--format=%s"], check=True, capture_output=True, text=True)
    OUT_PATH.write_text(render(log.stdout.splitlines()))
    print(f"wrote {OUT_PATH} from {len(log.stdout.splitlines())} commits")


if __name__ == "__main__":
    main()
