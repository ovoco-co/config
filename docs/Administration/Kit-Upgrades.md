# Kit Upgrades

Bring the kits and ATC up to a later version. On Alpha you build the new wheels from the clones, try them in the test project's builds, and then give them to the system's wheel folders, which the agent installs from, and to your own environments. Bravo takes the wheels once Alpha's test builds pass with them, in a transfer. The configuration management lead does this when a kit or the additions have a later version, such as one with a command your copy lacks, with the pipeline engineer for ATC.

The version number can stay the same between two builds of a kit, so each install forces the new wheel in place of the earlier one.

## Prerequisites

- The clones from [Computer](Computer.md), the test area from [Test Area](Test-Area.md), and a terminal set up for the kits. See [Workspaces](Workspaces.md).
- `<test-wheel-folder>` and `<test-atc-wheel-folder>` are the test area's wheel folders, and `<wheel-folder>`, `<cmdb-wheel-folder>`, and `<atc-wheel-folder>` the system's. Read this page in the system's filled copy, since the test area's copy names the test folders under the system's names.

## Steps

### Bring The Clones Up To Date (A)

Pull each clone, and fetch the tags of ATC's source. `<atc-source>` is your copy of ATC's source, from [Computer](Computer.md) under Clone ATC's Source. `<atc-mirror>` is the address of the repository with ATC's source and the tags of your build, which the README of your additions names under ATC. The last two commands print the build of ATC the additions need, and list the ATC wheels in `<atc-wheel-folder>`, the system's folder of ATC's wheels.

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

Git prints the files each pull changed, or `Already up to date.` Where a clone names its remote another way than `origin`, name the remote and its branch after `pull`. The fetch prints `[new tag]` and the tag for each tag your copy lacked, or no line. Then comes the build, such as `6.13.0+local.2`, and the names of ATC's wheels. Where no wheel's name has that build in it, ATC's build changed, and Rebuild ATC And The Additions makes its wheel.

### Build The New Kit Wheels (A)

Build cm-kit's wheel into its `dist` folder and CMDB-kit's into a folder of its own, deleting what an earlier build left, which Windows refuses to let a new build write over.

PowerShell:

```powershell
cd <kit-repository>
Remove-Item -Recurse -Force build, cm_kit.egg-info -ErrorAction SilentlyContinue
Remove-Item dist\cm_kit-*.whl -ErrorAction SilentlyContinue
py -m pip wheel . --no-deps --wheel-dir dist
cd <cmdb-kit-folder>
Remove-Item -Recurse -Force build, dist, cmdb_kit.egg-info -ErrorAction SilentlyContinue
py -m pip wheel . --no-deps --wheel-dir dist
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
```

Each build ends with `Successfully built`, and the kit's name.

### Rebuild ATC And The Additions (A)

Where ATC's build changed, which Bring The Clones Up To Date shows, make ATC's wheel folder again, into `<test-atc-wheel-folder>`. See [Kit Installs](Kit-Installs.md), from Make ATC's Build Environment to Try ATC's Folder Without An Index. Where only the additions changed, build the new additions wheel into the test folder, in place of the earlier one, since a build installs the newest additions wheel its folder has.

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

### Try The New Wheels In The Test Area (A)

Put the new kit wheel in the test area's folder, then run each of the test project's pipelines on its integration branch: open the test project, then Pipelines, a pipeline, Run pipeline, and Run.

PowerShell:

```powershell
Copy-Item <kit-repository>\dist\cm_kit-*.whl <test-wheel-folder> -Force
```

Bash:

```bash
cp -f <kit-repository>/dist/cm_kit-*.whl <test-wheel-folder>/
```

Open each run's step `Install the kit from the wheel folder`, or for ATC `Install ATC and the additions package`. Its log starts `Looking in links:` with the test area's folder, and names the new wheel. Each run passes. A run stopped at `Stop the build when the change is not approved` is the gate's verdict on a commit, after the new wheel installed. A run that fails at the install step, or at a step of ATC, is a fault of the new wheels: keep them out of the system's folders, and take the log to the pipeline engineer.

### Move The Test Project's ATC Pipeline (A)

Where the additions changed, the definition's steps can change too, so move the test project's ATC pipeline to the new definition in the test project's clone. See Move The ATC Pipeline below. The system's ATC pipeline is on Bravo, which moves after its wheels arrive.

### Give The Wheels To The System (A)

After the test builds pass, copy the tried wheels to the system's wheel folders, which the agent installs from, and install the kits over the earlier ones in your environments.

PowerShell:

```powershell
Copy-Item <test-wheel-folder>\cm_kit-*.whl <wheel-folder> -Force
Copy-Item <cmdb-kit-folder>\dist\cmdb_kit-*.whl <cmdb-wheel-folder> -Force
Copy-Item <test-atc-wheel-folder>\*.whl <atc-wheel-folder> -Force
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
<cmdb-env>\Scripts\python -m pip install --no-index --find-links <cmdb-wheel-folder> --force-reinstall --no-deps cmdb-kit
```

Bash:

```bash
cp -f <test-wheel-folder>/cm_kit-*.whl <wheel-folder>/
cp -f <cmdb-kit-folder>/dist/cmdb_kit-*.whl <cmdb-wheel-folder>/
cp -f <test-atc-wheel-folder>/*.whl <atc-wheel-folder>/
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
<cmdb-env>/Scripts/python -m pip install --no-index --find-links <cmdb-wheel-folder> --force-reinstall --no-deps cmdb-kit
```

Each install ends with `Successfully installed` and the kit's name with its version. Where ATC changed, install it again in `<atc-env>`. See Install ATC And The Additions on [Kit Installs](Kit-Installs.md). The system's next build installs the new kit from `<wheel-folder>`.

### Bring The New Wheels To Bravo (B)

Move the tried wheels and each kit's manual to Bravo as a transfer, with a folder of files that has `cm-wheels`, `cmdb-wheels`, `atc-wheels`, `cm-kit-docs`, and `cmdb-kit-docs`. See Copy The Kits' Wheel Folders And Manuals on [Closed Network Files](Closed-Network-Files.md) for how to lay the folder out. See [Request And Record A Transfer](../Tasks/Request-And-Record-A-Transfer.md). On Bravo, after `cm transfer receive` reads `Result: intact`, copy the folders into place, then fill the manuals again. See Put The Files In Place on [Kit Installs](Kit-Installs.md). See [Filled Manuals](Filled-Manuals.md).

### Install The Later Wheels (B)

Install the kits over the earlier ones, from the wheel folders that arrived.

PowerShell:

```powershell
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
<cmdb-env>\Scripts\python -m pip install --no-index --find-links <cmdb-wheel-folder> --force-reinstall --no-deps cmdb-kit
```

Bash:

```bash
<kit-env>/Scripts/pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
<cmdb-env>/Scripts/python -m pip install --no-index --find-links <cmdb-wheel-folder> --force-reinstall --no-deps cmdb-kit
```

Each ends with `Successfully installed` and the kit's name with its version. Where ATC's build or the additions changed, install ATC again in `<atc-env>`. See Install ATC And The Additions on [Kit Installs](Kit-Installs.md). The agent's next build installs them for the pipeline, since its install step finds wheels it has not installed.

### Add The Tables cm-kit's Store Lacks (A/B)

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

### Build The CM Tables The Model Adds (A/B)

A later CMDB-kit can have a model that adds CM tables. Plan them, and build what the database lacks. See [CM Database](CM-Database.md), from Plan The CM Tables to Check The CM Tables. Leave `--empty` off the script, so it creates only what the database lacks. Then check the warehouse's tables against the plan, and create what they lack. See Check The Warehouse Tables on CM Database.

### Move The ATC Pipeline (B)

Where the additions changed, put the new definition in the repository by a pull request. The pipeline on the server, its variables, and its branch policy stay as they are. Each build installs the newest additions wheel its folder has, so from the moment the new wheel is in the agent's folder, a pull request on the earlier definition builds with the new additions too.

Make a Feature and a branch named by its id. See Make A Feature And A Branch on [Pipelines](Pipelines.md). Install the new additions in your ATC environment, so the definition you copy is the new one, then copy it over the pipeline's file, keeping the file's name.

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

The install ends with `Successfully installed` and the additions' name. Then make your changes to the copy again, as [ATC](ATC.md) gives under Edit The ATC Pipeline: the `trigger` branch, `agentPool`, `evidenceRoot`, `atcVenv`, `clean: true`, and the kit's steps. Commit it with a message that says what moved, such as `Move the pipeline to additions 0.2.1 (<id>)`, push, and bring it in by a pull request. The pull request's build log of `Install ATC and the additions package` names the new additions wheel and ends a line with `ATC Version:` and your build's version.

## Check

The newest run of each test pipeline passed with the new wheels. `Get-FileHash <test-wheel-folder>\cm_kit-*.whl, <wheel-folder>\cm_kit-*.whl` in PowerShell, or `sha256sum <test-wheel-folder>/cm_kit-*.whl <wheel-folder>/cm_kit-*.whl` in Bash, prints the same hash twice. `cm --version` prints the new version, and the system's next build installs the new wheel and passes. On Bravo, the transfer reads `intact`, and its next build passes.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `[WinError 5] Access is denied`, naming `cm_kit.egg-info` | An earlier build left the folder | Run the build step from its first line, which deletes it |
| `Looking in links:` names `C:\cm\kits` in a test build | The test project's pipeline file installs from the system's folder | Change the file by a pull request to name `<test-wheel-folder>` |
| `invalid choice` and a command the manual names | The installed kit is older than the manual | Install the later wheel again with `--force-reinstall` |
| `ERROR: You must give at least one requirement to install`, from the additions install | The folder has no additions wheel, such as after the earlier one was deleted and before the new one was built | Build the new wheel, then run the install again |
| `ALTER TABLE only allows columns to be added that can contain nulls` | The later model requires an attribute, and the table has rows | Follow [CM Database](CM-Database.md) under Failures |
| `Result: differs` on Bravo | A file changed on the way | Stop, and report it to the data transfer agent |
| `No record store`, from `cm record status` | The workspace folder has no store yet | Run `cm record create`, which makes one |
| `Could not find a version that satisfies the requirement cm-kit` | The later wheel is missing from the wheel folder | Copy the wheel there, and run the install again |
