# scriptdeps

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="brand/generated/banner-dark.svg">
  <img alt="scriptdeps" src="brand/generated/banner.svg" width="506">
</picture>

For repos full of Python scripts with one test hook each: it reads their imports and loads and tells which test hooks a
change affects, and where a hook's hand-written `files:` regex disagrees.

Status: beta

## In plain words

A test hook usually says which files should wake it, as a pattern somebody typed by hand. The code changes, the
pattern does not.

Think of a phone tree for a school: a list says whom to call when a class is cancelled. `scriptdeps` rebuilds the list
from who is actually in the class and shows the names the written list forgot.

Example: `test_report.py` imports `report.py`, which imports `dates.py`. The hook says `files: report`. A change to
`dates.py` runs no test; `scriptdeps` names it.

Where the analogy breaks:

- It reads the code and never runs it, so a path built at run time, a data file or a shell script is not seen.
- It only reports. Skipping a test on this answer alone is your risk.

## Install

```bash
uv tool install git+https://github.com/evocaslab/scriptdeps
```

## Quick start

In a repo with `scripts/` and a `.pre-commit-config.yaml` (prek or pre-commit):

```bash
scriptdeps report --only-differences
scriptdeps affected scripts/lib/dates.py
```

`--folder tools` reads another folder, `--root DIR` another repo, `--json` prints one object with `schema_version`.
Exit codes: 0 done, 1 no usable `.pre-commit-config.yaml` (missing, empty or invalid; see stderr), 2 wrong usage.

As a library:

```python
from pathlib import Path

from scriptdeps import build_graph

graph = build_graph(Path("."))
print(sorted(graph.closure(["scripts/test_report.py"])))
```

## Use with AI agents

[`skills/scriptdeps/SKILL.md`](skills/scriptdeps/SKILL.md) is the
agent skill; `evocaslab-scriptdeps agent-help` prints the commands. `evocaslab-scriptdeps` and `scriptdeps` are the
same command.

## Docs map

- [ARCHITECTURE.md](ARCHITECTURE.md): the parts and the flow
- [WHY.md](WHY.md): why not the other ways
- [User stories](docs/user-stories.md)
- [Brand book](docs/brand.md): name, voice and logo
- [CHANGELOG.md](CHANGELOG.md),
  [SECURITY.md](SECURITY.md),
  [CONTRIBUTING.md](CONTRIBUTING.md),
  [AGENTS.md](AGENTS.md)

## How this is built

Most of this code and documentation is written by AI coding agents (Claude Code and others) under the maintainer's
direction. Changes pass the repository's automated checks before they land: tests, lints and a type check. Not every
line is reviewed by a person. The working rules are in
[AGENTS.md](AGENTS.md).

## License

`MIT OR Apache-2.0`, see [LICENSE](LICENSE).

## Needs

What it takes to run and work on this repo: [docs/needs.md](docs/needs.md), generated from `needs.yaml`.
