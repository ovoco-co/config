# Round Trip

This chapter takes the CM database to files and back. Before the cutover the data files are the master record. After it the database is, and the configuration management lead makes each change through a working set. The chapter has the backup, the round trip that shows the database and its files agree, the amendment, and the record of the cutover.

## Before You Begin

- A terminal set up for the kit, in cm-kit's workspace folder. Go there with `cd <workspace-folder>` before the first command, since this page's relative paths, such as `cmdb\trial\files`, start at the terminal's folder. See New Terminal on Workspaces, in the Installation part of cm-kit's manual.
- The CM tables built in the CM database. See CM Tables on CM Tables, in the Configuration part of cm-kit's manual.

## Working Sets

Round Trip takes the CM database to a folder of files and back. The configuration management lead runs it. The module also records the cutover, backs the database up, and rebuilds the database before its cutover.

### Behavior

A working set is the folder of files the database goes to and comes back from. See Working Set.

#### Export Command

The export command writes the database's records into a new working set.

#### Amend Command

The amend command brings the database to a working set in one transaction. See Amend.

#### Reconcile Command

The reconcile command compares each type's count in the working set with the database.

#### Round Trip Command

The round-trip command exports, checks, amends, and reconciles in that order.

#### Cutover Command

The cutover command prints the cutover, or records or clears it. The cutover is the day the database becomes the record. See Master Record.

#### Backup Command

The backup command backs up the database and verifies the backup. The amend needs a full backup since the database's last write. See Backup Check.

#### Rebuild Command

The rebuild command backs the database up, drops each table in `cm`, builds the tables from the model, and loads the data files. It prints the backup file's path before it drops a table. Restore that file where the rebuild stops. It runs only on a database the `cmdb` section marks `rebuildable`, and After Cutover says why it refuses past the cutover.

### Master Record

The master record is the copy you trust when two copies differ. Which copy that is changes at the cutover, and the commands refuse what would undo the master record.

#### Before Cutover

The data files are the record. You change a record in its data file, check the files, and load them. See Load on [Records](Records.md). The load makes the database match the files. A row the files lack stays in the database and the load names it, so you decide it.

#### Cutover

The cutover is the day the database becomes the record. The configuration management lead records it with `cm cmdb cutover record` once the teams enter their changes in the database. The database keeps the day and the time in UTC, who recorded it, and a note.

#### After Cutover

The database is the record. A load from the data files would put the data files' values back over the changes made in the database, so the load refuses. The rebuild refuses too, since it would lose each record entered since the cutover. Entering decision files with `cm cmdb records add` writes the database, so it needs a full backup since the database's last write, as an amend does. The cm-kit sheets come from a working set: `cm cmdb exchange write` refuses without `--from`, since the data files would give their last state before the cutover.

### Working Set

A working set is a folder of data files exported from the CM database, with a manifest. It is how a change reaches the database after the cutover, and how you see the database's records as files at any time.

#### Contents

The export writes one data file per type that has records, in the same form as the data folder, so the same check reads it. The manifest names the database and the server the working set came from, and the time by the server's clock. It also gives each type's count. See Working Set Files on [File Layouts](../Reference/File-Layouts.md).

#### Amend

You export a working set into a new folder, change records in its files, or read a team's workbook into it, and check it. Then you amend the database from it. The amend removes each row missing from the working set, so a record deleted from a file leaves the database too.

##### Manifest Check

The amend reads the manifest before it changes a row. It refuses a working set from another database. Past the cutover it refuses one taken before the cutover's time, the same day included. It also refuses one taken before the database's last write, since the amend would undo the changes made since. Each load, amend, and rebuild records the time of its write, so a write that only removes rows counts too. Export a new working set and make your change again in it.

##### Backup Check

The amend refuses to change a row when the database's last write came after its last full backup. Back the database up first.

### Commands

| Command | Result |
| --- | --- |
| `cm cmdb sets export` | Writes the database's records into a new working set |
| `cm cmdb sets amend` | Brings the database to a working set |
| `cm cmdb sets reconcile` | Compares each type's count in a working set with the database |
| `cm cmdb sets round-trip` | Exports, checks, amends, and reconciles in order |
| `cm cmdb cutover` | Prints the cutover, or records or clears it |
| `cm cmdb backup` | Backs up the database and verifies the backup |
| `cm cmdb rebuild` | Drops the `cm` tables, builds them, and loads the records |

The steps are in the sections of this chapter that follow.

## Backup

Back up the CM database and verify the backup. The configuration management lead does this before each amend that changes a row, which refuses until the database has a full backup since its last write. An amend is a write, so the next amend needs a backup of its own.

This section also needs a login allowed to back up the database and verify the backup. Verifying needs the right to create a database. Where the everyday login lacks it, the `cmdb` section's `rebuild_user` line names the login that has it. See CMDB Section on [Settings File](../Reference/Settings-File.md).

PowerShell:

```powershell
cm cmdb backup
```

Git Bash:

```bash
cm cmdb backup
```

The command backs up the database with a checksum, reads the backup back to verify it, and prints `backed up to`, the file's path on the server, and `verified`. The file goes to the folder the `cmdb` section's `backup_folder` line names, or to the server's default backup folder.

### Result

The printed path is a file on the server, under the backup folder.

## Round Trip

Take the CM database to files and back in one command, to show the database and its files agree. The configuration management lead runs it as a routine check and after a change to the kit.

This section also needs these.

- A folder for the working set, `<working-set-folder>`, outside the model folder. The export makes it, or writes into it when it has zero files.
- A backup since the last write, from Backup, where the amend would change a row.

PowerShell:

```powershell
cm cmdb sets round-trip --out <working-set-folder>
```

Git Bash:

```bash
cm cmdb sets round-trip --out <working-set-folder>
```

The command exports, checks, amends, and reconciles in order, and prints each step's name before its output: `Export`, `Check`, `Amend`, and `Reconcile`.

### Result

Under `Amend` the output reads `no change`, under `Reconcile` it reads that the types agree, and the command exits 0.

## Amendment

Change the CM database through a working set: export it, change records in its files, check it, and amend the database from it. The configuration management lead does this for every change after the cutover. Before the cutover the data files are the record, and the next Load on [Records](Records.md) puts their values back over an amend, so change the data files instead. See Working Set under Working Sets.

This section also needs a folder for the working set, `<working-set-folder>`, outside the model folder and the data folder. The export makes it, or writes into it when it has zero files.

### Working Set Export

PowerShell:

```powershell
cm cmdb sets export --out <working-set-folder>
```

Git Bash:

```bash
cm cmdb sets export --out <working-set-folder>
```

The command prints `Wrote` and the folder, then the count of records and the count of the model's types. The export writes a file for each type that has records.

### Changes

Change the records in the working set's data files, add a record, or delete one. A record deleted from a file leaves the database at the amend. To take in a team's workbook, read it into the working set with Team Workbook on [Workbooks](Workbooks.md).

### Working Set Check

PowerShell:

```powershell
cm cmdb records check --from <working-set-folder>
```

Git Bash:

```bash
cm cmdb records check --from <working-set-folder>
```

Fix each finding until the last line reads `no finding`.

### Backup Before The Amendment

Back up the database with Backup.

### Dry Run

PowerShell:

```powershell
cm cmdb sets amend --from <working-set-folder> --dry-run
```

Git Bash:

```bash
cm cmdb sets amend --from <working-set-folder> --dry-run
```

Under `Would change`, the command prints what the amend would add and change, and each row it would remove, marked `removed`.

### Amendment Run

PowerShell:

```powershell
cm cmdb sets amend --from <working-set-folder>
```

Git Bash:

```bash
cm cmdb sets amend --from <working-set-folder>
```

The command prints the same lines, with the `Would change:` line above them gone. The last line has the totals, with the rows removed. All of it runs in one transaction.

### Reconciliation

PowerShell:

```powershell
cm cmdb sets reconcile --from <working-set-folder>
```

Git Bash:

```bash
cm cmdb sets reconcile --from <working-set-folder>
```

The command prints the database and that its types agree, and exits 0.

### Result

Export a new working set, and dry-run the amend from it. It shows `no change`. Past the cutover, a second dry run from the first working set refuses, since the amend wrote to the database after that working set was taken.

## Rebuild

Drop the CM tables, build them from the model, and load the records from the data files. The configuration management lead does this before the cutover, after a change to the model or to the data files, where the data files are the master record. See Before Cutover, under Master Record. After this section, the database has the tables of the model and the records of the data files.

This section needs the following.

- The database not past its cutover, and marked `rebuildable = true` in the `cmdb` section of cm-kit's settings. See CMDB Section on [Settings File](../Reference/Settings-File.md).
- A login allowed to back up the database, verify the backup, and drop and create its tables. Where the everyday login lacks the right to verify, the `rebuild_user` line names the login that has it, with its password set. See CMDB Password on Tokens, in the Installation part of cm-kit's manual.

### Database Rebuild

Type the database's name back after `--confirm`. The command backs the database up and verifies the backup, drops each table in `cm`, builds the tables, and loads the records from the data files.

PowerShell:

```powershell
cm cmdb rebuild --confirm <cm-database>
```

Git Bash:

```bash
cm cmdb rebuild --confirm <cm-database>
```

### Result

The command shows the backup's path, the count of statements it dropped and built with, and the load's lines. A warehouse in the same database keeps its `wh` tables, so rebuild it too where the reports read it. See Warehouse Rebuild, in the Maintenance part of cm-kit's manual.

## Cutover

Record the day the CM database becomes the master record. The configuration management lead does this once, when the teams start to enter their changes in the database. See Master Record under Working Sets for what changes.

This section also needs the records loaded, and your decision to cut over.

### Cutover State

PowerShell:

```powershell
cm cmdb cutover
```

Git Bash:

```bash
cm cmdb cutover
```

The command prints the database and `no cutover`.

### Cutover Record

Type the database's name back after `--confirm`, as the `cmdb` section's `database` line spells it.

PowerShell:

```powershell
cm cmdb cutover record --by "<your-name>" --confirm <database> --note "<note>"
```

Git Bash:

```bash
cm cmdb cutover record --by "<your-name>" --confirm <database> --note "<note>"
```

The command prints the database and `cutover on` with the server's date in UTC. Then it gives who recorded the cutover, and the note.

### Cleared Cutover

Clear a cutover only to undo one recorded in error. On a database whose cutover is unrecorded, the command prints `no cutover`.

PowerShell:

```powershell
cm cmdb cutover clear --confirm <database>
```

Git Bash:

```bash
cm cmdb cutover clear --confirm <database>
```

### Result

PowerShell:

```powershell
cm cmdb cutover
```

Git Bash:

```bash
cm cmdb cutover
```

The command prints the cutover. From now on Load on [Records](Records.md) refuses, and a change goes through Amendment.

## Model Change After Cutover

Bring a change to the model into the CM database after the cutover. The rebuild refuses then, since it would lose the records entered since. A change to the model is a change to cm-kit, since the model's source is `cmdb/schema/uaf` in cm-kit's repository. It ships in a release of cm-kit, and reaches the workspace through CMDB Model and CM Tables on Upgrades, in the Maintenance part of cm-kit's manual. These steps are CM Tables' apply, run after the cutover.

This section needs a full backup of the database since its last write. See Backup.

### Additions

Run the apply. A table for a type the database lacks, and a column a type gains that leaves its value optional, come in as the model states them.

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

The command prints `ran` and the count of statements. A required column on a table that has rows comes in allowing empty values, without its keys and indexes, and the command shows it with `required, not yet enforced`. SQL Server adds a required column to a table with rows only with a default value. The kit gives none, since a default would put a value in the master record that no source gave.

### Values

Fill each such column from a working set. Export a working set, give each record the new value in its data file, and amend from it. See Amendment. The amend checks for a backup first.

### Required Column

Run the apply again, with the commands under Additions. Where no row leaves the column empty, the apply makes it required, then adds its keys and indexes, and prints `ran` and the count. Where rows still leave it empty, it shows `required, not yet enforced` with the count of those rows. Fill them, and run it again.

A column the database types otherwise than the model, a column or a table the model lacks, as for a removed attribute or a renamed type, each stop the apply after its additions, with `it needs a specification of its own`, and the command exits 1. Moving its values to the type the model states depends on the data, so it waits for a specification of its own.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `The settings file does not mark <cm-database> rebuildable` | The `cmdb` section lacks the line `rebuildable = true` | Add the line, for a database before its cutover |
| `BACKUP DATABASE`, then the statement and, at its end, the server's reason | The login may not back up, or the folder is not one the server can write | Grant the login the permission, or give `backup_folder` a folder the server writes |
| `RESTORE VERIFYONLY`, then the statement and `CREATE DATABASE permission denied in database 'master'` | The login backed the database up and may not verify the backup | Add the `rebuild_user` line naming a login that has the `dbcreator` role, and set its password. See CMDB Password on Tokens, in the Installation part of cm-kit's manual. |
| `Stopped at <step>` | That step refused or found a fault. A refusal's reason follows this line, and a finding's lines are above it | Read the step's message, and find it in this table |
| `<working-set-folder> has files; export into a new or empty folder` | The folder has files in it | Name a folder with zero files, or a path the export makes |
| `<working-set-folder> is inside the model folder <model-folder>; a working set belongs outside it` | The folder is under the model folder | Give a folder outside it |
| `No manifest: <path>` | The folder after `--from` is not a working set. Its `manifest.json` is missing | Name the folder `cm cmdb sets export` wrote. Before the cutover, run `cm cmdb sets amend` with `--from` left out, to amend from the data files |
| `<database> passed cutover on <date>, recorded by <name>. The database is the master record, and an amend from the data files would remove every record entered in it` | `cm cmdb sets amend` ran with `--from` left out past the cutover | Export a working set, make the change in it, and amend from it. See Amendment |
| `The working set was taken from <database>, and the settings file names <database>` | The working set came from another database. The amend and the reconcile both refuse it | Export from this database |
| `<database> passed cutover on <date>, recorded by <name>. The working set was taken <time>, before the cutover` | The working set was taken before the cutover | Export a new working set, and make the change again in it |
| `<database> passed cutover on <date>, recorded by <name>. The working set was taken <time>, and <database> was written after it` | The database changed after the export | Export a new working set, and make the change again in it |
| `<database> has no full backup since its last write` | The database's last write came after its last full backup, and the amend would change a row. The two refusals above come before this one | Run Backup, or give `--no-backup-check` where a backup is not needed |
| `<type>: <count> in the working set, <count> in <database>` | The reconcile found a type whose counts differ | Run the dry run again to see the rows that differ |
| `--confirm names <name>, and the settings file names <database>` | The name typed back differs | Type the database's name exactly |
| `<database> already passed cutover on <date>, recorded by <name>` | A cutover is recorded already | Read it with `cm cmdb cutover` |
