# Apply The Scripts Of A Release

Apply the database scripts a release brings to the delivered database, at the release's tag, so the configuration management lead's reading of that database at the tag shows the release's design. A member of the DBA group does this when a release is tagged, before the lead reads the databases at the tag, and tells the lead when it is done. The design database took each script when its pull request completed, as [Make A Database Change](Make-A-Database-Change.md) shows. [Read And Compare The Database Designs](Read-And-Compare-The-Database-Designs.md) gives the lead's readings, and [Audit The Database Design Of A Release](Audit-The-Database-Design-Of-A-Release.md) the audit that credits each change to its Feature.

## Prerequisites

- The release's tag, `<tag>`, which the configuration management lead gives you when the release is tagged, and the tag of the release before, `<earlier-tag>`, whose scripts the delivered database has. [Tag A Release](Tag-A-Release.md) says who tags a release.
- A clone of the repository, and Git on your computer, with a credential for the fetch, as [Server Connection Faults](../Reference/Server-Connection-Faults.md) gives under Token For Git.
- The database's folder in the repository, `<scripts-folder>`, as [Make A Database Change](Make-A-Database-Change.md) gives under Prerequisites.
- The delivered database, `<delivered-database>`, on the SQL Server `<design-server>` at the port `<sql-port>`, which the group named for the lead's settings file as [Role Guide](../Overviews/Role-Guide.md) gives under DBA Group. A login that can change the database's objects, `<sql-user>`, and `sqlcmd` on your computer, which the SQL Server command line tools install.
- A delivered database that has the scripts of the release before and no later script. The database takes a release's scripts at the tag and no other, so the lead's reading at each tag shows one release's changes. Where the database has this release's scripts already and the lead has no reading at the release before, Return To An Earlier Release below takes the database back before the lead reads it.

## Steps

### Fetch The Tag

Fetch the tag from the server. The first line turns the token in `CM_TOKEN` into the header Git sends, as [Server Connection Faults](../Reference/Server-Connection-Faults.md) shows under Token For Git. Where your token is in a variable of another name, write that name in place of `CM_TOKEN`. Where Git signs in with your Windows account, leave out the first line and the `-c` option.

PowerShell:

```powershell
$pair = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":$env:<token-variable>"))
git -c http.extraHeader="Authorization: Basic $pair" fetch origin --tags
```

Bash:

```bash
pair=$(printf ':%s' "$<token-variable>" | base64 -w0)
git -c http.extraHeader="Authorization: Basic $pair" fetch origin --tags
```

Git prints `* [new tag]` with the tag's name, or no line where the clone had the tag.

### List The Release Scripts

List the scripts the release brings, which are the files under the database's folder that the release added or changed since the release before.

PowerShell:

```powershell
git diff --name-only <earlier-tag> <tag> -- <scripts-folder>
```

Bash:

```bash
git diff --name-only <earlier-tag> <tag> -- <scripts-folder>
```

Git prints one path a line, from the top of the repository, in name order. A release that brought no script prints no line, and the database is at the tag as it is; go on to Tell The Lead.

### List The Scripts At The Tag

Where the delivered database has no release's scripts yet, list the tag's files in place of the release's, and apply those. Otherwise skip this step.

PowerShell:

```powershell
git ls-tree -r --name-only <tag> -- <scripts-folder>
```

Bash:

```bash
git ls-tree -r --name-only <tag> -- <scripts-folder>
```

Git prints one path a line, in name order.

### Set The Password

Set the login's password in the variable `SQLCMDPASSWORD`, which `sqlcmd` reads, so the password stays out of the command. `<sql-password>` is the password of the login. Where you sign in with your Windows account, skip this step and write `-E` in place of `-U <sql-user>` under Apply The Scripts.

PowerShell:

```powershell
$env:SQLCMDPASSWORD = "<sql-password>"
```

Bash:

```bash
export SQLCMDPASSWORD='<sql-password>'
```

The command prints no line. The variable lasts as long as the terminal window.

### Apply The Scripts

Apply each script the list printed, in name order, from its text at the tag. `<script>` is a path from the list. Name order is the order the scripts run in, since [Make A Database Change](Make-A-Database-Change.md) numbers each file for it.

PowerShell:

```powershell
git show <tag>:<script> | sqlcmd -S <design-server>,<sql-port> -U <sql-user> -d <delivered-database>
```

Bash:

```bash
git show <tag>:<script> | sqlcmd -S <design-server>,<sql-port> -U <sql-user> -d <delivered-database>
```

`sqlcmd` prints no line for a statement that succeeds. A line that starts `Msg` is the server's refusal of a statement, and Failures lists the ones to expect.

### Read The Objects

Read the object each script makes, in the delivered database, with the tool you run SQL in. For a script that adds the column `Region` to `dbo.Orders`, the query is this one.

```sql
SELECT name FROM sys.columns WHERE object_id = OBJECT_ID('dbo.Orders') AND name = 'Region';
```

The query prints `Region`.

### Record The Applications

Record each application on the script's Feature, which is the Feature the script's pull request links. Write a comment on the Feature that names the database and the script, and says at which tag you applied the script and when. The lead reads the comment where the audit says a request is `not shown`, and the group reads it before applying a script to a database again.

### Tell The Lead

Tell the configuration management lead that the delivered database is at the tag. The lead reads both databases at the tag, as [Read And Compare The Database Designs](Read-And-Compare-The-Database-Designs.md) gives it, and tells you when the readings are kept. Apply no script to either database before that word, since a reading taken after a later script credits the next release's change to this one.

## Check

The lead's reading of the delivered database at the tag prints the counts with the release's objects among them. The lead's comparison prints `<database> at <tag>: the design and delivered databases are the same`, and from the second release the lead reads, the audit lists each change of the release with its Feature's id under `Requested by`. Each script's Feature has the comment that says the script was applied at the tag.

## Return To An Earlier Release

The lead's audit of a release compares the delivered database's readings at the release and at the release before, as [Audit The Database Design Of A Release](Audit-The-Database-Design-Of-A-Release.md) gives under Prerequisites. Where the database has this release's scripts and the lead has no reading at the release before, take the database back to the release before in these steps, so the lead reads it there, and then apply the scripts again. Apply no other script to either database until the lead says the readings are kept. One case has no return. Where the release before leaves no table in the delivered database, the kit cannot read it, so leave the database as it is and tell the lead; the audit then begins at the next release.

### Read The Release Scripts

List the scripts the release brings, as List The Release Scripts shows, and read each one's text at the tag with `git show <tag>:<script>`, to see the objects it makes.

### Drop The Objects

Drop the objects those scripts made, in reverse name order, with the tool you run SQL in, so the database is as the scripts of the release before leave it. For a script that made the table `dbo.Orders`, the statement is this one.

```sql
DROP TABLE dbo.Orders;
```

The tool prints no line for a statement that succeeds. For a column, a key, a function, or a procedure the script added, drop that object alone.

### Tell The Lead About The Earlier Release

Tell the configuration management lead that the delivered database is at the tag of the release before. The lead reads it there, as [Read And Compare The Database Designs](Read-And-Compare-The-Database-Designs.md) gives it, and tells you when the reading is kept.

### Apply The Scripts Again

Apply the release's scripts again, from Fetch The Tag to Tell The Lead, and write the comment on each script's Feature for this application as well. The lead reads the database at the tag and audits the release, and the audit credits each change to its Feature.

## Untested

The pipe from `git show` into `sqlcmd` is untested. To prove it, apply one release's script that way to the delivered database on your server, and read the object it makes. The return to an earlier release is untested too. To prove it, drop one release's objects from the delivered database on your server, have the lead read it at the release before, apply the scripts again, and have the lead read and audit.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `fatal: bad revision '<tag>'`, or `fatal: Not a valid object name <tag>` | The clone lacks the tag | Fetch the tags, as Fetch The Tag shows, and check the tag's name with the lead |
| `fatal: path '<script>' does not exist in '<tag>'` | The path is not a file at the tag | Type the path as the list printed it |
| `Msg 2714`, then `There is already an object named` and the object's name | The script was applied to the database before | Read the Feature's comments for the earlier application, and leave the script out |
| `Msg 208`, then `Invalid object name` and the object's name | The script changes a table that a script later in name order makes | Apply the script that makes the table, then this one, and have the files renamed through a pull request so that name order is the order they run in |
| `Login failed for user`, then the login's name | The password is wrong, or `SQLCMDPASSWORD` is not set | Set the variable, as Set The Password shows |
| The lead's audit reads a request of the release `not shown` | A script of the release was not applied before the lead read the database | Apply it, write the comment, and ask the lead to read the delivered database at the tag again |
