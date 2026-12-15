# Filled Manuals

Write a copy of the manual with your values in place of each placeholder, so you can paste each command of the pages after this one as it stands. The configuration management lead does this after [Workspaces](Workspaces.md). Do it again when a page adds a section to a settings file, or a value changes. After this page, you follow the rest of the setup from the filled copy.

The kit fills the copy from your settings and from the manual's pages. On Alpha the pages are the `docs` folders of cm-kit's clone. On Bravo they are the `docs` folders the first transfer brought, in the same places under `<kit-repository>`.

Do the sections in this order.

1. Missing Values adds the few values that the `manual` section alone states.
2. cm-kit Manual runs the fill, and reads its report.
3. Filled Copies opens the copy.

A first copy of the manual came from the default folder layout, before the workspace was started. See cm-kit on [Kits](Kits.md). The fill on this page replaces it.

## Missing Values

The kit fills most placeholders by itself. A folder fills from the default folder layout. A value another section of the settings states, such as the collection or a repository's branch, fills from that section. See Values The Settings File States. So the `manual` section has only these kinds of line.

- A folder you keep in another place than the default folder layout. See [Folder Layout](../Reference/Folder-Layout.md).
- A value that this section alone states.

Leave out a value the kit fills by itself. A line of the `manual` section wins over the value the kit reads. So a repeated line keeps its own value in the filled manual after the setting changes.

### Section's File

The `manual` section is in the file of the person who fills the manual, the configuration management lead.

- With a single settings file, the section is in `<workspace-folder>\settings.toml`.
- With the split layout, the section is in `<workspace-folder>\cm-local.toml`. The kit refuses a `manual` section in the app's `settings.toml`.

Settings Layouts on [Concepts](../User-Guide/cm-kit/Concepts.md) says what the two layouts are.

### Lines To Add

1. Open the file Section's File names, in a text editor.

2. Find its `[manual]` line, or add one to a file that lacks it. A file with two `[manual]` lines is refused.

3. Add the lines under it. The name on the left is the placeholder with its angle brackets taken off. Write a backslash twice inside the quotation marks, and leave quotation marks out of the value itself.

   ```toml
   [manual]
   python-version = "<python-version>"
   atc-release = "<atc-release>"
   atc-build = "<atc-build>"
   additions-package = "<additions-package>"
   agent-pool = "<agent-pool>"
   agent-folder = "<agent-folder>"
   agent-name = "<agent-name>"
   service-account = "<service-account>"
   ```

4. Save the file.

These values are the same on each install, and this section alone states them. [Kits](Kits.md), [Upgrades](../Maintenance/Upgrades.md), and [Build Agent](../Configuration/Build-Agent.md) use them. Leave out a line whose page you will not follow, such as the agent's lines on a computer with no build agent.

`<agent-name>` is the agent's name in the pool, which the Agents tab of the pool shows. `<service-account>` is the account the agent's service runs as. Account's Name on [Accounts](Accounts.md) shows how to read it. An agent that runs in a window of its own runs as your account, so leave that line out.

Where you set up or replace the build agent, give the path of its package too, such as `agent-package = "C:\\cm\\kits\\vsts-agent-win-x64-4.275.0.zip"`. See Agent Package on [Build Agent](../Configuration/Build-Agent.md).

A folder you keep outside the default layout takes a line the same way. Its name is the folder's placeholder, such as `atc-wheel-folder` or `wheel-folder`. [Folder Layout](../Reference/Folder-Layout.md) names each one.

```toml
atc-wheel-folder = "C:\\work\\atc-wheels"
```

The SQL Server and the CM database fill from the `warehouse` section, which [Warehouse](../Configuration/Warehouse.md) adds. The commands of [Workspaces](Workspaces.md) and CM Tables use them before that page. Until the `warehouse` section is written, give them in the `manual` section, and take those lines out once it is.

```toml
sql-server = "<sql-server>"
cm-database = "<cm-database>"
```

A token stays in the terminal, so `<token>` stays a placeholder in the copy.

## cm-kit Manual

With the split layout, the fill reads the repositories' files from the server, so it needs a token with Code (Read). See Scopes on [Tokens](Tokens.md). With a single settings file, it reads the files on this computer alone.

1. Run the fill.

   PowerShell:

   ```powershell
   cm --workspace <workspace-folder> record manual <kit-repository>\docs
   ```

   Git Bash:

   ```bash
   cm --workspace <workspace-folder> record manual <kit-repository>/docs
   ```

   The kit writes one filled copy, in `output\manual` in the workspace folder, and shows its report. A fill first deletes what that folder had.

   ```text
   Manual filled: <count> pages, <count> blocks with your values
   Values unused: none
   A settings line would fill: database (designs.<database>), ...
   Lines with several entries: none
   For the PowerShell blocks: none
   The reader's: acceptance-id, action, ...
   Folder: <workspace-folder>\output\manual
   ```

2. Read `Values unused`. It names a line of your `manual` section whose name is no placeholder of the commands. A mistyped name is the usual cause. Correct the name, and fill again. The fill exits 1 while the line names one.

3. Read `A settings line would fill`. It names each placeholder a settings line would fill, with the line. Add the line for a section your team uses, and fill again. A placeholder of a section your team leaves out, such as the `designs` section, stays on the line.

4. Read `Lines with several entries`. It names a settings line with more than one value, such as a second required reviewer group. The kit cannot choose one, so the placeholder stays in the copy, and you type the value you mean.

5. Read `The reader's`. It names the placeholders you fill at each use. Most stand for a value that differs each time, such as `<tag>`, and they stay.

Fill the manual again with the same command after a page adds a section to a settings file, such as the warehouse, the policies, or ATC.

## Filled Copies

Open `<workspace-folder>\output\manual\Manual.md`, and follow the rest of Installation and Configuration from it. The CMDB module's pages are in `<workspace-folder>\output\manual\CMDB`, starting at its `Manual.md`.

Under a command with a placeholder that has a value, the copy has the line `PowerShell, with your values:` or `Git Bash, with your values:`, then the command with the value in place. A command made of fixed text alone is shown once, since it is ready to paste. In an address, a name with a space has `%20` in place of the space, so the address works as it stands.

The text gets your values too, where a placeholder is in backticks, and an example after it, such as `such as 0.22.0`, is taken out. The examples of output keep their placeholders. The Placeholders pages keep theirs too, since they define them.

### Other Repositories (only when the settings list more than one repository)

The filled copy has the default repository's values. A page that is done once for each repository, such as [Pipelines](../Configuration/Pipelines.md), is followed with them for the default repository. For each other repository on your repository list, follow the page again with that repository's values in place of the default's. Values The Settings File States names the placeholders that take a repository's values.

A command that records for one repository reads the default repository unless it is told another. For another repository, give `--repository` and that repository's name after the command. The commands are `cm change list`, `cm intake create`, `cm pipeline audit`, `cm pipeline create`, `cm status parents`, and the `cm governance` commands that take the option.

## Values The Settings File States

The kit knows the values the other sections state, so the `manual` section leaves them out. With the split layout, a repository's values come from its `cm-repository.toml`, read from its integration branch on the server.

- `<collection>`, `<server>`, `<project>`, and `<token-variable>` fill from the `work_tracking` section.
- `<approved-state>` fills from the `approved_state` line of the `work_tracking` section. The kit fills `Approved` until the settings give the line.
- `<default-repository>` fills from the `code` section's `default` line, or is the one repository the settings list.
- `<repository>`, `<integration-branch>`, `<release-branch>`, `<clone-folder>`, and `<pipeline>` fill from the default repository's settings.
- `<settings-branch>` fills from the `branch` line of the `settings` section, with the app's settings file.
- `<workspace-name>` and `<network>` fill from the `workspace` section.
- `<workspace-folder>` is the folder the settings file is in.
- `<other-workspace-folder>` fills from the `workspaces` section of `cm-local.toml`, where it names one folder.
- `<export-type>` and `<category-field>` fill from the `intake` section.
- `<server-number-field>` fills from the line of the `intake.fields` section for the export field that `number_field` names.
- `<group>` fills from the `policies` section, where one `required_reviewers` section names it.
- `<decision-group>` fills from the `policies` section. It is the group of the `required_reviewers` section whose `filename_patterns` has `/cm-decisions.json`.
- `<evidence-store>`, `<requirements-folder>`, `<requirement-field>`, and `<sources-folder>` fill from the `atc` section. The last is the folder where `sources_folders` has one entry.
- `<source-folder>`, `<generated-pattern>`, and `<extension>` fill from the `tracked_files` section, each where its line has one entry.
- `<cm-database>` and `<warehouse-database>` fill from the `warehouse` section.
- `<sql-server>`, `<sql-port>`, `<sql-user>`, `<password-variable>`, and `<database-certificate>` fill from the `warehouse` section, or from the one `designs` section where the settings leave the `warehouse` section out.
- `<database>`, `<design-server>`, `<design-database>`, `<delivered-database>`, and `<scripts-folder>` fill from the one `designs` section.

A placeholder that the manual has only in running text stays out of the commands, so a line for it is reported under `Values unused`.

Leave quotation marks out of a value, since the kit adds them where a command needs them. A value goes into each block that has its placeholder, a settings file example and the pipeline definition included. So give a value that is right where the block is used, or leave the placeholder for you to fill by hand.

## Values For Each Shell

The kit writes a Windows path the Git Bash way in a Bash block, with the drive as a folder and forward slashes, so `C:\\cm\\kit` becomes `/c/cm/kit`. In a block of the settings file it writes the path with forward slashes. It leaves a Windows path out of a block of a pipeline definition, since the agent's folders are not your computer's. The kit makes the Bash value from the Windows one, so one line serves both blocks.

Where a value for Bash is not the converted Windows path, add a `manual.bash` section with that value. On a Linux computer, whose paths a PowerShell block cannot take, add a `manual.powershell` section with the Windows value.

```toml
[manual.bash]
kit-env = "/c/cm/env/kit-env"
```

## Examples

On the development computer, the `manual` section of `cm-local.toml` had lines for ATC's versions, the additions' package, and the patches' address. The folders filled from the default folder layout, and the SQL Server and the CM database from the `warehouse` section. The fill of cm-kit's manual in `C:\cm\projects\cm-workspace` showed this report.

```text
Manual filled: 90 pages, 451 blocks with your values
Values unused: none
A settings line would fill: database (designs.<database>), database-certificate (warehouse.certificate or designs.<database>.certificate), ...
Lines with several entries: policies.required_reviewers.group, which has [<project>]\Team Leads and [<project>]\Project Leads and [<project>]\Chief Engineers
For the PowerShell blocks: none
The reader's: acceptance-id, action, additions-address, agent, ...
Folder: C:\cm\projects\cm-workspace\output\manual
```

## Check

1. Run the fill again. It exits 0, and its `Values unused` line reads `none`.

2. Open the copy's Kits page. Its commands show `C:\cm\env\kit-env` for `<kit-env>`, or your own folder where the `manual` section gives one.

Next, name the accounts the kit signs in through. See [Accounts](Accounts.md).

## Troubleshooting

### Manual Section

#### Section In The App's File

`manual.`, a line's name, then `belongs in cm-local.toml, not settings.toml`

The settings have the split layout, and the `manual` section is in the app's file. Move the section to `cm-local.toml`.

#### Two Manual Lines

`Cannot declare ('manual',) twice`

The file has two `[manual]` lines. Put the lines under the one `[manual]` line.

#### Token In The Section

`Settings file manual.token: a token does not go in the settings file`, or the same for `manual.password`

The `manual` section has a `token` or a `password` line. Take the line out. A token stays in the terminal.

#### Quotation Mark In A Value

`leave the quotation marks out of the value`

A value has a quotation mark inside it. Take it out. The kit adds quotation marks where a command needs them.

#### Value Outside Quotation Marks

`Settings file manual.`, a line's name, then `must be text`

A value is a bare number, written outside quotation marks. Put the value in quotation marks.

### Fill

#### Folder Without A Manual

`has no Manual.md; give the kit's docs folder`

The folder is another one than the kit's `docs` folder. Correct the path.

#### Filled Copy As The Source

`is the filled copy; give the kit's docs folder`

The folder is `output\manual`, which the command replaces. Give the kit's `docs` folder.

#### Page In Another Encoding

`is not UTF-8 text`

A page of the manual was saved in another encoding. Save it as UTF-8, or take a fresh copy of the manual.

### Copy

#### Line Unused

`Values unused:` names a line.

The line's name differs from each placeholder the commands use. Check the name against [Placeholders](../Reference/Placeholders.md).

#### Value That Differs From The Settings

A filled command shows a folder or a value that differs from the settings file.

A line of the `manual` section repeats a value the kit reads, and wins over it. Take the line out, and fill again.
