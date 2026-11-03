# Workspaces

Open a terminal for the work in both workspaces, read each kit's state, and find the next page. The path, the token, and the password last as long as the terminal window, so do this in each terminal you open. The configuration management lead does it at the end of Setup, after [Tokens](Tokens.md), to check that both workspaces are ready, and then at the start of each day's work.

## Steps

### Put The Commands On The Path (A/B)

Put the three environments' `Scripts` folders at the front of the path, as [Kit Installs](Kit-Installs.md) gives. Where the line is in your PowerShell profile or in `~/.bashrc`, a new window has it already.

PowerShell:

```powershell
$env:Path = "<kit-env>\Scripts;<cmdb-env>\Scripts;<atc-env>\Scripts;" + $env:Path
```

Bash:

```bash
export PATH="<kit-env>/Scripts:<cmdb-env>/Scripts:<atc-env>/Scripts:$PATH"
```

The command prints no line.

### Set The Token And The Password (A/B)

Set the token for the work at hand, as [Tokens](Tokens.md) gives under Set The Token. On Bravo, where CMDB-kit signs in with a SQL login, set its password, as Tokens gives under Set CMDB-kit's Password. A token set for your account needs no command.

### Name CMDB-kit's Workspace (A/B)

cm-kit and CMDB-kit each read the workspace of the folder the terminal is in, unless a variable names another. Name CMDB-kit's workspace in its variable, and work from cm-kit's folder, so each kit finds its own workspace from one terminal.

PowerShell:

```powershell
$env:CMDB_WORKSPACE = "<cmdb-workspace-folder>"
cd <workspace-folder>
```

Bash:

```bash
export CMDB_WORKSPACE=<cmdb-workspace-folder>
cd <workspace-folder>
```

The commands print no line, and the terminal is in cm-kit's workspace.

### Read cm-kit's Status (A/B)

PowerShell:

```powershell
cm record status
```

Bash:

```bash
cm record status
```

The kit prints a table with the columns `Record type` and `Rows`, one row for each record type. At the end of Setup each row reads `0`, and later the rows count what the loads and the records brought in.

### Read CMDB-kit's State (A/B)

Read CMDB-kit's settings file and model, with no sign-in. Then, with the password set where CMDB-kit takes one, read whether the CM database's tables are ready.

PowerShell:

```powershell
cmdb tables plan
cmdb tables check
```

Bash:

```bash
cmdb tables plan
cmdb tables check
```

`tables plan` prints the database's name with the count of its tables and link tables in `cm`. `tables check` prints the database's name and `ready` once [CM Database](CM-Database.md) has built the tables, and otherwise what the database lacks.

### Find The Next Page (A/B)

List each kit's pages done and its next page. cm-kit names its next page and the page's path in the filled copy, and the command where it has one. CMDB-kit names its next step with its page and its section.

PowerShell:

```powershell
cm record resume
cmdb resume
```

Bash:

```bash
cm record resume
cmdb resume
```

cm-kit prints a table with a row for each page the folder shows done, then `Next:` with the first page not done, `Page:` with its path in the filled copy, and `Run:` with its command where it has one. CMDB-kit prints a `Done:` line for each step done, then `Next:` with the page, the section, and what is missing. Each command exits 1 while a page is left, and 0 once each is done. [Return To The Work](Return-To-The-Work.md) gives what each kit's listing says, and how to have the kit run the next command.

## Check

`cm record status` prints its table, `cmdb tables plan` prints the database's name, and both `resume` commands name a next page or print that each step is done. Where cm-kit's next page reads the server and the terminal has no token, the kit adds the line `Set <token-variable> first`.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `cm` or `cmdb` is not recognized, or `command not found` | The environments are not on this terminal's path | Run Put The Commands On The Path |
| `No settings file: <path>` | The kit looked in another folder than its workspace. A misspelled `CM_WORKSPACE` or `CMDB_WORKSPACE` stays in each new terminal | In PowerShell, `$env:CMDB_WORKSPACE` prints the variable, and in Bash `echo $CMDB_WORKSPACE` does. Set it to the workspace, or remove it from your profile |
| `Environment variable CM_TOKEN is not set` | The terminal has no token | Set the token, as Tokens gives |
| `CMDB_PASSWORD is not set`, from `cmdb tables check` | CMDB-kit's password is not set in this terminal | Set it, as Tokens gives under Set CMDB-kit's Password |
| `is not a record store`, or `is a folder` | The file named `record.db` is not a store the kit made | Move it away, then run `cm record create` |
| `Settings file <workspace-folder>/settings.toml is not valid TOML` | A line added by hand has a fault | Correct the line the message names |
