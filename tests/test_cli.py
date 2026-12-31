"""The command line over a two-file repo."""

import json
from pathlib import Path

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
