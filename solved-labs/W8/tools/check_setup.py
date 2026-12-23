"""Check that everything the W8 lab needs works on this computer.

    uv run python tools/check_setup.py

Prints one line per check. Nothing is saved or sent anywhere except one
tiny call to each of your two models.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

failures = 0


def check(name: str, ok: bool, detail: str = "") -> None:
    global failures
    failures += not ok
    print(f"[{' ok ' if ok else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""), flush=True)


def main() -> int:
    check("python >= 3.13", sys.version_info >= (3, 13), sys.version.split()[0])
    try:
        import dspy

        check("dspy installed", dspy.__version__ == "3.3.1", dspy.__version__)
    except ImportError:
        check("dspy installed", False, "run `uv sync`")
        return 1

    data = ROOT / "data" / "episodes.json"
    check("lab data", data.exists(), "ok" if data.exists() else "run `uv run python tools/get_data.py`")

    env = ROOT / ".env"
    check(".env present", env.exists(), "" if env.exists() else "copy .env.example to .env and fill it in")

    print("starting the sandbox (the first time downloads about 20 MB)...", flush=True)
    start = time.time()
    try:
        from rlm_lab import check_sandbox

        check("sandbox", "42" in check_sandbox(), f"{time.time() - start:.0f}s")
    except Exception as exc:  # noqa: BLE001 - report anything
        check("sandbox", False, f"{type(exc).__name__}: {str(exc)[:150]}")

    if env.exists():
        try:
            from rlm_lab import connect

            lm, sub_lm = connect()
            for label, model in (("main model", lm), ("sub-model", sub_lm)):
                reply = model("Reply with the single word: ready")
                check(label, True, f"{model.model}: {str(reply[0]).strip()[:20]}")
        except Exception as exc:  # noqa: BLE001
            check("models", False, f"{type(exc).__name__}: {str(exc)[:200]}")

    print("\nAll checks passed. See you in the lab." if not failures else f"\n{failures} check(s) failed: fix them, then run this again.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
