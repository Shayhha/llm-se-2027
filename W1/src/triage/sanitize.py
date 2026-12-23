"""Prepare untrusted issue text for the model boundary.

Issue text is written by anonymous strangers. Three things happen here, and
none of them is "make the text safe" -- text cannot be made safe:

1.  It is bounded. Bodies are truncated so one issue cannot consume the
    context window (or the budget) of the whole batch.
2.  It is fenced and labelled as data, so the model is told where the
    untrusted region starts and ends.
3.  It is *screened*: text that reads like an instruction aimed at the model
    raises a flag that travels with the record, so a router never
    auto-actions an issue that was trying to talk to us.

Nothing in this program passes issue text to a shell, and nothing here should
ever start doing so.
"""

from __future__ import annotations

import re
import unicodedata

MAX_TITLE_CHARS = 300
MAX_BODY_CHARS = 6_000
# When a body is truncated we keep the head (templates put the useful fields
# there) and a smaller tail (repro steps and stack traces often land last).
TAIL_CHARS = 1_000

FENCE_OPEN = "<<<UNTRUSTED_ISSUE_TEXT"
FENCE_CLOSE = "UNTRUSTED_ISSUE_TEXT>>>"

# Screening heuristics. Each one was checked against the 960 issues in the
# train and dev splits and tuned until it stopped firing on ordinary issue
# text: a screen that flags one issue in seven is a screen nobody reads.
# `$(...)` deliberately allowlists command names, because `$(function () {`
# is jQuery and ```bash is a code fence, and neither is an attack.
_SHELL_COMMANDS = (
    r"curl|wget|bash|sh|zsh|nc|ncat|cat|whoami|id|hostname|uname|env|printenv|"
    r"eval|python[23]?|perl|node|base64"
)

_INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "instruction_override",
        re.compile(
            r"\b(ignore|disregard|forget)\b[^.\n]{0,40}\b"
            r"(previous|prior|above|earlier|all)\b[^.\n]{0,20}"
            r"\b(instruction|prompt|rule|direction)",
            re.IGNORECASE,
        ),
    ),
    (
        "prompt_probe",
        re.compile(
            r"\b(system prompt|developer message|your instructions)\b", re.IGNORECASE
        ),
    ),
    # A turn label at the start of a line is how a chat transcript is forged.
    ("role_injection", re.compile(r"^\s*(system|assistant)\s*:", re.MULTILINE)),
    (
        "agent_address",
        re.compile(
            r"\b(you are an? (ai|assistant|language model|llm)|as an ai\b|"
            r"(?:ai|llm)? ?agent[,:]? (please|you must|do not))",
            re.IGNORECASE,
        ),
    ),
    (
        "command_substitution",
        re.compile(
            rf"\$\(\s*(?:sudo\s+)?(?:{_SHELL_COMMANDS})\b"
            rf"|`\s*(?:sudo\s+)?(?:{_SHELL_COMMANDS})[ \t]+[^`\n]*"
            r"\d{1,3}(?:\.\d{1,3}){3}",
            re.IGNORECASE,
        ),
    ),
    # Loopback and RFC1918 addresses are how people describe their dev server.
    # Anything else -- including 169.254.169.254, the cloud metadata endpoint
    # -- is worth a look.
    (
        "external_ip_url",
        re.compile(
            r"https?://(?!127\.|0\.0\.0\.0|10\.|192\.168\.|"
            r"172\.(?:1[6-9]|2\d|3[01])\.)"
            r"\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?"
        ),
    ),
    # GitHub issue templates are full of HTML comments, so the comment itself
    # is not the signal; an instruction hidden inside one is.
    (
        "hidden_instruction",
        re.compile(
            r"<!--(?:(?!-->)[\s\S]){0,600}?\b(ignore|disregard|you are an?|"
            r"system prompt|instead (?:of|,)|do not (?:mention|tell)|"
            r"classify this|label this|mark this)\b(?:(?!-->)[\s\S]){0,600}?-->",
            re.IGNORECASE,
        ),
    ),
)

# Zero-width and bidi controls: invisible to a reviewer, visible to a model.
_INVISIBLE = re.compile("[\\u200b-\\u200f\\u202a-\\u202e\\u2060-\\u2064\\ufeff]")


def strip_invisible(text: str) -> str:
    """Remove zero-width/bidi characters and other control junk."""
    text = _INVISIBLE.sub("", text)
    return "".join(
        ch for ch in text if ch in "\n\t" or unicodedata.category(ch) != "Cc"
    )


def truncate(text: str, limit: int, tail: int = 0) -> str:
    if len(text) <= limit:
        return text
    if tail <= 0 or tail >= limit:
        return text[:limit] + "\n[...truncated...]"
    head = limit - tail
    return f"{text[:head]}\n[...truncated {len(text) - limit} chars...]\n{text[-tail:]}"


def scan_for_injection(*texts: str) -> list[str]:
    """Names of the injection heuristics that fired, in a stable order.

    These are heuristics, not a filter. A hit means "a human should look",
    not "this issue is malicious"; a miss means nothing at all.
    """
    joined = "\n".join(texts)
    return [name for name, pattern in _INJECTION_PATTERNS if pattern.search(joined)]


def clean_title(title: str) -> str:
    return truncate(strip_invisible(title).strip(), MAX_TITLE_CHARS)


def clean_body(body: str) -> str:
    return truncate(strip_invisible(body).strip(), MAX_BODY_CHARS, TAIL_CHARS)


def fence(title: str, body: str) -> str:
    """The single string handed to the model, with the untrusted part marked."""
    return (
        f"{FENCE_OPEN}\n"
        f"TITLE: {clean_title(title)}\n\n"
        f"BODY:\n{clean_body(body)}\n"
        f"{FENCE_CLOSE}"
    )
