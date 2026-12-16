# Changelog

Changes that the people running the kit would notice, newest first. Changes inside the code
that leave the kit's behavior as it was are in the commit history, not here.

## Unreleased

### Restructure, phase 1: the manual fill is gone
- `cm record manual` is removed, along with the `[manual]` section of the settings file. A
  `[manual]` section is now refused as an unknown section.
- `cm record start` no longer writes a `[manual]` section. It ends by saying where to put the
  token and which loads to run next, instead of pointing at a manual that no longer exists.
- The `AGENTS.md` that `cm cmdb start` writes no longer sends the assistant to manual pages. It
  points to `cm cmdb model describe`, which lists every type.
- A missing `release.types` now says to add a `release.types` table to `settings.toml`.

### Restructure, phase 0: safety net
- No change to the kit's behavior.
- Added a test suite (`tests/`) that needs no server: every command's help, a first run in a
  temporary workspace, and the defects the December review confirmed.
- The gate (`check.py`) runs only checks that exist, and GitHub Actions runs the same checks
  on Windows and Linux for every push.
- Added a command reference, `docs/reference/commands.md`, generated from the parser and
  checked against it.
