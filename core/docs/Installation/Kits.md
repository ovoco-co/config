# Kits

Install cm-kit with the CMDB module, ATC with your additions, and the platform module where its team uses it. The configuration management lead or the pipeline engineer does this once on each computer that runs the kits, after [Computer](Computer.md). After this page, each kit runs from its own environment, and a terminal finds each kit's command by name.

On Alpha you build each wheel folder from the clones, ATC's wheel among them from your clone of ATC and the program's patches, then install from the folders. A wheel folder is a folder of wheel files, the files Python installs a package from, so pip reads each package from the folder. On Bravo the wheel folders arrive in the first transfer, and you install from them as they are. Check a wheel folder before you install from it. See [Package Source](Package-Source.md).

## Values

| Placeholder | Value |
| --- | --- |
| `<index-address>` | The address of the package index Alpha reaches, where it is not the internet |
| `<python-version>` | The Python version of the computers that run ATC, such as `3.14`. `py --list` shows the versions on a computer |
| `<atc-release>` | The version of ATC as its maker releases it, such as `6.14.0` |
| `<atc-build>` | The version of your build of ATC, such as `6.14.0+local.1` |
| `<patches-address>` | The address of the repository of the program's patches to ATC, `atc-patches`, beside your additions' repository under the same owner |
| `<additions-package>` | The name of the package of your additions, as the name of its wheel in ATC's wheel folder gives it, up to its first `-` |
| `<arrival-folder>` | On Bravo, the folder the receiver copied the first transfer's files into |

`py` alone runs the computer's default Python, the version `py --list` marks with `*`. `py -<python-version>` runs the version you type. cm-kit's commands use `py`, since cm-kit's own wheels install with any Python version. ATC's commands use `py -<python-version>`, since ATC's wheel folder is made for that version.

Where the kits run under a service account, such as for the scheduled checks, make the environments from a Python installed for all users. Use the commands under Service Account Environments in place of the installs under cm-kit and ATC.

## cm-kit Wheel Folder

Do this on Alpha.

### Kit Wheels

Build cm-kit's wheel, the wheel of `kit-core`, and the wheel of the CMDB module, `cmdb-kit`, from cm-kit's clone, and put them in cm-kit's wheel folder with the wheels of the packages they install with. `kit-core` is the core the kits share, built from the clone's `core` folder. The CMDB module is built from the clone's `cmdb` folder, and its wheel contains its model, so its workspace reads the model from the wheel. `python-tds` is the client the kits reach SQL Server with. `pyOpenSSL` encrypts that connection where the settings file names a certificate, and brings three packages of its own. The build fetches `setuptools`, the tool that makes the wheel, from a package index. An Alpha that reaches its own index, and not the internet, needs `--index-url <index-address>` on the build command and the download command. The `Remove-Item` and `rm` lines delete the files the last build left in the clone. Windows refuses to let a build write over them.

PowerShell:

```powershell
cd <kit-repository>
Remove-Item -Recurse -Force build, cm_kit.egg-info, core\build, core\kit_core.egg-info, cmdb\build, cmdb\cmdb_kit.egg-info -ErrorAction SilentlyContinue
Remove-Item dist\cm_kit-*.whl, dist\kit_core-*.whl, dist\cmdb_kit-*.whl -ErrorAction SilentlyContinue
py -m pip wheel . --no-deps --wheel-dir dist
py -m pip wheel .\core --no-deps --wheel-dir dist
py -m pip wheel .\cmdb --no-deps --wheel-dir dist
New-Item -ItemType Directory -Force <wheel-folder>
Copy-Item dist\cm_kit-*.whl, dist\kit_core-*.whl, dist\cmdb_kit-*.whl <wheel-folder> -Force
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <wheel-folder>
```

Git Bash:

```bash
cd <kit-repository>
rm -rf build cm_kit.egg-info core/build core/kit_core.egg-info cmdb/build cmdb/cmdb_kit.egg-info
rm -f dist/cm_kit-*.whl dist/kit_core-*.whl dist/cmdb_kit-*.whl
py -m pip wheel . --no-deps --wheel-dir dist
py -m pip wheel ./core --no-deps --wheel-dir dist
py -m pip wheel ./cmdb --no-deps --wheel-dir dist
mkdir -p <wheel-folder>
cp -f dist/cm_kit-*.whl dist/kit_core-*.whl dist/cmdb_kit-*.whl <wheel-folder>/
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <wheel-folder>
```

The builds end with `Successfully built cm-kit`, `Successfully built kit-core`, and `Successfully built cmdb-kit`, and the download with a line that starts `Successfully downloaded python-tds pyOpenSSL`. `pip` adds lines that start `[notice]` after its result when the index has a higher `pip` than the installed one, on this page's other commands too. Leave `pip` as it is. The folder then has `cm_kit-<version>-py3-none-any.whl`, `kit_core-<version>-py3-none-any.whl`, `cmdb_kit-<version>-py3-none-any.whl`, and the wheels of `python-tds`, of `pyOpenSSL`, and of the packages `pyOpenSSL` brings, `cryptography`, `cffi`, and `pycparser` among them.

### Another Python Version

A name that ends in `none-any.whl` installs with any Python version. The `cffi` wheel has the Python version in its name, such as `cp314` for Python 3.14, and installs with that version alone. Where a computer with another Python version installs from the folder, download the packages again for its version. Type that computer's version in place of `<python-version>`, such as `3.12`. The files gathered for Bravo get this download for Bravo's version. See Kit Wheel Folders And Manuals on [Closed Network](Closed-Network.md).

PowerShell:

```powershell
py -m pip download -d <wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: python-tds pyOpenSSL
```

Git Bash:

```bash
py -m pip download -d <wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: python-tds pyOpenSSL
```

The last line starts with `Successfully downloaded`. The folder then has a second `cffi` wheel, with that version in its name. `pip` shows `File was already downloaded` for each wheel the folder had.

### Platform Module Wheel

Where the platform team installs from the folder, build the platform module's wheel into it now. The folder then has the wheel when its files are gathered for Bravo. The module is the package `cm-kit-platform`, built from the `platform` folder of cm-kit's clone.

PowerShell:

```powershell
cd <kit-repository>
Remove-Item -Recurse -Force platform\build, platform\cm_kit_platform.egg-info -ErrorAction SilentlyContinue
py -m pip wheel .\platform --no-deps --wheel-dir <wheel-folder>
```

Git Bash:

```bash
cd <kit-repository>
rm -rf platform/build platform/cm_kit_platform.egg-info
py -m pip wheel ./platform --no-deps --wheel-dir <wheel-folder>
```

The build ends with `Successfully built cm-kit-platform`. You install it after cm-kit, under Platform Module.

### Folder Check

Check that the folder installs cm-kit with the packages it needs, from the folder alone. See Folder Check on [Package Source](Package-Source.md). The check's last line starts `Would install`. Check the folder again for each other Python version you downloaded for. See Other Python Version on [Package Source](Package-Source.md).

## ATC Wheel Folder

Do this on Alpha.

ATC goes onto a computer in three parts.

| Part | What it is |
| --- | --- |
| ATC's release, `<atc-release>` | ATC as its maker releases it |
| Your build of ATC, `<atc-build>` | That release with your fixes in it, built from `<atc-source>` at the release tag and the patches in `atc-patches` |
| Your additions | The command `atc-lab`, your report plugins, the store script, and the pipeline definitions, built from `<additions-clone>` |

Your build's wheel lists the packages ATC needs. The additions go into the same environment, since they run the ATC they find there. The rest of this section makes ATC's wheel folder, the folder pip reads each package from when a computer installs ATC.

Both builds read the additions' clone, and stop where it has a change of its own or its branch is behind the remote's. Commit or put away each change in `<additions-clone>`, and pull, before you start.

### Release Alone

A team that runs ATC's release as its maker ships it skips ATC Build Wheel. Copy the release's wheel, `atc-<atc-release>-py3-none-any.whl`, as ATC's makers publish it, into ATC's wheel folder. Then type `<atc-release>` in place of `<atc-build>` in the rest of this page's commands. `atc-lab version` then reads `ATC Version:` and `<atc-release>`. The release keeps ATC's defects that a build fixes, which the README of your additions lists. With an empty `patches` folder, the build under ATC Build Wheel shows `patches/ is empty: the build is the release, so take atc-<atc-release>-py3-none-any.whl as it is`, and writes no wheel.

### ATC Build Wheel

Build the wheel of your ATC build from your clone of ATC and the program's patches. Your fixes change ATC's own code, so they are patch files, kept in a repository of their own, `atc-patches`, apart from the additions. `<atc-source>` is your clone of ATC from ATC's GitLab, made under Clones on [Computer](Computer.md). `<patches-address>` is the address of the patches' repository.

#### Build Environment

Check your clone of ATC out at the release tag, then make the Python environment the build runs in, in the additions' clone. The environment then has the packages of that release. The build writes ATC's schema files with a Python that has the packages ATC needs. These commands read the names of those packages from ATC's `pyproject.toml` and install them in `.venv`. Do this once for the clone, and again after `.venv` was deleted or ATC's release changed.

PowerShell:

```powershell
git -C <atc-source> fetch --tags
git -C <atc-source> checkout v<atc-release>
cd <additions-clone>
py -<python-version> -m venv .venv
.venv\Scripts\python -c "import tomllib, pathlib; source = pathlib.Path(r'<atc-source>'); pathlib.Path('.venv/atc-requirements.txt').write_text(chr(10).join(tomllib.loads((source / 'pyproject.toml').read_text())['project']['dependencies']))"
.venv\Scripts\python -m pip install -r .venv\atc-requirements.txt
```

Git Bash:

```bash
git -C <atc-source> fetch --tags
git -C <atc-source> checkout v<atc-release>
cd <additions-clone>
py -<python-version> -m venv .venv
.venv/Scripts/python -c "import tomllib, pathlib; source = pathlib.Path(r'<atc-source>'); pathlib.Path('.venv/atc-requirements.txt').write_text(chr(10).join(tomllib.loads((source / 'pyproject.toml').read_text())['project']['dependencies']))"
.venv/Scripts/python -m pip install -r .venv/atc-requirements.txt
```

The install ends with `Successfully installed`, naming `pydantic` and `lxml` among the packages.

#### Patches

Clone the patches' repository into the additions' clone, as its `patches` folder. The additions' clone leaves that folder out of its own files, so the build sees a clean clone.

PowerShell:

```powershell
git clone <patches-address> <additions-clone>\patches
```

Git Bash:

```bash
git clone <patches-address> <additions-clone>/patches
```

Git shows `Cloning into` and the folder. Where the folder is there already, pull it instead, with `git -C <additions-clone>\patches pull --ff-only`, or `git -C <additions-clone>/patches pull --ff-only` in Git Bash.

#### Build

Build from your clone of ATC, which Build Environment checked out at the release tag. The build takes the clone's files at that tag into a folder of its own, applies each patch in the order the patches' `series` file gives, and writes the wheel into ATC's wheel folder. Your clone of ATC stays as it was.

PowerShell:

```powershell
cd <additions-clone>
New-Item -ItemType Directory -Force <atc-wheel-folder>
.venv\Scripts\python -m lab.assemble.build_atc --source <atc-source> --output <atc-wheel-folder>
```

Git Bash:

```bash
cd <additions-clone>
mkdir -p <atc-wheel-folder>
.venv/Scripts/python -m lab.assemble.build_atc --source <atc-source> --output <atc-wheel-folder>
```

The build shows `commit` and the additions' commit with `tip of main`, then `applied` and each patch's name. It ends with `built atc-<atc-build>-py3-none-any.whl with BUILD_COMMIT` and the commit.

### Additions Wheel

Build the wheel of your additions into ATC's wheel folder. The build writes the commit it was built from into the wheel, so `atc-lab version` names the additions' commit. Run the commands in the additions' clone, since the build is a module of the clone. The clone needs a clean working tree, and its branch at the tip of the remote's.

The second line deletes what the last build left in the clone, the folders `lab\build` and `lab\atc_additions.egg-info`. Git ignores both, so a pull leaves them as they were. A build that finds them puts their files into the wheel, such as a module the source dropped. The line also runs cleanly in a fresh clone.

PowerShell:

```powershell
cd <additions-clone>
Remove-Item -Recurse -Force lab\build, lab\atc_additions.egg-info -ErrorAction SilentlyContinue
py -m lab.assemble.build_additions --output <atc-wheel-folder>
```

Git Bash:

```bash
cd <additions-clone>
rm -rf lab/build lab/atc_additions.egg-info
py -m lab.assemble.build_additions --output <atc-wheel-folder>
```

The next prompt appears when the delete ends. The build shows `commit`, the additions' commit, and `tip of main`. It ends with `built`, the wheel's name, `with lab/BUILD_COMMIT`, and the commit. The build stops on a clone with a change of its own, or with its branch behind the remote's, and its first line says which. Commit or put away the change, pull, and build again.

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

Check that pip installs ATC from the wheel folder alone. With `--dry-run` the command leaves the computer as it was, and shows what it would install. Give the `--platform` and `--python-version` of the download.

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

Copy the wheel folders and the manual's folders from the arrival folder of the first transfer to the folders of the layout. The receiver checked the manifest's hash already. See Media on [Closed Network](Closed-Network.md). Each wheel folder goes to its folder of the layout, and each manual's folder goes where it is in cm-kit's clone on Alpha. The folder placeholders then fill the same on both domains.

PowerShell:

```powershell
Copy-Item -Recurse -Force <arrival-folder>\cm-wheels <wheel-folder>
Copy-Item -Recurse -Force <arrival-folder>\atc-wheels <atc-wheel-folder>
New-Item -ItemType Directory -Force <kit-repository>\core, <kit-repository>\platform, <kit-repository>\cmdb
Copy-Item -Recurse -Force <arrival-folder>\cm-kit-docs <kit-repository>\docs
Copy-Item -Recurse -Force <arrival-folder>\cm-kit-core-docs <kit-repository>\core\docs
Copy-Item -Recurse -Force <arrival-folder>\cm-kit-platform-docs <kit-repository>\platform\docs
Copy-Item -Recurse -Force <arrival-folder>\cm-kit-cmdb-docs <kit-repository>\cmdb\docs
```

Git Bash:

```bash
cp -r <arrival-folder>/cm-wheels <wheel-folder>
cp -r <arrival-folder>/atc-wheels <atc-wheel-folder>
mkdir -p <kit-repository>/core <kit-repository>/platform <kit-repository>/cmdb
cp -r <arrival-folder>/cm-kit-docs <kit-repository>/docs
cp -r <arrival-folder>/cm-kit-core-docs <kit-repository>/core/docs
cp -r <arrival-folder>/cm-kit-platform-docs <kit-repository>/platform/docs
cp -r <arrival-folder>/cm-kit-cmdb-docs <kit-repository>/cmdb/docs
```

`<wheel-folder>` and `<atc-wheel-folder>` then have the wheels of the transfer. `<kit-repository>\core\docs` and `<kit-repository>\cmdb\docs` each have `Manual.md` at their top, and `<kit-repository>\docs` has cm-kit's own pages.

## cm-kit

### Environment And Install

Make cm-kit's environment and install cm-kit and the CMDB module from its wheel folder. An environment is a folder with its own copy of Python, so each kit's install stays apart. `--no-index` tells `pip` to read the wheel folder and leave the network alone. `[cmdb]` adds the CMDB module, `cmdb-kit`, the module that keeps the CM database, at the same release. `pip` installs them and, from the same folder, `kit-core`, `python-tds`, and `pyOpenSSL` with the packages it brings. On a computer whose team does not keep the CM database, install `cm-kit` alone. The quotation marks keep Git Bash from reading the brackets.

PowerShell:

```powershell
py -m venv <kit-env>
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> "cm-kit[cmdb]"
<kit-env>\Scripts\cm --version
<kit-env>\Scripts\cm cmdb --version
```

Git Bash:

```bash
py -m venv <kit-env>
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> "cm-kit[cmdb]"
<kit-env>/Scripts/cm --version
<kit-env>/Scripts/cm cmdb --version
```

The install ends with a line that starts `Successfully installed` and names `cm-kit`, `cmdb-kit`, `kit-core`, `python-tds`, and `pyOpenSSL` with the packages it brings, each with its version. The last two commands show `cm` and `cmdb`, each with the release's version. Before that, `pip` shows `Looking in links:` with the wheel folder, and a `Processing` line for each wheel it takes from there. A computer off the network installs the same way, and its install ends at the `Successfully installed` line, since the `[notice]` lines come from the index. `pip` shows `Requirement already satisfied` for each package of an environment that has the kit already, and leaves the environment as it was. See Kit Install on [Upgrades](../Maintenance/Upgrades.md) to bring an environment to another version of the kit.

### Package Beside cm-kit

Install a package that adds a module to `cm` into cm-kit's environment, from its own wheel folder. Do this on the computers whose team uses the module alone. On the other computers, `cm --help` lists the modules it listed before, and `cm` runs as it did. `<package-wheel-folder>` is the folder of the package's wheel, and `<package>` is the package's name, such as `cm-kit-platform`.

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

Write your copy of this manual, so the setup pages show their commands with your folders. The workspace folder gets its settings file on [Workspaces](Workspaces.md). The kit fills each folder from the default folder layout, and the environment from its own. See [Folder Layout](../Reference/Folder-Layout.md). Where your folders are not the default ones, this first copy names the default ones. Type your own folders in their place until the workspace is started. Your folders go in the `manual` section of the settings file that [Workspaces](Workspaces.md) makes. See Missing Values on [Filled Manuals](Filled-Manuals.md).

`<workspace-folder>` is the folder you plan for cm-kit's workspace. The kit makes the folder where it is absent. Give the command by its full path, since the terminal has the kits' commands only after Kit Commands.

PowerShell:

```powershell
<kit-env>\Scripts\cm --workspace <workspace-folder> record manual <kit-repository>\docs
```

Git Bash:

```bash
<kit-env>/Scripts/cm --workspace <workspace-folder> record manual <kit-repository>/docs
```

The kit shows `No settings file in`, the folder, and `filled from the default folder layout`. It then shows the count of pages and blocks it filled, and the folder it wrote, `output\manual` in the workspace folder. Open this page in the copy, `Installation\Kits.md` there, and go on from ATC.

Fill the manual again once the workspace is started, so the copy has the settings file's values. See [Filled Manuals](Filled-Manuals.md).

## ATC

Install your ATC build with the packages it needs, then your additions with `pre-commit`, into ATC's environment. Your build's wheel lists the same packages as ATC's release wheel, so the install takes your build's wheel alone. ATC's environment is apart from `.venv` in the additions' clone, which has only what the build needs.

First list the folder's ATC wheels, and read your values from their names. `<atc-build>` is the highest version with a `+`. `<additions-package>` is the other file that starts with `atc`, up to its first `-`.

Delete an environment that is at `<atc-env>` from a past install before installing. An additions package from that install, under another name, puts its files in the same place.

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

Do this on the computers of the platform team alone, after cm-kit. The platform module adds the commands `cm platform list` and `cm platform show`, which read the platform's baselines. Install the package `cm-kit-platform` into cm-kit's environment from cm-kit's wheel folder. Its wheel went into that folder under Platform Module Wheel on Alpha, and arrives in it on Bravo.

PowerShell:

```powershell
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> cm-kit-platform
<kit-env>\Scripts\cm --help
```

Git Bash:

```bash
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> cm-kit-platform
<kit-env>/Scripts/cm --help
```

The install ends with `Successfully installed`, and names `cm-kit-platform` and `cmdb-kit`, each with its version, since the platform module requires the CMDB module of its release. `cm --help` lists the module `platform` with `cm-kit-platform` and its version, and lists `cm platform list` and `cm platform show` among the commands. A workspace pins the module with the kit once you upgrade it. See Workspace Upgrade on [Upgrades](../Maintenance/Upgrades.md). The module's settings are on [Platform](../Configuration/Platform.md).

## Service Account Environments

Where the kits run under a service account, such as for the scheduled checks, make cm-kit's and ATC's environments from a Python installed for all users. Do this in place of the installs under cm-kit and ATC. An environment runs the Python it was made from. An environment made with `py` from a Python installed for your account alone runs a Python under your account's folder, which the service account cannot open. A scheduled run then ends with result 2, and the reports folder keeps the files it had. See Installers on [Computer](Computer.md) for the install for all users.

`<all-users-python>` is the `python.exe` of the install for all users, such as `C:\Python314\python.exe`. In Git Bash, write it with forward slashes, such as `/c/Python314/python.exe`. `--clear` deletes what the environment had, so each install starts from a fresh environment.

PowerShell:

```powershell
<all-users-python> -m venv --clear <kit-env>
<kit-env>\Scripts\python -m pip install --no-index --find-links <wheel-folder> "cm-kit[cmdb]"
<all-users-python> -m venv --clear <atc-env>
<atc-env>\Scripts\python -m pip install --no-index --find-links <atc-wheel-folder> "<atc-wheel-folder>\atc-<atc-build>-py3-none-any.whl"
<atc-env>\Scripts\python -m pip install --no-index --find-links <atc-wheel-folder> <additions-package> pre-commit
```

Git Bash:

```bash
<all-users-python> -m venv --clear <kit-env>
<kit-env>/Scripts/python -m pip install --no-index --find-links <wheel-folder> "cm-kit[cmdb]"
<all-users-python> -m venv --clear <atc-env>
<atc-env>/Scripts/python -m pip install --no-index --find-links <atc-wheel-folder> "<atc-wheel-folder>/atc-<atc-build>-py3-none-any.whl"
<atc-env>/Scripts/python -m pip install --no-index --find-links <atc-wheel-folder> <additions-package> pre-commit
```

Close each window that runs a kit before you start, since a running kit keeps its environment's `python.exe` in use. Each install ends with `Successfully installed` and names its kit, as under cm-kit and ATC.

`--clear` also deletes the platform module from cm-kit's environment. On the computers of the platform team, install it again.

PowerShell:

```powershell
<kit-env>\Scripts\python -m pip install --no-index --find-links <wheel-folder> cm-kit-platform
```

Git Bash:

```bash
<kit-env>/Scripts/python -m pip install --no-index --find-links <wheel-folder> cm-kit-platform
```

The install ends with `Successfully installed` and names `cm-kit-platform`. Then check the Python an environment runs.

PowerShell:

```powershell
Get-Content <kit-env>\pyvenv.cfg
```

Git Bash:

```bash
cat <kit-env>/pyvenv.cfg
```

The `home` line names the folder of the install for all users, such as `C:\Python314`, and the `command` line shows the command that made the environment.

## Kit Commands

### Profile Functions

Give each terminal the kits' commands: `cm` from cm-kit's environment, and `atc` and `atc-lab` from ATC's. Each command runs from its environment by its full path, so the environments stay off the terminal's path, and `python` and `pip` in the terminal are your own Python's. Python's documentation of `venv` says a script installed in an environment runs without activating it. Put the lines in your PowerShell profile for every window, the file `$PROFILE.CurrentUserAllHosts` names, `profile.ps1` in `Documents\WindowsPowerShell`, or in `~/.bashrc` for Git Bash, and each window you open has them. Every PowerShell window reads that file, the editor's terminal included, where the file `$PROFILE` alone names is read by the console window alone. Its folder can be missing, as on a computer whose Documents folder is in OneDrive. Make the file and its folder where they are missing, then open the file. The first line leaves a file that is there as it is.

PowerShell:

```powershell
if (-not (Test-Path $PROFILE.CurrentUserAllHosts)) { New-Item -ItemType File -Force -Path $PROFILE.CurrentUserAllHosts }
$PROFILE.CurrentUserAllHosts
notepad $PROFILE.CurrentUserAllHosts
```

The second line shows the file's path, `profile.ps1` in your Documents folder's `WindowsPowerShell` folder, which can be in OneDrive. Type these lines in the file, and save it.

PowerShell:

```powershell
function cm { & '<kit-env>\Scripts\cm.exe' @args }
function atc { & '<atc-env>\Scripts\atc.exe' @args }
function atc-lab { & '<atc-env>\Scripts\atc-lab.exe' @args }
```

Git Bash:

```bash
cm() { "<kit-env>/Scripts/cm.exe" "$@"; }
atc() { "<atc-env>/Scripts/atc.exe" "$@"; }
atc-lab() { "<atc-env>/Scripts/atc-lab.exe" "$@"; }
```

Git Bash reads `~/.bash_profile` when a window opens. Where that file is missing, make it with the line `if [ -f ~/.bashrc ]; then . ~/.bashrc; fi`, so it reads `~/.bashrc`.

A window opened afterward shows the version for `cm --version`. In the window you are in, load the profile with `. $PROFILE.CurrentUserAllHosts` in PowerShell, or `. ~/.bashrc` in Git Bash. Git runs ATC's check at each commit, also from a program that reads no profile, such as an editor. So put ATC's environment on your account's path too, on each computer you commit from, before the first commit to a repository ATC checks. See Account Path on [ATC](../Configuration/ATC.md).

### Window For Each Kit

Each kit's commands run in their own folder. `cm` runs in cm-kit's workspace folder, and `cm cmdb` runs there too. The workspace's settings file goes in that folder on [Workspaces](Workspaces.md). `atc` and `atc-lab` run in the additions' clone. cm-kit's clone, `<kit-repository>`, has the source and the manual, and the kits' commands run in the folders above. A window for each kit keeps each in its folder. Where your profile has the kits' commands, each window has them. ATC reads its files as UTF-8 only where `PYTHONUTF8` is set to 1, so set it in ATC's window.

In the first window, go to cm-kit's workspace.

PowerShell:

```powershell
Set-Location <workspace-folder>
```

Git Bash:

```bash
cd <workspace-folder>
```

In the second window, set `PYTHONUTF8` and go to the additions' clone.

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

The next prompt appears when each command ends. Where the build agent runs by hand, not as a service, start it in a window of its own and leave the window open while builds run. See [Build Agent](../Configuration/Build-Agent.md).

## Examples

On Nov 29, 2026, the steps ran at cm-kit 0.19.1 and additions 0.2.16 into folders and environments made for the run, apart from the system's under `C:\cm\env` and `C:\cm\kits`. The window cleared `CM_WORKSPACE`, since a kit hands its commands to the workspace that variable names, which was pinned to 0.18.0. cm-kit Wheel Folder, in PowerShell, ended with `Successfully built cm-kit`, `kit-core`, and `cmdb-kit`, and the download with `Successfully downloaded python-tds pyOpenSSL cryptography cffi pycparser`. The install showed `Looking in links:` and the run's wheel folder, then these lines.

```text
Successfully installed cffi-2.1.1 cm-kit-0.19.1 cmdb-kit-0.19.1 cryptography-50.0.2 kit-core-0.19.1 pyOpenSSL-26.4.0 pycparser-3.12 python-tds-1.17.1
cm 0.19.1
cmdb 0.19.1
```

In Git Bash, `cm-kit` alone installed the same packages but `cmdb-kit`. `cm cmdb --version` then showed `The CMDB module is not installed` and exited 2. The platform module's install into that environment named `cm-kit-platform-0.19.1 cmdb-kit-0.19.1`, and `cm --help` listed `cmdb` and `platform` among the modules.

Additions Wheel ran in the additions' clone `C:\cm\kits\atcv1`, at main, in PowerShell and in Git Bash, each into a folder of its own.

```text
commit 3c2e7974d052d5b496b32d151fb7c22b2dc3d1d6, tip of main
built atc_additions-0.2.16-py3-none-any.whl with lab/BUILD_COMMIT 3c2e7974d052d5b496b32d151fb7c22b2dc3d1d6
```

ATC's wheel folder took that wheel and the `atc-6.14.0+local.1` wheel of ATC Build Wheel. Packages, for Python 3.14, brought the folder to 58 wheels. The trial's `Would install` line named `atc-6.14.0+local.1`, `atc-additions-0.2.16`, and `pre_commit-4.7.0` among the packages. ATC's two installs, in PowerShell, ended with `Successfully installed`, naming `atc-6.14.0+local.1`, then `atc_additions-0.2.16` and `pre-commit-4.7.0`. With both environments' `Scripts` folders on the path, Check showed these lines in PowerShell and in Git Bash. ATC's banner followed, then its line that ends `ATC Version: 6.14.0+local.1`.

```text
cm 0.19.1
cmdb 0.19.1
atc-additions 0.2.16
commit 3c2e7974d052d5b496b32d151fb7c22b2dc3d1d6
ATC 6.14.0+local.1
```

`atc-lab version` showed the same lines with zero `atc` programs on the path, and with the system's ATC 6.13.0 ahead on the path, since it runs the `atc` of its own environment. With Git off the path too, it stopped with `ImportError: Failed to initialize: Bad git executable.`

ATC Build Wheel ran on Nov 28, 2026, in the additions' clone `C:\cm\kits\atcv1` at additions 0.2.16. ATC's GitLab is out of this computer's reach, so a Git repository made from the 6.14.0 release zip and tagged `v6.14.0` stood in for the clone of ATC. Build Environment's install found each package in place. Patches cloned `atc-patches` into `patches`, and `git status` then listed zero files, since the additions' own files leave that folder out. The build ran in PowerShell, then in Git Bash, each into a folder of its own:

```text
commit 3c2e7974d052d5b496b32d151fb7c22b2dc3d1d6, tip of main
applied 0001-Parse-the-documented-tag-filter-and-stop-a-report-wh.patch
applied 0002-Write-the-quality-gate-results.patch
built atc-6.14.0+local.1-py3-none-any.whl with BUILD_COMMIT 3c2e7974d052d5b496b32d151fb7c22b2dc3d1d6
```

Each of the wheel's files matched, byte for byte, those of the `atc-6.14.0+local.1` wheel in `C:\cm\kits\atc-wheels`, built on Nov 27 from the release archive. `BUILD_COMMIT` and its line in `RECORD` differed, since each names the commit its build came from.

`py -m venv` ran on the system's cm-kit and CMDB environments as they were, in PowerShell and in Git Bash. It exited 0 and left each environment's packages in it. The install that followed showed `Looking in links:`, a `Requirement already satisfied` line for each package, and the kit's version. A window of the system had cm-kit running at the time, so `py -m venv` on cm-kit's environment also showed a line about the environment's `python.exe`, and left the file as it was.

```text
Unable to copy 'C:\\Users\\<windows-account>\\AppData\\Local\\Python\\pythoncore-3.14-64\\Lib\\venv\\scripts\\nt\\venvlauncher.exe' to 'C:\\cm\\env\\kit-env\\Scripts\\python.exe'
```

Wheel Folders On Bravo ran with `C:\cm\transfer\bravo\first` as the arrival folder, and with the wheel folders under `C:\cm\transfer\bravo\kits`. Each manual's folder then had `Manual.md` at its top.

The scheduled checks run under a service account. Their first run ended with result 2, and the reports folder kept the files it had, since the environments under `C:\cm\env` were made from the Python of the signed-in account. Service Account Environments made the environments again from `C:\Python314\python.exe` and installed them from the wheel folders. They then had cm-kit 0.4.0, the CMDB module 0.3.0, ATC 6.13.0+local.2, and the additions 0.2.10, and the next run wrote its reports. cm-kit's environment then read as follows.

```text
home = C:\Python314
include-system-site-packages = false
version = 3.14.3
executable = C:\Python314\python.exe
command = C:\Python314\python.exe -m venv --clear C:\cm\env\kit-env
```

For First Filled Manual, the system's second workspace folder, `C:\cm\projects\proto-workspace`, was moved out of the way, which left its path free. The command by its full path, in PowerShell and then in Git Bash, made the folder and filled the copy.

```text
No settings file in C:\cm\projects\proto-workspace; filled from the default folder layout
Manual filled: 85 pages, 194 blocks with your values
Values unused: none
...
Folder: C:\cm\projects\proto-workspace\output\manual
```

Each exited 0. The copy's Workspaces page still showed `<workspace-folder>` and `<network>`, which the settings file gives once the workspace is started. The folder the command made was then deleted, and the workspace moved back.

## Check

### cm-kit's Window

Clear `CM_WORKSPACE` in the window, then check cm-kit and the CMDB module. Where the variable names a workspace that pins another cm-kit version, `cm` hands `cm cmdb` to that version.

PowerShell:

```powershell
$env:CM_WORKSPACE = $null
cm --version
cm cmdb --version
```

Git Bash:

```bash
unset CM_WORKSPACE
cm --version
cm cmdb --version
```

`cm --version` shows `cm` and the kit's version. `cm cmdb --version` shows `cmdb` and the kit's version.

### ATC's Window

Check ATC and your additions.

PowerShell:

```powershell
atc-lab version
```

Git Bash:

```bash
atc-lab version
```

`atc-lab version` shows `atc-additions` and your additions' version, `commit` and the commit the wheel was built from, and `ATC` and your `<atc-build>`. It then runs ATC's own `atc version`, which ends with `ATC Version:` and your `<atc-build>`. Build the wheel folders again when a clone changes. See [Upgrades](../Maintenance/Upgrades.md). A wheel built before a module was added installs the commands of that build, and `cm --help` lists the modules of that build alone.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `<package> <version> works with cm-kit <range>; this is cm-kit <version>, so cm leaves out its module` | The package states cm-kit versions that leave out the installed one | Install the package's release for your cm-kit, or bring cm-kit to a version the package takes. See Package Beside cm-kit |
| `<package> names its module <name>, which is cm-kit's own; cm leaves it out` | The package's module takes the name of a module cm-kit has | Ask the package's maintainer for a release with another name, and uninstall the package until then |
| `invalid choice: 'platform'` | The platform module is not installed in the environment `cm` runs from | Install it there. See Platform Module |
| `<package> could not be loaded:` and an error | The package's code failed as `cm` read it | Uninstall the package, and give the error to its maintainer |
| `No matching distribution found for setuptools` | The build fetches `setuptools` from a package index, and the computer is cut off from the one pip names | Add `--index-url <index-address>` to the build command |
| `Directory '.' is not installable` | The terminal is in another folder than the clone | Go to the clone and build again |
| `No module named 'lab'`, after `lab.assemble.build_additions` | The terminal is in another folder than the additions' clone | Go to `<additions-clone>` and build again |
| `The CMDB module is not installed`, after `cm cmdb` | cm-kit was installed alone, without `[cmdb]` | Install `"cm-kit[cmdb]"` from the wheel folder, as Environment And Install gives |
| `either --no-deps must be set, or --only-binary=:all: must be set` | A download command lacks `--only-binary=:all:` | Run the download again as the step gives it |
| `[WinError 5] Access is denied`, naming `cm_kit.egg-info` | The last build left the folder, and Windows refuses a write over a file in it | Run the step from its first line, which deletes the folder. Close the terminal or editor that has the clone open when the delete says a file is in use |
| `the clone at`, the folder, `is at`, a tag or commit, and `check out v<atc-release>` | Your clone of ATC is checked out at another tag or commit | Fetch the tags and check out `v<atc-release>` in `<atc-source>`, then build again |
| `is not a git clone of ATC`, after the folder | `--source` names a folder that is not a clone of ATC | Give the folder of your clone of ATC |
| `changes no commit holds:`, then a file or folder | The additions' clone has a change of its own, or a file its own files leave out | Commit or put away the change, and build again |
| `does not apply to`, after a patch's name, then a file | The patches do not fit your clone at that tag | Pull the patches, and check that `<atc-source>` is at `v<atc-release>` |
| `No matching distribution found for`, then a package's name | The folder lacks that package for the computer's system or Python version, or the name typed is not the folder's | List the folder again, or download the package under Packages |
| `is not a supported wheel on this platform` | The folder was made for another system or Python version | Use a computer and a Python version the folder was made for, or make a folder for them |
| `Could not find a version that satisfies the requirement cm-kit` | cm-kit's wheel is missing from `<wheel-folder>` | Copy the wheel there, or correct the folder in the command |
| `No matching distribution found for cmdb-kit` | The CMDB module's wheel is missing from `<wheel-folder>` | Build the wheels into the folder again under cm-kit Wheel Folder |
| `No matching distribution found for python-tds`, or for `pyOpenSSL`, `cryptography`, or `cffi` | A kit's wheel folder lacks the wheel of that package, or has it for another Python version | Download the packages into that folder, on a computer with the same Python version. See cm-kit Wheel Folder. |
| `atc-lab version` shows `ATC Version:` and `<atc-release>`, ending at the release number, such as `6.14.0` | ATC's release wheel went into the environment in place of your build's | Do ATC again from its first line, with your build's wheel in the first install command |
| `cm cmdb --version` shows another version than `cm --version` | `CM_WORKSPACE` names a workspace that pins another cm-kit version, and `cm` ran that version | Clear `CM_WORKSPACE` in the window, and check again. See Check |
| `runs cm-kit`, a version, and `whose environment is not built. Run cm workspace environment`, after `cm cmdb --version` | `CM_WORKSPACE` names a workspace that pins another cm-kit version, whose environment is not built | Clear `CM_WORKSPACE` in the window, and check again. See Check |
| `cm` not found, or `The term 'cm' is not recognized` | The window has no profile functions, or was open before you added them | Load the profile, or open another window. See Kit Commands. |
| `No suitable Python runtime found`, after `py` | The versions `py --list` shows leave out the one asked for | Install the Python version ATC's wheel folder was made for |
| `ERROR: Could not find a version that satisfies the requirement`, then `<additions-package>` and `(from versions: none)` | The additions' name typed is not the one in the folder, such as `atc_additions` for a folder with `atc_program_additions` | Type the name. See ATC. |
| `ERROR: Could not find a version that satisfies the requirement`, then another package's name | The wheel folder lacks that package, or lacks it for your Python version and system, such as a folder of `win_amd64` wheels installed from WSL | Use a computer and a Python version the folder was made for, or make a folder for them |
| `ERROR: Could not install packages due to an OSError: [Errno 2] No such file or directory`, then a wheel's name | The wheel file named in the command is not in the folder, or a version in its name is mistyped | List the folder, and type `<atc-release>` and `<atc-build>` as the file names have them |
| `ImportError: Failed to initialize: Bad git executable.`, after `atc-lab` | Git is not on the path in this window, and ATC reads the repository with it | Put Git's folder on the path, or open a window where `git --version` answers. See Programs on [Computer](Computer.md) |
| `The installed ATC is`, then a version, `and lab/ATC_VERSION names` another | The environment has an ATC of another release than your additions name | Make the environment again, and install from one folder. See ATC. |
| `Unable to copy`, then `venvlauncher.exe` and the environment's `python.exe`, from `py -m venv` | The environment was there already, and a program of it is running, such as a kit in another window | Leave the environment as it is, since its packages stay. To make it again, close the windows that run the kit, delete the environment's folder, and run the step again |
| A scheduled run under the service account ends with result 2, and the reports folder keeps the files it had, while the script runs in your own window | The environments were made from a Python installed for your account alone, which the service account cannot open | Make the environments again from a Python installed for all users. See Service Account Environments. |
| `WARNING: Location`, then the folder, then `is ignored: it is either a non-existing path` | The folder after `--find-links` is mistyped, or its drive is not open | Correct the folder in the command |
