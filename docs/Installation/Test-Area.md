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

Bash:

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

Bash:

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

Bash:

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

Bash:

```bash
cm --workspace /c/cm-test/cm-workspace record start --clone /c/cm-test/clones/<test-repository> --integration-branch <test-integration-branch> --name "<test-project>" --network <network>
```

The kit prints each value it wrote with where it came from, the lines it wrote for the manual, and last the command that fills the manual.

### CMDB-kit Workspace

Start it on the test area's CM database, with Windows sign-in as for the system. Its model is the kit's own, with the kit's sample records, so the test area's records are the kit's examples and none of the system's.

PowerShell:

```powershell
cmdb start C:\cm-test\cmdb-workspace --server <sql-server> --database <test-cm-database> --network <network>
```

Bash:

```bash
cmdb start /c/cm-test/cmdb-workspace --server <sql-server> --database <test-cm-database> --network <network>
```

The command prints `Started` and the folder, and each value it wrote. Then open `C:\cm-test\cmdb-workspace\settings.toml`, and add `authentication = "windows"` under `[database]`, the same line Alpha's workspace has. See [Workspaces](Workspaces.md).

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

Bash:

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

Bash:

```bash
cm --workspace /c/cm-test/cm-workspace record manual <kit-repository>/docs
```

The kit prints the count of pages and of blocks it filled, then what it left, and the folder it wrote. The filled copy is `C:\cm-test\cm-workspace\output\manual\Manual.md`.

## Test Project

Set up the test project as the system's, from the test workspace's filled copy, whose commands name the test area's folders and database. Follow [Server Project](../Configuration/Server-Project.md), [Pipelines](../Configuration/Pipelines.md) for the pull request build, [ATC](../Configuration/ATC.md) for the ATC pipeline, and [CM Database](../Configuration/CM-Database.md) from Warehouse Settings, each in that copy, with a terminal in the test workspace. The agent is the system's, so skip [Build Agent](../Configuration/Build-Agent.md). The test project's pipeline files name `C:\cm-test\kits\cm-wheels`, and its ATC pipeline's `atcWheels` variable names `C:\cm-test\kits\atc-wheels`.

## Examples

On the development computer, the test area was made under `C:\cm-test\walk-116\test` in place of `C:\cm-test`, beside the test area the system already had. Its project on the server was `Walk-116`, made on a process of its own inherited from Agile. Its repository, also `Walk-116`, had the branches `main` and `DevMaster`, and `DevMaster` was the integration branch. The test database was `CM_TEST`, which the system's test area uses too.

`cm record start` named where each value came from. The collection, the project, and the repository came from the clone's remote.

```text
Made C:\cm-test\walk-116\test\cm-workspace
Wrote settings.toml
  name: Walk-116, given
  network: alpha, given
  collection: <collection>, the clone's remote
  project: Walk-116, the clone's remote
  repository: Walk-116, the clone's remote
  integration_branch: DevMaster, given
```

`cmdb start` printed a line for each list type it filled, then `Kept 121 list types; left empty 129 types to fill`. The script with `--empty` had 4485 statements. `CM_TEST` had the tables already and lacked the descriptions of tables the later model added, so `tables check` listed a `lacks:` statement for each, and the load's dry run stopped.

```text
CM_TEST lacks 4 statements of the table plan; run cmdb tables check
```

`cmdb tables script` without `--empty` wrote those statements alone. `sqlcmd` ran them with Windows sign-in, as a DBA would, and exited 0. The check then printed `CM_TEST: ready`, and the load ran.

```text
record_edit_action: added 2, changed 0, links 0
capability capability taxonomy: not in the files
...
CM_TEST: added 2, changed 0, links 0
```

The fill of the test manual printed `Manual filled: 85 pages, 335 blocks with your values`. Its Kits page named `C:\cm-test\walk-116\test\kits\cm-wheels` in the blocks of cm-kit Wheel Folder. The test project was then set up from [Server Project](../Configuration/Server-Project.md) and [Pipelines](../Configuration/Pipelines.md), whose Examples sections show the runs. Its pull request build installed the kit from the test area's folder.

```text
Looking in links: c:\cm-test\walk-116\test\kits\cm-wheels
Successfully installed cffi-2.1.1 cm-kit-0.4.0 cryptography-50.0.2 pyOpenSSL-26.4.0 pycparser-3.12 python-tds-1.17.1
```

## Check

`C:\cm-test` has the folders `kits`, `clones`, `cm-workspace`, `cmdb-workspace`, `evidence`, and `dml`. `cmdb --workspace C:\cm-test\cmdb-workspace tables check` prints the test database's name and `ready`. In a build of the test project, the log of the step `Install the kit from the wheel folder` starts `Looking in links:` with the test area's folder, which pip prints in small letters, `c:\cm-test\kits\cm-wheels`.

## Untested

The load into a database the DBA group made empty has not run. The load ran into `CM_TEST`, which had the sample records already. The constitution names `CM_TEST` the test area's one database and allows no walk copy, and emptying it would delete the records other test runs read. The run that proves it is Test Database on an empty `<test-cm-database>`, with the load's last line read.

The ATC pipeline of Test Project has not been set up in a walk of this page. The walk followed Server Project, Pipelines, and CM Database from Warehouse Settings in the test workspace, and the test project's pull request build read `Looking in links: c:\cm-test\walk-116\test\kits\cm-wheels`. To prove the rest, follow the ATC Pipeline section of [ATC](../Configuration/ATC.md) in the test workspace's filled copy, and read the ATC pipeline's install step.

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
