"""Turn whatever the model said into a `RawTriage`, or fail loudly.

This is the airlock. `extract.py` hands over values of type `object` -- the
type checker cannot describe what comes back from an LLM -- and everything
downstream of here is typed and validated. The rule is: coerce what is
recoverable, map the unrecognisable to "unknown", never raise on shape alone.
"""

from __future__ import annotations

from typing import Any, cast

from .models import ISSUE_TYPES, SEVERITIES, IssueType, RawTriage, Severity

# Words the model reaches for that are not in our vocabulary. Mapping them is
# cheaper than arguing with the prompt, and it is visible here rather than
# hidden in a retry loop.
TYPE_ALIASES: dict[str, str] = {
    "defect": "bug",
    "error": "bug",
    "crash": "bug",
    "regression": "bug",
    "feature": "enhancement",
    "feature_request": "enhancement",
    "feature request": "enhancement",
    "improvement": "enhancement",
    "docs": "documentation",
    "doc": "documentation",
    "help": "support",
    "help wanted": "support",
    "usage": "support",
    "discussion": "meta",
    "announcement": "meta",
    "chore": "meta",
    "other": "unknown",
    "none": "unknown",
    "n/a": "unknown",
    "unclear": "unknown",
}

SEVERITY_ALIASES: dict[str, str] = {
    "blocker": "critical",
    "severe": "critical",
    "major": "high",
    "moderate": "medium",
    "normal": "medium",
    "minor": "low",
    "trivial": "low",
    "cosmetic": "low",
    "none": "unknown",
    "n/a": "unknown",
}

MAX_SUMMARY_CHARS = 300
MAX_SIGNALS = 5
MAX_SIGNAL_CHARS = 160


def _as_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def normalize_issue_type(value: object) -> IssueType:
    text = _as_text(value).lower().replace("-", "_")
    text = TYPE_ALIASES.get(text, text)
    if text in ISSUE_TYPES:
        return cast(IssueType, text)
    return "unknown"


def normalize_severity(value: object) -> Severity:
    text = _as_text(value).lower()
    text = SEVERITY_ALIASES.get(text, text)
    if text in SEVERITIES:
        return cast(Severity, text)
    return "unknown"


def normalize_component(value: object, allowed: list[str]) -> str:
    """Keep the component only if it is in this repo's taxonomy.

    Component vocabularies are per-repo and are not pooled across repos (see
    `config/repos.toml`), so a component name we do not recognise is worth no
    more than "unknown" to a router.
    """
    text = _as_text(value).lower().replace(" ", "_")
    if not text:
        return "unknown"
    lookup = {a.lower(): a for a in allowed}
    if text in lookup:
        return lookup[text]
    return "unknown"


def normalize_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    text = _as_text(value).lower()
    return text in {"true", "yes", "y", "1"}


def normalize_confidence(value: object) -> float:
    """Clamp to [0, 1]. A model that answers "high" gets nothing, not 0.9."""
    if isinstance(value, bool):
        return 0.0
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        try:
            number = float(_as_text(value))
        except ValueError:
            return 0.0
    if number != number:  # NaN
        return 0.0
    # Models sometimes answer on a 0-100 scale despite being asked for 0-1.
    if 1.0 < number <= 100.0:
        number = number / 100.0
    return max(0.0, min(1.0, number))


def normalize_signals(value: object) -> list[str]:
    items: list[object]
    if isinstance(value, str):
        items = [line for line in value.splitlines() if line.strip()]
    elif isinstance(value, (list, tuple)):
        items = list(cast("tuple[object, ...]", value))
    else:
        items = []
    out: list[str] = []
    for item in items[:MAX_SIGNALS]:
        text = _as_text(item).lstrip("-* ").strip()
        if text:
            out.append(text[:MAX_SIGNAL_CHARS])
    return out


def coerce_raw(payload: dict[str, Any], allowed_components: list[str]) -> RawTriage:
    """Build a validated `RawTriage` from an untyped model payload."""
    return RawTriage(
        issue_type=normalize_issue_type(payload.get("issue_type")),
        component=normalize_component(payload.get("component"), allowed_components),
        severity=normalize_severity(payload.get("severity")),
        has_reproduction_steps=normalize_bool(payload.get("has_reproduction_steps")),
        duplicate_candidate=normalize_bool(payload.get("duplicate_candidate")),
        summary=_as_text(payload.get("summary"))[:MAX_SUMMARY_CHARS],
        key_signals=normalize_signals(payload.get("key_signals")),
        confidence=normalize_confidence(payload.get("confidence")),
    )
