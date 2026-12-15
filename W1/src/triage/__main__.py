"""So that `python -m triage` works as well as `python -m triage.cli`."""

from __future__ import annotations

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
