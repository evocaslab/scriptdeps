"""The import graph on a small fixture tree: import and path edges, and the hook comparison."""

from pathlib import Path

import pytest

from scriptdeps import build_graph, compare_hooks, render_report

FIXTURE = {
    "scripts/docs/leaf.py": "X = 1\n",
    "scripts/repos/middle.py": (
        "import sys\nfrom pathlib import Path\n"
        "sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'docs'))\n"
        "from leaf import X\n"
    ),
    "scripts/repos/test_middle.py": "import middle\n",
    "scripts/repos/dash-tool.py": "Y = 2\n",
    "scripts/repos/test_dash.py": (
        "import importlib.util\nfrom pathlib import Path\nHERE = Path(__file__).parent\n"
        "spec = importlib.util.spec_from_file_location('dash', HERE / 'dash-tool.py')\n"
    ),
    "scripts/repos/test_loader.py": (
        "import importlib.util\ndef load(n):\n    return importlib.util.spec_from_file_location(n, n)\n"
        "load('dash-tool.py')\n"
    ),
    "scripts/g/test_group.py": (
        "from pathlib import Path\nGROUP = sorted(Path(__file__).parent.glob('test_group_*.py'))\n"
    ),
    "scripts/g/test_group_a.py": "",
    "scripts/pkg/__init__.py": "",
    "scripts/pkg/part.py": "",
    "scripts/test_pkg.py": "from pkg import part\n",
    "scripts/loop.py": (
        "import sys\nfrom pathlib import Path\nROOT = Path(__file__).resolve().parent\n"
        "for folder in (ROOT / 'docs', ROOT / 'repos'):\n    sys.path.append(str(folder))\nimport leaf, middle\n"
    ),
}


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    for name, text in FIXTURE.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        _ = path.write_text(text, encoding="utf-8")
    return tmp_path


def hook(hook_id: str, entry: str, files: str) -> dict[str, str]:
    return {"id": hook_id, "entry": entry, "files": files}


def test_a_test_is_affected_through_two_import_hops(tree: Path) -> None:
    graph = build_graph(tree)
    assert "scripts/docs/leaf.py" in graph.closure(["scripts/repos/test_middle.py"])


def test_path_loads_packages_and_path_loops_are_edges(tree: Path) -> None:
    graph = build_graph(tree)
    assert "scripts/repos/dash-tool.py" in graph.closure(["scripts/repos/test_dash.py"])
    assert "scripts/repos/dash-tool.py" in graph.closure(["scripts/repos/test_loader.py"])
    assert "scripts/g/test_group_a.py" in graph.closure(["scripts/g/test_group.py"])
    assert graph.closure(["scripts/test_pkg.py"]) >= {"scripts/pkg/__init__.py", "scripts/pkg/part.py"}
    assert graph.closure(["scripts/loop.py"]) >= {"scripts/docs/leaf.py", "scripts/repos/middle.py"}


def test_hooks_list_what_the_regex_misses_and_adds(tree: Path) -> None:
    config = {
        "repos": [
            {
                "hooks": [
                    hook("middle-tests", "scripts/repos/test_middle.py", r"^scripts/repos/(test_)?middle\.py$|dash"),
                    hook("lint", "ruff check", r"\.py$"),
                ]
            }
        ]
    }
    [result] = compare_hooks(build_graph(tree), config)
    assert result.missed == ["scripts/docs/leaf.py"]
    assert result.extra == ["scripts/repos/dash-tool.py", "scripts/repos/test_dash.py"]
    report = render_report([result])
    assert "scripts/docs/leaf.py" in report
    assert "1 test hooks, 1 differ" in report


def test_another_folder_than_scripts(tmp_path: Path) -> None:
    (tmp_path / "tools").mkdir()
    _ = (tmp_path / "tools" / "a.py").write_text("X = 1\n", encoding="utf-8")
    _ = (tmp_path / "tools" / "test_a.py").write_text("import a\n", encoding="utf-8")
    config = {"repos": [{"hooks": [hook("a-tests", "tools/test_a.py", r"^tools/")]}]}
    [result] = compare_hooks(build_graph(tmp_path, "tools"), config, "tools")
    assert result.reached == {"tools/a.py", "tools/test_a.py"}
