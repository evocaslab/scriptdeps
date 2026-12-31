# Security policy

## Supported versions

Only the latest release gets fixes.

## Reporting a vulnerability

Please do not open a public issue. Use GitHub's private vulnerability reporting instead:
**Security** tab of this repository, then **Report a vulnerability**.

Include what you found, how to reproduce it, and the version (tag or commit). You get a first answer within 7 days.

## Scope

scriptdeps reads the three files git gives it, writes the merge result into one of them, and runs `git merge-file`.
It uses no network and no secrets. The content of the merged files is untrusted input: it is parsed with
`yaml.safe_load` and never executed.
