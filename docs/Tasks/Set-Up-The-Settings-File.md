# Set Up The Settings File

Make the workspace folder, write the settings file in it, and create the store, with one command. The configuration management lead does this once, and once more for each other network. On a network that only receives transfers and has no configuration management lead, the person who receives the media does it. [Record](../Overviews/Record.md) explains the folder and the store. [Settings File](../Reference/Settings-File.md) lists the lines the file can have. On a folder you set up before, the command checks the file against the values you give, keeps it, and makes the store only where it is absent, as [Tasks](../Tasks.md) gives under Run A Step Again.

## Prerequisites

- The kit installed, and its environment active in the terminal. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) covers both.
- A clone of the code repository on this computer, as [Set Up A Windows Computer](Set-Up-A-Windows-Computer.md) gives. The kit reads the server's values from it. Without a clone, you type them yourself: the address of the collection on Azure DevOps Server, such as `https://<server>/DefaultCollection`, the project the work items are in, the repository the code is in, and the integration branch, which is the branch pull requests complete into. A folder on a network that only receives transfers needs none of them.
- The project set up as [Server Requirements](../Reference/Server-Requirements.md) lists, for the results to mean what the pages say. You can make the settings file before that work is done.

## Steps

### Start The Workspace

Write the settings file and create the store with one command. `<workspace-folder>` is the folder the workspace goes in, such as `C:\cm\projects\cm-workspace`. The kit makes the folder where it is absent, as long as the folder it goes in is there. `<clone-folder>` is your clone of the code repository.

PowerShell:

```powershell
cm --workspace <workspace-folder> record start --clone <clone-folder>
```

Bash:

```bash
cm --workspace <workspace-folder> record start --clone <clone-folder>
```

The kit prints `Made` and the folder, then `Wrote settings.toml`, with a line under it for each value it wrote and where the value came from. It reads the collection, the project, and the repository from the clone's `origin`, and the integration branch from `origin`'s default branch. The workspace takes the folder's name as its name, and `local` as its network. Lines that start `manual.` follow, which are the folders the kit knows for the manual: its own environment, its own folder where it runs from a clone of its repository, and your clone. Then come `Created record.db with` and the count of record types, `Run cm record resume to see the next step`, and last the command that fills the manual. The kit writes `settings.toml` as UTF-8 in the form [Settings File](../Reference/Settings-File.md) shows.

Give a value yourself where the one the kit reads or takes is not the one you want. A value you give wins.

| Option | Give it where |
| --- | --- |
| `--name "<workspace-name>"` | The workspace's name differs from the folder's, such as `Route Planner`. The kit writes the name in each evidence file and in the decisions file. Keep the quotation marks where the name has a space |
| `--network <network>` | The team keeps a workspace on more than one network, such as `north` and `south`. The kit writes the network beside the name, and starts each transfer's reference with it, as in `north-1`. Give each network's folder a name of its own |
| `--integration-branch <integration-branch>` | The integration branch is not `origin`'s default branch as the clone records it. A clone records the server's default branch when it is made, so where the project changed its default branch since, the line under `Wrote settings.toml` names the earlier one. Give the branch, without `refs/heads/`, or run `git remote set-head origin --auto` in the clone first, which reads the default branch from the server again |
| `--collection <collection> --project <project> --repository <repository> --integration-branch <integration-branch>` | You have no clone. Give the four in place of `--clone` |
| `--token-variable <token-variable>` | Your token is in a variable other than `CM_TOKEN`, as [Make A Personal Access Token](Make-A-Personal-Access-Token.md) gives |
| `--dry-run` | You want to see what the command would make before it writes. Each line it prints then starts with `Would`, or with spaces under the settings file, and the last line is `Dry run: nothing written` |

The name and the network go into filenames, so neither can have a slash, a colon, or another character a filename cannot have. The kit checks each value before it writes, and on a refused value it writes no file.

Some folders leave the server's values out.

| Folder | Values it takes |
| --- | --- |
| A folder that reads the server | `--clone`, or the four server values |
| A folder for the warehouse alone | `--collection` and `--project` |
| A folder on a network that only receives transfers and receipts, where your team has no server | No server value. Where that network has no configuration management lead, the person who receives the media makes it |
| A folder for a trial | The server's values where the trial reads the server |

These lines are enough to load the work items and the code, and to check a branch. Converting an export needs an `intake` section as well, which [Convert A Change Request Export](Convert-A-Change-Request-Export.md) adds. A workspace that runs ATC, the traceability tool, needs an `atc` section, which [Use ATC With The Kit](Use-ATC-With-The-Kit.md) adds. Counting lines of code needs the `clone` line of the `code` section, which [Produce A Status Report](Produce-A-Status-Report.md) adds. A task that needs another section says so under its prerequisites, or where it first uses the section. [Settings File](../Reference/Settings-File.md) lists the sections with their lines.

### Fill The Manual

Run the command the kit printed last. It writes your copy of this manual, with your values under each command, and the copy is the one to read from here on. [Fill The Manual With Your Values](Fill-The-Manual-With-Your-Values.md) gives the lines the copy needs that the settings file does not state.

### Go Into The Workspace Folder

PowerShell:

```powershell
cd <workspace-folder>
```

Bash:

```bash
cd <workspace-folder>
```

The terminal is then in the workspace folder, and the later pages' commands run there.

### Read The Status

PowerShell:

```powershell
cm record status
```

Bash:

```bash
cm record status
```

The kit prints a table with the columns `Record type` and `Rows`, one row for each record type, and `0` in each row's `Rows` column.

## Check

Run the command that wrote the settings file again. The kit prints the folder and `is already started; nothing changed`, and leaves each file as it was. The folder has `settings.toml` and `record.db` in it.

## Workspace Folder Choice

The kit looks for the workspace folder in this order, and uses the first it finds.

| Order | Source |
| --- | --- |
| First | The folder named after `--workspace`, as in `cm --workspace <workspace-folder> record status` |
| Second | The folder named in the `CM_WORKSPACE` environment variable |
| Third | The folder the terminal is in |

The `--workspace` option goes between `cm` and the module. After the module, the kit does not accept it.

## Second Project

A settings file names one project, and the kit looks a further repository up in that project. A team with two projects makes a workspace folder for each, with its own settings file and store, and gives each its own `--name`. An evidence file names the workspace, the network, and the project, and the warehouse keeps each workspace's facts apart by its name.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `settings.toml differs from the values given; nothing changed`, then a line for each value | The folder has a settings file with another value, or without a line you gave | Give the value the file has, or start a folder of its own for the other values |
| `No folder <path>; make it first` | The folder the workspace folder goes in is absent | Make that folder, or give a workspace folder in one that is there |
| `<clone-folder> is no clone with an origin` | The folder after `--clone` is no clone of a repository, or its clone has no remote named `origin` | Give the folder of your clone of the code repository |
| `is no Azure DevOps Server repository address` | The clone's `origin` is on another kind of server | Give the four server values in place of `--clone` |
| `records no default branch; give --integration-branch` | The clone does not record which branch `origin` starts on, as happens in a clone made without a checkout | Add `--integration-branch` |
| `Give --collection and --project together`, or the same for `--repository` and `--integration-branch` | One value of a pair is missing | Add the other value of the pair |
| `--repository needs --collection`, or the same for `--token-variable` | The code or the token is given without the server | Add `--collection` and `--project` |
| `Settings file workspace.name has a character a filename cannot have`, or the same for `workspace.network` | The value has a slash, a colon, or a like character | Take the character out of the value |
| `still has its angle brackets; type your own value` | A value is still a placeholder | Type your own value in its place |
| `Settings file work_tracking.collection has to be a web address` | The collection does not start with `http://` or `https://`, or has a space in it | Give the collection's whole address |
| `<workspace-folder> is a file, not a folder` | A file has the name you gave the workspace folder | Give another folder name |
| `Could not create record.db`, then the fault | The disk is full, or another program has the folder open. The kit removed the settings file it wrote | Free the disk or close the program, then run the command again |
| `record.db is in use by another run` | Another command has the store open | Wait for it to finish, then start again |
| `is not a record store`, or `is a folder` | A file or folder named `record.db` that the kit did not make is in the folder | Move it away, then start again |
| `No settings file: <workspace-folder>/settings.toml` | A later command runs in another folder | Go to the workspace folder, or name it with `--workspace` |
| `Settings file <workspace-folder>/settings.toml is not valid TOML`, then the fault and its line | A line added by hand lacks a quotation mark, or a section name lacks a bracket | Correct the line the message names |
| `Settings file has no line`, or `no section`, then a name | A line or a section name added by hand is mistyped | Correct the name, as [Settings File](../Reference/Settings-File.md) spells it |
| `Settings file has no section record`, or the same with `pipeline` | The settings file has a `record` or a `pipeline` section. The kit knows no section of that name and refuses the file | Take the section out of `settings.toml` |
