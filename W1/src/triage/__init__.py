"""Exercise A: read a GitHub issue, produce a structured triage record.

    from triage import Issue, TriageRecord, triage_issue
    from triage.extract import DSPyExtractor

The package is layered so the stochastic part stays in one place:

    models.py     the data contract (typed, validated)
    sanitize.py   untrusted text: bounded, fenced, screened
    taxonomy.py   per-repo component vocabularies from config/repos.toml
    extract.py    the ONLY file that calls DSPy
    normalize.py  the airlock: untyped model output -> validated fields
    offline.py    deterministic keyword baseline, for tests and dry runs
    pipeline.py   trust decisions, provenance, failure records
    dataset.py    snapshot loading (refuses the sealed test split)
    cli.py        command line entry point
"""

from __future__ import annotations

from .dataset import find_issue, load_file, load_split, load_text
from .models import SCHEMA_VERSION, Issue, RawTriage, TriageRecord
from .offline import OfflineExtractor
from .pipeline import Extractor, triage_issue, triage_issues

__all__ = [
    "SCHEMA_VERSION",
    "Extractor",
    "Issue",
    "OfflineExtractor",
    "RawTriage",
    "TriageRecord",
    "find_issue",
    "load_file",
    "load_split",
    "load_text",
    "triage_issue",
    "triage_issues",
]
