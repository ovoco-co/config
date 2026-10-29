# Set Up The Settings File

Make the workspace folder, write the settings file in it, and create the store, with one command. The configuration management lead does this once, and once more for each other network. On a network that only receives transfers and has no configuration management lead, the person who receives the media does it. [Record Store](../Concepts/Record-Store.md) explains the folder and the store. [Settings File](../Reference/Settings-File.md) lists the lines the file can have. On a folder you set up before, the command checks the file against the values you give, keeps it, and makes the store only where it is absent, as [Tasks](../Tasks.md) gives under Run A Step Again.

## Prerequisites

- The kit installed, and its environment active in the terminal. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) covers both.
- The address of the collection on Azure DevOps Server, such as `https://<server>/DefaultCollection`. A folder on a network that only receives transfers needs none of the server's values.
- The name of the project the work items are in, and the name of the repository the code is in.
- The name of the integration branch, which is the branch pull requests complete into.
- The project set up as [Server Requirements](../Reference/Server-Requirements.md) lists, for the results to mean what the pages say. You can make the settings file before that work is done.

## Steps

1. Write the settings file and create the store with one command. `<workspace-folder>` is a folder name you choose, such as `cm-workspace` in your home folder. The kit makes the folder where it is absent, as long as the folder it goes in is there. Type the command on one line, with your own values in place of the ones in angle brackets.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> record start --name "<workspace-name>" --network <network> --collection <collection> --project <project> --repository <repository> --integration-branch <integration-branch>
   ```

   Bash:

   ```bash
   cm --workspace <workspace-folder> record start --name "<workspace-name>" --network <network> --collection <collection> --project <project> --repository <repository> --integration-branch <integration-branch>
   ```

   The kit prints `Made` and the folder, `Wrote settings.toml`, `Created record.db with` and the count of record types, then `Run cm record resume to see the next step`. It writes `settings.toml` as UTF-8 in the form [Settings File](../Reference/Settings-File.md) shows.

   | Placeholder | Value to type |
   | --- | --- |
   | `<workspace-name>` | The workspace's name, such as `Route Planner`. The kit writes it in each evidence file and in the decisions file, so a person who opens one sees which workspace it is from. Use the name your team's documents use. Keep the quotation marks where the name has a space |
   | `<network>` | A short name for the network this folder is on, such as `north` or `south`. The kit writes it beside the workspace's name in the same files. It also starts each transfer's reference with it, as in `north-1`, and the reference is in the name of the transfer's manifest file. Give the workspace folder on each network a name of its own, so a reference says which network a transfer left |
   | `<collection>` | The address of the collection |
   | `<project>` | The name of the project |
   | `<repository>` | The name of the repository |
   | `<integration-branch>` | The name of the integration branch, without `refs/heads/` |

   Both names go into filenames, so neither can have a slash, a colon, or another character a filename cannot have. The kit checks each value before it writes, and on a refused value it writes no file.

   Give `--collection` and `--project` together, and `--repository` and `--integration-branch` together. Some folders leave values out.

   | Folder | Values it takes |
   | --- | --- |
   | A folder that reads the server | Each value in the command above |
   | A folder for the warehouse alone | Each value but `--repository` and `--integration-branch` |
   | A folder on a network that only receives transfers and receipts, where your team has no server | `--name` and `--network` alone. Where that network has no configuration management lead, the person who receives the media makes it |
   | A folder for a trial | `--name` and `--network`, and the other values where the trial reads the server |

   Where your token is in a variable other than `CM_TOKEN`, add `--token-variable <token-variable>`, as [Make A Personal Access Token](Make-A-Personal-Access-Token.md) gives. To see what the command would make before it writes, add `--dry-run`. Each line it prints then starts with `Would`, and the last line is `Dry run: nothing written`.

   These lines are enough to load the work items and the code, and to check a branch. Converting an export needs an `intake` section as well, which [Convert A Change Request Export](Convert-A-Change-Request-Export.md) adds. A workspace that runs ATC, the traceability tool, needs an `atc` section, which [Use ATC With The Kit](Use-ATC-With-The-Kit.md) adds after the first loads. Counting lines of code needs the `clone` line of the `code` section, which [Produce A Status Report](Produce-A-Status-Report.md) adds. A task that needs another section says so under its prerequisites or in its first step. [Settings File](../Reference/Settings-File.md) lists the sections with their lines.

2. Go into the workspace folder.

   PowerShell:

   ```powershell
   cd <workspace-folder>
   ```

   Bash:

   ```bash
   cd <workspace-folder>
   ```

   The terminal is then in the workspace folder, and the later pages' commands run there.

3. Read the status.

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

Run the command that wrote the settings file again, with the same values. The kit prints the folder and `is already started; nothing changed`, and leaves each file as it was. The folder has `settings.toml` and `record.db` in it.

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
