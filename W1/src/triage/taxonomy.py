"""Per-repo component vocabularies, read from `config/repos.toml`.

`config/repos.toml` is the file that defines what a component *is* for each
repo, and it says plainly that the vocabularies are not comparable across
repos. Reading it here rather than re-typing the lists keeps one source of
truth, and means a repo added to the config is understood by triage without a
code change.
"""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any, cast

_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "repos.toml"

# A repo whose component labels the config leaves empty (textual) still needs
# somewhere to put an issue, and so does a repo we have never seen.
UNKNOWN_COMPONENT = "unknown"


def _load_config(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("rb") as handle:
        return tomllib.load(handle)


def load_components(path: Path | None = None) -> dict[str, list[str]]:
    """Map repo key -> allowed component names, from the config file."""
    config = _load_config(path or _CONFIG_PATH)
    raw_repos: object = config.get("repos")
    out: dict[str, list[str]] = {}
    if not isinstance(raw_repos, list):
        return out
    for entry in cast("list[object]", raw_repos):
        if not isinstance(entry, dict):
            continue
        record = cast("dict[str, object]", entry)
        key = record.get("key")
        labels = record.get("component_labels")
        if not isinstance(key, str):
            continue
        names: list[str] = []
        if isinstance(labels, dict):
            for name in cast("dict[str, object]", labels):
                names.append(name)
        out[key] = sorted(names)
    return out


_components_cache: dict[str, list[str]] | None = None


def components_for(repo: str) -> list[str]:
    """Allowed component values for `repo`, always including "unknown"."""
    global _components_cache
    if _components_cache is None:
        _components_cache = load_components()
    return [*_components_cache.get(repo, []), UNKNOWN_COMPONENT]
