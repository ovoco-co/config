# Add ATC To A Repository

Give a repository its ATC configuration file and its folders, and run ATC on it by hand from your own computer, before a pipeline runs it. The pipeline engineer does this once for a repository. [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md) then puts the same commands in the build, and [ATC Configuration](../Reference/ATC-Configuration.md) describes each line of the file.

## Prerequisites

- Python 3.12 or later and Git on your computer. Where the repository keeps files with Git Large File Storage and the server has the pointer files alone, tell Git to fetch no large file before you switch branches in the clone, as [Server Connection Faults](../Reference/Server-Connection-Faults.md) gives under Large Files.
- The ATC wheel folder on your computer, built for its operating system and its Python version. Wheel Folder below says how the folder is built and checked.
- A clone of the repository, with `Contribute` and `Create branch` on it, and a credential for the push, as [Server Connection Faults](../Reference/Server-Connection-Faults.md) gives under Token For Git. Send The Configuration By Pull Request pushes a branch and opens a pull request, which needs `Contribute to pull requests` too.
- The names of the folders the developers keep, or plan to keep, their requirement files, design files, code, and test files in. [ATC Artifacts](../Reference/ATC-Artifacts.md) describes those files, and [Write The ATC Files For A Change](Write-The-ATC-Files-For-A-Change.md) is the developer's page for writing them.

## ATC Parts

ATC goes onto a computer or a build agent as three parts, in this order.

| Part | What it is |
| --- | --- |
| ATC's release | ATC as its maker releases it, with the packages it needs. `<atc-release>` is its version, such as `6.13.0` |
| Your build of ATC | That release with your fix in it. `<atc-build>` is its version, such as `6.13.0+local.2` |
| Your additions | The command `atc-lab`, your report plugins, the store script, and the pipeline definitions |

The order matters. The release brings the packages ATC needs. Your build then replaces the release's own files and brings no package. The additions go in last, into the same environment, since they run the ATC they find there.

The commands below write `atc_additions` for the additions' package, `+local.2` for your build's version, and `additions scripts:` for the last line the install prints. The notes that come with your additions give your own names for these. Write yours in their place.

Install the release from its wheel file by name. A command that asks for `atc==<atc-release>` from a folder with both ATC wheels gets your build alone, and `pip` skips the release.

## Wheel Folder

[Install ATC With The Additions](Install-ATC-With-The-Additions.md) gives the whole process in one place, from making the folder to checking an install. The steps below make the folder.

The wheel folder has the two ATC wheels, the wheel of your additions, and a wheel for each package they need. It is built on a computer that reaches a package index, and checked there. The packages ATC needs differ by operating system and by Python version, so build one folder for the Linux agents and one for the Windows computers.

The build needs Bash, Git, and Python on the building computer. It also needs a clone of the repository of your additions, set up as that repository's own notes say, and your copy of ATC's source code with the tags of the release and of your build. `<additions-clone>` is the top of that clone, `<atc-source>` is the copy of the source code, and `<atc-wheel-folder>` is the folder to fill.

### Build The ATC Wheels

In `<additions-clone>`, build the two ATC wheels, each into a folder of its own, and copy both into the wheel folder. The build script names the wheel it built by looking in its output folder, so give it an empty one each time. On Windows, run the build script in the Bash that Git for Windows installs. The build writes ATC's schema files with the Python of the environment `.venv` in `<additions-clone>`, which [Install ATC With The Additions](Install-ATC-With-The-Additions.md) makes under Make The Build Environment, with the setting that lets Git on Windows write long file names. In PowerShell, the first line names that Python for the build, and the second turns the backslashes of `<atc-source>` into forward slashes, since the Bash the command starts reads a backslash as an escape and drops it.

PowerShell:

```powershell
$env:SCHEMA_PYTHON = (Resolve-Path .venv\Scripts\python.exe).Path -replace '\\', '/'
$source = '<atc-source>' -replace '\\', '/'
& 'C:\Program Files\Git\bin\bash.exe' -c "ATC_VERSION=<atc-release> lab/assemble/build_atc_wheel.sh '$source' release-wheel"
& 'C:\Program Files\Git\bin\bash.exe' -c "ATC_VERSION=<atc-build> lab/assemble/build_atc_wheel.sh '$source' build-wheel"
Copy-Item release-wheel\atc-*.whl, build-wheel\atc-*.whl <atc-wheel-folder>
```

Bash:

```bash
ATC_VERSION=<atc-release> lab/assemble/build_atc_wheel.sh <atc-source> release-wheel
ATC_VERSION=<atc-build> lab/assemble/build_atc_wheel.sh <atc-source> build-wheel
cp release-wheel/atc-*.whl build-wheel/atc-*.whl <atc-wheel-folder>
```

Each build ends with a line that starts `OK: atc-`, names the wheel, and says it has the schema files and the package data files.

### Build The Additions Wheel

Build the wheel of your additions into the wheel folder.

PowerShell:

```powershell
py -m pip wheel --no-deps -w <atc-wheel-folder> ./lab
```

Bash:

```bash
python3 -m pip wheel --no-deps -w <atc-wheel-folder> ./lab
```

The last line starts with `Successfully built atc-additions`.

### Download The Packages

Download the packages ATC's release needs, and `pre-commit`, which the developers' workstation check uses. `--only-binary=:all:` takes wheels alone, since a package's source archive needs build tools and a package index to install. Run this pair for a folder that goes to computers with the operating system and the Python version of the building computer.

PowerShell:

```powershell
py -m pip download -d <atc-wheel-folder> --only-binary=:all: <atc-wheel-folder>\atc-<atc-release>-py3-none-any.whl pre-commit
```

Bash:

```bash
python3 -m pip download -d <atc-wheel-folder> --only-binary=:all: <atc-wheel-folder>/atc-<atc-release>-py3-none-any.whl pre-commit
```

Run this pair in place of it for a folder that goes to Windows computers, from a building computer of any kind. `<python-version>` is the Python version of those computers, such as `3.14`.

PowerShell:

```powershell
py -m pip download -d <atc-wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: <atc-wheel-folder>\atc-<atc-release>-py3-none-any.whl pre-commit
```

Bash:

```bash
python3 -m pip download -d <atc-wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: <atc-wheel-folder>/atc-<atc-release>-py3-none-any.whl pre-commit
```

The last line starts with `Successfully downloaded`.

### Try The Install Without An Index

Check that the folder installs with no package index. With `--dry-run` the command installs no file. It only works out what it would install, and prints that. For a Windows folder checked on another kind of computer, add the options `--platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all:` after `--no-index`.

PowerShell:

```powershell
py -m pip install --dry-run --ignore-installed --no-index --find-links <atc-wheel-folder> <atc-wheel-folder>\atc-<atc-release>-py3-none-any.whl atc_additions pre-commit
```

Bash:

```bash
python3 -m pip install --dry-run --ignore-installed --no-index --find-links <atc-wheel-folder> <atc-wheel-folder>/atc-<atc-release>-py3-none-any.whl atc_additions pre-commit
```

The last line starts with `Would install` and names `atc-6.13.0`, `atc-additions-0.1.0`, and `pre_commit-4.7.0` among the packages, with the versions your folder has. A folder you fill a second time can have two versions of a package, where the index has a newer one since. `pip` takes the newest, and the older file does no harm. A folder that lacks a wheel ends with `No matching distribution found for` and the package's name. Download that package and check again.

### Confirm Your Build

Check that the folder has your build.

PowerShell:

```powershell
py -m pip install --dry-run --ignore-installed --no-deps --no-index <atc-wheel-folder>\atc-<atc-build>-py3-none-any.whl
```

Bash:

```bash
python3 -m pip install --dry-run --ignore-installed --no-deps --no-index <atc-wheel-folder>/atc-<atc-build>-py3-none-any.whl
```

The last line is `Would install atc-6.13.0+local.2`, with your build's version.

### Copy The Folder To Its Computer

Take the whole folder to the computer or the agent that installs from it. Put the developers' copy on a share they reach, one folder for Windows and one for Linux, and tell them the path. On a network apart from this one, the folder goes as a transfer, which [Request And Record A Transfer](Request-And-Record-A-Transfer.md) covers.

## Steps

### Install ATC

Install ATC into an environment on this computer, as the Install part of [Install ATC With The Additions](Install-ATC-With-The-Additions.md) gives, from List The Wheel Folder to Install The Wheels. `<atc-env>` is the environment's folder, such as `atc-env` in your home folder. Where [Set Up ATC On Your Workstation](Set-Up-ATC-On-Your-Workstation.md) is done on this computer, ATC is installed already, in `.atc` in your clone, so use that folder as `<atc-env>`.

### Activate The Environment

Activate the environment in the terminal you work in, which puts its `Scripts` or `bin` folder on the path. In PowerShell, also set `PYTHONUTF8`. ATC prints a check mark in the summary of `validate`. Without the variable, Windows PowerShell cannot write the mark to a pipe or a file, and `validate` then ends with `UnicodeEncodeError` and exit code 1.

PowerShell:

```powershell
<atc-env>\Scripts\Activate.ps1
$env:PYTHONUTF8 = '1'
```

Bash:

```bash
source <atc-env>/bin/activate
```

The prompt gains the environment's name in brackets. Do this again in a terminal you open later.

### Print The Version

Print the version.

PowerShell:

```powershell
atc-lab version
```

Bash:

```bash
atc-lab version
```

ATC prints its name in large letters. The last line starts with three asterisks, and after them it reads as below. A version without the part after the plus sign means your build is missing, so install it again, as [Install ATC With The Additions](Install-ATC-With-The-Additions.md) gives under Install The Wheels.

```text
ATC Version: 6.13.0+local.2
```

### Make The Feature Branch

Make a Feature for this work and a branch named by its id, as [Make A Feature And A Branch For A Setup Change](Make-A-Feature-And-A-Branch-For-A-Setup-Change.md) gives. Run each later command from the top of the clone, since ATC reads its folders and the commit from the folder it runs in.

### Make The Folders

Make the folders that are missing. These are the folders the example configuration reads. Keep the names your repository has, and write those names in the configuration under Write The Configuration. Git keeps no empty folder, so a folder reaches the server with its first file.

| Folder | Files | Read by |
| --- | --- | --- |
| `high_level_requirements` | Requirement files, whose names end in `.req.md` | `pre_build` |
| `low_level_requirements` | Requirement files | `pre_build` |
| `design_elements` | Design element files | `pre_build` |
| `source_code` | The code, with its trace comments | `pre_build` |
| `test_cases` | Test case files, whose names end in `.tc.md` | `pre_build` |
| `test_procedures` | Test procedure files, whose names end in `.tpw.json` | `pre_build` |
| `test_results` | The JUnit XML files a test run writes | `post_build` |

PowerShell:

```powershell
New-Item -ItemType Directory -Force high_level_requirements, low_level_requirements, design_elements, source_code, test_cases, test_procedures, test_results
```

Bash:

```bash
mkdir -p high_level_requirements low_level_requirements design_elements source_code test_cases test_procedures test_results
```

PowerShell lists the folders it made. Bash prints no line.

### Write The Configuration

Make a file named `atc_config.yaml` at the top of the clone. Copy the example under Complete Example on [ATC Configuration](../Reference/ATC-Configuration.md) into it, and change these lines.

| Line | Value to type |
| --- | --- |
| `project` | The project's name. ATC writes each run under a folder of this name |
| `team` | A short name for the team. ATC starts each export file's name with it, so choose it once |
| Each `directory_paths` | The folder in your repository, written from the top of the clone, as in `./source_code` |
| `filename_regex` and `function_regex` under `source_code` | The patterns for your language. The example's are for C# |
| `allowable_tags` | The tags your developers write in their trace comments and test files |

Keep the entry of each artifact type the developers keep files of, or plan to, as the Prerequisites name their folders, and remove the entry of a type they will not write. Where the repository has an `atc_config.yaml` already, compare it with the Complete Example and bring its `metadata`, `command_data`, and `generic.custom` sections to the example's form. Leave `build_id`, `pipeline_id`, and `branch` out of `command_data`, since the command line gives them.

### Ignore The Output Folder

Add the output folder to the repository's `.gitignore` file, so a run's output stays out of a commit.

PowerShell:

```powershell
Add-Content .gitignore 'atc_output/'
```

Bash:

```bash
echo 'atc_output/' >> .gitignore
```

The command prints no line.

### Validate The Configuration

Check the configuration. `<branch>` is the branch you are on. `hand-1` is a build identifier you make up for a run by hand, and `1` stands for the pipeline's identifier, which is a whole number. Where the repository keeps report plugins of its own under a `plugins` folder, set `PYTHONPATH` to the top of the clone first, as the pipeline does, or the check refuses the plugin's id.

PowerShell:

```powershell
$env:PYTHONPATH = "$PWD"
```

Bash:

```bash
export PYTHONPATH="$PWD"
```

The command prints no line. Then run the check.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -b <branch> -i hand-1 -p 1 validate
```

Bash:

```bash
atc-lab -c atc_config.yaml -b <branch> -i hand-1 -p 1 validate
```

ATC prints a summary with a check mark beside each quality gate and each plugin. The example configuration ends this way.

```text
  [generic.custom]
    ✅ Plugin 'ADO gate status' configured

  Issues to address: 0
  Plugins configured: 12
============================================================
```

`validate` reads the file and runs no plugin. It does not look for the folders, so a mistyped folder passes here and shows under Read The Artifacts.

### Read The Artifacts

Read the files that are there before a build.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -b <branch> -i hand-1 -p 1 pre_build
```

Bash:

```bash
atc-lab -c atc_config.yaml -b <branch> -i hand-1 -p 1 pre_build
```

The log has one `discovered` line for a plugin, with the count of files it found. The lines read like these, with your folders and counts.

```text
INFO: Plugin 'Markdown design elements' discovered 1 DESIGN_ELEMENTS artifact file(s) in ['./design_elements'].
INFO: Plugin 'Markdown high level requirements' discovered 1 REQUIREMENTS artifact file(s) in ['./high_level_requirements'].
INFO: Plugin 'Markdown low level requirements' discovered 2 REQUIREMENTS artifact file(s) in ['./low_level_requirements'].
INFO: Plugin 'CSharp trace comments' discovered 1 SOURCE_CODE artifact file(s) in ['./source_code'].
INFO: Plugin 'Markdown test cases' discovered 2 TEST_CASES artifact file(s) in ['./test_cases'].
INFO: Plugin 'JSON test procedures' discovered 2 TEST_PROCEDURES artifact file(s) in ['./test_procedures'].
```

The last line has `Finished adapting pre-build artifacts.` with a row of asterisks on each side. For a folder that is empty, missing, or mistyped, ATC prints the warning `did not extract any artifacts. Skipping it` and still exits 0. Compare each count with the files the folder has.

The warnings that start `There appear to be no plugins configured for` name the artifact types the configuration leaves out. ATC goes on past them.

### Check The Quality Gates

Work out the trace measures, write the reports, and check the quality gates. `--skip_publish` stops ATC from sending the measures to a metrics service.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -b <branch> -i hand-1 -p 1 post_build --skip_publish
$LASTEXITCODE
```

Bash:

```bash
atc-lab -c atc_config.yaml -b <branch> -i hand-1 -p 1 post_build --skip_publish
echo $?
```

The log ends with one line for a quality gate, then a line from `atc-lab`, then the exit code.

```text
INFO: The unique ID quality gate passed!
INFO: The orphan count quality gate passed!
INFO: The ALL tests passing percentage quality gate passed!
Added the commit to 1 CSV reports.
0
```

With no file in `test_results`, ATC prints `found zero total tests for specified type ALL` above the last gate's line, and the gate passes.

### Send The Configuration By Pull Request

Commit `atc_config.yaml`, `.gitignore`, and the folders that have files, push the branch, and open a pull request into the integration branch, as [Branch And Open A Pull Request That Traces](Branch-And-Open-A-Pull-Request-That-Traces.md) gives for the push and the pull request. Where the repository has no pull request build yet, link the pull request to the Feature yourself, as [Link A Pull Request By Hand](Link-A-Pull-Request-By-Hand.md) shows, since no build links it. [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md) makes its branch once this pull request has completed, so its branch has `atc_config.yaml`.

## Check

The run is good when these three things are true.

- `validate` ends with `Issues to address: 0`.
- Each `discovered` line of `pre_build` has the count of files its folder has.
- `post_build` prints a line that ends `quality gate passed!` for each gate in the file, and the exit code is 0.

A repository with empty folders passes the three gates of the example, since ATC found no artifact to fault. The run proves the configuration and the install. The gates judge the developers' work once their files are in the folders.

The run's output is under `atc_output`, in a folder named for the project and then the build identifier.

| Folder | Contents |
| --- | --- |
| `atc_output/<atc-project>/hand-1/artifacts` | One folder for an artifact type, with what ATC read as a JSON file |
| `atc_output/<atc-project>/hand-1/exports` | The trace measures and the authorship, as JSON files |
| `atc_output/<atc-project>/hand-1/reports` | One folder for a report type, with the report |
| `atc_output/reports` | One empty folder for a report type, which `validate` makes. The reports are under the build identifier's folder |

`<atc-project>` is the `project` line of your configuration. Open `Implementation_Report.report.md` under `reports/IMPLEMENTATION_REPORT` to see each requirement with the code that traces to it.

Delete the `atc_output` folder before a later run by hand with another build identifier. ATC adds a run to the folder and removes no earlier one.

| Exit code | Meaning |
| --- | --- |
| 0 | The command passed |
| 1 | The configuration has an issue, a file broke a rule of its format, or a quality gate failed |
| 2 | `atc-lab` stopped the run before ATC started, and its message says why |

## Untested

The commands that build the wheels and download the packages need a package index and have not been run from this page, and the PowerShell form of the wheel builds is untried. A build of the folder on a computer that reaches your package index, followed by the two checks of the folder, proves them. Send The Configuration By Pull Request has not been run. A push of the branch to your server and a pull request that completes prove it.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `atc-lab: command not found`, or `atc-lab is not recognized` in PowerShell | The environment is inactive in this terminal | Activate it, as Activate The Environment shows |
| `No matching distribution found for` and a package's name | A wheel is missing from `<atc-wheel-folder>`, or the folder was made for another operating system or Python version | Use the folder made for this computer, and check it as Wheel Folder shows |
| `atc-lab version` prints a version with no plus sign | Your build was not installed over the release | Install your build over the release, as [Install ATC With The Additions](Install-ATC-With-The-Additions.md) gives under Install The Wheels |
| `UnicodeEncodeError`, then `charmap`, then a line with `\u2705`, from `validate` in Windows PowerShell | The output of `validate` goes through a pipe or into a file, as in `validate > out.txt`, and the encoding Windows PowerShell gives it there has no check mark. In a window with no pipe the command passes | Set `$env:PYTHONUTF8 = '1'` in the window, as Activate The Environment shows, and run the command again |
| `git is not installed or not on the path` | ATC reads the commit with Git | Install Git, or open a terminal that finds it |
| `Configuration file not found:` and a path | The name after `-c` is wrong, or the terminal is in another folder | Run from the top of the clone |
| `unrecognized plugin_id` and a name that starts with `lab.` | Your additions are missing from the environment, or the identifier is mistyped | Install `atc_additions`, or correct the line |
| `The pipeline ID 'abc' is not a whole number` | The value after `-p` is no whole number | Type `-p 1` for a run by hand |
| `the filter` and an expression, then `does not parse` | ATC cannot read a report's `applied_filter` | Write the filter as [ATC Configuration](../Reference/ATC-Configuration.md) shows under Reports |
| `did not extract any artifacts. Skipping it` for a folder that has files | The folder in `directory_paths` is mistyped, or the terminal is below the top of the clone | Correct the folder, and run from the top of the clone |
| `is less than the configured threshold`, then `One or more quality gates failed their checks` | A quality gate failed | [Fix A Refused Commit Or A Failed ATC Run](Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md) says what each gate asks for |
| A message from `atc-lab` about a file, before ATC starts, such as a test procedure named apart from its test method | The repository has ATC files already, and one of them breaks a rule the additions check | A developer puts the file right, as [Fix A Refused Commit Or A Failed ATC Run](Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md) gives. The first build passes once the files are right |
