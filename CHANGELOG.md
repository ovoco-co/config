# Changelog

Changes that the people running the kit would notice, newest first. Changes inside the code
that leave the kit's behavior as it was are in the commit history, not here.

## Unreleased

### Phase 8, step 8.3: a capture of the server's reporting answers
- `tools/capture_reporting.py` asks a server for the first page of the reporting work item
  revisions and links, as the loader would, and writes it with every person, the server's
  address, the project and every field's text replaced, ids, states, types and dates kept.
  A capture from the team's server is what 8.3 waits on; this makes one safe to hand over.

### Phase 11, step 11.5: run the kit on Kubernetes; Phase 11 done
- `docs/manual/how-to/run-on-kubernetes.md`: the secrets, the settings, the image, the chart,
  a job run by hand, a new version, and the build agents.

### Phase 11, step 11.4: the build agents
- The chart's `agents` values add a KEDA ScaledJob of build agents, one per build waiting in
  the pool, off unless enabled.

### Phase 11, step 11.3: the chart tested on kind
- CI installs the chart into a kind cluster with SQL Server and the fake Azure DevOps, lets
  its database update run, and runs a scheduled load by hand.
- `cm cmdb start` in a workspace whose `cmdb` section is stated but that has no model yet,
  such as a job's, copies the kit's model, where it refused naming the missing folder.

### Phase 11, step 11.2: the Helm chart
- `deploy/helm/cm-kit/`: the kit's scheduled jobs as CronJobs and the database update as a
  pre-install and pre-upgrade hook, each keeping the safety rules, which CI checks.

### Phase 11, step 11.1: the image
- `deploy/container/Dockerfile`: the kit's wheels on Python 3.13 slim, run as user 1000, its
  entry point `cm`. CI builds it and checks it prints the version and isn't root.

### Phase 6, step 6.6: the README and the manual's index; Phase 6 done
- `README.md` and `docs/manual/index.md`. Each package has a `README.md` of its own, named in
  its `pyproject.toml`, so its wheel carries a description that links to the manual.

### Phase 6, step 6.5: the explanation pages
- `docs/manual/explanation/`: what the kit is for, the system of record, how a commit is tied
  to an approved change, the CMDB's lifecycle, and how the kit is built.

### Phase 6, step 6.4g: start the CMDB and cut over
- The CMDB signs in to the workspace's CM database, from its `[database]` section, where it
  had its own server and database lines, which `cm cmdb start` wrote as `localhost` and `CM`.
  A `cmdb` section line still takes the place of its namesake; none is required.
- `docs/manual/how-to/start-the-cmdb.md`, run in CI.

### Phase 6, step 6.4f: move records between networks
- `docs/manual/how-to/move-records-between-networks.md`: request, approve, receive and list a
  transfer of a release audit's evidence; run in CI.

### Phase 6, step 6.4e: run the gate in a pipeline
- `docs/manual/how-to/run-the-gate.md`: the gate on a commit it passes and one it stops, and
  the pipelines that run it; run in CI.

### Phase 6, step 6.4d: load the records on a schedule
- `docs/manual/how-to/load-on-a-schedule.md`: the loads by hand, then each night in a pipeline
  that signs in with its own token; its commands run in CI.

### Phase 6, step 6.4c: upgrade the kit
- `docs/manual/how-to/upgrade-the-kit.md`: install the wheels, pin the workspace, migrate the
  CM database; run in CI.
- The commands' help no longer names the record store, removed in Phase 9: `cm workspace
  upgrade` pins the workspace to this kit, `cm record start` writes the settings file, and
  `release`, `status` and the gate read the CM database.

### Phase 6, step 6.4b: accept a commit the audit flags
- `docs/manual/how-to/accept-a-commit.md`: audit, propose an acceptance, approve it, audit
  again; run in CI. A manual page states a command's meant exit code with `# exits <code>`.

### Phase 6, step 6.4a: add a team's repository
- `cm settings repository <name> --integration-branch <branch> [--project <project>]` adds a
  repository's section to the app's settings file, refusing one it lists already.
- `cm record start` in a started folder names that command, where it said giving a new
  repository would add it, which start never did.
- `docs/manual/how-to/add-a-repository.md`, run in CI.

### Phase 6, step 6.3c: the release-audit tutorial
- `docs/manual/tutorials/first-release-audit.md`: load a repository's history and audit a
  release, run in CI against SQL Server and the fake Azure DevOps server's small history.

### Phase 6, step 6.2b: the manual's shown output checked
- The output a tutorial shows after a check is held, line by line, to what its command printed,
  in the integration test. The fake Azure DevOps server gains a small history (commits, pull
  requests, a tag and work items) for the release-audit tutorial to come.

### Phase 6, step 6.3b: the second tutorial
- `docs/manual/tutorials/first-decision.md`: record the control day, try it first with
  `--dry-run`, and read back the policy in effect; run in CI against SQL Server.

### Phase 6, step 6.3a: the first tutorial
- `docs/manual/tutorials/first-workspace.md`: a workspace, its CM database, and the kit's
  tables, each command run in CI against SQL Server and a fake Azure DevOps server.
- `cm record start` with no repository says to name one, where it named a settings file that
  didn't exist; in a started folder it says the folder is started. Its next steps begin with
  `cm database settings`, which writes the database section, where they said to edit
  `settings.toml` by hand.

### Phase 6, step 6.2: the manual's commands run, and its links checked
- `tools/manual.py` checks the manual's command blocks (each bash block with a PowerShell twin
  saying the same) and every link between the docs' pages; an integration test runs each
  tutorial's and how-to guide's commands against SQL Server.

### Phase 6, step 6.1: the generated reference, under the manual
- The reference pages moved from `docs/reference/` to `docs/manual/reference/`, the JSON
  Schemas with them: a settings file's `#:schema` line, where one is written, names the new
  path.
- `docs/manual/reference/tables.md` lists every table of the CM database, generated from the
  migrations and the CMDB's table plan and checked by the gate.

### Phase 10, step 10.6: the CMDB's import cycles untangled
- kit-core's layer check takes a package's orchestration modules as units of their own; the
  CMDB's allowed import pairs are gone. Attestation is `cmdbkit.workbooks.attestation` and the
  write plan's reads `cmdbkit.sets.store`. The commands are unchanged.

### Phase 10, step 10.5: the CMDB's reads for the other modules behind a protocol
- `cmdbkit.access` is the `Access` protocol and `SqlServerAccess`; cm-kit and the platform read
  the CMDB's tables through it. The commands are unchanged.

### Phase 10, step 10.4b: the CMDB's reads behind a protocol
- A write's plan reads the database through `records/store.py`'s `Reads`, with an in-memory
  fake for unit tests. The commands are unchanged.

### Phase 10, step 10.4a: the CMDB's unit of work
- `cm cmdb records load` and `add`, `sets amend` and `rebuild` write through one unit of work,
  which stamps the database's last write in the same transaction. The writes are unchanged.

### Phase 10, steps 10.2 and 10.3: the CMDB module in the kit's shape
- Each `cm cmdb` noun is a subpackage with `handlers.py`; its orchestration is `run.py`. The
  parser is `cmdbkit/arguments.py`, and the `cm.modules` entry point names it, so an editable
  install is refreshed with `pip install -e packages/cmdb`. The commands are as they were.

### Phase 10, step 10.1: the layer check covers the CMDB module
- The gate checks the CMDB module's layers as it does cm-kit's (`tools/check_layers.py`);
  the imports it has yet to untangle are listed, and a new one fails the gate.

### Phase 8, step 8.4: sign in with Entra ID or the pipeline's token
- `work_tracking.auth = "entra"` signs in with a Microsoft Entra ID token from the Azure CLI
  (`az login`, or a service principal or managed identity); `"pipeline"` uses the run's
  `System.AccessToken`; `"pat"`, the default, a personal access token as before.

### Phase 8, step 8.2: every page of the lists Azure DevOps pages by token
- The branch policies, a tag's builds, the projects and the pipelines are read to their last
  page; a project with more than one page of any of them was read short before.

### Phase 8, step 8.1: the kit waits when Azure DevOps asks it to
- Every call to Azure DevOps waits out a `Retry-After`, backs off when the server answers 429
  or 503 without one, and gives up after 6 tries or 5 minutes, naming the waits.
- A command the server slowed ends by saying so, such as "The server slowed the kit: 3 waits,
  2.5 min in all", on the error stream.

### Phase 7, step 7.5c: work items and the settings check by collection; Phase 7 done
- `cm record load work-items` reads a project from its repositories' collection and keeps
  its items under that collection; the reports read every collection's.
- `cm settings check`, and the reading of each repository's `cm-repository.toml`, go to
  each repository's own collection with its own token.

### Phase 7, step 7.5b: the tag and file loads read each repository's own server
- `cm record load tags` and `cm record load files` read a repository in another collection
  with that collection's token.

### Phase 7, step 7.5b: the code load reads each repository from its own collection
- `cm record load code` reads a repository named in another collection with that
  collection's token, and keeps its commits and pull requests under that collection; the
  reports read every collection's.

### Phase 7, step 7.5a: a repository's own collection, in its settings
- A `[repositories.<name>]` entry may name `collection` and `token_variable` for a repository
  in another Azure DevOps collection; the loaders use them from step 7.5b on.

### Phase 7, step 7.4: the database section
- The CM database is named once, in `[database]`: `server`, `port`, `authentication`, `user`,
  `password_variable` (default `CM_DATABASE_PASSWORD`) and `cm_database`; its `certificate`
  goes in `cm-local.toml`'s `[database]`. `[warehouse]` keeps `database`, `schema` and the
  rebuild login.
- `cm database settings` writes the section (it was `cm warehouse settings`).

### Phase 7, step 7.2b: which file a line belongs in, from the table
- The reference page and the editor's schemas place `branching.*` and `atc.requirements` in
  `cm-repository.toml` and `warehouse.certificate` in `cm-local.toml`, as the kit reads them;
  a line in the wrong file is still named with the file it belongs in.

### Phase 7, step 7.3: one settings layout
- `cm record start` writes the split layout: `settings.toml` with an entry for each
  repository under `[repositories]` and the settings repository named, and `cm-local.toml`
  with the clones it was given. A one-file `settings.toml` is no longer read.
- Every command reads each repository's `cm-repository.toml` from the server, or from its
  clone where the server can't be reached; a repository with none uses its entry's lines.

### Phase 7, step 7.2a: every fault in a settings file at once
- A settings file with several unknown lines, unknown sections or values of the wrong kind is
  refused once, naming each of them, rather than one per run.

### Phase 7, step 7.1: every settings line declared once
- `docs/reference/settings.md` lists every line of `settings.toml`, `cm-repository.toml` and
  `cm-local.toml`, with its type, default, whether a project may set it, and its meaning.
- JSON Schemas for the three files, in `docs/reference/schemas/`, let an editor such as VS
  Code with Even Better TOML complete and check them.

### Phase 9, step 6e: row counts in cm database status; Phase 9 done
- `cm database status --counts` lists each table of the records and facts with its rows for
  the workspace, as `cm record status` did for record.db.

### Phase 9, step 6d-ii: record.db is gone
- Removed: `record.db`, `cm record create`, `cm record status`, `cm record join` and
  `cm record export`, and the workspace lock. A workspace holds settings, output and its pin.
- `cm record start` writes the settings and the pin; its next steps begin with
  `cm database upgrade`. `cm workspace upgrade` pins the kit.
- New: `cm record accounts --out <folder>` writes `account.csv` and `group_member.csv` from
  the people facts, the files `cm cmdb exchange people` reads.

### Phase 9, step 6d-i: the record types and the project scope leave the store
- `cmkit.store.types` is `cmkit.database.types`, and the `--project` scope is `cmkit.scope`;
  nothing a command does changes.

### Phase 9, step 6c: functions stop asking for the workspace folder they didn't use
- Sixty functions lose a folder argument they kept only to find record.db; no command's
  behaviour changes.

### Phase 9, step 6b: no command but the store's own opens record.db
- Only `cm record create`, `join` and `export` open record.db now; every report, check and
  load works from the CM database alone.

### Phase 9, step 6a: reports stop opening record.db for their load times
- A report's "as of" time comes from the CM database's load runs alone; twenty modules no
  longer open record.db at all.

### Phase 9, step 5: done, with set-based SQL deferred
- Design call recorded: the warehouse's rules stay in Python, reading and writing the CM
  database, until a measured load outgrows its window; step 6 comes next.

### Phase 9, step 5a: the warehouse reads the CM database, not an export
- `cm warehouse facts` reads its records straight from the CM database; `--from` and the
  export folder it named are gone. Every type is read, so an empty one empties its fact
  table rather than leaving it as it was, and the expected installs come from the CMDB.

### Phase 9, step 4j: the excerpt lives in the CM database; every fact has moved
- `cm excerpt map` keeps the component map in the CM database's facts schema, with its run,
  and each component list produced is recorded there; the excerpt and its check read them
  there. No command reads or writes a fact in record.db now.

### Phase 9, step 4i: installs and documents live in the CM database
- `cm install report`, the document review and submission loads, and the delivery bundle keep
  their records in the CM database's facts schema, with their runs; the install list and
  comparison, the document list, deliveries, status evidence and `cm record find` read them
  there.

### Phase 9, step 4h: the release's records live in the CM database
- `cm release` keeps its media, scans, bill of materials, design readings and findings, and
  audits in the CM database's facts schema; shipping, the SVD, the release audit and
  `cm record find` read them there.

### Phase 9, step 4g: ATC's records live in the CM database
- `cm atc collect` keeps each run and its evidence in the CM database's facts schema, with
  its run; `cm atc runs`, the pipeline audit, shipping, the traceability matrix, the trace
  reports, the parents report, requirement changes and `cm record find` read them there.

### Phase 9, step 4f, amended: `--project` narrows the moved facts again
- Under `--project`, change requests, gate runs and gate step readings show the project's
  repositories alone again, as they did before they moved. The facts are read in the order
  they were kept, and a load adds them in one batch.

### Phase 9, step 4f: gate records live in the CM database
- `cm pipeline gate` and `cm pipeline release-check` keep their runs, with the path of each
  run's evidence file, in the CM database's facts schema; `cm pipeline policies` keeps each
  repository's gate step reading there, which the release audit and shipping read.

### Phase 9, step 4e: change requests live in the CM database
- `cm intake convert` keeps the change requests in the CM database's facts schema, with its
  run; `cm intake create` records each Feature it makes there at once, so a later failure
  can't lose the link to a Feature already on the server. The intake list, release contents,
  the status reports and the matrix read them there.

### Phase 9, step 4d: objectives and people live in the CM database
- `cm record load objectives` and `cm record load people` keep their rows in the CM
  database's facts schema, for the workspace, with their runs; `cm record export` writes them
  from there. `cm database upgrade` adds migration 10, the tables of the facts still to move.

### Phase 9, step 4c: tag facts live in the CM database
- `cm record load tags` keeps each release tag, the commits it reaches, and the release that
  first delivered each work item in the CM database's facts schema, for the collection and
  the workspace's repositories, with its run. Within a workspace a tag name is still one tag;
  in the CM database two repositories may tag the same name.
- Every reader of tags, the release history, audits, baselines, the SVD and SBOM, bundles,
  measures and traces, reads them there; `cm record export` writes their files from them.

### Phase 9, step 4b: code facts live in the CM database
- `cm record load code` and `cm record load files` keep commits, pull requests with their
  work items, votes and commits, changed files and their line counts, closed commits and the
  managed repositories in the CM database's facts schema, for the settings' collection, with
  each load's run beside them. A build's own loads keep them in memory for its run.
- Every report and check reads them there: the change listing and show, the gate, the
  pipeline and release audits, governance's closes and settling, the excerpt's components,
  the status reports and ATC's evidence. `--project` shows them for the project's
  repositories; `cm record export` writes their files from them.
- On a new workspace, `cm change list` first asks for the CM database's setting.

### Phase 9, step 4a-ii: work item facts live in the CM database
- `cm record load work-items` keeps the work item facts (revisions, changes of state, the
  named fields, the state categories, the iterations) in the CM database's facts schema, for
  the settings' collection, with the record of the load beside them. A workspace needs the CM
  database's settings and `cm database upgrade` to load. A build's own load keeps them in
  memory for its run.
- Every report and check that reads work items reads them there: the change listing and
  approvals, the release audit and baseline, the SVD, service requests, the status reports,
  the intake list. `--project` shows them for the project. `cm record export` writes the work
  item files from them, so the warehouse reads the same files.

### Phase 9, step 4a-i: the facts schema and the work item facts' tables
- `cm database upgrade` adds migration 7: a `facts` schema beside `records`, with the work
  item facts and the record of each load. Nothing uses them yet.

### Phase 9, step 3f: release values read from the CMDB; step 3 done
- The SVD and `cm release sbom --check` read a release's values from the CMDB.
  `cm release values`, which loaded `release-values.csv`, is removed.
- cm-kit keeps no copy of the CMDB's records: every load of one of its sheets is gone.

### Phase 9, step 3e: expected installs read from the CMDB
- `cm install compare` reads what each site system should run from the CMDB.
  `cm install expect`, which loaded `install-expected.csv`, is removed.

### Phase 9, step 3d: the CDRL list read from the CMDB
- `cm document submissions` and the deliverable's evidence read the contract's CDRLs from the
  CMDB. `cm document cdrls`, which loaded `cdrls.csv`, is removed.

### Phase 9, step 3c: document revisions from the CMDB, their checksums in SQL Server
- `cm document register` takes no file: it registers the CMDB's approved revisions, taking
  each file's checksum once, and keeps the checksums in the CM database (migration 6). A
  revision whose file isn't there is reported and left unregistered.
- `cm document list`, `verify`, `deliveries`, the deliverable's evidence report,
  `cm governance approvals` and `cm record find` read the revisions from the CMDB with their
  checksums.

### Phase 9, step 3b: services read from the CMDB
- `cm service list`, `support`, `impact` and `requests` read the shared services from the
  CMDB. `cm service register`, which loaded `services.csv`, is removed.

### Phase 9, step 3a: the CMDB's records are read, not copied; interfaces first
- cm-kit reads the CMDB's sheets straight from the CM database, made by the CMDB from its
  records, instead of loading files `cm cmdb exchange write` wrote. cm-kit now installs
  cmdb-kit with it; the `cmdb` extra is gone.
- `cm excerpt components` and `mark` read the interfaces from the CMDB. `cm excerpt
  interfaces`, which loaded `interfaces.csv`, is removed.

### Phase 9, step 2d: excerpt marks live in the CM database
- `cm excerpt mark` and `--clear` keep marks in the CM database, for the Azure DevOps
  collection, the change and the component; the change's component list reads them there.
  `cm database upgrade` adds migration 5.
- `record.db` now holds no decision of any kind.

### Phase 9, step 2c-ii: transfers and receipts live in the CM database
- `cm transfer request`, `approve`, `receive`, `receipt`, `list` and `show` keep their records
  in the CM database, and `cm record find` and `cm governance approvals` read them there.
  Transfers are numbered per network across the CM database, not per workspace.

### Phase 9, step 2c-i: the transfer records' tables
- `cm database upgrade` adds migration 4: transfers, their items, receipts and their files,
  in the records schema. Nothing uses them yet.

### Phase 9, step 2b-iii: problem declarations live in the CM database
- `cm release problems` records the declaration, and the problems it lists, in the CM
  database, kept for the tag's repository; declaring again marks the earlier one withdrawn
  there. The release's status and its SVD read them there.

### Phase 9, step 2b-ii: release decisions live in the CM database
- `cm release promote`, a scan exception and `cm governance confirm` record the decision in
  the CM database. The release's status, the baseline check, `cm governance approvals` and
  `cm governance decisions` read it there. A build reads the baseline confirmations from
  `cm-decisions.json`, read-only.
- A release's decisions and findings are kept for the tag's repository: the one the store's
  tag names, else the one the settings name. Before, findings were kept for the settings'
  repository even when the tag was another repository's.

### Phase 9, step 2b-i: the release records' tables
- `cm database upgrade` adds migration 3: the release decisions, problem declarations and
  declared problems tables in the records schema, each keyed by repository and tag. Nothing
  uses them yet.

### Phase 9, step 2a-vii: commit flags live in the CM database
- When a commit was first flagged and when it settled are kept in the CM database. `cm change
  list`, the release audit and approving an acceptance note them there, and the release's
  measures read them there. A build notes them for its own run only.
- `record.db` now holds no governance record.

### Phase 9, step 2a-vi: findings live in the CM database
- Recording a finding's owner and due day, accepting it, and withdrawing its acceptance keep
  the record in the CM database, under the repository the settings name. The release's
  findings report, `cm governance approvals` and `cm governance decisions` read it there. A
  build reads the findings from `cm-decisions.json`, read-only.
- The CM database's finding table is keyed by repository, tag and finding. Before, it was keyed
  by tag and commit alone, so two repositories' releases with the same tag would have shared
  their findings, and a design finding's id could be longer than the column.

### Phase 9, step 2a-v: closed releases live in the CM database
- `cm governance close` and its withdrawal record the close in the CM database. The policy
  line, the gate's check of the newest close, the code load's closed commits, the tag load's
  moved-tag check and `cm governance decisions` read it there. A build reads the closes from
  `cm-decisions.json`, read-only.
- The tag load compares closes only for the repositories it loaded. Before, it compared every
  close in the store, so another repository's release with the same tag name could be reported
  as moved.

### Phase 9, step 2a-iv: control days live in the CM database
- `cm governance control` records the control day in the CM database, and the change listing,
  the release audit, the policy line and `cm governance decisions` read it there. A build reads
  it from `cm-decisions.json`, read-only, and no longer copies it into its `record.db`.

### Phase 9, step 2a-iii: acceptances live in the CM database
- Acceptances, and the commits each covers, are kept in the CM database. They're no longer in
  `record.db`. Proposing, deciding, rescheduling and withdrawing one, and every report and gate
  that reads them, go to the CM database. So these commands need the CM database's settings
  (the `warehouse` section's server and `cmdb.database`), and `cm database upgrade` run once.
- A build's gate reads acceptances straight from `cm-decisions.json`, read-only. It no longer
  copies them into the build's `record.db`.
- `cm governance settle --withdraw` takes an acceptance's identifier, such as `A-3`.
  Withdrawing a bare commit, which only an earlier kit's records had, is gone, as are
  `cm governance settled`'s list of "commits cm-kit 0.1.0 accepted" and the policy line's
  count of them.

### Phase 9, step 2a-i: governance's tables in the CM database
- `cm database upgrade` adds migration 2: governance's tables (acceptance, commit_acceptance,
  control_change, closed_release, finding, commit_flag) in the `records` schema. The decisions
  are temporal tables, so the CM database keeps every earlier version of a decision in
  `records_history`. The commands still use `record.db` until their repositories move over.

### Phase 9, step 1: the frame of the system of record
- New: `cm database status` prints the migration the kit's records schema is at in the CM
  database, and any waiting. `cm database upgrade` runs the waiting ones in one transaction,
  or lists them with `--dry-run`. The records schema, `records`, sits beside the CMDB's `cm`
  and the warehouse's `wh`. It's reached by the settings that already name the CM database:
  the `warehouse` section's server and sign-in, and `cmdb.database` or `warehouse.cm_database`.
  It holds no tables yet. They arrive as each module moves off `record.db`.
- A CM database whose records schema is at a later migration than this kit knows is refused,
  naming both numbers.

### Restructure, phase 4b: the src layout
- Each package's code is under `packages/<name>/src/`, so the tests run against the installed
  packages.
- The CMDB's UAF model ships inside the `cmdb-kit` package, as package data in
  `cmdbkit/data/schema/uaf`. It used to be installed into the environment's `share/` folder and
  found by searching three places. `cm cmdb start` and `cm cmdb model upgrade` now find it in
  the package.
- CI builds every package's wheel, installs the wheels in a clean environment, and runs the
  tests against them.

### Restructure, phase 4: the repository's layout
- The four packages live under `packages/` (`core`, `cm`, `cmdb`, `platform`), each with its
  own `pyproject.toml`. Install them all for development with
  `python -m pip install -r requirements-dev.txt`. The root `pyproject.toml` is no longer the
  cm-kit package, so `pip install .` at the root no longer works.
- The model pages for cm-kit and the CMDB are in `docs/model/`, and the CMDB's draft schema
  workbook is in `docs/model/cmdb/drafts/`.
- `uv.lock` is removed. Run `uv lock` to make a new one.

### Restructure, phase 5: the review's defects (part 10, the last)
- The CMDB's backup guard reads each backup's time with the UTC offset in force when the backup
  ran, not today's. Across a daylight-saving change it used to be up to an hour off, which
  could let a write pass as backed up. A backup written to the `NUL` device keeps nothing, so
  it no longer counts. A copy-only backup on disk still counts.
- `cm workspace upgrade` runs every migration in one transaction. If one fails, the store keeps
  the format it had, and the pin goes back to the kit that reads it. Before, the migrations
  that had run stayed, and the old kit could no longer read the store.
- A workspace that is a clone of a product repository is refused in the split layout too. The
  check used to read no repositories from an app's settings file, and let any clone pass.
- In the split layout, a clone in `cm-local.toml` is matched to its repository in any capitals,
  as `cm settings check` already matched it. `work_tracking.token_variable` must be a variable
  name, and is read without spaces at either end.

### Restructure, phase 5: the review's defects (part 9)
- `cm settings check` refuses `atc.minimum_gates` written as text, not as a list. Such a line
  used to be read one character per gate and give false "Fewer gates" faults. A project
  table's `atc.minimum_gates` now applies to that project's repositories. It used to be
  accepted and then ignored.
- A project table entry that isn't a table, such as `projects.Alpha = "x"` or
  `projects.Alpha.intake = "x"`, is a settings fault naming the line. It used to end in a
  traceback.
- A repository's project written with a space at either end now finds its project table.
  `cm settings show` already did, so it listed lines the commands didn't read.
- `cm settings check` no longer stops with a traceback on a `cm-repository.toml` whose
  `repository` is a line, not a section. It reports the file instead.

### Restructure, phase 5: the review's defects (part 8)
- The warehouse's `dim_iteration` and `dim_area_path` keep each workspace's rows apart, by
  network and workspace, as the fact tables already do. Two workspaces that load one
  warehouse with a project of the same name used to retire each other's area paths and
  iterations on every load, so which rows were current depended on who loaded last. Each
  table gains `network` and `workspace` columns, and its one current row is per source and
  Name.

### Restructure, phase 5: the review's defects (part 7)
- `cm warehouse facts` removes a fact row the export no longer has, such as a site system taken
  off the expected-releases sheet, a fixed design finding, or a deleted tag. Such rows used to
  stay forever and be counted in the metrics. Only rows of the export's own network and
  workspace are removed. A fact table the export doesn't have at all is left as it was. Each
  fact's line counts the rows removed, and `--dry-run` lists them.

### Restructure, phase 5: the review's defects (part 6)
- A SQL login (`authentication = "sql"`) to the warehouse, a design database or the CM database
  is refused when its section has no `certificate` line. Without a certificate the kit asked
  for no encryption, so the password crossed the network in the clear, with no warning. Name
  the certificate of the authority that signed the server's certificate. To accept an
  unencrypted connection, such as for a test server, write `certificate = "none"`. A Windows
  sign-in sends no password and still needs no certificate.

### Restructure, phase 5: the review's defects (part 5)
- `cm cmdb sets amend` and `cm cmdb records load` treat a record renamed in the data files as a
  rename. That's a record whose Name differs only in capitals, or whose identity is the same
  under a new Name. The held row keeps its id and takes the new Name, so the records that refer
  to it still do. Such an amend used to add a second row, collide with the old one on the Name
  or identity index, and roll back. The dry run reported it as fine. The amend now lists each
  rename as `<table> <old>: renamed <new>`.

### Restructure, phase 5: the review's defects (part 4)
- `cm cmdb sets amend` can remove records that share an identity of optional references, such
  as two Actual Resource Relationships of one kind. Before a delete, it used to set every
  optional reference of the removed rows to NULL, which made them alike and broke the identity
  index. Now it clears only the references the delete order needs cleared: those to the row's
  own table, or to a table deleted earlier.

### Restructure, phase 5: the review's defects (part 3)
- `cm warehouse facts` matches a fact to the row the warehouse holds as SQL Server's unique
  index does: without regard to capitals or to spaces at the end. If a sheet changes a site
  from `Site A` to `SITE A`, the load now updates the held row to the new spelling. It used to
  insert a second row, break the unique index, and fail on every run.
- A backup that fails partway, for example on a full disk, no longer leaves a half-made folder
  in `backups/`. The newest backup folder is always a whole backup.

### Restructure, phase 5: the review's defects (part 2)
- `cm settings check` reads the settings repository's files from the same branch as every other
  command: the `settings.branch` line, else the settings repository's integration branch,
  else main. It used to fall back to main alone, and reported every repository as different.
- A known difference's `ends` must be written as YYYY-MM-DD, and it's compared as a date. A
  value such as `20261201` used to pass, then compare as text and stay in effect until the end
  of the year.
- `output.folder` must be under the workspace folder on every system. `/x`, `D:x` and `\x`
  were accepted on Windows and landed outside it. `cm settings check` checks the line too.

### Restructure, phase 5: the review's defects (part 1)
- `cm warehouse facts` no longer fails on every run once an Azure DevOps area path has changed
  only in capitals, such as `Proj\team` to `Proj\Team`. The area path dimension keeps one
  row under the latest spelling. Any dimension given two records with one natural key keeps
  the last.
- `cm warehouse facts` no longer reports story points as changed on every run when the
  warehouse stored them rounded to two places. A number now matches the decimal SQL Server
  stored for it.
- `cm cmdb tables apply` no longer drops a table that a release removed and a later model
  added back. Before the cutover it used to drop that table even with rows in it.
- Versions sort in PEP 440's order everywhere the kit compares them: the workspace pin, the
  upgrade, and the wheel cleanup. For example, `rc10` now comes after `rc2`, and `post10`
  after `post2`.
- The rules `cm cmdb start` writes for an assistant ship as `assistant-rules.md`. As
  `agents.md`, coding assistants took them as rules for anyone editing the kit itself.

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
