# Build The Warehouse Tables

Create the warehouse's tables in SQL Server, or write the script that creates them, to run by hand. The database designer or the configuration management lead does this once, and again after CMDB-kit adds or changes a CM table a dimension reads. The kit plans the tables from the CM tables' columns, so build the CM tables first. [Warehouse Tables](../Reference/Warehouse-Tables.md) lists the tables, and [Load The Warehouse](Load-The-Warehouse.md) fills them.

## Prerequisites

- The kit installed, and a terminal in the workspace folder with the kit's environment active. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) covers both, and says under Later Terminals what a terminal you open later needs. These commands need no token.
- The CM database, with the CM tables that CMDB-kit builds. CMDB-kit's `cmdb records load` fills them from its data files. Once CMDB-kit's cutover is recorded, which makes the CM database the master record, its `cmdb sets amend` writes them from a working set instead. CMDB-kit's manual covers both.
- The values for the settings file's `warehouse` section, which the database designer gives you. They are the SQL Server's name, the CM database's name, and how the kit signs in. The section can also name a database and a schema of the warehouse's own. [Settings File](../Reference/Settings-File.md) lists its lines and their defaults.
- A sign-in to SQL Server. With `authentication = "windows"`, it is the Windows account you run the kit as. With `sql`, it is a SQL login, which reads a password from an environment variable.
- The rights to create the tables, granted to that sign-in in the warehouse's database. They are the rights to create a schema and tables, and to alter the warehouse's schema, which setting a description needs. Without them, write the script, and run it in SQL Server Management Studio as a sign-in that has them.

## Steps

1. Add the `warehouse` section to `settings.toml`. Go to the workspace folder and run the command with your values.

   PowerShell:

   ```powershell
   cm warehouse settings --server <sql-server> --cm-database <cm-database> --user <sql-user> --password-variable <password-variable>
   ```

   Bash:

   ```bash
   cm warehouse settings --server <sql-server> --cm-database <cm-database> --user <sql-user> --password-variable <password-variable>
   ```

   | Placeholder | Value to type |
   | --- | --- |
   | `<sql-server>` | The SQL Server's name |
   | `<cm-database>` | The CM database's name |
   | `<sql-user>` | The SQL login the kit signs in as |
   | `<password-variable>` | The environment variable you keep the login's password in. Leave `--password-variable` out to use `CM_WAREHOUSE_PASSWORD` |

   The kit prints `Added to`, the path of the settings file, and the section it added. Add `--port` where the server listens on a port other than 1433, `--database` for a warehouse in a database of its own, and `--authentication windows` in place of `--user` for a Windows sign-in. Where the file has a `warehouse` section already, the kit leaves the file as it was and says so. Then change the lines under `[warehouse]` in a text editor, since TOML refuses a file that names a section twice. [Settings File](../Reference/Settings-File.md) gives each line. Add `rebuildable = true` in a text editor only where the warehouse is to be dropped and built again, as [Rebuild The Warehouse](Rebuild-The-Warehouse.md) says under Prerequisites.

2. Set the password, where the settings file's `authentication` is `sql`. Skip this step for `windows`. The kit reads the password from the variable `CM_WAREHOUSE_PASSWORD`. Where the settings file has a `password_variable` line, the kit reads the variable that line names instead, so put that name in place of `CM_WAREHOUSE_PASSWORD` in the command. `<sql-password>` is the password of the account the settings file's `user` names.

   PowerShell:

   ```powershell
   $env:CM_WAREHOUSE_PASSWORD = "<sql-password>"
   ```

   Bash:

   ```bash
   export CM_WAREHOUSE_PASSWORD='<sql-password>'
   ```

   The command prints no line. The variable lasts as long as the terminal window. With a `password_variable` line naming `<password-variable>`, the commands are these.

   PowerShell:

   ```powershell
   Set-Item "env:<password-variable>" "<sql-password>"
   ```

   Bash:

   ```bash
   export <password-variable>='<sql-password>'
   ```

3. Plan the tables. The kit reads the columns of the CM tables from the CM database, and leaves both databases as they were.

   PowerShell:

   ```powershell
   cm warehouse tables plan
   ```

   Bash:

   ```bash
   cm warehouse tables plan
   ```

   The kit prints a line such as `<warehouse-database>: 10 dimensions, 3 facts, and the load control table in wh`, where `<warehouse-database>` is the warehouse's database, and exits 0. Where the CM database lacks a CM table that a dimension reads, it prints a line for each such table and exits 1. The plan is then not ready. The script still writes the tables the plan has. The create step and the loads refuse to run until the CM table is there.

4. Write the script, where you create the tables by hand. `--empty` writes the whole plan and reads no warehouse database, for a database that has none of the tables. Leave `--empty` out for a database that has part of them, and the script has only what the database lacks. Either way the script starts with a batch that sets the session options, then `CREATE SCHEMA` where the database lacks the schema, then the tables.

   PowerShell:

   ```powershell
   cm warehouse tables script --empty
   ```

   Bash:

   ```bash
   cm warehouse tables script --empty
   ```

   The kit prints `Wrote` and the path of the script, `output/scripts/<warehouse-database>-wh.sql` under the workspace folder, with the count of its statements. Run the file in SQL Server Management Studio as a sign-in with the rights, and go on to the check.

5. See what the kit would create, where you create the tables yourself. The dry run prints the script and runs no statement.

   PowerShell:

   ```powershell
   cm warehouse tables apply --dry-run
   ```

   Bash:

   ```bash
   cm warehouse tables apply --dry-run
   ```

   The kit prints the script, one batch of statements after another, each ended with `GO`. The batches come in the order the step that writes the script gives, and the create step counts the first batch, which sets the session options, as no statement. Where the database has every table, column, key, index, check, and description the plan states, the kit prints one comment line, which starts `-- The database is ready.`, and no script. The warehouse database is left as it was.

6. Create the tables. The kit creates the schema and the tables that the database lacks, each table with its checks, and the columns, keys, indexes, and checks that a table it has lacks. It sets each description.

   PowerShell:

   ```powershell
   cm warehouse tables apply
   ```

   Bash:

   ```bash
   cm warehouse tables apply
   ```

   The kit prints `<warehouse-database>: ran` and the count of statements it ran.

## Check

Compare the warehouse database with the plan.

PowerShell:

```powershell
cm warehouse tables check
```

Bash:

```bash
cm warehouse tables check
```

The kit prints `<warehouse-database>: ready` and exits 0. Run the create step again, and it prints `ran 0 statements`. A check constraint dropped from a table is listed under `lacks:`, and the create step adds it again.

Where the database differs, the kit prints `<warehouse-database>:` and a line for each difference. A line that starts `replaces:` gives the `DROP INDEX` of an index the plan has replaced with another, such as a fact's identity index from before the `network` column, and the kit exits 1. A line that starts `lacks:` gives the first line of a statement the database lacks, and the kit exits 1. A line that starts `describes otherwise:` gives a description the create step sets. The create step drops the replaced indexes first, then adds the columns and indexes, and sets the descriptions. It deletes no row.

A warehouse built before CMDB-kit moved to the UAF model lacks dimensions the plan adds, such as `dim_system` and `dim_information`, and the columns the plan adds to `dim_site`, `dim_site_system`, and `dim_product_version`. It also has each earlier dimension, such as `dim_product`, which the check lists as a table the plan does not state. Run the create step, then load the dimensions as [Load The Warehouse](Load-The-Warehouse.md) gives. The earlier dimensions stay, and no load writes to them again. [Warehouse Tables](../Reference/Warehouse-Tables.md) names the dimension each one gives way to.

## Untested

- The rights a sign-in needs, where another sign-in made the schema. A sign-in with the rights to create a schema and tables alone built the tables and ran both loads, since it made the schema and so owns it. To prove the rights this page lists for a schema another sign-in owns, grant those rights on it one by one and build the tables as that sign-in.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file names no warehouse.server`, or `warehouse.cm_database` or `warehouse.user` | The settings file's `warehouse` section lacks a line the commands need | Add the line, as the step that adds the section shows |
| `has a warehouse section already; change its lines in a text editor` | `cm warehouse settings` found the section in the file | Change the lines under `[warehouse]` in a text editor |
| `the settings file is as it was`, after a message about a line | A value given to `cm warehouse settings` is refused, such as a `sql` sign-in with no `--user` | Run the command again with the value the message asks for |
| `Cannot reach <warehouse-database> on <sql-server>:<sql-port>: CM_WAREHOUSE_PASSWORD is not set`, or the same with `<cm-database>` | The terminal has no password for a SQL login | Set the password, as the step that sets it shows |
| `Cannot reach <warehouse-database> on <sql-server>:<sql-port>:`, or the same with `<cm-database>`, then the server's reason, other than the line above | The server is down or blocked, the database is absent, or the server refused the sign-in | Check the server's name and port in the settings file. Create the database, and give your sign-in a login on the server |
| A line naming a CM table, then `the plan is not ready, run cm warehouse tables plan` | The CM database lacks a CM table that a dimension reads | Have CMDB-kit build its tables, then plan again |
| The first line of a statement, then the server's reason | The server refused a statement, such as for lack of a right | Write the script, and run it as a sign-in with the right |
| `wh.<table>.<column> is` a type, `and the plan states` another | A column of the warehouse has another type than the plan, or allows an empty value where the plan does not | Change the column, then check again |
| `wh.<table> is not a table the plan states` | The warehouse's schema has a table the kit does not write, such as a dimension from before CMDB-kit's UAF model | For an earlier dimension, point each dashboard that reads it at the dimension that takes its place, then drop it. For another table, move it to another schema, or name another schema in the settings file's `schema` line |
