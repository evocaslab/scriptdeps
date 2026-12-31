"""The graph code is a library: it never imports the command line."""

from __future__ import annotations

import ast
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "src" / "scriptdeps"


def imported(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


def test_the_library_does_not_import_the_command_line() -> None:
    for module in ("graph", "hooks"):
        assert not {"typer", "scriptdeps.cli"} & imported(SOURCE / f"{module}.py")
