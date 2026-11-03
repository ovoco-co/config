# Filled Manuals

Write a copy of each kit's manual with your values in place of each placeholder, so each later command is copied and pasted as it stands. cm-kit's copy has this Administration section, and cm-kit fills it from cm-kit's settings file, the CMDB-kit and ATC commands on these pages among them. CMDB-kit's copy has CMDB-kit's own record work. The configuration management lead does this after [Workspace Start](Workspace-Start.md), and again after a later page adds a section to a settings file or a value changes. The fill needs no token, no password, and no server.

On Alpha the manuals are the `docs` folders of the clones. On Bravo they are the `docs` folders that came in the first transfer, which [Closed Network Files](Closed-Network-Files.md) puts in the same places, `<kit-repository>\docs` and `<cmdb-kit-folder>\docs`.

## Steps

### Add The Values cm-kit's Settings File Lacks (A/B)

CMDB-kit fills its own folder placeholders from its default layout, which names `<cmdb-kit-folder>` as its folder, where its manual is on both domains, so its settings file needs no line. cm-kit fills a placeholder from the section of its settings file that states the value. `cm record start` wrote a `manual` section with the kit's environment and the clone, and the default folder layout, as [Computer](Computer.md) gives under Folder Layout, fills each folder placeholder no line gives. The SQL Server and the CM database are stated in the `warehouse` section, which [CM Database](CM-Database.md) adds later, so give them now in the `manual` section, where the commands of Workspace Start and CM Database use them. The `sql-user` line is for Bravo, where CMDB-kit signs in with a SQL login. On Alpha, which signs in with Windows, leave it out.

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

Give a line too to each value Kit Installs and Kit Upgrades take that is the same on each install, so their filled commands need no typing: the Python version ATC runs on, ATC's release and your build, and the additions' package name, as ATC's wheel folder names them.

```toml
python-version = "<python-version>"
atc-release = "<atc-release>"
atc-build = "<atc-build>"
additions-package = "<additions-package>"
```

Where the file has no `[manual]` line, add the section as the block shows, since a file that declares a section twice is refused. A token has no line in the settings file, and `<token>` stays a placeholder.

### Fill cm-kit's Manual (A/B)

PowerShell:

```powershell
cm --workspace <workspace-folder> record manual <kit-repository>\docs
```

Bash:

```bash
cm --workspace <workspace-folder> record manual <kit-repository>/docs
```

The kit prints the count of pages and of blocks it filled, then the lines that say what it did not fill, and last the folder it wrote, `output\manual` in the workspace folder.

### Fill CMDB-kit's Manual (A/B)

PowerShell:

```powershell
cmdb --workspace <cmdb-workspace-folder> manual <cmdb-kit-folder>\docs
```

Bash:

```bash
cmdb --workspace <cmdb-workspace-folder> manual <cmdb-kit-folder>/docs
```

The command prints the count of pages and of blocks it filled, then the `Values unused` line, the lines that name what it left, and last the folder it wrote, `output\manual` in CMDB-kit's workspace.

### Read The Filled Copies (A/B)

Open `<workspace-folder>\output\manual\Manual.md` and `<cmdb-workspace-folder>\output\manual\Manual.md`, and follow the rest of Setup from cm-kit's copy. Under a command with a placeholder that has a value, the copy has the line `PowerShell, with your values:` or `Bash, with your values:`, then the command with the value in place. A command with no placeholder is shown once, since it is ready to paste. The running text and the examples of output keep their placeholders, and the Values table of a page names each one.

After a later page adds a section to a settings file, such as the warehouse, the policies, or ATC, fill the manual again with the same command.

## Check

Read each fill's report. The `A settings line would fill` line names no placeholder of a section your team uses. Where it names one, add the line beside it and fill again. The `The reader's` line names the placeholders no file fills. Most stand for a value that differs each time, such as `<tag>` or `<change-id>`, and they stay. Give a line in the `manual` section to one that is the same each time, and fill again. A placeholder of a section your team has no use for, such as a `designs` section where the team keeps no design database, stays.

Each fill exits 0. A fill exits 1 when its `Values unused` line names a line of your `manual` section, which fits no placeholder in a command on any page. A mistyped name is the usual cause.

In cm-kit's copy, Kit Installs' commands show `C:\cm\env\cmdb-env` for `<cmdb-env>`, or your own folder where the `manual` section gives one.

## Failures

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
