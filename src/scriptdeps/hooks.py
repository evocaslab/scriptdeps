"""Compare the import graph with the `files:` regex of each Python test hook of a pre-commit or prek config."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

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


def compare_hooks(graph: Graph, config: Mapping[str, Any], folder: str = "scripts") -> list[HookResult]:
    """Return one result per hook that runs a Python test below the folder."""
    prefix = Path(folder).as_posix()
    entry_file = re.compile(r"[^\s'\";]+\.py" if prefix == "." else rf"{re.escape(prefix)}/[^\s'\";]+\.py")
    results = []
    everywhere = re.compile(config.get("exclude") or r"(?!)")
    for hook in (h for repo in config.get("repos", []) for h in repo.get("hooks", [])):
        command = " ".join([str(hook.get("entry", "")), *map(str, hook.get("args") or [])])
        # as_posix drops a leading `./`, which the graph's keys do not have
        named = {t for t in (Path(m).as_posix() for m in entry_file.findall(command)) if t in graph.edges}
        tests = sorted(t for t in named if Path(t).name.startswith("test_"))
        if not tests:
            continue
        files = re.compile(hook.get("files") or "")
        exclude = re.compile(hook.get("exclude") or r"(?!)")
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
        f"missed by regex {sum(len(r.missed) for r in results)} edges in {len(missed)} hooks; "
        f"regex only {sum(len(r.extra) for r in results)} in {len(extra)} hooks"
    )
    return "\n".join(lines) + "\n"


def _check_config(config: Mapping[str, Any], path: Path) -> None:
    repos = config.get("repos", [])
    if not isinstance(repos, list):
        msg = f"{path}: 'repos' is not a list"
        raise ConfigError(msg)
    for repo in repos:
        if not isinstance(repo, dict):
            msg = f"{path}: a repo entry is not a mapping"
            raise ConfigError(msg)
        hooks = repo.get("hooks", [])
        if not isinstance(hooks, list):
            msg = f"{path}: 'hooks' is not a list"
            raise ConfigError(msg)


def load(root: Path, folder: str = "scripts") -> list[HookResult]:
    """Build the graph of root and compare it with its hook config."""
    path = root / CONFIG
    try:
        config = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        msg = f"no {CONFIG} in {root}"
        raise ConfigError(msg) from error
    except yaml.YAMLError as error:
        msg = f"{path} is not valid YAML: {error}"
        raise ConfigError(msg) from error
    if not isinstance(config, dict):
        msg = f"{path} is empty or not a mapping"
        raise ConfigError(msg)
    _check_config(config, path)
    return compare_hooks(build_graph(root, folder), config, folder)
