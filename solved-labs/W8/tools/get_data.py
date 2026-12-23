"""Download the lab data: three episodes of a Dungeons & Dragons show, with answer keys.

    uv run python tools/get_data.py

Source: the OOLONG-real benchmark (oolongbench/oolong-real on Hugging Face),
which uses transcripts of the Critical Role show (CRD3 dataset, CC BY-SA 4.0).
The file on Hugging Face is 690 MB because every question repeats its text;
this script downloads only two slices of it (about 27 MB) and keeps one copy.

Writes:
  data/episodes.json   {"cast": "...", "episodes": {"1": "...", "2": "...", "3": "..."}}
  data/questions.json  [{"question", "answer", "scope"}]  scope: "episode 1" or "all episodes"
"""

from __future__ import annotations

import json
import re
import ssl
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# A fixed revision, so the bytes below never move.
REVISION = "3ae6ab58ffcc4253ed52daeb58e02ed4cfea5784"
URL = f"https://huggingface.co/datasets/oolongbench/oolong-real/resolve/{REVISION}/toy_dnd/validation.jsonl"

# Byte ranges of the rows we need: episode 1 alone, and episodes 1, 8 and 31 together.
SLICES = {"episode 1": (0, 5723022), "all episodes": (19417147, 40583308)}
EPISODES = {"episode 1": [1], "all episodes": [1, 8, 31]}


def _ssl_context() -> ssl.SSLContext:
    """Use certifi's certificates: Python from python.org on macOS has none of its own."""
    try:
        import certifi  # installed with DSPy

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def fetch(start: int, end: int) -> list[dict]:
    request = urllib.request.Request(URL, headers={"Range": f"bytes={start}-{end - 1}"})
    with urllib.request.urlopen(request, timeout=120, context=_ssl_context()) as response:
        body = response.read()
    if len(body) != end - start:
        raise RuntimeError(f"expected {end - start} bytes, got {len(body)}; run the script again")
    return [json.loads(line) for line in body.decode("utf-8").splitlines() if line.strip()]


def main() -> int:
    DATA.mkdir(exist_ok=True)
    rows: dict[str, list[dict]] = {}
    for scope, (start, end) in SLICES.items():
        print(f"downloading {scope} ({(end - start) / 1e6:.0f} MB)...", flush=True)
        rows[scope] = fetch(start, end)
        if any(r["episodes"] != EPISODES[scope] for r in rows[scope]):
            raise RuntimeError("unexpected rows: the source file changed")

    text = rows["all episodes"][0]["context_window_text"]
    found = re.findall(r"\[START OF EPISODE\](.*?)\[END OF EPISODE\]", text, re.S)
    episodes = [e.strip() for e in found if len(e) > 1000]  # the header also names the markers
    start = text.find("The following lines contain the mapping")
    cast = text[start : text.find("[START OF EPISODE]", start)].strip()
    cast = cast.replace("Use this mapping when answering the questions below.", "").strip()
    if len(episodes) != 3 or not cast:
        raise RuntimeError("could not split the transcript into 3 episodes")

    questions = [
        {"question": r["question"], "answer": r["answer"], "scope": scope}
        for scope, scope_rows in rows.items()
        for r in scope_rows
    ]
    story = {"cast": cast, "episodes": {str(i + 1): e for i, e in enumerate(episodes)}}
    (DATA / "episodes.json").write_text(json.dumps(story, ensure_ascii=False, indent=1), encoding="utf-8")
    (DATA / "questions.json").write_text(json.dumps(questions, ensure_ascii=False, indent=1), encoding="utf-8")
    sizes = ", ".join(f"episode {k}: {len(v):,} chars" for k, v in story["episodes"].items())
    print(f"saved data/episodes.json ({sizes})")
    print(f"saved data/questions.json ({len(questions)} questions with answers)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
