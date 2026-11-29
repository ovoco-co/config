# Workbooks

This chapter hands each team its records in a workbook and takes the workbook back. The CM Lead writes a workbook for a team, the team fills it in, and the CM Lead reads it into the data files or into a working set. The chapter also has the first workbook of a workspace, and the cycle on which each team confirms its records.

## Before You Begin

- A terminal set up for the kit, in CMDB-kit's workspace folder. Go there with `cd <workspace-folder>` before the first command, since this page's relative paths, such as `trial\files`, start at the terminal's folder. See New Terminal on Workspaces, in the Installation part of cm-kit's manual.

## Team Workbooks

Workbooks hands each team a workbook of the record types it keeps, and takes the returned workbook in. The CM Lead runs it when the teams review their records.

### Behavior

The model folder's `collection-owners.json` names the team that keeps each type.

#### Teams Command

The teams command lists each team with the types it keeps.

#### Write Command

The write command writes a team's workbook, with a sheet for each of its types and a row for each record. The team fills blank cells, adds each record in a row of its own, and marks a value it thinks is wrong with a note or a corrected value.

#### Read Command

The read command takes in the filled blanks and the added rows, and writes the data files of the types that changed. A changed or cleared value is a mark. The read lists each mark and each note for you to decide, and leaves the record as it was. The read stops before writing when a sheet's name is outside the model's types, a column is one the type lacks, or a record it would write breaks a rule of the check.

### Commands

| Command | Result |
| --- | --- |
| `cm cmdb workbooks teams` | Lists each team with the types it keeps |
| `cm cmdb workbooks write` | Writes a team's workbook |
| `cm cmdb workbooks read` | Takes a returned workbook in |

The steps are under Team Workbook under Workbook Round. See Workbook Files on [File Layouts](../Reference/File-Layouts.md) for the layout of a sheet.

## Workbook Round

### Team Workbook

Hand a team a workbook of the records it keeps, and take the returned workbook in. The CM Lead does this when a team reviews its records. See Workbook Files on [File Layouts](../Reference/File-Layouts.md) for the layout and the rules the team follows.

This section also needs these.

- The settings file's `familiar` line under `model`, naming the folder of the model from before the move to the UAF model. A team that keeps its workbook from before the move needs the line. See Model Section on [Settings File](../Reference/Settings-File.md). The team then fills in that workbook as it always has.
- Before the cutover, the data files. After it, a working set, `<working-set-folder>`, from Amendment on [Round Trip](Round-Trip.md). After the cutover the data files are out of date, and the write reads them where `--from` is left out, so give `--from` every time.

#### Teams

PowerShell:

```powershell
cm cmdb workbooks teams
```

Git Bash:

```bash
cm cmdb workbooks teams
```

The command prints each team with its types. `<team>` in the next step is a team's name as printed.

#### Workbook Write

PowerShell:

```powershell
cm cmdb workbooks write --team "<team>" --out <workbook-file>
```

Git Bash:

```bash
cm cmdb workbooks write --team "<team>" --out <workbook-file>
```

After the cutover, add `--from <working-set-folder>`. The command prints `Wrote` and the file, then its sheets and its records. The workbook's Questions sheet asks the team for each required value its records leave blank, and each question Codex asked about them. Send the file to the team with the rules of Workbook Files, on [File Layouts](../Reference/File-Layouts.md), and ask the team to answer the questions it can. To have the team attest its records as well, add `--attest`. See Attestation.

#### Dry Run

When the team returns the workbook, see what the read would take in.

PowerShell:

```powershell
cm cmdb workbooks read <workbook-file> --dry-run
```

Git Bash:

```bash
cm cmdb workbooks read <workbook-file> --dry-run
```

The command prints a line for each type it filled or added to, then each mark, then `Would write` and the data files. For a sheet of the model from before the move, such as Site System, the line names the sheet and the type its rows went into, such as `Site System sheet -> Fielded Capability: added 1, filled 2 blanks`, and a sheet whose rows are all recorded reads `Site System sheet: nothing new`. The error stream counts the marks, and the command exits 1 when there are any. Exit 1 here means marks to decide, not a fault.

#### Workbook Read

PowerShell:

```powershell
cm cmdb workbooks read <workbook-file>
```

Git Bash:

```bash
cm cmdb workbooks read <workbook-file>
```

After the cutover, add `--into <working-set-folder>`, then amend from the working set. The command writes the data files of the types that changed. It takes each answered question in as the record's value at grade C, and closes each answered `none`, `not known`, or `unknown`. It prints `Questions:` with the count answered, closed, and left open. Send the questions left open back with the next workbook.

#### Marks

A value the team changed with a higher grade than the recorded one replaces it, and the read prints `replaced`. A changed value with a lower grade is left out, and the read prints `kept` and `left out`. See Value Precedence under Workbook Files on [File Layouts](../Reference/File-Layouts.md). A mark is a value the team changed with the same grade, or ungraded on both sides, a value it cleared, or a note. The read leaves the record as it was. For each mark, change the record in its data file or the working set, or leave it, and tell the team.

A blank cell on a sheet of the model from before the move leaves the recorded value. A row there that matches more than one record reads `the same as <name>; <name>`, and the read skips it. Ask the team which record it is, and give the row that record's Name.

#### Result

PowerShell:

```powershell
cm cmdb records check
```

Git Bash:

```bash
cm cmdb records check
```

The last line reads `no finding`.

### First Workbook

Fill a workbook with the records from your files, and take it in. The CM Lead does this before the first load, and again for each set of types added later. The model comes with its lists, such as the statuses and the document types. Every other type fills from the workbook. [Everyday Records](../Introduction/Everyday-Records.md) shows the records each everyday job makes, with an example of each.

This section also needs these.

- The schema fitted to your site paperwork, where your site records differ from the kit's. It is fitted when, in CMDB-kit's workspace, `cm cmdb records check --from trial\data` ends with `no finding` and `cm cmdb trial check` counts 0 values not on their lines. With both passing, go on with this section. When either fails, see Schema Fit on [Record Collection](Record-Collection.md).
- Your files on this computer: workbooks, CSV files, and Markdown and text files.
- A freshly made database for a rehearsal, the one the settings file names.
- Excel.

#### Kinds Of Work

An Actual Post names the kind of job it is, a Post, such as System Administrator. An Actual Responsibility names the kind of duty it is, a Responsibility, such as Owner or Author. The workspace starts with neither, so take them in first, from a workbook of their own. Fill it, then take it in. See Dry Run and Workbook Taken In.

PowerShell:

```powershell
cm cmdb workbooks write --types Post Responsibility --out <workbook-file>
```

Git Bash:

```bash
cm cmdb workbooks write --types Post Responsibility --out <workbook-file>
```

The command prints `Wrote <workbook-file>: 2 sheets of types, 0 records`. Write one Post row for each job title on the org chart, and one Responsibility row for each duty the CM plan names.

#### Types

Start with these types, which the other records name. Fill the rest of the model the same way later.

| Type | One record is | Where the list usually is |
| --- | --- | --- |
| Actual Organization | A company, agency, customer, board, team, or vendor, with `organizationType` saying which | The CM plan, the contract, and the org chart |
| Actual Person | A person with a part in the work, with `employer` naming their organization | The org chart and the team rosters |
| Actual Post | One position, naming its Post and, in `organization`, the team or company it is in | The org chart and the roles and skills matrix |
| Fills Post | A person's time in a position, from its `startDate` | The org chart and the team rosters |
| Actual Responsibility | A duty, such as an owner or a team lead, naming the Responsibility, the person, post, or organization it is assigned to in `assignedTo`, and what it is for in `scopeOf` | The CM plan and the roles and skills matrix |
| System | A product the team builds or fields | The product brief and the CM plan's list of configuration items |
| Software | A part of a product | The outline Codex writes, or the software design description, whose paragraphs and file trace list the components. See Component Outline on [Record Collection](Record-Collection.md). |
| Version | A release of a product, or one build of a part, naming what it is a version of in `of`, with its `versionNumber` and, for a build, its `buildNumber` | The document number list for releases, and the software lists for builds |
| Information | A controlled document, with its `revision` and `publishDate` | The document number list and the work product table |
| Actual Location | A place a product is fielded | The site log of the configuration master log |
| Fielded Capability | A system at a site, naming the site in `location`, the System it is in `resourceType`, and its network in `enclave` | The monthly site configuration matrices |
| Actual Resource Role | A build installed on a system at a site, naming the Fielded Capability in `whole`, the build in `version`, and `startDate` and `installedBy` | The monthly status report's install entries |
| Baseline | An approved set of configuration items | The baseline list in the CM plan |

A part's place in its product is a Resource Role. Once that role is taken in, the kit issues the part its CI number, an Alias. See CI Number on [Everyday Records](../Introduction/Everyday-Records.md). What a site should run is a Capability Configuration, naming the site in `location`, the Version, and its `deploymentStatus`. Each of these comes in another workbook, after the records they name are taken in. Each type you added in Schema Fit on [Record Collection](Record-Collection.md) comes in another workbook too.

#### Workbook

Write one workbook for the types you are filling, into a file that does not exist yet. Name a type with spaces in quotation marks.

The trial's notes and decisions are in `trial\findings.md`, not in the workbook. Write each decided word, such as SECRET for Classified, into the record's description as you check the rows. Write the workbook from the trial, with `--from trial\data`, once you fitted the schema to a site. Each type the trial has comes with the trial's records and each row's Source, so you don't type the site's rows again. Each other type comes from your data folder, with the records it has so far. A draft Codex wrote is in the trial too, and comes the same way. See Record Drafts on [Record Collection](Record-Collection.md). Where the trial has the text of its files, each sheet also shows each row's source lines in `Lines`, and names in `Check` each attribute whose value is not on them. Those rows come first. Read each of them against its lines before the rest.

PowerShell:

```powershell
cm cmdb workbooks write --types "Actual Organization" "Actual Person" "Actual Post" "Fills Post" "Actual Responsibility" System Software Version Information "Actual Location" "Fielded Capability" "Actual Resource Role" Baseline --from trial\data --out <workbook-file>
```

Git Bash:

```bash
cm cmdb workbooks write --types "Actual Organization" "Actual Person" "Actual Post" "Fills Post" "Actual Responsibility" System Software Version Information "Actual Location" "Fielded Capability" "Actual Resource Role" Baseline --from trial/data --out <workbook-file>
```

Leave out `--from trial\data` for a workspace that skipped the trial. The command prints a line such as `Wrote <workbook-file>: 13 sheets of types, 0 records`. The count of records is the rows the trial and the data folder put on the sheets. The sheets come in the order to fill them, not the order `--types` gives. The workbook also has the `Fill Order` sheet first, and a hidden sheet of the lists the drop-downs offer. Check each row from the trial against the paperwork, and fill the rest from the source files.

#### Workbook Values

Open the workbook in Excel. The `Fill Order` sheet lists the sheets in the order to fill them.

- `Fill after these sheets` names the sheets to fill before a sheet. Actual Organization comes before System, since System's `developedBy` names an organization.
- `Fill together with` names the sheets that name each other, such as Actual Organization and Actual Location. Fill both, and take them in together.
- `Names these other types` names types outside the workbook, such as Post on the Actual Post row. A row that names one needs that record taken in first, from a workbook of its own.

On each sheet, row 1 has the model's names for the columns, such as `organizationType` and `employer`, and row 2 says what goes in each column, with `Required.` where the model requires a value. Fill from row 3, one record per row.

- The record's name goes in `Name`. Every row needs one, and each row on a sheet needs its own. Other sheets name the record by this Name, so choose one form for each type and keep it. Name a release by its product and number, such as `Example Planner 8.0.1`, and a document by its document number, with its title in `title`. Use that form wherever a row names the record.
- Copy a list from your file, then paste it with Paste Special and Values, so the sheet keeps its drop-downs.
- A column that names another record, such as System's `developedBy`, takes that record's Name exactly, capitals included. A column that names a list offers the list's values in a drop-down, and a value typed in it must match one of them exactly.
- A date is written as `2026-10-15`. A yes or no column takes `yes` or `no`. Several Names in one cell are separated by `; `.
- In `Source`, write where the row came from: the file, and the sheet and row where it has them, such as `Site Log.xlsx, Sites, row 12`. The take-in keeps it beside the record.
- A column stays blank where your files don't give its value. A column whose description ends `Required.` can't stay blank. Get the value from the team that keeps the type, or leave the row out until you have it. Keep to the sheets and columns the workbook has.

Your files can name a value by a word the list does not have, such as `VDD` where the Document Type list has `SVD`. Choose the list's value where they mean the same, and write your files' word in the record's `description`, such as `Called VDD in the document number list`, so the choice is kept with the record. Add a value the list lacks. Write a workbook of that list, such as `--types "Document Type"`, add a row with the value, take it in, and then write another workbook for the types that use it.

You don't need to fill every sheet at once. Fill a few sheets in order, take them in, and write another workbook, under another filename, for the next types. Each workbook shows the records already taken in.

#### Dry Run

See what the take-in would add, before it writes a data file.

PowerShell:

```powershell
cm cmdb workbooks read <workbook-file> --dry-run
```

Git Bash:

```bash
cm cmdb workbooks read <workbook-file> --dry-run
```

Where a row breaks a rule, the command prints each fault at its place, such as `System, row 3, developedBy: names Actual Organization "Tapestrie", which no row or record has`. It then prints the count of faults and `No file written`, and exits 2. Go to that sheet and row in Excel, fix the cell, save, and run the dry run again.

On a workbook that passes, the command prints a line for each sheet, such as `System: added 1, filled 0 blanks`. Then it prints a line such as `Information: 1 row with no Source` for each sheet with rows whose Source is blank, and ends with `Would write 13 data files in <path>`. A filled blank is a value the workbook gave a record the data files already had, in a cell that was blank.

The command also lists marks, and exits 1 when there are any. A take-in with marks that passes the checks still writes its records, and exit 2 is the only refusal. A mark is a Note to CM a row gives, or a value that differs from a record the data files already have. The take-in keeps the recorded value, and lists the mark for you to decide.

- For a note, the line reads like `Fielded Capability North Site planning system 2: note: Matrix gives two system codes.` Do what it asks, then clear the Note to CM cell so the next take-in does not list it again.
- For a changed value, change the record in its data file where the team's value is right, or leave it.

The last line ends with the count, such as `; 1 mark for the CM Lead`. The error stream then has it too, such as `1 mark to decide`.

#### Workbook Taken In

PowerShell:

```powershell
cm cmdb workbooks read <workbook-file>
```

Git Bash:

```bash
cm cmdb workbooks read <workbook-file>
```

The command prints the same lines as the dry run, ending with `Wrote 13 data files in <path>`. It writes a data file for each type that gained records, under `model\data`, and the Source of each row under `model\data\provenance`. Taking the same workbook in again leaves each file as it was, and ends with `Wrote 0 data files in <path>`.

#### Rehearsal Database

Set the password in this terminal. See CMDB-kit Password on Tokens, in the Installation part of cm-kit's manual. Then build the CM tables in the rehearsal database. See CM Tables on CM Tables, in the Configuration part of cm-kit's manual. Run the plan, then the apply where your login may create tables, or the script where it may not, and then the check. Then load the records. See Load on [Records](Records.md). The database then has your records and the model's lists alone. The load's count of records includes the lists' values. `cm cmdb records check` counts them right after `cm cmdb start` makes the workspace, and the load's count is that figure plus the rows you filled.

#### Result

PowerShell:

```powershell
cm cmdb records check
```

Git Bash:

```bash
cm cmdb records check
```

The last line reads `<count> records, no finding`.

## Attestation

Have each team confirm, on a cycle, that the records it keeps are still true. The CM Lead runs the cycle, and each team's lead attests its rows in its workbook. An attestation is a Record Edit with the action `Attested` or `Rejected`, the person, and the time, so the records show who last confirmed each one and when. A record is due when its last attestation is older than its cycle, or when it awaits its first.

This section also needs the team's records taken in. See Team Workbook under Workbook Round.

### Cycles

The model folder's `attestation-cycles.json` gives each cycle in days. The kit's file gives 90 days for the directory's types, Actual Person, Actual Organization, Actual Post, and Fills Post. It gives 30 days for Field Service's types, the sites and installs, and 180 days for every other type. A type's own number comes before its team's, and the team's before the default.

```json
{
  "default": 180,
  "teams": {"Field Service": 30},
  "types": {"Actual Person": 90}
}
```

To change a cycle, change the number in the file, and check the model.

PowerShell:

```powershell
cm cmdb model check
```

Git Bash:

```bash
cm cmdb model check
```

The command ends `no fault`. It names a number that is not a whole number of days above 0, and a team or type the model lacks.

### Records Due

PowerShell:

```powershell
cm cmdb attest list --team "<team>"
cm cmdb attest list --types <type> <type>
```

Git Bash:

```bash
cm cmdb attest list --team "<team>"
cm cmdb attest list --types <type> <type>
```

The command prints a line for each record due. The line opens with the record's type and Name, then says when it was last attested and by whom, or `never attested`, then its cycle. The last line is the team's count of records due. It exits 1 when a record is due, and 0 otherwise. A team's lists are left out. To list a working set's records, give `--from <working-set-folder>`.

### Attestation Workbook

PowerShell:

```powershell
cm cmdb workbooks write --team "<team>" --out <workbook-file> --attest
```

Git Bash:

```bash
cm cmdb workbooks write --team "<team>" --out <workbook-file> --attest
```

Each sheet gains the columns `Attest` and `Attested by` before `Note to CM`. The team's lead writes `Attested` in `Attest` for each row that is true as it stands, or `Rejected` for a thing that is gone, and their name in `Attested by`. A row the team corrects is attested as corrected. Send the workbook. See Team Workbook under Workbook Round.

### Attestations Taken In

Take the returned workbook in. See Workbook Read under Team Workbook under Workbook Round. The read writes a Record Edit for each row marked, with the person and the time, and prints `Attested`, the count, and `rejected` with its count. It adds the actions `Attested` and `Rejected` to the Record Edit Action list where the list lacks them. It refuses any other word in `Attest`.

For each rejected record, the read prints `Rejected:` and the record. The attestation leaves the record in place. Retire the record through a working set where the thing is gone, so it keeps its history. See Amendment on [Round Trip](Round-Trip.md).

### Result

`cm cmdb attest list` for the team exits 0, or lists only records the team has not reached yet. `cm cmdb records measures` gives each team's records attested within their cycle.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `<workbook-file> exists; name a new file` | The file to write exists | Give another name |
| `<team> keeps no type; run cm cmdb workbooks teams` | The team's name is misspelled | Type it as the teams step printed it |
| `<workbook-file>, sheet <sheet>: no type has this sheet` | The team added a sheet | Delete the sheet, or move its contents to the type's sheet |
| `<workbook-file>, sheet <sheet>: no type has this sheet; an earlier model's sheet needs model.familiar` | The sheet is of the model from before the move, and the settings file lacks the `familiar` line | Add the `familiar` line under `model`, naming that model's folder |
| `<model-folder> has no move-map.json; name the folder of the new model` | The model folder was moved before the move wrote its map into it | Copy `move-map.json` from `<kit-folder>\schema\uaf` into the model folder |
| `<sheet> sheet: <type> <name>: <attribute> has no place in <type>` among the faults | A column of the sheet from before the move is outside the UAF model | Leave the column blank in that row, or ask the CM Lead to add the column to the map |
| `<workbook-file>, sheet <sheet>: columns the type lacks: <name>` | The team added a column | Delete the column the message names |
| `<count> faults. No file written`, after each fault by sheet, row, and column | A row the read would write breaks a rule | Fix each cell the lines name in the workbook, with the team where it is the team's, save, and run the dry run again |
| `No type <name>; the closest are <names>` | A type in `--types` is misspelled | Type it as the closest name shows, in quotation marks where it has spaces |
| `<sheet>, rows <row> and <row>: the same Name, <name>` | Rows on one sheet share a Name | Keep one row, or give the other its own Name |
| `<sheet>, row <row>, <column>: names <type> "<name>", which no row or record has`, for a list | The value is not one of the list's values | Choose the list's value from the drop-down, or add the value to the list. See Workbook Values. |
| `<sheet>, row <row>, <column>: names <type> "<name>", which no row or record has`, for a Post or a Responsibility | The kind of job or duty is not taken in | Add it, or choose one already there. See Kinds Of Work. |
| `<sheet> sheet, row <row>, Attest: <name> is not Attested or Rejected` | A row's `Attest` has another word | Write `Attested` or `Rejected`, or leave it blank |
| `attestation-cycles.json <name>: <why>` | The cycles file has a number or a name the kit cannot use | Correct the file as the message says |
| `<model-folder>\attestation-cycles.json has a fault; run cm cmdb model check` | `cm cmdb attest list` or `cm cmdb records measures` read a cycles file with a number it cannot use | Run `cm cmdb model check`, and correct the file as its message says |
