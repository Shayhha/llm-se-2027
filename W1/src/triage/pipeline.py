"""One issue in, one `TriageRecord` out.

The pipeline owns the decisions the model does not get a vote on: whether the
result is trustworthy enough to route without a human, what an issue looks
like when the model call fails, and what provenance is attached.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Protocol

from .models import CONFIDENCE_FLOOR, Issue, RawTriage, TriageRecord
from .sanitize import scan_for_injection


class Extractor(Protocol):
    """What the pipeline needs from a classifier: a name and one call."""

    @property
    def name(self) -> str: ...

    def __call__(self, repo: str, title: str, body: str) -> RawTriage: ...


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _review_reasons(raw: RawTriage, injection_hits: list[str]) -> list[str]:
    """Why a human should look at this record. Empty means "route it"."""
    reasons: list[str] = []
    if injection_hits:
        # Deliberately first: an issue that talks to the model is never routed
        # automatically, whatever the classification says.
        reasons.append("prompt_injection_suspected: " + ", ".join(injection_hits))
    if raw.issue_type == "unknown":
        reasons.append("issue_type_unknown")
    if raw.confidence < CONFIDENCE_FLOOR:
        reasons.append(f"low_confidence: {raw.confidence:.2f} < {CONFIDENCE_FLOOR:.2f}")
    if raw.issue_type == "bug" and not raw.has_reproduction_steps:
        reasons.append("bug_without_reproduction_steps")
    if raw.issue_type == "bug" and raw.severity in ("critical", "high"):
        reasons.append(f"severity_{raw.severity}")
    return reasons


def build_record(
    issue: Issue,
    raw: RawTriage,
    model: str,
    injection_hits: list[str] | None = None,
) -> TriageRecord:
    hits = injection_hits if injection_hits is not None else scan_for_injection(
        issue.title, issue.body
    )
    reasons = _review_reasons(raw, hits)
    return TriageRecord(
        repo=issue.repo,
        issue_number=issue.number,
        title=issue.title,
        url=issue.url,
        issue_type=raw.issue_type,
        component=raw.component,
        severity=raw.severity,
        has_reproduction_steps=raw.has_reproduction_steps,
        duplicate_candidate=raw.duplicate_candidate,
        summary=raw.summary,
        key_signals=raw.key_signals,
        confidence=raw.confidence,
        needs_human_review=bool(reasons),
        review_reasons=reasons,
        injection_suspected=bool(hits),
        model=model,
        triaged_at=_now(),
    )


def failed_record(issue: Issue, model: str, error: Exception) -> TriageRecord:
    """The record for an issue we could not triage.

    A failure is still a record. Dropping the issue would silently lose it
    from the queue; emitting an unknown record with the error attached keeps
    it visible and routes it to a human.
    """
    hits = scan_for_injection(issue.title, issue.body)
    return TriageRecord(
        repo=issue.repo,
        issue_number=issue.number,
        title=issue.title,
        url=issue.url,
        issue_type="unknown",
        component="unknown",
        severity="unknown",
        has_reproduction_steps=False,
        duplicate_candidate=False,
        summary="",
        key_signals=[],
        confidence=0.0,
        needs_human_review=True,
        review_reasons=[f"extraction_failed: {type(error).__name__}: {error}"[:300]],
        injection_suspected=bool(hits),
        model=model,
        triaged_at=_now(),
    )


def triage_issue(issue: Issue, extractor: Extractor) -> TriageRecord:
    """Triage one issue. Never raises: a failure comes back as a record."""
    try:
        raw = extractor(issue.repo, issue.title, issue.body)
    except Exception as error:  # noqa: BLE001 - the boundary is allowed to be broad
        return failed_record(issue, extractor.name, error)
    return build_record(issue, raw, extractor.name)


def triage_issues(issues: list[Issue], extractor: Extractor) -> list[TriageRecord]:
    """Sequential by design: one issue's failure must not lose the others."""
    return [triage_issue(issue, extractor) for issue in issues]
