# CM Database

Build the tables of the CM database and of the warehouse. The CM database has CMDB-kit's configuration items in the schema `cm`. The warehouse is cm-kit's reporting tables in the schema `wh`, which the loads fill and the dashboards read. CMDB-kit builds its tables first, since the warehouse's dimensions read them. The database designer does this, with the configuration management lead, after [Build Agent](Build-Agent.md) and before [Pipelines](Pipelines.md), whose loads write to the warehouse. On Bravo, a member of the DBA group also gives the lead read access to the design databases.

A kit creates tables only where its sign-in may. On Alpha, the kits' service account may create tables in the Dev database alone, so for the system's database, Prod, and for Test, each kit writes a script and a DBA runs it. On Bravo, create the tables with the kits where the lab's SQL Server lets the sign-in, and otherwise write the scripts the same way.

## Prerequisites

- The CM database on the server, empty or with part of the tables, which the DBA group makes. The name is `<cm-database>`, as Workspace Start gave it to CMDB-kit.
- A terminal set up for the kits, in cm-kit's workspace with CMDB-kit's workspace in `CMDB_WORKSPACE`, and on Bravo CMDB-kit's password set. See [Workspaces](Workspaces.md). These commands need no token.
- A sign-in to SQL Server for the warehouse commands. With Windows sign-in it is the account you run the kit as. With a SQL login, the kit reads the password from an environment variable.
- The rights to create a schema and tables in the CM database, and to alter the schema `wh`, which setting a description needs, for the sign-in that creates the tables. Without them, write the scripts, and a DBA runs them.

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

The kit shows `Added to`, the path of the settings file, and the section it added. Add `--port <sql-port>` where the server listens on another port than 1433. Add `--password-variable <password-variable>` where the login's password is kept in another variable than `CM_WAREHOUSE_PASSWORD`.

Where the file has a `warehouse` section already, the kit leaves the file as it was and says so. Change the lines under `[warehouse]` in a text editor, since TOML refuses a file that names a section twice. [Settings File](../Reference/Settings-File.md) gives each line. Add `rebuildable = true` there only where the warehouse is to be dropped and built again. See [Warehouse Rebuild](Warehouse-Rebuild.md).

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

The command shows no line. The variable lasts as long as the terminal window. Where the settings file has a `password_variable` line, set the variable that line names in place of `CM_WAREHOUSE_PASSWORD`.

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

The kit prints a line such as `<warehouse-database>: 10 dimensions, 3 facts, and the load control table in wh`, and exits 0. Where the CM database lacks a CM table a dimension reads, it shows a line for each such table and exits 1. The plan is then not ready. The script still writes the tables the plan has, but Create The Warehouse Tables and the loads refuse to run until the CM table is there. Build the CM tables first.

### Write The Warehouse Script (A/B)

Write the script where the kit's sign-in cannot create tables, as on Alpha's Prod and Test. `--empty` writes the whole plan and reads no warehouse, for a database with none of the warehouse's tables. Leave `--empty` out for a database that has part of them, and the script has only what the database lacks. The script starts with a batch that sets the session options, then `CREATE SCHEMA` where the database lacks the schema, then the tables.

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

The kit shows `<warehouse-database>: ready` and exits 0. Run Create The Warehouse Tables again, and it shows `ran 0 statements`.

Where the database differs, the kit shows `<warehouse-database>:` and a line for each difference, and exits 1 for `lacks:` and `replaces:`.

| Line | Meaning |
| --- | --- |
| `lacks:` | The first line of a statement the database lacks, such as a check constraint dropped from a table |
| `replaces:` | The `DROP INDEX` of an index the plan replaced with another, such as a fact's identity index from before the `network` column |
| `describes otherwise:` | A description that differs from the plan's |

Run Create The Warehouse Tables to put each right. It drops the replaced indexes first, then adds the columns, indexes, and checks, and sets the descriptions. It deletes no row.

#### Earlier Dimensions

A warehouse built before CMDB-kit moved to the UAF model lacks dimensions the plan adds, such as `dim_system` and `dim_information`, and columns the plan adds to `dim_site`, `dim_site_system`, and `dim_product_version`. It also has each earlier dimension, such as `dim_product`, which the check lists as a table the plan does not state. Run Create The Warehouse Tables, then load the dimensions. See [Load The Warehouse](../Tasks/Load-The-Warehouse.md). The earlier dimensions stay, and no load writes to them again. [Warehouse Tables](../Reference/Warehouse-Tables.md) names the dimension that takes each one's place.

### Fill The Manuals Again (A/B)

The `warehouse` section now states the SQL Server and the CM database, so fill cm-kit's manual again. See Fill cm-kit's Manual on [Filled Manuals](Filled-Manuals.md). The `manual` lines for `sql-server` and `cm-database` can stay, and give the same values.

### Give The Lead Access To The Design Databases (B)

A member of the DBA group gives the configuration management lead's login the right to read the objects of the design database, `<design-database>`, and of the delivered database, `<delivered-database>`, so the kit reads each database's design. The lead's commands read SQL Server's own list of a database's objects and change no data. Do this once for each of the two databases, and again for a new login.

Where the team has neither database yet, the DBA group makes both first, with names agreed with the lead. The group gives the lead the names, the server, and its port for the `designs` section of the settings file. See DBA Group on [Role Guide](../Overviews/Role-Guide.md). `<sql-user>` is the lead's login, which the lead's settings file names on the `user` line of that section, or the lead's Windows account where the lead signs in that way. A login in `sysadmin`, or one that owns the database, reads each object already, so for such a login skip to telling the lead.

Run these in each of the two databases, with SQL Server Management Studio or `sqlcmd`, signed in as one who can create a user and grant a permission there, such as the database's owner. The first statement makes a user for the login, and the second gives the user the right to see the database's objects.

```sql
CREATE USER [<sql-user>] FOR LOGIN [<sql-user>];
GRANT VIEW DEFINITION TO [<sql-user>];
```

The tool reports no error. Where the database has a user for the login already, the first statement reports that it exists, and you run the grant alone. Then tell the lead the access is in place, and give the lead the login's password by the way your team passes a secret, where the lead does not have it.

SQL Server shows a login only the objects it has a permission on, and reports no error for the rest. A login without the grant reads no object, and the kit refuses the reading with `The design of <design-database> on <design-server> has no table`. A database before its first script also has no table, and the kit gives the same message, so the message cannot tell a missing grant from an empty database. To read the permission itself, the lead runs this in each database, signed in as the lead's login.

```sql
SELECT HAS_PERMS_BY_NAME(DB_NAME(), 'DATABASE', 'VIEW DEFINITION');
```

It prints `1` where the login has the permission in that database, and `0` where it lacks it. With `1`, the `has no table` message means the database has no table yet, and the kit reads it once the first script is applied.

## Later Changes

Build the warehouse tables again, from Plan The Warehouse Tables, after CMDB-kit adds or changes a CM table a dimension reads. See also Build The CM Tables The Model Adds on [Kit Upgrades](Kit-Upgrades.md).

## Check

`cmdb tables check` prints the CM database's name and `ready`, and `cm warehouse tables check` prints `<warehouse-database>: ready`. Each exits 0. A second apply of either runs no statement.

## Untested

- The rights a sign-in needs where another sign-in made the schema `wh`. A sign-in with the rights to create a schema and tables alone built the tables and ran both loads, since it made the schema and so owns it. Granting the listed rights one by one on a schema another sign-in owns, then building the tables as that sign-in, would prove them.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Cannot reach <database> on <sql-server>:<sql-port>` | The server did not answer, refused the sign-in, or has no such database | Check the server and the port in CMDB-kit's settings file, the sign-in, and that the DBA group made the database |
| `The model does not map to the plan; run cmdb tables plan` | An attribute maps to no column | Run Plan The CM Tables, and fix the model |
| A statement, then the server's reason | The server refused a statement, such as for lack of permission | Write the script, and have a DBA run it |
| `ALTER TABLE only allows columns to be added that can contain nulls`, after an `ALTER TABLE` | The model requires an attribute, and the table has rows | On a rehearsal database, fill the attribute in the data files and rebuild the database. See [Rehearsals](Rehearsals.md). On a database past its cutover, add the column allowing nulls, fill it, then make it required |
| `Settings file names no warehouse.server`, or `warehouse.cm_database` or `warehouse.user` | cm-kit's `warehouse` section lacks a line | Add the line. See Add The Warehouse Section. |
| `has a warehouse section already; change its lines in a text editor` | The section is in the file | Change the lines under `[warehouse]` in a text editor |
| `Cannot reach <warehouse-database> on <sql-server>:<sql-port>: CM_WAREHOUSE_PASSWORD is not set` | The terminal has no password for a SQL login | Set it. See Set The Warehouse Password. |
| A line naming a CM table, then `the plan is not ready, run cm warehouse tables plan` | The CM database lacks a CM table a dimension reads | Build the CM tables, then plan again |
| `wh.<table>.<column> is` a type, `and the plan states` another | A column has another type than the plan | Change the column, then check again |
| `Cannot find the login '<sql-user>'` | The server has no login of that name | Have the server's administrator make the login, then make the user |
| `User, group, or role '<sql-user>' already exists in the current database.` | The database has a user for the login already | Run the grant alone |
| The lead's reading says `The design of <design-database> on <design-server> has no table` | The login lacks `VIEW DEFINITION` in that database, or the database has no table yet | Run the check query as the lead's login. With `0`, run the grant. With `1`, the database has no table until its first script is applied |
| `the settings file is as it was`, after a message about a line | A value given to `cm warehouse settings` is refused, such as a SQL login with no `--user` | Run the command again with the value the message asks for |
| `wh.<table> is not a table the plan states` | The schema `wh` has a table the kit does not write, such as a dimension from before CMDB-kit's UAF model | For an earlier dimension, point each dashboard that reads it at the dimension that takes its place, then drop it. For another table, move it to another schema, or name another schema in the settings file's `schema` line |
