# Test Area

Set up a test area beside Alpha's system, with folders of its own under `C:\cm-test`, a CM database of its own, and a project of its own on the server. A new wheel of a kit, or a new build of ATC, goes to the test project's builds first, and the system's builds take it once the test builds pass. See [Upgrades](../Maintenance/Upgrades.md). The configuration management lead does this once, after [ATC](../Configuration/ATC.md). The test project's builds run on the system's agent. Its pull request build and ATC pipeline rehearse the builds Bravo runs, so a new wheel is tried on Alpha before it goes to Bravo in a transfer. The whole page is done on Alpha.

## Before You Begin

- The test area's CM database on the SQL Server, `<test-cm-database>`, which the DBA group makes. On Alpha it is the Test database, where the kits' service account may not create tables, so a DBA runs the table scripts.
- A project of its own for the test area on the server, `<test-project>`, with a code repository, `<test-repository>`, which the collection's administrator makes.
- A terminal set up for the kits. See [Workspaces](Workspaces.md).

## Values

| Placeholder | Value |
| --- | --- |
| `<test-project>` | The test area's project on the server |
| `<test-repository>` | The test project's code repository |
| `<test-integration-branch>` | The branch the test project's pull requests complete into |
| `<test-cm-database>` | The test area's CM database |

## Folder Layout

| Folder | Contents | Placeholder |
| --- | --- | --- |
| `C:\cm-test\kits\cm-wheels` | The kit's wheel and the wheels it needs, which the test project's builds install from | `<test-wheel-folder>` |
| `C:\cm-test\kits\atc-wheels` | ATC's wheels and the additions' wheel, which the test project's builds install from | `<test-atc-wheel-folder>` |
| `C:\cm-test\clones` | The clone of the test project's code repository | |
| `C:\cm-test\cm-workspace` | cm-kit's test workspace | |
| `C:\cm-test\cmdb-workspace` | CMDB-kit's test workspace | |
| `C:\cm-test\evidence` | The evidence store of the test project's ATC build | |
| `C:\cm-test\dml` | The test area's definitive media library | |

## Test Folders

### Folders

PowerShell:

```powershell
New-Item -ItemType Directory -Force C:\cm-test\kits\cm-wheels, C:\cm-test\kits\atc-wheels, C:\cm-test\clones, C:\cm-test\evidence, C:\cm-test\dml
```

Git Bash:

```bash
mkdir -p /c/cm-test/kits/cm-wheels /c/cm-test/kits/atc-wheels /c/cm-test/clones /c/cm-test/evidence /c/cm-test/dml
```

PowerShell lists the folders. Bash prints no line.

### Wheels

Copy the system's wheels into the test area's wheel folders, so the test builds start from the system's kit and ATC.

PowerShell:

```powershell
Copy-Item <wheel-folder>\*.whl C:\cm-test\kits\cm-wheels
Copy-Item <atc-wheel-folder>\*.whl C:\cm-test\kits\atc-wheels
```

Git Bash:

```bash
cp <wheel-folder>/*.whl /c/cm-test/kits/cm-wheels/
cp <atc-wheel-folder>/*.whl /c/cm-test/kits/atc-wheels/
```

The commands print no line.

### Test Project's Clone

PowerShell:

```powershell
git clone <collection>/<test-project>/_git/<test-repository> C:\cm-test\clones\<test-repository>
```

Git Bash:

```bash
git clone <collection>/<test-project>/_git/<test-repository> /c/cm-test/clones/<test-repository>
```

Git prints `Cloning into` and the folder.

## Test Workspaces

### cm-kit Workspace

Start it from the test project's clone. Give the integration branch, since the kit otherwise takes the clone's default branch, which can be the release branch. Give the test area its own name, so its evidence and its warehouse facts stay apart from the system's.

PowerShell:

```powershell
cm --workspace C:\cm-test\cm-workspace record start --clone C:\cm-test\clones\<test-repository> --integration-branch <test-integration-branch> --name "<test-project>" --network <network>
```

Git Bash:

```bash
cm --workspace /c/cm-test/cm-workspace record start --clone /c/cm-test/clones/<test-repository> --integration-branch <test-integration-branch> --name "<test-project>" --network <network>
```

The kit prints each value it wrote with where it came from, the lines it wrote for the manual, and last the command that fills the manual.

Where the test workspace was started before with the same values, the kit prints the folder and `is already started; nothing changed`, and exits 0.

### CMDB-kit Workspace

Start it on the test area's CM database, with Windows sign-in as for the system. Its model is the kit's own, with the kit's sample records, so the test area's records are the kit's examples and none of the system's.

PowerShell:

```powershell
cmdb start C:\cm-test\cmdb-workspace --server <sql-server> --database <test-cm-database> --network <network>
```

Git Bash:

```bash
cmdb start /c/cm-test/cmdb-workspace --server <sql-server> --database <test-cm-database> --network <network>
```

The command prints `Started` and the folder, and each value it wrote. Where the folder was started before, it prints the folder and `is already started; the folder is left as it was`. Then open `C:\cm-test\cmdb-workspace\settings.toml`, and add `authentication = "windows"` under `[database]`, the same line Alpha's workspace has. Take out a `user` line there. See Windows Sign-In on [Accounts](Accounts.md).

### Settings File Lines

Open `C:\cm-test\cm-workspace\settings.toml`, find the `[manual]` section `cm record start` wrote, and add these lines there, replacing a line of the same name. They make the test workspace's filled manual name the test area's folders and database in place of the system's.

```toml
wheel-folder = "C:\\cm-test\\kits\\cm-wheels"
atc-wheel-folder = "C:\\cm-test\\kits\\atc-wheels"
cmdb-workspace-folder = "C:\\cm-test\\cmdb-workspace"
evidence-store = "C:\\cm-test\\evidence"
dml-folder = "C:\\cm-test\\dml"
sql-server = "<sql-server>"
cm-database = "<test-cm-database>"
```

## Test Database

Write the CM tables script for a DBA to run in `<test-cm-database>`, then load the sample records once the DBA has run it.

PowerShell:

```powershell
cmdb --workspace C:\cm-test\cmdb-workspace tables script --empty
cmdb --workspace C:\cm-test\cmdb-workspace tables check
cmdb --workspace C:\cm-test\cmdb-workspace records load
```

Git Bash:

```bash
cmdb --workspace /c/cm-test/cmdb-workspace tables script --empty
cmdb --workspace /c/cm-test/cmdb-workspace tables check
cmdb --workspace /c/cm-test/cmdb-workspace records load
```

The first prints `Wrote`, the path of `output/scripts/<test-cm-database>.sql` in the test workspace, and the count of its statements, and the DBA runs that file in `<test-cm-database>`. After that, the check prints the database's name and `ready`, and the load prints a line for each record type it added, then the database's name, `added`, and its counts.

Where the test database has the tables from an earlier setup, leave out `--empty`. The script then has the statements the database lacks alone, such as the description of a table the model added. The DBA runs it the same way, such as with `sqlcmd -S <sql-server> -E -d <test-cm-database> -b -i` and the script's path. Until then the check lists each statement as `lacks:` and exits 1, and the load refuses to start. A database with records that the kit's sample files lack keeps them. The load lists each one with `not in the files`.

## Test Manual

PowerShell:

```powershell
cm --workspace C:\cm-test\cm-workspace record manual <kit-repository>\docs
```

Git Bash:

```bash
cm --workspace /c/cm-test/cm-workspace record manual <kit-repository>/docs
```

The kit prints the count of pages and of blocks it filled, then what it left, and the folder it wrote. The filled copy is `C:\cm-test\cm-workspace\output\manual\Manual.md`.

## Test Project

Set up the test project as the system's, from the test workspace's filled copy, whose commands name the test area's folders and database. Follow [Server Project](../Configuration/Server-Project.md), [Pipelines](../Configuration/Pipelines.md) for the pull request build, [ATC](../Configuration/ATC.md) for the ATC pipeline, and [CM Database](../Configuration/CM-Database.md) from Warehouse Settings, each in that copy, with a terminal in the test workspace. The agent is the system's, so skip [Build Agent](../Configuration/Build-Agent.md). The test project's pipeline files name `C:\cm-test\kits\cm-wheels`, and its ATC pipeline's `atcWheels` variable names `C:\cm-test\kits\atc-wheels`.

## Examples

On the development computer, the test area under `C:\cm-test` was there already, from an earlier setup. Its test project was `Rehearsal-Features`, with the repository of the same name and the integration branch `DevMaster`. Its test CM database was `CM_TEST`. The page ran on it in order, in PowerShell and in Git Bash.

The folder commands listed the folders and made none, since each was there. The wheel copies printed no line. The clone stopped with `fatal: destination path 'C:\cm-test\clones\Rehearsal-Features' already exists and is not an empty directory.`

The test workspace had the name `Demo`. Started with the project's name in place of it, the kit left the settings file as it was and exited 2.

```text
settings.toml differs from the values given; nothing changed
workspace.name: the file has Demo, start was given Rehearsal-Features
```

Started with `--name "Demo"`, it printed `C:\cm-test\cm-workspace is already started; nothing changed`. `cmdb start` printed `C:\cm-test\cmdb-workspace is already started; the folder is left as it was`. Neither settings file changed. The `manual` section lacked `dml-folder` and `sql-server`, and they were added. CMDB-kit's `database` section got `authentication = "windows"`, and its `user` line was taken out.

The test model had descriptions of tables that the database lacked. `tables check` listed them as `lacks:` lines and exited 1, and the load stopped with `CM_TEST lacks 4 statements of the table plan; run cmdb tables check`. The script without `--empty` had those statements alone. `sqlcmd -S <sql-server> -E -d CM_TEST -b -i` and the script's path ran it and exited 0.

```text
Wrote C:\cm-test\cmdb-workspace\output\scripts\CM_TEST.sql: 4 statements
CM_TEST: ready
library_item: added 26, changed 2, links 7
release: added 7, changed 0, links 0
...
record_edit_action Attested: not in the files
record_edit_action Rejected: not in the files
CM_TEST: added 83, changed 5, links 21
```

The load in Git Bash afterward ended with `CM_TEST: no change`.

The page then ran from the start of Test Database, on a database with no CM tables. The `cm` schema's tables and the schema itself were dropped from `CM_TEST`. `tables check` then listed `lacks: CREATE SCHEMA [cm];` first. The script with `--empty` printed `Wrote`, the same path, and `4485 statements`. `sqlcmd` ran it and exited 0, with one warning.

```text
Warning! The maximum key length for a nonclustered index is 1700 bytes. The index 'ux_record_edit__identity' has maximum length of 2040 bytes. For some combination of large values, the insert/update operation will fail.
CM_TEST: ready
alias_kind: added 7, changed 0, links 0
platform_role: added 3, changed 0, links 0
assessment: added 1, changed 0, links 0
CM_TEST: added 3246, changed 0, links 122
```

`record manual` printed `Manual filled: 85 pages, 356 blocks with your values`, then `Values unused: none`, and `Folder: C:\cm-test\cm-workspace\output\manual`. The filled copy of Kits named `C:\cm-test\kits\cm-wheels` and not the system's folder.

In the test workspace, `cm project setup` read each row `present`. `cm pipeline policies` read two policies on `main` as `absent`, and `--write` added them. It also read the Chief Engineers reviewer policy as `different`, with `creatorVoteCounts true on the server, false in the settings file`, and left it as it was. `cm warehouse tables check` printed `CM_TEST: ready`.

The test project's ATC pipeline was there already. A build of it on `DevMaster`, queued after the wheel copies, installed from the test area's folders.

```text
Looking in links: c:\cm-test\kits\atc-wheels
Processing c:\cm-test\kits\atc-wheels\atc-6.13.0+local.2-py3-none-any.whl
Processing c:\cm-test\kits\atc-wheels\atc_additions-0.2.10-py3-none-any.whl
Successfully installed atc-6.13.0+local.2 atc-additions-0.2.10
...
Looking in links: c:\cm-test\kits\cm-wheels
Processing c:\cm-test\kits\cm-wheels\cm_kit-0.4.0-py3-none-any.whl
Successfully installed cm-kit-0.4.0
```

The build succeeded, and so did a build of the pull request pipeline queued beside it. Its step `Install the kit from the wheel folder` also showed `Looking in links: c:\cm-test\kits\cm-wheels`.

## Check

`C:\cm-test` has the folders `kits`, `clones`, `cm-workspace`, `cmdb-workspace`, `evidence`, and `dml`. `cmdb --workspace C:\cm-test\cmdb-workspace tables check` prints the test database's name and `ready`. In a build of the test project, the log of the step `Install the kit from the wheel folder` starts `Looking in links:` with the test area's folder, which pip prints in small letters, `c:\cm-test\kits\cm-wheels`.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `fatal: destination path` and a folder, then `already exists and is not an empty directory` | The test project's repository was cloned there before | Leave the clone as it is, and go on |
| `<clone-folder> is no clone with an origin`, from `record start` | The clone is not in `C:\cm-test\clones\<test-repository>` | Give the clone's folder after `--clone` |
| `settings.toml differs from the values given; nothing changed` | The test workspace was started before, with other values | Where the file's values are the test project's, go on. Otherwise correct each line it names |
| `Cannot reach <test-cm-database> on <sql-server>:<sql-port>` | The DBA group has not made the database, or the sign-in has no access to it | Ask the DBA group for the database and the access |
| `lacks`, a count, and `statements of the table plan; run cmdb tables check`, from the load | The database lacks tables or descriptions the model has | Write the script again, give it to the DBA, and load after the check prints `ready` |
| `cmdb tables check` names statements the database lacks | The DBA has not run the script yet | Give the DBA the script, and check again after it is run |
| The test workspace's filled copy names `C:\cm\kits\cm-wheels` | The test workspace's settings file lacks the `manual` lines | Add them, and fill the manual again. See Test Workspaces. |
| The step `Install the kit from the wheel folder` of a test build reads `c:\cm\kits\cm-wheels` | The build ran before the test project's pipeline files named the test area's folder | Run the pipeline again, and read the newest run |
