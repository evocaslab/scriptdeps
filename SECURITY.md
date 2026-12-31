# Security policy

## Supported versions

Only the latest release gets fixes.

## Reporting a vulnerability

Please do not open a public issue. Use GitHub's private vulnerability reporting instead:
**Security** tab of this repository, then **Report a vulnerability**.

Include what you found, how to reproduce it, and the version (tag or commit). You get a first answer within 7 days.

## Scope

scriptdeps reads Python (`.py`) files under the target folder (default `scripts/`, skipping `__pycache__`, `.venv`,
`node_modules` and `conftest.py`) and `.pre-commit-config.yaml` in the repository root. It writes no files and keeps no
state: it prints its output (text or JSON) to standard output and syntax-error warnings to standard error. It runs no
external commands, uses no network and uses no secrets.

The files it reads are untrusted input: Python scripts are parsed with `ast.parse` and never imported or executed, and
`.pre-commit-config.yaml` is parsed with `yaml.safe_load` (its `files` and `exclude` patterns are compiled with Python's
`re` module).
