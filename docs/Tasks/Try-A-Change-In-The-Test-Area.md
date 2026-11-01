# Try A Change In The Test Area

Give a new wheel of the kit, or a new build of ATC and the additions, to the test project's builds first, and to the system's builds after the test builds pass with it. The configuration management lead or the pipeline engineer does this each time a wheel changes. A wheel copied straight into the system's wheel folder reaches the system's next build untried. [Set Up The Test Area](Set-Up-The-Test-Area.md) makes the test area this page uses.

## Prerequisites

- The test area set up, as [Set Up The Test Area](Set-Up-The-Test-Area.md) gives, with the test workspace's filled manual in `C:\cm-test\cm-workspace\output\manual`.
- This page read in the system's filled copy, `C:\cm\projects\cm-workspace\output\manual`. The test workspace's copy names the test area's folders as `<wheel-folder>` and `<atc-wheel-folder>`, so read there this page would copy the wheels onto themselves.
- The right to run the test project's pipelines on the server.
- For a new kit wheel, your copy of the kit's repository, `<kit-repository>`.

`<test-wheel-folder>` and `<test-atc-wheel-folder>` are the test area's wheel folders. `<wheel-folder>` and `<atc-wheel-folder>` are the system's.

## Steps

### Build The Kit Wheel

For a new wheel of the kit, bring your copy of the repository up to date and build the wheel, as [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) gives under Update The Kit.

PowerShell:

```powershell
cd <kit-repository>
git pull --ff-only
Remove-Item -Recurse -Force build, cm_kit.egg-info -ErrorAction SilentlyContinue
Remove-Item dist\cm_kit-*.whl -ErrorAction SilentlyContinue
py -m pip wheel . --no-deps --wheel-dir dist
```

Bash:

```bash
cd <kit-repository>
git pull --ff-only
rm -rf build cm_kit.egg-info
rm -f dist/cm_kit-*.whl
python3 -m pip wheel . --no-deps --wheel-dir dist
```

The last command ends with `Successfully built cm-kit`.

### Put The Kit Wheel In The Test Area

PowerShell:

```powershell
Copy-Item dist\cm_kit-*.whl <test-wheel-folder> -Force
```

Bash:

```bash
cp -f dist/cm_kit-*.whl <test-wheel-folder>/
```

The command prints no line.

### Build ATC In The Test Area

For a new build of ATC or a new version of the additions, follow Move The Pipeline To A New Build on the page Run ATC In The Pull Request Build in the test workspace's filled copy, `C:\cm-test\cm-workspace\output\manual\Tasks\Run-ATC-In-The-Pull-Request-Build.md`. That copy names `<test-atc-wheel-folder>` as the wheel folder, so the new wheels go to the test project's builds alone, and its pull request changes the test project's pipeline file. A build installs the newest additions wheel its folder has, so build the additions into the test area's folder and into no other until the test builds pass.

### Run The Test Builds

Run each of the test project's pipelines on its integration branch. In the browser, open the test project, then Pipelines, select a pipeline, then Run pipeline, and Run. Wait for each run to finish.

Open each run, and open its step `Install the kit from the wheel folder`, or for ATC its step `Install ATC and the additions package`. The step's log starts `Looking in links:`, with the test area's wheel folder, and names the wheel it installed. The Windows form installs the kit again only when the wheel's file changed. A log that says `cm-kit is already installed with the same version` and then `Successfully installed cm-kit` installed the new wheel over the earlier one.

Each run passes. A run stopped at the step `Stop the build when the change is not approved` is the gate's verdict on a commit, and the new wheel installed before it. Read the step's table, and settle the commit as [Act On A Stopped Build](Act-On-A-Stopped-Build.md) gives, then run the pipeline again. A run that fails at the install step, or at a step of ATC, is a fault of the new wheels. Keep them out of the system's folders, and take the run's log to the pipeline engineer.

### Give The Wheels To The System

After the test builds pass, copy the tried kit wheel into the system's wheel folder, and install it in your own environment over the earlier one. `<kit-env>` is the folder of the kit's virtual environment.

PowerShell:

```powershell
Copy-Item <test-wheel-folder>\cm_kit-*.whl <wheel-folder> -Force
<kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
```

Bash:

```bash
cp -f <test-wheel-folder>/cm_kit-*.whl <wheel-folder>/
<kit-env>/bin/pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
```

The install ends with `Successfully installed cm-kit-<version>`. The system's next build installs the new kit, and its step `Install the kit from the wheel folder` names `<wheel-folder>`.

For ATC, follow Move The Pipeline To A New Build again in the system's own filled copy, from the same commit of the additions. Its wheels go to `<atc-wheel-folder>`, and its pull request changes the system's pipeline file.

## Check

The newest run of each of the test project's pipelines passed, and its install step's log names the test area's wheel folder and the new wheel. `Get-FileHash <test-wheel-folder>\cm_kit-*.whl, <wheel-folder>\cm_kit-*.whl` in PowerShell, or `sha256sum <test-wheel-folder>/cm_kit-*.whl <wheel-folder>/cm_kit-*.whl` in Bash, prints the same hash twice after Give The Wheels To The System. The system's next build installs the wheel and passes.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Looking in links:` names `C:\cm\kits` in a test build | The test project's pipeline file installs from the system's folder | Change the pipeline file by a pull request to name `<test-wheel-folder>`, as Set Up The Test Area gives |
| The run stops at `Stop the build when the change is not approved` | The gate judged a commit's change not approved | Settle the commit as [Act On A Stopped Build](Act-On-A-Stopped-Build.md) gives. The new wheel installed before the gate ran |
