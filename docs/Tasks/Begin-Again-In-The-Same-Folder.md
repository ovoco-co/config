# Begin Again In The Same Folder

Empty what the pages of this manual made in a workspace folder, and keep the settings file, so the pages start again from the top in the same folder. The configuration management lead does this to rehearse the pages, or to start over. The command deletes the rows of each record type in the store and the contents of the output folder, apart from your filled copy of the manual in its `manual` folder. The settings file and the other files it keeps stay where they are, and it makes no copy. [Back Up The Store](Back-Up-The-Store.md) covers keeping a copy first, and [Find The Next Step](Find-The-Next-Step.md) covers finding where to start.

## Prerequisites

- A workspace folder, as [Set Up The Settings File](Set-Up-The-Settings-File.md) makes it, with the kit's environment active in the terminal.
- No other kit command running in the folder.
- A copy of the store and the output folder, made as [Back Up The Store](Back-Up-The-Store.md) gives, where you want to keep a decision recorded with a command. No load brings back a decision, such as the control day or a promotion.

## Steps

### Go To The Workspace Folder

`<workspace-folder>` is the folder Set Up The Settings File made.

PowerShell:

```powershell
cd <workspace-folder>
```

Bash:

```bash
cd <workspace-folder>
```

### See What It Empties

See what the command would empty.

PowerShell:

```powershell
cm record restart --dry-run
```

Bash:

```bash
cm record restart --dry-run
```

The kit prints `Rows to empty:` with a line for each record type that has rows and their count. A record type that keeps a person's decision says so. Under `Output to empty:` it prints each file and folder in the output folder but `manual`, with a folder's count of files. Under `Kept:` it prints `settings.toml` and each other file and folder in the workspace folder, such as a sheet you load. Where a record type keeps a decision, the line `Copy the store first, as Back Up The Store gives, to keep the decisions` follows. The last line is `Dry run: nothing emptied`.

### Empty The Folder

PowerShell:

```powershell
cm record restart
```

Bash:

```bash
cm record restart
```

The kit prints the same list, then `Empty these? Type yes to go on:`. Type `yes` and press Enter. The kit prints `Emptied` with the count of record types and the output folder, then `Next:` and `Page:` with the first page to do again. Any other answer leaves the folder as it was. In a script, add `--yes` to empty without the question.

## Check

Run `cm record restart` again. The kit prints `Nothing to empty in` and the folder. `settings.toml` is as it was. `cm record resume` lists Set Up The Settings File as done, with no load, and names the next page: Make A Personal Access Token where the terminal has no token, or Load The Work Items where it has.

## Untested

The question in Windows PowerShell has not been answered by hand on a Windows computer. The run that proves it is the command without `--yes` in a Windows PowerShell window, answered `yes`, then the check.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `record.db is in use by another run` | Another kit command, or a scheduled run, has the store open | Wait for it to finish, then run the command again. The store and the output folder are as they were |
| `No terminal to ask; give --yes to empty without the question` | The command ran in a script or a pipeline, where it cannot ask | Add `--yes` |
| `Could not remove <path>; close the program that has it open` | Another program, such as a spreadsheet, has a file in the output folder open. The rows are already emptied | Close that program, then run the command again to remove what is left |
| `No settings file: <workspace-folder>/settings.toml` | The terminal is in another folder | Go to the workspace folder, or name it with `--workspace` |
| `is not a record store`, or `is a folder` | The file named `record.db` is not a store the kit made | Move it away. The store and the output folder are as they were |
