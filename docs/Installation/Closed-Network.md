# Closed Network

Gather on Alpha the files Bravo installs from, and move them to Bravo in the first transfer. Bravo is a closed network, so each program, kit, manual, and tool it installs comes from these files. The configuration management lead gathers the files and requests the transfer, the data transfer agent approves and moves it, and the receiver on Bravo checks it.

Alpha does its part after [Filled Manuals](Filled-Manuals.md), since the request is made from Alpha's cm-kit workspace. Bravo starts its installation on this page: the receiver copies the files and checks the manifest's hash, sets up the computer and the kits from the files, and then records the transfer with the kit it brought.

## Values

| Placeholder | Value |
| --- | --- |
| `<items-folder>` | On Alpha, the folder you gather the files in, such as `C:\cm\outgoing\first`. Make the folder for these files alone |
| `<python-version>` | Bravo's Python version, such as `3.14`, which the Python installer and ATC's packages are for |
| `<agent-version>` | The version of the build agent package, 3.232.1 or later, the one Bravo's server names under Agent pools, New agent |
| `<direction>` | The direction of the move, in your words, such as `"Alpha to Bravo"` |
| `<requester>` | Your name |
| `<reviewer>` | The name of the person who read the files |
| `<media>` | The name or number of the media |
| `<classification>` | The classification of the batch |
| `<agent>` | The name of the data transfer agent |
| `<reference>` | The transfer's reference, which the request shows |
| `<manifest-file>` | The path of the transfer's manifest, which the approval shows |
| `<arrival-folder>` | On Bravo, the folder the receiver copies the files into |
| `<name>` | On Bravo, the name of the receiver |

## Files Folder

### Folder

Do this on Alpha.

Make the folder the files go in, with a folder for each kind of file. The names of these folders are the names Bravo's pages copy from.

The installers, the agent package, and the SBOM tool go on the first disc to a network alone. Bravo
installs Python, Git, and the build agent once, from that disc. Put only the kits' wheels, the
manuals, and the delivery set, which change with each release, on each disc after the first. Leave the folders
`installers`, `agent`, and `sbom` out of each transfer after the first, so the reviewer and the data transfer
agent read only the files that changed.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <items-folder>\installers, <items-folder>\agent, <items-folder>\sbom
```

Git Bash:

```bash
mkdir -p <items-folder>/installers <items-folder>/agent <items-folder>/sbom
```

PowerShell lists the folders. In Bash, the next prompt appears when the command ends.

### Installers

In a browser, download the Python installer for Windows at Bravo's Python version, a file with a name like `python-3.14.0-amd64.exe`, from the Python project. Download the Git for Windows installer, a file with a name like `Git-2.53.0-64-bit.exe`, which brings Git Bash, Git Large File Storage, and Git Credential Manager. Save both in `<items-folder>\installers`. ATC's wheel folder fits only the Python version its packages were downloaded for, so the Python installer and the downloads of this section take the same version. The Python project's download page for a release lists the Windows installer (64-bit) with its size and a `.sigstore` file, its signature, in place of a hash. The Git for Windows release page lists each file with its SHA-256 hash. Check both under File Hashes.

### Kit Wheel Folders And Manuals

Copy cm-kit's wheel folder, which [Kits](Kits.md) built with the CMDB module's wheel in it, and the folders of cm-kit's manual. The manual is in four folders: `docs`, `core\docs`, the pages of `kit-core`, `platform\docs`, the pages of the platform module, and `cmdb\docs`, the pages of the CMDB module. Bravo installs cm-kit and the CMDB module from the wheel folder, and fills the manual from the `docs` folders. Where Bravo's Python version is Alpha's, the copy has every wheel Bravo installs, at the versions Alpha runs, so leave out the download, the last command. Where Bravo's version differs, download into the copy the packages the kits install with, at Bravo's Python version. The kits' own wheels end in `none-any.whl` and install at any Python version. One of the packages, `cffi`, has a wheel for each Python version. The download takes the newest release of each package, which can be newer than Alpha's. Remove from the copy each wheel of a version Alpha's wheel folder lacks, except `cffi`'s, so Bravo installs what Alpha runs.

PowerShell:

```powershell
Copy-Item -Recurse <wheel-folder> <items-folder>\cm-wheels
Copy-Item -Recurse <kit-repository>\docs <items-folder>\cm-kit-docs
Copy-Item -Recurse <kit-repository>\core\docs <items-folder>\cm-kit-core-docs
Copy-Item -Recurse <kit-repository>\platform\docs <items-folder>\cm-kit-platform-docs
Copy-Item -Recurse <kit-repository>\cmdb\docs <items-folder>\cm-kit-cmdb-docs
py -m pip download -d <items-folder>\cm-wheels --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: python-tds pyOpenSSL
```

Git Bash:

```bash
cp -r <wheel-folder> <items-folder>/cm-wheels
cp -r <kit-repository>/docs <items-folder>/cm-kit-docs
cp -r <kit-repository>/core/docs <items-folder>/cm-kit-core-docs
cp -r <kit-repository>/platform/docs <items-folder>/cm-kit-platform-docs
cp -r <kit-repository>/cmdb/docs <items-folder>/cm-kit-cmdb-docs
py -m pip download -d <items-folder>/cm-wheels --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: python-tds pyOpenSSL
```

The next prompt appears when each copy ends. The download ends with a line that starts `Successfully downloaded` and names `python-tds`, `pyOpenSSL`, and the packages `pyOpenSSL` brings. The wheel folder's copy then has a `cffi` wheel with Bravo's Python version in its name, such as `cp314` for Python 3.14.

### ATC Delivery Set

Make the disc's ATC folder with the delivery set module of your additions, in place of a copy of
ATC's wheel folder. The module takes from `<atc-wheel-folder>` one version of each wheel that
installs your ATC build, your additions, and pre-commit, for Windows at Bravo's Python version.
ATC's wheel folder keeps each build and version it was given. The set has only the ones Bravo installs. The module
installs the set into an environment it makes for the check, with pip reading each package from the set, then writes `manifest.json` in the
set with each file's name and SHA-256. Run it with the Python of `<atc-env>`, which runs at Bravo's
Python version and has your additions installed. The set takes the ATC build and the additions'
version that `<atc-env>` has.

PowerShell:

```powershell
<atc-env>\Scripts\python.exe -m lab.assemble.delivery --source <atc-wheel-folder> --output <items-folder>\atc-wheels --python-version <python-version>
```

Git Bash:

```bash
<atc-env>/Scripts/python.exe -m lab.assemble.delivery --source <atc-wheel-folder> --output <items-folder>/atc-wheels --python-version <python-version>
```

The first line counts the wheels, such as `58 wheels for Python 3.14 on win_amd64:`, and names each
one under it. The install shows `OK: ATC <atc-build> installed from the set with no package index`.
The last lines read `OK: <n> files, all present and unaltered` and `manifest:` with the path of
the set's `manifest.json`. A folder that lacks a wheel the set needs stops the module with
`pip cannot resolve`, and pip's message under it names the package.

## Downloads

### Agent Package

Do this on Alpha.

Download the build agent's package for Windows, at the version Bravo's server names. Read the version on Bravo's server first: in a browser on Bravo, open the collection, select Collection settings, then Agent pools, then a pool, then New agent, and read the version on the Windows tab. The task that writes the bill of materials needs version 3.232.1 or later. On Alpha, open the same page of Alpha's server, select the Windows tab, then Download, and save the file, `vsts-agent-win-x64-<agent-version>.zip`, in `<items-folder>\agent`. Where Alpha's server names another version, download that version from the releases of the azure-pipelines-agent project on GitHub. Download it there too where the server names a version before 3.232.1, or where its Download fails. A server can name an agent that its maker has since taken off the address it gives. Each release's notes have a table with the Windows x64 file, its address under `download.agent.dev.azure.com`, and its SHA-256 hash. Note the hash for File Hashes.

### SBOM Tool

The media build runs Microsoft's `sbom-tool` program to write the bill of materials. On Bravo the agent cannot download it, so it has to be in the agent's tools folder, `<agent-folder>\_work\_tool\sbom-tool.exe`. See [Build Agent](../Configuration/Build-Agent.md). Where Bravo's agent has the file there already, skip this step. Otherwise download `sbom-tool-win-x64.exe` for a Windows agent from the releases of the sbom-tool project on GitHub, and save it in `<items-folder>\sbom`. The release page shows the SHA-256 hash beside each file. `sbom-tool-win-x64.exe version` shows the tool's version, such as `4.1.5`.

### SBOM Extension

The media build's `sbom-tool@1` step comes from the SBOM Tool extension, published by `rhyskoedijk`. Bravo's server cannot reach the Marketplace. On Bravo, open Collection settings, then Extensions. Where the SBOM Tool is listed there, skip this step. Otherwise download the extension's `.vsix` file from its page on the Visual Studio Marketplace, and save it in `<items-folder>\sbom`. The file's name is `rhyskoedijk.sbom-tool-` and the version, such as `rhyskoedijk.sbom-tool-1.6.3.278.vsix`. Take the version that Alpha's Extensions page lists, so both networks run the same task. A collection administrator uploads it on Bravo. See Media Build on [Pipelines](../Configuration/Pipelines.md).

![The collection's Extensions page, Installed tab, with the SBOM Tool extension in the list](../../src/setup/examples/screenshots/collection-extensions-with-the-sbom-tool.png)

### File Hashes

Check each downloaded file before it goes into the request. Compare each hash with the one its publisher lists. The Python project publishes a signature for its installer in place of a hash, so check that signature, and the signature of the other programs.

PowerShell:

```powershell
Get-FileHash -Algorithm SHA256 <items-folder>\installers\*, <items-folder>\agent\*, <items-folder>\sbom\* | Format-Table Hash, Path -AutoSize
Get-AuthenticodeSignature <items-folder>\installers\*.exe, <items-folder>\sbom\*.exe | Format-Table Status, @{ Label = "Signer"; Expression = { $_.SignerCertificate.Subject -replace ",.*$", "" } }, Path -AutoSize
```

Git Bash:

```bash
sha256sum <items-folder>/installers/* <items-folder>/agent/* <items-folder>/sbom/*
powershell.exe -NoProfile -Command 'Get-AuthenticodeSignature <items-folder>\installers\*.exe, <items-folder>\sbom\*.exe | Format-Table Status, @{ Label = "Signer"; Expression = { $_.SignerCertificate.Subject -replace ",.*$", "" } }, Path -AutoSize'
```

The first command shows each file's hash. PowerShell shows the hash in capitals and Bash in lower case, so compare the characters and not their case. Each hash matches the publisher's. The second command shows `Valid` for each program, with the name its signer's certificate gives after `CN=`. The signer of the Python installer is the Python Software Foundation, and of the SBOM tool Microsoft Corporation. The signer of Git for Windows is the person who publishes its releases. Delete a file whose hash differs or whose signature is not `Valid`, and download it again.

## Transfer Request

### File List

Do this on Alpha.

With the terminal in Alpha's cm-kit workspace, list the files as a dry run. Check that the list has exactly the files you mean to move. Put quotation marks round a value that has a space in it.

PowerShell:

```powershell
cd <workspace-folder>
cm transfer request <items-folder> --direction <direction> --requester <requester> --reviewer <reviewer> --media <media> --classification <classification> --dry-run
```

Git Bash:

```bash
cd <workspace-folder>
cm transfer request <items-folder> --direction <direction> --requester <requester> --reviewer <reviewer> --media <media> --classification <classification> --dry-run
```

The kit shows the reference the transfer would get, then the line `Dry run: nothing written`, then one row for a file with its size and its hash.

### Request

Make the request, with the same command, leaving out `--dry-run`.

PowerShell:

```powershell
cm transfer request <items-folder> --direction <direction> --requester <requester> --reviewer <reviewer> --media <media> --classification <classification>
```

Git Bash:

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

Git Bash:

```bash
cm transfer approve <reference> --agent <agent>
```

The kit shows `Transfer <reference> approved by <agent>` and the path of the manifest.

### Manifest Hash

Work out the hash of the manifest file, and send it to the receiver on Bravo by another channel than the media, such as a message on Bravo. A person who could alter the files on the media could alter the manifest too, and the hash sent apart shows whether the manifest arrived as it left. `<manifest-file>` is the path of the manifest the approval showed. In Git Bash, write it with forward slashes, such as `C:/cm/projects/cm-workspace/output/transfers/transfer-alpha-1.json`. With the backslashes the approval shows, `sha256sum` puts a `\` before the hash.

PowerShell:

```powershell
(Get-FileHash -Algorithm SHA256 <manifest-file>).Hash.ToLower()
```

Git Bash:

```bash
sha256sum <manifest-file>
```

The command shows the manifest's hash, and the Bash command shows an asterisk and the file's name after it.

## Media

### Media Copy

Do this on Alpha.

Copy the contents of `<items-folder>` and the manifest file to the media, and the data transfer agent moves the media to Bravo.

### Bravo Copy

Do this on Bravo.

On Bravo, copy the files from the media into `<arrival-folder>`, such as `C:\cm\arrival\first`, keeping their folders, and put the manifest file in that folder too. `<arrival-folder>` then has the folders `installers`, `cm-wheels`, `atc-wheels`, `cm-kit-docs`, `cm-kit-core-docs`, `cm-kit-platform-docs`, `cm-kit-cmdb-docs`, `agent`, and `sbom`, and the manifest.

### Manifest Hash Check

Work out the hash of the manifest that arrived, and compare it with the hash the requester sent. The kit goes onto Bravo after this check, so this check is the one that stands before the install. Stop where the two differ, and report it to the data transfer agent.

PowerShell:

```powershell
(Get-FileHash -Algorithm SHA256 <arrival-folder>\<manifest-file-name>).Hash.ToLower()
```

Git Bash:

```bash
sha256sum <arrival-folder>/<manifest-file-name>
```

`<manifest-file-name>` is the manifest's filename, such as `transfer-alpha-1.json`. The command shows the hash, which matches the one sent.

## Bravo Setup

Do this on Bravo.

Set up the computer and the kits from the files, in this order. Paths on [Installation](../Installation.md) gives the same order with the sections to read on each page. Do [Computer](Computer.md) first, with the installers in `<arrival-folder>\installers`, and leave out the clones of the kits. Then do [Kits](Kits.md), from Wheel Folders On Bravo, and then [Workspaces](Workspaces.md). Then go on to Transfer Record, below, with the kit the transfer brought, and after it do [Filled Manuals](Filled-Manuals.md) and go on from [Accounts](Accounts.md).

## Transfer Record

Do this on Bravo.

With the terminal in Bravo's cm-kit workspace, check each file against the manifest. The manifest has each file's hash from Alpha, the kits' own wheels among them, so the record shows whether the files the kit came from arrived as they left.

PowerShell:

```powershell
cd <workspace-folder>
cm transfer receive <arrival-folder>\<manifest-file-name> <arrival-folder> --received-by "<name>"
```

Git Bash:

```bash
cd <workspace-folder>
cm transfer receive <arrival-folder>/<manifest-file-name> <arrival-folder> --received-by "<name>"
```

The kit shows `Transfer <reference> received`, then one row for a file with its hash before the move, its hash after, and a result. The last line reads `Result: intact`.

## Examples

On the development computer, Alpha's items folder was `C:\cm\transfer\first`. The folder `C:\cm\transfer\bravo` stood for Bravo, with the arrival folder `C:\cm\transfer\bravo\first` and Bravo's kits folder `C:\cm\transfer\bravo\kits`. Bravo's Python version was the computer's, 3.14. The files were downloaded with `curl.exe` from the addresses a browser uses.

The server's list of agent packages named version 2.213.2 at `vstsagentpackage.azureedge.net`, and `curl.exe` answered `Could not resolve host` for it. The system's agent was 4.275.0, so the package came from that release's address under `download.agent.dev.azure.com`. The SBOM Tool extension was installed on the server already, at version 1.6.3.278. Its `.vsix` was downloaded anyway, and its manifest named that version. File Hashes showed the hashes, and the hashes of Git, the agent package, and the SBOM tool matched the ones their publishers list. Git Bash showed the same hashes in lower case.

```text
Hash                                                             Path
3B4E1B127DBEBEA2931F2AE9DFAFA0C2343A488A1222009DEBFE78D5D335E6A9 C:\cm\transfer\first\installers\Git-2.53.0-64-bit.exe
B68AD91421AFBBD1A628105199C8C5F6179B21BA799067A8D8C0BBAC3B7DEFB0 C:\cm\transfer\first\installers\python-3.14.3-amd64.exe
04C26557490BB05DAC013CCE5CB7D3D75F9E4EF8E1A871C84DBDDD7604607767 C:\cm\transfer\first\agent\vsts-agent-win-x64-4.275.0.zip
22075DAC127ED9F17A3C158E6E97DBAF336F56A3891207951A972975F37A5803 C:\cm\transfer\first\sbom\rhyskoedijk.sbom-tool-1.6.3.278.vsix
625767B371B7FDD58F40F618B8A86DA0247A33C89E419039C86B4EDBA1DAD4B5 C:\cm\transfer\first\sbom\sbom-tool-win-x64.exe

Status Signer                        Path
 Valid CN=<the publisher>            C:\cm\transfer\first\installers\Git-2.53.0-64-bit.exe
 Valid CN=Python Software Foundation C:\cm\transfer\first\installers\python-3.14.3-amd64.exe
 Valid CN=Microsoft Corporation      C:\cm\transfer\first\sbom\sbom-tool-win-x64.exe
```

The downloads of Kit Wheel Folders And Manuals showed `File was already downloaded` for the 3.14 wheels the copies had, then `Successfully downloaded python-tds pyOpenSSL cryptography cffi pycparser`. The delivery set was made from the system's ATC wheel folder, `C:\cm\kits\atc-wheels`, which had 81 wheels, with several builds and versions of some packages. The ATC environment's additions were at 0.2.13, which the folder did not have yet, so the module stopped with `pip cannot resolve` and pip named `atc-additions==0.2.13`. Made again with `--additions 0.2.12`, the version the folder had, in PowerShell and in Git Bash, it showed `58 wheels for Python 3.14 on win_amd64:`, with `atc-6.13.0+local.2`, `atc_additions-0.2.12`, and `pre_commit-4.7.0` among them. The install showed `OK: ATC 6.13.0+local.2 installed from the set with no package index`, and the last lines read `OK: 58 files, all present and unaltered` and the path of the set's `manifest.json`. The set was 20 MB.

The request was made in the system's workspace, `C:\cm\projects\cm-workspace`, whose network is `north`. The dry run showed `Transfer north-5 to request` and `Dry run: nothing written`. A second approval of the same batch showed `Transfer north-5 is approved, not requested` and exited 2.

```text
Transfer north-5 requested
Item                                                            Size       Hash
agent/vsts-agent-win-x64-4.275.0.zip                            283094083  04c26557490bb05dac013cce5cb7d3d75f9e4ef8e1a871c84dbddd7604607767
atc-wheels/annotated_types-0.8.0-py3-none-any.whl               13427      f072f4d804ea359e4eaf198b1af7a8b0943881a87f31bb764f8bf219bb9419e0
...
Manifest: C:\cm\projects\cm-workspace\output\transfers\transfer-north-5.json
Transfer north-5 approved by Agent Three
Manifest: C:\cm\projects\cm-workspace\output\transfers\transfer-north-5.json
```

The manifest's hash was `a7fcaae7112188eb373a4946e439a681b034aa61ab697aea3f99413f06cb991c` in PowerShell and in Git Bash. The files and the manifest were copied to `C:\cm\transfer\bravo\first`, and the manifest's hash there was the one sent. Wheel Folders On Bravo on [Kits](Kits.md) copied the three wheel folders and the two manuals into `C:\cm\transfer\bravo\kits`. The system's three environments were then installed again from those folders, and showed `cm 0.4.0`, `cmdb 0.3.0`, and `ATC Version: 6.13.0+local.2`.

The receive ran in the same workspace, since the system has one workspace for its network. Its dry run showed `Transfer north-5 checked`, `Dry run: nothing written`, and `Result: intact`.

```text
Transfer north-5 received
Item                                                            Size       Hash before                                                       Hash after                                                        Result
agent/vsts-agent-win-x64-4.275.0.zip                            283094083  04c26557490bb05dac013cce5cb7d3d75f9e4ef8e1a871c84dbddd7604607767  04c26557490bb05dac013cce5cb7d3d75f9e4ef8e1a871c84dbddd7604607767  intact
...
Result: intact
```

`cm transfer list` then showed `north-5` with 217 items, the state `received`, and the result `intact`.

`sbom-tool-win-x64.exe version` in the items folder's `sbom` folder showed `4.1.5`, in PowerShell and in Git Bash.

A second transfer of the same items folder ran with the Bash blocks, in Git Bash, between two cm-kit workspaces. The first, whose network is `south`, stood for Alpha's, and `C:\cm\projects\proto-workspace` stood for Bravo's. The computer lacked a media drive, so the folder `C:\cm\transfer\bravo\DVD-123` stood for the media, and `C:\cm\transfer\bravo\south-2` was the arrival folder. The dry run showed `Transfer south-2 to request` and `Dry run: nothing written`. The request showed `Transfer south-2 requested`, the approval `Transfer south-2 approved by Agent Three`, and each named the manifest `transfer-south-2.json`, whose hash was sent.

`cp -r` copied the items folder and the manifest to the media folder, then from the media folder to the arrival folder. The manifest's hash there was the one sent. The receive ran in Bravo's workspace, exited 0, and ended with `Result: intact`. Then `cm transfer list` showed the transfer in each workspace.

```text
Bravo's workspace:
Transfer  Direction       Requester  Reviewer      Agent        Media    Classification  Items  State     Result  Requested at
south-2   Alpha to Bravo  CM Lead    Reviewer Two  Agent Three  DVD-123  Unclassified    217    received  intact  2026-11-14T21:57:01Z

Alpha's workspace:
Transfer  Direction       Requester  Reviewer      Agent        Media    Classification  Items  State     Result  Requested at
south-2   Alpha to Bravo  CM Lead    Reviewer Two  Agent Three  DVD-123  Unclassified    217    approved          2026-11-14T21:57:01Z
```

## Check

On Alpha, `cm transfer list` shows the transfer with the state `approved`. On Bravo, it shows the transfer with the state `received` and the result `intact`. `cm transfer receive` exits 0 for `Result: intact` and 1 for `Result: differs`.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| The manifest's hash on Bravo differs from the one sent | The manifest changed on the way, or the wrong file was hashed | Stop, and report it to the data transfer agent before you install from the files |
| `Result: differs`, with a row that reads `altered` | A file's contents changed on the way | Stop. Report it to the data transfer agent, and move the file again on other media |
| `Result: differs`, with a row that reads `missing` | The manifest lists a file that did not arrive | Find it on the media and copy it, keeping its folder, or move it again, then run the receive again |
| `Result: differs`, with a row that reads `not listed` | A file arrived that the manifest does not list | Stop. Report it to the data transfer agent, and keep the file off the network until it is accounted for |
| `pip cannot resolve`, then pip's message that names a package, from the delivery set | ATC's wheel folder lacks that package at Bravo's Python version | Add the package's wheel at Bravo's version to `<atc-wheel-folder>`, then make the set again in a folder you make for it |
| `holds files. Name a new or empty folder for the set.`, from the delivery set | `<items-folder>\atc-wheels` exists and has files | Delete the folder, or name another path, where the module makes the folder, and make the set again |
| `Run the module in a Python <python-version> environment for the install check.`, from the delivery set | The ATC environment you ran the module in is not at Bravo's Python version | Run the module with the Python of an ATC environment at Bravo's version |
| `is not a supported wheel on this platform`, on Bravo | A kit's packages or ATC's were downloaded for another Python version than Bravo's | Download them again on Alpha at Bravo's version, and bring them in the next transfer |
| `Transfer <reference> is approved, not requested` | The batch was approved already | Go on to Manifest Hash |
| `Transfer <reference> has no approval` | The manifest was copied to the media before the agent approved the batch | Have the agent approve it, and copy the manifest again |
| `The reviewer cannot be the requester` | The request names one person as both | Have another person read the files, and name that person as the reviewer |
| `No folder: <arrival-folder>` | The path of the arrival folder is wrong | Correct the path. The kit leaves the files unchecked and the record as it was |
| A hash from File Hashes differs from the publisher's, or a signature is not `Valid` | The download was cut short or changed, or the file is another version | Delete the file and download it again. Check that the version in its name is the one the publisher's hash is for |
| The server's Download of the agent fails, or names a version before 3.232.1 | The server names an agent package its maker has since taken off that address | Download the version from the azure-pipelines-agent releases on GitHub. See Agent Package |
| `No settings file` | The terminal is not in the cm-kit workspace | Go to `<workspace-folder>`, or give `--workspace` |
