# Return To The Work

Find the next page in workspaces you started before. Each kit reads its workspace and lists the pages its folder shows done, then names the next page and the command it runs. The configuration management lead does this on coming back to the work after a break, in a terminal opened as [Workspaces](Workspaces.md) gives.

## Steps

### See cm-kit's Next Step (A/B)

PowerShell:

```powershell
cm record resume
```

Bash:

```bash
cm record resume
```

The kit prints a table with a row for each page the folder shows done, in the order of the manual's pages. The `Shown by` column says what in the folder shows it, such as the time of the latest load. A row whose `State` is `findings` is a page whose check found rows for you to act on, such as a commit with no approved change, and the walk goes on past it. Under the table the kit prints `Next:` with the first page not done, `Page:` with its path in the filled copy, and `Run:` with its command where the kit has one. A release page's command has the newest tag in place of `<tag>`. Where the settings file's `release.leave_out` section names pages for the newest tag's type, the walk shows each as `left out`.

The line `Not seen from this folder` names pages done on the server or in a build, whose result the folder cannot show, such as the deployment gate. The line `Other work in the store` names the work taken up when it is needed, such as transfers, each with the count of records the store has for it. Where the next page reads the server and the terminal has no token, the kit adds `Set <token-variable> first`.

The command exits 0 when each page is done or left out, and 1 while a page is not done or has findings.

### See CMDB-kit's Next Step (A/B)

PowerShell:

```powershell
cmdb resume
```

Bash:

```bash
cmdb resume
```

The command prints a `Done:` line for each step done, in the order of CMDB-kit's pages, such as `Done: Fit The Schema To One Site, Describe The Site Types: trial/types.md is there`. Then it prints `Next:` with the page, its section, and what is missing, and a line with the command to run. Where the step is work in Excel or with Codex, that line reads `Walk that section of the page`. The command reads the database for the last two steps, building the tables and loading the records, and only reads. Where the password is not set, the Next line gives `not checked:` and the reason. It exits 1 while a step is left, and 0 with `Every step is done`.

### Run The Next Step (A/B)

Open the page each `Next:` line names and do it. Where the next command needs no value of yours, the kit can run it.

PowerShell:

```powershell
cm record resume --run
cmdb resume --run
```

Bash:

```bash
cm record resume --run
cmdb resume --run
```

cm-kit prints `Running:` and the command, then what that command prints. Where its next page needs a value from you, or is done on the server's web pages or in a repository, it prints the page and runs no command. CMDB-kit does the same for one `cmdb` command with no placeholder. For a step done in Excel or with Codex, or with a placeholder, it prints `This step is not one cmdb command` and the page and section to walk, and exits 2. Build The CM Tables and Load The Records each have a dry run, so to see what they would change first, run them from [CM Database](CM-Database.md) in place of `--run`.

Run both listings again after each page, until the next page is one you are not ready for.

## Check

Each listing's `Next:` line names the page after the one you did. Once each page is done, cm-kit's last line reads `Each step of the walk is done`, or `Each step of the walk is done, with findings open` where a row reads `findings`, and CMDB-kit's reads `Every step is done`.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Run: cm record create` on Set Up The Settings File | The folder has no store, or the store lacks a table a later kit adds | Run `cm record create`, as [Kit Upgrades](Kit-Upgrades.md) gives under Add The Tables cm-kit's Store Lacks |
| `is not a record store`, or `is a folder` | The file named `record.db` is not a store the kit made | Move it away, then run `cm record create` |
| `Next: Start The Workspace, under Start The Folder: no settings.toml` | CMDB-kit looked in another folder than its workspace | Set `CMDB_WORKSPACE`, as [Workspaces](Workspaces.md) gives |
| `not checked:` and the reason | CMDB-kit's password is not set in this terminal, or the server does not answer | Set it, as [Tokens](Tokens.md) gives, and check the `database` section of CMDB-kit's settings file |
| `This step is not one cmdb command` | `--run` was given for a step done in Excel or with Codex, or whose command has a placeholder | Walk that section of the page |
