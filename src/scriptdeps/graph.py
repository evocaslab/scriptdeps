"""Static import graph of a repo's Python scripts: who imports or loads whom.

Edges: `import` and `from` statements resolved in the script's own folder and the folders it puts on `sys.path`
(else the one local module of that name), packages with their `__init__.py`, and importlib loads by path, also
through a local helper. A test_*.py file also depends on every script it names by path (it runs it); other modules
that run a script in a subprocess do not. Not seen: data files, shell scripts, paths built at run time.
conftest.py files load for every pytest run and are left out (a change there selects everything).
"""

from __future__ import annotations

import ast
import fnmatch
import os
import sys
from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Final

SKIPPED_DIRS: Final = frozenset(("__pycache__", ".venv", "node_modules"))
LOADERS: Final = ("spec_from_file_location", "SourceFileLoader", "import_module", "run_path")


@dataclass
class Graph:
    """Nodes are repo-relative .py paths; `edges[a]` are the files `a` imports or loads."""

    edges: dict[str, set[str]]

    def closure(self, starts: Iterable[str]) -> set[str]:
        """Return the starts and every file they reach."""
        seen: set[str] = set()
        todo = [s for s in starts if s in self.edges]
        while todo:
            node = todo.pop()
            if node not in seen:
                seen.add(node)
                todo.extend(self.edges[node] - seen)
        return seen


def _parent(path: str) -> str:
    return str(Path(path).parent)


def _under(head: str, tail: str) -> str:
    return str(Path(head) / tail)


class Evaluator:
    """Evaluate the path expressions of one script (`Path(__file__).parents[1] / "docs"`) without running it."""

    def __init__(self, path: str, tree: ast.Module) -> None:
        """Bind the names assigned from path expressions, in source order."""
        self.names: dict[str, list[str]] = {"__file__": [path]}
        binds = [n for n in ast.walk(tree) if isinstance(n, ast.Assign | ast.AnnAssign | ast.For)]
        for node in sorted(binds, key=lambda n: n.lineno):
            if isinstance(node, ast.For):
                items = node.iter.elts if isinstance(node.iter, ast.Tuple | ast.List) else []
                values = [v for item in items for v in self.value(item)]
                targets: list[ast.expr] = [node.target]
            else:
                values = self.value(node.value) if node.value else []
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name) and values:
                    self.names[target.id] = values

    def value(self, node: ast.expr) -> list[str]:
        """Return the strings the expression can be, empty when it cannot be told."""
        out: list[str] = []
        match node:
            case ast.Constant(value=str(text)):
                out = [text]
            case ast.JoinedStr(values=parts):
                out = self.join([p.value if isinstance(p, ast.FormattedValue) else p for p in parts], str.__add__)
            case ast.Name(id=name):
                out = self.names.get(name, [])
            case ast.Attribute(value=inner, attr="parent"):
                out = [_parent(v) for v in self.value(inner)]
            case ast.Subscript(value=ast.Attribute(value=inner, attr="parents"), slice=ast.Constant(value=int(n))):
                out = [str(Path(v).parents[n]) for v in self.value(inner) if n < len(Path(v).parents)]
            case ast.BinOp(left=left, op=ast.Div(), right=right):
                out = self.join([left, right])
            case ast.Call(func=func, args=args):
                out = self.call(func, args)
            case _:
                pass
        return out

    def join(self, parts: list[ast.expr], glue: Callable[[str, str], str] | None = None) -> list[str]:
        """Join the values of the parts (as paths unless `glue` says else), every combination."""
        out = [""]
        for part in parts:
            out = [(glue or _under)(head, tail) for head in out for tail in self.value(part)]
        return out

    def call(self, func: ast.expr, args: list[ast.expr]) -> list[str]:
        """Evaluate the path functions scripts use: str, Path, resolve, joinpath, os.path.*."""
        name = func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else ""
        owner = func.value if isinstance(func, ast.Attribute) else None
        out: list[str] = []
        if name in ("resolve", "absolute") and owner is not None:
            out = self.value(owner)
        elif name == "joinpath" and owner is not None:
            out = self.join([owner, *args])
        elif args and name in ("str", "fspath", "abspath", "realpath"):
            out = self.value(args[0])
        elif args and name == "dirname":
            out = [_parent(v) for v in self.value(args[0])]
        elif args and name in ("Path", "join"):
            out = self.join(args)
        return out


class Resolver:
    """Turn the imports and paths of the scripts into edges between them."""

    def __init__(self, root: Path, files: list[str]) -> None:
        """Index the files by module name."""
        self.root: Path = root
        self.files: set[str] = set(files)
        self.stems: defaultdict[str, list[str]] = defaultdict(list)
        for name in files:
            path = Path(name)
            self.stems[path.parent.name if path.name == "__init__.py" else path.stem].append(name)

    def relative(self, path: str) -> str | None:
        """Return the node for an absolute path, None when it is not one of the scripts."""
        if not Path(path).is_absolute():
            return None
        name = os.path.relpath(os.path.normpath(path), self.root)
        return name if name in self.files else None

    def module(self, parts: list[str], dirs: list[str], *, fallback: bool = True) -> list[str]:
        """Return the files that importing `parts` from the search folders loads (packages included)."""
        for folder in dirs:
            found: list[str] = []
            base = folder
            for index, part in enumerate(parts):
                base = _under(base, part)
                init = self.relative(_under(base, "__init__.py"))
                if init:
                    found.append(init)
                plain = self.relative(base + ".py") if index == len(parts) - 1 else None
                if plain:
                    return [*found, plain]
                if not init and not self.is_dir(base):
                    break
            else:
                if found:
                    return found
        if not fallback or len(parts) != 1 or parts[0] in sys.stdlib_module_names:
            return []
        # a folder an importer put on sys.path: take the only local module of that name
        only = self.stems.get(parts[0], [])
        return only if len(only) == 1 else []

    def is_dir(self, path: str) -> bool:
        """Say whether an absolute path is a folder (overridden to read another tree)."""
        return Path(path).is_dir()

    def parse(self, name: str) -> ast.Module | None:
        """Return the script's syntax tree, None when it cannot be parsed (overridden to read another tree)."""
        try:
            return ast.parse((self.root / name).read_bytes(), filename=name)
        except SyntaxError:
            _ = sys.stderr.write(f"scriptdeps: cannot parse {name}\n")
            return None

    def edges(self, name: str) -> set[str]:
        """Return what one script imports or loads."""
        path = str(self.root / name)
        tree = self.parse(name)
        if tree is None:
            return set()
        paths = Evaluator(path, tree)
        nodes = list(ast.walk(tree))
        calls = [n for n in nodes if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)]
        dirs = [_parent(path)]
        for call in calls:
            func = call.func
            if isinstance(func, ast.Attribute) and func.attr in ("insert", "append") and _is_sys_path(func.value):
                dirs.extend(v for a in call.args[-1:] for v in paths.value(a) if Path(v).is_absolute())
        found = {f for node in nodes for f in self.imported(node, dirs)}
        found.update(self.loaded(nodes, paths, dirs))
        if Path(name).name.startswith("test_"):  # a test runs or reads its script: every path it names counts
            for node in nodes:
                if isinstance(node, ast.BinOp | ast.Call | ast.Constant | ast.JoinedStr):
                    found.update(self.scripts(paths.value(node), dirs))
                if isinstance(node, ast.Call):
                    found.update(self.globbed(node, paths))
        found.discard(name)
        return found

    def scripts(self, values: list[str], dirs: list[str]) -> list[str]:
        """Return the nodes named by .py paths (absolute, sibling, or repo-relative)."""
        root = str(self.root)
        return [
            n
            for v in values
            if v.endswith(".py") and (n := self.relative(_under(dirs[0], v)) or self.relative(_under(root, v)))
        ]

    def globbed(self, call: ast.Call, paths: Evaluator) -> list[str]:
        """Return what `folder.glob("test_part_*.py")` collects."""
        func = call.func
        if not (isinstance(func, ast.Attribute) and func.attr == "glob" and call.args):
            return []
        folders = [os.path.relpath(f, self.root) for f in paths.value(func.value) if Path(f).is_absolute()]
        return [
            name
            for folder in folders
            for pattern in paths.value(call.args[0])
            for name in self.files
            if _parent(name) == folder and fnmatch.fnmatchcase(Path(name).name, pattern)
        ]

    def loaded(self, nodes: list[ast.AST], paths: Evaluator, dirs: list[str]) -> set[str]:
        """Return what importlib loads, also through a local helper (`load("x")` for x.py)."""
        helpers = {
            f.name
            for f in nodes
            if isinstance(f, ast.FunctionDef)
            and any(isinstance(c, ast.Call) and _callee(c) in LOADERS for c in ast.walk(f))
        }
        found: set[str] = set()
        for call in (n for n in nodes if isinstance(n, ast.Call)):
            callee = _callee(call)
            if callee not in LOADERS and callee not in helpers:
                continue
            for arg in [*call.args, *(k.value for k in call.keywords)]:
                values = paths.value(arg)
                found.update(self.scripts(values, dirs))
                if callee in helpers:
                    found.update(self.scripts([f"{v}.py" for v in values], dirs))
                if callee == "import_module":
                    found.update(f for v in values for f in self.module(v.split("."), dirs))
        return found

    def imported(self, node: ast.AST, dirs: list[str]) -> list[str]:
        """Return the files one import statement loads."""
        if isinstance(node, ast.Import):
            return [f for alias in node.names for f in self.module(alias.name.split("."), dirs)]
        if not isinstance(node, ast.ImportFrom):
            return []
        base = node.module.split(".") if node.module else []
        if node.level:
            dirs = [str(Path(dirs[0], *[".."] * (node.level - 1)))]
        fallback = not node.level
        found = list(self.module(base, dirs, fallback=fallback)) if base else []
        if base or node.level:
            for alias in node.names:
                found.extend(self.module([*base, alias.name], dirs, fallback=fallback))
        return found


def _callee(call: ast.Call) -> str:
    func = call.func
    return func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else ""


def _is_sys_path(node: ast.expr) -> bool:
    return isinstance(node, ast.Attribute) and node.attr == "path" and getattr(node.value, "id", "") == "sys"


def build_graph(root: Path, folder: str = "scripts") -> Graph:
    """Parse every Python file under root/folder and return its graph."""
    root = root.resolve()
    files = sorted(
        str(p.relative_to(root))
        for p in (root / folder).rglob("*.py")
        if not SKIPPED_DIRS.intersection(p.relative_to(root).parts) and p.name != "conftest.py"
    )
    resolver = Resolver(root, files)
    return Graph({name: resolver.edges(name) for name in files})
