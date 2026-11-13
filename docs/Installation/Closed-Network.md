# Closed Network

Gather on Alpha the files Bravo installs from, and move them to Bravo in the first transfer. Bravo has no internet, so each program, kit, manual, and tool it installs comes from these files. The configuration management lead gathers the files and requests the transfer, the data transfer agent approves and moves it, and the receiver on Bravo checks it.

Alpha does its part after [Filled Manuals](Filled-Manuals.md), since the request is made from Alpha's cm-kit workspace. Bravo starts its installation on this page: the receiver copies the files and checks the manifest's hash, sets up the computer and the kits from the files, and then records the transfer with the kit it brought.

## Values

| Placeholder | Value |
| --- | --- |
| `<items-folder>` | On Alpha, the folder you gather the files in, such as `C:\cm\outgoing\first`. Use a new, empty folder |
| `<python-version>` | Bravo's Python version, such as `3.14`, which the Python installer and ATC's packages are for |
| `<agent-version>` | The version of the build agent package, 3.232.1 or later, the one Bravo's server names under Agent pools, New agent |
| `<direction>` | The direction of the move, in your words, such as `"Alpha to Bravo"` |
| `<requester>` | Your name |
| `<reviewer>` | The name of the person who read the files |
| `<media>` | The name or number of the media |
| `<classification>` | The classification of the batch |
| `<agent>` | The name of the data transfer agent |
| `<reference>` | The transfer's reference, which the request prints |
| `<manifest-file>` | The path of the transfer's manifest, which the approval prints |
| `<arrival-folder>` | On Bravo, the folder the receiver copies the files into |
| `<name>` | On Bravo, the name of the receiver |

## Files Folder

### Folder

Do this on Alpha.

Make the folder the files go in, with a folder for each kind of file. The names of these folders are the names Bravo's pages copy from.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <items-folder>\installers, <items-folder>\agent, <items-folder>\sbom
```

Bash:

```bash
mkdir -p <items-folder>/installers <items-folder>/agent <items-folder>/sbom
```

PowerShell lists the folders. Bash prints no line.

### Installers

In a browser, download the Python installer for Windows at Bravo's Python version, a file with a name like `python-3.14.0-amd64.exe`, from the Python project. Download the Git for Windows installer, a file with a name like `Git-2.53.0-64-bit.exe`, which brings Git Bash, Git Large File Storage, and Git Credential Manager. Save both in `<items-folder>\installers`. ATC's wheel folder fits only the Python version its packages were downloaded for, so the Python installer and the downloads of this section take the same version.

### Kit Wheel Folders And Manuals

Copy cm-kit's and CMDB-kit's wheel folders, which [Kits](Kits.md) built, and each kit's `docs` folder, which is its manual. Bravo installs the kits from the wheel folders, and fills the manuals from the `docs` folders. Then download into each copy the packages the kits install with, at Bravo's Python version. The kits' own wheels end in `none-any.whl` and install at any Python version. One of the packages, `cffi`, has a wheel for each Python version. Where Bravo's version is Alpha's, the copies have the wheels already, and the download prints `File was already downloaded` for each.

PowerShell:

```powershell
Copy-Item -Recurse <wheel-folder> <items-folder>\cm-wheels
Copy-Item -Recurse <cmdb-wheel-folder> <items-folder>\cmdb-wheels
Copy-Item -Recurse <kit-repository>\docs <items-folder>\cm-kit-docs
Copy-Item -Recurse <cmdb-kit-folder>\docs <items-folder>\cmdb-kit-docs
py -m pip download -d <items-folder>\cm-wheels --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: python-tds pyOpenSSL
py -m pip download -d <items-folder>\cmdb-wheels --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: python-tds pyOpenSSL
```

Bash:

```bash
cp -r <wheel-folder> <items-folder>/cm-wheels
cp -r <cmdb-wheel-folder> <items-folder>/cmdb-wheels
cp -r <kit-repository>/docs <items-folder>/cm-kit-docs
cp -r <cmdb-kit-folder>/docs <items-folder>/cmdb-kit-docs
py -m pip download -d <items-folder>/cm-wheels --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: python-tds pyOpenSSL
py -m pip download -d <items-folder>/cmdb-wheels --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: python-tds pyOpenSSL
```

The copies print no line. Each download ends with a line that starts `Successfully downloaded` and names `python-tds`, `pyOpenSSL`, and the packages `pyOpenSSL` brings. Each copy then has a `cffi` wheel with Bravo's Python version in its name, such as `cp314` for Python 3.14.

### ATC Wheel Folder

Copy ATC's wheel folder, then download into the copy the packages ATC needs at Bravo's Python version. The download and the try name your ATC build's wheel, whose version has a `+`, which lists the same packages as ATC's release wheel. Where Bravo's version is Alpha's, the copy has the packages already, and the download prints `File was already downloaded` for each. Then try the copy with no package index, at Bravo's version.

PowerShell:

```powershell
Copy-Item -Recurse <atc-wheel-folder> <items-folder>\atc-wheels
py -m pip download -d <items-folder>\atc-wheels --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: <items-folder>\atc-wheels\atc-<atc-build>-py3-none-any.whl pre-commit
py -m pip install --dry-run --ignore-installed --no-index --find-links <items-folder>\atc-wheels --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: <items-folder>\atc-wheels\atc-<atc-build>-py3-none-any.whl <additions-package> pre-commit
```

Bash:

```bash
cp -r <atc-wheel-folder> <items-folder>/atc-wheels
py -m pip download -d <items-folder>/atc-wheels --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: <items-folder>/atc-wheels/atc-<atc-build>-py3-none-any.whl pre-commit
py -m pip install --dry-run --ignore-installed --no-index --find-links <items-folder>/atc-wheels --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: <items-folder>/atc-wheels/atc-<atc-build>-py3-none-any.whl <additions-package> pre-commit
```

The download's last line starts with `Successfully downloaded`. The try's last line starts with `Would install`, and names your ATC build, your additions, and `pre-commit`. A copy that lacks a wheel ends with `No matching distribution found for` and the package's name. Run the download again with that package's name added.

## Downloads

### Agent Package

Do this on Alpha.

Download the build agent's package for Windows, at the version Bravo's server names. Read the version on Bravo's server first: in a browser on Bravo, open the collection, select Collection settings, then Agent pools, then a pool, then New agent, and read the version on the Windows tab. The task that writes the bill of materials needs version 3.232.1 or later. On Alpha, open the same page of Alpha's server, select the Windows tab, then Download, and save the file, `vsts-agent-win-x64-<agent-version>.zip`, in `<items-folder>\agent`. Where Alpha's server names another version, download that version from the releases of the azure-pipelines-agent project on GitHub.

### SBOM Tool

The media build runs Microsoft's `sbom-tool` program to write the bill of materials. On Bravo the agent cannot download it, so it has to be in the agent's tools folder, `<agent-folder>\_work\_tool\sbom-tool.exe`. See [Build Agent](../Configuration/Build-Agent.md). Where Bravo's agent has the file there already, skip this step. Otherwise download `sbom-tool-win-x64.exe` for a Windows agent from the releases of the sbom-tool project on GitHub, and save it in `<items-folder>\sbom`.

### SBOM Extension

The media build's `sbom-tool@1` step comes from the SBOM Tool extension, published by `rhyskoedijk`. Bravo's server cannot reach the Marketplace. On Bravo, open Collection settings, then Extensions. Where the SBOM Tool is listed there, skip this step. Otherwise download the extension's `.vsix` file from its page on the Visual Studio Marketplace, and save it in `<items-folder>\sbom`. A collection administrator uploads it on Bravo. See Media Build on [Pipelines](../Configuration/Pipelines.md).

## Transfer Request

### File List

Do this on Alpha.

With the terminal in Alpha's cm-kit workspace, list the files as a dry run. Check that the list has the files you mean to move and no others. Put quotation marks round a value that has a space in it.

PowerShell:

```powershell
cd <workspace-folder>
cm transfer request <items-folder> --direction <direction> --requester <requester> --reviewer <reviewer> --media <media> --classification <classification> --dry-run
```

Bash:

```bash
cd <workspace-folder>
cm transfer request <items-folder> --direction <direction> --requester <requester> --reviewer <reviewer> --media <media> --classification <classification> --dry-run
```

The kit prints the reference the transfer would get, then the line `Dry run: nothing written`, then one row for a file with its size and its hash.

### Request

Make the request, with the same command and no `--dry-run`.

PowerShell:

```powershell
cm transfer request <items-folder> --direction <direction> --requester <requester> --reviewer <reviewer> --media <media> --classification <classification>
```

Bash:

```bash
cm transfer request <items-folder> --direction <direction> --requester <requester> --reviewer <reviewer> --media <media> --classification <classification>
```

The first line reads `Transfer`, then the transfer's reference, then `requested`. A row for a file follows, with its size and its hash. The last line reads `Manifest:`, then the path of the manifest file.

### Approval

The data transfer agent reads the request with `cm transfer show <reference>`, which lists the files with their hashes, and then approves the batch, in the same workspace folder. This record stands beside your site's own authorization for the transfer and does not take its place.

PowerShell:

```powershell
cm transfer approve <reference> --agent <agent>
```

Bash:

```bash
cm transfer approve <reference> --agent <agent>
```

The kit prints `Transfer <reference> approved by <agent>` and the path of the manifest.

### Manifest Hash

Work out the hash of the manifest file, and send it to the receiver on Bravo by another channel than the media, such as a message on Bravo. A person who could alter the files on the media could alter the manifest too, and the hash sent apart shows whether the manifest arrived as it left.

PowerShell:

```powershell
(Get-FileHash -Algorithm SHA256 <manifest-file>).Hash.ToLower()
```

Bash:

```bash
sha256sum <manifest-file>
```

The command prints the manifest's hash, and the Bash command prints the file's name after it.

## Media

### Media Copy

Do this on Alpha.

Copy the contents of `<items-folder>` and the manifest file to the media, and the data transfer agent moves the media to Bravo.

### Bravo Copy

Do this on Bravo.

On Bravo, copy the files from the media into `<arrival-folder>`, such as `C:\cm\arrival\first`, keeping their folders, and put the manifest file in that folder too. `<arrival-folder>` then has the folders `installers`, `cm-wheels`, `cmdb-wheels`, `atc-wheels`, `cm-kit-docs`, `cmdb-kit-docs`, `agent`, and `sbom`, and the manifest.

### Manifest Hash Check

Work out the hash of the manifest that arrived, and compare it with the hash the requester sent. Bravo has no kit yet, so this check is the one that stands before the install. Stop where the two differ, and report it to the data transfer agent.

PowerShell:

```powershell
(Get-FileHash -Algorithm SHA256 <arrival-folder>\<manifest-file-name>).Hash.ToLower()
```

Bash:

```bash
sha256sum <arrival-folder>/<manifest-file-name>
```

`<manifest-file-name>` is the manifest's filename, such as `transfer-alpha-1.json`. The command prints the hash, which matches the one sent.

## Bravo Setup

Do this on Bravo.

Set up the computer and the kits from the files, in this order.

- [Computer](Computer.md), with the installers in `<arrival-folder>\installers` and no clone of the kits.
- [Kits](Kits.md), from Wheel Folders On Bravo.
- [Workspaces](Workspaces.md).

Then go on to Transfer Record, below, with the kit the transfer brought, and after it do [Filled Manuals](Filled-Manuals.md) and go on from [Accounts](Accounts.md).

## Transfer Record

Do this on Bravo.

With the terminal in Bravo's cm-kit workspace, check each file against the manifest. The manifest has each file's hash from Alpha, the kits' own wheels among them, so the record shows whether the files the kit came from arrived as they left.

PowerShell:

```powershell
cd <workspace-folder>
cm transfer receive <arrival-folder>\<manifest-file-name> <arrival-folder> --received-by "<name>"
```

Bash:

```bash
cd <workspace-folder>
cm transfer receive <arrival-folder>/<manifest-file-name> <arrival-folder> --received-by "<name>"
```

The kit prints `Transfer <reference> received`, then one row for a file with its hash before the move, its hash after, and a result. The last line reads `Result: intact`.

## Check

On Alpha, `cm transfer list` shows the transfer with the state `approved`. On Bravo, it shows the transfer with the state `received` and the result `intact`. `cm transfer receive` exits 0 for `Result: intact` and 1 for `Result: differs`.

## Untested

The downloads of Installers, Agent Package, SBOM Tool, and SBOM Extension have not been followed from this page, since each is done in a browser. To prove them, download each file into its folder of `<items-folder>`, and install from them on Bravo.

Media Copy, Bravo Copy, and Bravo Setup have not run with media or on a computer with no network. The files were copied to a second folder of the computer that gathered them. There the manifest's hash matched, the wheel folders and the manuals went to their places, cm-kit installed from the copied folder with `--no-index`, and `cm transfer receive` ended with `Result: intact`. To prove the rest, move the files on media to a computer with no network, and follow this page from Bravo Copy.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| The manifest's hash on Bravo differs from the one sent | The manifest changed on the way, or the wrong file was hashed | Stop, and report it to the data transfer agent before you install from the files |
| `Result: differs`, with a row that reads `altered` | A file's contents changed on the way | Stop. Report it to the data transfer agent, and move the file again on new media |
| `Result: differs`, with a row that reads `missing` | The manifest lists a file that did not arrive | Find it on the media and copy it, keeping its folder, or move it again, then run the receive again |
| `Result: differs`, with a row that reads `not listed` | A file arrived that the manifest does not list | Stop. Report it to the data transfer agent, and keep the file off the network until it is accounted for |
| `No matching distribution found for`, then a package's name, from the try | ATC's copy lacks that package at Bravo's Python version | Run the download again with the package's name added |
| `is not a supported wheel on this platform`, on Bravo | A kit's packages or ATC's were downloaded for another Python version than Bravo's | Download them again on Alpha at Bravo's version, and bring them in a later transfer |
| `Transfer <reference> is approved, not requested` | The batch was approved already | Go on to Manifest Hash |
| `Transfer <reference> has no approval` | The manifest was copied to the media before the agent approved the batch | Have the agent approve it, and copy the manifest again |
| `The reviewer cannot be the requester` | The request names one person as both | Have another person read the files, and name that person as the reviewer |
| `No folder: <arrival-folder>` | The path of the arrival folder is wrong | Correct the path. The kit checks no file and leaves the record as it was |
| `No settings file` | The terminal is not in the cm-kit workspace | Go to `<workspace-folder>`, or give `--workspace` |
