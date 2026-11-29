# File Layouts

This page gives the layout of each file the kit writes for a person or for another program to read. It has a team's workbook, a working set, the sheets of the exchange, a decision file, and the files of a trial.

## Workbook Files

`cm cmdb workbooks write` writes a workbook for a team or for the types the CM Lead names, in the layout below, and the team fills it in by the rules below. See Team Workbook and First Workbook on [Workbooks](../User-Guide/Workbooks.md) for the CM Lead's steps.

### Sheets

The workbook has a sheet for each type the team keeps, or each type `--types` names, named for the type, then the sheets `Questions` and `Evidence`. A workbook of types starts with the sheet `Fill Order`, which lists each sheet in the order to fill it. Its column `Fill after these sheets` names the sheets to fill before it. `Names these other types` names each type its rows can name whose sheet the workbook leaves out. `Fill together with` names the sheets to fill with it because they name each other. A type the `Names these other types` column names needs records before the read only where a row names one. A hidden sheet, `_Lookups`, keeps the lists the drop-downs offer. A name longer than 31 characters is cut to 31, and a character Excel refuses in a sheet name becomes a hyphen.

| Row | Contents |
| --- | --- |
| Row 1 | `Name`, each attribute's name, `Source`, `Grade`, and `Note to CM`, with `Lines` and `Check` before `Note to CM` in a workbook written from a trial |
| Row 2 | Each attribute's description, with `Required.` where the model requires it |
| From row 3 | One record per row |

Row 1, row 2, and the Name column stay in place while you scroll. A list of references is the Names joined by `; `. A column that names a lookup, such as a status, offers the lookup's values in a list. In a workbook of types, a column that names a type with a sheet in the workbook offers that sheet's Names. `Source` says where the row came from, and the read keeps it beside the record, in the data folder's `provenance` folder.

### Grades

`Grade` says how far the row's Source can be trusted. The read keeps it beside the Source, and the CM Lead's workbook shows it again.

| Grade | Source |
| --- | --- |
| A | A source of record, such as a contract or a signed baseline |
| B | An approved plan, a register, or a report |
| C | A person's word, with the person and the day on the Evidence sheet |
| D | A draft a person is still to confirm, such as Codex's |

A grade the team types replaces the one recorded, whether it is higher or lower. The kit's own commands only raise a grade, so a Codex draft of a record graded B leaves it B.

### Value Precedence

Where a row gives a value that differs from the recorded one, the grades decide. The incoming value's grade is its Evidence row's, or its row's `Grade`. The recorded value's grade is its own, or its record's.

| Grades | The read |
| --- | --- |
| The incoming grade is higher | Writes the incoming value, with its row's Source and grade as the value's own, and prints `replaced` with both values and grades |
| The incoming grade is lower | Keeps the recorded value, and prints `kept` and `left out` with both |
| The same grade, or either lacks a grade | Keeps the recorded value, and prints a mark for the CM Lead to decide |

A cleared cell is always a mark. `cm cmdb trial rows` decides the same way, with each layout's grade as the incoming grade, and `cm cmdb trial take` with grade D, so a draft leaves each graded value as it is.

### Attestation Columns

A workbook written with `--attest` has the columns `Attest` and `Attested by` before `Note to CM`. The team's lead writes `Attested` for each row that is true as it stands, or `Rejected` for a thing that is gone, and their name. The read writes a Record Edit for each, with the person and the time. See Cycles under Attestation on [Workbooks](../User-Guide/Workbooks.md).

### Questions Sheet

The `Questions` sheet asks the team for each required value a record on the workbook's sheets leaves blank, one row for each. It also has a row for each question Codex asked when it drafted from a document that left the value out, with the lines it looked at. Each question is asked until it is answered or closed.

Each row names the record by its type and Name, then the attribute, the question, and where the value was looked for. The team writes its answer in `Answer`, and in the columns after it says where the answer comes from, who gave it, and on what day. An answer the attribute keeps as a link names the record by its Name.

The read takes each answer in as the record's value at grade C, a person's word, with the answer's source, the person, and the day as the value's own source. Value Precedence applies, so an answer replaces a draft's value of grade D and leaves a contract's value of grade A as it is. An answer of `none`, `not known`, or `unknown` leaves the value blank and closes the question, so the workbooks written after it drop the question. A row whose answer cell is blank stays open. The read refuses a row whose type, Name, or attribute is not there, and leaves the data files as they were. Into a trial folder, it lists that row as a fault and writes the rest.

### Evidence Sheet

The `Evidence` sheet gives a value its own source where it differs from its record's, one row per value, in place of a source column for each attribute. Each row is one value. It names the record by its type and Name, then the attribute. Then it gives where the value came from, its grade, who gave or confirmed it, and on what day. For example, a team that corrects a system's site from the contract writes a row for that system, `location`, the contract's section, and `A`. The read keeps each row with its record, and the next workbook shows it again. The read refuses a row whose type, Name, or attribute is not there, or whose grade is not A, B, C, or D, and leaves the data files as they were.

### Trial Columns

A workbook written from a trial's data, such as with `--from trial\data`, where the trial has its text in `trial\text`, has two more columns. `Lines` gives the lines the row's Source names, each led by its number, so you read the source beside the values. `Check` names each attribute whose value is not on those lines, and the rows with a `Check` come first on their sheet. Check those values against their lines first. The read leaves both columns out of the records.

Each column but a number, a yes or no, or a date is formatted as text, and so is each cell the kit fills in it. A version typed as `8.10` is taken in as `8.10`, not as the number `8.1`, a part number `0123` keeps its zero, and a date typed in a text column stays as typed. The team can type over a value the sheet already has, and Excel 16 keeps it as typed when the workbook is saved.

### Workbooks Of The Model Before UAF

A team may keep filling in the workbook it had before the move to the UAF model, with its sheets such as Deployment Site, Site System, and Document. Name that model's folder in the settings file's `familiar` line. The read then takes each such sheet's rows through the map the move used, `move-map.json` in the model folder, so the read writes each row as the records the move would have made of it: a Site System row becomes a Fielded Capability at its site. The team works with the sheets and columns it knows, and the map gives each its UAF type.

A sheet of the model before UAF is read with these differences from a sheet the kit writes.

- A blank cell leaves the recorded value as it is.
- A list adds the values it names, and keeps the values recorded.
- A value that differs only in capitals, or a description the recorded one already contains, counts as the same value.
- A row changes only its own record. The other records the map makes from it, such as a Responsibility, are added where the store lacks them, and otherwise left as recorded.
- A row whose Name the store lacks, but whose identifying values are those of one recorded record, such as a Capability Configuration's site and version, fills that record.

A sheet named for a type both models have is read as the type of the model before UAF where one of its columns belongs to that type alone.

### Filling In

Give the team these rules with the workbook.

- Fill a blank cell.
- Add a record as a row of its own, with a Name the sheet does not use.
- Leave a value the sheet already has as it is. Where it looks wrong, write why in `Note to CM`, or type the value you think is right. The CM Lead decides it.
- Paste values only, so a cell keeps the text format.
- Answer each question on the Questions sheet you can, with its source, your name, and the day. Write `not known` where your team does not know it.
- Give each row you add or change its `Source` and `Grade`. Where one value has a source of its own, add a row on the Evidence sheet.
- Keep the sheets and the columns as the kit wrote them. Save the workbook as `.xlsx`.

## Working Set Files

A working set is the folder `cm cmdb sets export` writes. See Working Set under Working Sets on [Round Trip](../User-Guide/Round-Trip.md) for how one is used.

### Folder

The folder has one data file for each type that has records, and `manifest.json`. See Data Files under Check Rules on [Record Types](Record-Types.md) for a data file's layout.

### Manifest

```json
{
  "workspace": "Example Team",
  "database": "CM",
  "server": "SQL01",
  "collation": "SQL_Latin1_General_CP1_CI_AS",
  "taken_at": "2026-10-15T08:00:00.123456",
  "counts": {
    "System": 17,
    "Fielded Capability": 15
  }
}
```

| In the file | Meaning |
| --- | --- |
| `workspace` | The settings file's `name` line |
| `database`, `server` | The database the working set came from, and the server it is on. The amend refuses a working set from another database |
| `collation` | The database's collation, which decides how names compare |
| `taken_at` | The time of the export by the server's clock, in UTC. The amend compares it with the cutover and the database's last write |
| `counts` | Each type's records when the working set was taken. The reconcile counts the records in the data files themselves, so a change made in the folder since shows |

Leave the manifest as the command wrote it.

## Exchange Files

`cm cmdb exchange write` writes the sheets below, each with where its values come from. Each is a CSV file in UTF-8 that cm-kit's own command reads unchanged. cm-kit's own reference pages give the columns of each sheet it loads, one page for each load command in the table below.

| File | Contents | cm-kit loads it with |
| --- | --- | --- |
| `install-expected.csv` | What each fielded system should run | `cm install expect` |
| `services.csv` | The shared services | `cm service register` |
| `interfaces.csv` | The interfaces between kinds of software | `cm excerpt interfaces` |
| `document-revisions.csv` | The approved document revisions | `cm document register` |
| `cdrls.csv` | The CDRL list, which cm-kit checks each deliverable of its submissions sheet against | `cm document cdrls` |
| `release-values.csv` | The values of each tagged release's Software Version Description, which cm-kit writes from them and its own records | `cm release values` |

### Account Files

Of the files cm-kit's `cm record export` writes, `cm cmdb exchange people` reads `account.csv` and `group_member.csv` alone. Each is a CSV file in UTF-8 whose first line is its columns. Record Export Files, in the Reference part of cm-kit's manual, gives their layout.

| File | Columns | Reading |
| --- | --- | --- |
| `account.csv` | `unique_name`, `display_name` | One account in a group of the project. The unique name is the domain and the sign-in name, joined by a backslash |
| `group_member.csv` | `group_name`, `unique_name` | One account's membership of one group |

The command writes a workbook with the sheets of `cm cmdb workbooks write --types "Actual Person" "Account Access"`. See Workbook Files. A proposed row has these values, and its other cells are blank.

| Sheet | Column | Value |
| --- | --- | --- |
| `Actual Person` | `Name` | The account's display name, or its sign-in name for an account whose display name is blank |
| `Actual Person` | `Source` | `account.csv` and the account's row in the file |
| `Account Access` | `Name` | The account's unique name |
| `Account Access` | `accountFor` | The person's Name |
| `Account Access` | `domain` | The part of the unique name before the backslash |
| `Account Access` | `accountName` | The part of the unique name after the backslash |
| `Account Access` | `Source` | `account.csv` and the account's row in the file |

The sheets keep the person and the account, the two the model has attributes for, so a group's membership stays in `group_member.csv`.

### Sources

A fielded system, a Fielded Capability, should run the version that the capability configurations at its location name, among those shipped or installed. The kit lists the systems of a location whose capability configurations name one version.

A shared service is a Service with an owner now: a current Actual Responsibility marked `ResponsibleOwner` names its owner, a person, a post, or an organization. Its host, version, and support end come from the actual resources that provide it now. An interface, a Resource Interface, needs both of its sides. A document revision is an Information record with a revision, a publish date, and a library item with a location that names it. Its Document is the record's `documentNumber`, or its Name where `documentNumber` is blank. Its Title is the record's title, or its Name where the title is blank, and Approved By is the person its Author responsibility names. A CDRL needs its `cdrlNumber`, which the submissions sheet names it by. Its `Title` is the record's title, or its Name where the title is blank.

A release is in `release-values.csv` under each Git tag its `releaseTags` attribute names. cm-kit reads tagged releases alone, so the sheet and the report list each release with a tag. The report names each tagged release whose records lack a value, with the attribute that would give it, such as `no Information.documentNumber on its version description document`. A model whose releases are all untagged skips `release-values.csv`, and the run passes.

### Release Values Columns

`release-values.csv` has one row for each value of each release, sorted by tag, then part, then name.

| Column | Value |
| --- | --- |
| `Tag` | The release's Git tag |
| `Part` | `field`, `component`, `supplied`, or `document` |
| `Name` | A field's name, a component's name, the name of the product a supplied version is a version of, or a document's number, or its Name where its number is blank |
| `Value` | A field's value, a supplied version's `versionNumber`, or a document's revision. Blank for a component |
| `Detail` | A document's type, then its title after a colon where it has one, or a supplied version's `origin` |
| `Record` | The type and attribute the value came from, such as `Information.documentNumber` |

| Field | Comes from |
| --- | --- |
| `DocNumber` | The `documentNumber` of the release's version description document |
| `DocDate` | That document's `publishDate` |
| `CDRL`, `DeliveryOrder`, `Contract` | The `cdrlNumber`, the delivery order's number, and the contract's number, of the CDRL the document is delivered under |
| `Version` | The `versionNumber` of the version the release's baseline names |
| `DiskDate` | The release's `diskDate` |
| A product's name, then `_Version`, such as `LUM_Version` | The `versionNumber` of each companion version, and of the center version, of that version |
| A document type, then ` Rev`, such as `SRS Rev` | The `revision` of the baseline's document of that type |

A supplied row names a part another organization made or supplied for the release's product version. It comes from a Version whose `inVersion` names the version the release's baseline names. Where that version is an increment, with an `increment` value, the row also comes from a Version whose `inVersion` names the product version the increment belongs to. That is the version of the same product whose `versionNumber` is the increment's with its last part taken off, such as PLN 6.0.0 for PLN 6.0.0.2. The Version's `origin` is COTS, GOTS, Co-Contractor, or Transitive. A Version whose origin is Built Here, the team's own build, or whose origin is blank, stays off the supplied rows. The report names a supplied Version whose `of` is blank, with `Version.of`. cm-kit compares these rows with the packages of the release's software bill of materials.

### CDRL Columns

`cdrls.csv` lists every contract's CDRLs, closed contracts' included, sorted by contract number, order number, and CDRL number. cm-kit needs `CDRL` and `Title`, and keeps each other column where the sheet has it. A reference the record leaves blank is a blank cell.

| Column | Value |
| --- | --- |
| `CDRL` | The CDRL's number, such as `A001` |
| `Title` | The CDRL's title, or its Name for a CDRL whose title is blank |
| `DID` | The Name of the DID the CDRL names, such as `DI-IPSC-81427B` |
| `Contract` | The contract's number |
| `Delivery Order` | The order's own number, such as `26F0001` |
| `Direction` | Whether the deliverable is owed or received |
| `CLIN` | The line item's number, such as `0002` |
| `Charge Code` | The charge code |
| `DID Revision` | The revision letter of the Data Item Description, blank where its revision is blank |

cm-kit tells one CDRL from another by its contract, delivery order, and number together, so two contracts can each have the same CDRL number, and `cm document cdrls` loads both rows.

### Reviews Sheet

`cm cmdb exchange reviews` reads the reviews sheet cm-kit's `cm document reviews` loads. It is a CSV file whose first line is its columns, in any order, capitals aside. Reviews Sheet on Document Files, in the Reference part of cm-kit's manual, gives each column.

| Column | Where it goes in the report |
| --- | --- |
| `Document` | With `Revision`, the Information record whose `documentNumber`, or else its Name, is the document, in `document` |
| `Revision` | The Information record's `revision` |
| `Reviewer` | A person's Name, or an account `<domain>\<name>`, in `reviewers` |
| `Reviewed On` | The last day of a revision's rows, in `reviewDate` |
| `Comments` | The sum of a revision's rows, in `commentCount` |
| `Open` | The sum of a revision's rows, in `openCount` |

A report's Name and `reportNumber` are the document, the revision, and `review`, such as `SRS-1 B review`.

### Values Not In The Model

| cm-kit column | Value until the model states it |
| --- | --- |
| `Updates`, in the expected installs | Blank |
| `Approved By`, in the revisions | The document's author |
| `File`, in the revisions | The location of the document's own library item, before the location of a suite that lists the document, with the settings file's library folder in front. Where that is a folder, cm-kit skips the row |

## Decision Files

`cm cmdb records add` reads each JSON file in the folder it is given. cm-kit writes one decision to a file, in a repository's `cm-decisions` folder.

```json
{
  "name": "acceptance-route-planner-3f2a9c41d0be",
  "type": "Acceptance",
  "recorded": "2026-11-19T14:05:00+00:00",
  "recordedBy": "<domain>\\<name>",
  "attributes": {
    "acceptanceNumber": "A-3",
    "branchAsWritten": "<repository>/<branch>",
    "acceptanceClass": "Minor",
    "decision": "Proposed"
  }
}
```

| In the file | Meaning |
| --- | --- |
| `name` | The record's Name |
| `type` | The record's type, one of the types under Decision Types |
| `recorded` | When cm-kit recorded the decision, in ISO 8601 with its UTC offset. The add puts it in `recordedAt` |
| `recordedBy` | The account that recorded it. The add puts it in `recordedByAsWritten` |
| `attributes` | The record's attributes, by the names the model gives the type. A written value is in the attribute named for it with `AsWritten` |
| `items` | A received transfer's files, each with `path`, `size`, `sourceHash`, `destinationHash`, and `result`, which is `intact` or `differs`. The add makes a Transfer Item and a Transfer Verification for each |

A file that leaves out `decisionOrigin` goes in as `Recorded`.

### Decision Types

| Type | Decision |
| --- | --- |
| Acceptance | An acceptance of a nonconformance, and each later disposition of it |
| Accepted Commit | A commit accepted under an acceptance |
| Problem Declaration | The problems a release declared on its day |
| Excerpt Mark | A change left out of a release's excerpt |
| Control Change | The day or the commit a branch came under control |
| Release State History | A release's move to another state, such as Closed |
| Audit Action Item | A release finding accepted as it stands |
| Board Decision | A release decision, such as a promotion |
| Transfer | A transfer of decisions between security domains, and each later state of it |

A later record of a decision names the one before in `supersedes`. A withdrawal is a later record with `withdrawn` set to true.

## Trial Files

The trial folder, `trial` in the workspace, has your source files and the drafts made from them. The `cm cmdb trial` commands, Codex, and you work in it. A record in it reaches the CM database only when you take a workbook in. This section gives each file the trial commands write and read.

### Folder Layout

| Path | Written by | Contents |
| --- | --- | --- |
| `trial\files` | You | The source files as they came, in folders of your own if you like |
| `trial\text` | `cm cmdb trial text` | Each source file's text, with its line numbers, named for the file with `.txt` after it |
| `trial\tables.xlsx` | `cm cmdb trial tables`, then you | The layouts of the tables and your map of them |
| `trial\prompts` | `cm cmdb trial prompt` | The prompt for one document, named for the document with `.md` after it, or for each part of a long one with `.part1.md` and on |
| `trial\answers` | Codex | Codex's answer for one document, named for the document with `.json` after it, a part's with `.part1.json` and on, and a second reading's with `.second.json` after those |
| `trial\questions.json` | `cm cmdb trial take` | The questions Codex asked in its answers, one for each record and attribute, which a workbook written from the trial asks on its Questions sheet |
| `trial\data` | `cm cmdb trial rows`, `cm cmdb trial take`, Codex, and `cm cmdb workbooks read` with `--into trial\data` | The draft records, one JSON file per type, in the form of the model's data files |
| `trial\data\provenance` | The same commands, and Codex | Each draft record's Source and grade, one file per type |
| `trial\types.md` | `cm cmdb model describe` | The page of the types a draft covers, which Codex reads |
| `trial\mapping.md` | Codex | Codex's sorting of a whole folder's files into types, for you to correct before it drafts |
| `trial\findings.md` | Codex, or you | The facts outside each type's attributes, and the questions still to decide |
| `trial\outline.md`, `trial\install-places.md` | Codex | The outline of the products and components, and where each program installs |

### Text Files

Each line of a text file opens with its number, right-aligned in six places, then two spaces, then the line. The number is the one a Source names. A Markdown or text file keeps its lines as they are. A CSV file is a table: its first row is the headings, the line after it is the table's rule, and each row follows. A workbook gives each visible sheet under a line `## Sheet` and its name, the lines above its headings as text, and its rows as a table. The kit takes as the headings the first row with the most filled cells among the first filled rows of the sheet, up to the tenth. A Word file gives its paragraphs, a heading with one hash sign for each level, and its tables as tables. A JSON file gives a heading line saying what it is, then its records as a table: an SPDX file its packages, a CycloneDX file its components, and any other list of records a column for each key.

### Tables Workbook

The Layouts sheet has a row for each layout.

| Column | Contents |
| --- | --- |
| Layout | The layout's identifier, such as `L4`, the layout with the most rows first |
| Kind | `rows` for a table of rows, or `form` for a table of a Field column and a Value column |
| Tables | The count of tables of the layout |
| Rows | The count of rows across them. A form counts as one row |
| First table | The file and the line of the first table's headings |
| Grade | Blank, for you to give the grade of the layout's source, A, B, C, or D. Each record made from the layout takes it, and a record from several layouts takes the highest |
| Headings | The headings, one to a cell. A form's headings are its fields. A blank heading is `Column` and its place, such as `Column 4`, and a repeated heading has its count after it, such as `Notes (2)` |

The Map sheet has a row for each attribute a layout gives. The kit reads a row only where all four of its first columns are filled.

| Column | Contents |
| --- | --- |
| Layout | The layout's identifier from the Layouts sheet |
| Type | The type of record the row gives, from the list in the cell |
| Attribute | `Name`, or an attribute of the type as the model spells it |
| From | A heading in braces, text, or both, such as `{Site} {System}` |
| Samples | The first values the row gives, written by the kit. The kit does not read it |

A layout's tables are found again in the text by their kind and headings each time the records are made. A form joins a layout where at least six in ten of their fields together are the same.

### Worked Examples

A prompt shows at most one record of each type it drafts, and three in all, from the records in the workspace's data folder. A record qualifies where its Source, in the data folder's `provenance` folder, names one file whose text is in `trial\text`, at most fifteen of its lines, and where every value but its description is on those lines. The kit takes the record from the same document first, then from the same folder under `trial\files`, then from any document, and among those the record with the most values.

### Answer File

An answer is a JSON object with a key for each type, each a list of records. A record has its `Name`, a value under each attribute's name, and `lines`, the numbers of the lines its values came from, such as `[12, 14]` or `["40-52"]`.

```json
{"Actual Organization": [{"Name": "Planning Team", "description": "The team that plans the routes.", "lines": [12, 14]}]}
```

`cm cmdb trial take` refuses a type the model lacks, a record whose `Name` is blank, a record whose lines are not lines of the document, and an attribute the type lacks, and takes the rest. A date is read as `cm cmdb trial rows` reads it.

An answer can also have `questions`, a list beside the types. Each question is an object with its `type`, the record's `name`, the `attribute`, the `question`, and `lines`, the lines where the document speaks of it. The take keeps them in `trial\questions.json`, and refuses one whose type or attribute the model lacks.

### Source

A Source names a file by its path under `trial\files`, a comma, and its lines, such as `crs/CR-0101.md, lines 1, 5, 6`. Several files are joined with a semicolon. `cm cmdb trial check` reads the lines a Source names, a range such as `lines 40-52` included, and finds a file by its path, or by its name where only one file has it. A Source that names a CSV file's row counts its heading row as row 1.
