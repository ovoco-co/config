# Reports

This page says what each `cm cmdb` command prints, for the person who runs it and reads its lines. The sections follow the modules of [Commands](Commands.md), which gives the exit codes.

With `--json` before the module, a command prints the same result as JSON for a script. Some output stays as text. A dry run of `cm cmdb tables apply` prints its script as text. The round trip prints its step names as text, and a workbook read its faults. A message that stops a command goes to the error stream.

## Tables

`cm cmdb tables plan` prints the database with the count of its tables and link tables in `cm`. Below it comes a line for each attribute left out of the tables, as the type, a period, the attribute, and why.

`cm cmdb tables script` prints `Wrote`, the script's path, and the count of its statements.

`cm cmdb tables apply` prints the database and the count of statements it ran. With `--dry-run` it prints the script alone.

`cm cmdb tables check` prints the database and `ready`. Where the database is not ready, it prints the database, then a line for each statement the database lacks after `lacks:`, and a line for each difference.

## Records

`cm cmdb records check` prints a line for each record that breaks a rule. The line opens with the record's type and Name, then gives the rule it breaks and the attribute. A configuration item whose CI Number alias is unfilled gives the rule `no CI number` and the sentence `a component of the product has no CI Number alias` in place of an attribute. With `--grades`, it then prints a line for each type with records, its lists left out. That line has the type, then each grade with its count of records, and `none` with the count of records still ungraded. The last line gives the records read and the findings, or `no finding`.

`cm cmdb records measures` prints a line for each team that keeps a type. The line gives the team's records and how many are attested within their cycle. Then it gives the team's values, and the percent of them with a source. It ends with the count of records at each grade after `grades`, and the count of open questions.

`cm cmdb records approvals` prints a row for each software approval that lapsed or lapses within the window, soonest first. The table gives the columns of a row.

| Column | What it gives |
| --- | --- |
| Version | The Version the approval names as its subject |
| Software | The Software the version is a version of |
| Vendor | The software's vendor, or else the version's supplier |
| Authorizing official | The person or office that approved the version |
| Reference | The number of the approving document |
| Expires | The approval's expiration date |
| Days left | The days from today to the expiration date, below zero once the date passed |
| Baselines | Each proposed or approved baseline that lists the version |

With `--missing`, a second list follows. Each row of it names a version that a proposed or approved baseline lists while the version's approval is lapsed or unrecorded, and the baselines that list it.

`cm cmdb records move` prints its report a section at a time. A section is its name and a colon, then a line for each item, indented. The sections are Moved, Written, Mapped, Typed, Joined, Filled, Spelled, Folded, Kept, Left out, Differs, and Not placed, and a section appears when it has a line. The last line is `Moved`, the count of records, and the folder. With `--dry-run` it is `Would move` and the count. When the Not placed section lists a record or value, the last line is `Moved nothing` with their count, and the move stops before it makes the folder. See Dry Run on Model Migration, in the Maintenance part of cm-kit's manual, for what each section lists.

`cm cmdb records load` prints a line for each table that changes, with the records added and changed and the links replaced. A row the database has and the files lack is a line ending `not in the files`. The last line gives the totals, or `no change`. A dry run prints `Would change:` above the lines.

`cm cmdb records add` shows a line for each decision file. The line gives the file, then `added`, `unchanged`, or `refused`, then the record's type and Name. A refused file's line ends with the reason. A line follows for each written value kept as text, with the file, the attribute, the value, and `matches no` with the type it was checked against, ending `kept as text`. The last line gives the database, then the counts added, unchanged, refused, and kept as text. A dry run shows `Would add:` above the lines.

## Working Sets

`cm cmdb sets export` prints `Wrote`, the folder, the count of records written, and the count of the model's types.

`cm cmdb sets amend` prints the lines the records load prints, with `removed` in place of `not in the files`. The totals end with the rows removed.

`cm cmdb sets reconcile` prints a line for each type whose counts differ, with the working set's count and the database's. When every count agrees, it prints the database, the count of types, and `types agree`.

`cm cmdb sets round-trip` prints each step's name before the step's output. The names are `Export`, `Check`, `Amend`, and `Reconcile`. Where a step stops it, the error stream has `Stopped at` and the step's name, then the step's reason.

## Cutover

`cm cmdb cutover`, `cm cmdb cutover record`, and `cm cmdb cutover clear` each print one line. It has the database and `cutover on` with the date, by the server's clock in UTC, then `recorded by` and who recorded it, then the note. Before a cutover is recorded, and after a clear, the line has the database and `no cutover`.

## Workspace

`cm cmdb start` prints `Started` and the folder. Under it, a new settings file gives a line for each value it wrote with its source, `given`, `the folder's name`, or `the default`. It gives a line that starts `manual.` for each line of the `manual` section. Each list type it kept follows with its count of values, then `Kept` with the count of list types and `left empty` with the count of types to fill. Where it made only some parts, it prints `Made`, the parts it made, and the parts it left as they were. A start that wrote the settings file ends with `Fill the manual: cm cmdb manual` and the kit's `docs` folder. Where the folder is started with the same values, it prints `is already started`. Where the settings file differs, the error stream has `differs from the values given` and a line for each differing line, with the folder's value and the given one.

`cm cmdb start --agents` prints `Wrote` and the file.

`cm cmdb resume` prints `Done:` for each step done, with the chapter, the task's section, the step's heading, and what shows it. A step whose work is in cm-kit's manual reads `cm-kit's manual`, then that manual's page and section. It prints `Left out:` for a Codex task whose results the folder lacks. Then it prints `Next:` with the same place and what is missing. The line below has the command, or `Walk that section of the manual`. Where every step is done, the last line is `Every step is done`. With `--run`, it then prints `Running:` and the command, and what that command prints.

`cm cmdb restart` prints `Would empty:` and each path from the workspace, then asks `Type yes to empty these:` on the error stream. With `--dry-run` it stops after the list. After a yes, or with `--yes`, it prints `Emptied:` and each path. After any other answer, the error stream has `Not emptied: the answer was not yes`. On a folder as `cm cmdb start` left it, it prints `is as cm cmdb start left it`. A data folder outside the workspace is named after `Left`, with `it is outside the workspace`. It ends with the Next line and command `cm cmdb resume` gives.

## Model

`cm cmdb model describe` prints `Wrote`, the page, and its count of types.

`cm cmdb model check` prints each fault as the type, the attribute where there is one, and the fault. The last line is the count of faults, or `no fault`.

`cm cmdb model mapping` prints the UAF Mapping section as Record Types has it: the three OMG documents it cites, then a row for each type with its area, how it stands to UAF 1.3, the UAF names it cites, and the document and printed page of each name's entry.

`cm cmdb model upgrade` shows a line for each type it adds, ending `type added`, and each attribute, as the type, a period, and the attribute, ending `attribute added`. A line follows for each list value, as the list, the value, and `value added`. The last line gives the counts of types, attributes, and values. A dry run shows `Would add:` above the lines.

## Trial

`cm cmdb trial gaps` prints each file whose name is outside the model's types. Then for each type it prints its count of trial records, or `no trial records`. Under a type with records come, after `not stated`, the attributes every record leaves blank, and each other attribute with the count of records stating it.

`cm cmdb trial text` prints a line for each file it does not read, as the file, `not read`, and why. The last line is `Wrote`, the count of files, and the text folder.

`cm cmdb trial tables` prints `Found`, the count of tables and of layouts, and the text folder. Then it prints `Wrote`, the workbook, and the count of layouts it proposed a map for.

`cm cmdb trial rows` prints these lines for each type, then its last lines.

| Line | Contents |
| --- | --- |
| The type's line | The records added and the blanks filled. Then the rows with a blank Name, and the records their files dropped, when the type has some |
| `no longer in` | A record its files dropped, as the type, the Name, the files, and `left in trial\data` |
| `kept` | A value the rows of one record give differently, with the value it kept, and the file and line of the other |
| `no table in trial\text has its headings now` | A layout of the map whose table the text dropped |
| `trial\data has` | A value that differs from the one `trial\data` has, with `the tables give` and the other value |
| `replaced`, or `kept` and `left out` | A value the grades decided, with both values and grades. See Value Precedence on [File Layouts](File-Layouts.md) |
| `No Name row, so no records:` | Each layout and type whose map rows lack a `Name` row |
| `Wrote` | The count of data files, and the folder |

`cm cmdb trial check` prints a line for each value not on its lines. The line opens with the record's type and Name and ends with `is not on` and the record's Source. It prints a line for each record whose Source is blank. It prints a line for each file a Source names that the text folder lacks, with the count of records naming it. The last line is `Checked` with the count of values. It also gives how many values are not on their lines, and how many records have a blank Source.

`cm cmdb trial prompt` prints `Wrote`, the prompt file, its count of the document's lines, and its count of types. Then it prints `Paste this into Codex:` and the line to paste. For a document in parts, it prints a `Wrote` line for each part, then the count of parts and a paste line for each.

`cm cmdb trial alike` prints a line for each likely pair, as the type, each Name with where it is in brackets, and how alike they are, up to `1.00`. The last line is the count of pairs, or `No likely pair`.

`cm cmdb trial take` prints these lines, in this order.

| Line | Contents |
| --- | --- |
| The type's line | The records added and the blanks filled, for each type the answer gives |
| `trial\data has` | A value that differs from the one `trial\data` has, with `the answer gives` and the other value |
| `kept` and `left out` | A recorded value of a higher grade than a draft's, which stays |
| `Refused:` | A part of the answer the kit refused, with why |
| `Kept` | The count of questions the answer asks, kept for the workbook in `trial\questions.json` |
| A line for each reading set apart | Where there is a second answer: a value the readings give differently, or a value or record one reading alone gives, with whether it was taken |
| `Two readings:` | The count of values agreed, taken from one reading, and left out |
| `is not on` | A value not on its lines, as `cm cmdb trial check` prints it |
| `Took` | The count of records, and the count of values not on their lines |

## Attestation

`cm cmdb attest list` prints a line for each record due, as its type and Name, then its last attestation, then its cycle in days. The last attestation is its action, its day, and the person, or `never attested`. The last line gives the team or the types, the count due, and the count of their records.

## Waves

`cm cmdb wave sample` prints the wave with its count of records, then the number to check with the seed it drew with. The last line is `Wrote` and the file.

`cm cmdb wave check` prints each wrong value after `Wrong:`, then the wave with `passes` or `does not pass` and the counts. The last line is `Wrote the Assessment`, its Name, and the folder. Where it added Sampling Gate to the Assessment Type list, it says so first.

## Workbooks

`cm cmdb workbooks teams` prints each team with the count of its types, and each type it keeps on a line below it.

`cm cmdb workbooks write` prints `Wrote`, the file, its sheets of types, and its records.

`cm cmdb workbooks read` prints these lines, in this order.

| Line | Contents |
| --- | --- |
| A sheet of a model version before the workspace's | The sheet, an arrow, and the type its rows became, with the records added and the blanks filled, or the sheet and `nothing new` |
| The type's line | For each type the read added to or filled: the records added, the blanks filled in records the data files already had, and the values replaced where any |
| `Issued`, or on a dry run `Would issue` | A CI number issued, as the number, `to`, and the item |
| `with no Source` | For each sheet with rows whose Source is blank, the count of those rows |
| `replaced` | A value an incoming value of a higher grade replaced, as the recorded value and grade, `with`, and the incoming value and grade |
| `kept` and `left out` | A recorded value an incoming value of a lower grade did not replace, with both values and grades |
| A mark | The record's type and Name. A changed value then gives the attribute with the recorded value and the returned one. A note gives the note after `note:`. An added row whose identifying values are those of several records gives `the same as` and their Names |
| `Attested` | Where the workbook has the attest columns: the count attested and, after `rejected`, the count rejected. A `Rejected:` line follows for each record rejected |
| `Questions:` | Where the workbook has any: the count of questions answered, closed, and left open |
| `Wrote`, or on a dry run `Would write` | The count of data files, the folder, and the count of marks for the CM Lead where there are any |

A fault in a row is printed before those lines, at its sheet, its row, and its column, with what is wrong in words. The error stream then has the count of faults and `No file written`, and the read stops there. Into a trial folder, the read prints the faults and writes the records. When the read made marks, the error stream ends with the count of marks to decide.

## Manual

Before the workspace is started, `cm cmdb manual` first prints `No settings file in`, the folder, and `filled from the default folder layout`. Then it prints these lines. A line reads `none` when its check passed.

| Line | Contents |
| --- | --- |
| `Manual filled:` | The count of pages, and of blocks it filled with your values |
| `Values unused:` | Each line of the `manual` section whose placeholder is absent from the pages |
| `A settings line would fill:` | Each placeholder a line of the settings file gives, where the file lacks the line, with the line's section and name |
| `Lines with several entries:` | `none`. The line is for a settings line that gives one placeholder several values. Each line of CMDB-kit's settings file gives one value. cm-kit's fill prints the same lines in the same order, and its settings file has such lines |
| `For the PowerShell blocks:` | Each placeholder whose value is a Linux path and that lacks a `manual.powershell` line |
| `The reader's:` | Each placeholder left for the reader to type |
| `Folder:` | The folder it wrote |

## Library

`cm cmdb library media` and `cm cmdb library receipt` print a line for each record, as its type, its Name, and `new`, `changed`, or `unchanged`. A dry run prints `Dry run: nothing written` first. `cm cmdb library receipt` then prints `Left for you:` and each value it could not name, such as a sender missing from the Actual Organization records. A refusal is printed on the error stream, and with `--json` as `refused` in the output.

## Exchange

`cm cmdb exchange write` prints a line for each sheet with its count of rows, or `no row, not written`. Then it prints a line for each record left out, as the sheet, the type, the Name, and why.

`cm cmdb exchange reviews` shows a line for each row it skipped, with the sheet, the line, and why. Then it shows a line for each document revision missing from the Information records, and each reviewer missing from the persons. A line for each report follows, with the type, the Name, and `added`, `corrected`, or `unchanged`. The last line gives the folder written and the three counts. A dry run shows `Would write:` above the lines.

`cm cmdb exchange people` prints the counts of accounts and memberships it read, then the parts below. A part with a count has a line under it for each account or record.

| Part | Lines under it |
| --- | --- |
| `Actual Person proposed` | The Name of each person proposed |
| `Account Access proposed` | Each account's unique name, the person it is for, and its groups after `in`. `an Actual Person by Name` marks a recorded person, and `proposed` a proposed one |
| `Already recorded` | Each account an Account Access names, with the record's Name and the attributes that matched |
| `Not proposed` | Each build service's account |
| `Groups not recorded` | The line alone, which says the model lacks an attribute for a group |
| `In the records and not in the export` | Each person's Account Access the export lacks, as its Name, its account, and the person |

The last line is `Wrote` and the workbook, or, when each account matches the records, `No record to propose and none to end, so no workbook is written`. With `--json`, the output has `file`, `accounts`, `persons`, `accesses`, `recorded`, `left`, `groups`, and `absent`.

## Database

`cm cmdb backup` prints the database, `backed up to`, the file's path on the server, and `verified`.

`cm cmdb rebuild` prints the same line once the backup is verified, before it drops a table. A rebuild that stops after that leaves you the path of the file to restore. When the rebuild ends, it prints the count of statements it dropped the tables with and built them with, then the load's lines. With `--json`, the `backed up to` line goes to the error stream, and the output has the path as `backup`.
