# Exchange

This chapter writes the files cm-kit reads from the records, and reads the accounts cm-kit exports. The CM Lead writes the files after the records change, reviews them, and loads them into cm-kit. The CM Lead also proposes person records from cm-kit's accounts, and reviews them in a workbook. The chapter also writes cm-kit's reviews sheet as review reports.

## Before You Begin

- A terminal set up for the kit, in cm-kit's workspace folder. Go there with `cd <workspace-folder>` before the first command, since this page's relative paths, such as `cmdb\trial\files`, start at the terminal's folder. See New Terminal on Workspaces, in the Installation part of cm-kit's manual.

## Exchange Files

Exchange writes the sheets cm-kit loads, from the records. The CMDB module keeps the configuration items, and cm-kit reads the ones it needs from these files. The CM Lead writes them when the records cm-kit reads change.

### Behavior

The exchange sheets are CSV files in UTF-8, which cm-kit's own commands read unchanged.

#### Write Command

The write command checks the records first, and stops at a fault before it writes a file. Then it writes each sheet that a cm-kit command loads unchanged. Exchange Files on [File Layouts](../Reference/File-Layouts.md) lists the sheets. The command writes a sheet only when a record fills a row of it, since cm-kit's load refuses a sheet whose only line is its header. It also deletes that sheet's file from the last write. The command names each record it left out, with why. It writes a revision row for each document that states a revision, and leaves the other documents out of the lines it prints. The same records give the same bytes.

### Security Domains

A security domain is a network kept apart from the others, where a file crosses in or out only through a reviewed transfer. cm-kit and the CMDB module can be in two security domains. The two meet through files, and the exchange sheets cross from the CMDB module's security domain to cm-kit's. Where both kits are in one security domain, the same files go straight from one kit's folder to the other's. cm-kit's transfer moves a file from one security domain to another, and records the hash of each file before and after the move.

#### Review Before Crossing

Before a file crosses, a reviewer reads it. The exchange sheets are plain CSV text for that reason.

### Commands

| Command | Result |
| --- | --- |
| `cm cmdb exchange write` | Writes the sheets cm-kit loads |
| `cm cmdb exchange people` | Writes a workbook of the person records cm-kit's accounts lack |

The steps are under Exchange Write and cm-kit Accounts. Exchange Files on [File Layouts](../Reference/File-Layouts.md) says where each value comes from.

## Exchange Write

Write the sheets cm-kit loads from the records, and hand each to the person who loads it into cm-kit. The CM Lead writes the sheets when the records cm-kit reads change. Exchange Files on [File Layouts](../Reference/File-Layouts.md) says where each value comes from.

This section also needs these.

- cm-kit installed with its workspace and store, `<cm-kit-folder>`. See cm-kit Workspace on Workspaces, in the Installation part of cm-kit's manual.
- After the cutover, a working set, `<working-set-folder>`. The data files are out of date then, and the write reads them where `--from` is left out.

### Sheets

`<exchange-folder>` is the folder the sheets go in, written in full, since the next step changes folder. A second write replaces the sheets of the first.

PowerShell:

```powershell
cm cmdb exchange write --out <exchange-folder>
```

Git Bash:

```bash
cm cmdb exchange write --out <exchange-folder>
```

After the cutover, add `--from <working-set-folder>`. The command prints a line for each file with its rows, then each record it left out, with why. It exits 1 where it left a record out or left a sheet unwritten. Exit 1 here means records to look at, and the files it wrote are complete.

### cm-kit Load

Each sheet is loaded by the person whose work in cm-kit reads it, in cm-kit's workspace. Where cm-kit is in another security domain, move the folder with cm-kit's transfer first.

| Sheet | Loaded by | cm-kit command |
| --- | --- | --- |
| `install-expected.csv` | The CM Lead | `cm install expect` |
| `services.csv` | The CM Lead | `cm service register` |
| `interfaces.csv` | The database designer | `cm excerpt interfaces` |
| `document-revisions.csv` | The records owner | `cm document register` |
| `cdrls.csv` | The data manager | `cm document cdrls` |
| `release-values.csv` | The CM Lead | `cm release values` |

The CM Lead loads three of them: the expected installs, the services, and the release values.

PowerShell:

```powershell
Set-Location <cm-kit-folder>
cm install expect <exchange-folder>/install-expected.csv
cm service register <exchange-folder>/services.csv
cm release values <exchange-folder>/release-values.csv
```

Git Bash:

```bash
cd <cm-kit-folder>
cm install expect <exchange-folder>/install-expected.csv
cm service register <exchange-folder>/services.csv
cm release values <exchange-folder>/release-values.csv
```

Hand the other three to the database designer, the records owner, and the data manager, with the folder's path. Each loads one with its command in the table. Model Excerpts and Documents, in the User Guide of cm-kit's manual, have the steps.

Load only the files the write printed with a count of rows, which are the files it wrote.

### Result

Each cm-kit load prints `Skipped: none`.

## cm-kit Accounts

Propose person records from the accounts cm-kit read from Azure DevOps Server. The CM Lead does this after cm-kit's people load names an account under `Added` or `No longer on the server`. See People Sync, in the Maintenance part of cm-kit's manual.

The command writes a workbook alone. You review the workbook, and the records stay as they were until `cm cmdb workbooks read` takes it in.

This section also needs these.

- cm-kit's workspace, `<cm-kit-folder>`, with a people load in its store.
- After the cutover, a working set, `<working-set-folder>`.

### Account Files

Write cm-kit's account files, in cm-kit's workspace. cm-kit's export writes them only where `--type` names them.

PowerShell:

```powershell
Set-Location <cm-kit-folder>
cm record export --type account --type group_member
```

Git Bash:

```bash
cd <cm-kit-folder>
cm record export --type account --type group_member
```

The export prints a row for `account.csv` and a row for `group_member.csv`, each with its count of records. It writes them in `output\records` under cm-kit's workspace. That folder is `<records-folder>` in the next command, written in full.

The files have each account's name. Where the CMDB module is in another security domain, move the folder with cm-kit's transfer first.

### Proposed Records

Run the command in the workspace the CMDB module works in, `<workspace-folder>`. `<workbook-file>` is the workbook to write, a file that is not there yet.

PowerShell:

```powershell
Set-Location <workspace-folder>
cm cmdb exchange people <records-folder> --out <workbook-file>
```

Git Bash:

```bash
cd <workspace-folder>
cm cmdb exchange people <records-folder> --out <workbook-file>
```

After the cutover, add `--from <working-set-folder>`. The command prints what it read, the records it proposes, and what it leaves to you. This example is a project with four accounts.

```text
Read account.csv: 4 accounts. Read group_member.csv: 4 memberships
Actual Person proposed: 1
  Kim Vale
Account Access proposed: 2
  EXAMPLE\ana.diaz for Ana Diaz, an Actual Person by Name, in Contributors, Team Leads
  EXAMPLE\kim.vale for Kim Vale, proposed, in Contributors
Already recorded: 1
  EXAMPLE\lee.park: Account Access Lee Park Development, by accountName
Not proposed: 1
  Build\0a1b2c: a build service's account
Groups not recorded: Account Access has no attribute for a group
In the records and not in the export: 1
  Account Access EXAMPLE\omar.reyes, EXAMPLE\omar.reyes, for Omar Reyes
Wrote people.xlsx; review the proposed rows, then run cm cmdb workbooks read people.xlsx
```

An account's unique name is its domain and its sign-in name, joined by a backslash. The command reads a capital letter and a small one as the same when it compares names.

| Line | Reading | Action |
| --- | --- | --- |
| `Actual Person proposed` | The account's display name differs from each Actual Person's Name. The workbook has a row with that Name alone | Fill the person's other values. For a person recorded under another Name, see Review |
| `Account Access proposed` | Each Account Access names another account. The row has the person in `accountFor`, the domain in `domain`, and the sign-in name in `accountName`. `an Actual Person by Name` means a recorded person has the display name as Name | Choose the row's `accountType`, and fill `grantedDate` where you know it |
| `Already recorded` | An Account Access has the sign-in name in `accountName`, or as its Name when its `accountName` is blank. Its `domain` is the account's, or blank. The line ends with the attributes that matched | Leave the record as it is |
| `Not proposed` | The account's domain is `Build`, so it belongs to a build service | Record it for its system by hand, where the team keeps such accounts |
| `Groups not recorded` | Account Access records the account alone, and the server keeps its groups. The groups after `in` are for you to read | Read the groups on the project's Permissions page on the server |
| `In the records and not in the export` | A person's Account Access has a `domain` the export has, and the export lacks its account. The line gives the record's Name, its account, and the person | Check the person left the project. Then end the record. See Ended Accounts |

The command exits 0 whatever it lists. It writes the workbook when it proposes a record or lists one to end. A run with neither shows `No record to propose and none to end, so no workbook is written`.

### Review

Open the workbook. Its `Actual Person` and `Account Access` sheets have the records you have, then the proposed rows. A proposed row's `Source` is `account.csv` and the account's row in that file.

Check each proposed row against the people on the team. Where the person is recorded under another Name, delete the proposed `Actual Person` row. Then write the recorded Name in `accountFor` of the `Account Access` row.

Where the person has another Account Access, fill the proposed row's `accountType` or `grantedDate`. The read refuses two accounts of one person that have the same type and day, or neither.

### Ended Accounts

End each record the command listed under `In the records and not in the export`, once you know the person left the project. In the same workbook, before you take it in, write the day the account ended in the row's `expirationDate`, and choose its `accountStatus`. Where the person left the team, give the person's Fills Post its `endDate`. See Team Member on [Everyday Records](../Introduction/Everyday-Records.md).

The command lists only records whose `expirationDate` is after today.

### Workbook Read

Save the workbook and take it in. See Workbook Round on [Workbooks](Workbooks.md).

PowerShell:

```powershell
cm cmdb workbooks read <workbook-file> --dry-run
cm cmdb workbooks read <workbook-file>
```

Git Bash:

```bash
cm cmdb workbooks read <workbook-file> --dry-run
cm cmdb workbooks read <workbook-file>
```

The dry run prints a line for each type with `added` and its count, then `Would write` and the count of data files. The read prints the same lines and `Wrote`. The records reach the CM database with the next load. See Load on [Records](Records.md).

### Second Run

Run the command again, with another `<workbook-file>`. It prints `Actual Person proposed: 0` and `Account Access proposed: 0`, and each account of a person is under `Already recorded`.

## cm-kit Reviews

Write the reviews of document revisions as review reports. The team fills a reviews sheet, and cm-kit's `cm document reviews` loads it. The CM Lead gives the same sheet to the CMDB module after cm-kit loads it. See Reviews Sheet on Document Files, in the Reference part of cm-kit's manual.

The sheet has one row for each reviewer of a revision. The command writes one Document Review Report for each document and revision. The report names the revision's Information record and the reviewers. It also gives the last day of review, the comments, and the comments still open.

This section also needs these.

- The reviews sheet, `<reviews-file>`, a CSV file.
- An Information record for each document and revision in the sheet, with its `documentNumber` or its Name as the sheet's `Document`, and its `revision`.
- After the cutover, a working set, `<working-set-folder>`.

### Reviews Dry Run

See what the command would write.

PowerShell:

```powershell
cm cmdb exchange reviews <reviews-file> --dry-run
```

Git Bash:

```bash
cm cmdb exchange reviews <reviews-file> --dry-run
```

Under `Would write:`, the command shows a line for each report with `added`, `corrected`, or `unchanged`. A line comes before them for each row skipped and each document or reviewer the records lack. The last line gives the folder and the counts. The files stay as they were.

### Reviews Write

Before the cutover, write the reports into the data files.

PowerShell:

```powershell
cm cmdb exchange reviews <reviews-file>
```

Git Bash:

```bash
cm cmdb exchange reviews <reviews-file>
```

After the cutover, write them into a working set, then amend from it. See Amendment on [Round Trip](Round-Trip.md).

PowerShell:

```powershell
cm cmdb exchange reviews <reviews-file> --into <working-set-folder>
```

Git Bash:

```bash
cm cmdb exchange reviews <reviews-file> --into <working-set-folder>
```

The command shows the same lines. A report on file whose counts changed is `corrected`, and keeps its other values, such as `chairedBy`. Before the cutover, load the records next. See Load on [Records](Records.md).

### Reviews Second Run

Run the command again with the same sheet. Each report's line shows `unchanged`, and the command leaves the files as they were.

## Examples

On the development computer, the steps of cm-kit Accounts ran in Windows PowerShell with the installed kits. cm-kit's workspace, `C:\cm\projects\cm-workspace`, ran its people load on the system's project and wrote the account files.

```text
Record type   File              Rows
account       account.csv       26
group_member  group_member.csv  42
```

The folder of the account files moved by cm-kit's transfer, `north-4`, which read `Result: intact` in the receiving folder `C:\cm\transfer\bravo\north-4`. In the CMDB module's workspace, `C:\cm\projects\cmdb-workspace`, the command read that folder. The output shows the accounts and the domain under made-up names, and leaves out most of the proposed rows.

```text
PS C:\cm\projects\cmdb-workspace> cm cmdb exchange people C:\cm\transfer\bravo\north-4 --out C:\cm\projects\cmdb-workspace\inputs\exchange\people.xlsx
Read account.csv: 26 accounts. Read group_member.csv: 42 memberships
Actual Person proposed: 26
  Ana Diaz
  Lee Park
Account Access proposed: 26
  EXAMPLE\ana.diaz for Ana Diaz, proposed, in Build Engineers, Contributors, DBA, Project Administrators
  EXAMPLE\lee.park for Lee Park, proposed, in Chief Engineers, Contributors, DBA, Product Owners, Project Leads, Team Leads
Already recorded: 0
Not proposed: 0
Groups not recorded: Account Access has no attribute for a group
In the records and not in the export: 0
Wrote C:\cm\projects\cmdb-workspace\inputs\exchange\people.xlsx; review the proposed rows, then run cm cmdb workbooks read C:\cm\projects\cmdb-workspace\inputs\exchange\people.xlsx
```

The project's build service is outside the project's groups, so the export left its account out, and `Not proposed` read 0.

Excel opened the workbook. Its sheets were `Fill Order`, `Actual Person`, `Account Access`, `Questions`, `Evidence`, and `_Lookups`. The `accountType` cell of each proposed row offered a list from the `_Lookups` sheet, which starts with `Hosted Mail`, `Shared Office Account`, and `Restricted Network Account`. A value was chosen from the list in each proposed row, and Excel saved the workbook. The read took it in.

```text
PS C:\cm\projects\cmdb-workspace> cm cmdb workbooks read C:\cm\projects\cmdb-workspace\inputs\exchange\people.xlsx
Actual Person: added 26, filled 0 blanks
Account Access: added 26, filled 0 blanks
Actual Person: 65 rows with no Source
Account Access: 3 rows with no Source
Wrote 2 data files in C:\cm\projects\cmdb-workspace\model\data
```

The lines `rows with no Source` count the records the sheet had before and the files left out. `cm cmdb records check` then ended with the count of records and `no finding`. The second run listed each account under `Already recorded` by `domain and accountName`, and printed `No record to propose and none to end, so no workbook is written`.

The account types were chosen for the run and not by the people who own the accounts. So the data files were put back afterwards from the copy taken before the run.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `The records have <count> findings; run cm cmdb records check` | The check finds a fault, and the files stay as they were | Fix the records. See Records Check under Load on [Records](Records.md). |
| `<file>: no row, not written` | The records fill zero rows of the sheet | Fill the records the sheet needs. See Exchange Files on [File Layouts](../Reference/File-Layouts.md). |
| `<file>: <type> <name>: <why>` | A record was left out | Fill what the line names in the record, and write again |
| `No file <path>` | The folder lacks `account.csv` or `group_member.csv` | Write both in cm-kit's workspace, and name its `output\records` folder. See Account Files |
| `<file>: its first line is not <names>` | The file is not one cm-kit's export wrote, or it was changed | Write the file again with `cm record export`. See Account Files |
| `<path>: not a file cm record export wrote (<why>)` | The file is not UTF-8 text | Write the file again with `cm record export`. See Account Files |
| `<file> exists; name a new file` | A workbook of that name is there | Name another file |
| `Account Access, row <row>, accountFor, accountType, grantedDate: another record has the same` | `cm cmdb workbooks read` found two accounts of one person with the same type and day, or neither | Fill `accountType` or `grantedDate` in the proposed row. See Review |
| `No reviews sheet: <path>` | The sheet is not at the path given | Give the sheet's path |
| `The reviews sheet lacks the column <column>` | The sheet's first line lacks a column cm-kit's sheet has | Write the first line with cm-kit's columns. See Reviews Sheet on Document Files, in the Reference part of cm-kit's manual |
| `<file> line <line>: skipped, <why>` | The row has a blank cell, a count with a fraction or a letter in it, a day written another way, or more open than comments | Fix the row, and run the command again |
| `<file>: <document> <revision>: no Information record states the document and revision` | Each Information record has another number, Name, or `revision` | Add the Information record, or fill its `documentNumber` and `revision` |
| `<file>: <document> <revision>: the reviewer <reviewer> matches no person` | The reviewer differs from each Actual Person's Name and from each account the Account Access records name | Add the person or the account, and run the command again |
