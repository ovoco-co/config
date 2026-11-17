# CM Database

Build the tables of the CM database and of the warehouse. The CM database has CMDB-kit's configuration items in the schema `cm`. The warehouse is cm-kit's reporting tables in the schema `wh`, which the loads fill and the dashboards read. CMDB-kit builds its tables first, since the warehouse's dimensions read them. The database designer does this, with the configuration management lead, after [Build Agent](Build-Agent.md) and before [Pipelines](Pipelines.md), whose loads write to the warehouse. On Bravo, a member of the DBA group also gives the lead read access to the design databases.

A kit creates tables only where its sign-in may. On Alpha, the kits' service account may create tables in the Dev database alone, so for the system's database, Prod, and for Test, each kit writes a script and a DBA runs it. On Bravo, create the tables with the kits where the lab's SQL Server lets the sign-in, and otherwise write the scripts the same way.

## Before You Begin

- The CM database on the server, empty or with part of the tables, which the DBA group makes. The name is `<cm-database>`, as you gave it to CMDB-kit under CMDB-kit Workspace on [Workspaces](../Installation/Workspaces.md).
- A terminal set up for the kits, in cm-kit's workspace with CMDB-kit's workspace in `CMDB_WORKSPACE`, and on Bravo CMDB-kit's password set. See [Workspaces](../Installation/Workspaces.md). These commands need no token.
- A sign-in to SQL Server for the warehouse commands. With Windows sign-in it is the account you run the kit as. With a SQL login, the kit reads the password from an environment variable.
- The rights of the sign-in that creates the tables and runs the loads. A sign-in that may create a schema and tables makes the schema `wh`, so it owns it and needs no other right there. Where another sign-in owns `wh`, the sign-in needs the rights under Rights On Another Owner's Schema. Without them, write the scripts, and a DBA runs them.

## Values

| Placeholder | Value |
| --- | --- |
| `<sql-server>` | The SQL Server with the CM database |
| `<cm-database>` | The CM database |
| `<sql-user>` | On Bravo, the SQL login the warehouse commands sign in with, where the lab's server takes one |
| `<sql-password>` | That login's password |
| `<authority-name>` | Where the SQL Server asks for an encrypted connection, the name of the authority that signed its certificate, such as your company's root authority. The DBA group names it |
| `<database-certificate>` | The file you save that authority's certificate in, such as `<workspace-folder>\company-root.cer` |

## CM Tables

### Plan

Print the tables CMDB-kit's model needs.

PowerShell:

```powershell
cmdb tables plan
```

Git Bash:

```bash
cmdb tables plan
```

The command prints the database with the count of its tables and link tables in `cm`, and exits 0. Where an attribute of the model maps to no column, it prints the attribute with why, and exits 1.

### Script

Write the script where the kit's sign-in cannot create tables, as on Alpha's Prod and Test. For an empty database, give `--empty`, and the command reads no listing from the server. Leave `--empty` out for a database with part of the tables, and the script creates only what the database lacks.

PowerShell:

```powershell
cmdb tables script --empty
```

Git Bash:

```bash
cmdb tables script --empty
```

The command prints `Wrote`, the path of `output/scripts/<cm-database>.sql` in CMDB-kit's workspace, and the count of its statements. Give the file to a DBA, who connects to `<cm-database>`, in SQL Server Management Studio or with `sqlcmd -d <cm-database>`, and runs it. The script names no database, and each batch ends with `GO`.

### Tables Built

Where the kit's sign-in can create tables, as on Alpha's Dev database, look at the statements, then apply them.

PowerShell:

```powershell
cmdb tables apply --dry-run
cmdb tables apply
```

Git Bash:

```bash
cmdb tables apply --dry-run
cmdb tables apply
```

The dry run prints the script and leaves the database as it was. The apply prints the database and the count of statements it ran.

### Tables Check

PowerShell:

```powershell
cmdb tables check
```

Git Bash:

```bash
cmdb tables check
```

The command prints the database's name and `ready`, and exits 0. Where it exits 1, it names each statement the database lacks, each column the database types otherwise than the plan, and each table in `cm` the model does not state. The commands drop no table and change no column. So a column typed otherwise, and a table the model does not state, stay until you or a DBA decide each one and change it by hand.

## Server Certificate

Do this step where the SQL Server asks for an encrypted connection. Skip it where the server does not. Save the certificate of the authority that signed the server's certificate as a file. Windows keeps it among the trusted root authorities, so read it from there.

PowerShell:

```powershell
$root = Get-ChildItem Cert:\LocalMachine\Root | Where-Object Subject -like "*<authority-name>*" | Select-Object -First 1
"-----BEGIN CERTIFICATE-----", [Convert]::ToBase64String($root.RawData, "InsertLineBreaks"), "-----END CERTIFICATE-----" | Set-Content -Encoding ascii <database-certificate>
$root.Subject
```

Git Bash:

```bash
powershell.exe -NoProfile -Command '$root = Get-ChildItem Cert:\LocalMachine\Root | Where-Object Subject -like "*<authority-name>*" | Select-Object -First 1; "-----BEGIN CERTIFICATE-----", [Convert]::ToBase64String($root.RawData, "InsertLineBreaks"), "-----END CERTIFICATE-----" | Set-Content -Encoding ascii <database-certificate>; $root.Subject'
```

The last line shows the authority's full name, which starts `CN=` and the name you gave. Where Windows has no root authority of that name, PowerShell shows `Exception calling "ToBase64String"` and `Value cannot be null`, and saves no file. Ask the DBA group for the name again.

## Warehouse Settings

### Warehouse Section

Add the `warehouse` section to cm-kit's settings file. The warehouse is in the CM database, in the schema `wh`, so give no database of its own. On Alpha, cm-kit signs in with the Windows service account.

PowerShell:

```powershell
cm warehouse settings --server <sql-server> --cm-database <cm-database> --authentication windows
```

Git Bash:

```bash
cm warehouse settings --server <sql-server> --cm-database <cm-database> --authentication windows
```

Where you saved the company's root certificate, add `--certificate`, and give the server's full name, as its certificate names it, such as `sql01.example.com`.

PowerShell:

```powershell
cm warehouse settings --server <sql-server> --cm-database <cm-database> --authentication windows --certificate <database-certificate>
```

Git Bash:

```bash
cm warehouse settings --server <sql-server> --cm-database <cm-database> --authentication windows --certificate <database-certificate>
```

On Bravo, where the lab's SQL Server takes a SQL login, give the login in place of Windows sign-in. The kit reads its password from `CM_WAREHOUSE_PASSWORD`. A SQL login takes `--certificate` the same way.

PowerShell:

```powershell
cm warehouse settings --server <sql-server> --cm-database <cm-database> --user <sql-user>
```

Git Bash:

```bash
cm warehouse settings --server <sql-server> --cm-database <cm-database> --user <sql-user>
```

The kit shows `Added to`, the path of the settings file, and the section it added. Add `--port <sql-port>` where the server listens on another port than 1433. Add `--password-variable <password-variable>` where the login's password is kept in another variable than `CM_WAREHOUSE_PASSWORD`.

Where the file has a `warehouse` section already, the kit leaves the file as it was, says so, and exits 2. Change the lines under `[warehouse]` in a text editor, since TOML refuses a file that names a section twice. [Settings File](../Reference/Settings-File.md) gives each line. Add `rebuildable = true` there only where the warehouse is to be dropped and built again. See [Warehouse Rebuild](../Maintenance/Warehouse-Rebuild.md).

### Password

Do this on Bravo.

Where the `warehouse` section names a SQL login, set its password in the terminal. On Alpha, with Windows sign-in, skip this step.

PowerShell:

```powershell
$env:CM_WAREHOUSE_PASSWORD = "<sql-password>"
```

Git Bash:

```bash
export CM_WAREHOUSE_PASSWORD='<sql-password>'
```

The command shows no line. The variable lasts as long as the terminal window. Where the settings file has a `password_variable` line, set the variable that line names in place of `CM_WAREHOUSE_PASSWORD`.

## Warehouse Tables

### Plan

The kit reads the columns of the CM tables from the CM database, and leaves both as they were.

PowerShell:

```powershell
cm warehouse tables plan
```

Git Bash:

```bash
cm warehouse tables plan
```

The kit prints a line such as `<warehouse-database>: 10 dimensions, 14 facts, and the load control table in wh`, and exits 0. Where the CM database lacks a CM table a dimension reads, it shows a line for each such table and exits 1. The plan is then not ready. The script still writes the tables the plan has, but Create The Warehouse Tables and the loads refuse to run until the CM table is there. Build the CM tables first.

### Script

Write the script where the kit's sign-in cannot create tables, as on Alpha's Prod and Test. `--empty` writes the whole plan and reads no warehouse, for a database with none of the warehouse's tables. Leave `--empty` out for a database that has part of them, and the script has only what the database lacks. The script starts with a batch that sets the session options, then `CREATE SCHEMA` where the database lacks the schema, then the tables.

PowerShell:

```powershell
cm warehouse tables script --empty
```

Git Bash:

```bash
cm warehouse tables script --empty
```

The kit prints `Wrote` and the path of the script, `output/scripts/<warehouse-database>-wh.sql` in cm-kit's workspace, with the count of its statements. A DBA runs the file in SQL Server Management Studio, signed in with the rights to create a schema and tables.

### Rights On Another Owner's Schema

Where a DBA made the schema `wh`, or another sign-in owns it, a member of the DBA group gives the warehouse's sign-in these rights before the build. Run them in `<cm-database>`, with SQL Server Management Studio or `sqlcmd`, signed in as the schema's owner or a member of `db_owner`. `<sql-user>` is the warehouse's sign-in, the SQL login on the `user` line or the Windows account it runs as. Where the settings file's `schema` line names another schema than `wh`, write that name in place of `wh`.

```sql
GRANT VIEW DEFINITION ON SCHEMA::cm TO [<sql-user>];
GRANT SELECT ON SCHEMA::cm TO [<sql-user>];
GRANT CREATE TABLE TO [<sql-user>];
GRANT ALTER ON SCHEMA::wh TO [<sql-user>];
GRANT REFERENCES ON SCHEMA::wh TO [<sql-user>];
GRANT SELECT, INSERT, UPDATE ON SCHEMA::wh TO [<sql-user>];
```

The tool reports no error. Each right is for one part of the work.

| Right | What needs it |
| --- | --- |
| `VIEW DEFINITION` on `cm` | The plan, which reads the columns of the CM tables. Without it the plan reports each CM table as absent |
| `SELECT` on `cm` | The dimension load, which reads the CM tables |
| `CREATE TABLE` | The build. SQL Server grants it for the whole database, and the table still goes into the schema the sign-in may alter |
| `ALTER` on `wh` | The build, which creates the tables in the schema and sets their descriptions |
| `REFERENCES` on `wh` | The build's foreign keys from each fact to its dimensions |
| `SELECT`, `INSERT`, and `UPDATE` on `wh` | Both loads. The tables belong to the schema's owner, so the sign-in that built them still needs these |

### Dry Run

Where the kit's sign-in can create tables, print the script first. The dry run runs no statement.

PowerShell:

```powershell
cm warehouse tables apply --dry-run
```

Git Bash:

```bash
cm warehouse tables apply --dry-run
```

The kit prints the script, one batch after another, each ended with `GO`. Where the database has each part of the plan, it prints one comment line that starts `-- The database is ready.`

### Tables Built

PowerShell:

```powershell
cm warehouse tables apply
```

Git Bash:

```bash
cm warehouse tables apply
```

The kit prints `<warehouse-database>: ran` and the count of statements it ran.

### Tables Check

PowerShell:

```powershell
cm warehouse tables check
```

Git Bash:

```bash
cm warehouse tables check
```

The kit shows `<warehouse-database>: ready` and exits 0. Run the build under Tables Built again, and it shows `ran 0 statements`.

Where the database differs, the kit shows `<warehouse-database>:` and a line for each difference, and exits 1 for `lacks:` and `replaces:`.

| Line | Meaning |
| --- | --- |
| `lacks:` | The first line of a statement the database lacks, such as a check constraint dropped from a table |
| `replaces:` | The `DROP INDEX` of an index the plan replaced with another, such as a fact's identity index from before the `network` column |
| `describes otherwise:` | A description that differs from the plan's |

Run the build under Tables Built to put each right. It drops the replaced indexes first, then adds the columns, indexes, and checks, and sets the descriptions. It deletes no row.

#### Earlier Dimensions

A warehouse built before CMDB-kit moved to the UAF model lacks dimensions the plan adds, such as `dim_system` and `dim_information`, and columns the plan adds to `dim_site`, `dim_site_system`, and `dim_product_version`. It also has each earlier dimension, such as `dim_product`, which the check lists as a table the plan does not state. Run Create The Warehouse Tables, then load the dimensions. See Warehouse on [Reports](../User-Guide/Reports.md). The earlier dimensions stay, and no load writes to them again. [Warehouse Tables](../Reference/Warehouse-Tables.md) names the dimension that takes each one's place.

## Filled Manuals

The `warehouse` section now states the SQL Server and the CM database, so fill cm-kit's manual again. See Fill cm-kit's Manual on [Filled Manuals](../Installation/Filled-Manuals.md). The `manual` lines for `sql-server` and `cm-database` can stay, and give the same values.

## Design Databases

Do this on Bravo.

A member of the DBA group gives the configuration management lead's login the right to read the objects of the design database, `<design-database>`, and of the delivered database, `<delivered-database>`, so the kit reads each database's design. The lead's commands read SQL Server's own list of a database's objects and change no data. Do this once for each of the two databases, and again for a new login.

Where the team has neither database yet, the DBA group makes both first, with names agreed with the lead. The group gives the lead the names, the server, and its port for the `designs` section of the settings file. See DBA Group on [Roles](../Introduction/Roles.md). `<sql-user>` is the lead's login, which the lead's settings file names on the `user` line of that section, or the lead's Windows account where the lead signs in that way. A login in `sysadmin`, or one that owns the database, reads each object already, so for such a login skip to telling the lead.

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

Build the warehouse tables again, from Plan The Warehouse Tables, after CMDB-kit adds or changes a CM table a dimension reads. See also CM Tables on [Upgrades](../Maintenance/Upgrades.md).

## Examples

On the development computer, CMDB-kit's system workspace names the CM database `CM`, signed in with a SQL login. `cmdb tables plan` printed `CM: 250 tables and 40 link tables in cm`, and `cmdb tables check` printed `CM: ready`. The dry run of the apply printed one comment line.

```text
-- The database is ready. It has every table, key, index, and description the plan states.
```

`cmdb tables script --empty` printed `Wrote C:\cm\projects\cmdb-workspace\output\scripts\CM.sql: 4485 statements`. Without `--empty` it wrote the same file with `0 statements`, since the database had each table of the plan. After `cmdb backup` printed `verified`, `cmdb tables apply` printed `CM: ran 0 statements`, and the check printed `CM: ready` again.

The warehouse of the workspace of the project `Proto` signs in with a SQL login to `CM_TEST`, which has the schema `wh`. Its settings file has a `warehouse` section, so `cm warehouse settings` printed the file's path and `has a warehouse section already; change its lines in a text editor`, and exited 2.

```text
CM_TEST: 10 dimensions, 14 facts, and the load control table in wh
CM_TEST: ready
-- The database is ready. It has every table, column, key, index, check, and description the plan states.
```

The lines are the plan's, the check's, and the dry run's. `cm warehouse tables script --empty` wrote `output\scripts\CM_TEST-wh.sql` in that workspace with 473 statements, and without `--empty` with 0. `cm warehouse tables apply` printed `CM_TEST: ran 0 statements`, and the check printed `CM_TEST: ready` again.

The lead's login for the design databases, `PROTO_DESIGN` and `PROTO_DELIVERED`, is in `sysadmin`. The check query printed `1` in each database, so the grants were not needed.

### Certificate

The computer's SQL Server has a certificate for the name `172.25.224.1`, signed by an authority made on the development computer, which stands in for the company's. Windows does not keep that authority among its trusted roots, so the step with its name showed the exception and saved no file. In Git Bash the same step with the name of a root Windows does keep, `Trustwave Global`, showed that root's full name and saved its file.

```text
CN=Trustwave Global Certification Authority, O="Trustwave Holdings, Inc.", L=Chicago, S=Illinois, C=US
```

That file was deleted, and the test authority's own file was saved as `C:\cm\certificates\test-authority.cer`. With the `warehouse` section taken out of the settings file of the project `Proto`, `cm warehouse settings` with Windows sign-in and `--certificate` added the section.

```text
Added to C:\cm\projects\proto-workspace\settings.toml:
[warehouse]
server = "172.25.224.1"
authentication = "windows"
cm_database = "CM_TEST"
certificate = "C:/cm/certificates/test-authority.cer"
```

`cm warehouse tables check` printed `CM_TEST: ready`. The same with `--user cmdbkit` in PowerShell printed `CM_TEST: ready` too. With `localhost` on the `server` line, the check exited 2.

```text
Cannot reach CM_TEST on localhost:1433: 'X509' object has no attribute 'get_extension'. Check that C:\cm\certificates\test-authority.cer is the certificate of the authority that signed the server's certificate, and that the server line, localhost, is the name on the server's certificate
```

The settings file was put back as it was.

### Rights On The Warehouse Schema

The schema `wh` of `CM_TEST` belongs to `dbo`. A SQL login made for the run, with a user in `CM_TEST` and no right, was named on the `warehouse` section's `user` line. The warehouse tables were dropped first. The rights were then given one at a time, with the plan, the build, and the loads run after each.

| Rights given so far | What the kit showed |
| --- | --- |
| None | The plan showed `2 dimensions`, then `the CM tables have no system` and a line for each dimension |
| `VIEW DEFINITION` on `cm` | The plan showed `10 dimensions, 14 facts, and the load control table in wh`. The build stopped at its first table with `CREATE TABLE permission denied in database 'CM_TEST'` |
| `CREATE TABLE` | The build stopped with `The specified schema name "wh" either does not exist or you do not have permission to use it` |
| `ALTER` on `wh` | The build made the tables, then stopped at the first foreign key with `The REFERENCES permission was denied on the object 'dim_site'` |
| `REFERENCES` on `wh` | The build printed `CM_TEST: ran 409 statements`, and the check `CM_TEST: ready`. The dimension load stopped with `The SELECT permission was denied on the object 'product_status'`, in schema `cm` |
| `SELECT` on `cm` | Both loads stopped with `The SELECT permission was denied on the object`, then a table of `wh` |
| `SELECT`, `INSERT`, and `UPDATE` on `wh` | Both loads ran, and the second changed no row |

The tables the login built belong to `dbo`, the schema's owner. The login and its user were dropped afterward, and the settings file was put back.

### Design Database Grants

The SQL login `rebuilder` is outside `sysadmin` and had no user in `PROTO_DESIGN` or `PROTO_DELIVERED`. Signed in as that login, `sqlcmd` could not open either database, and the reading of the design stopped.

```text
Cannot reach PROTO_DESIGN on localhost:1433: Cannot open database "PROTO_DESIGN" requested by the login. The login failed. Login failed for user 'rebuilder'.
```

The two statements ran in each database, signed in with a Windows account in `sysadmin`. The check query, signed in as `rebuilder`, then printed `1` in each. With the `designs` section's `user` line naming `rebuilder`, the dry run of each reading read the design.

```text
Read Planner designed at Release-8.1.0-ER-B15: 1 table, 6 column, 1 key, 0 function, 0 stored procedure
Dry run: nothing written
Read Planner delivered at Release-8.1.0-ER-B15: 1 table, 5 column, 1 key, 0 function, 0 stored procedure
Dry run: nothing written
```

The first statement run a second time printed `User, group, or role 'rebuilder' already exists in the current database.` With the grant taken back, the check query printed `0`, and the reading stopped.

```text
The design of PROTO_DESIGN on localhost has no table. A login with no permission on the database's objects reads none and is told nothing; grant it VIEW DEFINITION
```

The users were dropped afterward, and the settings file was put back.

## Check

`cmdb tables check` prints the CM database's name and `ready`, and `cm warehouse tables check` prints `<warehouse-database>: ready`. Each exits 0. A second apply of either runs no statement.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Cannot reach <database> on <sql-server>:<sql-port>` | The server did not answer, refused the sign-in, or has no such database | Check the server and the port in CMDB-kit's settings file, the sign-in, and that the DBA group made the database |
| `The model does not map to the plan; run cmdb tables plan` | An attribute maps to no column | Plan the CM tables again, and fix the model. See CM Tables. |
| A statement, then the server's reason | The server refused a statement, such as for lack of permission | Write the script, and have a DBA run it |
| `ALTER TABLE only allows columns to be added that can contain nulls`, after an `ALTER TABLE` | The model requires an attribute, and the table has rows | On a rehearsal database, fill the attribute in the data files and rebuild the database. See [Rehearsals](../Maintenance/Rehearsals.md). On a database past its cutover, add the column allowing nulls, fill it, then make it required |
| `Settings file names no warehouse.server`, or `warehouse.cm_database` or `warehouse.user` | cm-kit's `warehouse` section lacks a line | Add the line. See Warehouse Settings. |
| `has a warehouse section already; change its lines in a text editor` | The section is in the file | Change the lines under `[warehouse]` in a text editor |
| `Cannot reach <warehouse-database> on <sql-server>:<sql-port>: CM_WAREHOUSE_PASSWORD is not set` | The terminal has no password for a SQL login | Set it. See Warehouse Settings. |
| `Exception calling "ToBase64String"`, then `Value cannot be null` | Windows keeps no root authority whose name has the name you gave | Ask the DBA group for the authority's name again |
| `No certificate file:` and a path | The `certificate` line names a file that is not there | Save the certificate. See Server Certificate. Then check the line names that file |
| `certificate verify failed`, then `Check that` the file `is the certificate of the authority` | The file is not the certificate of the authority that signed the server's certificate, or the `server` line is not the name on the server's certificate | Ask the DBA group for the authority's name and the server's full name. Save the certificate again, and write the full name on the `server` line |
| The plan reports `the CM tables have no` and a CM table for each dimension | The sign-in lacks `VIEW DEFINITION` on the schema `cm`, so it sees no CM table | Have the DBA group give the rights. See Rights On Another Owner's Schema |
| `permission denied`, or `The`, a right, and `permission was denied on the object`, from the build or a load | The sign-in lacks a right on a schema another sign-in owns | Have the DBA group give the rights. See Rights On Another Owner's Schema |
| A line naming a CM table, then `the plan is not ready, run cm warehouse tables plan` | The CM database lacks a CM table a dimension reads | Build the CM tables, then plan again |
| `wh.<table>.<column> is` a type, `and the plan states` another | A column has another type than the plan | Change the column, then check again |
| `Cannot open database`, the database's name, then `requested by the login` | The login has no user in that database | Make the user and give the grant. See Design Databases |
| `Cannot find the login '<sql-user>'` | The server has no login of that name | Have the server's administrator make the login, then make the user |
| `User, group, or role '<sql-user>' already exists in the current database.` | The database has a user for the login already | Run the grant alone |
| The lead's reading says `The design of <design-database> on <design-server> has no table` | The login lacks `VIEW DEFINITION` in that database, or the database has no table yet | Run the check query as the lead's login. With `0`, run the grant. With `1`, the database has no table until its first script is applied |
| `the settings file is as it was`, after a message about a line | A value given to `cm warehouse settings` is refused, such as a SQL login with no `--user` | Run the command again with the value the message asks for |
| `wh.<table> is not a table the plan states` | The schema `wh` has a table the kit does not write, such as a dimension from before CMDB-kit's UAF model | For an earlier dimension, point each dashboard that reads it at the dimension that takes its place, then drop it. For another table, move it to another schema, or name another schema in the settings file's `schema` line |
