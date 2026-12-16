# Phase 6: the manual, written from the code

Status: the architect's plan, 2026-12-15. It comes last, so it describes the kit's final
shape after Phases 9, 7, 8 and 10. The owner removed the old manual on purpose, and nothing in
it is reused. This one is written from the code, and kept true by tests.

## The principle: Diátaxis

The manual follows **Diátaxis**, the documentation framework Canonical has adopted as its
standard. It sorts documentation by what the reader needs at that moment:

```mermaid
quadrantChart
    title Diátaxis: four kinds of page
    x-axis "Learning" --> "Working"
    y-axis "Knowing" --> "Doing"
    quadrant-1 "How-to guides"
    quadrant-2 "Tutorials"
    quadrant-3 "Explanation"
    quadrant-4 "Reference"
```

| Kind | For | In this manual |
| --- | --- | --- |
| **Tutorials** (learning by doing) | someone new to the kit | a first workspace against a test SQL Server; recording a first decision; a first release audit |
| **How-to guides** (a task to finish) | someone at work | set up a program's settings repository; add a team's repository; load the records on a schedule; run the gate in a pipeline; accept a finding; audit and ship a release; move records between networks; start the CMDB and cut over; upgrade the kit |
| **Reference** (facts to look up) | someone checking a detail | every command; every settings line; every table of the records and `cm` schemas; exit codes; the JSON Schemas |
| **Explanation** (understanding) | someone deciding or designing | what the kit is for; the system of record; how a commit is tied to an approved change; the CMDB's lifecycle; the architecture, which links to `docs/architecture/` |

## Where it lives, and how it's read

- **Folders:** `docs/manual/`, with `tutorials/`, `how-to/`, `reference/` and `explanation/`,
  and an `index.md` that says which to read first.
- **Format:** plain Markdown with Mermaid diagrams, read on GitHub, with no site generator to
  run. A site (such as MkDocs) can be added later without rewriting a page.
- **Plain English** for the people who run CM, not only developers, with each term the CM
  field uses explained where it first appears.

## Kept true by tests

The old manual drifted from the code. Three things stop that this time:

```mermaid
flowchart LR
    code["The code"] --> gen["Generated reference pages<br/>commands, settings, schemas, tables"]
    gen -- "the gate compares" --> code
    tut["Tutorials and how-to guides"] -- "each command block is run<br/>by a test against SQL Server" --> code
    links["Every link between pages"] -- "checked by the gate" --> tut
```

1. **Reference pages are generated, never written by hand:**
   - commands, by `tools/command_reference.py`, as now;
   - settings, from the Phase 7 table;
   - the schemas, from the same table;
   - the records tables, from the migrations;
   - the CMDB's tables, from the table plan.

   The gate fails when a page differs from the code.
2. **Every command in a tutorial or how-to guide is run by a test.** A fenced block marked
   `console` is collected by `tests/test_manual.py` and run in a temporary workspace against
   the integration SQL Server, with a fake Azure DevOps server. A command whose name, arguments
   or output changes breaks the test, not the reader.
3. **Every link between pages is checked by the gate**, so a renamed page can't leave a dead
   link behind.

## The steps

1. **6.1 The generated reference:** settings, schemas, the records tables and the CMDB tables
   join the command reference under `docs/manual/reference/`, each checked by the gate. **(done)**
   `docs/reference/` moved to `docs/manual/reference/`, and `tables.md` joined it, made by
   `tools/table_reference.py`: the kit's tables from its migrations, the CMDB's from its table
   plan on the shipped model. **Design call:** the kit's tables are read from the migration
   files rather than from a live server, so the gate needs no SQL Server; the parse is held to
   the kit's own form of `CREATE TABLE`, and a test fails if it reads fewer tables than the
   migrations make. The CMDB's columns carry the model's descriptions; the kit's don't, as
   its migrations have none (a column description is for the explanation pages to give).
2. **6.2 The test that runs the manual's command blocks**, and the link check. **(done)**
   `tools/manual.py` (a gate and CI step) checks each tutorial and how-to page: every `bash`
   block is followed by a `powershell` block that says the same, and both hold only what a
   test can run (comments, variables set, and `cm` commands, one to a line; a block to be read
   and not run is fenced as `text`). It also checks every local link and heading anchor in
   `docs/` and `README.md`. `tests/integration/test_manual_commands.py` runs each page's
   `bash` blocks in order, in an empty folder with a database of its own. **Design calls:**
   the blocks are `bash` and `powershell` rather than `console`, since the team reads both
   shells and the twin check keeps them from drifting; the runner calls `cm`'s `main` in the
   test's process rather than a shell, so it runs the same on Windows and Linux; a page leaves
   the server, the database and the password to the reader, as `SQL_SERVER`, `SQL_DATABASE`
   and `CM_DATABASE_PASSWORD`, which the test sets for its server. The fake Azure DevOps
   server joins when the first page needs it, in 6.3 or 6.4.
   - **6.2b The output a page shows is checked too (done).** A `text` block after a
     paragraph that begins `**Check:**` is the output of the `cm` command before it; the
     integration test fails a page where a line of it (other than `...`, lines left out) isn't
     a line the command printed. **Design call:** a page shows its own example values (a
     database named `cm_tutorial`), and the test reads each as the value the run gave that
     variable, from the page's `export` lines, so a reader sees output like their own and the
     test holds it to the real thing.
3. **6.3 The tutorials**, written and run.
   - **6.3a Your first workspace (done):** `tutorials/first-workspace.md` starts a workspace,
     names the CM database, and builds and checks its tables, run in CI against SQL Server and
     `tests/fakes/ado_server.py`, a fake Azure DevOps server on this computer that answers a
     project's repositories and a repository's files, and records any other request so a
     page asking more fails its test. Writing it found two faults of `cm record start`, now
     fixed: in an empty folder with no repository it named a settings file that didn't exist,
     and in a started folder it said that folder's file had no repositories section; and its
     next step said to edit `settings.toml` by hand where `cm database settings` does it.
     **Design calls:** the reader's values are variables a page asks for and the test sets
     (`SQL_SERVER`, `SQL_PORT`, `SQL_USER`, `SQL_DATABASE`, `CM_DATABASE_PASSWORD`,
     `ADO_COLLECTION`, `ADO_PROJECT`, `ADO_REPOSITORY`, `CM_TOKEN`), shown to the reader in
     `text` blocks so the test doesn't run them; the output a page shows is checked where it
     names something that changes, such as the latest migration, by a unit test.
   - **6.3b Your first decision (done):** `tutorials/first-decision.md` records the control
     day with `cm governance control`: a dry run, the decision, and the policy read back.
     **Design call:** each tutorial starts from an empty folder and sets its workspace up
     again in its first step, so it runs alone, in the test and for a reader, rather than
     depending on the tutorial before it.
   - **6.3c Your first release audit (done):** `tutorials/first-release-audit.md` loads the
     work items, code and tags, and audits `v1.0`, against the fake server's `demo()`
     history: a commit before the control day, then two through approved pull requests
     linked to work items, tagged `v1.0`. The fake's answers take the fields the kit's
     client reads, so a change to what the client reads shows as a failing page.
4. **6.4 The how-to guides**, one job per page, written and run.
   - **6.4a Add a team's repository (done):** `how-to/add-a-repository.md`. Writing it found
     no command to add one: `cm record start` checks a started workspace against its options
     and changes nothing, and its message said a new repository would be added. **Design
     call:** `cm settings repository <name> --integration-branch <branch> [--project]` adds
     the section, as `cm database settings` adds the database's, refusing a listed name and
     putting the file back where it then can't be read; start's message names it.
   - **6.4b Accept a commit the audit flags (done):** `how-to/accept-a-commit.md`: audit,
     propose, approve, audit again. The fake's history gains a commit pushed to `main` with no
     pull request, tagged `v1.1`. **Design call:** a command a page means to fail is preceded,
     in both shells, by `# exits <code>`; the runner holds it to that code, and the twin check
     to both blocks saying so, as a failed audit is part of the job.
   - **6.4c Upgrade the kit (done):** `how-to/upgrade-the-kit.md`: the wheels, the pin, the
     database's migrations. Writing it found the command help still naming the record store,
     gone since Phase 9 (`cm workspace upgrade` said it moved the store's format); the help
     now names the CM database, and the reference with it. **Design call:** the example
     values a page's shown output is read with are the first tutorial's, where the variables
     are set once, so a how-to guide shows `cm_tutorial` without repeating them.
   - **6.4d Load the records on a schedule (done):** `how-to/load-on-a-schedule.md`: the loads
     by hand, the counts, the pipeline's sign-in, and a nightly Azure Pipelines schedule.
     **Design call:** the kit prints no scheduled pipeline of its own (`cm pipeline template`
     is the gate's), so the guide gives one to copy; Phase 11's CronJobs schedule the same
     commands on Kubernetes.
   - **6.4e Run the gate in a pipeline (done):** `how-to/run-the-gate.md`: the gate by hand
     on a commit it passes and one it stops (`# exits 1`), the repository's pipeline, and the
     compliance stage it extends from the settings repository.
   - **6.4f Move records between networks (done):** `how-to/move-records-between-networks.md`:
     request, approve, receive and list a transfer. **Design call:** a runnable page makes no
     files, as the runner runs only `cm` commands, so the guide moves a folder the kit wrote,
     the release audit's evidence. CI showed the kit keeps the duties apart by the account
     signed in: the requester's account can't approve. The test runs as one account, as a
     reader trying it alone would, so the approval and the receipt, each another person's
     job, are shown and not run.
   - **6.4g Start the CMDB and cut over (done):** `how-to/start-the-cmdb.md`: start, build the
     tables, load and check the records, record the cutover, and see a load refused after it.
     Writing it found `cm cmdb start` writing its own server and database, `localhost` and
     `CM`, though the workspace's `[database]` section names the CM database the CMDB's `cm`
     schema is in since Phase 9. **Design call:** the CMDB signs in as the workspace does,
     from that section (and the local file's certificate); a line of the `cmdb` section takes
     the place of its namesake, for a CMDB kept elsewhere; no `cmdb` line is required, and
     start writes only what it's given.
5. **6.5 The explanation pages**, drawing on `docs/architecture/` without copying it. **(done)**
   `explanation/`: what the kit is for, the system of record, how a commit is tied to an
   approved change, the CMDB's lifecycle, and how the kit is built. Each names the rule as the
   code applies it (the statuses, the change types, the approval read from a work item's
   history), checked against the code as written, and links to the architecture documents
   for the reasons rather than repeating them.
6. **6.6 `README.md`**, short, pointing to the manual's index. The packages'
   `pyproject.toml` files name it again. **(done)** `README.md` and `docs/manual/index.md`,
   which says what to read first and lists every page. **Design call:** setuptools takes a
   package's readme from its own folder only, so each package has a short `README.md` of its
   own, named in its `pyproject.toml`, that says what the package is and links to the manual.

## Sources

- [Diátaxis](https://diataxis.fr/), [Diátaxis in five minutes](https://www.diataxis.fr/start-here/), [the Diátaxis map](https://www.diataxis.fr/map/)
- [Diátaxis, a new foundation for Canonical documentation](https://ubuntu.com/blog/diataxis-a-new-foundation-for-canonical-documentation)
- [Diátaxis as a framework for technical documentation (Software Sustainability Institute)](https://www.software.ac.uk/handbook/diataxis-systematic-framework-technical-documentation-authoring)
- [nix.dev: documentation framework](https://nix.dev/contributing/documentation/diataxis)
