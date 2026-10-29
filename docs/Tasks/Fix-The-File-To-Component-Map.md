# Fix The File To Component Map

Load the sheet that says which component a file belongs to, and add a line for a file that fits no pattern. The database designer does this when the map is first made, when the product gains a component, and when a component list names an unmapped file. [Excerpt Files](../Reference/Excerpt-Files.md) shows the layout of the sheets.

## Prerequisites

- The kit installed on your computer, with its environment active in your terminal. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) shows both, and the configuration management lead can do the install with you. Activate the environment again in each terminal you open.
- The one workspace folder, which the configuration management lead tells you the place of. Go to it with `cd` and the folder's path before you run a command. [Record Store](../Concepts/Record-Store.md) says under One Store why each person works in the same folder, and how far such a folder on a shared drive has been tried.
- These commands need no token.
- For the last step, the record loaded as [Produce A Model Excerpt](Produce-A-Model-Excerpt.md) shows. Those loads need a token.
- The names of the product's components and interfaces, as the architecture model spells them.
- A folder for the map sheet and the interfaces sheet. Keep them where you keep your controlled files, as [Back Up The Store](Back-Up-The-Store.md) says of a team's sheets. The kit reads a sheet from the path you give it and does not change it.

## Steps

1. In the map sheet, add a row for the files that lack a component. For a first map, make a spreadsheet whose first row has the column names below.

   ```text
   Pattern,Component
   src/planner/route/*,Route Engine
   src/planner/*,Planner
   ```

   A pattern is the path of a file, with forward slashes and no leading slash. A `*` stands for any run of characters. The kit takes the first row that fits a file, so put a narrow pattern above a wide one.

   The kit has no value that means no component, and a file that fits no row reads as unmapped on each change that touches it. Give the files outside the product a row whose component names what they are, such as `Pipeline And Kit Files`. Those files are the pipeline definitions, the ATC and kit configuration, and the decisions file. The component is then listed on each change that touches them. The team lead marks it as not affected where the change's product work is elsewhere. The systems engineering lead passes it over, since the model has no such component.

2. Save the sheet as a CSV file, and load it. `<map-file>` is the path of that file.

   PowerShell:

   ```powershell
   cm excerpt map <map-file>
   ```

   Bash:

   ```bash
   cm excerpt map <map-file>
   ```

   The kit prints a report. The `Kept` line counts the rows now in the store, and the `Skipped` line reads `none`.

3. Where the product gained or lost an interface, load the interfaces sheet. `<interfaces-file>` is the path of the sheet. The first row of the sheet has these column names.

   ```text
   Interface,Side A,Side B
   Route data,Route Engine,Planner
   ```

   Where the team runs CMDB-kit, the sheet is `interfaces.csv`, which the configuration management lead writes with CMDB-kit's `cmdb exchange write`. The exchange writes an interface once the CMDB has a record for it and for the component on each side. Give the lead each new interface with its two components, spelled as the map spells them, and ask for a fresh write once they are in the CMDB. Until then, and where the team runs no CMDB-kit, write the sheet by hand.

   PowerShell:

   ```powershell
   cm excerpt interfaces <interfaces-file>
   ```

   Bash:

   ```bash
   cm excerpt interfaces <interfaces-file>
   ```

   The kit prints a report with the same lines.

4. List the components of the change that named the unmapped file. `<change-id>` is the change's id. For a first map, with no such change yet, list the components of any change whose pull requests are complete.

   PowerShell:

   ```powershell
   cm excerpt components <change-id>
   ```

   Bash:

   ```bash
   cm excerpt components <change-id>
   ```

   The `Unmapped files` line reads `none`. This is the command the configuration management lead runs on [Produce A Model Excerpt](Produce-A-Model-Excerpt.md). It records the change's component list as produced and writes the names file, so tell the lead you ran it. The lead takes the list to the team lead, and then to the systems engineering lead, as that page gives from the step that has the team lead read the list.

## Check

The sheet is the whole map. A row you delete from the sheet leaves the store at the next load, and the files it covered then fall to a later row or become unmapped. The interfaces sheet is the whole list of interfaces the same way, so an interface you add by hand to the exchange's sheet leaves the store at the next load of a fresh write. An interface spelled otherwise in the exchange's sheet is a second interface. A sheet with a skipped row, or with no rows, is not loaded. The kit names the row, prints `Nothing written: correct the skipped rows and load the sheet again`, and leaves the store as it was.

To try a sheet before it replaces the map, add `--dry-run` to the load. The kit prints the report and leaves the store unchanged.

PowerShell:

```powershell
cm excerpt map <map-file> --dry-run
```

Bash:

```bash
cm excerpt map <map-file> --dry-run
```

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `cm: command not found`, or `cm is not recognized` in PowerShell | The kit's environment is not active in this terminal | Activate it, as [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) shows |
| `No settings file` | The terminal is in another folder than the workspace folder | Go to the workspace folder |
| `<map-file> has no Pattern column`, or another column | The first row of the sheet lacks that column name | Add the column name |
| `Skipped: line 4 (no Component)`, or another line and column | That row has an empty cell | Fill in the cell |
| `Skipped: line 5 (Route data is on line 2 already)` | A second row names the same interface | Delete one of the rows |
| A file still reads as unmapped | The pattern does not fit the path. A capital letter or a missing folder is the usual cause | Copy the path from the `Unmapped files` line into the pattern, and widen it with `*` |
