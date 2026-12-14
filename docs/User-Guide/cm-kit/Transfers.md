# Transfers

Transfer records a move of files from one network to another. It lists the files with a hash of each before the move, records the approval, and checks the files on arrival against those hashes. The requester, the data transfer agent, and the person who receives the media run it. A hash here is a SHA-256 checksum, a short value worked out from a file's contents.

## Before You Begin

- A workspace folder on each network, each with its settings file and store. [Workspaces](../../Installation/Workspaces.md) covers them. Go to the folder with `cd` and the folder's path before you run a command.
- On a network that only receives transfers, a folder made with `--name` and `--network` alone. See cm-kit Workspace on [Workspaces](../../Installation/Workspaces.md). The person who receives the media makes the folder on a network where the configuration management lead's role is unfilled.
- The kit installed for each person who runs a step, with its commands in that person's terminal. [Kits](../../Installation/Kits.md) shows both, and the configuration management lead can do the install with you. Your profile gives each terminal you open the kit's commands. See Kit Commands on [Kits](../../Installation/Kits.md).
- Each person who runs a step able to open the workspace folder of the network the step runs on. One Store For A Network under Record Store on [Concepts](Concepts.md) says why each person works in the same folder. Shared Folder under Record Store says how far such a folder on a shared drive was tried.
- With a settings file that is a single file, these commands run whether the token is set or not. In the app's workspace, they need a token with Code (Read), to read the repositories' settings. See Scopes on [Tokens](../../Installation/Tokens.md). Each account that runs a step keeps the token in its own Credential Manager. So the data transfer agent, who approves from an account other than the one that made the request, stores a token in that account before the approval.

## Transfer Record

### Behavior

The sending network runs the request and approve commands, and the receiving network runs the receive command.

- The request command takes a folder with the files to move. It lists each file with its size and its hash, records a transfer, and writes the manifest. See Manifest. The record names the requester and the reviewer who read the material. It also names the direction of the move, the media, and the classification. The kit refuses a request whose reviewer is the requester. The record keeps the account signed in to the computer that ran the request. The transfer gets a reference, which is the name of the sending network, a dash, and a number.
- The approve command records the data transfer agent's approval with the account that ran it. One approval covers the items of the transfer, and the kit writes it into the manifest. The kit refuses an approval run from the account that made the request, whatever names were typed.
- On the receiving network, the receive command reads the manifest and the folder the files arrived in. It works out the hash of each file on arrival and compares it with the manifest. It records the transfer in that network's store under the same reference, with the hash before and the hash after of each item. The record keeps the accounts from the manifest and the account that ran the check. It exits 1 when a file is altered or missing, or when a file arrived that the manifest does not list. It takes a manifest only once its transfer is approved.
- The receipt command records software that another organization sent. It lists each received file with its hash, and records the sender, the intake checks made, and what the software was accepted against. An exception to the checks is recorded with the person who authorized it.
- The receipts command lists the receipts.
- The list command lists the transfers the store has, both sent and received.
- The show command shows one transfer with the hashes of its items.

### Manifest

Each network keeps its own store, apart from the other's, so the manifest goes on the media with the files. The manifest is a file that names the transfer and lists each item with its hash.

After a transfer, each network's store has it. The receiving store shows it as received. The sending store shows it as approved. It shows it as received where the receive command was also run on the sending network.

### Network Workspace Folder

A network gets its own workspace folder. That folder has its own settings file, its own store, and its own output folder. The settings file's `collection` line gives the address of the server on that network, so a run in that folder reads that server and writes under that folder. [Workspaces](../../Installation/Workspaces.md) gives the steps, which you repeat on a computer on the other network.

#### Network Name

The `network` line in the settings file names the network the folder belongs to. Choose the name the team already uses for it. The gate writes that name in an evidence file, and a transfer's reference starts with it. See Warehouse on [Reports](Reports.md).

#### Receiving Network

A network that only receives transfers and receipts still gets a folder. You make it with `cm record start` and its `--name` and `--network` alone, so its settings file names the workspace and the network alone. The person who receives the media makes the folder on a network where the configuration management lead's role is unfilled.

### Commands

| Command | Result |
| --- | --- |
| `cm transfer request <items-folder> --direction <direction> --requester <requester> --reviewer <reviewer> --media <media> --classification <classification>` | Lists the folder's files with their hashes, records the request, and writes the manifest |
| `cm transfer approve <reference> --agent <agent>` | Records the agent's approval of the transfer |
| `cm transfer receive <manifest-file> <arrival-folder> --received-by <name>` | Checks the arrived files against the manifest and records the transfer with the name of the person who checked them |
| `cm transfer receipt <items-folder> --sender <sender> --received-by <name> --accepted-against <agreement>` | Records software received from another organization |
| `cm transfer receipts` | Lists the receipts |
| `cm transfer list` | Lists the transfers this store has, sent and received |
| `cm transfer show <reference>` | Shows one transfer with the hashes of its items |

The steps are under Transfer and Receipt. [Transfer Files](../../Reference/Transfer-Files.md) shows the layout of the manifest.

### Records

Transfer owns the transfer, transfer item, receipt, and receipt item records, and the manifest files under `output/transfers`. [Records](../../Reference/Records.md) lists the fields. [Exchanges](../../Reference/Exchanges.md) says who asks for a transfer and who approves it.

## Transfer

Move a set of files from one network to the other with a record on both. The requester lists the files, the data transfer agent approves the batch, and the person who receives the media checks the files on arrival. Transfer Record describes the module, and [Transfer Files](../../Reference/Transfer-Files.md) shows the layout of the manifest.

This section needs the following.

- The files to move, alone in one folder on the sending network. For a release, the configuration management lead gathers the release's copy in that folder, and tells you where it is. See Media on [Release Delivery](Release-Delivery.md). The copy is the zip of the media with its hash file `SHA256SUMS.txt`, the bundle where there is one, and the release's `reports` and `docs` folders.
- A reviewer who has read the files and found them releasable. The reviewer is another person than the requester. The kit compares the two names as typed. A team of one has the data transfer agent read the files.
- The media the files move on, and its name or number.

### File List

On the sending network, with the terminal in that network's workspace folder, list the files as a dry run. `<items-folder>` is the folder with the files to move. Put your own words in place of the other values in angle brackets, with quotation marks round a value that has a space in it.

PowerShell:

```powershell
cm transfer request <items-folder> --direction <direction> --requester <requester> --reviewer <reviewer> --media <media> --classification <classification> --dry-run
```

Git Bash:

```bash
cm transfer request <items-folder> --direction <direction> --requester <requester> --reviewer <reviewer> --media <media> --classification <classification> --dry-run
```

The kit shows the reference the transfer would get, then the line `Dry run: nothing written`, then one row for a file with its size and its hash. Check that the list has exactly the files you mean to move.

| Placeholder | Value to type |
| --- | --- |
| `<direction>` | The direction of the move, in your words, such as `"low to high"` |
| `<requester>` | Your name |
| `<reviewer>` | The name of the person who read the files |
| `<media>` | The name or number of the media |
| `<classification>` | The classification of the batch |

### Request

Make the request, with the same command and `--dry-run` taken off.

PowerShell:

```powershell
cm transfer request <items-folder> --direction <direction> --requester <requester> --reviewer <reviewer> --media <media> --classification <classification>
```

Git Bash:

```bash
cm transfer request <items-folder> --direction <direction> --requester <requester> --reviewer <reviewer> --media <media> --classification <classification>
```

The first line reads `Transfer`, then the transfer's reference, then `requested`. The rows of the dry run follow, one for a file with its size and its hash. The last line reads `Manifest:`, then the path of the manifest file.

### Approval

The data transfer agent reads the request with `cm transfer show <reference>`, which lists the files with their hashes, and then approves the batch. The agent runs the command in the sending network's workspace folder, which is the folder the request was made in. The agent signs in with the agent's own account, on the agent's computer or yours. The kit refuses the approval from the account that made the request. The kit finds the manifest under that folder, whichever path the agent reaches the folder by. `<reference>` is the reference from the request, and `<agent>` is the agent's name. This record stands beside your site's own authorization for the transfer and does not take its place.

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

Work out the hash of the manifest file once the agent approved the batch, and send it to the person who receives the media by another channel than the media, such as a message on the receiving network. A person who could alter the files on the media could alter the manifest too, and the hash sent apart shows whether the manifest arrived as it left. `<manifest-file>` is the path of the manifest the approval showed. In Git Bash, write it with forward slashes, such as `C:/cm/projects/cm-workspace/output/transfers/transfer-alpha-1.json`. With the backslashes the approval shows, `sha256sum` puts a `\` before the hash.

PowerShell:

```powershell
(Get-FileHash -Algorithm SHA256 <manifest-file>).Hash.ToLower()
```

Git Bash:

```bash
sha256sum <manifest-file>
```

The command shows the manifest's hash, and the Bash command shows an asterisk and the file's name after it.

### Media Copy

Copy the files and the manifest file to the media, and move the media to the other network. `<media-drive>` is the drive or the folder of the media. Copy what is inside the items folder, and not the folder itself, so each file keeps the path the manifest gives it.

PowerShell:

```powershell
Copy-Item -Recurse <items-folder>\* <media-drive>
Copy-Item <manifest-file> <media-drive>
```

Git Bash:

```bash
cp -r <items-folder>/. <media-drive>/
cp <manifest-file> <media-drive>/
```

When the commands work, the next prompt appears. The media then has the files at its top, a subfolder of the items folder as a subfolder of the media, and the manifest beside them.

### Receiving Network Copy

On the receiving network, copy the files from the media into a folder, which is the arrival folder. The arrival folder has the same paths as the items folder, so each file has the path under it that it had under the items folder. The kit names a file by that path. Where you copy a folder with the items folder inside it, each item reads `missing` and each file reads `not listed`.

Put the manifest file at the top of the arrival folder, or in another place you can name. A manifest in a subfolder of the arrival folder reads `not listed`, and the check exits 1. The manifest at the top of the arrival folder is not read as a file that arrived.

Make the arrival folder, and copy what is on the media into it. The manifest comes with the files and stays at the top.

PowerShell:

```powershell
New-Item -ItemType Directory <arrival-folder>
Copy-Item -Recurse <media-drive>\* <arrival-folder>
```

Git Bash:

```bash
mkdir -p <arrival-folder>
cp -r <media-drive>/. <arrival-folder>/
```

PowerShell shows the folder it made. When the copy works, the next prompt appears.

### Manifest Hash Check

Work out the hash of the manifest file that arrived, and compare it with the hash the requester sent. `<manifest-file>` is now the manifest in the arrival folder, and `<manifest-hash>` is the hash the requester sent. Paste the hash as it came, in lower case.

PowerShell:

```powershell
(Get-FileHash -Algorithm SHA256 <manifest-file>).Hash.ToLower() -eq '<manifest-hash>'
```

Git Bash:

```bash
echo "<manifest-hash>  <manifest-file>" | sha256sum -c
```

PowerShell shows `True` where the two are the same and `False` where they differ. Bash shows the file's name and `OK`, or `FAILED` and a warning, and exits 1. The Bash line has two spaces between the hash and the path. `Get-FileHash` alone shows the hash in capitals, so keep `.ToLower()` when you compare by eye with a hash from Bash.

Stop where the two differ, and report it to the data transfer agent before you check the files.

### Files Check

With the terminal in the receiving network's workspace folder, check the files. `<manifest-file>` is the path of the manifest, `<arrival-folder>` is the folder the files are in, and `<name>` is your name, as the person who checks the files.

PowerShell:

```powershell
cm transfer receive <manifest-file> <arrival-folder> --received-by "<name>"
```

Git Bash:

```bash
cm transfer receive <manifest-file> <arrival-folder> --received-by "<name>"
```

The kit shows `Transfer <reference> received`, then one row for a file with its hash before the move, its hash after, and a result. The last line reads `Result: intact`. The record keeps your name and your account. `cm transfer show` shows them on the lines `Received by` and `Received account`.

### People

| Person | Part | Network |
| --- | --- | --- |
| Reviewer | Reads the files in the folder and tells the requester they are releasable. The reviewer's name on the request is the record. The reviewer runs no command, so the record has the reviewer's name and no account | Sending |
| Requester | Lists the files and makes the request | Sending |
| Data transfer agent | Reads the request and approves the batch, signed in with another account than the one that made the request | Sending |
| Requester | Copies the files and the manifest to the media | Sending |
| The person who receives the media | Checks the files on arrival | Receiving |

The steps are in that order. The sending network's folder can check its own transfer too, by running the receive command there on a copy of the files. The transfer then reads `received` in that folder as well.

### First Transfer To A Network

The first transfer to a network brings the kits themselves, so the receiving network checks those files before its kit is installed. Copy the files on the receiving network, and check the manifest's hash, as for any transfer. Install the kit from the wheel folder among the files, and start the network's workspace folder. See [Kits](../../Installation/Kits.md) for the install, and cm-kit Workspace on [Workspaces](../../Installation/Workspaces.md) for the folder. Then check the files under Transfer. The manifest has each file's hash from the sending network, the kit's own wheels among them, so the check records whether the files the kit came from arrived as they left.

### Result

List the transfers on each network.

PowerShell:

```powershell
cm transfer list
```

Git Bash:

```bash
cm transfer list
```

The sending network shows the transfer with the state `approved`, unless the files were checked back there. The receiving network shows it with the state `received` and the result `intact`.

A transfer that leaves your networks, to another organization, is recorded in your folder alone. It ends at `approved` there, and that is its last state. Hand over the manifest with the files, so the receiver can check each file's hash by their own means.

Software or files that arrive from outside are the other case. Record them with Receipt, and keep the receive step on this page for files that come from your own other network.

`cm transfer receive` exits 0 for `Result: intact` and 1 for `Result: differs`. A row's result says what differs.

| Result | Meaning | Next action |
| --- | --- | --- |
| `intact` | The file arrived with the hash it left with | Go on to the next row |
| `altered` | The file's contents changed on the way | Stop. Report it to the data transfer agent, and move the file again on new media |
| `missing` | The manifest lists the file, and it did not arrive | Find it on the media, or move it again |
| `not listed` | A file arrived that the manifest does not list | Stop. Report it to the data transfer agent, and keep the file off the network until it is accounted for |

After a file is moved again, run the receive command again. The kit records the transfer from the latest check.

Show one transfer with its hashes at any time.

PowerShell:

```powershell
cm transfer show <reference>
```

Git Bash:

```bash
cm transfer show <reference>
```

## Receipt

Record software that another organization sent, with a hash of each file, before it goes into the library. The person who receives the software does this on the network it arrived on. Files that come from your own other network are a transfer, and Transfer has the receive step for them. Transfer Record describes the module.

This section needs the following.

- The workspace folder of the network the software arrived on, which the configuration management lead tells you the place of. It is the folder the receiver of a transfer made, on a network where the lead's role is unfilled. See Transfer.
- The received files, alone in one folder.
- The intake checks you require, made, and their results.
- The agreement or order the software is accepted against.
- The folder of the library on this network, which the configuration management lead names. The person who keeps the controlled files names it on a network where the lead's role is unfilled. The library is the folders where your team keeps its controlled files.

### File Names

List the files in the folder with the received files, and rename a file whose name does not follow the team's naming standard, which the configuration management lead keeps in the configuration management plan. The receipt keeps the names, so rename before you record. `<items-folder>` is the folder with the received files.

PowerShell:

```powershell
Get-ChildItem <items-folder>
```

Git Bash:

```bash
ls -l <items-folder>
```

The command lists the files with their sizes.

### File List

List the files as a dry run. Put your own words in place of the other values in angle brackets, with quotation marks round a value that has a space in it. Give `--check` once for each intake check you made.

PowerShell:

```powershell
cm transfer receipt <items-folder> --sender <sender> --received-by <name> --accepted-against <agreement> --check <check> --dry-run
```

Git Bash:

```bash
cm transfer receipt <items-folder> --sender <sender> --received-by <name> --accepted-against <agreement> --check <check> --dry-run
```

The kit shows the reference the receipt would get, then the line `Dry run: nothing written`, then one row for a file with its size and its hash.

| Placeholder | Value to type |
| --- | --- |
| `<sender>` | The organization or person who sent the software |
| `<name>` | Your name |
| `<agreement>` | What the software is accepted against, such as an agreement and its clause |
| `<check>` | An intake check and its result, such as `"virus scan: pass"` |

### Exception

Add an exception to the command before you record, when a check was skipped or failed and the software is accepted all the same. Add `--exception` with the exception in a few words and `--authorized-by` with the name of the person who authorized it. The kit takes an exception only with `--authorized-by` and a name. The exception has to be on the command that records the receipt.

PowerShell:

```powershell
cm transfer receipt <items-folder> --sender <sender> --received-by <name> --accepted-against <agreement> --check <check> --exception <exception> --authorized-by <authorizer> --dry-run
```

Git Bash:

```bash
cm transfer receipt <items-folder> --sender <sender> --received-by <name> --accepted-against <agreement> --check <check> --exception <exception> --authorized-by <authorizer> --dry-run
```

`<exception>` is the exception in a few words, and `<authorizer>` the name of the person who authorized it. Keep both on the command that records the receipt.

### Receipt Record

Record the receipt, with the same command and `--dry-run` taken off. Run it once. A second run records a second receipt for the same files, and a receipt stays as recorded.

PowerShell:

```powershell
cm transfer receipt <items-folder> --sender <sender> --received-by <name> --accepted-against <agreement> --check <check>
```

Git Bash:

```bash
cm transfer receipt <items-folder> --sender <sender> --received-by <name> --accepted-against <agreement> --check <check>
```

The first line reads `Receipt`, then the receipt's reference, then `recorded`. The rows of the dry run follow, one for a file with its size and its hash.

### Files In The Library

Move the files into the baseline library, in a folder named for the receipt's reference. Release Kinds on [Concepts](Concepts.md) gives the folder under Folders, which is the `received` folder of the product's `scm-baseline-library`. The person who keeps the controlled files gives you the folder on a network where the configuration management lead's role is unfilled.

List the receipts.

PowerShell:

```powershell
cm transfer receipts
```

Git Bash:

```bash
cm transfer receipts
```

The kit shows one row for a receipt, newest first, with the sender, the checks, and the count of files.

To see a receipt's files with their hashes, name the receipt. `<reference>` is the value in the `Receipt` column.

PowerShell:

```powershell
cm transfer receipts --reference <reference>
```

Git Bash:

```bash
cm transfer receipts --reference <reference>
```

## Examples

On the development computer, the lead's workspace `C:\cm\projects\cm-workspace` was the sending network's folder, with the network name `north`. The folder `C:\cm\transfer\bravo` played the media and the receiving network. The receiving side shared the sending folder there, so the receive ran in it, as People allows. Each step ran in PowerShell with the installed kit.

The items folder, `C:\cm\transfer\Release-Route-Planner-2.4.0-ER-B1`, had the release's copy from the library. Release Delivery's Media section names the files of such a copy. The dry run showed `Transfer north-1 to request` and `Dry run: nothing written`, then the rows. The request listed each file with its path under the items folder. The release's long report names are shortened here.

```text
PS C:\cm\projects\cm-workspace> cm transfer request C:\cm\transfer\Release-Route-Planner-2.4.0-ER-B1 --direction "north to bravo" --requester "Requester One" --reviewer "Reviewer Two" --media "DVD-119" --classification "unclassified"
Transfer north-1 requested
Item                                      Size   Hash
Release-Route-Planner-2.4.0-ER-B1.bundle  43437  cfd2d7f6486c692029bf4fb617f911d79c0ed2b2d3e463914f83ada596030f69
Release-Route-Planner-2.4.0-ER-B1.zip     37065  8ef5a09bf17f470f4a0166930e7b6b0f293378e987462ce7ed417f2ceb185ab1
reports/release-audit-...-3.json          4373   38280ec6b264c1c9e2404eb131bfd90ae2e66a38ff0da0e45dcaea612f9048d8
reports/release-contents-files-...csv     3828   208b7bd0c66f556aef398de46c5f39376a0a7ca02e16c62afd2f334e42234882
reports/release-contents-...csv           1169   3bb4a88963b09ee19a8dbc32f79f5597fa4ddf583f91557b8d0c25f21755f473
SHA256SUMS.txt                            657    a4b83fb7d168b9ae0458de59f5228e46d79463deefc6a28a3203ed41f72b1ea0
Manifest: C:\cm\projects\cm-workspace\output\transfers\transfer-north-1.json
```

Before the approval, `cm transfer show north-1` showed the `Agent` and `Approved at` lines blank, and `State: requested`. The agent approved, and the requester worked out the manifest's hash.

```text
PS C:\cm\projects\cm-workspace> cm transfer approve north-1 --agent "Agent Three"
Transfer north-1 approved by Agent Three
Manifest: C:\cm\projects\cm-workspace\output\transfers\transfer-north-1.json
PS C:\cm\projects\cm-workspace> (Get-FileHash -Algorithm SHA256 C:\cm\projects\cm-workspace\output\transfers\transfer-north-1.json).Hash.ToLower()
1fd429410904591de2a7e5fdf303768fa58d179f12d0d48a468fcc2ea3115ae8
```

The files and the manifest went to `C:\cm\transfer\bravo\DVD-119`, which played the media. From there they went to the arrival folder `C:\cm\transfer\bravo\north-1`. The hash of the manifest that arrived was the one sent, and each file read `intact`.

```text
PS C:\cm\projects\cm-workspace> (Get-FileHash -Algorithm SHA256 C:\cm\transfer\bravo\north-1\transfer-north-1.json).Hash.ToLower() -eq '1fd429410904591de2a7e5fdf303768fa58d179f12d0d48a468fcc2ea3115ae8'
True
PS C:\cm\projects\cm-workspace> cm transfer receive C:\cm\transfer\bravo\north-1\transfer-north-1.json C:\cm\transfer\bravo\north-1 --received-by "Receiver Four"
Transfer north-1 received
Item                                      Size   Hash before       Hash after        Result
Release-Route-Planner-2.4.0-ER-B1.bundle  43437  cfd2d7f6486c...   cfd2d7f6486c...   intact
Release-Route-Planner-2.4.0-ER-B1.zip     37065  8ef5a09bf17f...   8ef5a09bf17f...   intact
reports/release-audit-...-3.json          4373   38280ec6b264...   38280ec6b264...   intact
reports/release-contents-files-...csv     3828   208b7bd0c66f...   208b7bd0c66f...   intact
reports/release-contents-...csv           1169   3bb4a88963b0...   3bb4a88963b0...   intact
SHA256SUMS.txt                            657    a4b83fb7d168...   a4b83fb7d168...   intact
Result: intact
```

The hashes are shortened here. The kit shows each in full. `cm transfer list` then showed `north-1` as `received` with `intact`, and `cm transfer show north-1` named the manifest in the arrival folder on its `Manifest` line.

A second transfer, `north-2`, moved release `Release-8.1.0-ER-B10` of the library in Bash, with the kit's wheel installed in WSL and the same workspace. One file was changed in the arrival folder before the check, to see a file altered on the way. The rows of the files that read `intact` are left out here.

```text
$ sha256sum output/transfers/transfer-north-2.json
e0d940ba59216ee190382c8c3049f3e3df723219042db6c9d4d66bba4feef4f8  output/transfers/transfer-north-2.json
$ echo "e0d940ba59216ee190382c8c3049f3e3df723219042db6c9d4d66bba4feef4f8  <arrival-folder>/transfer-north-2.json" | sha256sum -c
<arrival-folder>/transfer-north-2.json: OK
$ cm transfer receive <arrival-folder>/transfer-north-2.json <arrival-folder> --received-by "Receiver Four"
Transfer north-2 received
Item              Size  Hash before       Hash after        Result
build/README.md   3820  66b94763cc31...   81dff5f33981...   altered
Result: differs
```

The command exited 1. The file was copied again from the media folder, and the check run again read `Result: intact` and exited 0. The record kept the second check.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `The reviewer cannot be the requester` | The request names one person as both | Have another person read the files, and name that person as the reviewer |
| `Account <account> requested transfer <reference>; another account approves it` | The approval ran from the account that made the request | Have the data transfer agent sign in with the agent's own account and approve the batch |
| `CM_TOKEN is not set, and Credential Manager has no cm-kit/CM_TOKEN`, from an account other than the one that made the request | That account has no token of its own. The kit reads each repository's settings from the server, so each command in the app's workspace needs one | Sign in with that account and store its token. See Token on [Tokens](../../Installation/Tokens.md) |
| `No folder: <items-folder>`, or `No file in <items-folder>` | The folder path is wrong, or the files are still to be copied into it | Correct the path, or copy the files in |
| `No folder: <arrival-folder>` | The path of the arrival folder is wrong | Correct the path. The kit stops before it reads a file, and leaves the record as it was |
| `Transfer <reference> is not in the store`, for a reference typed in other capital letters | A reference is matched with its capital letters | Type it as `cm transfer list` shows it |
| `Transfer <reference> is not in the store` | The reference is misspelled, or the terminal is in the other network's workspace folder | Check the reference with `cm transfer list` |
| `Transfer <reference> is approved, not requested` | The batch was approved already | Go on with the approved batch |
| `Transfer <reference> has no approval` | The manifest was copied to the media before the agent approved the batch | Have the agent approve it, and copy the manifest again |
| `<manifest-file> is not a transfer manifest` | The path names another file | Give the path of the file named `transfer-`, then the reference, ending in `.json` |
| `No file: <manifest-file>` | The path of the manifest is wrong | Correct the path |
| `cm: command not found`, or `cm is not recognized` in PowerShell | This terminal lacks the kit's commands | Load your profile. See Kit Commands on [Kits](../../Installation/Kits.md). |
| `No settings file` | The terminal is in another folder than the workspace folder | Go to the workspace folder |
| `An exception needs --authorized-by` | The command gives `--exception` alone | Add `--authorized-by` with the person's name |
| `--authorized-by goes with --exception` | The command gives `--authorized-by` alone | Add `--exception`, or remove the name |
| `Receipt <reference> is not in the store` | The reference is misspelled | Copy it from the `Receipt` column of `cm transfer receipts` |
