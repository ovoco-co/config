# Record A Library Receipt

Record software that another organization sent, with a hash of each file, before it goes into the library. The person who receives the software does this on the network it arrived on. Files that come from your own other network are a transfer, and [Request And Record A Transfer](Request-And-Record-A-Transfer.md) has the receive step for them. [Transfer](../Overviews/Transfer.md) describes the module.

## Prerequisites

- The kit installed on your computer, with its environment active in your terminal. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) shows both, and the configuration management lead can do the install with you. Activate the environment again in each terminal you open.
- The one workspace folder, which the configuration management lead tells you the place of. On a network with no lead, it is the folder the receiver of a transfer made, as [Request And Record A Transfer](Request-And-Record-A-Transfer.md) gives under Prerequisites. Go to it with `cd` and the folder's path before you run a command. [Record Store](../Concepts/Record-Store.md) says under One Store why each person works in the same folder, and how far such a folder on a shared drive has been tried.
- These commands need no token.
- The received files, alone in one folder.
- The intake checks you require, made, and their results.
- The agreement or order the software is accepted against.
- The folder of the library on this network, which the configuration management lead names, or on a network with no lead, the person who keeps its controlled files. The library is the folders where your team keeps its controlled files.

## Steps

### Check The File Names

List the files in the folder with the received files, and rename a file whose name does not follow the team's naming standard, which the configuration management lead keeps in the configuration management plan. The receipt keeps the names, so rename before you record. `<items-folder>` is the folder with the received files.

PowerShell:

```powershell
Get-ChildItem <items-folder>
```

Bash:

```bash
ls -l <items-folder>
```

The command lists the files with their sizes.

### List The Files

List the files as a dry run. Put your own words in place of the other values in angle brackets, with quotation marks round a value that has a space in it. Give `--check` once for each intake check you made.

PowerShell:

```powershell
cm transfer receipt <items-folder> --sender <sender> --received-by <name> --accepted-against <agreement> --check <check> --dry-run
```

Bash:

```bash
cm transfer receipt <items-folder> --sender <sender> --received-by <name> --accepted-against <agreement> --check <check> --dry-run
```

The kit prints the reference the receipt would get, then the line `Dry run: nothing written`, then one row for a file with its size and its hash.

| Placeholder | Value to type |
| --- | --- |
| `<sender>` | The organization or person who sent the software |
| `<name>` | Your name |
| `<agreement>` | What the software is accepted against, such as an agreement and its clause |
| `<check>` | An intake check and its result, such as `"virus scan: pass"` |

### Add An Exception

Where a check was skipped or failed and the software is accepted all the same, add the exception to the command before you record. Add `--exception` with the exception in a few words and `--authorized-by` with the name of the person who authorized it. The kit refuses an exception that names no such person. The exception has to be on the command that records the receipt.

PowerShell:

```powershell
cm transfer receipt <items-folder> --sender <sender> --received-by <name> --accepted-against <agreement> --check <check> --exception <exception> --authorized-by <authorizer> --dry-run
```

Bash:

```bash
cm transfer receipt <items-folder> --sender <sender> --received-by <name> --accepted-against <agreement> --check <check> --exception <exception> --authorized-by <authorizer> --dry-run
```

`<exception>` is the exception in a few words, and `<authorizer>` the name of the person who authorized it. Keep both on the command of Record The Receipt.

### Record The Receipt

Record the receipt, with the same command and no `--dry-run`. Run it once. A second run records a second receipt for the same files, and a receipt stays as recorded.

PowerShell:

```powershell
cm transfer receipt <items-folder> --sender <sender> --received-by <name> --accepted-against <agreement> --check <check>
```

Bash:

```bash
cm transfer receipt <items-folder> --sender <sender> --received-by <name> --accepted-against <agreement> --check <check>
```

The first line reads `Receipt`, then the receipt's reference, then `recorded`. The rows of the dry run follow, one for a file with its size and its hash.

### Move The Files Into The Library

Move the files into the baseline library, in a folder named for the receipt's reference. [Definitive Media Library](../Concepts/Definitive-Media-Library.md) gives the folder under Folders, which is the `received` folder of the product's `scm-baseline-library`. On a network with no configuration management lead, the folder is the one the person who keeps the controlled files gave you.

## Check

List the receipts.

PowerShell:

```powershell
cm transfer receipts
```

Bash:

```bash
cm transfer receipts
```

The kit prints one row for a receipt, newest first, with the sender, the checks, and the count of files.

To see a receipt's files with their hashes, name the receipt. `<reference>` is the value in the `Receipt` column.

PowerShell:

```powershell
cm transfer receipts --reference <reference>
```

Bash:

```bash
cm transfer receipts --reference <reference>
```

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `cm: command not found`, or `cm is not recognized` in PowerShell | The kit's environment is not active in this terminal | Activate it, as [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) shows |
| `No settings file` | The terminal is in another folder than the workspace folder | Go to the workspace folder |
| `An exception needs --authorized-by` | The command gives an exception and no person who authorized it | Add `--authorized-by` with the person's name |
| `--authorized-by goes with --exception` | The command names a person who authorized an exception and gives no exception | Add `--exception`, or remove the name |
| `No folder: <items-folder>`, or `No file in <items-folder>` | The folder path is wrong, or the folder is empty | Correct the path |
| `Receipt <reference> is not in the store` | The reference is misspelled | Copy it from the `Receipt` column of `cm transfer receipts` |
