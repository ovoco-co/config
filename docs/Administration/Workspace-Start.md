# Workspace Start

Make each kit's workspace folder and write its settings file. A workspace folder is the folder a kit reads its settings file from and writes its records in. cm-kit's workspace has its settings file and its store, `record.db`. CMDB-kit's workspace has its settings file, its copy of the model, and the data files. The configuration management lead does this once on each computer that runs the kits, after [Kit Installs](Kit-Installs.md), in a terminal with the commands on the path.

## Values

| Placeholder | Value |
| --- | --- |
| `<network>` | A short name for the domain, `alpha` or `bravo`. The kits write it in their evidence files and reports, and cm-kit starts each transfer's reference with it, so each domain's folders take their own |
| `<sql-server>` | The SQL Server that has the CM database. On Alpha it is the shared SQL Server service, and on Bravo the lab's SQL Server |
| `<cm-database>` | The CM database on that server |
| `<sql-user>` | On Bravo, the SQL login CMDB-kit signs in with, where Bravo's SQL Server takes a SQL login |

## Steps

### Start cm-kit's Workspace (A/B)

Write cm-kit's settings file and create its store with one command. The kit reads the collection, the project, and the repository from the code repository's clone, and the integration branch from the clone's default branch. Where that default branch is not the integration branch, add `--integration-branch <integration-branch>`, the branch pull requests complete into, without `refs/heads/`. The kit makes the workspace folder where it is absent.

PowerShell:

```powershell
cm --workspace <workspace-folder> record start --clone <projects-folder>\<repository> --network <network>
```

Bash:

```bash
cm --workspace <workspace-folder> record start --clone <projects-folder>/<repository> --network <network>
```

The kit prints `Made` and the folder, then `Wrote settings.toml`, with a line under it for each value it wrote and where the value came from. Lines that start `manual.` follow, which are the folders the kit knows for the manual. Then come `Created record.db with` and the count of record types, `Run cm record resume to see the next step`, and last the command that fills the manual, which [Filled Manuals](Filled-Manuals.md) runs.

Give a value yourself where the one the kit reads is not the one you want. A value you give wins.

| Option | Give it where |
| --- | --- |
| `--name "<workspace-name>"` | The workspace's name differs from the folder's. The kit writes the name in each evidence file and in the decisions file. Keep the quotation marks where the name has a space |
| `--integration-branch <integration-branch>` | The clone records another default branch than the integration branch. A clone records the server's default branch when it is made. Or run `git remote set-head origin --auto` in the clone first, which reads it from the server again |
| `--token-variable <token-variable>` | The token is to be in a variable other than `CM_TOKEN` |
| `--dry-run` | You want to see what the command would write. Each line then starts with `Would`, and the last line is `Dry run: nothing written` |

The name and the network go into filenames, so neither can have a slash, a colon, or another character a filename cannot have. The kit checks each value before it writes, and on a refused value it writes no file.

### Start CMDB-kit's Workspace On Alpha (A)

Make CMDB-kit's workspace folder for Alpha's CM database. The defaults are a SQL Server on this computer and the database `CM`, which Alpha has neither of, so give the server and the database. Alpha's kits sign in to the database with the Windows service account they run as, so give no `--user`. The wheel contains the kit's model, so give no `--model`.

PowerShell:

```powershell
cmdb start <cmdb-workspace-folder> --server <sql-server> --database <cm-database> --network <network>
```

Bash:

```bash
cmdb start <cmdb-workspace-folder> --server <sql-server> --database <cm-database> --network <network>
```

The command prints `Started` and the folder, then a line for each value it wrote with where it came from, such as `server: localhost, the default` for a value you left out. The lines it wrote into the `manual` section follow, then each list it kept with its count of values, and last the command that fills the manual. The folder has `settings.toml`, `model`, the workspace's copy of the model with the lists and no other record, and `AGENTS.md`, the rules Codex reads.

Then turn on Windows sign-in. Open `<cmdb-workspace-folder>\settings.toml` and add `authentication = "windows"` under `[database]`, with no `user` line. The section then reads like this.

```toml
[database]
server = "<sql-server>"
name = "<cm-database>"
authentication = "windows"
```

### Start CMDB-kit's Workspace On Bravo (B)

Make CMDB-kit's workspace folder for Bravo's CM database, on the lab's SQL Server. Where that server takes a SQL login, give `--user`, and the kit reads the login's password from the terminal, as [Tokens](Tokens.md) sets it. Where it takes Windows sign-in, leave `--user` out and add the `authentication` line as on Alpha.

PowerShell:

```powershell
cmdb start <cmdb-workspace-folder> --server <sql-server> --database <cm-database> --network <network> --user <sql-user>
```

Bash:

```bash
cmdb start <cmdb-workspace-folder> --server <sql-server> --database <cm-database> --network <network> --user <sql-user>
```

The command prints what it prints on Alpha. A settings file with a SQL login needs no `authentication` line.

### Add A Port Where It Is Not 1433 (A/B)

Where the SQL Server listens on another port than 1433, add `--port <sql-port>` to the `cmdb start` command, or a `port` line under `[database]` in the settings file. A server on 1433 needs neither.

### Check CMDB-kit's Settings File (A/B)

Read the settings file and the model, with no sign-in to the server.

PowerShell:

```powershell
cmdb --workspace <cmdb-workspace-folder> tables plan
```

Bash:

```bash
cmdb --workspace <cmdb-workspace-folder> tables plan
```

The command prints the database's name with the count of its tables and link tables in `cm`, and exits 0.

### Read cm-kit's Status (A/B)

PowerShell:

```powershell
cm --workspace <workspace-folder> record status
```

Bash:

```bash
cm --workspace <workspace-folder> record status
```

The kit prints a table with the columns `Record type` and `Rows`, one row for each record type, and `0` in each row's `Rows` column.

## Workspace Folder Choice

Each kit looks for its workspace folder in this order, and uses the first it finds.

| Order | cm-kit | CMDB-kit |
| --- | --- | --- |
| First | The folder after `--workspace`, between `cm` and the module | The folder after `--workspace`, between `cmdb` and the module |
| Second | The folder in the variable `CM_WORKSPACE` | The folder in the variable `CMDB_WORKSPACE` |
| Third | The folder the terminal is in | The folder the terminal is in |

A misspelled variable stays in each new terminal, so check it where a kit reads another folder than you meant.

## Check

Run each start command again. cm-kit prints the folder and `is already started; nothing changed`. CMDB-kit prints `<cmdb-workspace-folder> is already started; the folder is left as it was`, and exits 0. Each leaves its files as they were. cm-kit's folder has `settings.toml` and `record.db`, and CMDB-kit's has `settings.toml`, `model`, and `AGENTS.md`.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `settings.toml differs from the values given; nothing changed`, then a line for each value | cm-kit's folder has a settings file with another value | Give the value the file has, or start a folder of its own for the other values |
| `<cmdb-workspace-folder>\settings.toml differs from the values given; the folder is left as it was` | CMDB-kit's folder was started with other values, each named on a line below the message | Give the values the folder has, or change the line in `settings.toml` by hand |
| `No folder <path>; make it first` | The folder the workspace folder goes in is absent | Make that folder, as [Computer](Computer.md) gives under Make The Folders |
| `<clone-folder> is no clone with an origin` | The folder after `--clone` is no clone, or its clone has no remote named `origin` | Give the folder of the code repository's clone |
| `is no Azure DevOps Server repository address` | The clone's `origin` is on another kind of server | Give `--collection`, `--project`, `--repository`, and `--integration-branch` in place of `--clone` |
| `records no default branch; give --integration-branch` | The clone does not record which branch `origin` starts on | Add `--integration-branch` |
| `Settings file workspace.name has a character a filename cannot have`, or the same for `workspace.network` | The value has a slash, a colon, or a like character | Take the character out of the value |
| `still has its angle brackets; type your own value` | A value is still a placeholder | Type your own value in its place |
| `Could not create record.db`, then the fault | The disk is full, or another program has the folder open. The kit removed the settings file it wrote | Free the disk or close the program, then run the command again |
| `record.db is in use by another run` | Another command has the store open | Wait for it to finish, then start again |
| `cmdb start needs`, then the names of the lines | A line the settings file needs was left out | Give each option the message names |
| `Settings file`, a section and a line, then `not a line the kit knows` | A line added to CMDB-kit's settings file is misspelled | Correct it as CMDB-kit's settings file reference spells it, such as `authentication` |
| `Settings file`, a section and a line, then `must be` and a kind of value | A value is of the wrong kind, such as a port in quotation marks | Write a port as a number with no quotation marks |
| `No settings file: <path>` | A later command runs in another folder | Go to the workspace folder, or name it with `--workspace` |
