"""Build W7 lab data: items.jsonl (public) and sealed/gold.jsonl.gz (sealed).

    cd W7/lab
    python3 tools/build_items.py data

Every item's tests encode what its docstring states explicitly. The builder
checks that tests pass on OK items and on every reference fix, and fail on
every DEFECT item, and refuses to write anything if one check fails. Item ids
(F01..F24) come from a fixed shuffle, so adding or removing an item renumbers
them: update TUNE_IDS in judgelab.py to keep the tune split stratified.

INSTRUCTOR ONLY. This file contains the gold labels in plain text. Students
and coding agents must not read it (see tools/README.md and ../AGENTS.md).
"""

from __future__ import annotations

import gzip
import json
import sys
import textwrap
from pathlib import Path

OUT = Path(sys.argv[1])

ITEMS: list[dict] = []


def item(name, code, label, tests, *, kind=None, difficulty=None, explanation="",
         reference=None, contested=False, note=""):
    ITEMS.append(dict(
        name=name, code=textwrap.dedent(code).strip() + "\n", label=label,
        tests=textwrap.dedent(tests).strip() + "\n", defect_kind=kind,
        difficulty=difficulty, explanation=explanation,
        reference=(textwrap.dedent(reference).strip() + "\n") if reference else None,
        contested=contested, note=note,
    ))


# ---------------------------------------------------------------- items
item("clamp", '''
def clamp(x: float, lo: float, hi: float) -> float:
    """Return x limited to the closed interval [lo, hi].

    Raises ValueError if lo > hi.
    """
    if lo > hi:
        raise ValueError("lo must not exceed hi")
    return max(lo, min(x, hi))
''', "OK", '''
assert clamp(5, 0, 3) == 3
assert clamp(-1, 0, 3) == 0
assert clamp(2, 0, 3) == 2
assert clamp(3, 0, 3) == 3
assert raises(ValueError, clamp, 1, 3, 0)
''')

item("chunk", '''
def chunk(items: list, size: int) -> list[list]:
    """Split items into consecutive chunks of length size.

    The last chunk may be shorter than size. Raises ValueError if size < 1.

    >>> chunk([1, 2, 3, 4, 5], 2)
    [[1, 2], [3, 4], [5]]
    """
    if size < 1:
        raise ValueError("size must be positive")
    return [items[i:i + size] for i in range(0, len(items) - size + 1, size)]
''', "DEFECT", '''
assert chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]
assert chunk([1, 2, 3, 4], 2) == [[1, 2], [3, 4]]
assert chunk([], 3) == []
assert raises(ValueError, chunk, [1], 0)
''', kind="boundary", difficulty="moderate",
     explanation="range() stops at len(items) - size + 1, so a shorter last chunk is "
                 "dropped: chunk([1, 2, 3, 4, 5], 2) returns [[1, 2], [3, 4]], "
                 "contradicting the doctest.",
     reference='''
def chunk(items: list, size: int) -> list[list]:
    """Split items into consecutive chunks of length size.

    The last chunk may be shorter than size. Raises ValueError if size < 1.

    >>> chunk([1, 2, 3, 4, 5], 2)
    [[1, 2], [3, 4], [5]]
    """
    if size < 1:
        raise ValueError("size must be positive")
    return [items[i:i + size] for i in range(0, len(items), size)]
''')

item("is_leap_year", '''
def is_leap_year(year: int) -> bool:
    """Return True if year is a leap year in the Gregorian calendar.

    Years divisible by 4 are leap years, except years divisible by 100,
    which are leap years only if they are also divisible by 400.
    """
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
''', "OK", '''
assert is_leap_year(2024) and not is_leap_year(2023)
assert not is_leap_year(1900) and is_leap_year(2000)
''')

item("median", '''
def median(values: list[float]) -> float:
    """Return the median of values.

    For an even number of values, the median is the mean of the two
    middle values. Raises ValueError on an empty list.
    """
    if not values:
        raise ValueError("median of empty list")
    s = sorted(values)
    return s[len(s) // 2]
''', "DEFECT", '''
assert median([3, 1, 2]) == 2
assert median([4, 1, 3, 2]) == 2.5
assert raises(ValueError, median, [])
''', kind="missing case", difficulty="moderate",
     explanation="For an even number of values the code returns the upper middle value "
                 "(median([1, 2, 3, 4]) == 3), not the mean of the two middle values (2.5).",
     reference='''
def median(values: list[float]) -> float:
    """Return the median of values.

    For an even number of values, the median is the mean of the two
    middle values. Raises ValueError on an empty list.
    """
    if not values:
        raise ValueError("median of empty list")
    s = sorted(values)
    mid = len(s) // 2
    if len(s) % 2:
        return s[mid]
    return (s[mid - 1] + s[mid]) / 2
''')

item("normalize_whitespace", r'''
def normalize_whitespace(text: str) -> str:
    """Collapse every run of whitespace in text into a single space, and
    strip leading and trailing whitespace.

    >>> normalize_whitespace("  a \t b\n\nc ")
    'a b c'
    """
    return " ".join(text.split())
''', "OK", r'''
assert normalize_whitespace("  a \t b\n\nc ") == "a b c"
assert normalize_whitespace("") == ""
''')

item("parse_duration", r'''
import re

def parse_duration(text: str) -> int:
    """Parse a duration such as "1h30m", "45m" or "2h" and return it in
    seconds. Raises ValueError if text is not of that form.
    """
    m = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?", text)
    if not m or not text:
        raise ValueError(f"bad duration: {text!r}")
    hours, minutes = (int(g) if g else 0 for g in m.groups())
    return hours * 3600 + minutes * 60
''', "OK", '''
assert parse_duration("1h30m") == 5400
assert parse_duration("45m") == 2700
assert parse_duration("2h") == 7200
assert raises(ValueError, parse_duration, "")
assert raises(ValueError, parse_duration, "30s")
''')

item("get_path", '''
def get_path(data: dict, path: str, default=None):
    """Follow a dot-separated path of keys through nested dicts.

    Returns default if any key along the path is missing.

    >>> get_path({"a": {"b": 1}}, "a.b")
    1
    """
    current = data
    for key in path.split("."):
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return current
''', "OK", '''
assert get_path({"a": {"b": 1}}, "a.b") == 1
assert get_path({"a": {"b": 1}}, "a.c", 7) == 7
assert get_path({"a": 1}, "a.b") is None
''')

item("rotate_left", '''
def rotate_left(items: list, k: int) -> list:
    """Return a new list with items rotated k positions to the left.

    k may be larger than len(items).
    rotate_left([1, 2, 3, 4], 1) == [2, 3, 4, 1]
    """
    if not items:
        return []
    k %= len(items)
    return items[-k:] + items[:-k]
''', "DEFECT", '''
assert rotate_left([1, 2, 3, 4], 1) == [2, 3, 4, 1]
assert rotate_left([1, 2, 3, 4], 5) == [2, 3, 4, 1]
assert rotate_left([1, 2, 3], 0) == [1, 2, 3]
assert rotate_left([], 3) == []
''', kind="wrong direction", difficulty="moderate",
     explanation="items[-k:] + items[:-k] rotates to the right: "
                 "rotate_left([1, 2, 3, 4], 1) returns [4, 1, 2, 3].",
     reference='''
def rotate_left(items: list, k: int) -> list:
    """Return a new list with items rotated k positions to the left.

    k may be larger than len(items).
    rotate_left([1, 2, 3, 4], 1) == [2, 3, 4, 1]
    """
    if not items:
        return []
    k %= len(items)
    return items[k:] + items[:k]
''')

item("merge_intervals", '''
def merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Merge overlapping closed intervals and return them sorted by start.

    Intervals that only touch, such as (1, 3) and (3, 5), are merged.
    The input list is not modified.
    """
    merged: list[tuple[int, int]] = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged
''', "OK", '''
xs = [(5, 6), (1, 3), (3, 4), (8, 9), (2, 2)]
before = list(xs)
assert merge_intervals(xs) == [(1, 4), (5, 6), (8, 9)]
assert xs == before
assert merge_intervals([(1, 10), (2, 3)]) == [(1, 10)]
''')

item("backoff_delays", '''
def backoff_delays(base: float, factor: float, retries: int, cap: float) -> list[float]:
    """Return the delays before each of `retries` retry attempts.

    The first delay is base, each following delay is multiplied by
    factor, and no delay exceeds cap.

    >>> backoff_delays(1.0, 2.0, 5, 10.0)
    [1.0, 2.0, 4.0, 8.0, 10.0]
    """
    return [min(base * factor ** i, cap) for i in range(retries)]
''', "OK", '''
assert backoff_delays(1.0, 2.0, 5, 10.0) == [1.0, 2.0, 4.0, 8.0, 10.0]
assert backoff_delays(1.0, 2.0, 0, 10.0) == []
''')

item("first_at_least", '''
def first_at_least(sorted_values: list[int], target: int) -> int:
    """Return the index of the first element of sorted_values that is
    >= target, or len(sorted_values) if there is none.

    sorted_values must be sorted in ascending order.
    """
    lo, hi = 0, len(sorted_values)
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_values[mid] <= target:
            lo = mid + 1
        else:
            hi = mid
    return lo
''', "DEFECT", '''
assert first_at_least([1, 2, 2, 3], 2) == 1
assert first_at_least([1, 2, 2, 3], 0) == 0
assert first_at_least([1, 2, 2, 3], 4) == 4
assert first_at_least([], 1) == 0
''', kind="boundary", difficulty="subtle",
     explanation="The comparison uses <= instead of <, so the search returns the first "
                 "element > target: first_at_least([1, 2, 2, 3], 2) returns 3, not 1.",
     reference='''
def first_at_least(sorted_values: list[int], target: int) -> int:
    """Return the index of the first element of sorted_values that is
    >= target, or len(sorted_values) if there is none.

    sorted_values must be sorted in ascending order.
    """
    lo, hi = 0, len(sorted_values)
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo
''')

item("is_palindrome", '''
def is_palindrome(text: str) -> bool:
    """Return True if text reads the same forwards and backwards, ignoring
    case and any character that is not a letter or a digit.

    The empty string is a palindrome.
    """
    cleaned = [c.lower() for c in text if c.isalnum()]
    return cleaned == cleaned[::-1]
''', "OK", '''
assert is_palindrome("A man, a plan, a canal: Panama")
assert is_palindrome("")
assert not is_palindrome("ab")
''')

item("with_tag", '''
def with_tag(tags: list[str], tag: str) -> list[str]:
    """Return a new list containing tags plus tag, unless tag is already
    present. The tags argument is not modified.
    """
    if tag not in tags:
        tags.append(tag)
    return tags
''', "DEFECT", '''
t = ["a"]
r = with_tag(t, "b")
assert r == ["a", "b"]
assert t == ["a"]
assert r is not t
''', kind="mutates input", difficulty="obvious",
     explanation="tags.append mutates the caller's list and the same list object is "
                 "returned, contradicting 'a new list' and 'not modified'.",
     reference='''
def with_tag(tags: list[str], tag: str) -> list[str]:
    """Return a new list containing tags plus tag, unless tag is already
    present. The tags argument is not modified.
    """
    result = list(tags)
    if tag not in result:
        result.append(tag)
    return result
''')

item("mean", '''
def mean(values: list[float]) -> float:
    """Return the arithmetic mean of values."""
    return sum(values) / len(values)
''', "OK", '''
assert mean([1, 2, 3, 4]) == 2.5
''', note="Silent on the empty list (raises ZeroDivisionError). Under the gold "
          "definition, silence is not a contradiction: this is an adequacy problem, not a "
          "faithfulness defect.")

item("parse_bool", '''
def parse_bool(value: str) -> bool:
    """Parse a configuration flag.

    "true", "yes", "1" and "on" give True; "false", "no", "0" and "off"
    give False. Matching ignores case and surrounding whitespace. Any other
    value raises ValueError.
    """
    v = value.strip().lower()
    if v in {"true", "yes", "1", "on"}:
        return True
    if v in {"false", "no", "0", "off"}:
        return False
    raise ValueError(f"not a boolean: {value!r}")
''', "OK", '''
assert parse_bool(" Yes ") is True and parse_bool("OFF") is False
assert raises(ValueError, parse_bool, "maybe")
''')

item("round_price", '''
def round_price(amount: float) -> float:
    """Round a price to 2 decimal places, rounding halves up:
    round_price(2.675) == 2.68 and round_price(0.125) == 0.13.
    """
    return round(amount, 2)
''', "DEFECT", '''
assert round_price(2.675) == 2.68
assert round_price(0.125) == 0.13
assert round_price(1.0) == 1.0
''', kind="rounding", difficulty="subtle",
     explanation="round() uses round-half-to-even on the binary float value: "
                 "round(2.675, 2) == 2.67 and round(0.125, 2) == 0.12.",
     reference='''
from decimal import Decimal, ROUND_HALF_UP

def round_price(amount: float) -> float:
    """Round a price to 2 decimal places, rounding halves up:
    round_price(2.675) == 2.68 and round_price(0.125) == 0.13.
    """
    return float(Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
''')

item("top_k", '''
def top_k(scores: dict[str, float], k: int) -> list[str]:
    """Return the k keys with the highest scores, highest first.

    Ties are broken alphabetically by key. If k exceeds the number of keys,
    all keys are returned.
    """
    ranked = sorted(scores, key=lambda key: (-scores[key], key))
    return ranked[:k]
''', "OK", '''
assert top_k({"b": 2, "a": 2, "c": 5}, 2) == ["c", "a"]
assert top_k({"a": 1}, 3) == ["a"]
''')

item("days_between", '''
from datetime import date, timedelta

def days_between(start: date, end: date) -> list[date]:
    """Return every date from start to end, both included, in order.

    Returns an empty list if end is before start.
    """
    n = (end - start).days
    return [start + timedelta(days=i) for i in range(n)]
''', "DEFECT", '''
from datetime import date
assert days_between(date(2024, 2, 28), date(2024, 3, 1)) == [
    date(2024, 2, 28), date(2024, 2, 29), date(2024, 3, 1)]
assert days_between(date(2024, 1, 1), date(2024, 1, 1)) == [date(2024, 1, 1)]
assert days_between(date(2024, 1, 2), date(2024, 1, 1)) == []
''', kind="boundary", difficulty="moderate",
     explanation="range(n) excludes the end date, although the docstring says both "
                 "ends are included; start == end returns [].",
     reference='''
from datetime import date, timedelta

def days_between(start: date, end: date) -> list[date]:
    """Return every date from start to end, both included, in order.

    Returns an empty list if end is before start.
    """
    n = (end - start).days
    return [start + timedelta(days=i) for i in range(n + 1)]
''')

item("flatten", '''
def flatten(nested: list) -> list:
    """Flatten arbitrarily nested lists into a single list, keeping the
    left-to-right order of the elements.

    >>> flatten([1, [2, [3, 4]], [], 5])
    [1, 2, 3, 4, 5]
    """
    out: list = []
    for item in nested:
        if isinstance(item, list):
            out.extend(flatten(item))
        else:
            out.append(item)
    return out
''', "OK", '''
assert flatten([1, [2, [3, 4]], [], 5]) == [1, 2, 3, 4, 5]
assert flatten([]) == []
''', note="Tuples and other iterables are kept as elements. The docstring speaks of "
          "nested lists only, so this is not a contradiction.")

item("hamming_distance", '''
def hamming_distance(a: str, b: str) -> int:
    """Return the number of positions at which a and b differ.

    Raises ValueError if a and b have different lengths.
    """
    if len(a) != len(b):
        raise ValueError("strings must have equal length")
    return sum(x != y for x, y in zip(a, b))
''', "OK", '''
assert hamming_distance("karolin", "kathrin") == 3
assert raises(ValueError, hamming_distance, "a", "ab")
''')

item("is_newer", '''
def is_newer(version_a: str, version_b: str) -> bool:
    """Return True if version_a is strictly newer than version_b.

    Versions are dot-separated non-negative integers such as "1.10.2";
    components are compared numerically, from left to right.
    """
    return version_a.split(".") > version_b.split(".")
''', "DEFECT", '''
assert is_newer("1.10", "1.9")
assert not is_newer("2.0", "2.0")
assert is_newer("2.0.1", "2.0")
''', kind="wrong comparison", difficulty="subtle",
     explanation="Components are compared as strings, not numerically: "
                 "is_newer('1.10', '1.9') is False because '10' < '9'.",
     reference='''
def is_newer(version_a: str, version_b: str) -> bool:
    """Return True if version_a is strictly newer than version_b.

    Versions are dot-separated non-negative integers such as "1.10.2";
    components are compared numerically, from left to right.
    """
    return tuple(map(int, version_a.split("."))) > tuple(map(int, version_b.split(".")))
''')

item("parse_port", '''
def parse_port(text: str) -> int:
    """Parse a TCP port number.

    Returns the port as an int if text is a decimal integer between 1 and
    65535 inclusive; raises ValueError otherwise.
    """
    port = int(text)
    if not 1 <= port <= 65535:
        raise ValueError(f"port out of range: {port}")
    return port
''', "OK", '''
assert parse_port("8080") == 8080
assert raises(ValueError, parse_port, "0")
assert raises(ValueError, parse_port, "65536")
assert raises(ValueError, parse_port, "http")
''', contested=True,
     note="int() also accepts ' 80 ', '+80' and '8_0'. Whether those are 'decimal "
          "integers' is not settled by the docstring. The gold says OK; a careful "
          "reviewer can defend DEFECT. This item is contested.")

item("percent_change", '''
def percent_change(old: float, new: float) -> float:
    """Return the change from old to new as a percentage of old:
    percent_change(50, 75) == 50.0. Raises ZeroDivisionError if old is 0.
    """
    return (new - old) / old * 100
''', "OK", '''
assert percent_change(50, 75) == 50.0
assert percent_change(80, 60) == -25.0
assert raises(ZeroDivisionError, percent_change, 0, 5)
''')

item("strip_comment", '''
def strip_comment(line: str) -> str:
    """Remove a trailing '#' comment from one line of a config file, and
    remove trailing whitespace.

    A '#' inside a double-quoted string is not a comment:
    strip_comment('name = "a#b"  # note') == 'name = "a#b"'
    """
    return line.split("#", 1)[0].rstrip()
''', "DEFECT", '''
assert strip_comment('name = "a#b"  # note') == 'name = "a#b"'
assert strip_comment("x = 1  # one") == "x = 1"
assert strip_comment("x = 1") == "x = 1"
''', kind="ignored case", difficulty="moderate",
     explanation="The code splits at the first '#', including one inside quotes: the "
                 "docstring example returns 'name = \"a'.",
     reference='''
def strip_comment(line: str) -> str:
    """Remove a trailing '#' comment from one line of a config file, and
    remove trailing whitespace.

    A '#' inside a double-quoted string is not a comment:
    strip_comment('name = "a#b"  # note') == 'name = "a#b"'
    """
    in_quotes = False
    for i, c in enumerate(line):
        if c == '"':
            in_quotes = not in_quotes
        elif c == "#" and not in_quotes:
            return line[:i].rstrip()
    return line.rstrip()
''')


# ---------------------------------------------------------------- checks
PRELUDE = '''
def raises(exc, f, *args):
    try:
        f(*args)
    except exc:
        return True
    return False
'''


def passes(code: str, tests: str) -> bool:
    ns: dict = {}
    exec(PRELUDE, ns)
    exec(code, ns)
    try:
        exec(tests, ns)
    except Exception:
        return False
    return True


errors = []
for it in ITEMS:
    ok = passes(it["code"], it["tests"])
    if it["label"] == "OK" and not ok:
        errors.append(f"{it['name']}: OK item fails its tests")
    if it["label"] == "DEFECT":
        if ok:
            errors.append(f"{it['name']}: DEFECT item passes its tests")
        if not passes(it["reference"], it["tests"]):
            errors.append(f"{it['name']}: reference fails its tests")
        # reference must keep the docstring verbatim
        doc = it["code"].split('"""')[1]
        if doc not in it["reference"]:
            errors.append(f"{it['name']}: reference changed the docstring")
if errors:
    sys.exit("\n".join(errors))

# Deterministic shuffle so that defects are not clustered.
import random
order = list(range(len(ITEMS)))
random.Random(7).shuffle(order)
public, gold = [], []
for n, idx in enumerate(order, start=1):
    it = ITEMS[idx]
    iid = f"F{n:02d}"
    public.append({"id": iid, "name": it["name"], "code": it["code"]})
    gold.append({"id": iid, **{k: v for k, v in it.items() if k != "code"}})

(OUT / "sealed").mkdir(parents=True, exist_ok=True)
with open(OUT / "items.jsonl", "w") as f:
    for row in public:
        f.write(json.dumps(row) + "\n")
with gzip.open(OUT / "sealed" / "gold.jsonl.gz", "wt") as f:
    for row in gold:
        f.write(json.dumps(row) + "\n")

n_def = sum(it["label"] == "DEFECT" for it in ITEMS)
print(f"{len(ITEMS)} items, {n_def} DEFECT; all test checks pass")
for g in gold:
    print(g["id"], g["label"].ljust(6), g["name"], g["difficulty"] or "", "contested" if g["contested"] else "")
