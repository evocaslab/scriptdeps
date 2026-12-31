# Instructions for AI agents

Keep this project simple, readable and easy to extend. Prefer the smallest change that solves the task. This file holds
what is specific to scriptdeps (library); HQ's `practices/` hold the general rules and this file wins where they differ.

- Never edit on `main`: work in a branch inside a worktree.
- `just q-check` (the hooks over every file) must pass before committing. Fix, don't silence: no `--no-verify`, no bare
  `# noqa` or skipped test.
- Never commit a secret. Keep `needs.yaml` current: a new tool or service is added in the commit that introduces it.
- Change repo files with the Edit and Write tools, never `cat >`, `sed -i` or a heredoc through Bash.
- Development flow: this repo follows HQ practices/dev-flow.md.
- Test-first for behaviour changes: a new kind of edge gets its fixture case in `tests/` before the code.
- The command stays a Python program, not Rust: it reads Python with the standard library's own parser.
- A change of behaviour bumps the version in `pyproject.toml` and `src/scriptdeps/__init__.py` and gets a
  `CHANGELOG.md` line: consumers pin a commit.
