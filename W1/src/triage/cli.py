"""Command line entry point.

    uv run python -m triage.cli issue --split dev --repo hono --number 3891
    uv run python -m triage.cli issue --file some-issue.json --offline
    cat issue.json | uv run python -m triage.cli issue --stdin
    uv run python -m triage.cli batch --split dev --limit 20 --out records.jsonl

`--offline` swaps the model for a deterministic keyword baseline: no API key,
no cost, same answer every time.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .dataset import (
    SealedSplitError,
    find_issue,
    load_file,
    load_split,
    load_text,
)
from .models import Issue, TriageRecord
from .offline import OfflineExtractor
from .pipeline import Extractor, triage_issues


def _build_extractor(offline: bool, model: str | None) -> Extractor:
    if offline:
        return OfflineExtractor()
    # Imported lazily so that --offline works without an API key, and so that
    # `import triage.cli` does not pull in the model stack.
    from .extract import DSPyExtractor

    return DSPyExtractor(model)


def _select_issues(args: argparse.Namespace) -> list[Issue]:
    stdin: bool = args.stdin
    file: Path | None = args.file
    split: str = args.split
    number: int | None = args.number
    repo: str | None = args.repo

    if stdin:
        issues = load_text(sys.stdin.read())
    elif file is not None:
        issues = load_file(file)
    else:
        issues = load_split(split)
        if repo:
            issues = [issue for issue in issues if issue.repo == repo]

    if number is not None:
        return [find_issue(issues, number, repo)]
    return issues


def _emit(records: list[TriageRecord], out: Path | None, pretty: bool) -> None:
    if pretty:
        text = json.dumps([r.model_dump() for r in records], indent=2)
    else:
        text = "\n".join(json.dumps(r.model_dump()) for r in records)
    if out is not None:
        out.write_text(text + "\n", encoding="utf-8")
        print(f"wrote {len(records)} record(s) to {out}", file=sys.stderr)
    else:
        print(text)


def _summarise(records: list[TriageRecord]) -> str:
    if not records:
        return "no issues triaged"
    types: dict[str, int] = {}
    for record in records:
        types[record.issue_type] = types.get(record.issue_type, 0) + 1
    flagged = sum(1 for r in records if r.needs_human_review)
    injected = sum(1 for r in records if r.injection_suspected)
    spread = ", ".join(f"{k}={v}" for k, v in sorted(types.items()))
    return (
        f"{len(records)} triaged | {spread} | needs_human_review={flagged} "
        f"| injection_suspected={injected}"
    )


def _add_selection_args(parser: argparse.ArgumentParser, allow_number: bool) -> None:
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--file", type=Path, help="JSON file with one issue or a list.")
    source.add_argument("--stdin", action="store_true", help="Read issue JSON on stdin.")
    parser.add_argument(
        "--split", default="dev", help="Snapshot split to read (default: dev)."
    )
    parser.add_argument("--repo", help="Restrict to one repo key, e.g. hono.")
    if allow_number:
        parser.add_argument("--number", type=int, help="Issue number within the repo.")
    parser.add_argument("--offline", action="store_true", help="Use the offline stub.")
    parser.add_argument("--model", help="Override LLM_MODEL for this run.")
    parser.add_argument("--pretty", action="store_true", help="Indented JSON array.")
    parser.add_argument("--out", type=Path, help="Write records here instead of stdout.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m triage.cli",
        description="Turn a GitHub issue into a structured triage record.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    one = sub.add_parser("issue", help="Triage a single issue.")
    _add_selection_args(one, allow_number=True)

    batch = sub.add_parser("batch", help="Triage many issues from a split or file.")
    _add_selection_args(batch, allow_number=False)
    batch.add_argument("--limit", type=int, help="Stop after N issues.")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "issue":
        if args.number is None and not (args.file or args.stdin):
            print(
                "error: 'issue' needs --number, --file or --stdin", file=sys.stderr
            )
            return 2
    else:
        args.number = None

    try:
        issues = _select_issues(args)
    except SealedSplitError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    limit: int | None = getattr(args, "limit", None)
    if limit is not None:
        issues = issues[:limit]
    if args.command == "issue":
        issues = issues[:1]
    if not issues:
        print("error: no issues selected", file=sys.stderr)
        return 2

    extractor = _build_extractor(args.offline, args.model)
    records = triage_issues(issues, extractor)
    _emit(records, args.out, args.pretty or args.command == "issue")
    if args.command == "batch":
        print(_summarise(records), file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
