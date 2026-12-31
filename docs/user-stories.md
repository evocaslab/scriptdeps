# User stories: scriptdeps

Reviewed against the code on 2026-12-22.

One entry per goal a user reaches with `scriptdeps`, the Given/When/Then lines that confirm it, and the test that
proves each. Status: `built` (every line names a test that exists).

## Index

| Id | Goal | Actor | Status |
| --- | --- | --- | --- |
| US-1 | find the hooks whose `files:` regex misses a dependency | developer | built |
| US-2 | ask which tests a change affects | developer | built |

## US-1: find the hooks whose files regex misses a dependency

```yaml
schema: 1
id: US-1
actor: developer
goal: find the hooks whose `files:` regex misses a dependency
why: so that a change to a shared helper does not skip its tests
status: built
accept:
  - gwt: Given a test reaching a helper the regex does not select, when reported, then the helper is listed.
    test: test_hooks_list_what_the_regex_misses_and_adds
proof:
  cmd: uv run --locked pytest
```

## US-2: ask which tests a change affects

```yaml
schema: 1
id: US-2
actor: developer
goal: ask which tests a change affects
why: so that the right tests run before a commit
status: built
accept:
  - gwt: Given a changed file a test imports, when asked, then that test's hook is in the graph's answer.
    test: test_affected_names_the_hook_the_regex_misses
proof:
  cmd: uv run --locked pytest
```
