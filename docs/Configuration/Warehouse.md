# Warehouse

Build the warehouse, cm-kit's reporting tables in the schema `wh` of the CM database. The loads fill the warehouse, and the dashboards read it. The database designer does this, with the configuration management lead, after [CM Tables](CM-Tables.md), since the warehouse's dimensions read the CM tables, and before [Pipelines](Pipelines.md), whose loads write to the warehouse. After this page, the warehouse has each table the plan states, and the loads can write to it.

cm-kit creates tables only where its sign-in may. On Alpha, the kits' service account may create tables in the Dev database alone, so for the system's database, Prod, and for Test, the kit writes a script and a DBA runs it. On Bravo, create the tables with the kit where the lab's SQL Server lets the sign-in, and otherwise write the script the same way.

## Before You Begin

- The CM tables built in the CM database. See [CM Tables](CM-Tables.md).
- A terminal set up for the kits, in cm-kit's workspace. See [Workspaces](../Installation/Workspaces.md). These commands reach SQL Server alone, so the server's token stays out of the work.
- A sign-in to SQL Server for the warehouse commands. With Windows sign-in it is the account you run the kit as. With a SQL login, the kit reads the password from an environment variable. See [Accounts](../Installation/Accounts.md).
- The rights of the sign-in that creates the tables and runs the loads. A sign-in that may create a schema and tables makes the schema `wh`, so it owns it, and ownership gives it each right it needs there. Where another sign-in owns `wh`, the sign-in needs the rights under Rights On Another Owner's Schema. Until it has them, write the script, and a DBA runs it.
- The authority's certificate saved as a file, where the SQL Server asks for an encrypted connection. See Server Certificate on [CM Tables](CM-Tables.md).

## Values

| Placeholder | Value |
| --- | --- |
| `<sql-server>` | The SQL Server with the CM database |
| `<cm-database>` | The CM database |
| `<sql-user>` | On Bravo, the SQL login the warehouse commands sign in with, where the lab's server takes one |
| `<sql-password>` | That login's password |
| `<authority-name>` | Where the SQL Server asks for an encrypted connection, the name of the authority that signed its certificate, such as your company's root authority. The DBA group names it |
| `<database-certificate>` | The file you save that authority's certificate in, such as `<workspace-folder>\company-root.cer` |

## Warehouse Settings

### Warehouse Section

Add the `warehouse` section to cm-kit's settings file. The warehouse is in the CM database, in the schema `wh`, so the section names the CM database. On Alpha, cm-kit signs in with the Windows service account.

The split layout is where the app's `settings.toml` has a `repositories` section. There the command below writes the section's lines into the app's file, but for the certificate. It writes the certificate, a path on your computer, into the `warehouse` section of `cm-local.toml`. Then bring the app's file into the settings repository's version line by a pull request. See Version Line on [Upgrades](../Maintenance/Upgrades.md). Where `cm-local.toml` has a `warehouse` section already, the command writes neither file and says so, so change its lines in a text editor.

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

The kit shows `Added to`, the path of the settings file, and the section it added. With the split layout, it shows a second `Added to` for `cm-local.toml` and the certificate's line, then the pull request step. Add `--port <sql-port>` where the server listens on another port than 1433. Add `--password-variable <password-variable>` where the login's password is kept in another variable than `CM_WAREHOUSE_PASSWORD`.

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

The next prompt appears when the command ends. The variable lasts as long as the terminal window. Where the settings file has a `password_variable` line, set the variable that line names in place of `CM_WAREHOUSE_PASSWORD`.

The `warehouse` section states the SQL Server and the CM database, so fill the manual again. See cm-kit Manual on [Filled Manuals](../Installation/Filled-Manuals.md). The `manual` lines for `sql-server` and `cm-database` can stay, and give the same values.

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

The kit shows a line such as `<warehouse-database>: 10 dimensions, 14 facts, and the load control table in wh`, and exits 0. Where the CM database lacks a CM table a dimension reads, it shows a line for each such table and exits 1. The plan is then not ready. The script still writes the tables the plan has, but the build under Tables Built and the loads refuse to run until the CM table is there. Build the CM tables first.

### Script

Write the script where the kit's sign-in cannot create tables, as on Alpha's Prod and Test. `--empty` writes the whole plan from the model alone, for a database still to get its warehouse tables. Leave `--empty` out for a database that has part of them, and the script has only what the database lacks. The script starts with a batch that sets the session options, then `CREATE SCHEMA` where the database lacks the schema, then the tables.

PowerShell:

```powershell
cm warehouse tables script --empty
```

Git Bash:

```bash
cm warehouse tables script --empty
```

The kit shows `Wrote` and the path of the script, `output/scripts/<warehouse-database>-wh.sql` in cm-kit's workspace, with the count of its statements. A DBA runs the file in SQL Server Management Studio, signed in with the rights to create a schema and tables.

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

SQL Server Management Studio shows `Commands completed successfully.`, and `sqlcmd` goes straight to its next prompt. Each right is for one part of the work.

| Right | What needs it |
| --- | --- |
| `VIEW DEFINITION` on `cm` | The plan, which reads the columns of the CM tables. A sign-in that lacks it gets a plan that reports each CM table as absent |
| `SELECT` on `cm` | The dimension load, which reads the CM tables |
| `CREATE TABLE` | The build. SQL Server grants it for the whole database, and the table still goes into the schema the sign-in may alter |
| `ALTER` on `wh` | The build, which creates the tables in the schema and sets their descriptions |
| `REFERENCES` on `wh` | The build's foreign keys from each fact to its dimensions |
| `SELECT`, `INSERT`, and `UPDATE` on `wh` | Both loads. The tables belong to the schema's owner, so the sign-in that built them still needs these |

### Dry Run

Where the kit's sign-in can create tables, show the script first. The dry run shows the statements and leaves the database as it was.

PowerShell:

```powershell
cm warehouse tables apply --dry-run
```

Git Bash:

```bash
cm warehouse tables apply --dry-run
```

The kit shows the script, one batch after another, each ended with `GO`. Where the database has each part of the plan, it shows one comment line that starts `-- The database is ready.`

### Tables Built

PowerShell:

```powershell
cm warehouse tables apply
```

Git Bash:

```bash
cm warehouse tables apply
```

The kit shows `<warehouse-database>: ran` and the count of statements it ran.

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

Run the build under Tables Built to put each right. It drops the replaced indexes first, then adds the columns, indexes, and checks, and sets the descriptions. The tables keep each row they had.

#### Dimensions Before UAF

A warehouse built before the CMDB module moved to the UAF model lacks dimensions the plan adds, such as `dim_system` and `dim_information`, and columns the plan adds to `dim_site`, `dim_site_system`, and `dim_product_version`. It also has each dimension of the model before UAF, such as `dim_product`, which the check lists as a table the plan does not state. Run the build under Tables Built, then load the dimensions. See Warehouse on [Reports](../User-Guide/cm-kit/Reports.md). Those dimensions stay, and the loads leave them as they are. [Warehouse Tables](../Reference/Warehouse-Tables.md) names the dimension that takes each one's place.

## CM Table Changes

Build the warehouse tables again, from Plan under Warehouse Tables, after the CMDB module adds or changes a CM table a dimension reads. See CM Tables on [Upgrades](../Maintenance/Upgrades.md).

## Examples

The warehouse of the workspace of the project `Proto` signs in with a SQL login to `CM_TEST`, which has the schema `wh`. Its settings file has a `warehouse` section, so `cm warehouse settings` showed the file's path and `has a warehouse section already; change its lines in a text editor`, and exited 2.

```text
CM_TEST: 10 dimensions, 14 facts, and the load control table in wh
CM_TEST: ready
-- The database is ready. It has every table, column, key, index, check, and description the plan states.
```

The lines are the plan's, the check's, and the dry run's. `cm warehouse tables script --empty` wrote `output\scripts\CM_TEST-wh.sql` in that workspace with 473 statements, and with `--empty` left out it wrote 0. `cm warehouse tables apply` showed `CM_TEST: ran 0 statements`, and the check showed `CM_TEST: ready` again.

### Certificate

The computer's SQL Server has a certificate for the name `<server>`, signed by an authority made on the development computer, which stands in for the company's. Windows does not keep that authority among its trusted roots, so Server Certificate on [CM Tables](CM-Tables.md), with its name, showed the exception and left the folder as it was. In Git Bash the same step with the name of a root Windows does keep, `Trustwave Global`, showed that root's full name and saved its file.

```text
CN=Trustwave Global Certification Authority, O="Trustwave Holdings, Inc.", L=Chicago, S=Illinois, C=US
```

That file was deleted, and the test authority's own file was saved as `C:\cm\certificates\test-authority.cer`. With the `warehouse` section taken out of the settings file of the project `Proto`, `cm warehouse settings` with Windows sign-in and `--certificate` added the section.

```text
Added to C:\cm\projects\proto-workspace\settings.toml:
[warehouse]
server = "<server>"
authentication = "windows"
cm_database = "CM_TEST"
certificate = "C:/cm/certificates/test-authority.cer"
```

`cm warehouse tables check` showed `CM_TEST: ready`. The same with `--user cmdbkit` in PowerShell showed `CM_TEST: ready` too. With `localhost` on the `server` line, the check exited 2.

```text
Cannot reach CM_TEST on localhost:1433: 'X509' object has no attribute 'get_extension'. Check that C:\cm\certificates\test-authority.cer is the certificate of the authority that signed the server's certificate, and that the server line, localhost, is the name on the server's certificate
```

The settings file was put back as it was.

### Rights On The Warehouse Schema

The schema `wh` of `CM_TEST` belongs to `dbo`. A SQL login made for the run, with a user in `CM_TEST` that held zero rights, was named on the `warehouse` section's `user` line. The warehouse tables were dropped first. The rights were then given one at a time, with the plan, the build, and the loads run after each.

| Rights given so far | What the kit showed |
| --- | --- |
| The user alone, with zero rights | The plan showed `2 dimensions`, then `the CM tables have no system` and a line for each dimension |
| `VIEW DEFINITION` on `cm` | The plan showed `10 dimensions, 14 facts, and the load control table in wh`. The build stopped at its first table with `CREATE TABLE permission denied in database 'CM_TEST'` |
| `CREATE TABLE` | The build stopped with `The specified schema name "wh" either does not exist or you do not have permission to use it` |
| `ALTER` on `wh` | The build made the tables, then stopped at the first foreign key with `The REFERENCES permission was denied on the object 'dim_site'` |
| `REFERENCES` on `wh` | The build showed `CM_TEST: ran 409 statements`, and the check `CM_TEST: ready`. The dimension load stopped with `The SELECT permission was denied on the object 'product_status'`, in schema `cm` |
| `SELECT` on `cm` | Both loads stopped with `The SELECT permission was denied on the object`, then a table of `wh` |
| `SELECT`, `INSERT`, and `UPDATE` on `wh` | Both loads ran, and the second left each row as it was |

The tables the login built belong to `dbo`, the schema's owner. The login and its user were dropped afterward, and the settings file was put back.

## Check

`cm warehouse tables check` shows `<warehouse-database>: ready` and exits 0. A second build under Tables Built shows `<warehouse-database>: ran 0 statements`.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file names no warehouse.server`, or `warehouse.cm_database` or `warehouse.user` | cm-kit's `warehouse` section lacks a line | Add the line. See Warehouse Settings. |
| `has a warehouse section already; change its lines in a text editor` | The section is in the file | Change the lines under `[warehouse]` in a text editor |
| `Cannot reach <warehouse-database> on <sql-server>:<sql-port>: CM_WAREHOUSE_PASSWORD is not set` | The terminal lacks the password of a SQL login | Set it. See Warehouse Settings. |
| `Exception calling "ToBase64String"`, then `Value cannot be null` | The name you gave differs from the name of each root authority Windows keeps | Ask the DBA group for the authority's name again |
| `No certificate file:` and a path | The `certificate` line names a file that is not there | Save the certificate. See Server Certificate. Then check the line names that file |
| `certificate verify failed`, then `Check that` the file `is the certificate of the authority` | The file is not the certificate of the authority that signed the server's certificate, or the `server` line is not the name on the server's certificate | Ask the DBA group for the authority's name and the server's full name. Save the certificate again, and write the full name on the `server` line |
| The plan reports `the CM tables have no` and a CM table for each dimension | The sign-in lacks `VIEW DEFINITION` on the schema `cm`, so the CM tables are hidden from it | Have the DBA group give the rights. See Rights On Another Owner's Schema |
| `permission denied`, or `The`, a right, and `permission was denied on the object`, from the build or a load | The sign-in lacks a right on a schema another sign-in owns | Have the DBA group give the rights. See Rights On Another Owner's Schema |
| A line naming a CM table, then `the plan is not ready, run cm warehouse tables plan` | The CM database lacks a CM table a dimension reads | Build the CM tables, then plan again |
| `wh.<table>.<column> is` a type, `and the plan states` another | A column has another type than the plan | Change the column, then check again |
| `the settings file is as it was`, after a message about a line | A value given to `cm warehouse settings` is refused, such as a SQL login given with `--user` left out | Run the command again with the value the message asks for |
| `wh.<table> is not a table the plan states` | The schema `wh` has a table the kit does not write, such as a dimension from before the CMDB module's UAF model | For a dimension from before the UAF model, point each dashboard that reads it at the dimension that takes its place, then drop it. For another table, move it to another schema, or name another schema in the settings file's `schema` line |
