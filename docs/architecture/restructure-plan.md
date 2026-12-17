# Restructure plan

Status: proposed 2026-12-15. Owner: systems architect (Claude).

This plan fixes how ovoco-config (cm-kit) is put together. Every phase leaves the kit working,
with every check passing, before the next phase starts.

**No one runs the kit yet.** So there's no backward compatibility to keep: no old settings
files, stores, pins or install paths are in use. The plan removes compatibility code rather than
adding any, and it changes what the kit does wherever that makes it better. Each change is
listed in `CHANGELOG.md`.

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
### Phase 1b: remove compatibility code
- Remove store migrations from earlier formats. The store starts at one baseline format, and
  migrations are added again only once someone runs the kit.
- Remove the retired-section handling (`RETIRED_REPOSITORY_SECTIONS` and the like), and any
  code path that exists only to read an older layout or an older pin.

### Phase 2: one shape for every module (done)
Each module package has:

| File | Role |
| --- | --- |
| `cli.py` | The verbs and their arguments, and the name of each verb's handler. `cm --help` imports every module's `cli.py`, so it imports nothing heavy. |
| `handlers.py` | One function per verb: the parsed arguments in, the exit code and text out. A handler is imported only when its verb runs. |
| `run.py` | Where a verb needs more than one call: settings, then the work, then the output. Only modules that need it have one. |
| other files | The module's logic. No argparse, no printing. |

The plan first said to merge `commands.py` and `handlers.py`. That would have made every
`cm --help` import every module's dependencies, so the split stays and only the names changed:
`commands.py` became `cli.py`, and `command.py` became `run.py`.

The core units that every module uses stay single files at layer 0. The commands that act on
them became packages of their own:
- `cmkit/layout.py` (was `workspace.py`): the workspace's file names and paths.
- `cmkit/workspace/`: `cm workspace` (was `workspace_commands.py`, `workspace_handlers.py`
  and `wheel_cleanup.py`).
- `cmkit/configuration/`: `cm settings show` and `cm settings check` (was `settings_commands`,
  `settings_handlers`, `settings_check` and `settings_show`). Its `kit_check.py` holds the wheel
  and pin audit that used to live in `pin.py`.

Putting a core unit and its commands in one package makes them import each other, which the
layer check rejects. That's why they're separate packages.

The CMDB module (`cmdb/cmdbkit`) has its own dispatcher design, where `cli.py` dispatches and
`commands.py` parses. That's the opposite naming, and it's a later phase.

### Phase 3: split the large files (done)
- `cmkit/settings.py` (2,296 lines) became the package `cmkit/settings/`, whose modules import
  in one direction only:

  | Module | Holds |
  | --- | --- |
  | `model.py` | the errors, `Settings` and its parts, the file names, and the name helpers |
  | `files.py` | reading a file's TOML, naming the file in every fault |
  | `placement.py` | which file each line belongs in, and the format line against the layout |
  | `parse.py` | `load`, `parse` and `parse_data`: one settings file into `Settings` |
  | `start.py` | the file `cm record start` writes |
  | `show.py` | the lines `cm settings show` lists |
  | `split.py` | the split layout: the app's file, each repository's file, the local file, joined |
  | `choice.py` | which workspace a command reads |

  `cmkit/settings/__init__.py` names the package's public interface in `__all__`. The rest of
  the kit keeps writing `settings.load(...)`.
- `cmkit/store/types.py` (1,656 lines) became `cmkit/store/types/`, with one file of record
  types for each module that owns some, plus `model.py` for `Field` and `RecordType`. The
  catalog stays in the store, at layer 0. Having each module register its own types would make
  layer 0 depend on the modules above it.

### Phase 4: repository layout (done)
```
packages/
  core/       kit-core: the workspace layout, migrations, the lock, backups, SQL Server
  cm/         cm-kit: the cm command and its modules
  cmdb/       cmdb-kit: the CM database, with its UAF model under schema/
  platform/   cm-kit-platform: the platform team's module
docs/
  architecture/   this plan, the review, the settings note
  model/          the mission, capabilities and modules, for cm-kit and for the CMDB
  reference/      the generated command reference
tests/            unit tests, and integration tests against SQL Server
tools/            the command reference generator and the version bump
pyproject.toml    the workspace: the tools' settings and the gate, no package of its own
requirements-dev.txt   every package, editable, with the tools
VERSION           the one release number
```
- The four packages share one release number. `tests/test_versions.py` checks that `VERSION`,
  each `__version__` and each pin between the packages agree.
  `python tools/bump_version.py <version>` writes all of them.
- `uv.lock` is gone, since it named the old paths. The root `pyproject.toml` declares a uv
  workspace over `packages/*`, so `uv lock` makes a new one wherever uv is installed.

### Phase 4b: the src layout (done)
Per `best-practices.md`, gap 1: move each package to `packages/<name>/src/<package>/`, so the
tests run against the installed package and a missing data file fails the tests, not a user.

### Phase 5: fix the review's defects (done)
Every finding of `docs/architecture/review-2026-12.md` is fixed, each with a test, and those
whose truth lives in SQL Server are tested against SQL Server 2022 (Phase 5b). Two calls
were made along the way:
- A SQL login with no certificate is refused. `certificate = "none"` accepts an unencrypted
  connection on purpose.
- The warehouse's facts follow the export, removals included, within the export's own network
  and workspace.

One nit stays: `_branch_policies` reads before `_branches` checks `release_branches`, so a
`release_branches` written as text gives a message about one character. It's cosmetic, since
the file is refused either way.

Work through `docs/architecture/review-2026-12.md` (the review findings), each fix with a test.

### Phase 5b: SQL Server integration tests (started)
Several of the review's findings live in SQL that only a server can judge: transactions,
collation, unique indexes, and the order of statements. Add a test suite that runs against SQL
Server 2022 in a container (a GitHub Actions service on the Linux runner), and skips where no
server is given. It covers:
- the warehouse tables, dimensions and facts load;
- the CMDB tables apply, records load and sets amend;
- review finding 6, fixed: a rename that keeps an identity, or that changes only capitals,
  collided with the old row. Reordering couldn't fix it, because removing first breaks a kept
  row that still names a removed row until the amend moves it. The load now finds renames and
  updates the held row in place, tested in `tests/integration/test_cmdb_amend.py`.

### Phase 7: one settings layout, declared once (done)
The design, step by step, is in `phase-7-settings.md`.

See `settings-layouts.md`, "Decided". It runs after the CMDB naming and before the manual, so
the manual describes the final shape:
1. A declarative table of every settings line, and a generator for its JSON Schema and its
   reference page, both checked by the gate.
2. Parsing, placement and `cm settings show` driven by the table.
3. The one-file layout removed. `cm record start` writes the split layout.
4. `collection` and `token_variable` per repository, resolved for every server call.

### Phase 8: the outside world, done as its owners advise (done, the reporting revisions API deferred until a capture from the team's server, which `tools/capture_reporting.py` makes)
The design, step by step, is in `phase-8-outside-world.md`.

Per `best-practices.md`, gaps 2 to 4:
- the Azure DevOps client honors Retry-After and backs off on 429 and 503, tested against a
  fake server;
- a collection can ask for a Microsoft Entra ID token (Azure CLI, service principal or managed
  identity) in place of a personal access token.

### Phase 9: SQL Server as the system of record (ADR 0001), done
The design, step by step, is in `phase-9-system-of-record.md`.

The largest phase, done one module at a time so the kit works after each step:
1. **The frame (done).**
   - `kitcore.schema_migrations`: numbered migrations for a schema the code fixes, recorded in
     `<schema>.schema_migration`, all waiting ones in one transaction, and a database ahead
     of the kit refused.
   - `cmkit.database`: the `records` schema and its migrations, a `UnitOfWork` protocol, a
     `SqlServerUnitOfWork`, and `cm database status` and `upgrade`.
   - Design call: the records schema lives in the CM database, reached through the settings
     that already name it (the `warehouse` section's server and sign-in, and `cmdb.database`).
     Phase 7 may rename that section, since it now serves more than the warehouse.
   - Fakes for the repositories come with each repository, starting in step 2.
2. **Decisions first**: governance, release decisions, transfers and receipts, excerpt marks.
   They're the records that exist nowhere but `record.db`.
3. **Copies of the CMDB go.** Expected installs, document revisions, deliverables, interfaces,
   services and release values are read through the CMDB module.
4. **Facts (done).** Each loader writes straight to SQL Server: work items, code, tags and
   files each through a port of its own; the other thirty types (objectives, people, change
   requests, gate records, ATC, the release's records, installs, documents, the excerpt)
   through one `FactRows` port.
5. **The warehouse** is built inside SQL Server from those tables; the CSV export as an
   internal hop goes (done: the facts load reads the CM database; its rules move into
   set-based SQL only when a measured load needs it).
6. **The store goes (done)**: `record.db`, `cm record create`, `status`, `join` and
   `export`, the store's migrations, the store format in the pin, and the workspace lock;
   `cm database status --counts` has the row counts `cm record status` had.

### Phase 11: running the kit on Kubernetes (proposed)
The design and the step-by-step build, with every command in bash and PowerShell, are in
`phase-11-kubernetes.md`. It comes after the manual, once the kit's
shape is final:
- an image built from the wheels;
- a Helm chart with the schema Job and one CronJob for each scheduled command;
- KEDA-scaled build agents;
- a CI run of the chart against a kind cluster with SQL Server.

## Order from here
4b (done), then 9 (system of record), then 7 (settings), then 8 (the outside world),
then 10 (the CMDB in the kit's shape, done; see `phase-10-cmdb-shape.md`),
then 6 (the manual, done; see `phase-6-manual.md`), then 11 (Kubernetes, done; see
`phase-11-kubernetes.md`). What's done is recorded in `phases-done.md`. Phase 9 comes before 7 because the workspace stops
holding data, which simplifies the settings.

### Phase 6: the manual
The design, step by step, is in `phase-6-manual.md`.

Write a new manual from the code:
- installation and first run
- an architecture page (this layering and the registry)
- a guide for each module
- the generated command reference

The gate checks that the reference matches the code.

## Rules for every change
- Each phase is its own commit, or series of commits, on a branch, and the gate passes before
  it merges.
- Behavior may change where that makes the kit better. Every such change is listed in
  `CHANGELOG.md`, with the reason.
