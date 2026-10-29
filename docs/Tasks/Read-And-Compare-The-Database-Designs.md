# Read And Compare The Database Designs

Read the design of a database at a release, from SQL Server's own list of the database's objects, and compare the design database with the delivered database. The design database is the one the DBA group changes and builds the Database Design Description from. The delivered database is the one built from the scripts the release ships. The configuration management lead does this at each release, where the team keeps a design database, once the DBA group says the delivered database is at the tag, and before the next release's changes reach the design database. [Audit The Database Design Of A Release](Audit-The-Database-Design-Of-A-Release.md) credits each change the readings show to its Feature, and [Release](../Overviews/Release.md) describes the module.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. These commands need no token.
- The release's tag in the store. [Load And Audit A Release](Load-And-Audit-A-Release.md) shows the tag load. That load needs a token.
- A `designs` section in the settings file for the database. The section names the SQL Server and the two databases, and says how the kit signs in. The DBA group gives you the server's name, its port, and the two databases' names, and you and the group agree the login's name, as [Role Guide](../Overviews/Role-Guide.md) says under DBA Group. [Settings File](../Reference/Settings-File.md) gives the section under Designs Section.
- A sign-in that can open both databases and see their objects. The DBA group gives the login the `VIEW DEFINITION` permission on each database, as [Give The Lead Access To The Database Designs](Give-The-Lead-Access-To-The-Database-Designs.md) gives it.
- The DBA group's word that the delivered database is at the release's tag. The group applies the release's scripts to it at the tag and tells you, as [Apply The Scripts Of A Release](Apply-The-Scripts-Of-A-Release.md) shows. A reading taken before that lacks the release's changes, and the audit then reads each of them `not shown`.

## Steps

1. Set the password, where the section's `authentication` is `sql`. Skip this step for `windows`. The kit reads the password from the variable `CM_DESIGN_PASSWORD`. Where the section has a `password_variable` line, the kit reads the variable that line names instead, so put that name in place of `CM_DESIGN_PASSWORD` in the command. `<sql-password>` is the password of the login the section's `user` names.

   PowerShell:

   ```powershell
   $env:CM_DESIGN_PASSWORD = "<sql-password>"
   ```

   Bash:

   ```bash
   export CM_DESIGN_PASSWORD='<sql-password>'
   ```

   The command prints no line. The variable lasts as long as the terminal window.

2. Read the design database as a dry run. `<tag>` is the release's tag, and `<database>` is the name after `designs.` in the settings file's section.

   PowerShell:

   ```powershell
   cm release design <tag> --database <database> --side designed --dry-run
   ```

   Bash:

   ```bash
   cm release design <tag> --database <database> --side designed --dry-run
   ```

   The first line reads `Read <database> designed at <tag>:`, then the count of each kind of object, as in `12 table, 140 column, 30 key, 4 function, 25 stored procedure`. The last line reads `Dry run: nothing written`.

3. Read the design database and keep the reading.

   PowerShell:

   ```powershell
   cm release design <tag> --database <database> --side designed
   ```

   Bash:

   ```bash
   cm release design <tag> --database <database> --side designed
   ```

   The kit prints the counts, then `Kept`. Where the store has a reading of that database, side, and tag, the last line reads `Replaced the earlier reading` in place of `Kept`.

4. Read the delivered database.

   PowerShell:

   ```powershell
   cm release design <tag> --database <database> --side delivered
   ```

   Bash:

   ```bash
   cm release design <tag> --database <database> --side delivered
   ```

   The kit prints the counts, then `Kept`.

5. Compare the two readings.

   PowerShell:

   ```powershell
   cm release design-check <tag> --database <database>
   ```

   Bash:

   ```bash
   cm release design-check <tag> --database <database>
   ```

   Where the two databases have the same design, the kit prints `<database> at <tag>: the design and delivered databases are the same`. Otherwise it prints the count of differences, then one row for each difference. The last line reads `Evidence:` and the path of the evidence file under `output/evidence`.

## Check

`cm release design-check` exits 0 when the two databases have the same design, and 1 when they differ. Both commands exit 2 for each message under Failures. Once both readings print `Kept`, tell the DBA group that the readings at the tag are kept, so the group applies the next scripts.

| Column | Meaning |
| --- | --- |
| `Object type` | `table`, `column`, `key`, `function`, or `stored procedure` |
| `Table` | The table a column or a key is in |
| `Object` | The object's name. A name outside the `dbo` schema starts with its schema |
| `Designed` | A column's type in the design database, `present` for another kind of object, or empty where the design database lacks it |
| `Delivered` | The same for the delivered database |

A column whose type differs between the databases fills both columns. A difference means the Database Design Description describes another database than the one that ships. Each difference is a finding of the release, with an id that has `/check/`. `cm governance findings <tag>` lists it. It stops the release until the next comparison does not find it, or the chief engineer accepts it. [Run The Baseline Audit](Run-The-Baseline-Audit.md) gives the steps. Send the DBA group the evidence file under `output/evidence`, or the table's rows, have the group correct the design database or the scripts, read the side that changed again, and compare again.

The comparison reads each object's kind, table, and name, and a column's type with its length, precision, and scale. A column whose collation changed and whose type did not reads the same. A stored procedure or function reads the same where only its body changed.

## Untested

Your design and delivered databases have not been read. To prove the steps, read both at a release on your server, compare them, and check one difference against the databases by hand.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file names no designs.<database>` | The settings file has no section for that name | Add the section, or give the name the section has |
| `Settings file names no designs.<database>.server`, or `designed`, `delivered`, or `user` | The section lacks a line it needs | Add the line |
| `Tag <tag> is not in the store; run cm record load tags` | The tag load has not read the release's tag | Run the tag load |
| `Cannot reach <design-database> on <design-server>:<sql-port>: CM_DESIGN_PASSWORD is not set`, or the same with `<delivered-database>`, or with the variable the section's `password_variable` line names | The terminal has no password for a SQL login | Set the password, as the first step shows |
| `Cannot reach <design-database> on <design-server>:<sql-port>: no answer within 15 seconds` | The server is down or blocked, or listens on another port | Check the server's name and its port in the section |
| `Cannot reach <design-database> on <design-server>:<sql-port>:`, then the server's reason, such as `Login failed` | The database is absent, or the login cannot open it | Check the database's name in the section, and have the DBA group give the login access |
| `The design of <design-database> on <design-server> has no table` | The login sees none of the database's objects, since SQL Server shows a login only the objects it has a permission on, or the database has no table | Have the DBA group give the login `VIEW DEFINITION` on the database, as [Give The Lead Access To The Database Designs](Give-The-Lead-Access-To-The-Database-Designs.md) gives it, then read it again |
| `No designed reading of <database> at <tag>`, or `No delivered reading` | The comparison needs both readings of the tag | Read the side the message names |
