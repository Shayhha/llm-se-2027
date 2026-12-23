"""The data contract: what goes in, what comes out.

Everything in this file is ordinary typed Python. The stochastic part of the
system lives behind `extract.py`; by the time a value reaches these models it
has already been normalised and is either valid or rejected.
"""

from __future__ import annotations

from typing import Literal, get_args

from pydantic import BaseModel, ConfigDict, Field

# Bumped whenever the shape of TriageRecord changes. Consumers downstream (the
# router we have not written yet) can refuse a record they do not understand.
SCHEMA_VERSION = "1.0"

IssueType = Literal[
    "bug",
    "enhancement",
    "documentation",
    "question",
    "support",
    "meta",
    "unknown",
]

Severity = Literal["critical", "high", "medium", "low", "unknown"]

ISSUE_TYPES: tuple[str, ...] = get_args(IssueType)
SEVERITIES: tuple[str, ...] = get_args(Severity)

# Any confidence below this is not trusted enough to route without a human.
CONFIDENCE_FLOOR = 0.6


class Issue(BaseModel):
    """One GitHub issue as it appears in `data/snapshot/*.json`.

    Every string field here is attacker-controlled text. It is data, never
    instructions: nothing in this program passes it to a shell, and the model
    boundary fences it explicitly (see `sanitize.py`).
    """

    # The snapshot carries gold_* labels we deliberately do not read at triage
    # time; ignoring extras keeps them from leaking into the record.
    model_config = ConfigDict(extra="ignore")

    repo: str
    number: int
    title: str = ""
    body: str = ""
    labels: list[str] = Field(default_factory=list)
    state: str = "open"
    author_association: str = ""
    comments: int = 0
    url: str = ""
    created_at: str = ""


class TriageRecord(BaseModel):
    """The structured record a router can act on.

    Fields fall into three groups: what the issue is (type/component), how
    urgent it is (severity), and how much the record can be trusted
    (confidence, needs_human_review, review_reasons, injection_suspected).
    """

    model_config = ConfigDict(extra="forbid")

    schema_version: str = SCHEMA_VERSION

    # --- identity -------------------------------------------------------
    repo: str
    issue_number: int
    title: str
    url: str

    # --- classification -------------------------------------------------
    issue_type: IssueType
    component: str
    severity: Severity
    has_reproduction_steps: bool
    duplicate_candidate: bool
    summary: str
    key_signals: list[str] = Field(default_factory=list)

    # --- trust ----------------------------------------------------------
    confidence: float = Field(ge=0.0, le=1.0)
    needs_human_review: bool
    review_reasons: list[str] = Field(default_factory=list)
    injection_suspected: bool = False

    # --- provenance -----------------------------------------------------
    model: str
    triaged_at: str


class RawTriage(BaseModel):
    """What the model claimed, after normalisation but before it is a record.

    Kept separate from `TriageRecord` so that the fields the model invents and
    the fields the program computes (provenance, review flags) never blur
    together.
    """

    model_config = ConfigDict(extra="forbid")

    issue_type: IssueType = "unknown"
    component: str = "unknown"
    severity: Severity = "unknown"
    has_reproduction_steps: bool = False
    duplicate_candidate: bool = False
    summary: str = ""
    key_signals: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
