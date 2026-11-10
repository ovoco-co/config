# Request And Record A Transfer

Move a set of files from one network to the other with a record on both. The requester lists the files, the data transfer agent approves the batch, and the person who receives the media checks the files on arrival. [Transfer](../Overviews/Transfer.md) describes the module, and [Transfer Files](../Reference/Transfer-Files.md) shows the layout of the manifest.

## Prerequisites

- A workspace folder on each network, each with its settings file and store. [Workspace Start](../Administration/Workspace-Start.md) covers them. These commands need no token.
- On a network that only receives transfers, where your team has no server, a folder made with `--name` and `--network` alone. See Start cm-kit's Workspace on [Workspace Start](../Administration/Workspace-Start.md). Where that network has no configuration management lead, the person who receives the media makes the folder.
- The kit installed for each person who runs a step, and that person able to open the workspace folder of the network the step runs on. [Kit Installs](../Administration/Kit-Installs.md) shows the install.
- The files to move, alone in one folder on the sending network. For a release, the configuration management lead gathers the release's copy in that folder, and tells you where it is. See Gather The Files For A Transfer on [Record And Verify Media](Record-And-Verify-Media.md). The copy is the zip of the media with its hash file `SHA256SUMS.txt`, the bundle where there is one, and the release's `reports` and `docs` folders.
- A reviewer who has read the files and found them releasable. The reviewer is another person than the requester. The kit compares the two names and checks no identity. A team of one has the data transfer agent read the files.
- The media the files move on, and its name or number.

## People

| Person | Part | Network |
| --- | --- | --- |
| Reviewer | Reads the files in the folder and tells the requester they are releasable. The reviewer's name on the request is the record | Sending |
| Requester | Lists the files and makes the request | Sending |
| Data transfer agent | Reads the request and approves the batch | Sending |
| Requester | Copies the files and the manifest to the media | Sending |
| The person who receives the media | Checks the files on arrival | Receiving |

The steps are in that order. The sending network's folder can check its own transfer too, by running the receive command there on a copy of the files. The transfer then reads `received` in that folder as well.

## Steps

### List The Files

On the sending network, with the terminal in that network's workspace folder, list the files as a dry run. `<items-folder>` is the folder with the files to move. Put your own words in place of the other values in angle brackets, with quotation marks round a value that has a space in it.

PowerShell:

```powershell
cm transfer request <items-folder> --direction <direction> --requester <requester> --reviewer <reviewer> --media <media> --classification <classification> --dry-run
```

Bash:

```bash
cm transfer request <items-folder> --direction <direction> --requester <requester> --reviewer <reviewer> --media <media> --classification <classification> --dry-run
```

The kit prints the reference the transfer would get, then the line `Dry run: nothing written`, then one row for a file with its size and its hash. Check that the list has the files you mean to move and no others.

| Placeholder | Value to type |
| --- | --- |
| `<direction>` | The direction of the move, in your words, such as `"low to high"` |
| `<requester>` | Your name |
| `<reviewer>` | The name of the person who read the files |
| `<media>` | The name or number of the media |
| `<classification>` | The classification of the batch |

### Make The Request

Make the request, with the same command and no `--dry-run`.

PowerShell:

```powershell
cm transfer request <items-folder> --direction <direction> --requester <requester> --reviewer <reviewer> --media <media> --classification <classification>
```

Bash:

```bash
cm transfer request <items-folder> --direction <direction> --requester <requester> --reviewer <reviewer> --media <media> --classification <classification>
```

The first line reads `Transfer`, then the transfer's reference, then `requested`. The rows of the dry run follow, one for a file with its size and its hash. The last line reads `Manifest:`, then the path of the manifest file.

### Approve The Batch

The data transfer agent reads the request with `cm transfer show <reference>`, which lists the files with their hashes, and then approves the batch. The agent runs the command in the sending network's workspace folder, which is the folder the request was made in, from the agent's own computer or yours. The kit finds the manifest under that folder, whichever path the agent reaches the folder by. `<reference>` is the reference from the request, and `<agent>` is the agent's name. This record stands beside your site's own authorization for the transfer and does not take its place.

PowerShell:

```powershell
cm transfer approve <reference> --agent <agent>
```

Bash:

```bash
cm transfer approve <reference> --agent <agent>
```

The kit prints `Transfer <reference> approved by <agent>` and the path of the manifest.

### Send The Manifest's Hash

Work out the hash of the manifest file once the agent approved the batch, and send it to the person who receives the media by another channel than the media, such as a message on the receiving network. A person who could alter the files on the media could alter the manifest too, and the hash sent apart shows whether the manifest arrived as it left. `<manifest-file>` is the path of the manifest the approval printed.

PowerShell:

```powershell
(Get-FileHash -Algorithm SHA256 <manifest-file>).Hash.ToLower()
```

Bash:

```bash
sha256sum <manifest-file>
```

The command prints the manifest's hash, and the Bash command prints the file's name after it.

### Copy The Files To The Media

Copy the files and the manifest file to the media, and move the media to the other network.

### Copy The Files On The Receiving Network

On the receiving network, copy the files from the media into a folder, and put the manifest file in that folder too, or in another place you can name.

### Check The Manifest's Hash

Work out the hash of the manifest file that arrived, with the command of Send The Manifest's Hash, and compare it with the hash the requester sent. Stop where the two differ, and report it to the data transfer agent before you check the files.

### Check The Files

With the terminal in the receiving network's workspace folder, check the files. `<manifest-file>` is the path of the manifest, `<arrival-folder>` is the folder the files are in, and `<name>` is your name, as the person who checks the files.

PowerShell:

```powershell
cm transfer receive <manifest-file> <arrival-folder> --received-by "<name>"
```

Bash:

```bash
cm transfer receive <manifest-file> <arrival-folder> --received-by "<name>"
```

The kit prints `Transfer <reference> received`, then one row for a file with its hash before the move, its hash after, and a result. The last line reads `Result: intact`. The record keeps your name, and `cm transfer show` prints it on the line `Received by`.

## First Transfer To A Network

The first transfer to a network brings the kits themselves, so the receiving network has no kit to check the files with yet. Copy the files on the receiving network, and check the manifest's hash, as for any transfer. Install the kit from the wheel folder among the files, and start the network's workspace folder. See [Kit Installs](../Administration/Kit-Installs.md) for the install, and Start cm-kit's Workspace on [Workspace Start](../Administration/Workspace-Start.md) for the folder. Then check the files under Check The Files. The manifest has each file's hash from the sending network, the kit's own wheels among them, so the check records whether the files the kit came from arrived as they left.

## Check

List the transfers on each network.

PowerShell:

```powershell
cm transfer list
```

Bash:

```bash
cm transfer list
```

A transfer that leaves your networks, to another organization, has no workspace folder on the receiving side. It ends at `approved` in your folder, and that is its last state. Hand over the manifest with the files, so the receiver can check each file's hash by their own means.

Software or files that arrive from outside are the other case. Record them with [Record A Library Receipt](Record-A-Library-Receipt.md), and keep the receive step on this page for files that come from your own other network.

The sending network shows the transfer with the state `approved`, unless the files were checked back there. The receiving network shows it with the state `received` and the result `intact`.

`cm transfer receive` exits 0 for `Result: intact` and 1 for `Result: differs`. A row's result says what differs.

| Result | Meaning | Next action |
| --- | --- | --- |
| `intact` | The file arrived with the hash it left with | None |
| `altered` | The file's contents changed on the way | Stop. Report it to the data transfer agent, and move the file again on new media |
| `missing` | The manifest lists the file, and it did not arrive | Find it on the media, or move it again |
| `not listed` | A file arrived that the manifest does not list | Stop. Report it to the data transfer agent, and keep the file off the network until it is accounted for |

After a file is moved again, run the receive command again. The kit records the transfer from the latest check.

To see one transfer with its hashes later, show it.

PowerShell:

```powershell
cm transfer show <reference>
```

Bash:

```bash
cm transfer show <reference>
```

## Untested

Send The Manifest's Hash and Check The Manifest's Hash have not been run end to end. The run that proves them requests and approves a transfer, works out the manifest's hash on the sending network, sends it by another channel, and compares it with the hash of the manifest that arrived on the receiving network, in PowerShell and in Bash.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `The reviewer cannot be the requester` | The request names one person as both | Have another person read the files, and name that person as the reviewer |
| `No folder: <items-folder>`, or `No file in <items-folder>` | The folder path is wrong, or the folder is empty | Correct the path |
| `No folder: <arrival-folder>` | The path of the arrival folder is wrong | Correct the path. The kit checks no file and leaves the record as it was |
| `Transfer <reference> is not in the store`, for a reference typed in other capital letters | A reference is matched with its capital letters | Type it as `cm transfer list` shows it |
| `Transfer <reference> is not in the store` | The reference is misspelled, or the terminal is in the other network's workspace folder | Check the reference with `cm transfer list` |
| `Transfer <reference> is approved, not requested` | The batch was approved already | None |
| `Transfer <reference> has no approval` | The manifest was copied to the media before the agent approved the batch | Have the agent approve it, and copy the manifest again |
| `<manifest-file> is not a transfer manifest` | The path names another file | Give the path of the file named `transfer-`, then the reference, ending in `.json` |
| `No file: <manifest-file>` | The path of the manifest is wrong | Correct the path |
