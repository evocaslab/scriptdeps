---
name: scriptdeps
description: Find which test hooks a change to a repo's Python scripts affects, and where a hook's files regex misses a dependency. Use when a change ran too few tests or before narrowing a hook's files pattern.
---

# scriptdeps

It reads the code and only reports. `evocaslab-scriptdeps agent-help` prints the commands.

1. `evocaslab-scriptdeps affected <changed files>`: run the hooks of the `graph:` line too.
2. `evocaslab-scriptdeps report --only-differences`: widen a regex that shows "missed by regex".
3. Data files, shell scripts and run-time paths are not seen: keep those patterns in the regex.

Exit codes: 0 done, 1 no usable hook config, 2 wrong usage. `--json` prints an object with `schema_version`.
