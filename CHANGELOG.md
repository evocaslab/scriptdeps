# Changelog

## 0.1.1

- Normalize trailing slashes and `./` in `--folder` when matching hook entries.
- Resolve repo-relative `.py` script paths in addition to sibling paths.

## 0.1.0

- `report`: each test hook's `files:` regex against what its tests import or load.
- `affected`: the test hooks a change selects, by the graph and by the regexes.
