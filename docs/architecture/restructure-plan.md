# Restructure plan

Status: proposed 2026-12-15. Owner: systems architect (Claude).

This plan fixes how ovoco-config (cm-kit) is put together. It doesn't change what the kit
does for the people who run it. Every phase leaves the kit working, with every check passing,
before the next phase starts.

## What to keep

- **Layering.** `cmkit/layers.py` gives each unit a layer and checks that imports only point
  down. It's the backbone of the design.
- **The module registry.** Modules register through the `cm.modules` and `cm.loaders` entry
  points, so cmdb and platform plug in the same way the built-in modules do.
- **The SQL layer.** Identifiers are quoted, values are parameters, and transactions roll back
  on failure. The review found no injection anywhere.
- **Strict typing.** mypy runs in strict mode on every package and passes.

## What's wrong

1. **There's no safety net.** The tests are gone, and the gate (`check.py`) can't pass: it
   runs `tests/`, `internal/` and the manual, none of which exists. Nothing stops a change from
   breaking the kit.
2. **The repository layout is inconsistent.** `cmkit/` sits at the root, and the root
   `pyproject.toml` is both cm-kit's package file and the whole repository's gate
   configuration. The other three packages (`core/`, `cmdb/`, `platform/`) each sit in their
   own folder.
3. **Modules don't share one shape.**
   - Each module package has `commands.py` (the argument parser) and `handlers.py` (turns the
     parsed arguments into a call).
   - Eight of them add a `command.py` that does the work. The rest do the work in `handlers.py`.
   - Settings and workspace aren't packages at all, but six flat files: `settings_*.py` and
     `workspace_*.py`.
   - `command.py` next to `commands.py` is easy to misread.
4. **Two files are far too large.**
   - `cmkit/settings.py`, 2,000+ lines, mixes the settings data classes, parsing of the
     one-file and split layouts, validation, joining, display and workspace choice.
   - `cmkit/store/types.py`, 1,650 lines, holds every module's record types in one file, far
     from the modules that own them.
5. **There are duplicates and leftovers.**
   - `model/` and `cmdb/model/` hold the same four pages, and they now differ.
   - `cmdb/drafts/` holds a spreadsheet inside the source tree.
   - The version number is written in five places: `VERSION` and four `__version__` lines.
6. **Dead machinery.** The manual fill (`cm record manual`, `kitcore.manual`, the `[manual]`
   settings section, and `start`'s manual lines) works from a manual that no longer exists.

## Phases

### Phase 0: safety net
- Add a `tests/` suite that needs no server:
  - every command's `--help` parses
  - `cm record start` and `cm record status` run in a temporary workspace
  - pure-function tests for the defects the review found
- Rewrite the gate so it only runs checks that exist: format, lint, types, layers, tests, and
  the command reference.
- Add a GitHub Actions workflow that runs the gate on each push and pull request.

### Phase 1: take out the manual machinery
- Remove `cm record manual`, `cmkit/record/manual.py`, `kitcore/manual.py`, and the `[manual]`
  settings section.
- Remove the manual lines `start` writes and prints, and the CMDB adopt step that uses them.
- A settings file that still has `[manual]` is read without error and reported as retired. This
  follows the existing `RETIRED_REPOSITORY_SECTIONS` pattern.

### Phase 2: one shape for every module
Each module package becomes:

| File | Role |
| --- | --- |
| `cli.py` | The verbs and their arguments (was `commands.py`), and the handler for each verb (was `handlers.py`). |
| `run.py` | Where a verb needs more than a call: settings to work to output (was `command.py`). |
| other files | The module's logic. No argparse, no printing. |

- Settings and workspace become packages, `cmkit/settings/` and `cmkit/workspace/`, in the
  same shape.
- The entry point names (`cm.modules`) stay. Only their targets change, and old targets keep
  working for one release through re-exports.

### Phase 3: split the large files
- `cmkit/settings.py` splits into `model.py` (data classes), `layouts.py` (one-file and split
  reading), `validate.py`, `joined.py`, `show.py` and `choice.py` (choosing the workspace).
- `cmkit/store/types.py` keeps `Field` and `RecordType`. Each module declares its own record
  types in a `records.py`, and the store collects them through the registry, as the commands
  already are.

### Phase 4: repository layout
- Move every package to `packages/<name>/` with its own `pyproject.toml`: `core`, `cm`,
  `cmdb` and `platform`.
- The root `pyproject.toml` becomes the workspace and gate configuration only.
- Keep one version, in `VERSION`, read by every package at build time.
- Merge `model/` and `cmdb/model/` into one `docs/model/`. Move `cmdb/drafts/` out of the
  source tree.

### Phase 5: fix the review's defects
Work through `docs/architecture/review-2026-12.md` (the review findings), each fix with a test.

### Phase 6: the manual
Write a new manual from the code:
- installation and first run
- an architecture page (this layering and the registry)
- a guide for each module
- the generated command reference

The gate checks that the reference matches the code.

## Rules for every change
- Each phase is its own commit, or series of commits, on a branch, and the gate passes before
  it merges.
- No behavior change for people running the kit, except removing the manual fill. Command
  names, arguments, exit codes and settings files stay as they are.
- Settings files written by 0.25.x keep loading.
