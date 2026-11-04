# Produce A Model Excerpt

List the components and interfaces a change touched, and write their names to a file for the systems engineering lead. The configuration management lead does this after the change's pull requests complete into the integration branch. [Excerpt](../Overviews/Excerpt.md) describes the module.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. [Set Up The Settings File](Set-Up-The-Settings-File.md) covers them.
- A personal access token with the scopes Work Items (Read) and Code (Read), in the `CM_TOKEN` environment variable, or in the variable the settings file's `token_variable` line names. [Load The Work Items](Load-The-Work-Items.md) shows how to set the variable.
- The file to component map and the interfaces sheet, loaded, as [Fix The File To Component Map](Fix-The-File-To-Component-Map.md) covers. The database designer loads both before the first excerpt, which comes before the first release's check of the component lists. Until they are loaded, `cm excerpt check` reads `not produced` for each change.
- The id of the change, which is a Feature or a Bug with no parent.

## Steps

### Load The Changes

Load the work items, then the commits and pull requests.

PowerShell:

```powershell
cm record load work-items
```

Bash:

```bash
cm record load work-items
```

PowerShell:

```powershell
cm record load code
```

Bash:

```bash
cm record load code
```

The kit prints a load report after each.

### Load The Files

Load the files the commits changed.

PowerShell:

```powershell
cm record load files
```

Bash:

```bash
cm record load files
```

The kit prints a report. Its `New` line counts the commits it read and the files it wrote. A commit read by an earlier load is left alone.

### List The Components

List the change's components. `<change-id>` is the change's id.

PowerShell:

```powershell
cm excerpt components <change-id>
```

Bash:

```bash
cm excerpt components <change-id>
```

The kit prints a table with a row for a component, with the count of files the change touched in it, then a row for an interface that has one of those components on either side. The table's `Note` column is empty until a component is marked, and then reads `not affected:`, the team lead's reason, and the team lead's name in brackets. Under the table, the `Unmapped files` line reads `none`, and the `File` line gives the path of the names file.

### Review The Components

Have the team lead read the list. Where the team lead is not at your screen, save the printed table from the terminal and send it. Where the team lead finds a component or an interface the change does not affect, mark it. `<component>` is the component's or the interface's name, as the list spells it, `<reason>` is the team lead's reason, and `<name>` is the team lead's name. Put quotation marks round a value with a space in it.

PowerShell:

```powershell
cm excerpt mark <change-id> <component> --reason <reason> --by <name>
```

Bash:

```bash
cm excerpt mark <change-id> <component> --reason <reason> --by <name>
```

The kit prints the name as the map or the interfaces sheet spells it, then `marked as not affected by change`, then the id. Capital letters in the name you type do not matter. A second mark of the same name on the same change takes the place of the first, with its reason and name, and the line ends with `in place of the mark by`, the first mark's name, and its reason.

### List The Components Again

After a mark, list the components again, so the names file leaves the marked component or interface out.

PowerShell:

```powershell
cm excerpt components <change-id>
```

Bash:

```bash
cm excerpt components <change-id>
```

The kit prints the table again, with the marked row's `Note` filled in, and the `File` line gives the path of a names file that leaves that row out. A marked component brings in no interface, and a marked interface stays on the list with its reason.

### Send The Names File

Send the newest names file to the systems engineering lead, who extracts those components and interfaces from the architecture model as an excerpt. The file names an interface and not the component on each side, so send the interfaces sheet with it where the systems engineering lead needs the sides. Where the file has to cross to another network, move it as [Request And Record A Transfer](Request-And-Record-A-Transfer.md) shows.

## Check

`cm excerpt components` exits 0 when each file fits a pattern. It exits 1 when the `Unmapped files` line names a file. Fix the map for that file, as [Fix The File To Component Map](Fix-The-File-To-Component-Map.md) shows, and list the components again.

Before a release ships, check its changes. `<tag>` is the release's tag.

PowerShell:

```powershell
cm excerpt check <tag>
```

Bash:

```bash
cm excerpt check <tag>
```

The kit prints one row for a change the release installs. The command exits 0 when each row reads `produced` in the `Excerpt` column.

| Excerpt | Meaning | Next action |
| --- | --- | --- |
| `produced` | The change's latest component list had no unmapped file | None |
| `unmapped files` | The change's latest list named a file that fits no pattern | Fix the map and list the components again |
| `not produced` | The change has no component list yet | List its components |

To remove a mark, run the mark command with `--clear`.

PowerShell:

```powershell
cm excerpt mark <change-id> <component> --clear
```

Bash:

```bash
cm excerpt mark <change-id> <component> --clear
```

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No files load has run; run cm record load files` | The files load has not run | Run the load |
| `No map load has run; run cm excerpt map <file>` | The map has not been loaded | Load the map |
| `<id> is a Bug; its change is <change-id>` | The id is work under a change | Give the change's id, which the message names |
| `Give --reason and --by, or --clear` | The mark command lacks its reason or its name | Add both |
| `<component> is not a component of the map or an interface of the interfaces sheet` | The name differs from the map's or the sheet's in more than its capital letters | Copy the name from the component list |
| `<component> has no mark on change <change-id>` | The clear command names a component with no mark | None needed |
| `No tags load has run; run cm record load tags` | The release check needs the tags | Run the tag load |
| `Tag <tag> is not in the store; run cm record load tags` | The tag load has not read the release's tag | Run the tag load |
