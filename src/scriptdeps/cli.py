"""The `scriptdeps` command: the hook report, the affected tests, and help for agents."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Annotated, Final

import typer

from scriptdeps import __version__
from scriptdeps.hooks import ConfigError, HookResult, load, render_report

SCHEMA_VERSION: Final[int] = 1
AGENT_HELP: Final[str] = """scriptdeps: which test hooks a change to a repo's Python scripts affects. Report only.

  scriptdeps affected FILE...          the hooks the import graph selects next to the hooks the `files:` regexes select
  scriptdeps report --only-differences every test hook whose `files:` regex differs from what its tests reach

Run it in the repo root, or pass --root DIR; --folder names the folder of the scripts (default: scripts).
--json prints one object with schema_version.
Exit codes: 0 done, 1 no usable .pre-commit-config.yaml (see stderr), 2 wrong usage.
Not seen: data files, shell scripts, paths built at run time. Do not skip a test on this answer alone.
"""

app = typer.Typer(add_completion=False, no_args_is_help=True, help="Test hooks a Python script change affects.")

Root = Annotated[Path, typer.Option(help="The repository.")]
Folder = Annotated[str, typer.Option(help="The folder of the scripts, relative to the repository.")]
Json = Annotated[bool, typer.Option("--json", help="Print the result as one JSON object.")]
_HERE: Final = Path()


def _emit(payload: dict[str, object]) -> None:
    _ = sys.stdout.write(json.dumps({"schema_version": SCHEMA_VERSION, **payload}) + "\n")


def _load(root: Path, folder: str) -> list[HookResult]:
    try:
        return load(root.resolve(), folder)
    except ConfigError as error:
        _ = sys.stderr.write(f"scriptdeps: {error}\n")
        raise typer.Exit(1) from error


def _version(value: bool) -> None:
    if value:
        _ = sys.stdout.write(f"scriptdeps {__version__} (evocaslab-scriptdeps)\n")
        raise typer.Exit(0)


@app.callback()
def main(
    version: Annotated[bool, typer.Option("--version", callback=_version, is_eager=True)] = False,
) -> None:
    """Test hooks a Python script change affects."""
    _ = version


@app.command()
def report(
    *,
    root: Root = _HERE,
    folder: Folder = "scripts",
    only_differences: Annotated[bool, typer.Option("--only-differences", help="Leave out equal hooks.")] = False,
    as_json: Json = False,
) -> None:
    """Print each test hook's graph-affected files against its `files:` regex."""
    results = _load(root, folder)
    if not as_json:
        _ = sys.stdout.write(render_report(results, only_differences=only_differences))
        return
    _emit(
        {
            "hooks": [
                {"hook": r.hook, "tests": r.tests, "missed": r.missed, "regex_only": r.extra}
                for r in results
                if not only_differences or r.missed or r.extra
            ]
        }
    )


@app.command()
def affected(
    files: Annotated[list[str], typer.Argument(help="Changed files, repo-relative.")],
    *,
    root: Root = _HERE,
    folder: Folder = "scripts",
    as_json: Json = False,
) -> None:
    """Print the test hooks a change selects: by the graph, and by the regexes."""
    results = _load(root, folder)
    answer = {
        name: {
            "graph": [r.hook for r in results if Path(name).as_posix() in r.reached],
            "regex": [r.hook for r in results if Path(name).as_posix() in r.selected],
        }
        for name in files
    }
    if as_json:
        _emit({"files": answer})
        return
    for name, hooks in answer.items():
        _ = sys.stdout.write(
            f"{name}\n  graph: {' '.join(hooks['graph']) or '-'}\n  regex: {' '.join(hooks['regex']) or '-'}\n"
        )


@app.command("agent-help")
def agent_help() -> None:
    """Print how an agent asks which tests a change affects."""
    _ = sys.stdout.write(AGENT_HELP)
