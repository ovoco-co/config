# CM Database

Build the tables of the CM database and of the warehouse. The CM database has CMDB-kit's configuration items in the schema `cm`. The warehouse is cm-kit's reporting tables in the schema `wh`, which the loads fill and the dashboards read. CMDB-kit builds its tables first, since the warehouse's dimensions read them. The database designer does this, with the configuration management lead, after [Build Agent](Build-Agent.md) and before [Pipelines](Pipelines.md), whose loads write to the warehouse. On Bravo, a member of the DBA group also gives the lead read access to the design databases.

A kit creates tables only where its sign-in may. On Alpha, the kits' service account may create tables in the Dev database alone, so for the system's database, Prod, and for Test, each kit writes a script and a DBA runs it. On Bravo, create the tables with the kits where the lab's SQL Server lets the sign-in, and otherwise write the scripts the same way.

## Prerequisites

- The CM database on the server, empty or with part of the tables, which the DBA group makes. The name is `<cm-database>`, as Workspace Start gave it to CMDB-kit.
- A terminal opened as [Workspaces](Workspaces.md) gives, in cm-kit's workspace with CMDB-kit's workspace in `CMDB_WORKSPACE`, and on Bravo CMDB-kit's password set. These commands need no token.

## Values

| Placeholder | Value |
| --- | --- |
| `<sql-server>` | The SQL Server with the CM database |
| `<cm-database>` | The CM database |
| `<sql-user>` | On Bravo, the SQL login the warehouse commands sign in with, where the lab's server takes one |
| `<sql-password>` | That login's password |

## Steps

### Plan The CM Tables (A/B)

Print the tables CMDB-kit's model needs.

PowerShell:

```powershell
cmdb tables plan
```

Bash:

```bash
cmdb tables plan
```

The command prints the database with the count of its tables and link tables in `cm`, and exits 0. Where an attribute of the model maps to no column, it prints the attribute with why, and exits 1.

### Write The CM Tables Script (A/B)

Write the script where the kit's sign-in cannot create tables, as on Alpha's Prod and Test. For an empty database, give `--empty`, and the command reads no listing from the server. Leave `--empty` out for a database with part of the tables, and the script creates only what the database lacks.

PowerShell:

```powershell
cmdb tables script --empty
```

Bash:

```bash
cmdb tables script --empty
```

The command prints `Wrote`, the path of `output/scripts/<cm-database>.sql` in CMDB-kit's workspace, and the count of its statements. Give the file to a DBA, who connects to `<cm-database>`, in SQL Server Management Studio or with `sqlcmd -d <cm-database>`, and runs it. The script names no database, and each batch ends with `GO`.

### Apply The CM Tables (A/B)

Where the kit's sign-in can create tables, as on Alpha's Dev database, look at the statements, then apply them.

PowerShell:

```powershell
cmdb tables apply --dry-run
cmdb tables apply
```

Bash:

```bash
cmdb tables apply --dry-run
cmdb tables apply
```

The dry run prints the script and leaves the database as it was. The apply prints the database and the count of statements it ran.

### Check The CM Tables (A/B)

PowerShell:

```powershell
cmdb tables check
```

Bash:

```bash
cmdb tables check
```

The command prints the database's name and `ready`, and exits 0. Where it exits 1, it names each statement the database lacks, each column the database types otherwise than the plan, and each table in `cm` the model does not state.

### Add The Warehouse Section (A/B)

Add the `warehouse` section to cm-kit's settings file. The warehouse is in the CM database, in the schema `wh`, so give no database of its own. On Alpha, cm-kit signs in with the Windows service account.

PowerShell:

```powershell
cm warehouse settings --server <sql-server> --cm-database <cm-database> --authentication windows
```

Bash:

```bash
cm warehouse settings --server <sql-server> --cm-database <cm-database> --authentication windows
```

On Bravo, where the lab's SQL Server takes a SQL login, give the login in place of Windows sign-in. The kit reads its password from `CM_WAREHOUSE_PASSWORD`.

PowerShell:

```powershell
cm warehouse settings --server <sql-server> --cm-database <cm-database> --user <sql-user>
```

Bash:

```bash
cm warehouse settings --server <sql-server> --cm-database <cm-database> --user <sql-user>
```

The kit prints `Added to`, the path of the settings file, and the section it added. Add `--port <sql-port>` where the server listens on another port than 1433. Where the file has a `warehouse` section already, the kit leaves the file as it was and says so, and you change the lines under `[warehouse]` in a text editor.

### Set The Warehouse Password (B)

Where the `warehouse` section names a SQL login, set its password in the terminal. On Alpha, with Windows sign-in, skip this step.

PowerShell:

```powershell
$env:CM_WAREHOUSE_PASSWORD = "<sql-password>"
```

Bash:

```bash
export CM_WAREHOUSE_PASSWORD='<sql-password>'
```

The command prints no line. The variable lasts as long as the terminal window.

### Plan The Warehouse Tables (A/B)

The kit reads the columns of the CM tables from the CM database, and leaves both as they were.

PowerShell:

```powershell
cm warehouse tables plan
```

Bash:

```bash
cm warehouse tables plan
```

The kit prints a line such as `<warehouse-database>: 10 dimensions, 3 facts, and the load control table in wh`, and exits 0. Where the CM database lacks a CM table a dimension reads, it prints a line for each such table and exits 1. Build the CM tables first.

### Write The Warehouse Script (A/B)

Write the script where the kit's sign-in cannot create tables, as on Alpha's Prod and Test. `--empty` writes the whole plan, for a database with none of the warehouse's tables.

PowerShell:

```powershell
cm warehouse tables script --empty
```

Bash:

```bash
cm warehouse tables script --empty
```

The kit prints `Wrote` and the path of the script, `output/scripts/<warehouse-database>-wh.sql` in cm-kit's workspace, with the count of its statements. A DBA runs the file in SQL Server Management Studio, signed in with the rights to create a schema and tables.

### See What The Kit Would Create (A/B)

Where the kit's sign-in can create tables, print the script first. The dry run runs no statement.

PowerShell:

```powershell
cm warehouse tables apply --dry-run
```

Bash:

```bash
cm warehouse tables apply --dry-run
```

The kit prints the script, one batch after another, each ended with `GO`. Where the database has each part of the plan, it prints one comment line that starts `-- The database is ready.`

### Create The Warehouse Tables (A/B)

PowerShell:

```powershell
cm warehouse tables apply
```

Bash:

```bash
cm warehouse tables apply
```

The kit prints `<warehouse-database>: ran` and the count of statements it ran.

### Check The Warehouse Tables (A/B)

PowerShell:

```powershell
cm warehouse tables check
```

Bash:

```bash
cm warehouse tables check
```

The kit prints `<warehouse-database>: ready` and exits 0. Where the database differs, it prints a line for each difference: `lacks:` with a statement the database lacks, `replaces:` with an index the plan replaced, or `describes otherwise:` with a description. It exits 1 for `lacks:` and `replaces:`.

### Fill The Manuals Again (A/B)

The `warehouse` section now states the SQL Server and the CM database, so fill cm-kit's manual again, as [Filled Manuals](Filled-Manuals.md) gives under Fill cm-kit's Manual. The `manual` lines for `sql-server` and `cm-database` can stay, and give the same values.

### Give The Lead Access To The Design Databases (B)

A member of the DBA group gives the configuration management lead's login the right to read the objects of the design database and of the delivered database, so the kit reads each database's design. The DBA group makes both databases first, where the team has neither, and give the lead their names, their server, and its port for the `designs` section of the settings file. A login in `sysadmin`, or one that owns the database, reads each object already. Run these in each of the two databases, with SQL Server Management Studio or `sqlcmd`, signed in as one who can create a user and grant a permission there, such as the database's owner. `<sql-user>` is the lead's login, or the lead's Windows account where the lead signs in that way.

```sql
CREATE USER [<sql-user>] FOR LOGIN [<sql-user>];
GRANT VIEW DEFINITION TO [<sql-user>];
```

The tool reports no error. Where the database has a user for the login already, the first statement reports that it exists, and you run the grant alone. Then tell the lead, and give the lead the login's password by the way your team passes a secret. To check, the lead runs this in each database, signed in as the lead's login.

```sql
SELECT HAS_PERMS_BY_NAME(DB_NAME(), 'DATABASE', 'VIEW DEFINITION');
```

It prints `1` where the login has the permission, and `0` where it lacks it.

## Check

`cmdb tables check` prints the CM database's name and `ready`, and `cm warehouse tables check` prints `<warehouse-database>: ready`. Each exits 0. A second apply of either runs no statement.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Cannot reach <database> on <sql-server>:<sql-port>` | The server did not answer, refused the sign-in, or has no such database | Check the server and the port in CMDB-kit's settings file, the sign-in, and that the DBA group made the database |
| `The model does not map to the plan; run cmdb tables plan` | An attribute maps to no column | Run Plan The CM Tables, and fix the model |
| A statement, then the server's reason | The server refused a statement, such as for lack of permission | Write the script, and have a DBA run it |
| `ALTER TABLE only allows columns to be added that can contain nulls`, after an `ALTER TABLE` | The model requires an attribute, and the table has rows | On a rehearsal database, fill the attribute in the data files and rebuild the database, as [Rehearsals](Rehearsals.md) gives. On a database past its cutover, add the column allowing nulls, fill it, then make it required |
| `Settings file names no warehouse.server`, or `warehouse.cm_database` or `warehouse.user` | cm-kit's `warehouse` section lacks a line | Add the line, as Add The Warehouse Section gives |
| `has a warehouse section already; change its lines in a text editor` | The section is in the file | Change the lines under `[warehouse]` in a text editor |
| `Cannot reach <warehouse-database> on <sql-server>:<sql-port>: CM_WAREHOUSE_PASSWORD is not set` | The terminal has no password for a SQL login | Set it, as Set The Warehouse Password gives |
| A line naming a CM table, then `the plan is not ready, run cm warehouse tables plan` | The CM database lacks a CM table a dimension reads | Build the CM tables, then plan again |
| `wh.<table>.<column> is` a type, `and the plan states` another | A column has another type than the plan | Change the column, then check again |
| `Cannot find the login '<sql-user>'` | The server has no login of that name | Have the server's administrator make the login, then make the user |
| The lead's reading says `The design of <design-database> on <design-server> has no table` | The login lacks `VIEW DEFINITION` in that database, or the database has no table yet | Run the check query as the lead's login. With `0`, run the grant. With `1`, the database has no table until its first script is applied |
