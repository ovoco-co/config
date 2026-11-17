# Filled Manuals

Write a copy of the manual with your values in place of each placeholder, so you can copy and paste each later command as it stands. The configuration management lead does this after [Workspaces](Workspaces.md), and again after a later page adds a section to a settings file or a value changes. After this page, you follow the rest of the setup from the filled copy.

cm-kit fills its copy from cm-kit's settings file. That copy has each part of the manual that cm-kit and `kit-core` keep, with the CMDB-kit and ATC commands on those pages. CMDB-kit fills a copy of its own pages from its own settings file. The fill needs no password. In the app's workspace, it reads the repositories' settings from the server, so it needs a token with Code (Read). See Scopes on [Tokens](Tokens.md). With a single settings file, it needs no token and no server.

A first copy of cm-kit's manual came from the default folder layout, before the workspace was started. See cm-kit on [Kits](Kits.md). The fill on this page replaces it with a copy that has the settings file's values.

On Alpha the manuals are the `docs` folders of the clones. On Bravo they are the `docs` folders that came in the first transfer, which [Closed Network](Closed-Network.md) puts in the same places, `<kit-repository>\docs` and `<cmdb-kit-folder>\docs`.

## Missing Values

CMDB-kit fills its own folder placeholders from its default layout, which names `<cmdb-kit-folder>` as its folder, where its manual is on both domains, so its settings file needs no line. cm-kit fills a placeholder from the section of its settings file that states the value. `cm record start` wrote a `manual` section with the kit's environment and the clone, and the default folder layout fills each folder placeholder no line gives. See Folder Layout on [Computer](Computer.md). The SQL Server and the CM database are stated in the `warehouse` section, which [CM Database](../Configuration/CM-Database.md) adds later, so give them now in the `manual` section, where the commands of [Workspaces](Workspaces.md) and CM Database use them. The `sql-user` line is for Bravo, where CMDB-kit signs in with a SQL login. On Alpha, which signs in with Windows, leave it out.

Open `<workspace-folder>\settings.toml`, and add the lines under its `[manual]` section. The name on the left is the placeholder without its angle brackets. Write a backslash twice inside the quotation marks, as TOML requires, and leave quotation marks out of the value itself.

```toml
[manual]
sql-server = "<sql-server>"
cm-database = "<cm-database>"
sql-user = "<sql-user>"
```

Where the clones are in other folders than the layout's, add a line for each, so the filled pages name the folders you cloned into.

```toml
kit-repository = "<kit-repository>"
cmdb-kit-folder = "<cmdb-kit-folder>"
additions-clone = "<additions-clone>"
atc-source = "<atc-source>"
docs-folder = "<kit-repository>\\docs"
```

A wheel folder, an environment, or a workspace you keep outside the layout takes a line the same way. Its name is the folder's placeholder, such as `wheel-folder` or `cmdb-env`. Folder Layout on [Computer](Computer.md) has each one.

Give a line too to each value that [Kits](Kits.md) and [Upgrades](../Maintenance/Upgrades.md) take and that is the same on each install, so their filled commands need no typing. These are the Python version ATC runs on, ATC's release, your build, and the additions' package name, as ATC's wheel folder names them.

```toml
python-version = "<python-version>"
atc-release = "<atc-release>"
atc-build = "<atc-build>"
additions-package = "<additions-package>"
```

Where the file has no `[manual]` line, add the section as the block shows, since a file that declares a section twice is refused. A token has no line in the settings file, and `<token>` stays a placeholder.

## cm-kit Manual

PowerShell:

```powershell
cm --workspace <workspace-folder> record manual <kit-repository>\docs
```

Git Bash:

```bash
cm --workspace <workspace-folder> record manual <kit-repository>/docs
```

The kit shows the count of pages and of blocks it filled, then the lines that say what it did not fill, and the folder it wrote, `output\manual` in the workspace folder. Where the settings file lists two or more repositories, its last line is `Each repository's copy:`, with the folder of each other repository's copy.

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

The kit knows the values the other sections of the settings file state, so they need no line in the `manual` section. The table lists them. Where you give one of them a line in the `manual` section, the kit fills the value on that line.

| Placeholder | Read from |
| --- | --- |
| `<collection>`, `<server>`, `<project>`, `<token-variable>` | The `work_tracking` section |
| `<approved-state>` | The `approved_state` line of the `work_tracking` section. Where the settings file has no such line, the kit fills `Approved`, the name it reads an approval from |
| `<default-repository>` | The `code` section's `default` line, or the one repository the file lists |
| `<repository>`, `<integration-branch>`, `<release-branch>`, `<clone-folder>`, `<pipeline>` | The repository's table under `code.repositories`. The filled copy takes the default repository's, and each repository's copy takes its own |
| `<workspace-name>`, `<network>` | The `workspace` section |
| `<workspace-folder>` | The folder the settings file is in |
| `<export-type>`, `<category-field>` | The `intake` section |
| `<server-number-field>` | The line of the `intake.fields` section for the export field that `number_field` names |
| `<group>` | The `policies` section, where one `required_reviewers` section names it |
| `<decision-group>` | The `policies` section, the group of the `required_reviewers` section whose `filename_patterns` has `/cm-decisions.json` |
| `<evidence-store>`, `<requirements-folder>`, `<requirement-field>`, `<sources-folder>` | The `atc` section, the folder where `sources_folders` has one entry |
| `<source-folder>`, `<generated-pattern>`, `<extension>` | The `tracked_files` section, each where its line has one entry |
| `<cm-database>`, `<warehouse-database>` | The `warehouse` section |
| `<sql-server>`, `<sql-port>`, `<sql-user>`, `<password-variable>`, `<database-certificate>` | The `warehouse` section, or the one `designs` section where the file has no `warehouse` section |
| `<database>`, `<design-server>`, `<design-database>`, `<delivered-database>`, `<scripts-folder>` | The one `designs` section |

A line of the `manual` section wins over a value the kit reads, in each copy. The SQL Server's placeholders come from the `warehouse` section, or from the one `designs` section where the file has no `warehouse` section.

A placeholder that the manual has only in running text or in a table, such as `<agent-pool>`, is in no command, so a line for it is reported under `Values unused`.

Leave quotation marks out of a value, since the kit adds them where a command needs them. A value goes into each block that has its placeholder, a settings file example and the pipeline definition included, so give a value that is right where the block is used, or leave the placeholder for you to fill by hand.

## Values For Each Shell

Where a value differs between the shells, add a `manual.bash` section with the value for Bash. A folder path is the usual case. Without such a line, the kit writes a Windows path the Git Bash way in a Bash block, with the drive as a folder and forward slashes, so `C:\\cm\\kit` in the settings file becomes `/c/cm/kit`. In a block of the settings file it writes the path with forward slashes. It leaves a Windows path out of a block of a pipeline definition, since the agent's folders are not your computer's.

```toml
[manual.bash]
kit-repository = "/c/work/cm-kit"
kit-env = "/c/work/kit-env"
wheel-folder = "/c/work/wheels"
```

## Examples

On the development computer, the `manual` section of the system's settings file had the lines of Missing Values for the clones, which are outside the default layout, and for ATC's versions and the additions' package. The SQL Server and the CM database came from the `warehouse` section. The fill of cm-kit's manual in `C:\cm\projects\cm-workspace` showed this report, and wrote a copy for each repository after the default.

```text
Manual filled: 85 pages, 396 blocks with your values
Values unused: none
A settings line would fill: database (designs.<database>), database-certificate (warehouse.certificate or designs.<database>.certificate), ...
Lines with several entries: policies.required_reviewers.group, which has Team Leads and Project Leads and Chief Engineers
For the PowerShell blocks: none
The reader's: acceptance-id, action, additions-address, agent, ...
Folder: C:\cm\projects\cm-workspace\output\manual
Each repository's copy: Route-Planner in C:\cm\projects\cm-workspace\output\manual\repositories\Route-Planner, Data-Viewer in C:\cm\projects\cm-workspace\output\manual\repositories\Data-Viewer, Workflow-Control in C:\cm\projects\cm-workspace\output\manual\repositories\Workflow-Control
```

The fill of CMDB-kit's manual in `C:\cm\projects\cmdb-workspace` showed this report. Both fills exited 0, and Git Bash showed the same counts.

```text
Manual filled: 22 pages, 29 blocks with your values
Values unused: none
A settings line would fill: none
Lines with several entries: none
For the PowerShell blocks: none
The reader's: authority-name, count, database-certificate, exchange-folder, file, ...
Folder: C:\cm\projects\cmdb-workspace\output\manual
```

In cm-kit's filled Kits page, the block under `PowerShell, with your values:` read `py -m venv C:\cm\env\cmdb-env`, and the one under `Bash, with your values:` read `py -m venv /c/cm/env/cmdb-env`. `cm record resume` then showed `Filled Manuals` as `done`, shown by `output/manual/Manual.md`.

## Check

Read each fill's report. The `A settings line would fill` line names no placeholder of a section your team uses. Where it names one, add the line beside it and fill again. The `The reader's` line names the placeholders no file fills. Most stand for a value that differs each time, such as `<tag>` or `<change-id>`, and they stay. Give a line in the `manual` section to one that is the same each time, and fill again. A placeholder of a section your team has no use for, such as a `designs` section where the team keeps no design database, stays.

`cm record resume` and `cmdb resume` count the fill as done while the copy is as new as the settings file. After a change to a settings file, each names this page as next until you fill that kit's manual again.

Each fill exits 0. A fill exits 1 when its `Values unused` line names a line of your `manual` section, which fits no placeholder in a command on any page. A mistyped name is the usual cause.

In cm-kit's copy, the commands of Kits show `C:\cm\env\cmdb-env` for `<cmdb-env>`, or your own folder where the `manual` section gives one.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `has no Manual.md; give the kit's docs folder` | The folder is another one than the kit's `docs` folder | Correct the path |
| `is the filled copy; give the kit's docs folder` | The folder is `output\manual`, which the command replaces | Give the kit's `docs` folder |
| `Settings file manual.token: a token does not go in the settings file`, or the same for `manual.password` | The `manual` section has a `token` or `password` line | Remove the line |
| `leave the quotation marks out of the value` | A value has a quotation mark inside it | Remove it. The kit adds quotation marks where a command needs them |
| `Settings file manual.`, a line's name, then `must be text` | A value is a number without quotation marks | Put the value in quotation marks |
| `Values unused:` names a line | The name fits no placeholder in a command | Check the name against [Placeholders](../Reference/Placeholders.md) |
| `is not UTF-8 text` | A page of the manual was saved in another encoding | Save it as UTF-8, or take a fresh copy of the manual |
| `Cannot declare ('manual',) twice` | The settings file has two `[manual]` lines | Put the lines under the one `[manual]` line |
