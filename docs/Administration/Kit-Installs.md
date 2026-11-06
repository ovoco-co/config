# Kit Installs

Install cm-kit, CMDB-kit, and ATC with its additions. On Alpha you build each wheel folder from the clones, then install from the folders. A wheel folder is a folder of wheel files, the files Python installs a package from, so the install needs no package index. On Bravo the wheel folders arrive in the first transfer, and you install from them as they are. The configuration management lead or the pipeline engineer does this once on each computer that runs the kits, after [Computer](Computer.md).

The `Bash:` blocks are for Git Bash on Windows, where an environment's programs are in its `Scripts` folder and `py` starts Python. On Linux, use `bin` in place of `Scripts` and `python3` in place of `py`.

## Values

| Placeholder | Value |
| --- | --- |
| `<index-address>` | The address of the package index Alpha reaches, where it is not the internet |
| `<python-version>` | The Python version of the computers that run ATC, such as `3.14`. `py --list` shows the versions on a computer |
| `<atc-release>` | The version of ATC as its maker releases it, such as `6.13.0` |
| `<atc-build>` | The version of your build of ATC, such as `6.13.0+local.2` |
| `<additions-package>` | The name of the package of your additions, as the name of its wheel in ATC's wheel folder gives it, up to its first `-` |
| `<arrival-folder>` | On Bravo, the folder the receiver copied the first transfer's files into |

## Build cm-kit's Wheel Folder (A)

Build cm-kit's wheel from its clone, and put it in cm-kit's wheel folder with the wheel of `python-tds`. `python-tds` is the client the kits reach SQL Server with, and the one package cm-kit installs with. The build fetches `setuptools`, the tool that makes the wheel, from a package index. Where Alpha reaches its own index and not the internet, add `--index-url <index-address>` to the build command and to the download command. The `Remove-Item` and `rm` lines delete what an earlier build left in the clone, which Windows refuses to let a new build write over.

PowerShell:

```powershell
cd <kit-repository>
Remove-Item -Recurse -Force build, cm_kit.egg-info -ErrorAction SilentlyContinue
Remove-Item dist\cm_kit-*.whl -ErrorAction SilentlyContinue
py -m pip wheel . --no-deps --wheel-dir dist
New-Item -ItemType Directory -Force <wheel-folder>
Copy-Item dist\cm_kit-*.whl <wheel-folder> -Force
py -m pip download python-tds --only-binary=:all: --dest <wheel-folder>
```

Bash:

```bash
cd <kit-repository>
rm -rf build cm_kit.egg-info
rm -f dist/cm_kit-*.whl
py -m pip wheel . --no-deps --wheel-dir dist
mkdir -p <wheel-folder>
cp -f dist/cm_kit-*.whl <wheel-folder>/
py -m pip download python-tds --only-binary=:all: --dest <wheel-folder>
```

The build ends with `Successfully built cm-kit`, and the download with `Successfully downloaded python-tds`. The folder then has `cm_kit-<version>-py3-none-any.whl` and a wheel whose name starts with `python_tds`. A name that ends in `none-any.whl` installs on Windows and on Linux.

## Build CMDB-kit's Wheel Folder (A)

Build CMDB-kit's wheel into its own wheel folder, with the wheel of `python-tds` beside it. The wheel contains CMDB-kit's model, so its workspace needs no model folder. Add `--index-url <index-address>` as for cm-kit.

PowerShell:

```powershell
cd <cmdb-kit-folder>
py -m pip wheel . --no-deps --wheel-dir <cmdb-wheel-folder>
py -m pip download python-tds --only-binary=:all: --dest <cmdb-wheel-folder>
```

Bash:

```bash
cd <cmdb-kit-folder>
py -m pip wheel . --no-deps --wheel-dir <cmdb-wheel-folder>
py -m pip download python-tds --only-binary=:all: --dest <cmdb-wheel-folder>
```

The folder then has `cmdb_kit-<version>-py3-none-any.whl` and the wheel of `python-tds`.

## Make ATC's Build Environment (A)

Make the Python environment ATC's build uses, in the additions' clone. The build writes ATC's schema files with a Python that has the packages ATC needs. These commands read the names of those packages from ATC's `pyproject.toml` and install them in `.venv`. ATC itself stays out of `.venv`, since the build reads ATC from `<atc-source>`, and an install of ATC from that folder leaves files in it that stop the build. The last line lets Git write the long file names in ATC's test data. Do this once for the clone, and again where `.venv` was deleted or ATC's release changed.

PowerShell:

```powershell
cd <additions-clone>
py -<python-version> -m venv .venv
.venv\Scripts\python -c "import tomllib, pathlib; source = pathlib.Path(r'<atc-source>'); pathlib.Path('.venv/atc-requirements.txt').write_text(chr(10).join(tomllib.loads((source / 'pyproject.toml').read_text())['project']['dependencies']))"
.venv\Scripts\python -m pip install -r .venv\atc-requirements.txt
git -C <atc-source> config core.longpaths true
```

Bash:

```bash
cd <additions-clone>
py -<python-version> -m venv .venv
.venv/Scripts/python -c "import tomllib, pathlib; source = pathlib.Path(r'<atc-source>'); pathlib.Path('.venv/atc-requirements.txt').write_text(chr(10).join(tomllib.loads((source / 'pyproject.toml').read_text())['project']['dependencies']))"
.venv/Scripts/python -m pip install -r .venv/atc-requirements.txt
git -C <atc-source> config core.longpaths true
```

The install ends with `Successfully installed`, naming `pydantic` and `lxml` among the packages.

## Reset A Stopped ATC Build

Do this before you build the ATC wheels a second time, after a build stopped. A stopped build can leave files that stop the next one: the two output folders with an earlier wheel in them, a working copy Git began to make and did not finish, and `atc.egg-info` in `<atc-source>`, which an install of ATC from that folder leaves.

PowerShell:

```powershell
cd <additions-clone>
if (Test-Path <atc-source>\atc.egg-info) { Remove-Item -Recurse -Force <atc-source>\atc.egg-info }
if (Test-Path release-wheel) { Remove-Item -Recurse -Force release-wheel }
if (Test-Path build-wheel) { Remove-Item -Recurse -Force build-wheel }
git -C <atc-source> worktree prune
```

Bash:

```bash
cd <additions-clone>
rm -rf <atc-source>/atc.egg-info release-wheel build-wheel
git -C <atc-source> worktree prune
```

The commands print no line. Where ATC is installed in `.venv`, delete `.venv` too, and make it again under Make ATC's Build Environment. Then build under Build The ATC Wheels.

## Build The ATC Wheels (A)

Build ATC's release wheel and your build's wheel, each into a folder of its own, and copy both into ATC's wheel folder. ATC's wheel folder is apart from the kits' wheel folders. The build script names the wheel it built by looking in its output folder, so it needs an empty one each time, and Start The Build Again, under Failures, clears them after a build that stopped. Run the whole block each time, from its first line. `SCHEMA_PYTHON` names the build environment's Python, and `$source` turns the backslashes of `<atc-source>` into forward slashes, since the Bash the script runs in drops a backslash. Both last only for the window they are set in. The build works from a folder named `atc-` and the version beside `<atc-source>`, and makes it where it is missing.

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

Bash:

```bash
cd <additions-clone>
mkdir -p <atc-wheel-folder>
export SCHEMA_PYTHON="$(pwd)/.venv/Scripts/python.exe"
ATC_VERSION=<atc-release> lab/assemble/build_atc_wheel.sh <atc-source> release-wheel
ATC_VERSION=<atc-build> lab/assemble/build_atc_wheel.sh <atc-source> build-wheel
cp release-wheel/atc-*.whl build-wheel/atc-*.whl <atc-wheel-folder>
```

Each build ends with a line that starts `OK: atc-`, names the wheel, and says it has the schema files and the package data files.

## Build The Additions Wheel (A)

Build the wheel of your additions into ATC's wheel folder.

PowerShell:

```powershell
py -m pip wheel --no-deps -w <atc-wheel-folder> ./lab
```

Bash:

```bash
py -m pip wheel --no-deps -w <atc-wheel-folder> ./lab
```

The last line starts with `Successfully built`.

## Download ATC's Packages (A)

Download the packages ATC needs, with `pre-commit`, into ATC's wheel folder. Some are compiled, so each comes in a version for each operating system and Python version. Download the ones for the computers that install from this folder: here, Alpha's Windows computers at Alpha's Python version. Bravo's are downloaded for Bravo's version, under [Closed Network Files](Closed-Network-Files.md). Run the command once for each Python version those computers have.

PowerShell:

```powershell
py -m pip download -d <atc-wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: <atc-wheel-folder>\atc-<atc-release>-py3-none-any.whl pre-commit
```

Bash:

```bash
py -m pip download -d <atc-wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: <atc-wheel-folder>/atc-<atc-release>-py3-none-any.whl pre-commit
```

The last line starts with `Successfully downloaded`. A package with compiled parts has a name that ends in `win_amd64` and has `cp314` in it for Python 3.14, or `cp312` for 3.12. For Linux computers, give `--platform manylinux_2_17_x86_64` in place of `win_amd64`.

## Try ATC's Folder Without An Index (A)

Check that ATC's wheel folder installs with no package index. With `--dry-run` the command leaves the computer as it was, and prints what it would install. Give the `--platform` and `--python-version` of the download.

PowerShell:

```powershell
py -m pip install --dry-run --ignore-installed --no-index --find-links <atc-wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: <atc-wheel-folder>\atc-<atc-release>-py3-none-any.whl <additions-package> pre-commit
```

Bash:

```bash
py -m pip install --dry-run --ignore-installed --no-index --find-links <atc-wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: <atc-wheel-folder>/atc-<atc-release>-py3-none-any.whl <additions-package> pre-commit
```

The last line starts with `Would install`, and names ATC, your additions, and `pre-commit` among the packages. A folder that lacks a wheel ends with `No matching distribution found for` and the package's name. Download that package under Download ATC's Packages, and try again.

## Put The Files In Place (B)

Copy the wheel folders and the two manuals from the arrival folder of the first transfer to the folders of the layout. The receiver has checked the manifest's hash already, as [Closed Network Files](Closed-Network-Files.md) gives under Check The Manifest's Hash. Each manual goes where its clone would be on Alpha, so the folder placeholders fill the same on both domains.

PowerShell:

```powershell
Copy-Item -Recurse -Force <arrival-folder>\cm-wheels, <arrival-folder>\cmdb-wheels, <arrival-folder>\atc-wheels C:\cm\kits\
New-Item -ItemType Directory -Force <kit-repository>, <cmdb-kit-folder>
Copy-Item -Recurse -Force <arrival-folder>\cm-kit-docs <kit-repository>\docs
Copy-Item -Recurse -Force <arrival-folder>\cmdb-kit-docs <cmdb-kit-folder>\docs
```

Bash:

```bash
cp -r <arrival-folder>/cm-wheels <arrival-folder>/cmdb-wheels <arrival-folder>/atc-wheels /c/cm/kits/
mkdir -p <kit-repository> <cmdb-kit-folder>
cp -r <arrival-folder>/cm-kit-docs <kit-repository>/docs
cp -r <arrival-folder>/cmdb-kit-docs <cmdb-kit-folder>/docs
```

`C:\cm\kits` then has the three wheel folders, and `<kit-repository>\docs` and `<cmdb-kit-folder>\docs` each have `Manual.md` at their top.

## Install cm-kit (A/B)

Make cm-kit's environment and install cm-kit from its wheel folder. An environment is a folder with its own copy of Python, so each kit's install stays apart. `--no-index` tells `pip` to read the wheel folder and leave the network alone. `pip` installs cm-kit and, from the same folder, `python-tds`.

PowerShell:

```powershell
py -m venv <kit-env>
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> cm-kit
<kit-env>\Scripts\cm --version
```

Bash:

```bash
py -m venv <kit-env>
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> cm-kit
<kit-env>/Scripts/cm --version
```

The install ends with a line that starts `Successfully installed` and names `cm-kit` and `python-tds`, each with its version. The last command prints `cm` and the kit's version.

## Install CMDB-kit (A/B)

Make CMDB-kit's environment, apart from cm-kit's, and install CMDB-kit from its wheel folder. Each command takes full paths, so run them from any folder.

PowerShell:

```powershell
py -m venv <cmdb-env>
<cmdb-env>\Scripts\python -m pip install --no-index --find-links <cmdb-wheel-folder> cmdb-kit
<cmdb-env>\Scripts\cmdb --help
```

Bash:

```bash
py -m venv <cmdb-env>
<cmdb-env>/Scripts/python -m pip install --no-index --find-links <cmdb-wheel-folder> cmdb-kit
<cmdb-env>/Scripts/cmdb --help
```

The install ends with `Successfully installed cmdb-kit-` and the version, then `python-tds-` and its version. The help lists CMDB-kit's modules, `start` and `tables` among them.

## Install ATC And The Additions (A)

Install your ATC build with the packages it needs, then your additions with `pre-commit`, into ATC's environment. The ATC build wheel includes the same dependency metadata as the release wheel, so the release wheel is not required in the wheel folder. ATC's environment is apart from `.venv` in the additions' clone, which has only what the build needs. First list the folder's ATC wheels, and read your values from their names: `<atc-build>` is the highest version with a `+`, and `<additions-package>` is the other file that starts with `atc`, up to its first `-`. Where an environment is at `<atc-env>` from an earlier install, delete it before installing, since an earlier additions package under another name puts its files in the same place.

PowerShell:

```powershell
Get-ChildItem <atc-wheel-folder> -Name | Select-String '^atc|^pre_commit'
if (Test-Path <atc-env>) { Remove-Item -Recurse -Force <atc-env> }
py -<python-version> -m venv <atc-env>
<atc-env>\Scripts\python -m pip install --no-index --find-links <atc-wheel-folder> <atc-wheel-folder>\atc-<atc-release>-py3-none-any.whl
<atc-env>\Scripts\python -m pip install --no-deps --no-index --force-reinstall "<atc-wheel-folder>\atc-<atc-build>-py3-none-any.whl"
<atc-env>\Scripts\python -m pip install --no-index --find-links <atc-wheel-folder> <additions-package> pre-commit
```

Bash:

```bash
ls <atc-wheel-folder> | grep -E '^atc|^pre_commit'
rm -rf <atc-env>
py -<python-version> -m venv <atc-env>
<atc-env>/Scripts/python -m pip install --no-index --find-links <atc-wheel-folder> <atc-wheel-folder>/atc-<atc-release>-py3-none-any.whl
<atc-env>/Scripts/python -m pip install --no-deps --no-index --force-reinstall "<atc-wheel-folder>/atc-<atc-build>-py3-none-any.whl"
<atc-env>/Scripts/python -m pip install --no-index --find-links <atc-wheel-folder> <additions-package> pre-commit
```

The first install ends with `Successfully installed` and names ATC's release. The second prints `Successfully uninstalled atc-<atc-release>`, then `Successfully installed atc-<atc-build>`. The third ends with `Successfully installed` and names your additions and `pre-commit`.

## Put The Commands On The Path (A/B)

Put the three environments' `Scripts` folders at the front of the terminal's path, so that `cm`, `cmdb`, `atc`, and `atc-lab` each come from their own environment. Activating one environment's script switches off the one active before it, so one path line serves the three kits. The line lasts for the window. Put it in your PowerShell profile, the file `$PROFILE` names, or in `~/.bashrc` for Git Bash, to have it in each window you open.

PowerShell:

```powershell
$env:Path = "<kit-env>\Scripts;<cmdb-env>\Scripts;<atc-env>\Scripts;" + $env:Path
```

Bash:

```bash
export PATH="<kit-env>/Scripts:<cmdb-env>/Scripts:<atc-env>/Scripts:$PATH"
```

The command prints no line. On Bravo, leave `<atc-env>` out where ATC runs from the Zarf package.

## Check

In a terminal with the commands on the path, check each one.

PowerShell:

```powershell
cm --version
cmdb --help
atc-lab version
```

Bash:

```bash
cm --version
cmdb --help
atc-lab version
```
## Start The Installed Environments And Agent (A)

Only after the environments have been installed, open separate PowerShell windows for them and for the agent. Do not activate the environments one after another in the same window, because activating one replaces the active environment's commands.

In the first PowerShell window, start cm-kit:

```powershell
<kit-env>\Scripts\Activate.ps1
Set-Location <kit-repository>
```

In the second PowerShell window, start CMDB-kit:

```powershell
<cmdb-env>\Scripts\Activate.ps1
Set-Location <cmdb-kit-folder>
```

In the third PowerShell window, start ATC and the additions:

```powershell
<atc-env>\Scripts\Activate.ps1
$env:PYTHONUTF8 = '1'
Set-Location <additions-clone>
atc-lab version
```

In another PowerShell window, start the Azure DevOps agent listener:

```powershell
Set-Location <agent-folder>
.\run.cmd
```

Keep the agent listener window open while the pipeline or agent-side checks run. It is not needed when you are only working locally.



`cm --version` prints `cm` and the kit's version. `cmdb --help` lists CMDB-kit's modules. `atc-lab version` ends with `ATC Version:` and your `<atc-build>`. Build the wheel folders again when a clone changes, as [Kit Upgrades](Kit-Upgrades.md) gives. A wheel built before a module was added installs a kit without that module's commands.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No matching distribution found for setuptools` | The computer reaches no package index | Add `--index-url <index-address>` to the build command |
| `Directory '.' is not installable` | The terminal is in another folder than the clone | Go to the clone and build again |
| `either --no-deps must be set, or --only-binary=:all: must be set` | A download command lacks `--only-binary=:all:` | Run the download again as the step gives it |
| `[WinError 5] Access is denied`, naming `cm_kit.egg-info` | An earlier build left the folder, and Windows refuses a write over a file in it | Run the step from its first line, which deletes the folder. Where the delete says a file is in use, close the terminal or editor that has the clone open |
| `FAIL:` from `build_atc_wheel.sh`, naming a tag | `<atc-source>` lacks the tag of that version | Fetch the tags with `git -C <atc-source> fetch <atc-mirror> --tags`, then build again |
| `[WinError 5] Access is denied`, naming `atc.egg-info` in `<atc-source>` | ATC was installed from `<atc-source>`, which left that folder | Do Start The Build Again with the line that deletes `.venv`, make the environment again, and build again |
| `FAIL: no interpreter with ATC's dependencies at` | The build environment is missing, or `SCHEMA_PYTHON` is not set in this window | Make the environment under Make ATC's Build Environment, and run the block from its first line |
| `Filename too long`, then `Could not reset index file` | Windows refused the long file names of ATC's test data | Run `git -C <atc-source> config core.longpaths true`, then `git -C <atc-source> worktree prune`, and build again |
| `is not at v`, then the version | `<atc-source>` is named for the version it builds and is checked out elsewhere | Check it out at that version's tag, or keep the source under another name |
| `cd:` then the path run together with no slashes | The path reached the build script with its backslashes | Run the line that sets `$source` first, in the same window |
| `No matching distribution found for`, then a package's name | The folder lacks that package for the computer's system or Python version, or the name typed is not the folder's | List the folder again, or download the package under Download ATC's Packages |
| `is not a supported wheel on this platform` | The folder was made for another system or Python version | Use a computer and a Python version the folder was made for, or make a folder for them |
| `Could not find a version that satisfies the requirement cm-kit` | cm-kit's wheel is missing from `<wheel-folder>` | Copy the wheel there, or correct the folder in the command |
| `No matching distribution found for cmdb-kit` | CMDB-kit's wheel is missing from `<cmdb-wheel-folder>` | Build the wheel into the folder under Build CMDB-kit's Wheel Folder |
| `No matching distribution found for python-tds` | A kit's wheel folder lacks the wheel of `python-tds` | Download it into that folder, as its build step gives |
| `atc-lab version` prints `ATC Version:` and `<atc-release>`, with no `+` part | ATC as released is installed, and your build did not go on over it | Run the second install command under Install ATC And The Additions |
| `ModuleNotFoundError: No module named 'atc'`, or `cmdb` or `cm` not found | The environments are not at the front of the path in this window | Run the line under Put The Commands On The Path |
| `No suitable Python runtime found`, after `py` | The computer has no Python of the version asked for | Install the Python version ATC's wheel folder was made for |
