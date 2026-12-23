from __future__ import annotations

import pytest

from triage import Issue


@pytest.fixture
def bug_issue() -> Issue:
    return Issue(
        repo="litestar",
        number=1,
        title="DTO serialization crashes on nested models",
        body=(
            "### Steps to reproduce\n\n"
            "```python\nfrom litestar import Litestar\n```\n\n"
            "It raises a TypeError and the whole app crashes."
        ),
        url="https://github.com/litestar-org/litestar/issues/1",
    )
