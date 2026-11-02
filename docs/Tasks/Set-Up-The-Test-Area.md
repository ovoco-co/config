# Set Up The Test Area

Set up a test area beside the system on the same computer, with folders of its own under `C:\cm-test`, a database of its own, and a project of its own on the server. The configuration management lead does this once, after [Set Up The System](Set-Up-The-System.md). A new wheel of the kit, or a new build of ATC, goes to the test project's builds first, as [Try A Change In The Test Area](Try-A-Change-In-The-Test-Area.md) gives. The system's builds take it after the test builds pass with it.

## Prerequisites

- The system set up, as [Set Up The System](Set-Up-The-System.md) gives, with the kits in `C:\cm\kits` and the wheel folders in `C:\cm\kits\cm-wheels` and `C:\cm\kits\atc-wheels`.
- A project of its own for the test area on the server, `<test-project>`, with a code repository, `<test-repository>`. The collection's administrator makes it, as for the system's project. It runs its builds on the same agent as the system's project.
- The password of `<sql-user>` in the variable `CMDB_PASSWORD` in your terminal, so CMDB-kit's commands can sign in to SQL Server. CMDB-kit's manual gives the commands that set it on its page Open A Terminal For The Kit.

## Values

| Placeholder | Value |
| --- | --- |
| `<test-project>` | The test area's project on the server |
| `<test-repository>` | The test project's code repository |
| `<test-integration-branch>` | The branch the test project's pull requests complete into |
| `<collection>` | The address of the collection, as for the system |
| `<sql-user>` | The SQL login CMDB-kit signs in with, as for the system |

## Folder Layout

The test area keeps its folders under `C:\cm-test`, apart from the system's under `C:\cm`. Its database is `CM_TEST`, on the same SQL Server as `CM`.

| Folder | Contents | Placeholder |
| --- | --- | --- |
| `C:\cm-test\kits\cm-wheels` | The kit's wheel and the wheels it needs, which the test project's builds install from | `<test-wheel-folder>` |
| `C:\cm-test\kits\atc-wheels` | ATC's wheels and the additions' wheel, which the test project's builds install from | `<test-atc-wheel-folder>` |
| `C:\cm-test\clones` | The clone of the test project's code repository | |
| `C:\cm-test\cm-workspace` | cm-kit's test workspace | |
| `C:\cm-test\cmdb-workspace` | CMDB-kit's test workspace | |
| `C:\cm-test\evidence` | The evidence store the test project's ATC build keeps its runs in | |
| `C:\cm-test\dml` | The test area's definitive media library | |

## Steps

### Make The Folders

PowerShell:

```powershell
New-Item -ItemType Directory -Force C:\cm-test\kits\cm-wheels, C:\cm-test\kits\atc-wheels, C:\cm-test\clones, C:\cm-test\evidence, C:\cm-test\dml
```

Bash:

```bash
mkdir -p /c/cm-test/kits/cm-wheels /c/cm-test/kits/atc-wheels /c/cm-test/clones /c/cm-test/evidence /c/cm-test/dml
```

PowerShell lists the folders. Bash prints no line.

### Copy The Wheels

Copy the system's wheels into the test area's wheel folders. The test project's builds then start from the same kit and the same ATC as the system's.

PowerShell:

```powershell
Copy-Item C:\cm\kits\cm-wheels\*.whl C:\cm-test\kits\cm-wheels
Copy-Item C:\cm\kits\atc-wheels\*.whl C:\cm-test\kits\atc-wheels
```

Bash:

```bash
cp /c/cm/kits/cm-wheels/*.whl /c/cm-test/kits/cm-wheels/
cp /c/cm/kits/atc-wheels/*.whl /c/cm-test/kits/atc-wheels/
```

The commands print no line.

### Make The Test Database

Create the database `CM_TEST`, as CMDB-kit's manual gives on its page Build The CM Tables, under Prerequisites.

PowerShell:

```powershell
sqlcmd -Q "CREATE DATABASE [CM_TEST]"
```

Bash:

```bash
sqlcmd -Q "CREATE DATABASE [CM_TEST]"
```

The command prints no line.

### Clone The Test Project's Repository

PowerShell:

```powershell
git clone <collection>/<test-project>/_git/<test-repository> C:\cm-test\clones\<test-repository>
```

Bash:

```bash
git clone <collection>/<test-project>/_git/<test-repository> /c/cm-test/clones/<test-repository>
```

Git prints `Cloning into` and the folder.

### Start cm-kit's Test Workspace

Start the workspace from the test project's clone. The kit reads the test project's collection, project, and repository from the clone. Give the integration branch, since the kit otherwise takes the clone's default branch, which can be the release branch.

PowerShell:

```powershell
cm --workspace C:\cm-test\cm-workspace record start --clone C:\cm-test\clones\<test-repository> --integration-branch <test-integration-branch>
```

Bash:

```bash
cm --workspace /c/cm-test/cm-workspace record start --clone /c/cm-test/clones/<test-repository> --integration-branch <test-integration-branch>
```

The kit prints each value it wrote with where it came from, the lines it wrote for the manual, and last the command that fills the manual. Where the test workspace was started before with the same values, it prints the folder, then `is already started; nothing changed`.

### Start CMDB-kit's Test Workspace

Start CMDB-kit's test workspace on `CM_TEST`, then build its tables and load its records. Its model folder is the kit's own model with the kit's sample records, so the test area's records are the kit's examples and none of the system's.

PowerShell:

```powershell
C:\cm\kits\cmdb-kit\.venv\Scripts\cmdb start C:\cm-test\cmdb-workspace --database CM_TEST --user <sql-user>
C:\cm\kits\cmdb-kit\.venv\Scripts\cmdb --workspace C:\cm-test\cmdb-workspace tables apply
C:\cm\kits\cmdb-kit\.venv\Scripts\cmdb --workspace C:\cm-test\cmdb-workspace records load
```

Bash:

```bash
/c/cm/kits/cmdb-kit/.venv/Scripts/cmdb start /c/cm-test/cmdb-workspace --database CM_TEST --user <sql-user>
/c/cm/kits/cmdb-kit/.venv/Scripts/cmdb --workspace /c/cm-test/cmdb-workspace tables apply
/c/cm/kits/cmdb-kit/.venv/Scripts/cmdb --workspace /c/cm-test/cmdb-workspace records load
```

The first command prints each value it wrote with where it came from. The second prints `CM_TEST: ran`, then the count of statements. The third prints a line for each record type it added, and last `CM_TEST: added`, then its counts. Where the test workspace was started before, the first prints `already started`, the second `CM_TEST: ran 0 statements`, and the third `CM_TEST: no change`.

### Name The Test Area In The Settings File

Open `C:\cm-test\cm-workspace\settings.toml` in a text editor, and find the `[manual]` section that `cm record start` wrote. Add these lines in that section, and where the section has a line of the same name, replace it. They make the test workspace's filled manual name the test area's folders and database in place of the system's.

```toml
[manual]
wheel-folder = "C:\\cm-test\\kits\\cm-wheels"
atc-wheel-folder = "C:\\cm-test\\kits\\atc-wheels"
cmdb-workspace-folder = "C:\\cm-test\\cmdb-workspace"
evidence-store = "C:\\cm-test\\evidence"
dml-folder = "C:\\cm-test\\dml"
cm-database = "CM_TEST"
```

Save the file.

### Fill The Test Workspace's Manual

PowerShell:

```powershell
cm --workspace C:\cm-test\cm-workspace record manual C:\cm\kits\cm-kit\docs
```

Bash:

```bash
cm --workspace /c/cm-test/cm-workspace record manual /c/cm/kits/cm-kit/docs
```

It prints the count of pages and of blocks it filled, then what it left, and the folder it wrote. The filled copy is `C:\cm-test\cm-workspace\output\manual\Manual.md`.

### Go On In The Test Area's Filled Copy

Set up the test project as you set up the system's, with the pages in the test workspace's filled copy. Their commands name the test area's folders and database. Follow [Set Up The Project On The Server](Set-Up-The-Project-On-The-Server.md), [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md), [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md), and [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) there. The agent is the system's, so skip [Set Up A Build Agent](Set-Up-A-Build-Agent.md).

## Check

`C:\cm-test` has the folders `kits`, `clones`, `cm-workspace`, `cmdb-workspace`, and `evidence`. `C:\cm\kits\cmdb-kit\.venv\Scripts\cmdb --workspace C:\cm-test\cmdb-workspace tables check` prints `CM_TEST: ready`. The test project's pipeline files install the kit from `C:\cm-test\kits\cm-wheels`, and its ATC pipeline's `atcWheels` variable names `C:\cm-test\kits\atc-wheels`. In a build of the test project run after its pipeline files changed, the log of the step `Install the kit from the wheel folder` starts `Looking in links:` with the test area's folder, which pip prints in small letters, `c:\cm-test\kits\cm-wheels`.

## Untested

The page as a whole has not been followed in a new account. The test area on the development computer was made step by step, with the commands of the pages this page names, before the page was written, and a reader checked each step's result against it. A reader who follows the page on a new account proves it, with the lines the Check gives.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `fatal: destination path` and a folder, then `already exists and is not an empty directory` | The test project's repository was cloned there before | Leave the clone as it is, and go on to the next step |
| `Database 'CM_TEST' already exists` | The database was made before | Go on to the next step |
| `<clone-folder> is no clone with an origin`, from `record start` | The clone is not in `C:\cm-test\clones\<test-repository>` | Give the clone's folder after `--clone` |
| `settings.toml differs from the values given; nothing changed`, then a line for each value, from `record start` | The test workspace was started before, with other values | Where the file's values are the test project's, leave it as it is and go on. Otherwise correct each line it names in `C:\cm-test\cm-workspace\settings.toml` |
| `already started`, from `cmdb start` | CMDB-kit's test workspace was started before | Go on to the next command |
| `Login failed`, from `sqlcmd` | SQL Server does not take your Windows sign-in | Add `-U <sql-user>` to the command. `sqlcmd` asks for the password |
| The test workspace's filled copy names `C:\cm\kits\cm-wheels` or `C:\cm\kits\atc-wheels` | The settings file of the test workspace lacks the `manual` lines | Add the lines as Name The Test Area In The Settings File gives, and fill the manual again |
| The step `Install the kit from the wheel folder` of a test build reads `c:\cm\kits\cm-wheels` | The build ran before the test project's pipeline files named the test area's folder | Run the pipeline again, and read the newest run |
