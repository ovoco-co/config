# Set Up The System

Set up the configuration management system on one Windows computer, from a new Windows account to the filled manuals of cm-kit and CMDB-kit. The configuration management lead does this once for a computer. The page gives the manuals' default folder layout, makes the folders, clones the kits and the code repository, installs both kits, starts both workspaces, and fills both manuals. From then on you read the filled copies, which show each command with your values in place. Each step names the page its commands come from, which says more about them. ATC, the project's setup on the server, and the pipeline come after, on their own pages, read in the filled copy.

## Prerequisites

- Python, Git for Windows, and Git Large File Storage installed, Git signed in through Git Credential Manager, and PowerShell allowed to run your own scripts, as [Set Up A Windows Computer](Set-Up-A-Windows-Computer.md) gives.
- The addresses of the kits' repositories, cm-kit, CMDB-kit, and the additions to ATC, which you were given with the kits. Each can also be the folder of a copy of the repository.
- The address of the collection on Azure DevOps Server, and the names of the project and the code repository.
- SQL Server on this computer, or one it reaches, with a SQL login for CMDB-kit, as CMDB-kit's manual gives on its page Install The Kit.

## Values

These are the values the page's commands take. Type each one in place of its placeholder, without the angle brackets.

| Placeholder | Value |
| --- | --- |
| `<cm-kit-address>` | The address of cm-kit's repository |
| `<cmdb-kit-address>` | The address of CMDB-kit's repository |
| `<additions-address>` | The address of the repository of the additions to ATC |
| `<collection>` | The address of the collection, such as `https://<server>/DefaultCollection` |
| `<project>` | The project the work items and the code are in |
| `<repository>` | The code repository |
| `<sql-user>` | The SQL login CMDB-kit signs in with |

## Folder Layout

The manuals take these folders as the default. A folder placeholder that no line of a settings file gives fills from this table, so a filled manual names these folders where you keep them. To keep another layout, use your own folders in place of these, and give each one a line in the `manual` section of each settings file, as [Fill The Manual With Your Values](Fill-The-Manual-With-Your-Values.md) gives.

| Folder | Contents | Placeholder |
| --- | --- | --- |
| `C:\cm\kits\cm-kit` | cm-kit's clone, with its manual in `docs` | `<kit-repository>` |
| `C:\cm\kits\cmdb-kit` | CMDB-kit's clone, where you build its wheel | The kit's folder of CMDB-kit's manual |
| `C:\cm\kits\atcv1` | The clone of the additions to ATC | `<additions-clone>` |
| `C:\cm\kits\atc` | ATC's source, where you build ATC | `<atc-source>` |
| `C:\cm\kits\cm-wheels` | cm-kit's wheel and the wheels it needs | `<wheel-folder>` |
| `C:\cm\kits\atc-wheels` | ATC's wheels and the additions' wheel | `<atc-wheel-folder>` |
| `C:\cm\kits\cmdb-wheels` | CMDB-kit's wheel and the wheel of `python-tds` | `<cmdb-wheel-folder>` |
| `C:\cm\env\kit-env` | The Python environment cm-kit runs in | `<kit-env>` |
| `C:\cm\env\atc-env` | The Python environment ATC runs in | `<atc-env>` |
| `C:\cm\env\cmdb-env` | The Python environment CMDB-kit runs in | `<cmdb-env>` |
| `C:\cm\projects` | The code repository's clone and the two workspaces | `<projects-folder>` |
| `C:\cm\projects\cm-workspace` | cm-kit's workspace | `<workspace-folder>` |
| `C:\cm\projects\cmdb-workspace` | CMDB-kit's workspace | `<cmdb-workspace-folder>` |
| `C:\cm\evidence` | The evidence store ATC's pipeline keeps its runs in | `<evidence-store>`, which the settings file's `atc` section names |
| `C:\cm\dml` | The definitive media library, as [Definitive Media Library](../Overviews/Definitive-Media-Library.md) lays it out. CMDB-kit's settings file names it in its `library` section | `<dml-folder>` |

## Steps

### Make The Folders

PowerShell:

```powershell
New-Item -ItemType Directory -Force C:\cm\kits, C:\cm\env, C:\cm\projects, C:\cm\evidence, <dml-folder>
```

Bash:

```bash
mkdir -p /c/cm/kits /c/cm/env /c/cm/projects /c/cm/evidence <dml-folder>
```

`<dml-folder>` is the folder of the definitive media library, `C:\cm\dml` in the default layout. PowerShell lists the folders. Bash prints no line.

### Clone The Kits

PowerShell:

```powershell
git clone <cm-kit-address> C:\cm\kits\cm-kit
git clone <cmdb-kit-address> C:\cm\kits\cmdb-kit
git clone <additions-address> C:\cm\kits\atcv1
```

Bash:

```bash
git clone <cm-kit-address> /c/cm/kits/cm-kit
git clone <cmdb-kit-address> /c/cm/kits/cmdb-kit
git clone <additions-address> /c/cm/kits/atcv1
```

Git prints `Cloning into` and the folder for each.

### Clone The Code Repository

PowerShell:

```powershell
git clone <collection>/<project>/_git/<repository> C:\cm\projects\<repository>
```

Bash:

```bash
git clone <collection>/<project>/_git/<repository> /c/cm/projects/<repository>
```

Git prints `Cloning into` and the folder. [Set Up A Windows Computer](Set-Up-A-Windows-Computer.md) gives the messages a clone from the server can print.

### Install cm-kit

Build the kit's wheel folder and install the kit from it, as [Build The Kit Wheel Folder](Build-The-Kit-Wheel-Folder.md) and [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) give.

PowerShell:

```powershell
cd C:\cm\kits\cm-kit
py -m pip wheel . --no-deps --wheel-dir dist
New-Item -ItemType Directory -Force C:\cm\kits\cm-wheels
Copy-Item dist\cm_kit-*.whl C:\cm\kits\cm-wheels
py -m pip download python-tds --only-binary=:all: --dest C:\cm\kits\cm-wheels
py -m venv C:\cm\env\kit-env
C:\cm\env\kit-env\Scripts\pip install --no-index --find-links C:\cm\kits\cm-wheels cm-kit
C:\cm\env\kit-env\Scripts\Activate.ps1
cm --version
```

Bash:

```bash
cd /c/cm/kits/cm-kit
py -m pip wheel . --no-deps --wheel-dir dist
mkdir -p /c/cm/kits/cm-wheels
cp dist/cm_kit-*.whl /c/cm/kits/cm-wheels
py -m pip download python-tds --only-binary=:all: --dest /c/cm/kits/cm-wheels
py -m venv /c/cm/env/kit-env
/c/cm/env/kit-env/Scripts/pip install --no-index --find-links /c/cm/kits/cm-wheels cm-kit
source /c/cm/env/kit-env/Scripts/activate
cm --version
```

The install ends with `Successfully installed`, naming `cm-kit` and `python-tds`, and the last command prints `cm` and the kit's version.

### Start cm-kit's Workspace

Start the workspace from the code repository's clone, as [Set Up The Settings File](Set-Up-The-Settings-File.md) gives. The kit reads the server's values from the clone: the clone's `origin` gives the collection, the project, and the repository, and its default branch gives the integration branch.

PowerShell:

```powershell
cm --workspace C:\cm\projects\cm-workspace record start --clone C:\cm\projects\<repository>
```

Bash:

```bash
cm --workspace /c/cm/projects/cm-workspace record start --clone /c/cm/projects/<repository>
```

The kit prints each value it wrote with where it came from, the lines it wrote for the manual, and last the command that fills the manual.

### Install CMDB-kit

Build CMDB-kit's wheel folder and install the kit from it into an environment of its own, apart from cm-kit's, as CMDB-kit's manual gives on its page Install The Kit From A Wheel Folder. Its environment is `C:\cm\env\cmdb-env`, and its wheel folder is `C:\cm\kits\cmdb-wheels`. Each command takes a full path, so run it from any folder after the first.

PowerShell:

```powershell
cd C:\cm\kits\cmdb-kit
py -m pip wheel . --no-deps --wheel-dir C:\cm\kits\cmdb-wheels
py -m pip download python-tds --only-binary=:all: --dest C:\cm\kits\cmdb-wheels
py -m venv C:\cm\env\cmdb-env
C:\cm\env\cmdb-env\Scripts\python -m pip install --no-index --find-links C:\cm\kits\cmdb-wheels cmdb-kit
```

Bash:

```bash
cd /c/cm/kits/cmdb-kit
py -m pip wheel . --no-deps --wheel-dir /c/cm/kits/cmdb-wheels
py -m pip download python-tds --only-binary=:all: --dest /c/cm/kits/cmdb-wheels
py -m venv /c/cm/env/cmdb-env
/c/cm/env/cmdb-env/Scripts/python -m pip install --no-index --find-links /c/cm/kits/cmdb-wheels cmdb-kit
```

The install ends with `Successfully installed`, naming `cmdb-kit` and `python-tds`.

### Start CMDB-kit's Workspace

Start CMDB-kit's workspace beside cm-kit's. It takes the kit's own model, the SQL Server on this computer, and the database `CM` unless you give others, as CMDB-kit's manual gives on its page Start The Workspace.

PowerShell:

```powershell
C:\cm\env\cmdb-env\Scripts\cmdb start C:\cm\projects\cmdb-workspace --user <sql-user>
```

Bash:

```bash
/c/cm/env/cmdb-env/Scripts/cmdb start /c/cm/projects/cmdb-workspace --user <sql-user>
```

The kit prints each value it wrote with where it came from, the lists it kept, and last the command that fills its manual.

### Fill Both Manuals

PowerShell:

```powershell
cm --workspace C:\cm\projects\cm-workspace record manual C:\cm\kits\cm-kit\docs
C:\cm\env\cmdb-env\Scripts\cmdb --workspace C:\cm\projects\cmdb-workspace manual C:\cm\kits\cmdb-kit\docs
```

Bash:

```bash
cm --workspace /c/cm/projects/cm-workspace record manual /c/cm/kits/cm-kit/docs
/c/cm/env/cmdb-env/Scripts/cmdb --workspace /c/cm/projects/cmdb-workspace manual /c/cm/kits/cmdb-kit/docs
```

Each prints the count of pages and of blocks it filled, then what it left, and the folder it wrote. Open `C:\cm\projects\cm-workspace\output\manual\Manual.md` and `C:\cm\projects\cmdb-workspace\output\manual\Manual.md`, and read the pages from there on.

### Go On In The Filled Copies

In cm-kit's filled copy, go on with [Make A Personal Access Token](Make-A-Personal-Access-Token.md), then [Find The Next Step](Find-The-Next-Step.md), which names each page after it. Once the system's builds run, set up the test area beside it, as [Set Up The Test Area](Set-Up-The-Test-Area.md) gives. In CMDB-kit's filled copy, go on with its page Fit The Schema To One Site, which `cmdb resume` names.

## Check

`C:\cm` has the folders `kits`, `env`, `projects`, and `evidence`. `cm --workspace C:\cm\projects\cm-workspace record status` prints the table of record types. `cm --workspace C:\cm\projects\cm-workspace record resume` names Make A Personal Access Token as the next step, or the step after it where the token is set. Each workspace has `output\manual\Manual.md`.

## Untested

The page as a whole has not been followed on a new Windows account. Its steps are those of the pages it names, which ran on the development computer with the layout this page gives. A reader on a new account proves it, with the lines the Check gives.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `fatal: destination path` and a folder, then `already exists and is not an empty directory` | The kit or the repository was cloned there before | Leave the clone as it is, and go on to the next step |
| `<clone-folder> is no clone with an origin`, from `record start` | The clone of the code repository is not in `C:\cm\projects\<repository>` | Give the clone's folder after `--clone` |
| `py` is not recognized | Python is not installed, or not on the path | Install Python, as [Set Up A Windows Computer](Set-Up-A-Windows-Computer.md) gives |
| A filled copy still shows `<kit-repository>` or another folder placeholder | The kits are in other folders than the layout gives, and the settings file names none | Give each folder a line in the `manual` section, and fill the manual again |
