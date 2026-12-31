---
id: 0001-static-ast-not-coverage
status: accepted
date: 2026-12-22
---

# Read the code, do not record a run

## Context

Selecting tests by coverage needs a full run in one environment. A repo of self-contained uv scripts has one
environment per script.

## Considered options

| Option | Good | Bad |
| --- | --- | --- |
| Record coverage on a full run | sees run-time paths | needs one environment for every test |
| Parse the files with `ast` | works without installing anything | misses data files, shell scripts and run-time paths |

## Decision

Parse every file with `ast` and follow imports, importlib loads and, in tests, named script paths. Nothing is imported
or run.

## Consequences

The answer widens a hand-written pattern. It does not replace a full run.
