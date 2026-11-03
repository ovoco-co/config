# Fill The Manual With Your Values

Write a copy of this manual in which each command is shown twice, once with its placeholders and once with your values in their place, ready to copy and paste. The configuration management lead does this once the settings file is written, and again after the kit or a value changes. The pages in the kit's repository stay as they are, true for any workspace.

## Prerequisites

- The kit installed, and the workspace folder with its settings file. This command needs no token and no store.
- The manual on the computer, as a folder with `Manual.md` at its top. It is the `docs` folder of the kit's repository. A copy of the manual you were handed works as well, also one that is filled, since the kit removes the earlier filled blocks before it fills the page again.

## Steps

### Add The Values The Settings File Lacks

`cm record start` writes a `manual` section into a new settings file, with the kit's environment, the kit's folder where the kit runs from a clone of its repository, and your clone. The manual's default folder layout fills each folder placeholder no line gives, such as `<wheel-folder>` with `C:\cm\kits\cm-wheels`; [Computer](../Administration/Computer.md) gives the layout under Folder Layout. For another placeholder you want filled, add a line under the `manual` section, one for each. Where the file has no `[manual]` line, add the section as the block below shows, since a file that declares a section twice is refused. The name on the left is the placeholder without its angle brackets. Write a backslash twice inside the quotation marks, as TOML requires.

```toml
[manual]
kit-repository = "C:\\work\\cm-kit"
kit-env = "C:\\work\\kit-env"
wheel-folder = "C:\\work\\wheels"
```

The kit knows the values the other sections of the settings file state, so they need no line here. The table lists them. Where you give one of them a line in the `manual` section, the kit fills the value on that line.

| Placeholder | Read from |
| --- | --- |
| `<collection>`, `<server>`, `<project>`, `<token-variable>` | The `work_tracking` section |
| `<approved-state>` | The `approved_state` line of the `work_tracking` section. Where the settings file has no such line, the kit fills `Approved`, the name it reads an approval from |
| `<repository>`, `<integration-branch>`, `<clone-folder>` | The `code` section |
| `<further-repository>`, `<further-branch>` | The `code.repositories` section, where it names one repository |
| `<workspace-name>`, `<network>` | The `workspace` section |
| `<workspace-folder>` | The folder the settings file is in |
| `<export-type>`, `<category-field>` | The `intake` section |
| `<server-number-field>` | The line of the `intake.fields` section for the export field that `number_field` names |
| `<pipeline>`, `<group>` | The `policies` section, the group where one `required_reviewers` section names it |
| `<decision-group>` | The `policies` section, the group of the `required_reviewers` section whose `filename_patterns` has `/cm-decisions.json` |
| `<evidence-store>`, `<requirements-folder>`, `<requirement-field>`, `<sources-folder>` | The `atc` section, the folder where `sources_folders` has one entry |
| `<source-folder>`, `<generated-pattern>`, `<extension>` | The `tracked_files` section, each where its line has one entry |
| `<cm-database>`, `<warehouse-database>` | The `warehouse` section |
| `<sql-server>`, `<sql-port>`, `<sql-user>`, `<password-variable>` | The `warehouse` section, or the one `designs` section where the file has no `warehouse` section |
| `<database>`, `<design-server>`, `<design-database>`, `<delivered-database>`, `<scripts-folder>` | The one `designs` section |

### Give The Values Of Each Shell

Where a value differs between the shells, add a `manual.bash` section with the value for Bash. A folder path is the usual case. On a Linux computer the opposite happens: a value that is a Linux path is left as its placeholder in a PowerShell block, the `For the PowerShell blocks` line of the report names it, and a `manual.powershell` section gives the Windows value. Without such a line, the kit writes a Windows path the Git Bash way in a Bash block, with the drive as a folder and forward slashes, so `C:\\cm\\kit` in the settings file becomes `/c/cm/kit`. In a block of the settings file it writes the path with forward slashes. It leaves a Windows path out of a block of a pipeline definition, since the agent's folders are not your computer's.

```toml
[manual.bash]
kit-repository = "/c/work/cm-kit"
kit-env = "/c/work/kit-env"
wheel-folder = "/c/work/wheels"
```

### Fill The Manual

`<docs-folder>` is the folder of the manual.

PowerShell:

```powershell
cm record manual <docs-folder>
```

Bash:

```bash
cm record manual <docs-folder>
```

The kit prints the count of pages and of blocks it filled, then the lines that say what it did not fill, and the folder it wrote. [Reports](../Reference/Reports.md) gives the lines under Manual Fill Report.

### Read The Copy

Open `Manual.md` under `output/manual` in the workspace folder, and read from there.

## Check

Open First Run in the copy. Under a command with a placeholder you gave a value for, the page has the line `PowerShell, with your values:` or `Bash, with your values:`, then the same command with the value in place.

```text
PowerShell:

    cd <kit-repository>

PowerShell, with your values:

    cd C:\work\cm-kit
```

A command with no placeholder is shown once, since it is ready to paste as it is. The kit fills the commands, the settings file examples, and the pipeline definition. It leaves the running text and the examples of output as they are. Where a filled value has a space in it, the kit puts quotation marks round the whole word it is part of, such as a path, and in PowerShell it puts `&` before a quoted command.

The `A settings line would fill` line names no placeholder of a section your team uses. Where it names one, the line beside it is the settings line that would fill it; add the line and fill the manual again. A placeholder of a section your team has no use for, such as a `designs` section where the team keeps no design database, stays on the line. The `Lines with several entries` line names a line with several entries, such as two `sources_folders`, which leaves its placeholder, since a command takes one of them. The `The reader's` line names the placeholders no file fills. Most stand for a value that differs each time, such as `<tag>` or `<change-id>`, and they stay. Give a line in the `manual` section to one that is the same each time for you, such as `<sheet-file>`, and fill the manual again.

The kit fills `<repository>` and `<integration-branch>` from the `code` section, or from a line of the `manual` section. It fills `<further-repository>` and `<further-branch>` where the `code.repositories` section names one repository, and leaves them where it names several, since a command takes one; give each a line in the `manual` section then. The SQL Server's placeholders come from the `warehouse` section, or from the one `designs` section where the file has no `warehouse` section.

The command exits 1 when the `Values unused` line names a line of your `manual` section. Such a line fits no placeholder on any page, and a mistyped name is the usual cause. A placeholder that the manual has only in running text or in a table, such as `<agent-pool>`, is in no command, so a line for it is reported as unused.

A token has no line in the settings file. The kit refuses a `token` line, and `<token>` stays a placeholder. Leave quotation marks out of a value, since the kit adds them where a command needs them. A value goes into each block that has its placeholder, a settings file example and the pipeline definition included, so give a value that is right where the block is used, or leave the placeholder for you to fill by hand.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `<docs-folder> has no Manual.md; give the kit's docs folder` | The folder is another one than the kit's `docs` folder | Correct the path |
| `Settings file manual.token: a token does not go in the settings file` | The `manual` section has a `token` line | Remove the line |
| `leave the quotation marks out of the value` | A line of the `manual` section has a quotation mark inside its value | Remove it. The kit adds quotation marks where a command needs them |
| `Values unused:` names a line | The name fits no placeholder | Check the name against [Placeholders](../Reference/Placeholders.md) |
