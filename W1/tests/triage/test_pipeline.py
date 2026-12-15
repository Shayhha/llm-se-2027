"""The pipeline's contract: always a record, and the trust flags are ours."""

from __future__ import annotations

import pytest

from triage import Issue, OfflineExtractor, TriageRecord, triage_issue, triage_issues
from triage.models import SCHEMA_VERSION, RawTriage
from triage.pipeline import build_record


class BoomExtractor:
    name = "test/boom"

    def __call__(self, repo: str, title: str, body: str) -> RawTriage:
        raise RuntimeError("provider is down")


def test_offline_triage_produces_a_valid_record(bug_issue: Issue) -> None:
    record = triage_issue(bug_issue, OfflineExtractor())

    assert isinstance(record, TriageRecord)
    assert record.schema_version == SCHEMA_VERSION
    assert record.repo == "litestar"
    assert record.issue_number == 1
    assert record.issue_type == "bug"
    assert record.has_reproduction_steps is True
    assert 0.0 <= record.confidence <= 1.0
    assert record.model == "offline/keyword-baseline"


def test_offline_extractor_is_deterministic(bug_issue: Issue) -> None:
    first = triage_issue(bug_issue, OfflineExtractor()).model_dump()
    second = triage_issue(bug_issue, OfflineExtractor()).model_dump()
    del first["triaged_at"], second["triaged_at"]
    assert first == second


def test_extractor_failure_becomes_a_record_not_an_exception(bug_issue: Issue) -> None:
    record = triage_issue(bug_issue, BoomExtractor())

    assert record.issue_type == "unknown"
    assert record.needs_human_review is True
    assert any("extraction_failed" in reason for reason in record.review_reasons)
    # The issue is still in the output: a failure must not silently drop it.
    assert record.issue_number == bug_issue.number


def test_one_failure_does_not_lose_the_rest_of_the_batch(bug_issue: Issue) -> None:
    other = bug_issue.model_copy(update={"number": 2})
    records = triage_issues([bug_issue, other], BoomExtractor())
    assert [r.issue_number for r in records] == [1, 2]


@pytest.mark.parametrize(
    ("confidence", "flagged"),
    [(0.95, False), (0.59, True)],
)
def test_low_confidence_routes_to_a_human(
    bug_issue: Issue, confidence: float, flagged: bool
) -> None:
    raw = RawTriage(
        issue_type="enhancement",
        component="unknown",
        severity="low",
        has_reproduction_steps=True,
        duplicate_candidate=False,
        summary="s",
        confidence=confidence,
    )
    record = build_record(bug_issue, raw, "test/fixed")
    assert record.needs_human_review is flagged


def test_unknown_type_always_needs_review(bug_issue: Issue) -> None:
    raw = RawTriage(issue_type="unknown", confidence=1.0)
    record = build_record(bug_issue, raw, "test/fixed")
    assert record.needs_human_review is True
    assert "issue_type_unknown" in record.review_reasons
