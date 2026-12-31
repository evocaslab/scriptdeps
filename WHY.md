# Why scriptdeps

A repo of many small scripts often has one test hook per script, each with a hand-written `files:` regex. A shared
helper gets a new importer and no regex learns of it, so its change runs too few tests.

## When not to use it

- Your code is one installed Python package with one pytest suite. The tools below know more about it.
- You need a proof that a skipped test could not fail. `scriptdeps` reads code and never runs it, so a path built at run
  time, a data file or a shell script is not seen.
- All tests finish in seconds. Running all of them on every change is simpler and always correct.

## Compared with

Checked on 2026-12-31.

| Alternative | Best at | Pick it instead when |
| --- | --- | --- |
| [pytest-testmon](https://github.com/tarpas/pytest-testmon) | Choosing single tests from recorded coverage | One environment runs all your tests. It needs a first full run, and scripts that each declare their own dependencies have no shared environment |
| [Tach](https://github.com/tach-org/tach) | Module boundaries, and `tach test` for the modules a change touches | Your code is a set of modules listed in `tach.toml` and tested by pytest |
| [Pants](https://github.com/pantsbuild/pants) | Dependency inference, caching and running only what changed | A whole team can adopt a build system |
| [Bazel](https://bazel.build/) | Exact targets over many languages | You already declare targets for everything |
| [grimp](https://github.com/python-grimp/grimp) | A fast import graph of a package, as a library | You want to ask questions about one package in Python code |

Running every test on every change needs no tool and misses nothing; do that while the time does not hurt.

Two parts are why this tool exists: it follows scripts that are not in a package, and it compares the graph with the
`files:` patterns of a pre-commit or prek config and names each difference.

## What stays out

It reads and reports, as text or `--json`. Running tests, caching results and changing the hook config belong to the
tools that call it.

## Sources

Searched for: python test impact analysis; tests affected by change import graph; pre-commit files regex dependency;
PEP 723 script tests affected. The pages of the tools in the table were found by search; Tach's `tach test` was read in
its [command reference](https://github.com/tach-org/tach/blob/main/docs/usage/commands.md). Other tools may exist.
