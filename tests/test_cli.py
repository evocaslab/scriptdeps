"""The command line over a two-file repo."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from scriptdeps.cli import app

CONFIG = "repos:\n- hooks:\n  - {id: a-tests, entry: scripts/test_a.py, files: '^scripts/test_a'}\n"


def test_affected_names_the_hook_the_regex_misses(tmp_path: Path) -> None:
    (tmp_path / "scripts").mkdir()
    _ = (tmp_path / "scripts" / "a.py").write_text("X = 1\n", encoding="utf-8")
    _ = (tmp_path / "scripts" / "test_a.py").write_text("import a\n", encoding="utf-8")
    _ = (tmp_path / ".pre-commit-config.yaml").write_text(CONFIG, encoding="utf-8")
    result = CliRunner().invoke(app, ["affected", "scripts/a.py", "--root", str(tmp_path), "--json"])
    assert result.exit_code == 0
    assert json.loads(result.stdout)["files"] == {"scripts/a.py": {"graph": ["a-tests"], "regex": []}}


@pytest.mark.parametrize("arg", ["./scripts/a.py", "scripts//a.py"])
def test_affected_normalizes_dot_slash_and_double_slash(tmp_path: Path, arg: str) -> None:
    (tmp_path / "scripts").mkdir()
    _ = (tmp_path / "scripts" / "a.py").write_text("X = 1\n", encoding="utf-8")
    _ = (tmp_path / "scripts" / "test_a.py").write_text("import a\n", encoding="utf-8")
    _ = (tmp_path / ".pre-commit-config.yaml").write_text(CONFIG, encoding="utf-8")
    result = CliRunner().invoke(app, ["affected", arg, "--root", str(tmp_path), "--json"])
    assert result.exit_code == 0
    assert json.loads(result.stdout)["files"] == {arg: {"graph": ["a-tests"], "regex": []}}


def test_report_with_trailing_slash_in_folder(tmp_path: Path) -> None:
    (tmp_path / "tools").mkdir()
    _ = (tmp_path / "tools" / "a.py").write_text("X = 1\n", encoding="utf-8")
    _ = (tmp_path / "tools" / "test_a.py").write_text("import a\n", encoding="utf-8")
    config = "repos:\n- hooks:\n  - {id: a-tests, entry: tools/test_a.py, files: '^tools/'}\n"
    _ = (tmp_path / ".pre-commit-config.yaml").write_text(config, encoding="utf-8")
    result = CliRunner().invoke(app, ["report", "--root", str(tmp_path), "--folder", "tools/"])
    assert result.exit_code == 0
    assert "1 test hooks, 0 differ" in result.stdout


@pytest.mark.parametrize("command", [["report"], ["affected", "scripts/a.py"]])
@pytest.mark.parametrize(
    "config",
    [None, "", "- a list\n", "repos: [\n", "repos:\n", "repos:\n- hooks:\n"],
    ids=["missing", "empty", "list", "not-yaml", "repos-null", "hooks-null"],
)
def test_an_unusable_config_is_a_message_and_exit_1(tmp_path: Path, command: list[str], config: str | None) -> None:
    if config is not None:
        _ = (tmp_path / ".pre-commit-config.yaml").write_text(config, encoding="utf-8")
    result = CliRunner().invoke(app, [*command, "--root", str(tmp_path), "--json"])
    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit)
    assert result.stderr.startswith("scriptdeps: ")
    assert ".pre-commit-config.yaml" in result.stderr
    assert result.stdout == ""
