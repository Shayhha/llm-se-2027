"""The airlock: whatever the model says, a valid record comes out."""

from __future__ import annotations

from typing import Any

import pytest

from triage.normalize import (
    coerce_raw,
    normalize_component,
    normalize_confidence,
    normalize_issue_type,
    normalize_signals,
)

ALLOWED = ["dto", "openapi", "unknown"]


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("bug", "bug"),
        ("Bug", "bug"),
        ("feature request", "enhancement"),
        ("defect", "bug"),
        ("docs", "documentation"),
        ("wibble", "unknown"),
        (None, "unknown"),
        (42, "unknown"),
    ],
)
def test_issue_type_is_mapped_or_unknown(given: object, expected: str) -> None:
    assert normalize_issue_type(given) == expected


@pytest.mark.parametrize(
    ("given", "expected"),
    [(0.8, 0.8), ("0.8", 0.8), (85, 0.85), (-1, 0.0), (5000, 1.0), ("high", 0.0)],
)
def test_confidence_is_clamped_to_the_unit_interval(
    given: object, expected: float
) -> None:
    assert normalize_confidence(given) == pytest.approx(expected)


def test_component_outside_this_repos_taxonomy_is_unknown() -> None:
    assert normalize_component("DTO", ALLOWED) == "dto"
    assert normalize_component("middleware", ALLOWED) == "unknown"


def test_signals_are_bounded() -> None:
    assert len(normalize_signals(["a"] * 20)) == 5
    assert normalize_signals("- one\n- two") == ["one", "two"]
    assert normalize_signals({"not": "a list"}) == []


def test_a_completely_wrong_payload_still_coerces() -> None:
    payload: dict[str, Any] = {
        "issue_type": ["bug"],
        "component": None,
        "severity": "catastrophic",
        "has_reproduction_steps": "yes",
        "duplicate_candidate": "no",
        "summary": 12345,
        "key_signals": None,
        "confidence": "very sure",
    }
    raw = coerce_raw(payload, ALLOWED)
    assert raw.issue_type == "unknown"
    assert raw.severity == "unknown"
    assert raw.has_reproduction_steps is True
    assert raw.duplicate_candidate is False
    assert raw.confidence == 0.0


def test_missing_fields_fall_back_to_unknown() -> None:
    raw = coerce_raw({}, ALLOWED)
    assert raw.issue_type == "unknown"
    assert raw.component == "unknown"
    assert raw.confidence == 0.0
