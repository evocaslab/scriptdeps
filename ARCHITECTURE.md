# Architecture

One command that reads a repo and prints. It parses the Python files with `ast`, never imports or runs them, keeps no
state and uses no network.

```mermaid
flowchart LR
    files[scripts/**/*.py] --> graph[graph.py: imports, loads, named paths]
    config[.pre-commit-config.yaml] --> hooks[hooks.py: test hooks and their files regex]
    graph --> hooks
    hooks --> cli[cli.py: report, affected]
```

The library (`scriptdeps.build_graph`, `scriptdeps.Resolver`) is for tools that build their own selection on the same
edges: a subclass of `Resolver` may override `parse` and `is_dir` to read a tree that is not on disk.
