# Every command is a recipe; `just` lists them.
set positional-arguments
set quiet

# Install the git hooks
[group('setup')]
setup-hooks:
    prek install

# The full gate: every hook over every file
[group('quality')]
q-check:
    prek run --all-files

# Public-profile scan of the tree; needs `ommascan` on PATH and OMMASCAN_RULES set to its rules
[group('quality')]
q-ommascan:
    ommascan scan static . --rules "${OMMASCAN_RULES:?}" --preset public --format result

# Check this repo with needs
[group('quality')]
[metadata('manual')]
q-needs-check:
    uvx --from evocaslab-needs==0.2.0 needs lint
