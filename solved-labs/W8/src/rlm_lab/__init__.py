"""Helpers for the W8 lab: connect, load the data, measure, score, show, save.

The notebook imports what it needs from here, so its cells hold only the RLM work.
"""

from __future__ import annotations

import json
import os
import re
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import dspy
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUTPUTS = ROOT / "outputs"

# ---------------------------------------------------------------- connect


def connect() -> tuple[dspy.LM, dspy.LM]:
    """Create the main LM (LLM_MODEL) and the sub-LM (SUB_LLM_MODEL) from .env.

    The main LM becomes DSPy's default. The keys in .env win over the shell's.
    """
    values = dotenv_values(ROOT / ".env")
    for key, value in values.items():
        if key.endswith("_API_KEY") and value and "xxxx" not in value:
            os.environ[key] = value
    model = (values.get("LLM_MODEL") or "").strip()
    sub_model = (values.get("SUB_LLM_MODEL") or "").strip() or model
    if not model:
        raise RuntimeError("LLM_MODEL is not set: copy .env.example to .env and fill it in")
    # temperature=1.0 and max_tokens=16000 work with every provider, including
    # OpenAI's reasoning models. max_tokens is a ceiling: you pay for what is generated.
    # drop_params: some Gemini 3.x models reject temperature; litellm then drops it instead of failing
    lm = dspy.LM(model, temperature=1.0, max_tokens=16000, drop_params=True)
    sub_lm = dspy.LM(sub_model, temperature=1.0, max_tokens=16000, drop_params=True)
    dspy.configure(lm=lm)
    return lm, sub_lm


def check_sandbox() -> str:
    """Run one line of Python in the Deno sandbox that dspy.RLM uses."""
    from dspy.primitives.python_interpreter import PythonInterpreter

    with PythonInterpreter() as sandbox:
        return str(sandbox.execute("print('sandbox ok:', 6 * 7)")).strip()


# ---------------------------------------------------------------- data


def load_story() -> tuple[str, dict[str, str]]:
    """The cast list and the three episodes, as {"1": text, "2": text, "3": text}."""
    path = DATA / "episodes.json"
    if not path.exists():
        raise FileNotFoundError("data/episodes.json is missing: run `uv run python tools/get_data.py`")
    story = json.loads(path.read_text(encoding="utf-8"))
    return story["cast"], story["episodes"]


def answer_key(question: str) -> str:
    """The right answer to one of the questions in data/questions.json."""
    for row in json.loads((DATA / "questions.json").read_text(encoding="utf-8")):
        if row["question"] == question:
            return row["answer"]
    raise KeyError(f"no answer key for: {question!r}")


def tokens(text: str) -> int:
    """A rough token count: about 4 characters per token for English."""
    return len(text) // 4


# ---------------------------------------------------------------- measure


@contextmanager
def measure(*lms: dspy.LM) -> Iterator[dict[str, Any]]:
    """Measure time, calls, tokens and cost of the model calls inside the block.

        with measure(lm, sub_lm) as m:
            pred = program(...)
        print(m)

    Calls answered from DSPy's cache cost nothing and are not counted.
    """
    start_len = [len(lm.history) for lm in lms]
    start = time.time()
    stats: dict[str, Any] = {}
    try:
        yield stats
    finally:
        calls, tok_in, tok_out, usd = 0, 0, 0, 0.0
        for lm, n in zip(lms, start_len):
            for entry in lm.history[n:]:
                if getattr(entry.get("response"), "cache_hit", False):
                    continue
                usage = entry.get("usage") or {}
                calls += 1
                tok_in += usage.get("prompt_tokens") or 0
                tok_out += usage.get("completion_tokens") or 0
                usd += entry.get("cost") or 0.0
        stats.update(secs=round(time.time() - start, 1), calls=calls, tok_in=tok_in, tok_out=tok_out, usd=round(usd, 4))


# ---------------------------------------------------------------- score


def _norm(text: Any) -> str:
    return re.sub(r"[^a-z0-9: ]", "", str(text).lower()).strip()


def score(answer: Any, gold: str) -> float:
    """1.0 is right. Numbers: 0.75 ** |difference| (OOLONG's score). Lists: share of positions right."""
    if re.fullmatch(r"-?\d+", gold.strip()):
        try:
            return round(0.75 ** abs(int(str(answer).strip()) - int(gold)), 2)
        except ValueError:
            return 0.0
    want = [_norm(x) for x in gold.split(",")]
    got = [_norm(x) for x in (answer if isinstance(answer, list) else str(answer).split(","))]
    return round(sum(a == b for a, b in zip(got, want)) / len(want), 2)


# ---------------------------------------------------------------- show


def show_trajectory(pred: dspy.Prediction, width: int = 600) -> None:
    """Print each step of an RLM run: the model's reasoning, its code, and what the code printed."""
    steps = pred.get("trajectory") or []
    for i, step in enumerate(steps, 1):
        print(f"{'=' * 30} step {i} of {len(steps)} {'=' * 30}")
        for part in ("reasoning", "code", "output"):
            text = str(step.get(part, "")).strip()
            if len(text) > width:
                text = text[:width] + f"\n... ({len(text) - width:,} more chars)"
            print(f"--- {part}:\n{text}")
    if not steps:
        print("no trajectory: this is not an RLM prediction")


def check_quotes(items: list[Any], episodes: dict[str, str]) -> list[bool]:
    """For each item with .episode and .quote: is the quote really in that episode, word for word?"""
    squash = lambda s: re.sub(r"\s+", " ", s).strip()  # noqa: E731 - ignore line breaks
    result = []
    for item in items:
        text = squash(episodes.get(str(item.episode), ""))
        quote = squash(item.quote)
        result.append(bool(quote) and quote in text)
    return result


# ---------------------------------------------------------------- results

_RESULTS: dict[str, Any] = {}
_PROGRESS = OUTPUTS / "w8-progress.json"  # survives a kernel restart
_COST_KEYS = ("secs", "calls", "tok_in", "tok_out", "usd")


def _load_progress() -> None:
    if not _RESULTS and _PROGRESS.exists():
        _RESULTS.update(json.loads(_PROGRESS.read_text(encoding="utf-8")))


def record(part: str, **fields: Any) -> None:
    """Keep one result for the results file; recording the same part again replaces it.

    A rerun answered from DSPy's cache makes no calls and would record zero cost:
    then the cost of the earlier run is kept, even from before a kernel restart.
    """
    _load_progress()
    new = json.loads(json.dumps(fields, default=str))
    old = _RESULTS.get(part) or {}
    if new.get("calls") == 0 and old.get("calls"):
        new.update({key: old[key] for key in _COST_KEYS if key in old})
    _RESULTS[part] = new
    OUTPUTS.mkdir(exist_ok=True)
    _PROGRESS.write_text(json.dumps(_RESULTS, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"recorded {part}: {new}")


def save_results(name: str) -> Path:
    """Write outputs/w8-results-<name>.json: the file you submit in Moodle."""
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not slug or slug in {"your-name", "yourname"}:
        raise ValueError("put your name (or both names, in a pair) in NAME")
    _load_progress()
    values = dotenv_values(ROOT / ".env")
    report = {
        "name": name,
        "saved_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "llm_model": values.get("LLM_MODEL"),
        "sub_llm_model": values.get("SUB_LLM_MODEL"),
        "dspy": dspy.__version__,
        "results": _RESULTS,
    }
    OUTPUTS.mkdir(exist_ok=True)
    path = OUTPUTS / f"w8-results-{slug}.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return path
