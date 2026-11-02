# Install ATC With The Additions

Take ATC from its release and your additions to a computer where `atc-lab` runs, in one pass. You make a wheel folder on a computer that reaches a package index, take the folder to the computer that runs ATC, install from it there, and check the install. The pipeline engineer does this for each build agent, and makes the folder the developers install from. A developer who has the folder starts at the install, or follows [Set Up ATC On Your Workstation](Set-Up-ATC-On-Your-Workstation.md), which adds the check that runs before each commit.

A wheel is the file `pip` installs a Python package from, and a wheel folder is a folder of them. With the folder, a computer installs ATC with no package index, which is how ATC reaches a network with no internet. The folder is in no repository. You make it from the release and your additions with the steps below.

## ATC Parts

ATC goes onto a computer as three parts, in this order.

| Part | What it is |
| --- | --- |
| ATC's release | ATC as its maker releases it, with the packages it needs. `<atc-release>` is its version, such as `6.13.0` |
| Your build of ATC | That release with your fixes in it. `<atc-build>` is its version, such as `6.13.0+local.2` |
| Your additions | The command `atc-lab`, your report plugins, the store script, and the pipeline definitions. `<additions-package>` is the name its wheel starts with, such as `atc_additions` |

The release brings the packages ATC needs. Your build replaces the release's own files and brings no package. The additions go in last, into the same environment, since they run the ATC they find there. `atc-lab` accepts the release alone as well as your build, so a team with no build of its own installs the release and the additions, as Release Alone says below.

## Prerequisites

On the computer that makes the folder:

- Bash, Git, and Python. On Windows, the Bash that Git for Windows installs.
- A clone of the repository of your additions, set up as that repository's notes say. `<additions-clone>` is the top of that clone.
- Your copy of ATC's source code, a Git clone, with the tags of the release and of your build. `<atc-source>` is that copy. The release's tag, such as `v6.13.0`, comes from ATC's maker. Your build's tag, such as `v6.13.0+local.2`, is in the repository your build was made in, which the notes of your additions name. `<atc-mirror>` is that repository's address. List the tags the copy has:

  PowerShell:

  ```powershell
  git -C <atc-source> tag -l "v<atc-release>*"
  ```

  Bash:

  ```bash
  git -C <atc-source> tag -l "v<atc-release>*"
  ```

  It lists `v<atc-release>` and `v<atc-build>`. Where `v<atc-build>` is missing, fetch the tags from that repository, then list them again:

  PowerShell:

  ```powershell
  git -C <atc-source> fetch <atc-mirror> --tags
  ```

  Bash:

  ```bash
  git -C <atc-source> fetch <atc-mirror> --tags
  ```
- A package index the computer reaches.
- The operating system and the Python version of the computers that will install from the folder. The packages ATC needs differ by both, so a folder fits one system and the Python versions you download for.

On the computer that runs ATC:

- Python, in a version the folder was made for. On Windows, PowerShell, and on Linux, Bash. A folder made for Windows does not install in WSL, which runs Linux.

## Steps

### Make The Wheel Folder

`<atc-wheel-folder>` is the folder to fill. Use a new or empty folder.

#### Make The Build Environment

Make the Python environment the build uses, in `<additions-clone>`. Do this once for the clone, and again where `.venv` was deleted or ATC's release changed. The build writes ATC's schema files with a Python that has the packages ATC needs, and the commands below put them in an environment named `.venv`. They read the names from ATC's `pyproject.toml` and install the packages from the package index. ATC itself stays out of the environment, since the build reads ATC from `<atc-source>`, and an install of ATC from that folder leaves files in it that stop the build. On Windows the last line also lets Git write the long file names in ATC's test data.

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
python3 -m venv .venv
.venv/bin/python -c "import tomllib, pathlib; source = pathlib.Path(r'<atc-source>'); pathlib.Path('.venv/atc-requirements.txt').write_text(chr(10).join(tomllib.loads((source / 'pyproject.toml').read_text())['project']['dependencies']))"
.venv/bin/python -m pip install -r .venv/atc-requirements.txt
```

The install ends with `Successfully installed`, naming `pydantic` and `lxml` among the packages.

#### Build The ATC Wheels

In `<additions-clone>`, build the two ATC wheels, each into a folder of its own, and copy both into the wheel folder. Run the whole block each time you build, from its first line. In PowerShell this matters in a new window, since `SCHEMA_PYTHON` and `$source` last only for the window they are set in. To build again after a build stopped, first do Start The Build Again, below. The build script names the wheel it built by looking in its output folder, so give it an empty one each time. The build works from a folder named `atc-` and the version, beside `<atc-source>`, and makes it where it is missing. Where `<atc-source>` is itself named `atc-<atc-release>`, keep it checked out at `v<atc-release>`. In PowerShell, the second line names the environment's Python for the build, and the third turns the backslashes of `<atc-source>` into forward slashes, since the Bash the commands start reads a backslash as an escape and drops it.

PowerShell:

```powershell
cd <additions-clone>
$env:SCHEMA_PYTHON = (Resolve-Path .venv\Scripts\python.exe).Path -replace '\\', '/'
$source = '<atc-source>' -replace '\\', '/'
& 'C:\Program Files\Git\bin\bash.exe' -c "ATC_VERSION=<atc-release> lab/assemble/build_atc_wheel.sh '$source' release-wheel"
& 'C:\Program Files\Git\bin\bash.exe' -c "ATC_VERSION=<atc-build> lab/assemble/build_atc_wheel.sh '$source' build-wheel"
Copy-Item release-wheel\atc-*.whl, build-wheel\atc-*.whl <atc-wheel-folder>
```

Bash:

```bash
cd <additions-clone>
ATC_VERSION=<atc-release> lab/assemble/build_atc_wheel.sh <atc-source> release-wheel
ATC_VERSION=<atc-build> lab/assemble/build_atc_wheel.sh <atc-source> build-wheel
cp release-wheel/atc-*.whl build-wheel/atc-*.whl <atc-wheel-folder>
```

Each build ends with a line that starts `OK: atc-`, names the wheel, and says it has the schema files and the package data files. Where the second build stops with `FAIL:` and names the tag `v<atc-build>`, fetch the tags as Prerequisites gives, then run the block again.

#### Build The Additions Wheel

Build the wheel of your additions into the wheel folder.

PowerShell:

```powershell
py -m pip wheel --no-deps -w <atc-wheel-folder> ./lab
```

Bash:

```bash
python3 -m pip wheel --no-deps -w <atc-wheel-folder> ./lab
```

The last line starts with `Successfully built`.

#### Download The Packages ATC Needs

Download the packages ATC needs, with `pre-commit`. Some of them are compiled, so each comes in a version for each operating system and Python version, and you download the ones for the computers you will install ATC on. Where you build the folder for your own computer, those are your computer's system and Python version. Where the folder goes to other computers, such as build agents or other developers' computers, they are those computers' system and Python version, which can differ from yours. `<python-version>` is that Python version, such as `3.14`. Use the block for that operating system, and run it once for each Python version those computers have.

For Windows computers:

PowerShell:

```powershell
py -m pip download -d <atc-wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: <atc-wheel-folder>\atc-<atc-release>-py3-none-any.whl pre-commit
```

Bash:

```bash
python3 -m pip download -d <atc-wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: <atc-wheel-folder>/atc-<atc-release>-py3-none-any.whl pre-commit
```

For Linux computers, in WSL among them:

PowerShell:

```powershell
py -m pip download -d <atc-wheel-folder> --platform manylinux_2_17_x86_64 --python-version <python-version> --implementation cp --only-binary=:all: <atc-wheel-folder>\atc-<atc-release>-py3-none-any.whl pre-commit
```

Bash:

```bash
python3 -m pip download -d <atc-wheel-folder> --platform manylinux_2_17_x86_64 --python-version <python-version> --implementation cp --only-binary=:all: <atc-wheel-folder>/atc-<atc-release>-py3-none-any.whl pre-commit
```

The last line starts with `Successfully downloaded`. A package with compiled parts has a name that ends in `win_amd64` for Windows or has `manylinux` in it for Linux, and has `cp314` in it for Python 3.14 or `cp312` for 3.12.

#### Try The Install Without An Index

Check that the folder installs with no package index. With `--dry-run` the command installs no file. It only works out what it would install, and prints that. Give the same `--platform` and `--python-version` as the download.

PowerShell:

```powershell
py -m pip install --dry-run --ignore-installed --no-index --find-links <atc-wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: <atc-wheel-folder>\atc-<atc-release>-py3-none-any.whl <additions-package> pre-commit
```

Bash:

```bash
python3 -m pip install --dry-run --ignore-installed --no-index --find-links <atc-wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: <atc-wheel-folder>/atc-<atc-release>-py3-none-any.whl <additions-package> pre-commit
```

The last line starts with `Would install`, and names ATC, your additions, and `pre-commit` among the packages. A folder that lacks a wheel ends with `No matching distribution found for` and the package's name. Download that package as Download The Packages ATC Needs gives, and check again.

#### Copy The Folder To The ATC Computer

Take the whole folder to the computer that runs ATC, or to a share the developers reach, and tell them the path. On a network apart from this one, the folder goes as a transfer, which [Request And Record A Transfer](Request-And-Record-A-Transfer.md) covers.

### Install

On the computer that runs ATC, with the folder at `<atc-wheel-folder>`. The commands below install ATC for the first time, from the wheels you built under Make The Wheel Folder. The environment they make, `<atc-env>`, is where ATC runs. It is another environment than `.venv` from Make The Build Environment, which has the packages the build needs and not ATC itself. Where you build and install on one computer, you make both. `<atc-env>` is the folder the environment goes in, such as `.atc` at the top of a clone, or a folder of its own on a build agent. In WSL, keep it in your Linux home folder and not under `/mnt/c`, where the environment loses the programs in its `bin` folder.

#### List The Wheel Folder

List the folder's ATC wheels, and read your values from their names.

PowerShell:

```powershell
Get-ChildItem <atc-wheel-folder> -Name | Select-String '^atc|^pre_commit'
```

Bash:

```bash
ls <atc-wheel-folder> | grep -E '^atc|^pre_commit'
```

`<atc-release>` is the version in the `atc-` file whose version has no `+`, and `<atc-build>` the version in the one with a `+`. Where the folder has more than one file with a `+`, such as `+local.1` and `+local.2`, `<atc-build>` is the version in the one with the highest number after `+local.`. `<additions-package>` is the name of the other file that starts with `atc`, up to its first `-`. Where the folder has more than one additions wheel, `<additions-package>` is the name of the one with the highest version. Type the names as your folder has them.

#### Make The ATC Environment

Make the environment. Where an environment is at `<atc-env>` from an earlier install, delete it first, since an earlier additions package under another name puts its files in the same place.

PowerShell:

```powershell
if (Test-Path <atc-env>) { Remove-Item -Recurse -Force <atc-env> }
py -<python-version> -m venv <atc-env>
```

Bash:

```bash
rm -rf <atc-env>
python3 -m venv <atc-env>
```

The commands print no line. In PowerShell, `py --list` shows the Python versions on the computer.

#### Install The Wheels

Install the release with the packages it needs, then your build over it, then your additions with `pre-commit`.

PowerShell:

```powershell
<atc-env>\Scripts\python -m pip install --no-index --find-links <atc-wheel-folder> <atc-wheel-folder>\atc-<atc-release>-py3-none-any.whl
<atc-env>\Scripts\python -m pip install --no-deps --no-index --force-reinstall "<atc-wheel-folder>\atc-<atc-build>-py3-none-any.whl"
<atc-env>\Scripts\python -m pip install --no-index --find-links <atc-wheel-folder> <additions-package> pre-commit
```

Bash:

```bash
<atc-env>/bin/python -m pip install --no-index --find-links <atc-wheel-folder> <atc-wheel-folder>/atc-<atc-release>-py3-none-any.whl
<atc-env>/bin/python -m pip install --no-deps --no-index --force-reinstall "<atc-wheel-folder>/atc-<atc-build>-py3-none-any.whl"
<atc-env>/bin/python -m pip install --no-index --find-links <atc-wheel-folder> <additions-package> pre-commit
```

The first ends with `Successfully installed` and names ATC's release. The second prints `Successfully uninstalled atc-<atc-release>`, then `Successfully installed atc-<atc-build>`. The third ends with `Successfully installed` and names your additions and `pre-commit`.

#### Put The Environment On The Path

Put the environment at the front of the path of the terminal you are in, so that `atc-lab` and `atc` come from this environment and from no other.

PowerShell:

```powershell
$env:Path = "<atc-env>\Scripts;" + $env:Path
```

Bash:

```bash
export PATH="<atc-env>/bin:$PATH"
```

The command prints no line. [Set Up ATC On Your Workstation](Set-Up-ATC-On-Your-Workstation.md) gives the command that keeps it there in each terminal you open later.

## Check

Print the version, then validate a repository that has ATC's configuration at its top. `<clone-folder>` is that repository's clone.

PowerShell:

```powershell
atc-lab version
cd <clone-folder>
$env:PYTHONUTF8 = '1'
atc-lab --configuration_file atc_config.yaml --pipeline_id 1 validate
```

Bash:

```bash
atc-lab version
cd <clone-folder>
atc-lab --configuration_file atc_config.yaml --pipeline_id 1 validate
```

`version` ends with `ATC Version:` and your `<atc-build>`. `validate` ends with `Issues to address: 0`.

## Start The Build Again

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

The commands print no line. Where ATC is installed in `.venv`, delete `.venv` too, with `Remove-Item -Recurse -Force .venv` in PowerShell or `rm -rf .venv` in Bash, and make it again as Make The Build Environment gives. Then build as Build The ATC Wheels gives.

## Release Alone

A team with no build of its own makes the folder with the release's wheel alone. Leave out the build of `<atc-build>` under Build The ATC Wheels, and the install of your build over the release. The check then reads `ATC Version:` and `<atc-release>`. ATC's defects that a build fixes are still there, which the notes of your additions list.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `FAIL:` from `build_atc_wheel.sh`, naming a tag | `<atc-source>` lacks the tag of that version | Fetch the tags of ATC's source code, then build again |
| `[WinError 5] Access is denied`, naming `atc.egg-info` in `<atc-source>` | ATC was installed from `<atc-source>` into an environment, which left that folder | Do Start The Build Again, with the line that deletes `.venv`, then make the environment as Make The Build Environment gives, and build again |
| `FAIL: no interpreter with ATC's dependencies at` | The build's Python environment is missing, or `SCHEMA_PYTHON` is not set in this PowerShell window | Make the environment as Make The Build Environment gives, and run the line that sets `SCHEMA_PYTHON` in the window you build in |
| `Filename too long`, then `Could not reset index file` | Windows refused the long file names of ATC's test data | Run `git -C <atc-source> config core.longpaths true`, then run `git -C <atc-source> worktree prune` and build again |
| `is not at v`, then the version | `<atc-source>` is named for the version it builds and is checked out elsewhere | Check it out at that version's tag, or keep the source under another name |
| `cd:` then the path run together with no slashes, `No such file or directory` | The path reached the build script with its backslashes | Run the line that sets `$source` first, in the same window, so the build commands take the path with forward slashes |
| `No matching distribution found for`, then a package's name | The folder lacks that package for the computer's system or Python version, or the name typed is not the folder's | Read the names again as List The Wheel Folder gives, or download the package as Download The Packages ATC Needs gives |
| `is not a supported wheel on this platform` | The folder was made for another system or Python version | Use a computer and a Python version the folder was made for, or make a folder for them |
| `ModuleNotFoundError: No module named 'atc'`, under another folder's `atc` program | Another environment's `atc` is ahead on the path | Put the environment at the front of the path, as Put The Environment On The Path gives |
| `py: command not found`, in WSL | `py` is the Windows command | Use the Bash blocks |
| `The installed ATC is`, then a version, `and lab/ATC_VERSION names` another | The environment has an ATC of another release than your additions name | Make the environment again as Make The ATC Environment gives, and install from one folder |
| `No suitable Python runtime found`, after `py` | Windows has no Python, or `py` was asked for a version that is not installed | Have an administrator install the Python version the wheel folder was made for |
| `ERROR: Could not find a version that satisfies the requirement`, then `<additions-package>` and `(from versions: none)` | The additions' name typed is not the one in the folder, such as `atc_additions` for a folder with `atc_program_additions` | Type the name as List The Wheel Folder gives |
| `ERROR: Could not find a version that satisfies the requirement`, then another package's name | The wheel folder lacks that package, or lacks it for your Python version and system, such as a folder of `win_amd64` wheels installed from WSL | Use the terminal and the Python version that List The Wheel Folder reads, or ask the pipeline engineer for a folder made for yours |
| `.atc/bin/pip: No such file or directory`, or `atc-lab` not found, in WSL | The environment was made under `/mnt/c`, on the Windows drive | Clone the repository again in your Linux home folder, and make the environment there |
| `WARNING: Location`, then the folder, then `is ignored: it is either a non-existing path` | The folder after `--find-links` is mistyped, or its drive is not open | Correct the folder in the command |
| `ERROR: Could not install packages due to an OSError: [Errno 2] No such file or directory`, then a wheel's name | The wheel file named in the command is not in the folder, or a version in its name is mistyped | List the folder, and type `<atc-release>` and `<atc-build>` as the file names have them |
| `atc-lab version` prints `ATC Version:` and `<atc-release>`, with no `+` part after the number | ATC as released is installed, and your build did not go on over it | Run the second command under Install The Wheels, which puts your build over the release |
| `FileNotFoundError: [WinError 2] The system cannot find the file specified`, after `.\.atc\Scripts\atc-lab` on Windows | `atc-lab` starts `atc`, and the `Scripts` folder is not on the path | Put the environment at the front of the path in this PowerShell window, as Put The Environment On The Path gives |
