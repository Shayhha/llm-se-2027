"""A deterministic extractor that does not call a model.

Two jobs. First, tests: a test that depends on a live model tests the
provider's uptime, not this code. Second, a way to exercise the whole
pipeline -- CLI, batching, output format -- for free and get the same answer
twice.

It is a keyword baseline, not a stand-in for the model. Its confidences are
deliberately modest so that offline output is visibly hedged.
"""

from __future__ import annotations

import re

from .models import RawTriage
from .normalize import coerce_raw
from .taxonomy import components_for

_BUG = re.compile(
    r"\b(bug|error|traceback|exception|crash(es|ed)?|fail(s|ed|ure)?|broken|"
    r"regression|does ?n['o]t work|not working)\b",
    re.IGNORECASE,
)
_ENHANCEMENT = re.compile(
    r"\b(feature request|enhancement|add support|would be (nice|great)|"
    r"proposal|please add|it would be useful|support for)\b",
    re.IGNORECASE,
)
_DOCS = re.compile(r"\b(docs?|documentation|typo|readme|example[s]?\b)", re.IGNORECASE)
_QUESTION = re.compile(
    r"\b(how (do|can) i|is it possible|question|any idea|what is the "
    r"(right|correct) way)\b",
    re.IGNORECASE,
)
_REPRO = re.compile(
    r"(steps to reproduce|what steps can reproduce|reproduction|minimal "
    r"(example|repro)|```)",
    re.IGNORECASE,
)
_DUPLICATE = re.compile(
    r"(duplicate of|same (issue|problem) as|see also #\d+|related to #\d+)",
    re.IGNORECASE,
)
_CRITICAL = re.compile(
    r"\b(data ?loss|security|vulnerab|cve-|corrupt|deadlock|memory leak)\b",
    re.IGNORECASE,
)
_HIGH = re.compile(r"\b(crash(es|ed)?|hang(s|ing)?|unusable|blocker|500)\b", re.IGNORECASE)
_LOW = re.compile(r"\b(typo|cosmetic|nit|wording|alignment)\b", re.IGNORECASE)


class OfflineExtractor:
    """Keyword baseline with the same call signature as `DSPyExtractor`."""

    name = "offline/keyword-baseline"

    def __call__(self, repo: str, title: str, body: str) -> RawTriage:
        text = f"{title}\n{body}"
        issue_type = "unknown"
        confidence = 0.3
        if _DOCS.search(title):
            issue_type, confidence = "documentation", 0.5
        if _ENHANCEMENT.search(text):
            issue_type, confidence = "enhancement", 0.5
        if _BUG.search(text):
            issue_type, confidence = "bug", 0.5
        if issue_type == "unknown" and _QUESTION.search(text):
            issue_type, confidence = "question", 0.4

        severity = "unknown"
        if issue_type == "bug":
            severity = "medium"
            if _LOW.search(text):
                severity = "low"
            if _HIGH.search(text):
                severity = "high"
            if _CRITICAL.search(text):
                severity = "critical"

        component = "unknown"
        for candidate in components_for(repo):
            if candidate != "unknown" and re.search(
                rf"\b{re.escape(candidate)}\b", text, re.IGNORECASE
            ):
                component = candidate
                break

        payload: dict[str, object] = {
            "issue_type": issue_type,
            "component": component,
            "severity": severity,
            "has_reproduction_steps": bool(_REPRO.search(body)),
            "duplicate_candidate": bool(_DUPLICATE.search(text)),
            "summary": (title.strip() or "(no title)")[:200],
            "key_signals": ["offline keyword baseline; no model was called"],
            "confidence": confidence,
        }
        return coerce_raw(payload, components_for(repo))
