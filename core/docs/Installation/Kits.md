# Kits

Install cm-kit, CMDB-kit, ATC with your additions, and the platform module where its team uses it. The configuration management lead or the pipeline engineer does this once on each computer that runs the kits, after [Computer](Computer.md). After this page, each kit runs from its own environment, and a terminal finds each kit's command by name.

On Alpha you build each wheel folder from the clones, then install from the folders. A wheel folder is a folder of wheel files, the files Python installs a package from, so the install needs no package index. On Bravo the wheel folders arrive in the first transfer, and you install from them as they are. Check a wheel folder before you install from it. See [Package Source](Package-Source.md).

## Values

| Placeholder | Value |
| --- | --- |
| `<index-address>` | The address of the package index Alpha reaches, where it is not the internet |
| `<python-version>` | The Python version of the computers that run ATC, such as `3.14`. `py --list` shows the versions on a computer |
| `<atc-release>` | The version of ATC as its maker releases it, such as `6.13.0` |
| `<atc-build>` | The version of your build of ATC, such as `6.13.0+local.2` |
| `<additions-package>` | The name of the package of your additions, as the name of its wheel in ATC's wheel folder gives it, up to its first `-` |
| `<arrival-folder>` | On Bravo, the folder the receiver copied the first transfer's files into |

## cm-kit Wheel Folder

Do this on Alpha.

Build cm-kit's wheel and the wheel of `kit-core` from cm-kit's clone, and put them in cm-kit's wheel folder with the wheels of the packages cm-kit installs with. `kit-core` is the core the kits share, built from the clone's `core` folder. `python-tds` is the client the kits reach SQL Server with. `pyOpenSSL` encrypts that connection where the settings file names a certificate, and brings three packages of its own. The build fetches `setuptools`, the tool that makes the wheel, from a package index. Where Alpha reaches its own index and not the internet, add `--index-url <index-address>` to the build command and to the download command. The `Remove-Item` and `rm` lines delete what an earlier build left in the clone, which Windows refuses to let a new build write over.

PowerShell:

```powershell
cd <kit-repository>
Remove-Item -Recurse -Force build, cm_kit.egg-info, core\build, core\kit_core.egg-info -ErrorAction SilentlyContinue
Remove-Item dist\cm_kit-*.whl, dist\kit_core-*.whl -ErrorAction SilentlyContinue
py -m pip wheel . --no-deps --wheel-dir dist
py -m pip wheel .\core --no-deps --wheel-dir dist
New-Item -ItemType Directory -Force <wheel-folder>
Copy-Item dist\cm_kit-*.whl, dist\kit_core-*.whl <wheel-folder> -Force
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <wheel-folder>
```

Git Bash:

```bash
cd <kit-repository>
rm -rf build cm_kit.egg-info core/build core/kit_core.egg-info
rm -f dist/cm_kit-*.whl dist/kit_core-*.whl
py -m pip wheel . --no-deps --wheel-dir dist
py -m pip wheel ./core --no-deps --wheel-dir dist
mkdir -p <wheel-folder>
cp -f dist/cm_kit-*.whl dist/kit_core-*.whl <wheel-folder>/
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <wheel-folder>
```

The builds end with `Successfully built cm-kit` and `Successfully built kit-core`, and the download with a line that starts `Successfully downloaded python-tds pyOpenSSL`. Where a later `pip` is out, `pip` adds lines that start `[notice]` after its result, on this page's other commands too. Leave `pip` as it is. The folder then has `cm_kit-<version>-py3-none-any.whl`, `kit_core-<core-version>-py3-none-any.whl`, and the wheels of `python-tds`, of `pyOpenSSL`, and of the packages `pyOpenSSL` brings, `cryptography`, `cffi`, and `pycparser` among them. A name that ends in `none-any.whl` installs with any Python version. The `cffi` wheel has the Python version in its name, such as `cp314` for Python 3.14, and installs with that version alone. So a computer that installs from the folder has this computer's Python version, or the folder gets the download again for the other version. The files gathered for Bravo get that download. See Kit Wheel Folders And Manuals on [Closed Network](Closed-Network.md).

## CMDB-kit Wheel Folder

Do this on Alpha.

Build CMDB-kit's wheel into its own wheel folder, with the wheels of the same packages beside it. The wheel contains CMDB-kit's model, so its workspace needs no model folder. CMDB-kit installs with `kit-core`, so the last command copies `kit-core`'s wheel from cm-kit's wheel folder, which cm-kit Wheel Folder makes. Add `--index-url <index-address>` as for cm-kit.

PowerShell:

```powershell
cd <cmdb-kit-folder>
py -m pip wheel . --no-deps --wheel-dir <cmdb-wheel-folder>
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <cmdb-wheel-folder>
Copy-Item <wheel-folder>\kit_core-*.whl <cmdb-wheel-folder> -Force
```

Git Bash:

```bash
cd <cmdb-kit-folder>
py -m pip wheel . --no-deps --wheel-dir <cmdb-wheel-folder>
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <cmdb-wheel-folder>
cp -f <wheel-folder>/kit_core-*.whl <cmdb-wheel-folder>/
```

The copy shows no line. The folder then has `cmdb_kit-<version>-py3-none-any.whl`, `kit_core-<core-version>-py3-none-any.whl`, and the same packages' wheels as cm-kit's folder.

## ATC Wheel Folder

Do this on Alpha.

ATC goes onto a computer in three parts.

| Part | What it is |
| --- | --- |
| ATC's release, `<atc-release>` | ATC as its maker releases it |
| Your build of ATC, `<atc-build>` | That release with your fixes in it, built from your copy of ATC's source, `<atc-source>`, at your build's tag |
| Your additions | The command `atc-lab`, your report plugins, the store script, and the pipeline definitions, built from `<additions-clone>` |

Your build's wheel lists the packages ATC needs. The additions go into the same environment, since they run the ATC they find there. The rest of this section makes ATC's wheel folder, which a computer then installs from with no package index.

### Build Environment

Make the Python environment ATC's build uses, in the additions' clone. The build writes ATC's schema files with a Python that has the packages ATC needs. These commands read the names of those packages from ATC's `pyproject.toml` and install them in `.venv`. ATC itself stays out of `.venv`, since the build reads ATC from `<atc-source>`, and an install of ATC from that folder leaves files in it that stop the build. The last line lets Git write the long file names in ATC's test data. Do this once for the clone, and again where `.venv` was deleted or ATC's release changed.

PowerShell:

```powershell
cd <additions-clone>
py -<python-version> -m venv .venv
.venv\Scripts\python -c "import tomllib, pathlib; source = pathlib.Path(r'<atc-source>'); pathlib.Path('.venv/atc-requirements.txt').write_text(chr(10).join(tomllib.loads((source / 'pyproject.toml').read_text())['project']['dependencies']))"
.venv\Scripts\python -m pip install -r .venv\atc-requirements.txt
git -C <atc-source> config core.longpaths true
```

Git Bash:

```bash
cd <additions-clone>
py -<python-version> -m venv .venv
.venv/Scripts/python -c "import tomllib, pathlib; source = pathlib.Path(r'<atc-source>'); pathlib.Path('.venv/atc-requirements.txt').write_text(chr(10).join(tomllib.loads((source / 'pyproject.toml').read_text())['project']['dependencies']))"
.venv/Scripts/python -m pip install -r .venv/atc-requirements.txt
git -C <atc-source> config core.longpaths true
```

The install ends with `Successfully installed`, naming `pydantic` and `lxml` among the packages.

### ATC Wheels

Build ATC's release wheel and your build's wheel, each into a folder of its own, and copy both into ATC's wheel folder. ATC's wheel folder is apart from the kits' wheel folders. Run the whole block each time, from its first line.

The build script names the wheel it built by looking in its output folder, so it needs an empty one each time. Stopped Build clears the output folders after a build that stopped. The build works from a folder named `atc-` and the version beside `<atc-source>`, and makes it where it is missing.

Two values in the block last only for the window they are set in. `SCHEMA_PYTHON` names the build environment's Python. `$source` turns the backslashes of `<atc-source>` into forward slashes, since the Bash the script runs in drops a backslash.

PowerShell:

```powershell
cd <additions-clone>
New-Item -ItemType Directory -Force <atc-wheel-folder>
$env:SCHEMA_PYTHON = (Resolve-Path .venv\Scripts\python.exe).Path -replace '\\', '/'
$source = '<atc-source>' -replace '\\', '/'
& 'C:\Program Files\Git\bin\bash.exe' -c "ATC_VERSION=<atc-release> lab/assemble/build_atc_wheel.sh '$source' release-wheel"
& 'C:\Program Files\Git\bin\bash.exe' -c "ATC_VERSION=<atc-build> lab/assemble/build_atc_wheel.sh '$source' build-wheel"
Copy-Item release-wheel\atc-*.whl, build-wheel\atc-*.whl <atc-wheel-folder>
```

Git Bash:

```bash
cd <additions-clone>
mkdir -p <atc-wheel-folder>
export SCHEMA_PYTHON="$(pwd)/.venv/Scripts/python.exe"
ATC_VERSION=<atc-release> lab/assemble/build_atc_wheel.sh <atc-source> release-wheel
ATC_VERSION=<atc-build> lab/assemble/build_atc_wheel.sh <atc-source> build-wheel
cp release-wheel/atc-*.whl build-wheel/atc-*.whl <atc-wheel-folder>
```

Each build ends with a line that starts `OK: atc-`, names the wheel, and says it has the schema files and the package data files.

### Stopped Build

Do this before you build the ATC wheels a second time, after a build stopped. A stopped build can leave files that stop the next one. The two output folders can have an earlier wheel in them. Git can leave a working copy it began and did not finish. An install of ATC from `<atc-source>` leaves `atc.egg-info` in it. The commands delete each of them.

PowerShell:

```powershell
cd <additions-clone>
if (Test-Path <atc-source>\atc.egg-info) { Remove-Item -Recurse -Force <atc-source>\atc.egg-info }
if (Test-Path release-wheel) { Remove-Item -Recurse -Force release-wheel }
if (Test-Path build-wheel) { Remove-Item -Recurse -Force build-wheel }
git -C <atc-source> worktree prune
```

Git Bash:

```bash
cd <additions-clone>
rm -rf <atc-source>/atc.egg-info release-wheel build-wheel
git -C <atc-source> worktree prune
```

The commands show no line. Where ATC is installed in `.venv`, delete `.venv` too, and make it again under Build Environment. Then build again under ATC Wheels.

### Additions Wheel

Build the wheel of your additions into ATC's wheel folder. Run the commands in the additions' clone, since `./lab` is a folder of the clone.

The first line deletes what an earlier build left in the clone, the folders `lab\build` and `lab\atc_additions.egg-info`. Git ignores both, so a pull leaves them as they were. A build that finds them puts their files into the wheel, a module the source no longer has among them. In a clone with no earlier build, the line deletes no folder.

PowerShell:

```powershell
cd <additions-clone>
Remove-Item -Recurse -Force lab\build, lab\atc_additions.egg-info -ErrorAction SilentlyContinue
py -m pip wheel --no-deps -w <atc-wheel-folder> ./lab
```

Git Bash:

```bash
cd <additions-clone>
rm -rf lab/build lab/atc_additions.egg-info
py -m pip wheel --no-deps -w <atc-wheel-folder> ./lab
```

The delete shows no line. The build ends with `Successfully built`, then the name of your additions' package.

### Packages

Download the packages ATC needs, with `pre-commit`, into ATC's wheel folder. Some are compiled, so each comes in a version for each operating system and Python version. Download the ones for the computers that install from this folder, which are Alpha's Windows computers at Alpha's Python version. Bravo's are downloaded for Bravo's version, under [Closed Network](Closed-Network.md). Run the command once for each Python version those computers have.

PowerShell:

```powershell
py -m pip download -d <atc-wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: <atc-wheel-folder>\atc-<atc-build>-py3-none-any.whl pre-commit
```

Git Bash:

```bash
py -m pip download -d <atc-wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: <atc-wheel-folder>/atc-<atc-build>-py3-none-any.whl pre-commit
```

The last line starts with `Successfully downloaded`. A package with compiled parts has a name that ends in `win_amd64` and has `cp314` in it for Python 3.14, or `cp312` for 3.12. A folder made for Windows does not install in WSL, the Linux that runs inside Windows, so run the installs from PowerShell or Git Bash.

### Trial Without An Index

Check that ATC's wheel folder installs with no package index. With `--dry-run` the command leaves the computer as it was, and shows what it would install. Give the `--platform` and `--python-version` of the download.

PowerShell:

```powershell
py -m pip install --dry-run --ignore-installed --no-index --find-links <atc-wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: <atc-wheel-folder>\atc-<atc-build>-py3-none-any.whl <additions-package> pre-commit
```

Git Bash:

```bash
py -m pip install --dry-run --ignore-installed --no-index --find-links <atc-wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: <atc-wheel-folder>/atc-<atc-build>-py3-none-any.whl <additions-package> pre-commit
```

The last line starts with `Would install`, and names ATC, your additions, and `pre-commit` among the packages. A folder that lacks a wheel ends with `No matching distribution found for` and the package's name. Download that package under Packages, and try again.

## Wheel Folders On Bravo

Do this on Bravo.

Copy the wheel folders and the two manuals from the arrival folder of the first transfer to the folders of the layout. The receiver checked the manifest's hash already. See Media on [Closed Network](Closed-Network.md). Each manual goes where its clone would be on Alpha, so the folder placeholders fill the same on both domains. Where Bravo keeps another layout, type your own folder in place of `C:\cm\kits`.

PowerShell:

```powershell
Copy-Item -Recurse -Force <arrival-folder>\cm-wheels, <arrival-folder>\cmdb-wheels, <arrival-folder>\atc-wheels C:\cm\kits\
New-Item -ItemType Directory -Force <kit-repository>\core, <cmdb-kit-folder>
Copy-Item -Recurse -Force <arrival-folder>\cm-kit-docs <kit-repository>\docs
Copy-Item -Recurse -Force <arrival-folder>\cm-kit-core-docs <kit-repository>\core\docs
Copy-Item -Recurse -Force <arrival-folder>\cmdb-kit-docs <cmdb-kit-folder>\docs
```

Git Bash:

```bash
cp -r <arrival-folder>/cm-wheels <arrival-folder>/cmdb-wheels <arrival-folder>/atc-wheels /c/cm/kits/
mkdir -p <kit-repository>/core <cmdb-kit-folder>
cp -r <arrival-folder>/cm-kit-docs <kit-repository>/docs
cp -r <arrival-folder>/cm-kit-core-docs <kit-repository>/core/docs
cp -r <arrival-folder>/cmdb-kit-docs <cmdb-kit-folder>/docs
```

`C:\cm\kits` then has the three wheel folders. `<kit-repository>\core\docs` and `<cmdb-kit-folder>\docs` each have `Manual.md` at their top, and `<kit-repository>\docs` has cm-kit's own pages.

## cm-kit

### Environment And Install

Make cm-kit's environment and install cm-kit from its wheel folder. An environment is a folder with its own copy of Python, so each kit's install stays apart. `--no-index` tells `pip` to read the wheel folder and leave the network alone. `pip` installs cm-kit and, from the same folder, `python-tds` and `pyOpenSSL` with the packages it brings.

PowerShell:

```powershell
py -m venv <kit-env>
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> cm-kit
<kit-env>\Scripts\cm --version
```

Git Bash:

```bash
py -m venv <kit-env>
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> cm-kit
<kit-env>/Scripts/cm --version
```

The install ends with a line that starts `Successfully installed` and names `cm-kit`, `python-tds`, and `pyOpenSSL` with the packages it brings, each with its version. The last command shows `cm` and the kit's version. Before that, `pip` shows `Looking in links:` with the wheel folder, and a `Processing` line for each wheel it takes from there. A computer with no network installs the same way. The `[notice]` lines about a later `pip` do not show there, since `pip` cannot ask. Where the environment has the kit already, `pip` shows `Requirement already satisfied` for each package and leaves the environment as it was. To bring an environment to a later wheel, see Kit Install on [Upgrades](../Maintenance/Upgrades.md).

### Package Beside cm-kit

Install a package that adds a module to `cm` into cm-kit's environment, from its own wheel folder. Do this on the computers whose team uses the module alone. On a computer without the package, `cm` behaves as it did, and has no trace of the module. `<package-wheel-folder>` is the folder of the package's wheel, and `<package>` is the package's name, such as `cm-kit-platform`.

PowerShell:

```powershell
<kit-env>\Scripts\pip install --no-index --find-links <package-wheel-folder> --find-links <wheel-folder> <package>
<kit-env>\Scripts\cm --help
```

Git Bash:

```bash
<kit-env>/Scripts/pip install --no-index --find-links <package-wheel-folder> --find-links <wheel-folder> <package>
<kit-env>/Scripts/cm --help
```

The install ends with `Successfully installed` and the package with its version. `cm --help` lists the package's module among the modules, with the package's name and version after its help line, and lists the module's commands under `commands:`. Each package states the cm-kit versions it works with. Where the installed cm-kit is outside them, `cm` shows a line that names the package and leaves its module out. The kit's own commands still run. Install the package's release that works with your cm-kit, or bring cm-kit to a version the package takes. To take the package off, uninstall it.

PowerShell:

```powershell
<kit-env>\Scripts\pip uninstall <package>
```

Git Bash:

```bash
<kit-env>/Scripts/pip uninstall <package>
```

### First Filled Manual

Write your copy of this manual, so the setup pages show their commands with your folders. The workspace folder has no settings file yet. The kit fills each folder from the default folder layout, and the environment from its own. See Folder Layout on [Computer](Computer.md). Where your folders are not the default ones, this first copy names the default ones. The copy names yours once the `manual` section has them. See Missing Values on [Filled Manuals](Filled-Manuals.md).

`<workspace-folder>` is the folder you plan for cm-kit's workspace. The kit makes the folder where it is absent. Give the command by its full path, since the commands are not on the path yet.

PowerShell:

```powershell
<kit-env>\Scripts\cm --workspace <workspace-folder> record manual <kit-repository>\docs
```

Git Bash:

```bash
<kit-env>/Scripts/cm --workspace <workspace-folder> record manual <kit-repository>/docs
```

The kit shows `No settings file in`, the folder, and `filled from the default folder layout`. It then shows the count of pages and blocks it filled, and the folder it wrote, `output\manual` in the workspace folder. Open `Manual.md` there, and read the setup pages from that copy.

Fill the manual again once the workspace is started, so the copy has the settings file's values. See [Filled Manuals](Filled-Manuals.md).

## CMDB-kit

Make CMDB-kit's environment, apart from cm-kit's, and install CMDB-kit from its wheel folder. Each command takes full paths, so run them from any folder.

PowerShell:

```powershell
py -m venv <cmdb-env>
<cmdb-env>\Scripts\python -m pip install --no-index --find-links <cmdb-wheel-folder> cmdb-kit
<cmdb-env>\Scripts\cmdb --version
```

Git Bash:

```bash
py -m venv <cmdb-env>
<cmdb-env>/Scripts/python -m pip install --no-index --find-links <cmdb-wheel-folder> cmdb-kit
<cmdb-env>/Scripts/cmdb --version
```

The install ends with a line that starts `Successfully installed` and names `cmdb-kit`, `kit-core`, `python-tds`, and `pyOpenSSL` with the packages it brings, each with its version. The last command shows `cmdb` and the kit's version.

## ATC

Install your ATC build with the packages it needs, then your additions with `pre-commit`, into ATC's environment. Your build's wheel lists the same packages as ATC's release wheel, so the install takes your build's wheel alone. ATC's environment is apart from `.venv` in the additions' clone, which has only what the build needs.

First list the folder's ATC wheels, and read your values from their names. `<atc-build>` is the highest version with a `+`. `<additions-package>` is the other file that starts with `atc`, up to its first `-`.

Where an environment is at `<atc-env>` from an earlier install, delete it before installing. An earlier additions package under another name puts its files in the same place.

PowerShell:

```powershell
Get-ChildItem <atc-wheel-folder> -Name | Select-String '^atc|^pre_commit'
if (Test-Path <atc-env>) { Remove-Item -Recurse -Force <atc-env> }
py -<python-version> -m venv <atc-env>
<atc-env>\Scripts\python -m pip install --no-index --find-links <atc-wheel-folder> "<atc-wheel-folder>\atc-<atc-build>-py3-none-any.whl"
<atc-env>\Scripts\python -m pip install --no-index --find-links <atc-wheel-folder> <additions-package> pre-commit
```

Git Bash:

```bash
ls <atc-wheel-folder> | grep -E '^atc|^pre_commit'
rm -rf <atc-env>
py -<python-version> -m venv <atc-env>
<atc-env>/Scripts/python -m pip install --no-index --find-links <atc-wheel-folder> "<atc-wheel-folder>/atc-<atc-build>-py3-none-any.whl"
<atc-env>/Scripts/python -m pip install --no-index --find-links <atc-wheel-folder> <additions-package> pre-commit
```

The first install ends with `Successfully installed` and names `atc-<atc-build>` among the packages ATC needs. The second ends with `Successfully installed` and names your additions and `pre-commit`. Where the folder keeps several versions of your additions, `pip` installs the highest.

## Platform Module

Do this on the computers of the platform team alone, after cm-kit. The platform module adds the commands `cm platform list` and `cm platform show`, which read the platform's baselines. It is the package `cm-kit-platform`, built from the `platform` folder of cm-kit's clone. Build its wheel into cm-kit's wheel folder on Alpha, then install it into cm-kit's environment. On Bravo the wheel arrives in `cm-wheels`, so leave out the build.

PowerShell:

```powershell
cd <kit-repository>
Remove-Item -Recurse -Force platform\build, platform\cm_kit_platform.egg-info -ErrorAction SilentlyContinue
py -m pip wheel .\platform --no-deps --wheel-dir <wheel-folder>
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> cm-kit-platform
<kit-env>\Scripts\cm --help
```

Git Bash:

```bash
cd <kit-repository>
rm -rf platform/build platform/cm_kit_platform.egg-info
py -m pip wheel ./platform --no-deps --wheel-dir <wheel-folder>
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> cm-kit-platform
<kit-env>/Scripts/cm --help
```

The build ends with `Successfully built cm-kit-platform`. The install ends with `Successfully installed` and `cm-kit-platform` with its version. `cm --help` lists the module `platform` with `cm-kit-platform` and its version, and lists `cm platform list` and `cm platform show` among the commands. A workspace pins the module with the kit once you upgrade it. See Workspace Upgrade on [Upgrades](../Maintenance/Upgrades.md). The module's settings are on [Platform](../Configuration/Platform.md).

## Service Account Environments

Where the kits run under a service account, such as for the scheduled checks, make the three environments from a Python installed for all users. An environment runs the Python it was made from. An environment made with `py` from a Python installed for your account alone runs a Python under your account's folder, which the service account cannot open. A scheduled run then ends with result 2 and writes no report. See Installers on [Computer](Computer.md) for the install for all users.

`<all-users-python>` is the `python.exe` of the install for all users, such as `C:\Python314\python.exe`. In Git Bash, write it with forward slashes, such as `/c/Python314/python.exe`. `--clear` deletes what the environment had, so each install starts from an empty environment.

PowerShell:

```powershell
<all-users-python> -m venv --clear <kit-env>
<kit-env>\Scripts\python -m pip install --no-index --find-links <wheel-folder> cm-kit
<all-users-python> -m venv --clear <cmdb-env>
<cmdb-env>\Scripts\python -m pip install --no-index --find-links <cmdb-wheel-folder> cmdb-kit
<all-users-python> -m venv --clear <atc-env>
<atc-env>\Scripts\python -m pip install --no-index --find-links <atc-wheel-folder> "<atc-wheel-folder>\atc-<atc-build>-py3-none-any.whl"
<atc-env>\Scripts\python -m pip install --no-index --find-links <atc-wheel-folder> <additions-package> pre-commit
```

Git Bash:

```bash
<all-users-python> -m venv --clear <kit-env>
<kit-env>/Scripts/python -m pip install --no-index --find-links <wheel-folder> cm-kit
<all-users-python> -m venv --clear <cmdb-env>
<cmdb-env>/Scripts/python -m pip install --no-index --find-links <cmdb-wheel-folder> cmdb-kit
<all-users-python> -m venv --clear <atc-env>
<atc-env>/Scripts/python -m pip install --no-index --find-links <atc-wheel-folder> "<atc-wheel-folder>/atc-<atc-build>-py3-none-any.whl"
<atc-env>/Scripts/python -m pip install --no-index --find-links <atc-wheel-folder> <additions-package> pre-commit
```

Close each window that runs a kit before you start, since a running kit keeps its environment's `python.exe` in use. Each install ends with `Successfully installed` and names its kit, as under cm-kit, CMDB-kit, and ATC. Then check the Python an environment runs.

PowerShell:

```powershell
Get-Content <kit-env>\pyvenv.cfg
```

Git Bash:

```bash
cat <kit-env>/pyvenv.cfg
```

The `home` line names the folder of the install for all users, such as `C:\Python314`, and the `command` line shows the command that made the environment.

## Command Path

### Path

Put the three environments' `Scripts` folders at the front of the terminal's path, so that `cm`, `cmdb`, `atc`, and `atc-lab` each come from their own environment. Activating one environment's script switches off the one active before it, so one path line serves the three kits. The line lasts for the window. Put it in your PowerShell profile, the file `$PROFILE` names, or in `~/.bashrc` for Git Bash, to have it in each window you open.

PowerShell:

```powershell
$env:Path = "<kit-env>\Scripts;<cmdb-env>\Scripts;<atc-env>\Scripts;" + $env:Path
```

Git Bash:

```bash
export PATH="<kit-env>/Scripts:<cmdb-env>/Scripts:<atc-env>/Scripts:$PATH"
```

The command shows no line.

### Window For Each Kit

Each kit's commands run in their own folder. `cm` runs in cm-kit's workspace folder, where its settings file is. `cmdb` runs in CMDB-kit's workspace folder. `atc` and `atc-lab` run in the additions' clone. The kits' own folders, `<kit-repository>` and `<cmdb-kit-folder>`, have their source and their manuals, and no kit command runs there. A window for each kit keeps each in its folder. Where the commands are on the path, each window has all three. ATC reads its files as UTF-8 only where `PYTHONUTF8` is set to 1, so set it in ATC's window.

In the first window, go to cm-kit's workspace.

PowerShell:

```powershell
Set-Location <workspace-folder>
```

Git Bash:

```bash
cd <workspace-folder>
```

In the second window, go to CMDB-kit's workspace. The folder is absent until [Workspaces](Workspaces.md) makes it, so open this window after that page.

PowerShell:

```powershell
Set-Location <cmdb-workspace-folder>
```

Git Bash:

```bash
cd <cmdb-workspace-folder>
```

In the third window, set `PYTHONUTF8` and go to the additions' clone.

PowerShell:

```powershell
$env:PYTHONUTF8 = '1'
Set-Location <additions-clone>
```

Git Bash:

```bash
export PYTHONUTF8=1
cd <additions-clone>
```

The commands show no line. Where the build agent runs by hand, not as a service, start it in a window of its own and leave the window open while builds run. See [Build Agent](../Configuration/Build-Agent.md).

## Release Alone

A team with no build of its own makes ATC's wheel folder with the release's wheel alone. Leave out the build of `<atc-build>` under ATC Wheel Folder, and install the release's wheel, `atc-<atc-release>-py3-none-any.whl`, in its place under ATC. `atc-lab version` then reads `ATC Version:` and `<atc-release>`. ATC's defects that a build fixes are still there, which the README of your additions lists.

## Examples

On the development computer, the clones of cm-kit and CMDB-kit were at the commits their published versions 0.4.0 and 0.3.0 were made from, and the additions' clone was at additions 0.2.10. Each wheel was built again into the system's folders under `C:\cm\kits`. The rebuilt kits had the same code as the installed ones, with the Windows line endings of the clone's files. The builds in PowerShell and in Git Bash each ended with `Successfully built cm-kit`, `Successfully built cmdb-kit`, or `Successfully built atc-additions`. The output folders of the ATC build had the wheels of an earlier build, so Stopped Build ran first. Each ATC build then ended with its `OK:` line.

```text
OK: atc-6.13.0-py3-none-any.whl, carrying 65 schema files and every package data file
OK: atc-6.13.0+local.2-py3-none-any.whl, carrying 67 schema files and every package data file
```

The download of Packages saved later versions of 12 packages beside the earlier ones, such as `pydantic-2.14.3` beside `pydantic-2.14.1`. The trial ended with `Would install`, and named `atc-6.13.0+local.2`, `atc-additions-0.2.10`, and `pre_commit-4.7.0`, each with the later versions of those packages.

The system's environments under `C:\cm\env` were there already. The install of cm-kit Environment And Install showed `Requirement already satisfied` for each package. With `--force-reinstall`, it took each wheel from the folder.

```text
Looking in links: c:\cm\kits\cm-wheels
Processing c:\cm\kits\cm-wheels\cm_kit-0.4.0-py3-none-any.whl
Processing c:\cm\kits\cm-wheels\python_tds-1.17.1-py3-none-any.whl (from cm-kit)
...
Successfully installed cffi-2.1.1 cm-kit-0.4.0 cryptography-50.0.2 pyOpenSSL-26.4.0 pycparser-3.12 python-tds-1.17.1
cm 0.4.0
```

ATC's folder listed three ATC wheels, eight additions wheels from 0.2.2 to 0.2.10, and `pre-commit`.

```text
atc-6.13.0+local.1-py3-none-any.whl
atc-6.13.0+local.2-py3-none-any.whl
atc-6.13.0-py3-none-any.whl
atc_additions-0.2.10-py3-none-any.whl
atc_additions-0.2.2-py3-none-any.whl
...
pre_commit-4.7.0-py2.py3-none-any.whl
```

So `<atc-build>` was `6.13.0+local.2` and `<additions-package>` was `atc_additions`. ATC's environment, `C:\cm\env\atc-env`, was deleted and made again. The first install ended with `Successfully installed` and named `atc-6.13.0+local.2`, and the second named `atc_additions-0.2.10` and `pre-commit-4.7.0`. With the three `Scripts` folders on the path, Check showed `cm 0.4.0`, `cmdb 0.3.0`, and a line that ends `ATC Version: 6.13.0+local.2`, in PowerShell and in Git Bash.

The Bash blocks of Stopped Build and ATC Wheels ran in Git Bash in the additions' clone, with `SCHEMA_PYTHON` naming `.venv/Scripts/python.exe` there. `git worktree prune` showed no line. Each build ended with its `OK:` line, as the PowerShell blocks did, and `cp` saved both wheels in `C:\cm\kits\atc-wheels`.

`py -m venv` ran on the system's cm-kit and CMDB-kit environments as they were, in PowerShell and in Git Bash. It exited 0 and left each environment's packages in it. The install that followed showed `Looking in links:`, a `Requirement already satisfied` line for each package, and the kit's version. A window of the system had cm-kit running at the time, so `py -m venv` on cm-kit's environment also showed a line about the environment's `python.exe`, and left the file as it was.

```text
Unable to copy 'C:\\Users\\<windows-account>\\AppData\\Local\\Python\\pythoncore-3.14-64\\Lib\\venv\\scripts\\nt\\venvlauncher.exe' to 'C:\\cm\\env\\kit-env\\Scripts\\python.exe'
```

Wheel Folders On Bravo ran with `C:\cm\transfer\bravo\first` as the arrival folder and `C:\cm\transfer\bravo\kits` in place of `C:\cm\kits`. Each manual's folder then had `Manual.md` at its top.

The scheduled checks run under a service account. Their first run ended with result 2 and wrote no report, since the environments under `C:\cm\env` were made from the Python of the signed-in account. Service Account Environments made the three again from `C:\Python314\python.exe` and installed them from the wheel folders. They then had cm-kit 0.4.0, CMDB-kit 0.3.0, ATC 6.13.0+local.2, and the additions 0.2.10, and the next run wrote its reports. cm-kit's environment then read as follows.

```text
home = C:\Python314
include-system-site-packages = false
version = 3.14.3
executable = C:\Python314\python.exe
command = C:\Python314\python.exe -m venv --clear C:\cm\env\kit-env
```

For First Filled Manual, the system's second workspace folder, `C:\cm\projects\proto-workspace`, was moved out of the way, so the folder had no settings file. The command by its full path, in PowerShell and then in Git Bash, made the folder and filled the copy.

```text
No settings file in C:\cm\projects\proto-workspace; filled from the default folder layout
Manual filled: 85 pages, 194 blocks with your values
Values unused: none
...
Folder: C:\cm\projects\proto-workspace\output\manual
```

Each exited 0. The copy's Workspaces page still showed `<workspace-folder>` and `<network>`, which the settings file gives once the workspace is started. The new folder was then deleted, and the workspace moved back.

## Check

In each window, check its kit.

PowerShell:

```powershell
cm --version
cmdb --version
atc-lab version
```

Git Bash:

```bash
cm --version
cmdb --version
atc-lab version
```

`cm --version` shows `cm` and the kit's version. `cmdb --version` shows `cmdb` and the kit's version. `atc-lab version` ends with `ATC Version:` and your `<atc-build>`. Build the wheel folders again when a clone changes. See [Upgrades](../Maintenance/Upgrades.md). A wheel built before a module was added installs a kit without that module's commands.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `<package> <version> works with cm-kit <range>; this is cm-kit <version>, so cm leaves out its module` | The package states cm-kit versions that leave out the installed one | Install the package's release for your cm-kit, or bring cm-kit to a version the package takes. See Package Beside cm-kit |
| `<package> names its module <name>, which is cm-kit's own; cm leaves it out` | The package's module takes the name of a module cm-kit has | Ask the package's maintainer for a release with another name, and uninstall the package until then |
| `invalid choice: 'platform'` | The platform module is not installed in the environment `cm` runs from | Install it there. See Platform Module |
| `<package> could not be loaded:` and an error | The package's code failed as `cm` read it | Uninstall the package, and give the error to its maintainer |
| `No matching distribution found for setuptools` | The computer reaches no package index | Add `--index-url <index-address>` to the build command |
| `Directory '.' is not installable` | The terminal is in another folder than the clone | Go to the clone and build again |
| `Invalid requirement: './lab'` | The terminal is in another folder than the additions' clone | Go to `<additions-clone>` and build again |
| `either --no-deps must be set, or --only-binary=:all: must be set` | A download command lacks `--only-binary=:all:` | Run the download again as the step gives it |
| `[WinError 5] Access is denied`, naming `cm_kit.egg-info` | An earlier build left the folder, and Windows refuses a write over a file in it | Run the step from its first line, which deletes the folder. Where the delete says a file is in use, close the terminal or editor that has the clone open |
| `FAIL:` from `build_atc_wheel.sh`, naming a tag | `<atc-source>` lacks the tag of that version | Fetch the tags with `git -C <atc-source> fetch <atc-mirror> --tags`, then build again |
| `[WinError 5] Access is denied`, naming `atc.egg-info` in `<atc-source>` | ATC was installed from `<atc-source>`, which left that folder | Do Stopped Build, delete `.venv`, make the environment again under Build Environment, and build again |
| `FAIL: no interpreter with ATC's dependencies at` | The build environment is missing, or `SCHEMA_PYTHON` is not set in this window | Make the environment under Build Environment, and run the block of ATC Wheels from its first line |
| `Filename too long`, then `Could not reset index file` | Windows refused the long file names of ATC's test data | Run `git -C <atc-source> config core.longpaths true`, then `git -C <atc-source> worktree prune`, and build again |
| `is not at v`, then the version | `<atc-source>` is named for the version it builds and is checked out elsewhere | Check it out at that version's tag, or keep the source under another name |
| `cd:` then the path run together with no slashes | The path reached the build script with its backslashes | Run the line that sets `$source` first, in the same window |
| `No matching distribution found for`, then a package's name | The folder lacks that package for the computer's system or Python version, or the name typed is not the folder's | List the folder again, or download the package under Packages |
| `is not a supported wheel on this platform` | The folder was made for another system or Python version | Use a computer and a Python version the folder was made for, or make a folder for them |
| `Could not find a version that satisfies the requirement cm-kit` | cm-kit's wheel is missing from `<wheel-folder>` | Copy the wheel there, or correct the folder in the command |
| `No matching distribution found for cmdb-kit` | CMDB-kit's wheel is missing from `<cmdb-wheel-folder>` | Build the wheel into the folder under CMDB-kit Wheel Folder |
| `No matching distribution found for python-tds`, or for `pyOpenSSL`, `cryptography`, or `cffi` | A kit's wheel folder lacks the wheel of that package, or has it for another Python version | Download the packages into that folder, on a computer with the same Python version. See cm-kit Wheel Folder or CMDB-kit Wheel Folder. |
| `atc-lab version` shows `ATC Version:` and `<atc-release>`, with no `+` part | ATC's release wheel went into the environment in place of your build's | Do ATC again from its first line, with your build's wheel in the first install command |
| `ModuleNotFoundError: No module named 'atc'`, or `cmdb` or `cm` not found | The environments are not at the front of the path in this window | Run the line under Command Path |
| `No suitable Python runtime found`, after `py` | The computer has no Python of the version asked for | Install the Python version ATC's wheel folder was made for |
| `ERROR: Could not find a version that satisfies the requirement`, then `<additions-package>` and `(from versions: none)` | The additions' name typed is not the one in the folder, such as `atc_additions` for a folder with `atc_program_additions` | Type the name. See ATC. |
| `ERROR: Could not find a version that satisfies the requirement`, then another package's name | The wheel folder lacks that package, or lacks it for your Python version and system, such as a folder of `win_amd64` wheels installed from WSL | Use a computer and a Python version the folder was made for, or make a folder for them |
| `ERROR: Could not install packages due to an OSError: [Errno 2] No such file or directory`, then a wheel's name | The wheel file named in the command is not in the folder, or a version in its name is mistyped | List the folder, and type `<atc-release>` and `<atc-build>` as the file names have them |
| `FileNotFoundError: [WinError 2] The system cannot find the file specified`, after `atc-lab` on Windows | `atc-lab` starts `atc`, and the `Scripts` folder is not on the path | Put the commands on the path in this window. See Command Path. |
| `ModuleNotFoundError: No module named 'atc'`, under another folder's `atc` program | Another environment's `atc` is ahead on the path | Put the environment at the front of the path. See Command Path. |
| `The installed ATC is`, then a version, `and lab/ATC_VERSION names` another | The environment has an ATC of another release than your additions name | Make the environment again, and install from one folder. See ATC. |
| `Unable to copy`, then `venvlauncher.exe` and the environment's `python.exe`, from `py -m venv` | The environment was there already, and a program of it is running, such as a kit in another window | Leave the environment as it is, since its packages stay. To make it new, close the windows that run the kit, delete the environment's folder, and run the step again |
| A scheduled run under the service account ends with result 2 and writes no report, while the script runs in your own window | The environments were made from a Python installed for your account alone, which the service account cannot open | Make the environments again from a Python installed for all users. See Service Account Environments. |
| `WARNING: Location`, then the folder, then `is ignored: it is either a non-existing path` | The folder after `--find-links` is mistyped, or its drive is not open | Correct the folder in the command |
