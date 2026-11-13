# Upgrades

Bring the kits and ATC up to a later version. On Alpha you build the new wheels from the clones, try them in the test project's builds, and then give them to the system's wheel folders, which the agent installs from, and to your own environments. Bravo takes the wheels once Alpha's test builds pass with them, in a transfer. The configuration management lead does this when a kit or the additions have a later version, such as one with a command your copy lacks, with the pipeline engineer for ATC.

A later version of a kit has a later number, so `cm --version` and `cmdb --version` tell an earlier install from a later one. A wheel built again at the same number keeps that number, so each install forces the wheel in the folder in place of the one installed. A later kit can also need a package the earlier one did not, as cm-kit and CMDB-kit came to need `pyOpenSSL` for the encrypted connection to SQL Server. So each wheel folder gets the packages downloaded again, and each install is two commands: the first puts the new kit in, and the second adds each package the environment lacks.

## Before You Begin

- The clones from [Computer](../Installation/Computer.md), the test area from [Test Area](../Installation/Test-Area.md), and a terminal set up for the kits. See [Workspaces](../Installation/Workspaces.md).
- `<test-wheel-folder>` and `<test-atc-wheel-folder>` are the test area's wheel folders, and `<wheel-folder>`, `<cmdb-wheel-folder>`, and `<atc-wheel-folder>` the system's. Read this page in the system's filled copy, since the test area's copy names the test folders under the system's names.

## Clones

Do this on Alpha.

Pull each clone, and fetch the tags of ATC's source. `<atc-source>` is your copy of ATC's source, from Clones on [Computer](../Installation/Computer.md). `<atc-mirror>` is the address of the repository with ATC's source and the tags of your build, which the README of your additions names under ATC. The last two commands print the build of ATC the additions need, and list the ATC wheels in `<atc-wheel-folder>`, the system's folder of ATC's wheels.

PowerShell:

```powershell
git -C <kit-repository> pull --ff-only
git -C <cmdb-kit-folder> pull --ff-only
git -C <additions-clone> pull --ff-only
git -C <atc-source> fetch <atc-mirror> --tags
Get-Content <additions-clone>\lab\ATC_BUILD
Get-ChildItem <atc-wheel-folder>\atc-*.whl | Select-Object Name
```

Bash:

```bash
git -C <kit-repository> pull --ff-only
git -C <cmdb-kit-folder> pull --ff-only
git -C <additions-clone> pull --ff-only
git -C <atc-source> fetch <atc-mirror> --tags
cat <additions-clone>/lab/ATC_BUILD
ls <atc-wheel-folder>/atc-*.whl
```

Git prints the files each pull changed, or `Already up to date.` Where a clone names its remote another way than `origin`, name the remote and its branch after `pull`. The fetch prints `[new tag]` and the tag for each tag your copy lacked, or no line. Then comes the build, such as `6.13.0+local.2`, and the names of ATC's wheels. Where no wheel's name has that build in it, ATC's build changed, and ATC And Additions, below, makes its wheel.

## Wheels

### Kit Wheels

Do this on Alpha.

Build cm-kit's wheel into its `dist` folder and CMDB-kit's into a folder of its own, deleting what an earlier build left, which Windows refuses to let a new build write over. Then download the packages the kits install with into the test area's wheel folder. The download skips a wheel the folder has, and fetches one it lacks. Where Alpha reaches its own package index and not the internet, add `--index-url <index-address>` to each build and to the download.

PowerShell:

```powershell
cd <kit-repository>
Remove-Item -Recurse -Force build, cm_kit.egg-info -ErrorAction SilentlyContinue
Remove-Item dist\cm_kit-*.whl -ErrorAction SilentlyContinue
py -m pip wheel . --no-deps --wheel-dir dist
cd <cmdb-kit-folder>
Remove-Item -Recurse -Force build, dist, cmdb_kit.egg-info -ErrorAction SilentlyContinue
py -m pip wheel . --no-deps --wheel-dir dist
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <test-wheel-folder>
```

Bash:

```bash
cd <kit-repository>
rm -rf build cm_kit.egg-info
rm -f dist/cm_kit-*.whl
py -m pip wheel . --no-deps --wheel-dir dist
cd <cmdb-kit-folder>
rm -rf build dist cmdb_kit.egg-info
py -m pip wheel . --no-deps --wheel-dir dist
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <test-wheel-folder>
```

Each build ends with `Successfully built`, and the kit's name. The download ends with a line that starts `Successfully downloaded`, and prints `File was already downloaded` for each wheel the folder had. The test area's folder then has the wheels of `python-tds` and `pyOpenSSL`, and of `cryptography`, `cffi`, and `pycparser`, which `pyOpenSSL` brings. The `cffi` wheel is for this computer's Python version, so the agent and each computer that installs from the folder have the same Python version. For a computer with another version, such as Bravo's, download again with that version. See Kit Wheel Folders And Manuals on [Closed Network](../Installation/Closed-Network.md).

### ATC And Additions

Where ATC's build changed, which Clones shows, make ATC's wheel folder again, into `<test-atc-wheel-folder>`. See [Kits](../Installation/Kits.md), under ATC Wheel Folder. Where only the additions changed, build the new additions wheel into the test folder, in place of the earlier one, since a build installs the newest additions wheel its folder has.

PowerShell:

```powershell
cd <additions-clone>
Remove-Item <test-atc-wheel-folder>\atc_additions-*.whl
py -m pip wheel --no-deps -w <test-atc-wheel-folder> ./lab
```

Bash:

```bash
cd <additions-clone>
rm <test-atc-wheel-folder>/atc_additions-*.whl
py -m pip wheel --no-deps -w <test-atc-wheel-folder> ./lab
```

The last line starts with `Successfully built`.

## Test Area Trial

### Test Builds

Do this on Alpha.

Put the new kit wheel in the test area's folder, then run each of the test project's pipelines on its integration branch: open the test project, then Pipelines, a pipeline, Run pipeline, and Run.

PowerShell:

```powershell
Copy-Item <kit-repository>\dist\cm_kit-*.whl <test-wheel-folder> -Force
```

Bash:

```bash
cp -f <kit-repository>/dist/cm_kit-*.whl <test-wheel-folder>/
```

Open each run's step `Install the kit from the wheel folder`, or for ATC `Install ATC and the additions package`. Its log starts `Looking in links:` with the test area's folder, and names the new wheel. A build makes a new environment each time, so it installs the kit with each package the kit needs from that folder, and a folder that lacks one stops the build at this step. Each run passes. A run stopped at `Stop the build when the change is not approved` is the gate's verdict on a commit, after the new wheel installed. A run that fails at the install step, or at a step of ATC, is a fault of the new wheels: keep them out of the system's folders, and take the log to the pipeline engineer.

### Test Project's ATC Pipeline

Where the additions changed, the definition's steps can change too, so move the test project's ATC pipeline to the new definition in the test project's clone. See ATC Pipeline below. The system's ATC pipeline is on Bravo, which moves after its wheels arrive.

## System Install

Do this on Alpha.

After the test builds pass, copy the tried wheels to the system's wheel folders, which the agent installs from, and install the kits over the earlier ones in your environments. The first line copies the kit's wheel and the packages' wheels together. CMDB-kit's folder gets the same packages by a download. For each kit, the first install command puts the new wheel in place of the earlier one and leaves the other packages alone. The second reads what the new kit needs and installs each package the environment lacks, from the same folder.

PowerShell:

```powershell
Copy-Item <test-wheel-folder>\*.whl <wheel-folder> -Force
Copy-Item <cmdb-kit-folder>\dist\cmdb_kit-*.whl <cmdb-wheel-folder> -Force
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <cmdb-wheel-folder>
Copy-Item <test-atc-wheel-folder>\*.whl <atc-wheel-folder> -Force
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> cm-kit
<cmdb-env>\Scripts\python -m pip install --no-index --find-links <cmdb-wheel-folder> --force-reinstall --no-deps cmdb-kit
<cmdb-env>\Scripts\python -m pip install --no-index --find-links <cmdb-wheel-folder> cmdb-kit
```

Bash:

```bash
cp -f <test-wheel-folder>/*.whl <wheel-folder>/
cp -f <cmdb-kit-folder>/dist/cmdb_kit-*.whl <cmdb-wheel-folder>/
py -m pip download python-tds pyOpenSSL --only-binary=:all: --dest <cmdb-wheel-folder>
cp -f <test-atc-wheel-folder>/*.whl <atc-wheel-folder>/
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> cm-kit
<cmdb-env>/Scripts/python -m pip install --no-index --find-links <cmdb-wheel-folder> --force-reinstall --no-deps cmdb-kit
<cmdb-env>/Scripts/python -m pip install --no-index --find-links <cmdb-wheel-folder> cmdb-kit
```

Each first install ends with `Successfully installed` and the kit's name with its version. Each second install ends with `Successfully installed` and the packages it added, or prints `Requirement already satisfied` for each one where the environment lacked none. Where ATC changed, install it again in `<atc-env>`. See ATC on [Kits](../Installation/Kits.md). The system's next build installs the new kit from `<wheel-folder>`.

## Bravo

### Transfer

Move the tried wheels and each kit's manual to Bravo as a transfer, with a folder of files that has `cm-wheels`, `cmdb-wheels`, `atc-wheels`, `cm-kit-docs`, and `cmdb-kit-docs`. See Files Folder on [Closed Network](../Installation/Closed-Network.md) for how to lay the folder out. See Transfer on [Transfers](../User-Guide/Transfers.md). On Bravo, after `cm transfer receive` reads `Result: intact`, copy the folders into place, then fill the manuals again. See Wheel Folders On Bravo on [Kits](../Installation/Kits.md). See [Filled Manuals](../Installation/Filled-Manuals.md).

### Install

Do this on Bravo.

Install the kits over the earlier ones, from the wheel folders that arrived. The second command for each kit adds each package the environment lacks, as on Alpha.

PowerShell:

```powershell
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> cm-kit
<cmdb-env>\Scripts\python -m pip install --no-index --find-links <cmdb-wheel-folder> --force-reinstall --no-deps cmdb-kit
<cmdb-env>\Scripts\python -m pip install --no-index --find-links <cmdb-wheel-folder> cmdb-kit
```

Bash:

```bash
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> cm-kit
<cmdb-env>/Scripts/python -m pip install --no-index --find-links <cmdb-wheel-folder> --force-reinstall --no-deps cmdb-kit
<cmdb-env>/Scripts/python -m pip install --no-index --find-links <cmdb-wheel-folder> cmdb-kit
```

Each first install ends with `Successfully installed` and the kit's name with its version. Where ATC's build or the additions changed, install ATC again in `<atc-env>`. See ATC on [Kits](../Installation/Kits.md). The agent's next build installs them for the pipeline, since its install step finds wheels it has not installed.

## Store And Tables

### Store Tables

Do this on each domain, after its install.

A later kit can have record types the store lacks. Add them, and read the status.

PowerShell:

```powershell
cm record create
cm record status
```

Bash:

```bash
cm record create
cm record status
```

The first shows `record.db exists; added`, then the count of record types it added, and of columns where it added any. It shows `record.db exists; nothing changed` when the store has each table and column already. Most commands add a missing table as they start, so the store may have the tables before this step.

The status shows a row for each record type, with `0` in the `Rows` column of each one added. The rows the store had keep their counts, since the kit adds tables and changes no row.

To see the record types and their fields, list them. [Records](../Reference/Records.md) is the same list as a page.

PowerShell:

```powershell
cm record types
```

Bash:

```bash
cm record types
```

### CM Tables

A later CMDB-kit can have a model that adds CM tables. Plan them, then write the script of what the database lacks. Leave `--empty` off the script, so it reads the database's tables and creates only the missing ones.

PowerShell:

```powershell
cmdb tables plan
cmdb tables script
```

Bash:

```bash
cmdb tables plan
cmdb tables script
```

The plan prints the database with the count of its tables. The script command prints `Wrote`, the path of `output/scripts/<cm-database>.sql` in CMDB-kit's workspace, and the count of its statements. Give the file to a DBA to run in `<cm-database>`, or apply the statements yourself where the kit's sign-in can create tables. See CM Tables on [CM Database](../Configuration/CM-Database.md). Then check the tables.

PowerShell:

```powershell
cmdb tables check
```

Bash:

```bash
cmdb tables check
```

The check prints the database's name and `ready`. Then check the warehouse's tables against the plan, and create what they lack. See Warehouse Tables on CM Database.

## ATC Pipeline

Do this on Bravo.

Where the additions changed, put the new definition in the repository by a pull request. The pipeline on the server, its variables, and its branch policy stay as they are. Each build installs the newest additions wheel its folder has, so from the moment the new wheel is in the agent's folder, a pull request on the earlier definition builds with the new additions too.

Make a Feature and a branch named by its id. See Feature And Branch on [Pipelines](../Configuration/Pipelines.md). Install the new additions in your ATC environment, so the definition you copy is the new one, then copy it over the pipeline's file, keeping the file's name.

PowerShell:

```powershell
<atc-env>\Scripts\python -m pip install --no-index --no-deps --force-reinstall (Get-ChildItem <atc-wheel-folder>\atc_additions-*.whl).FullName
$lab = python -c "import lab, os; print(os.path.dirname(lab.__file__))"
Copy-Item "$lab\pipeline\azure-pipelines-atc-windows.yml" <pipeline-file> -Force
```

Bash:

```bash
<atc-env>/Scripts/python -m pip install --no-index --no-deps --force-reinstall <atc-wheel-folder>/atc_additions-*.whl
lab=$(python -c "import lab, os; print(os.path.dirname(lab.__file__))")
cp "$lab/pipeline/azure-pipelines-atc-windows.yml" <pipeline-file>
```

The install ends with `Successfully installed` and the additions' name. Then make your changes to the copy again, as [ATC](../Configuration/ATC.md) gives under ATC Pipeline on ATC: the `trigger` branch, `agentPool`, `evidenceRoot`, `atcVenv`, `clean: true`, and the kit's steps. Commit it with a message that says what moved, such as `Move the pipeline to additions 0.2.1 (<id>)`, push, and bring it in by a pull request. The pull request's build log of `Install ATC and the additions package` names the new additions wheel and ends a line with `ATC Version:` and your build's version.

## Examples

On the development computer, cm-kit went from a build that needed `python-tds` alone to one that also needs `pyOpenSSL`, on Python 3.14, with the clones under the lead's own folder and an internet connection.

| Section | What ran | Time |
| --- | --- | --- |
| Kit Wheels | The build of cm-kit's wheel, and the download of the packages into the test area's folder | 13 seconds |
| System Install | The copy to the system's folder, the two install commands in `C:\cm\env\kit-env`, and the fill of the manual | 16 seconds |

The first install command printed `Successfully installed cm-kit` and the kit's version. The second printed `Successfully installed cffi-2.1.1 cryptography-50.0.2 pyOpenSSL-26.4.0 pycparser-3.12`, the packages the earlier environment lacked. The fill then printed `Manual filled: 80 pages`, and `cm record resume` named the next step with its page in the filled copy. The test project's pull request build then ran on its integration branch and passed. Its step `Install the kit from the wheel folder` read `Looking in links: c:\cm-test\kits\cm-wheels` and installed `pyOpenSSL` and the packages it brings from that folder. The ATC wheels were not part of this run, and CMDB-kit was not installed again.

In a later run, an environment with cm-kit 0.1.0 took the 0.2.0 wheel from its wheel folder, which had both wheels. `cm --version` printed `cm 0.1.0` before. The first install command printed `Successfully installed cm-kit-0.2.0`, and the second printed `Requirement already satisfied` for each package. `cm --version` then printed `cm 0.2.0`.

## Check

The newest run of each test pipeline passed with the new wheels. `Get-FileHash <test-wheel-folder>\cm_kit-*.whl, <wheel-folder>\cm_kit-*.whl` in PowerShell, or `sha256sum <test-wheel-folder>/cm_kit-*.whl <wheel-folder>/cm_kit-*.whl` in Bash, prints the same hash twice. `cm --version` and `cmdb --version` each print the kit's new version, and the system's next build installs the new wheel and passes. On Bravo, the transfer reads `intact`, and its next build passes.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `[WinError 5] Access is denied`, naming `cm_kit.egg-info` | An earlier build left the folder | Run the build step from its first line, which deletes it |
| `Looking in links:` names `C:\cm\kits` in a test build | The test project's pipeline file installs from the system's folder | Change the file by a pull request to name `<test-wheel-folder>` |
| `invalid choice` and a command the manual names | The installed kit is older than the manual | Install the later wheel again with `--force-reinstall` |
| `ERROR: You must give at least one requirement to install`, from the additions install | The folder has no additions wheel, such as after the earlier one was deleted and before the new one was built | Build the new wheel, then run the install again |
| `ALTER TABLE only allows columns to be added that can contain nulls` | The later model requires an attribute, and the table has rows | See Troubleshooting on [CM Database](../Configuration/CM-Database.md) |
| `Result: differs` on Bravo | A file changed on the way | Stop, and report it to the data transfer agent |
| `No record store`, from `cm record status` | The workspace folder has no store yet | Run `cm record create`, which makes one |
| `No module named lab.links`, from the step `Link the pull request to its Feature` | The repository's pipeline file is from additions before 0.2.7, which had a link step of their own | Put the later definition in the repository. See ATC Pipeline above |
| `Could not find a version that satisfies the requirement cm-kit` | The later wheel is missing from the wheel folder | Copy the wheel there, and run the install again |
| `No matching distribution found for pyOpenSSL`, or for `cryptography` or `cffi`, in a build's install step or in the second install command | The wheel folder lacks that package's wheel, or has it for another Python version | Download the packages into the folder on a computer with the agent's Python version, and run the build or the install again. See Kit Wheels. |
| `You are trying to use encryption but pyOpenSSL does not work`, from a command that reaches SQL Server with the settings file's `certificate` line | The kit was installed with the first install command alone, so the environment lacks `pyOpenSSL` | Run the second install command of System Install |
