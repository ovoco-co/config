# Changelog

Changes that the people running the kit would notice, newest first. Changes inside the code
that leave the kit's behavior as it was are in the commit history, not here.

## Unreleased

### Restructure, phase 3: the two largest files split
- `cm record status`, `cm record types` and `cm record model` list the record types grouped by
  the module that owns them, in the order `cm --help` lists the modules. They used to be
  interleaved. The types themselves are unchanged.

### Restructure, phase 1b: no compatibility with earlier releases
No one runs the kit yet, so the code that read workspaces, stores and files made by earlier
releases is gone.
- The record store starts at format 1, a single baseline. Migrations 2 and 3 (keys that
  changed, and the dropped control commit tables) are gone, along with the guards that stopped
  a write until `cm workspace upgrade` had run. The migration framework stays for later
  releases.
- `cm cmdb adopt`, which moved a CMDB workspace from before 0.18.0 into cm-kit's, is removed.
- The CMDB's list of removed types and attributes, `removed.json`, starts empty. The
  mechanism that drops what a release removes stays for later releases.
- A repository file with the `[platform]` section retired in 0.13.0 is no longer let through
  and reported. It's now an unknown section like any other.
- A decisions file with `controlled_from_commit` is no longer refused with a message about
  earlier releases.
- `cm record join` no longer counts or reports decisions with no repository, which only stores
  from earlier releases had.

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
