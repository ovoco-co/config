# Filled Manuals

Write a copy of the manual with your values in place of each placeholder, so you can copy and paste each later command as it stands. The configuration management lead does this after [Workspaces](Workspaces.md), and again after a later page adds a section to a settings file or a value changes. After this page, you follow the rest of the setup from the filled copy.

cm-kit fills its copy from cm-kit's settings. That copy has each part of the manual that cm-kit and `kit-core` keep, with the CMDB-kit and ATC commands on those pages. CMDB-kit fills a copy of its own pages from its own settings file. The fill needs no password. Where the settings are split among files, the fill reads the repositories' files from the server, so it needs a token with Code (Read). See Scopes on [Tokens](Tokens.md). With a single settings file, it needs no token and no server.

A first copy of cm-kit's manual came from the default folder layout, before the workspace was started. See cm-kit on [Kits](Kits.md). The fill on this page replaces it with a copy that has your values.

On Alpha the manuals are the `docs` folders of the clones. On Bravo they are the `docs` folders that came in the first transfer, which [Closed Network](Closed-Network.md) puts in the same places, `<kit-repository>\docs` and `<cmdb-kit-folder>\docs`.

## Missing Values

The kit fills most placeholders by itself. A folder fills from the default folder layout. A value another section of the settings states, such as the collection or a repository's branch, fills from that section. Values The Settings File States lists them. So the `manual` section has only two kinds of line.

- A folder you keep in another place than the default folder layout. See Folder Layout on [Computer](Computer.md).
- A value no other section states, which the kit cannot know.

Give no line for a value the kit fills by itself. A line of the `manual` section wins over the value the kit reads, so a repeated line keeps the old value in the filled manual after the setting changes.

### Section's File

The `manual` section is in the file of the person who fills the manual, the configuration management lead.

| Your settings | File with the `manual` section |
| --- | --- |
| Split among the app's file, the local file, and each repository's file. The app's `settings.toml` has a `repositories` section | `<workspace-folder>\cm-local.toml`. The kit refuses a `manual` section in the app's `settings.toml` |
| One settings file, with no `repositories` section | `<workspace-folder>\settings.toml` |

CMDB-kit's settings file is `<cmdb-workspace-folder>\settings.toml`. CMDB-kit fills its folders from its own default layout, which names `<cmdb-kit-folder>` as its folder, so its `manual` section needs a line only for a folder kept elsewhere.

### Lines To Add

Open the file the table names, and add the lines under its `[manual]` line. Where the file has no `[manual]` line, add one, since a file with two of them is refused. The name on the left is the placeholder without its angle brackets. Write a backslash twice inside the quotation marks, as TOML requires, and leave quotation marks out of the value itself.

These values are the same on each install, and no other section states them. [Kits](Kits.md), [Upgrades](../Maintenance/Upgrades.md), and [Build Agent](../Configuration/Build-Agent.md) use them.

```toml
[manual]
python-version = "<python-version>"
atc-release = "<atc-release>"
atc-build = "<atc-build>"
additions-package = "<additions-package>"
atc-mirror = "<atc-mirror>"
agent-pool = "<agent-pool>"
agent-folder = "<agent-folder>"
agent-name = "<agent-name>"
service-account = "<service-account>"
```

`<agent-name>` is the agent's name in the pool, which the Agents tab of the pool shows. `<service-account>` is the account the agent's service runs as. Account's Name on [Accounts](Accounts.md) shows how to read it. An agent that runs in a window of its own has no service account, so leave that line out.

Where you set up or replace the build agent, give the path of its package too, such as `agent-package = "C:\\cm\\kits\\vsts-agent-win-x64-4.275.0.zip"`. See Agent Package on [Build Agent](../Configuration/Build-Agent.md).

A folder you keep outside the default layout takes a line the same way. Its name is the folder's placeholder, such as `atc-source` or `wheel-folder`. The table of Folder Layout on [Computer](Computer.md) names each one.

```toml
atc-source = "C:\\work\\atc"
```

The SQL Server and the CM database fill from the `warehouse` section, which [Warehouse](../Configuration/Warehouse.md) adds. The commands of [Workspaces](Workspaces.md) and CM Tables use them earlier. Until the `warehouse` section is written, give them in the `manual` section, and take those lines out once it is.

```toml
sql-server = "<sql-server>"
cm-database = "<cm-database>"
```

A token has no line, and `<token>` stays a placeholder.

## cm-kit Manual

PowerShell:

```powershell
cm --workspace <workspace-folder> record manual <kit-repository>\docs
```

Git Bash:

```bash
cm --workspace <workspace-folder> record manual <kit-repository>/docs
```

The kit shows the count of pages and of blocks it filled, then the lines that say what it did not fill, and the folder it wrote, `output\manual` in the workspace folder. Where the settings list two or more repositories, its last line is `Each repository's copy:`, with the folder of each other repository's copy.

### Each Repository's Copy

The filled copy in `output\manual` has the default repository's values. Each other repository has a whole filled copy of its own, in `output\manual\repositories\<repository>`, with that repository's name, integration branch, release branch, clone, and pipeline in place. A page done once for each repository, such as [Pipelines](../Configuration/Pipelines.md), is followed in each repository's copy in turn. The other values are the same in each copy. A command that records for one repository reads the default repository unless it is told another. In a repository's own copy, each such command has `--repository` and that repository's name after the command, so a decision recorded from the copy goes to that repository's branch. The commands are `cm change list`, `cm intake create`, `cm pipeline audit`, `cm pipeline create`, `cm status parents`, and the `cm governance` commands that take the option.

## CMDB-kit Manual

PowerShell:

```powershell
cmdb --workspace <cmdb-workspace-folder> manual <cmdb-kit-folder>\docs
```

Git Bash:

```bash
cmdb --workspace <cmdb-workspace-folder> manual <cmdb-kit-folder>/docs
```

The command shows the count of pages and of blocks it filled, then the `Values unused` line, the lines that name what it left, and last the folder it wrote, `output\manual` in CMDB-kit's workspace.

## Filled Copies

Open `<workspace-folder>\output\manual\Manual.md` and `<cmdb-workspace-folder>\output\manual\Manual.md`, and follow the rest of Installation and Configuration from cm-kit's copy. Under a command with a placeholder that has a value, the copy has the line `PowerShell, with your values:` or `Bash, with your values:`, then the command with the value in place. A command with no placeholder is shown once, since it is ready to paste. The running text and the examples of output keep their placeholders, and the Values table of a page names each one.

After a later page adds a section to a settings file, such as the warehouse, the policies, or ATC, fill the manual again with the same command.

## Values The Settings File States

The kit knows the values the other sections state, so they need no line in the `manual` section. Where the settings are split, a repository's values come from its `cm-repository.toml`, read from its integration branch on the server.

| Placeholder | Read from |
| --- | --- |
| `<collection>`, `<server>`, `<project>`, `<token-variable>` | The `work_tracking` section |
| `<approved-state>` | The `approved_state` line of the `work_tracking` section. Where the settings have no such line, the kit fills `Approved`, the name it reads an approval from |
| `<default-repository>` | The `code` section's `default` line, or the one repository the settings list |
| `<repository>`, `<integration-branch>`, `<release-branch>`, `<clone-folder>`, `<pipeline>` | Each repository's settings. The filled copy takes the default repository's, and each repository's copy takes its own |
| `<workspace-name>`, `<network>` | The `workspace` section |
| `<workspace-folder>` | The folder the settings file is in |
| `<export-type>`, `<category-field>` | The `intake` section |
| `<server-number-field>` | The line of the `intake.fields` section for the export field that `number_field` names |
| `<group>` | The `policies` section, where one `required_reviewers` section names it |
| `<decision-group>` | The `policies` section, the group of the `required_reviewers` section whose `filename_patterns` has `/cm-decisions.json` |
| `<evidence-store>`, `<requirements-folder>`, `<requirement-field>`, `<sources-folder>` | The `atc` section, the folder where `sources_folders` has one entry |
| `<source-folder>`, `<generated-pattern>`, `<extension>` | The `tracked_files` section, each where its line has one entry |
| `<cm-database>`, `<warehouse-database>` | The `warehouse` section |
| `<sql-server>`, `<sql-port>`, `<sql-user>`, `<password-variable>`, `<database-certificate>` | The `warehouse` section, or the one `designs` section where the settings have no `warehouse` section |
| `<database>`, `<design-server>`, `<design-database>`, `<delivered-database>`, `<scripts-folder>` | The one `designs` section |

A placeholder that the manual has only in running text or in a table is in no command, so a line for it is reported under `Values unused`.

Leave quotation marks out of a value, since the kit adds them where a command needs them. A value goes into each block that has its placeholder, a settings file example and the pipeline definition included, so give a value that is right where the block is used, or leave the placeholder for you to fill by hand.

## Values For Each Shell

The kit writes a Windows path the Git Bash way in a Bash block, with the drive as a folder and forward slashes, so `C:\\cm\\kit` becomes `/c/cm/kit`. In a block of the settings file it writes the path with forward slashes. It leaves a Windows path out of a block of a pipeline definition, since the agent's folders are not your computer's. A Bash value needs no line of its own.

Where a value for Bash is not the converted Windows path, add a `manual.bash` section with that value. On a Linux computer, whose paths a PowerShell block cannot take, add a `manual.powershell` section with the Windows value.

```toml
[manual.bash]
kit-env = "/mnt/c/cm/env/kit-env"
```

## Examples

On the development computer, the `manual` section of `cm-local.toml` had lines for ATC's versions, the additions' package, and the mirror. The folders filled from the default folder layout, and the SQL Server and the CM database from the `warehouse` section. The fill of cm-kit's manual in `C:\cm\projects\cm-workspace` showed this report, and wrote a copy for each repository after the default.

```text
Manual filled: 90 pages, 451 blocks with your values
Values unused: none
A settings line would fill: database (designs.<database>), database-certificate (warehouse.certificate or designs.<database>.certificate), ...
Lines with several entries: policies.required_reviewers.group, which has [<project>]\Team Leads and [<project>]\Project Leads and [<project>]\Chief Engineers
For the PowerShell blocks: none
The reader's: acceptance-id, action, additions-address, agent, ...
Folder: C:\cm\projects\cm-workspace\output\manual
Each repository's copy: Route-Planner in C:\cm\projects\cm-workspace\output\manual\repositories\Route-Planner, ...
```

The fill of CMDB-kit's manual in `C:\cm\projects\cmdb-workspace` showed this report, with no `manual` section in CMDB-kit's settings file.

```text
Manual filled: 22 pages, 29 blocks with your values
Values unused: none
A settings line would fill: none
Lines with several entries: none
For the PowerShell blocks: none
Folder: C:\cm\projects\cmdb-workspace\output\manual
```

## Check

Read each fill's report. The `A settings line would fill` line names no placeholder of a section your team uses. Where it names one, add the line it names and fill again. The `The reader's` line names the placeholders no file fills. Most stand for a value that differs each time, such as `<tag>` or `<change-id>`, and they stay. A placeholder of a section your team has no use for, such as a `designs` section where the team keeps no design database, stays.

`cm record resume` and `cmdb resume` count the fill as done while the copy is as new as the settings. After a change to a settings file, each names this page as next until you fill that kit's manual again.

Each fill exits 0. A fill exits 1 when its `Values unused` line names a line of your `manual` section, which fits no placeholder in a command on any page. A mistyped name is the usual cause.

In cm-kit's copy, the commands of Kits show `C:\cm\env\cmdb-env` for `<cmdb-env>`, or your own folder where the `manual` section gives one.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `manual.`, a line's name, then `belongs in cm-local.toml, not settings.toml` | The settings are split, and the `manual` section is in the app's file | Move the section to `cm-local.toml` |
| `has no Manual.md; give the kit's docs folder` | The folder is another one than the kit's `docs` folder | Correct the path |
| `is the filled copy; give the kit's docs folder` | The folder is `output\manual`, which the command replaces | Give the kit's `docs` folder |
| `Settings file manual.token: a token does not go in the settings file`, or the same for `manual.password` | The `manual` section has a `token` or `password` line | Remove the line |
| `leave the quotation marks out of the value` | A value has a quotation mark inside it | Remove it. The kit adds quotation marks where a command needs them |
| `Settings file manual.`, a line's name, then `must be text` | A value is a number without quotation marks | Put the value in quotation marks |
| `Values unused:` names a line | The name fits no placeholder in a command | Check the name against [Placeholders](../Reference/Placeholders.md) |
| A filled command still shows an old folder or value | A line of the `manual` section repeats a value the kit reads, and wins over it | Take the line out, and fill again |
| `is not UTF-8 text` | A page of the manual was saved in another encoding | Save it as UTF-8, or take a fresh copy of the manual |
| `Cannot declare ('manual',) twice` | The file has two `[manual]` lines | Put the lines under the one `[manual]` line |
