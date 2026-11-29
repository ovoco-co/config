# Commands

Each `cm cmdb` command has a heading of its own here. Under it, each form of the command is on its own line to copy, then its options and the codes it returns. Exit Codes, the last section of this page, gives the meaning of each code. [Reports](Reports.md) says what each command prints.

## Command Alias

`cmdb` is an alias of `cm cmdb`. It runs the same command, with the same options, in the same workspace, so a script or a pipeline step that types `cmdb` keeps working. The pages of this manual type `cm cmdb`.

## Options For Every Command

These options go between `cm cmdb` and the module, as in `cm cmdb --json tables plan`.

- `--workspace <workspace-folder>`: names the workspace. The command reads the variable `CMDB_WORKSPACE` in its place, then the folder the terminal is in.
- `--json`: prints the result as JSON for a script.

`--help` after any module or command prints its options.

PowerShell:

```powershell
cm cmdb tables --help
```

Git Bash:

```bash
cm cmdb tables --help
```

`--version` stands alone on the line. It prints `cmdb` and the kit's version, such as `cmdb 0.3.0`, and exits with 0. Run it to tell which version of the kit an environment has.

PowerShell:

```powershell
cm cmdb --version
```

Git Bash:

```bash
cm cmdb --version
```

The wheel's name has the same version, as in `cmdb_kit-0.3.0-py3-none-any.whl`.

A command that reaches the server also returns 2 if the server does not answer or the password is not set. Every command returns 2 if the settings file or the model is refused.

## Tables

### `cm cmdb tables plan`

Prints the tables the model needs, and each attribute that lacks a column.

PowerShell:

```powershell
cm cmdb tables plan
```

Git Bash:

```bash
cm cmdb tables plan
```

Exit codes:

- 0: every attribute maps to a column.
- 1: an attribute lacks a column.

### `cm cmdb tables script`

Writes `output/scripts/<database>.sql`, the statements the database lacks.

PowerShell:

```powershell
cm cmdb tables script
cm cmdb tables script --empty
```

Git Bash:

```bash
cm cmdb tables script
cm cmdb tables script --empty
```

Options:

- `--empty`: skips the listing and writes every statement, for a database with 0 tables.

Exit codes:

- 0: the script is written.
- 2: the server cannot be reached.

### `cm cmdb tables apply`

Runs the statements the database lacks.

PowerShell:

```powershell
cm cmdb tables apply --dry-run
cm cmdb tables apply
```

Git Bash:

```bash
cm cmdb tables apply --dry-run
cm cmdb tables apply
```

Options:

- `--dry-run`: prints the statements, and the database stays as it was.

Exit codes:

- 0: the statements ran.
- 2: an attribute lacks a column, or the server refuses a statement.

### `cm cmdb tables check`

Prints `ready`, or each statement the database lacks and each difference.

PowerShell:

```powershell
cm cmdb tables check
```

Git Bash:

```bash
cm cmdb tables check
```

Exit codes:

- 0: the database is ready.
- 1: the database lacks a statement or differs.

## Records

### `cm cmdb records check`

Checks the records against the model. It also names each configuration item that waits for its CI number. See CI Number on [Everyday Records](../Introduction/Everyday-Records.md).

PowerShell:

```powershell
cm cmdb records check
cm cmdb records check --from <working-set-folder>
cm cmdb records check --from trial\data
cm cmdb records check --grades
```

Git Bash:

```bash
cm cmdb records check
cm cmdb records check --from <working-set-folder>
cm cmdb records check --from trial/data
cm cmdb records check --grades
```

Options:

- `--from <working-set-folder>`: checks a working set in place of the data files. A folder that lacks a manifest, such as a trial folder, is read over the data files. Each type whose file is missing from the folder, the lists among them, comes from the data files.
- `--grades`: also prints each type's records by grade, A to D, and the records whose grade is blank, from the `provenance` folder beside the records.

Exit codes:

- 0: each record keeps every rule.
- 1: a record breaks a rule.
- 2: the data folder is absent, or a file is not JSON.

### `cm cmdb records measures`

Prints a line of counts for each keeping team: records, records attested within their cycle, values, the percent of values with a source, records by grade, and open questions.

PowerShell:

```powershell
cm cmdb records measures
cm cmdb records measures --from <working-set-folder>
```

Git Bash:

```bash
cm cmdb records measures
cm cmdb records measures --from <working-set-folder>
```

Options:

- `--from <working-set-folder>`: measures a working set's records in place of the data files.

Exit codes:

- 0: the measures are printed.
- 2: the data folder is absent, a file is not JSON, or `attestation-cycles.json` has a fault.

### `cm cmdb records approvals`

Prints a row for each software approval that lapsed or lapses within the window, soonest first. A software approval is an Authorization of the type `Software approval` whose subject is a Version. Where two approvals name one version, the one with the later expiration date is the one read. Reports gives the columns of a row.

PowerShell:

```powershell
cm cmdb records approvals --expiring <days>
cm cmdb records approvals --expiring <days> --missing
cm cmdb records approvals --expiring <days> --today <day>
cm cmdb records approvals --expiring <days> --from <working-set-folder>
```

Git Bash:

```bash
cm cmdb records approvals --expiring <days>
cm cmdb records approvals --expiring <days> --missing
cm cmdb records approvals --expiring <days> --today <day>
cm cmdb records approvals --expiring <days> --from <working-set-folder>
```

Options:

- `--expiring <days>`: the window, in days from today. `0` lists the approvals that lapsed before today and those that lapse today.
- `--missing`: also lists each version a proposed or approved baseline names that lacks a standing software approval. An approval stands until its expiration date, and while its status is not `Expired`.
- `--today <day>`: counts from that day, written as `2026-11-15`, in place of today.
- `--from <working-set-folder>`: reads a working set's records in place of the data files.

Exit codes:

- 0: each approval stands past the window, and with `--missing` each listed version has an approval that stands.
- 1: the report lists a row.
- 2: `--expiring` is not a whole number of days, `--today` is not a day, or the data folder is absent.

### `cm cmdb records move`

Moves the workspace's records onto another model, by the map in that model's folder, and writes the moved model and records to a folder of their own.

PowerShell:

```powershell
cm cmdb records move <new-model-folder> --out <moved-folder> --dry-run
cm cmdb records move <new-model-folder> --out <moved-folder>
```

Git Bash:

```bash
cm cmdb records move <new-model-folder> --out <moved-folder> --dry-run
cm cmdb records move <new-model-folder> --out <moved-folder>
```

Options:

- `<new-model-folder>`: the folder of the model the records move to, with its `move-map.json`, such as `<kit-folder>\schema\uaf` in a clone of the kit, or `<kit-env>\share\cmdb-kit\schema\uaf` where the kit came from a wheel folder.
- `--out <moved-folder>`: a folder that does not exist yet. The command writes that model's files there, and a `data` folder with the moved records.
- `--dry-run`: prints the report and leaves the files as they were.

Exit codes:

- 0: every record and value has a place, and the records moved, or with `--dry-run` would move.
- 1: a record or a value lacks a place in the target model. The command stops before writing a file.
- 2: the target model's folder lacks its map, the map names a type or attribute the models lack, or a data file is not JSON. A real run also returns 2 when the out folder exists.

### `cm cmdb records load`

Makes the CM tables match the data files.

PowerShell:

```powershell
cm cmdb records load --dry-run
cm cmdb records load
```

Git Bash:

```bash
cm cmdb records load --dry-run
cm cmdb records load
```

Options:

- `--dry-run`: prints the changes, and the records stay as they were.

Exit codes:

- 0: the tables match the data files.
- 2: the check finds a fault, the database lacks part of the plan, or the database is past the cutover.

### `cm cmdb records add`

Enters the decisions in a folder of decision files by adding records only. Before the cutover it writes the data files. After it, it adds the rows to the CM database.

PowerShell:

```powershell
cm cmdb records add --from <decisions-folder> --dry-run
cm cmdb records add --from <decisions-folder>
```

Git Bash:

```bash
cm cmdb records add --from <decisions-folder> --dry-run
cm cmdb records add --from <decisions-folder>
```

Options:

- `--from <decisions-folder>`: the folder of decision files.
- `--dry-run`: shows what it would add, and the records stay as they were.

Exit codes:

- 0: each file went in or was unchanged, and each written value matched a record.
- 1: a file was refused, or a written value differed from each record's Name and stayed as text.
- 2: the folder or the CM database could not be read.

## Working Sets

### `cm cmdb sets export`

Writes the database's records into a working set.

PowerShell:

```powershell
cm cmdb sets export --out <working-set-folder>
```

Git Bash:

```bash
cm cmdb sets export --out <working-set-folder>
```

Options:

- `--out <working-set-folder>`: names a folder with 0 files in it, or a folder the command makes.

Exit codes:

- 0: the working set is written.
- 2: the folder has files or is inside the model folder, or the database lacks part of the plan.

### `cm cmdb sets amend`

Brings the database to a working set, removing the rows it does not state. Before the cutover, with `--from` left out, it brings the database to the data files.

PowerShell:

```powershell
cm cmdb sets amend --from <working-set-folder> --dry-run
cm cmdb sets amend --from <working-set-folder>
cm cmdb sets amend --from <working-set-folder> --no-backup-check
cm cmdb sets amend
```

Git Bash:

```bash
cm cmdb sets amend --from <working-set-folder> --dry-run
cm cmdb sets amend --from <working-set-folder>
cm cmdb sets amend --from <working-set-folder> --no-backup-check
cm cmdb sets amend
```

Options:

- `--from <working-set-folder>`: names the working set.
- `--dry-run`: prints the changes, and the database stays as it was.
- `--no-backup-check`: skips the backup check.

Exit codes:

- 0: the database matches the working set.
- 2: the amend refuses, and the database is as it was. The check finds a fault, the database lacks part of the plan, or the working set lacks its manifest or came from another database. Past the cutover, the amend leaves out the working set, or the working set was taken before the cutover or before a later write to the database. The database's last full backup is older than its last write. See Amendment on [Round Trip](../User-Guide/Round-Trip.md).

### `cm cmdb sets reconcile`

Compares each type's count in a working set with the database.

PowerShell:

```powershell
cm cmdb sets reconcile --from <working-set-folder>
```

Git Bash:

```bash
cm cmdb sets reconcile --from <working-set-folder>
```

Options:

- `--from <working-set-folder>`: names the working set.

Exit codes:

- 0: every count matches.
- 1: a count differs.
- 2: the folder lacks its manifest, or the working set came from another database.

### `cm cmdb sets round-trip`

Exports into a working set, checks it, amends the database from it, and reconciles.

PowerShell:

```powershell
cm cmdb sets round-trip --out <working-set-folder>
cm cmdb sets round-trip --out <working-set-folder> --no-backup-check
```

Git Bash:

```bash
cm cmdb sets round-trip --out <working-set-folder>
cm cmdb sets round-trip --out <working-set-folder> --no-backup-check
```

Options:

- `--out <working-set-folder>`: names a folder with 0 files in it, or a folder the command makes.
- `--no-backup-check`: skips the backup check.

Exit codes:

- 0: every step passed.
- 1 or 2: the code of the step that stopped.

## Cutover

### `cm cmdb cutover`

Prints the cutover, or `no cutover`.

PowerShell:

```powershell
cm cmdb cutover
```

Git Bash:

```bash
cm cmdb cutover
```

Exit codes:

- 0: the cutover is printed.

### `cm cmdb cutover record`

Records the cutover on the server's UTC date.

PowerShell:

```powershell
cm cmdb cutover record --by <your-name> --confirm <database>
cm cmdb cutover record --by <your-name> --note <note> --confirm <database>
```

Git Bash:

```bash
cm cmdb cutover record --by <your-name> --confirm <database>
cm cmdb cutover record --by <your-name> --note <note> --confirm <database>
```

Options:

- `--by <your-name>`: names who records it.
- `--note <note>`: keeps a note.
- `--confirm <database>`: types the database's name back.

Exit codes:

- 0: the cutover is recorded.
- 2: the name typed back differs, or a cutover is recorded already.

### `cm cmdb cutover clear`

Clears the cutover.

PowerShell:

```powershell
cm cmdb cutover clear --confirm <database>
```

Git Bash:

```bash
cm cmdb cutover clear --confirm <database>
```

Options:

- `--confirm <database>`: types the database's name back.

Exit codes:

- 0: the cutover is cleared.
- 2: the name typed back differs.

## Workspace

### `cm cmdb start`

Makes the workspace from the kit's model: the workspace's copy of the model with its lists and those records alone, a settings file, and `AGENTS.md`, the rules an assistant reads in the folder. It runs before a settings file exists. A value left out takes its default in a folder that lacks a settings file, and the settings file's value in a started one, so a second run with the folder alone leaves the folder as it was. A settings file the command writes also gets a `manual` section with the kit's folder and its `docs` folder, where the kit runs from its own folder, and the last line printed is the command that fills the manual. A run on a folder missing one of its three parts makes that part alone, after checking the settings file.

PowerShell:

```powershell
cm cmdb start <workspace-folder> --user <sql-user>
cm cmdb start <workspace-folder> --model <model-folder> --name <workspace-name> --network <network> --server <sql-server> --database <database> --port <sql-port> --user <sql-user>
cm cmdb start <workspace-folder> --agents
```

Git Bash:

```bash
cm cmdb start <workspace-folder> --user <sql-user>
cm cmdb start <workspace-folder> --model <model-folder> --name <workspace-name> --network <network> --server <sql-server> --database <database> --port <sql-port> --user <sql-user>
cm cmdb start <workspace-folder> --agents
```

Options:

- `--model <model-folder>`: names the kit's model folder, by default the kit's own.
- `--name <workspace-name>`: the value of the settings file's `name` line, by default the folder's name.
- `--network <network>`: the security domain the database is in, by default `local`.
- `--server <sql-server>`: the SQL Server, by default `localhost`.
- `--database <database>`: the CM database's name, by default `CM`.
- `--port <sql-port>`: the server's port, where it is not 1433.
- `--user <sql-user>`: the SQL login.
- `--agents`: writes only `AGENTS.md`, into a folder already started.

Exit codes:

- 0: the folder is started, made only its missing parts, or was already started with these values. `--agents` wrote `AGENTS.md`.
- 2: the folder's settings file differs from the values given, or cannot be read, or the model folder lacks a model, or a value has a character a settings file cannot keep. `--agents` found `AGENTS.md` in the folder already. The folder is left as it was.

### `cm cmdb resume`

Prints each step of the manual the workspace shows done, in order, then the first step not done with its chapter, its section, and its command. A Codex task whose result is missing from the folder is printed as left out. The database is read only for the last two steps.

PowerShell:

```powershell
cm cmdb resume
cm cmdb resume --run
```

Git Bash:

```bash
cm cmdb resume
cm cmdb resume --run
```

Options:

- `--run`: runs the next step's command where it is one `cm cmdb` command made of fixed text alone.

Exit codes:

- 0: every step is done.
- 1: a step is left. The Next line names it.
- 2: `--run` was given for a step done in Excel or with Codex, or whose command has a placeholder, or the settings file was refused. A run with `--run` returns the code of the command it ran.

### `cm cmdb restart`

Empties in place what the steps made in the workspace. It empties `trial` but for `trial/files` and your map of the tables, `trial/tables.xlsx`. It empties `output` but for the filled manual in `output/manual`, and removes the data and provenance files of the types other than the lists `cm cmdb start` keeps. It keeps the settings file, `AGENTS.md`, and the model's schema files. It asks before it empties, and leaves the database and any folder outside the workspace as they are.

PowerShell:

```powershell
cm cmdb restart
cm cmdb restart --dry-run
cm cmdb restart --yes
```

Git Bash:

```bash
cm cmdb restart
cm cmdb restart --dry-run
cm cmdb restart --yes
```

Options:

- `--dry-run`: prints what it would empty, and leaves the folder as it was.
- `--yes`: empties the folder straight away, skipping the question.

Exit codes:

- 0: the folder is emptied, or held 0 step results, or the dry run printed its list.
- 2: the answer was not `yes`, so the folder is left as it was, or the settings file was refused.

## Model

### `cm cmdb model describe`

Writes a page of the types named: each attribute with what goes in it, its kind, and whether it is required, how the types link, and the other types they name.

PowerShell:

```powershell
cm cmdb model describe --types <type> <type> --out <file>
cm cmdb model describe --types "Actual Location" "Fielded Capability" "Capability Configuration" "Actual Resource Role" Version "Library Item" --out trial\types.md
```

Git Bash:

```bash
cm cmdb model describe --types <type> <type> --out <file>
cm cmdb model describe --types "Actual Location" "Fielded Capability" "Capability Configuration" "Actual Resource Role" Version "Library Item" --out trial/types.md
```

Options:

- `--types <type>`: the types to describe, each name in quotation marks where it has a space.
- `--out <file>`: the page's file.

Exit codes:

- 0: the page is written.
- 2: a name given differs from each type in the schema.

### `cm cmdb model check`

Reports each fault in the workspace's schema files: a type or attribute declared twice, a parent or a referenced type the structure does not declare, an attribute whose description is blank, or one of a kind the kit does not know. It also reports an `agreesOn` line that names an attribute its type and the referenced type cannot compare. Once the schema files pass, it reports each fault in `attestation-cycles.json`: a cycle that is not a whole number of days above 0, or a team or type the model lacks.

PowerShell:

```powershell
cm cmdb model check
```

Git Bash:

```bash
cm cmdb model check
```

Exit codes:

- 0: each check passes.
- 1: a fault.

### `cm cmdb model mapping`

Prints the UAF Mapping section of Record Types from the workspace's model: each type, how it stands to UAF 1.3, the UAF names its description cites, and the document and printed page where each name's entry is. It reads `uaf-names.json` beside the model, or the kit's own for a model that lacks it.

PowerShell:

```powershell
cm cmdb model mapping
```

Git Bash:

```bash
cm cmdb model mapping
```

Exit codes:

- 0: the section is printed.
- 2: `uaf-names.json` is missing from beside the model and from the kit.

### `cm cmdb model upgrade`

Takes the workspace's model to the installed kit's. It replaces the workspace's model files with the kit's, and adds the values of the kit's lists that the workspace's data files lack. It keeps each record and each list value the workspace has.

PowerShell:

```powershell
cm cmdb model upgrade --dry-run
cm cmdb model upgrade
```

Git Bash:

```bash
cm cmdb model upgrade --dry-run
cm cmdb model upgrade
```

Options:

- `--dry-run`: shows what it would add, and leaves the files as they were.

Exit codes:

- 0: the model is the kit's, or the dry run showed what it would add.
- 2: the workspace reads the kit's own model, or the workspace's model has a type or an attribute the kit's lacks.

## Trial

### `cm cmdb trial gaps`

Reads the trial records in a folder. For each type named, it gives the type's count of records, the attributes each record leaves blank, and the count of records stating each other attribute.

PowerShell:

```powershell
cm cmdb trial gaps --from trial\data --types <type> <type>
```

Git Bash:

```bash
cm cmdb trial gaps --from trial/data --types <type> <type>
```

Options:

- `--from <path>`: the trial's data folder, such as `trial\data`.
- `--types <type>`: the types the trial covers.

Exit codes:

- 0: every file is named for a type.
- 1: the folder has a file whose name differs from each type, or a file that is not a list of records.
- 2: a name given differs from each type in the schema, the folder is absent, or a file is not JSON.

### `cm cmdb trial text`

Writes each file in the workspace's `trial\files` as text, with its line numbers, into `trial\text`, named for the file with `.txt` after it. It reads Markdown, text, CSV, workbook, and Word files. It reads a JSON file that is an SPDX or CycloneDX bill of materials, or a list of records, as a table. It lists each other file as not read, with what to do with it.

PowerShell:

```powershell
cm cmdb trial text
```

Git Bash:

```bash
cm cmdb trial text
```

Exit codes:

- 0: the text is written.
- 2: `trial\files` is missing from the workspace.

### `cm cmdb trial tables`

Finds each table in `trial\text`, sorts the tables by layout, and writes `trial\tables.xlsx` with a Layouts sheet and a Map sheet. On the Map sheet it proposes, for each layout, the type whose attributes two or more of its headings name.

PowerShell:

```powershell
cm cmdb trial tables --team <team>
cm cmdb trial tables --types <type> <type>
```

Git Bash:

```bash
cm cmdb trial tables --team <team>
cm cmdb trial tables --types <type> <type>
```

Options:

- `--team <team>`: the team whose types the map may name.
- `--types <type>`: the types the map may name, in place of `--team`.

Exit codes:

- 0: the workbook is written.
- 2: `trial\text` is missing, `trial\tables.xlsx` exists, or a type or team is unknown.

### `cm cmdb trial rows`

Makes the records the Map sheet of `trial\tables.xlsx` gives, merges them by Name with the records in `trial\data`, and writes the data files and their provenance there.

PowerShell:

```powershell
cm cmdb trial rows
```

Git Bash:

```bash
cm cmdb trial rows
```

Exit codes:

- 0: the records are written.
- 2: `trial\tables.xlsx` is missing, or a map row names a layout, type, attribute, or heading that is not there.

### `cm cmdb trial check`

Reads the lines each record in `trial\data` names in its provenance, and lists each value whose words are not on them, each record whose Source is blank, and each file the Sources name that `trial\text` lacks.

PowerShell:

```powershell
cm cmdb trial check
```

Git Bash:

```bash
cm cmdb trial check
```

Exit codes:

- 0: every value is on its lines.
- 1: the command lists a value, a record, or a file.
- 2: `trial\data` is missing.

### `cm cmdb trial prompt`

Writes the prompt Codex reads for one document into `trial\prompts`, named for the document with `.md` after it. The prompt has the document's lines with their numbers, a table the map makes records of as one line, the types' attributes, and the Names already recorded of those types and of the types they name.

PowerShell:

```powershell
cm cmdb trial prompt <file> --types <type> <type>
cm cmdb trial prompt <file> --team <team>
cm cmdb trial prompt <file> --types <type> <type> --second
cm cmdb trial prompt <file> --types <type> <type> --lines <count>
cm cmdb trial prompt <file> --types <type> <type> --no-examples
```

Git Bash:

```bash
cm cmdb trial prompt <file> --types <type> <type>
cm cmdb trial prompt <file> --team <team>
cm cmdb trial prompt <file> --types <type> <type> --second
cm cmdb trial prompt <file> --types <type> <type> --lines <count>
cm cmdb trial prompt <file> --types <type> <type> --no-examples
```

Options:

- `<file>`: the document, as it is under `trial\files`.
- `--types <type>`: the types to draft.
- `--team <team>`: the team whose types to draft, in place of `--types`.
- `--second`: write the prompt for a second reading, named with `.second.md`, whose answer is named with `.second.json`.
- `--no-examples`: leave out the worked examples, the records taken in already that the prompt shows with their lines.
- `--lines <count>`: the most document lines one prompt has, 250 by default, from 50 up. A longer document gets a prompt for each part, cut at its headings, named with `.part1.md` and on.

Exit codes:

- 0: the prompt is written.
- 2: the document's text is missing from `trial\text`, a type or team is unknown, `--lines` is under 50, or `trial\tables.xlsx` is not a workbook the kit can read.

### `cm cmdb trial alike`

Lists, for each type, the Names in `trial\data` and in the records that are likely one thing: the same once capitals, spaces, and punctuation are set aside, or one slip apart in one word of five letters or more. The command compares only Names with the same numbers, so it keeps versions apart.

PowerShell:

```powershell
cm cmdb trial alike
cm cmdb trial alike --types <type> <type>
```

Git Bash:

```bash
cm cmdb trial alike
cm cmdb trial alike --types <type> <type>
```

Options:

- `--types <type>`: the types to compare. By default the command compares every type.

Exit codes:

- 0: the command found 0 likely pairs.
- 1: the command lists a pair.
- 2: a type is unknown.

### `cm cmdb trial take`

Reads Codex's answer for one document from `trial\answers`, takes its records into `trial\data` with a Source from the lines the answer gives, and checks each value against those lines. For a document in parts, it takes all the parts' answers as one. Where a second answer is there, it takes only the values the two give alike, and the values one gives that are on their lines.

PowerShell:

```powershell
cm cmdb trial take <file>
```

Git Bash:

```bash
cm cmdb trial take <file>
```

Options:

- `<file>`: the document, as it is under `trial\files`.

Exit codes:

- 0: the kit took the whole answer, and every value is on its lines.
- 1: the kit refused part of the answer, a value is not on its lines, or the readings left a value out.
- 2: the answer is missing, or it is not JSON.

## Attestation

### `cm cmdb attest list`

Lists each record of a team or of the types named whose last attestation is older than its cycle, or whose attestation is missing, with the last person and date.

PowerShell:

```powershell
cm cmdb attest list --team <team>
cm cmdb attest list --types <type> <type> --from <working-set-folder>
```

Git Bash:

```bash
cm cmdb attest list --team <team>
cm cmdb attest list --types <type> <type> --from <working-set-folder>
```

Options:

- `--team <team>`: the team whose records to list, its lists left out.
- `--types <type>`: the types to list, in place of `--team`.
- `--from <working-set-folder>`: lists a working set's records in place of the data files.

Exit codes:

- 0: each record's attestation is within its cycle.
- 1: a record is due.
- 2: a type or team is unknown, or `attestation-cycles.json` has a fault.

## Waves

### `cm cmdb wave sample`

Draws a wave's sample: the fewest records that finds a wrong one, where the limit's share of the wave is wrong, with the confidence given. It writes them as a workbook, a row for each value, for the CM Lead to check against the sources.

PowerShell:

```powershell
cm cmdb wave sample --team <team> --out <workbook-file>
cm cmdb wave sample --types <type> <type> --name <wave-name> --out <workbook-file>
cm cmdb wave sample --types <type> <type> --out <workbook-file> --seed <count>
cm cmdb wave sample --team <team> --out <workbook-file> --limit <count> --confidence <count>
cm cmdb wave sample --team <team> --out <workbook-file> --from <working-set-folder>
```

Git Bash:

```bash
cm cmdb wave sample --team <team> --out <workbook-file>
cm cmdb wave sample --types <type> <type> --name <wave-name> --out <workbook-file>
cm cmdb wave sample --types <type> <type> --out <workbook-file> --seed <count>
cm cmdb wave sample --team <team> --out <workbook-file> --limit <count> --confidence <count>
cm cmdb wave sample --team <team> --out <workbook-file> --from <working-set-folder>
```

Options:

- `--team <team>`: the team whose records are the wave, its lists left out.
- `--types <type>`: the types of the wave, in place of `--team`.
- `--name <wave-name>`: the wave's name, which the Assessment's Name takes. By default it is the team, or the types named, joined.
- `--out <workbook-file>`: the workbook the command writes.
- `--from <working-set-folder>`: a working set's records in place of the data files.
- `--limit <count>`: the percent of wrong records the sample is to find, 5 by default.
- `--confidence <count>`: the percent confidence, 90 by default.
- `--seed <count>`: the seed a draw printed, to draw the same records again.

Exit codes:

- 0: the sample is written.
- 2: the file exists, the wave has 0 records, a type or team is unknown, the wave's name would make the Assessment's Name longer than 255 characters, or `--limit` or `--confidence` is not between 0 and 100.

### `cm cmdb wave check`

Reads a checked sample, records it as an Assessment of the type Sampling Gate, and says whether the wave passes.

PowerShell:

```powershell
cm cmdb wave check <workbook-file>
cm cmdb wave check <workbook-file> --into <working-set-folder>
```

Git Bash:

```bash
cm cmdb wave check <workbook-file>
cm cmdb wave check <workbook-file> --into <working-set-folder>
```

Options:

- `<workbook-file>`: the checked sample workbook.
- `--into <working-set-folder>`: write the Assessment into a working set in place of the data files.

Exit codes:

- 0: the sample marks 0 values wrong, and the wave passes.
- 1: a value is marked wrong.
- 2: the file is not a sample workbook, its Sample sheet has 0 rows, or the Sample sheet's rows are not the rows the Drawn sheet lists.

## Workbooks

### `cm cmdb workbooks teams`

Lists each team with the types it keeps.

PowerShell:

```powershell
cm cmdb workbooks teams
```

Git Bash:

```bash
cm cmdb workbooks teams
```

Exit codes:

- 0: the teams are listed.

### `cm cmdb workbooks write`

Writes a workbook into a file of its own, for a team or for the types named. A workbook of types starts with the Fill Order sheet, and has its sheets in the order to fill them.

PowerShell:

```powershell
cm cmdb workbooks write --team <team> --out <workbook-file>
cm cmdb workbooks write --types <type> <type> --out <workbook-file>
cm cmdb workbooks write --team <team> --out <workbook-file> --from <working-set-folder>
cm cmdb workbooks write --types <type> <type> --out <workbook-file> --from trial\data
cm cmdb workbooks write --team <team> --out <workbook-file> --attest
```

Git Bash:

```bash
cm cmdb workbooks write --team <team> --out <workbook-file>
cm cmdb workbooks write --types <type> <type> --out <workbook-file>
cm cmdb workbooks write --team <team> --out <workbook-file> --from <working-set-folder>
cm cmdb workbooks write --types <type> <type> --out <workbook-file> --from trial/data
cm cmdb workbooks write --team <team> --out <workbook-file> --attest
```

Options:

- `--team <team>`: the team, as `cm cmdb workbooks teams` names it.
- `--types <type>`: the types to fill, in any order.
- `--out <workbook-file>`: the file of the workbook the command writes.
- `--attest`: adds the columns `Attest` and `Attested by` to each sheet, for the team to attest its rows.
- `--from <working-set-folder>`: writes it from a working set. A folder that lacks a manifest, such as `trial\data`, is read over the data files, and each row's Source comes from its provenance.

Exit codes:

- 0: the workbook is written.
- 2: the file exists, the team keeps 0 types, or a name given differs from each type in the model.

### `cm cmdb workbooks read`

Takes a returned workbook into the data files, or into a working set. It gives each configuration item that waits for a CI number the next one. See CI Number on [Everyday Records](../Introduction/Everyday-Records.md).

PowerShell:

```powershell
cm cmdb workbooks read <workbook-file> --dry-run
cm cmdb workbooks read <workbook-file>
cm cmdb workbooks read <workbook-file> --into <working-set-folder>
cm cmdb workbooks read <workbook-file> --into trial\data
```

Git Bash:

```bash
cm cmdb workbooks read <workbook-file> --dry-run
cm cmdb workbooks read <workbook-file>
cm cmdb workbooks read <workbook-file> --into <working-set-folder>
cm cmdb workbooks read <workbook-file> --into trial/data
```

Options:

- `<workbook-file>`: the returned workbook.
- `--into <working-set-folder>`: names the working set. A folder that lacks a manifest, such as a trial folder, is made where it is absent and read over the data files, and the read writes into it, listing any faults.
- `--dry-run`: prints what it would take and leaves the files as they were.

Exit codes:

- 0: the workbook is taken in.
- 1: there are marks to decide, or faults in a trial.
- 2: the read refuses, and leaves the files as they were. The file is not a workbook, a sheet's name differs from each type, or a sheet has a column its type lacks. Outside a trial folder, a row has a fault. A Grade is not A, B, C, or D, or a row of the Evidence sheet names a type, a record, or an attribute that is not there.

## Manual

### `cm cmdb manual`

Writes a copy of the manual into `output/manual` in the workspace. Each command that has a placeholder the settings file gives is shown again with your values. It reads the `manual` section of the settings file for other placeholders.

A workspace folder that lacks a settings file gets the copy too. The command fills the folders from the default folder layout, and makes the workspace folder where it is absent. Its first line then names the folder.

PowerShell:

```powershell
cm cmdb manual <docs-folder>
```

Git Bash:

```bash
cm cmdb manual <docs-folder>
```

Options:

- `<docs-folder>`: the folder of the manual, with `Manual.md` at its top, such as `docs` in the kit's folder.

Exit codes:

- 0: the copy is written.
- 1: a line of the `manual` section names a placeholder missing from each page. The copy is written.
- 2: `Manual.md` is missing from the folder, or the folder is the copy itself, a page is not UTF-8, or the `manual` section has a `password` or `token` line or a quotation mark in a value.

## Library

### `cm cmdb library media`

Writes a release's media item in `library-item.json` from the listing cm-kit's release verify wrote and the release's `SHA256SUMS.txt`. An item the command adds reads `Held`. An item of the same Name takes the values the command writes and keeps its others.

PowerShell:

```powershell
cm cmdb library media <item> <listing-file> <sums-file> --zip <zip-file> --version <version> --location <place>
cm cmdb library media <item> <listing-file> <sums-file> --zip <zip-file> --version <version> --location <place> --dry-run
```

Git Bash:

```bash
cm cmdb library media <item> <listing-file> <sums-file> --zip <zip-file> --version <version> --location <place>
cm cmdb library media <item> <listing-file> <sums-file> --zip <zip-file> --version <version> --location <place> --dry-run
```

Options:

- `<item>`: the item's Name.
- `<listing-file>`: the file cm-kit's `cm --json release verify` wrote.
- `<sums-file>`: the release's `SHA256SUMS.txt`.
- `--zip <zip-file>`: the zip's name, as the sums file gives it.
- `--version <version>`: the release's Version record.
- `--location <place>`: the media's place in the library.
- `--dry-run`: prints what it would write and leaves the data files as they were.

Exit codes:

- 0: the item is written, or has the values already.
- 2: the listing does not read intact, the zip's line is missing from the sums file, a file is not the output cm-kit writes, or the version's record is missing. The data files stay as they were.

### `cm cmdb library receipt`

Writes a received item in `library-item.json` and its receipt in `library-receipt.json`, from the receipts and the receipt's files cm-kit wrote. The receipt is named for its reference. An item the command adds reads `Held`.

PowerShell:

```powershell
cm cmdb library receipt <reference> <receipts-file> <items-file> --item <item> --version <version> --location <place>
cm cmdb library receipt <reference> <receipts-file> <items-file> --item <item> --type <type> --version <version> --location <place> --dry-run
```

Git Bash:

```bash
cm cmdb library receipt <reference> <receipts-file> <items-file> --item <item> --version <version> --location <place>
cm cmdb library receipt <reference> <receipts-file> <items-file> --item <item> --type <type> --version <version> --location <place> --dry-run
```

Options:

- `<reference>`: the receipt's reference, as cm-kit gave it.
- `<receipts-file>`: the file cm-kit's `cm --json transfer receipts` wrote.
- `<items-file>`: the file cm-kit's `cm --json transfer receipts --reference` wrote, with the receipt's files.
- `--item <item>`: the item's Name.
- `--type <type>`: the item's Library Item Type, `Product Media` unless it names another.
- `--version <version>`: the item's Version record.
- `--location <place>`: the item's place in the library.
- `--dry-run`: prints what it would write and leaves the data files as they were.

Exit codes:

- 0: the item and the receipt are written, or have the values already.
- 1: a sender's or an authorizer's record is missing, and the command left it for you.
- 2: the reference's receipt is missing from the receipts file, the receipt's day received is blank, a file is not the output cm-kit writes, the version's or the type's record is missing, or the reference's receipt names another item. The data files stay as they were.

## Exchange

### `cm cmdb exchange write`

Writes the sheets cm-kit loads into a folder.

PowerShell:

```powershell
cm cmdb exchange write --out <exchange-folder>
cm cmdb exchange write --out <exchange-folder> --from <working-set-folder>
```

Git Bash:

```bash
cm cmdb exchange write --out <exchange-folder>
cm cmdb exchange write --out <exchange-folder> --from <working-set-folder>
```

Options:

- `--out <exchange-folder>`: the exchange folder.
- `--from <working-set-folder>`: writes the sheets from a working set.

Exit codes:

- 0: every record is in a sheet.
- 1: a record was left out, or a sheet other than `release-values.csv` had 0 rows.
- 2: the check finds a fault.

### `cm cmdb exchange people`

Reads the account files cm-kit's export writes, and writes a workbook of the person records the accounts lack. It proposes an Actual Person for an account whose display name differs from each person's Name, and an Account Access for an account each Account Access leaves out. It lists each person's account that the export lacks. It leaves the records as they were.

PowerShell:

```powershell
cm cmdb exchange people <records-folder> --out <workbook-file>
cm cmdb exchange people <records-folder> --out <workbook-file> --from <working-set-folder>
```

Git Bash:

```bash
cm cmdb exchange people <records-folder> --out <workbook-file>
cm cmdb exchange people <records-folder> --out <workbook-file> --from <working-set-folder>
```

Options:

- `<records-folder>`: the folder with cm-kit's `account.csv` and `group_member.csv`.
- `--out <workbook-file>`: the workbook to write, a file that is not there yet.
- `--from <working-set-folder>`: compares the accounts with a working set in place of the data files.

Exit codes:

- 0: the comparison ran. The workbook is written, or the comparison proposes 0 records and lists 0 records to end.
- 2: a file is absent, a file is not one cm-kit's export wrote, or the workbook file exists.

### `cm cmdb exchange reviews`

Writes cm-kit's reviews sheet as one Document Review Report for each document and revision, into the data files or a working set.

PowerShell:

```powershell
cm cmdb exchange reviews <reviews-file> --dry-run
cm cmdb exchange reviews <reviews-file>
cm cmdb exchange reviews <reviews-file> --into <working-set-folder>
```

Git Bash:

```bash
cm cmdb exchange reviews <reviews-file> --dry-run
cm cmdb exchange reviews <reviews-file>
cm cmdb exchange reviews <reviews-file> --into <working-set-folder>
```

Options:

- `<reviews-file>`: the reviews sheet, a CSV file.
- `--into <working-set-folder>`: writes into a working set in place of the data files.
- `--dry-run`: shows what it would write, and the files stay as they were.

Exit codes:

- 0: each row made a report, and each document and reviewer matched a record.
- 1: a row was skipped, or a document or a reviewer differed from each record's Name.
- 2: the sheet is absent or lacks a column, or a data file could not be read.

## Database

### `cm cmdb backup`

Backs up the CM database with a checksum, and verifies the backup.

PowerShell:

```powershell
cm cmdb backup
```

Git Bash:

```bash
cm cmdb backup
```

Exit codes:

- 0: the backup is verified.
- 2: the server refuses.

### `cm cmdb rebuild`

Backs up, drops every table in `cm`, builds the tables, and loads the data files. It prints the backup file's path once the backup is verified, before it drops a table.

PowerShell:

```powershell
cm cmdb rebuild --confirm <database>
```

Git Bash:

```bash
cm cmdb rebuild --confirm <database>
```

Options:

- `--confirm <database>`: types the database's name back.

Exit codes:

- 0: the database is rebuilt.
- 2: the database is not marked as one the kit may rebuild, or is past the cutover, the name typed back differs, or the check finds a fault. The database is as it was. Where the server refuses a statement after the backup, restore the file the `backed up to` line names.

## Exit Codes

A `cm cmdb` command returns a code when it ends, and the table gives what each code means. A script or a pipeline step reads the code to decide whether to go on. Each command's heading on this page lists the codes it returns.

| Code | Meaning |
| --- | --- |
| 0 | The command did its work, and its output lists 0 items for a person to decide |
| 1 | The command did its work, and its output lists an item for a person to decide, such as a finding or a mark |
| 2 | The command could not run, or refused. It prints the reason on the error stream, and `Could not finish:` and the reason where a file or folder could not be read. A command typed with an option it does not have, or with one it needs left out, prints its usage and returns 2. A load, an amend, and a cutover leave the database as it was. `cm cmdb tables apply` keeps the statements that ran before the one refused. A rebuild that stops in its load leaves the `cm` tables built, with 0 rows. It printed its `backed up to` line, with the backup file's path, before it dropped a table. Restore that file |

To read the code of the last command, use the line for your shell.

PowerShell:

```powershell
$LASTEXITCODE
```

Git Bash:

```bash
echo $?
```
