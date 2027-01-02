# Changelog

## 0.1.6

- Report a `ConfigError` (exit code 1) when a hook entry is not a mapping, or its `args`, `files` or `exclude` has the wrong type.
- Check types with basedpyright in `all` mode.

## 0.1.5

- Normalize paths passed to `affected` (such as `./scripts/a.py` or `scripts//a.py`) before matching graph and regex sets.
- Report a `ConfigError` (exit code 1) when `.pre-commit-config.yaml` has a null or non-list `repos` or `hooks` entry, or a non-mapping repo entry.

## 0.1.4

- A missing, empty or invalid `.pre-commit-config.yaml` gives a message and exit code 1 instead of a traceback.

## 0.1.3

- Count a script that a test names with an f-string path.
- Keep hooks whose entry names a test as `./test_x.py` with `--folder .`.

## 0.1.2

- Keep relative imports within their package instead of falling back to an unrelated module of the same name.

## 0.1.1

- Normalize trailing slashes and `./` in `--folder` when matching hook entries.
- Resolve repo-relative `.py` script paths in addition to sibling paths.

## 0.1.0

- `report`: each test hook's `files:` regex against what its tests import or load.
- `affected`: the test hooks a change selects, by the graph and by the regexes.
