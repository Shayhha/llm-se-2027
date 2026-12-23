"""Reading issues: from the snapshot, from a JSON file, or from stdin.

`data/snapshot/test.json` is sealed. `load_split` refuses to open it -- the
split is only worth anything as long as nothing has looked at it, and a
refusal in code is more reliable than a note in a README.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

from .models import Issue

SNAPSHOT_DIR = Path(__file__).resolve().parents[2] / "data" / "snapshot"
OPEN_SPLITS = ("train", "dev")
SEALED_SPLITS = ("test",)


class SealedSplitError(RuntimeError):
    """Raised on any attempt to read a sealed split."""


def _parse_issues(payload: object, source: str) -> list[Issue]:
    entries: list[object]
    if isinstance(payload, dict):
        entries = [payload]
    elif isinstance(payload, list):
        entries = cast("list[object]", payload)
    else:
        raise ValueError(f"{source}: expected a JSON array of issues")
    issues: list[Issue] = []
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ValueError(f"{source}: entry {index} is not a JSON object")
        issues.append(Issue.model_validate(cast("dict[str, object]", entry)))
    return issues


def load_split(name: str, snapshot_dir: Path | None = None) -> list[Issue]:
    if name in SEALED_SPLITS:
        raise SealedSplitError(
            f"{name!r} is sealed: it is only useful while unseen. Use "
            f"{' or '.join(OPEN_SPLITS)}."
        )
    if name not in OPEN_SPLITS:
        raise ValueError(f"unknown split {name!r}; expected one of {OPEN_SPLITS}")
    path = (snapshot_dir or SNAPSHOT_DIR) / f"{name}.json"
    with path.open(encoding="utf-8") as handle:
        payload: Any = json.load(handle)
    return _parse_issues(payload, str(path))


def load_file(path: Path) -> list[Issue]:
    """Load one issue, or a list of issues, from a JSON file."""
    with path.open(encoding="utf-8") as handle:
        payload: Any = json.load(handle)
    return _parse_issues(payload, str(path))


def load_text(text: str, source: str = "<stdin>") -> list[Issue]:
    payload: Any = json.loads(text)
    return _parse_issues(payload, source)


def find_issue(issues: list[Issue], number: int, repo: str | None = None) -> Issue:
    """Issue numbers are unique per repo, not globally -- hence `repo`."""
    matches = [
        issue
        for issue in issues
        if issue.number == number and (repo is None or issue.repo == repo)
    ]
    if not matches:
        where = f" in {repo}" if repo else ""
        raise KeyError(f"issue #{number}{where} is not in this split")
    if len(matches) > 1:
        repos = ", ".join(sorted({m.repo for m in matches}))
        raise KeyError(f"issue #{number} is ambiguous across repos ({repos}); pass --repo")
    return matches[0]
