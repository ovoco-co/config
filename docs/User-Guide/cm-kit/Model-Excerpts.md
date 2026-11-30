# Model Excerpts

Excerpt works out which components of the product a change touched. The configuration management lead runs it after a change's pull requests complete, and the systems engineering lead uses the result to extract that part of the architecture model as an excerpt. A component is a named part of the product, as the architecture model names it.

## Before You Begin

- A terminal in the workspace folder, where the kits' commands run. See New Terminal on [Workspaces](../../Installation/Workspaces.md).

## Component Lists

### Behavior

Record's files load reads the files each commit on the integration branch changed. It reads a commit once.

- The database designer keeps the file to component map, a sheet whose rows give a path pattern and a component. A file belongs to the component of the first row whose pattern fits the file's path. The map command loads the sheet and makes the store equal to it.
- The designer also keeps a sheet of interfaces, with the component on each side. The interfaces command loads it and makes the store equal to it.

#### Components Command

The components command takes a change. It gathers the files changed by the commits of the change's completed pull requests and finds the component of each. It lists the components, then the interfaces that have a listed component on either side. A component marked as not affected leaves its interfaces off the list. A file that matches zero patterns of the map is named under the list, and the command exits 1, so the map gets fixed. Each row of the map names a component. So a file outside the product, such as a pipeline definition, gets a row too, with a component name the team chooses.

The command also writes the component and interface names to a CSV file. That file has the names of the components and interfaces alone, so it can go to the other network. The kit records that the list was produced.

- The team lead can say that a change did not affect a component, with a reason, and the configuration management lead marks it with the mark command and the team lead's name. A marked component stays on the screen with its reason and is left out of the written file.
- The check command takes a release's tag. It lists the changes the release installs and says whether each has its component list.

### Commands

| Command | Result |
| --- | --- |
| `cm record load files` | Loads the files each commit on the integration branch changed |
| `cm excerpt map <map-file>` | Loads the file to component map |
| `cm excerpt interfaces <interfaces-file>` | Loads the interfaces |
| `cm excerpt components <change-id>` | Lists the components and interfaces a change touched, and writes their names to a file |
| `cm excerpt mark <change-id> <component>` | Marks a component as not affected by a change |
| `cm excerpt check <tag>` | Says whether each change a release installs has its component list |

The steps are under Excerpt and File To Component Map. [Excerpt Files](../../Reference/Excerpt-Files.md) shows the layout of the sheets.

### Records

Excerpt owns the component map, interface, excerpt mark, and excerpt records, and the report files under `output/reports` whose names start with `excerpt-`. Record owns the commit file and commit scan records, since its loader writes them. [Records](../../Reference/Records.md) lists the fields. [Exchanges](../../Reference/Exchanges.md) says who takes the component list.

## File To Component Map

Load the sheet that says which component a file belongs to, and add a line for each file that matches zero patterns. The database designer does this when the map is first made, when the product gains a component, and when a component list names an unmapped file. [Excerpt Files](../../Reference/Excerpt-Files.md) shows the layout of the sheets.

This section needs the following.

- The kit installed on your computer, with its commands in your terminal. [Kits](../../Installation/Kits.md) shows both, and the configuration management lead can do the install with you. Your profile gives each terminal you open the kit's commands. See Kit Commands on [Kits](../../Installation/Kits.md).
- The one workspace folder, which the configuration management lead tells you the place of. Go to it with `cd` and the folder's path before you run a command. One Store For A Network under Record Store on [Concepts](Concepts.md) says why each person works in the same folder. Shared Folder under Record Store says how far such a folder on a shared drive was tried.
- With a single settings file, these commands run with the token variable unset. In the app's workspace, they need a token with Code (Read), to read the repositories' settings. See Scopes on [Tokens](../../Installation/Tokens.md).
- For Components Of A Change, the record loaded. See Excerpt. Those loads need a token.
- The names of the product's components and interfaces, as the architecture model spells them.
- A folder for the map sheet and the interfaces sheet. Keep them where you keep your controlled files, with the team's other sheets. See [Backups](../../Maintenance/Backups.md). The kit reads a sheet from the path you give it and does not change it.

### Map Rows

In the map sheet, add a row for the files that lack a component. For a first map, make a spreadsheet whose first row has the column names below.

```text
Pattern,Component
src/planner/route/*,Route Engine
src/planner/*,Planner
```

A pattern is the path of a file from the repository's top folder, written with forward slashes, such as `src/app.py`. A `*` stands for any run of characters. The kit takes the first row that fits a file, so put a narrow pattern above a wide one.

Where the project has several repositories, one pattern can fit a folder in each of them. Add a `Repository` column, and give such a row the name of its repository. The row then fits that repository's files alone. Map Sheet on [Excerpt Files](../../Reference/Excerpt-Files.md) shows such a sheet.

Each row of the map names a component, and a file that matches zero rows reads as unmapped on each change that touches it. Give the files outside the product a row whose component names what they are, such as `Pipeline And Kit Files`. Those files are the pipeline definitions, the ATC and kit configuration, and the decisions file. The component is then listed on each change that touches them. The team lead marks it as not affected where the change's product work is elsewhere. The systems engineering lead passes it over, since the model's components are the product's alone.

### Dry Run

Save the sheet as a CSV file. To try the sheet before it replaces the map, load it with `--dry-run`. `<map-file>` is the path of that file.

PowerShell:

```powershell
cm excerpt map <map-file> --dry-run
```

Git Bash:

```bash
cm excerpt map <map-file> --dry-run
```

The kit shows the report and leaves the store unchanged.

### Map Load

Load the sheet.

PowerShell:

```powershell
cm excerpt map <map-file>
```

Git Bash:

```bash
cm excerpt map <map-file>
```

The kit shows a report. The `Kept` line counts the rows now in the store, and the `Skipped` line reads `none`.

### Interfaces

Where the product gained or lost an interface, load the interfaces sheet. `<interfaces-file>` is the path of the sheet. The first row of the sheet has these column names.

```text
Interface,Side A,Side B
Route data,Route Engine,Planner
```

Where the team runs the CMDB module, the sheet is `interfaces.csv`, which the configuration management lead writes with the CMDB module's `cm cmdb exchange write`. The exchange writes an interface once the CMDB has a record for it and for the component on each side. Give the lead each interface the CMDB lacks, with its two components, spelled as the map spells them, and ask for a fresh write once they are in the CMDB. Until then, and for a team that keeps its records outside the CMDB module, write the sheet by hand.

PowerShell:

```powershell
cm excerpt interfaces <interfaces-file>
```

Git Bash:

```bash
cm excerpt interfaces <interfaces-file>
```

The kit shows a report with the same lines.

### Components Of A Change

List the components of the change that named the unmapped file. `<change-id>` is the change's id. For a first map, before such a change exists, list the components of any change whose pull requests are complete.

PowerShell:

```powershell
cm excerpt components <change-id>
```

Git Bash:

```bash
cm excerpt components <change-id>
```

The `Unmapped files` line reads `none`. This is the command the configuration management lead runs on Excerpt. It records the change's component list as produced and writes the names file, so tell the lead you ran it. The lead takes the list to the team lead, and then to the systems engineering lead. See Excerpt.

The sheet is the whole map. A row you delete from the sheet leaves the store at the next load, and the files it covered then fall to a later row or become unmapped. The interfaces sheet is the whole list of interfaces the same way, so an interface you add by hand to the exchange's sheet leaves the store at the next load of a fresh write. An interface spelled otherwise in the exchange's sheet is a second interface. A sheet with a skipped row, or with its header row alone, stays out of the store. The kit names the row, shows `Nothing written: correct the skipped rows and load the sheet again`, and leaves the store as it was.

## Excerpt

List the components and interfaces a change touched, and write their names to a file for the systems engineering lead. The configuration management lead does this after the change's pull requests complete into the integration branch. Component Lists describes the module.

This section needs the following.

- A personal access token with the scopes Work Items (Read) and Code (Read), kept in Credential Manager as `cm-kit/CM_TOKEN`, or as `cm-kit/` and the name the settings file's `token_variable` line gives. Work Item Load on [Records](Records.md) shows how to set the variable.
- The file to component map and the interfaces sheet, loaded. See File To Component Map. The database designer loads both before the first excerpt, which comes before the first release's check of the component lists. Until they are loaded, `cm excerpt check` reads `not produced` for each change.
- The id of the change, which is a Feature or a Bug whose Parent field is blank.

### Loads

Load the work items, then the commits and pull requests.

PowerShell:

```powershell
cm record load work-items
```

Git Bash:

```bash
cm record load work-items
```

PowerShell:

```powershell
cm record load code
```

Git Bash:

```bash
cm record load code
```

The kit shows a load report after each.

Load the files the commits changed.

PowerShell:

```powershell
cm record load files
```

Git Bash:

```bash
cm record load files
```

The kit shows a report. Its `New` line counts the commits it read and the files it wrote. The load leaves alone a commit that a load before it read.

### Component List

List the change's components. `<change-id>` is the change's id.

PowerShell:

```powershell
cm excerpt components <change-id>
```

Git Bash:

```bash
cm excerpt components <change-id>
```

The kit shows a table with a row for a component, with the count of files the change touched in it, then a row for an interface that has one of those components on either side. The table's `Note` column is blank until a component is marked, and then reads `not affected:`, the team lead's reason, and the team lead's name in parentheses. Under the table, the `Unmapped files` line reads `none`, and the `File` line gives the path of the names file.

### Review

Have the team lead read the list. Where the team lead is not at your screen, save the showed table from the terminal and send it. Where the team lead finds a component or an interface the change does not affect, mark it. `<component>` is the component's or the interface's name, as the list spells it, `<reason>` is the team lead's reason, and `<name>` is the team lead's name. Put quotation marks round a value with a space in it.

PowerShell:

```powershell
cm excerpt mark <change-id> <component> --reason <reason> --by <name>
```

Git Bash:

```bash
cm excerpt mark <change-id> <component> --reason <reason> --by <name>
```

The kit shows the name as the map or the interfaces sheet spells it, then `marked as not affected by change`, then the id. Capital letters in the name you type do not matter. A second mark of the same name on the same change takes the place of the first, with its reason and name, and the line ends with `in place of the mark by`, the first mark's name, and its reason.

### List After The Review

After a mark, list the components again, so the names file leaves the marked component or interface out.

PowerShell:

```powershell
cm excerpt components <change-id>
```

Git Bash:

```bash
cm excerpt components <change-id>
```

The kit shows the table again, with the marked row's `Note` filled in, and the `File` line gives the path of a names file that leaves that row out. A marked component leaves its interfaces off the list, and a marked interface stays on the list with its reason.

### Names File

Send the newest names file to the systems engineering lead, who extracts those components and interfaces from the architecture model as an excerpt. The file names an interface and not the component on each side, so send the interfaces sheet with it where the systems engineering lead needs the sides. Where the file has to cross to another network, move it. See Transfer on [Transfers](Transfers.md).

`cm excerpt components` exits 0 when each file fits a pattern. It exits 1 when the `Unmapped files` line names a file. Fix the map for that file, and list the components again. See File To Component Map. It also exits 1 with a line `Files not read for commit <commit>; run cm record load files` for a commit of the change whose files the files load has not read. Run `cm record load files`, with `--repository <repository>` for a repository other than the default, and list the components again.

Before a release ships, check its changes. `<tag>` is the release's tag.

PowerShell:

```powershell
cm excerpt check <tag>
```

Git Bash:

```bash
cm excerpt check <tag>
```

The kit shows one row for a change the release installs. The command exits 0 when each row reads `produced` in the `Excerpt` column.

| Excerpt | Meaning | Next action |
| --- | --- | --- |
| `produced` | The change's latest component list mapped each file | The change passes this check |
| `unmapped files` | The change's latest list named a file that matches zero patterns | Fix the map and list the components again |
| `not produced` | The components command has yet to run on the change | List its components |

To remove a mark, run the mark command with `--clear`.

PowerShell:

```powershell
cm excerpt mark <change-id> <component> --clear
```

Git Bash:

```bash
cm excerpt mark <change-id> <component> --clear
```

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `cm: command not found`, or `cm is not recognized` in PowerShell | This terminal lacks the kit's commands | Load your profile. See Kit Commands on [Kits](../../Installation/Kits.md). |
| `No settings file` | The terminal is in another folder than the workspace folder | Go to the workspace folder |
| `<map-file> has no Pattern column`, or another column | The first row of the sheet lacks that column name | Add the column name |
| `Skipped: line 4 (no Component)`, or another line and column | That row's cell in the named column is blank | Fill in the cell |
| `Skipped: line 5 (Route data is on line 2 already)` | A second row names the same interface | Delete one of the rows |
| A file still reads as unmapped | The pattern does not fit the path. A capital letter or a missing folder is the usual cause | Copy the path from the `Unmapped files` line into the pattern, and widen it with `*` |
| `No files load has run; run cm record load files` | The files load has not run | Run the load |
| `No map load has run; run cm excerpt map <file>` | The map has not been loaded | Load the map |
| `<id> is a Bug; its change is <change-id>` | The id is work under a change | Give the change's id, which the message names |
| `Give --reason and --by, or --clear` | The mark command lacks its reason or its name | Add both |
| `<component> is not a component of the map or an interface of the interfaces sheet` | The name differs from the map's or the sheet's in more than its capital letters | Copy the name from the component list |
| `<component> has no mark on change <change-id>` | The clear command names a component the team lead has yet to mark on that change | Leave the change as it is |
| `No tags load has run; run cm record load tags` | The release check needs the tags | Run the tag load |
| `Tag <tag> is not in the store; run cm record load tags` | The tag load has not read the release's tag | Run the tag load |
