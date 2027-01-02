"""Compare the import graph with the `files:` regex of each Python test hook of a pre-commit or prek config."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Final, TypeIs, cast

import yaml

from scriptdeps.graph import Graph, build_graph

CONFIG: Final = ".pre-commit-config.yaml"


class ConfigError(Exception):
    """The hook config is missing or cannot be used."""


@dataclass
class HookResult:
    """One test hook: what its tests reach against what its regex selects (Python files only)."""

    hook: str
    tests: list[str]
    reached: set[str]
    selected: set[str]

    @property
    def missed(self) -> list[str]:
        """Return the files the tests reach that the regex does not select."""
        return sorted(self.reached - self.selected)

    @property
    def extra(self) -> list[str]:
        """Return the files the regex selects that the graph does not reach."""
        return sorted(self.selected - self.reached)


def _is_mapping(value: object) -> TypeIs[dict[object, object]]:
    return isinstance(value, dict)


def _is_list(value: object) -> TypeIs[list[object]]:
    return isinstance(value, list)


def _mapping(value: object, problem: str) -> dict[str, object]:
    if not _is_mapping(value):
        raise ConfigError(problem)
    return {str(key): item for key, item in value.items()}


def _items(value: object, problem: str) -> list[object]:
    if not _is_list(value):
        raise ConfigError(problem)
    return value


def _regex(value: object, default: str) -> re.Pattern[str]:
    if not value:
        return re.compile(default)
    if not isinstance(value, str):
        msg = f"a `files` or `exclude` value is not a string: {value!r}"
        raise ConfigError(msg)
    return re.compile(value)


def _hooks(config: Mapping[str, object]) -> list[dict[str, object]]:
    repos = _items(config.get("repos", []), "'repos' is not a list")
    return [
        _mapping(hook, "a hook entry is not a mapping")
        for repo in repos
        for hook in _items(_mapping(repo, "a repo entry is not a mapping").get("hooks", []), "'hooks' is not a list")
    ]


def compare_hooks(graph: Graph, config: Mapping[str, object], folder: str = "scripts") -> list[HookResult]:
    """Return one result per hook that runs a Python test below the folder."""
    prefix = Path(folder).as_posix()
    entry_file = re.compile(r"[^\s'\";]+\.py" if prefix == "." else rf"{re.escape(prefix)}/[^\s'\";]+\.py")
    results: list[HookResult] = []
    everywhere = _regex(config.get("exclude"), r"(?!)")
    for hook in _hooks(config):
        args = _items(hook.get("args") or [], "'args' is not a list")
        command = " ".join([str(hook.get("entry", "")), *map(str, args)])
        # as_posix drops a leading `./`, which the graph's keys do not have
        named = {t for t in (Path(m.group()).as_posix() for m in entry_file.finditer(command)) if t in graph.edges}
        tests = sorted(t for t in named if Path(t).name.startswith("test_"))
        if not tests:
            continue
        files = _regex(hook.get("files"), "")
        exclude = _regex(hook.get("exclude"), r"(?!)")
        selected = {f for f in graph.edges if files.search(f) and not exclude.search(f) and not everywhere.search(f)}
        results.append(HookResult(str(hook["id"]), tests, graph.closure(tests), selected))
    return results


def render_report(results: list[HookResult], *, only_differences: bool = False) -> str:
    """Format the per-hook differences and the totals."""
    lines: list[str] = []
    for r in results:
        differs = bool(r.missed or r.extra)
        if only_differences and not differs:
            continue
        lines.append(
            f"{r.hook}: tests {' '.join(r.tests)}; graph {len(r.reached)} files, regex {len(r.selected)}"
            + ("" if differs else ", same")
        )
        lines.extend(f"  missed by regex: {name}" for name in r.missed)
        lines.extend(f"  regex only: {name}" for name in r.extra)
    missed = [r for r in results if r.missed]
    extra = [r for r in results if r.extra]
    lines.append(
        f"total: {len(results)} test hooks, {sum(bool(r.missed or r.extra) for r in results)} differ; "
        + f"missed by regex {sum(len(r.missed) for r in results)} edges in {len(missed)} hooks; "
        + f"regex only {sum(len(r.extra) for r in results)} in {len(extra)} hooks"
    )
    return "\n".join(lines) + "\n"


def load(root: Path, folder: str = "scripts") -> list[HookResult]:
    """Build the graph of root and compare it with its hook config."""
    path = root / CONFIG
    try:
        raw = cast("object", yaml.safe_load(path.read_text(encoding="utf-8")))
    except FileNotFoundError as error:
        msg = f"no {CONFIG} in {root}"
        raise ConfigError(msg) from error
    except yaml.YAMLError as error:
        msg = f"{path} is not valid YAML: {error}"
        raise ConfigError(msg) from error
    config = _mapping(raw, f"{path} is empty or not a mapping")
    try:
        return compare_hooks(build_graph(root, folder), config, folder)
    except ConfigError as error:
        msg = f"{path}: {error}"
        raise ConfigError(msg) from error
