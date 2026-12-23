"""End to end through the command line, offline so it costs nothing."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from triage.cli import main
from triage.dataset import SealedSplitError, find_issue, load_split


def test_batch_over_the_dev_split_emits_one_record_per_line(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["batch", "--split", "dev", "--limit", "5", "--offline"]) == 0
    out = capsys.readouterr()
    records = [json.loads(line) for line in out.out.strip().splitlines()]
    assert len(records) == 5
    assert all(r["schema_version"] == "1.0" for r in records)
    assert "needs_human_review=" in out.err


def test_single_issue_from_a_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "issue.json"
    path.write_text(
        json.dumps(
            {
                "repo": "hono",
                "number": 7,
                "title": "Add support for streaming responses",
                "body": "It would be nice to stream.",
            }
        ),
        encoding="utf-8",
    )
    assert main(["issue", "--file", str(path), "--offline"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload[0]["issue_number"] == 7
    assert payload[0]["issue_type"] == "enhancement"


def test_unknown_issue_number_exits_with_an_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = main(["issue", "--split", "dev", "--number", "999999", "--offline"])
    assert code == 2
    assert "not in this split" in capsys.readouterr().err


def test_the_sealed_split_is_refused() -> None:
    with pytest.raises(SealedSplitError):
        _ = load_split("test")


def test_cli_refuses_the_sealed_split(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["batch", "--split", "test", "--offline"]) == 2
    assert "sealed" in capsys.readouterr().err


def test_issue_numbers_are_scoped_to_a_repo() -> None:
    issues = load_split("dev")
    picked = find_issue(issues, issues[0].number, issues[0].repo)
    assert picked.repo == issues[0].repo
