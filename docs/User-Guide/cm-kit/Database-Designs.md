# Database Designs

This chapter keeps a release's database design on record. A member of the DBA group applies the scripts a release brings to the delivered database, at the release's tag. The configuration management lead then reads the design database and the delivered database, compares them, and audits the design's changes, so each change is credited to its Feature. Database Change on [Development](Development.md) covers a script and its pull request.

## Before You Begin

- A terminal in the workspace folder, with the kits' environments on. See New Terminal on [Workspaces](../../Installation/Workspaces.md).

## Release Scripts

Apply the database scripts a release brings to the delivered database, at the release's tag, so the configuration management lead's reading of that database at the tag shows the release's design. A member of the DBA group does this when a release is tagged, before the lead reads the databases at the tag, and tells the lead when it is done. The design database took each script when its pull request completed. See Database Change on [Development](Development.md). Design Comparison gives the lead's readings, and Design Audit the audit that credits each change to its Feature.

This section needs the following.

- The release's tag, `<tag>`, which the configuration management lead gives you when the release is tagged, and the tag of the release before, `<earlier-tag>`, whose scripts the delivered database has. Release Tag on [Releases](Releases.md) says who tags a release.
- A clone of the repository, and Git on your computer, with a credential for the fetch. See Token For Git on [Server Connection](../../Troubleshooting/Server-Connection.md).
- The database's folder in the repository, `<scripts-folder>`. See Database Change on [Development](Development.md).
- The delivered database, `<delivered-database>`, on the SQL Server `<design-server>` at the port `<sql-port>`, which the group named for the lead's settings file. See DBA Group on [Roles](../../Introduction/Roles.md). A login that can change the database's objects, `<sql-user>`, and `sqlcmd` on your computer, which the SQL Server command line tools install.
- A delivered database that has the scripts of the release before and no later script. The database takes a release's scripts at the tag and no other, so the lead's reading at each tag shows one release's changes. Where the database has this release's scripts already and the lead has no reading at the release before, Return To An Earlier Release below takes the database back before the lead reads it.

### Tag

Fetch the tag from the server. The first line turns your token into the header Git sends. See Token For Git on [Server Connection](../../Troubleshooting/Server-Connection.md). `<token-variable>` is the name of the variable your token is in, such as `CM_TOKEN`. Where Git signs in with your Windows account, leave out the first line and the `-c` option.

PowerShell:

```powershell
$pair = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":$env:<token-variable>"))
git -c http.extraHeader="Authorization: Basic $pair" fetch origin --tags
```

Git Bash:

```bash
pair=$(printf ':%s' "$<token-variable>" | base64 -w0)
git -c http.extraHeader="Authorization: Basic $pair" fetch origin --tags
```

Git shows `* [new tag]` with the tag's name, or no line where the clone had the tag.

### Scripts Of The Release

List the scripts the release brings, which are the files under the database's folder that the release added or changed since the release before.

PowerShell:

```powershell
git diff --name-only <earlier-tag> <tag> -- <scripts-folder>
```

Git Bash:

```bash
git diff --name-only <earlier-tag> <tag> -- <scripts-folder>
```

Git shows one path a line, from the top of the repository, in name order. A release that brought no script shows no line, and the database is at the tag as it is. Go on to the notice to the lead, at the end of this section.

### Scripts At The Tag

Where the delivered database has no release's scripts yet, list the tag's files in place of the release's, and apply those. Otherwise skip this step.

PowerShell:

```powershell
git ls-tree -r --name-only <tag> -- <scripts-folder>
```

Git Bash:

```bash
git ls-tree -r --name-only <tag> -- <scripts-folder>
```

Git shows one path a line, in name order.

### Password

Set the login's password in the variable `SQLCMDPASSWORD`, which `sqlcmd` reads, so the password stays out of the command. `<sql-password>` is the password of the login. Where you sign in with your Windows account, skip this step and write `-E` in place of `-U <sql-user>` under Release Scripts.

PowerShell:

```powershell
$env:SQLCMDPASSWORD = "<sql-password>"
```

Git Bash:

```bash
export SQLCMDPASSWORD='<sql-password>'
```

The command shows no line. The variable lasts as long as the terminal window.

### Scripts Applied

Apply each script the list showed, in name order, from its text at the tag. `<script>` is a path from the list. Name order is the order the scripts run in, since Database Change on [Development](Development.md) numbers each file for it.

PowerShell:

```powershell
git show <tag>:<script> | sqlcmd -S <design-server>,<sql-port> -U <sql-user> -d <delivered-database>
```

Git Bash:

```bash
git show <tag>:<script> | sqlcmd -S <design-server>,<sql-port> -U <sql-user> -d <delivered-database>
```

`sqlcmd` shows no line for a statement that succeeds. A line that starts `Msg` is the server's refusal of a statement, and Troubleshooting lists the ones to expect.

### Objects Read Back

Read the object each script makes, in the delivered database, with the tool you run SQL in. For a script that adds the column `Region` to `dbo.Orders`, the query is this one.

```sql
SELECT name FROM sys.columns WHERE object_id = OBJECT_ID('dbo.Orders') AND name = 'Region';
```

The query shows `Region`.

### Comment On Each Feature

Record each application on the script's Feature, which is the Feature the script's pull request links. Write a comment on the Feature that names the database and the script, and says at which tag you applied the script and when. The lead reads the comment where the audit says a request is `not shown`, and the group reads it before applying a script to a database again.

### Notice To The Lead

Tell the configuration management lead that the delivered database is at the tag. The lead reads both databases at the tag, and tells you when the readings are kept. See Design Comparison. Apply no script to either database before that word, since a reading taken after a later script credits the next release's change to this one.

### Return To An Earlier Release

The lead's audit of a release compares the delivered database's readings at the release and at the release before. See Design Audit. Where the database has this release's scripts and the lead has no reading at the release before, take the database back to the release before in these steps, so the lead reads it there, and then apply the scripts again. Apply no other script to either database until the lead says the readings are kept. One case has no return. Where the release before leaves no table in the delivered database, the kit cannot read it, so leave the database as it is and tell the lead. The audit then begins at the next release.

#### Scripts Of The Later Release

List the scripts the release brings, and read each one's text at the tag with `git show <tag>:<script>`, to see the objects it makes.

#### Dropped Objects

Drop the objects those scripts made, in reverse name order, with the tool you run SQL in, so the database is as the scripts of the release before leave it. For a script that made the table `dbo.Orders`, the statement is this one.

```sql
DROP TABLE dbo.Orders;
```

The tool shows no line for a statement that succeeds. For a column, a key, a function, or a procedure the script added, drop that object alone.

#### Notice To The Lead

Tell the configuration management lead that the delivered database is at the tag of the release before. The lead reads it there, and tells you when the reading is kept. See Design Comparison.

#### Scripts Applied Again

Apply the release's scripts again, from the start of Release Scripts, and write the comment on each script's Feature for this application as well. The lead reads the database at the tag and audits the release, and the audit credits each change to its Feature.

### Result

The lead's reading of the delivered database at the tag shows the counts with the release's objects among them. The lead's comparison shows `<database> at <tag>: the design and delivered databases are the same`, and from the second release the lead reads, the audit lists each change of the release with its Feature's id under `Requested by`. Each script's Feature has the comment that says the script was applied at the tag.

## Design Comparison

Read the design of a database at a release, from SQL Server's own list of the database's objects, and compare the design database with the delivered database. The design database is the one the DBA group changes and builds the Database Design Description from. The delivered database is the one built from the scripts the release ships. The configuration management lead does this at each release, where the team keeps a design database, once the DBA group says the delivered database is at the tag, and before the next release's changes reach the design database. Design Audit credits each change the readings show to its Feature, and Release Kinds on [Releases](Releases.md) describes the module.

This section needs the following.

- The release's tag in the store. Release Audit on [Releases](Releases.md) shows the tag load. That load needs a token.
- A `designs` section in the settings file for the database. The section names the SQL Server and the two databases, and says how the kit signs in. The DBA group gives you the server's name, its port, and the two databases' names, and you and the group agree the login's name. See DBA Group on [Roles](../../Introduction/Roles.md). [Settings File](../../Reference/Settings-File.md) gives the section under Designs Section.
- A sign-in that can open both databases and see their objects. The DBA group gives the login the `VIEW DEFINITION` permission on each database. See Design Databases on [CM Tables](../../Configuration/CM-Tables.md).
- The DBA group's word that the delivered database is at the release's tag. The group applies the release's scripts to it at the tag and tells you. See Release Scripts. A reading taken before that lacks the release's changes, and the audit then reads each of them `not shown`.

### Password

Set the password, where the section's `authentication` is `sql`. Skip this step for `windows`. The kit reads the password from the variable `CM_DESIGN_PASSWORD`. Where the section has a `password_variable` line, the kit reads the variable that line names instead, so put that name in place of `CM_DESIGN_PASSWORD` in the command. `<sql-password>` is the password of the login the section's `user` names.

PowerShell:

```powershell
$env:CM_DESIGN_PASSWORD = "<sql-password>"
```

Git Bash:

```bash
export CM_DESIGN_PASSWORD='<sql-password>'
```

The command shows no line. The variable lasts as long as the terminal window.

### Dry Run

Read the design database as a dry run. `<tag>` is the release's tag, and `<database>` is the name after `designs.` in the settings file's section.

PowerShell:

```powershell
cm release design <tag> --database <database> --side designed --dry-run
```

Git Bash:

```bash
cm release design <tag> --database <database> --side designed --dry-run
```

The first line reads `Read <database> designed at <tag>:`, then the count of each kind of object, as in `12 table, 140 column, 30 key, 4 function, 25 stored procedure`. The last line reads `Dry run: nothing written`.

### Design Database

Read the design database and keep the reading.

PowerShell:

```powershell
cm release design <tag> --database <database> --side designed
```

Git Bash:

```bash
cm release design <tag> --database <database> --side designed
```

The kit shows the counts, then `Kept`. Where the store has a reading of that database, side, and tag, the last line reads `Replaced the earlier reading` in place of `Kept`.

### Delivered Database

Read the delivered database.

PowerShell:

```powershell
cm release design <tag> --database <database> --side delivered
```

Git Bash:

```bash
cm release design <tag> --database <database> --side delivered
```

The kit shows the counts, then `Kept`.

### Comparison

Compare the two readings.

PowerShell:

```powershell
cm release design-check <tag> --database <database>
```

Git Bash:

```bash
cm release design-check <tag> --database <database>
```

Where the two databases have the same design, the kit shows `<database> at <tag>: the design and delivered databases are the same`. Otherwise it shows the count of differences, then one row for each difference. The last line reads `Evidence:` and the path of the evidence file under `output/evidence`.

`cm release design-check` exits 0 when the two databases have the same design, and 1 when they differ. Both commands exit 2 for each message under Troubleshooting.

| Column | Meaning |
| --- | --- |
| `Object type` | `table`, `column`, `key`, `function`, or `stored procedure` |
| `Table` | The table a column or a key is in |
| `Object` | The object's name. A table, a function, or a stored procedure outside the `dbo` schema starts with its schema. A column or a key has its schema on the `Table` cell |
| `Designed` | A column's type in the design database, `present` for another kind of object, or empty where the design database lacks it |
| `Delivered` | The same for the delivered database |

A column whose type differs between the databases fills both columns. A difference means the Database Design Description describes another database than the one that ships. Each difference is a finding of the release, with an id that has `/check/`. `cm governance findings <tag>` lists it. It stops the release until the next comparison does not find it, or the chief engineer accepts it. Baseline Audit on [Releases](Releases.md) gives the steps. Send the DBA group the evidence file under `output/evidence`, or the table's rows, have the group correct the design database or the scripts, read the side that changed again, and compare again.

The comparison reads each object's kind, table, and name, and a column's type with its length, precision, and scale. A column whose collation changed and whose type did not reads the same. A stored procedure or function reads the same where only its body changed.

### Notice To The DBA Group

Once both readings show `Kept`, tell the DBA group that the readings at the tag are kept, so the group applies the next scripts.

## Design Audit

Compare the delivered database's design at a release with its design at the release before, and name for each difference the change whose database script asked for it. A difference no script asked for means the delivered database was changed outside a reviewed change. The configuration management lead does this at each release, where the team keeps a design database, after reading the delivered database at both releases. [Roles](../../Introduction/Roles.md) says under DBA Group who makes the databases, and a team with none skips this chapter and the design rows of Release Readiness on Decisions on [Governance](Governance.md). Design Comparison gives the readings, and Release Kinds on [Releases](Releases.md) describes the module.

This section needs the following.

- The release's tag and the tag of the release before in the store, with the code load run. Release Audit on [Releases](Releases.md) shows both loads, which need a token.
- A reading of the delivered database at each of the two releases. See Design Comparison. Each reading is taken after the DBA group applies that release's scripts to the delivered database at the tag and tells you, and before the group applies a later script. See Release Scripts. First Audited Release says which release the audits begin at.
- A `folders` line in the database's `designs` section. It lists the folders of the repository that the database's scripts are in. You name the folders with the DBA group, and the project administrator covers the same folders with the required reviewers policy's path filter. See the Database folders row on [Exchanges](../../Reference/Exchanges.md), and Designs Section on [Settings File](../../Reference/Settings-File.md) for the line.
- A clone of the repository on this computer, named by the `clone` line of the repository's table. See Code Repositories Section on [Settings File](../../Reference/Settings-File.md). The audit reads each commit's scripts from the clone. Where the clone lacks a commit, the audit fetches it from the server with a personal access token with the scope Code (Read), in the `CM_TOKEN` environment variable or the variable the settings file's `token_variable` line names. Set the variable where the clone may be behind the server, or is a shallow clone. Work Item Load on [Records](Records.md) shows how to set it. The audit reads no database, so it needs no SQL password.

Run the audit. `<tag>` is the release's tag, and `<database>` is the name after `designs.` in the settings file's section. The command compares with the release before, which the kit finds. See Earlier Release under Release Kinds on [Releases](Releases.md). To compare with another release, add `--since <earlier-tag>`, where `<earlier-tag>` is that release's tag.

PowerShell:

```powershell
cm release design-audit <tag> --database <database>
```

Git Bash:

```bash
cm release design-audit <tag> --database <database>
```

The first line reads `<database> from <earlier-tag> to <tag>:`, then the counts, as in `2 changes, 0 not requested, 0 not shown`. Where the release changed the design, a table of the changes follows, then the lists the last table under Result describes, where they have rows. A release that did not change the design shows `0 changes, 0 not requested, 0 not shown` and no table. The last line reads `Evidence:` and the path of the evidence file, `output/evidence/design-audit-<database>-<tag>-` and the time, ending `.json`.

### First Audited Release

The readings begin at the first release the DBA group applies scripts for under the kit. That release has no reading at the release before, so the audit begins at the second release, and the comparison alone covers the first.

To audit the first release as well, have the group take the delivered database back to the release before, and read it there. See Release Scripts. The group then applies the scripts again at the tag, and you read again and audit. Where the release before leaves no table in the delivered database, the kit refuses the reading, and the audit begins at the second release. See Design Comparison.

### Result

The audit exits 0 when each change of the design was asked for by a script and each script's request shows in the design. It exits 1 otherwise, and 2 for each message under Troubleshooting.

| Column | Meaning |
| --- | --- |
| `Change` | `added`, `removed`, or `retyped` |
| `Object type` | `table`, `column`, `key`, `function`, or `stored procedure` |
| `Table` | The table a column or a key is in |
| `Object` | The object's name |
| `Before` | A column's type at the release before, for a retyped or removed column |
| `After` | A column's type at the release, for a retyped or added column |
| `Requested by` | The change whose script asked for it, or `not requested` |

The audit reads the commits the release audit judges for the release, which are the commits on the integration branch since the release before. A commit's scripts are the files under the `folders` lines whose names end `.sql`, as the commit changed them against its first parent. The DBA group applies the same files to the delivered database at the tag, in name order. See Release Scripts. A script asks for a table, a column, or a key that it creates, alters, or drops, and for a procedure or function it creates or drops. A rename with `sp_rename` asks for the old name dropped and the new one added. A script that drops an object and creates it again asks for the create alone, and the audit reads no request from a comment or a string. The audit reads a procedure's creation and removal, and not a change to its body, since a design reading has a procedure's name and not its body.

| List | Meaning |
| --- | --- |
| `Requested and not shown` | A change's script asked for the object, and the design at the release does not show it |
| `Asked for by a commit made for no change` | A commit that no change brought asked for the object. It credits no change, so the object reads `not requested` |
| `Not in a design reading` | A script that adds data, such as default data, and asks for no design change. A design reading cannot show it, so it is listed and is no gap |

Each change not requested and each request not shown is a finding of the release, and `cm governance findings <tag>` lists it with its id. It stops the release until the next audit does not find it or the chief engineer accepts it. Baseline Audit on [Releases](Releases.md) gives the steps. For a change not requested, have the DBA group find who changed the database, and either take the change out or bring it through a linked pull request. A pull request brings the change in the next release, whose audit credits it, so for this release the chief engineer accepts the finding or the object comes out. For a request not shown, have the DBA group apply the script to the delivered database. The comments on the request's Feature say what the group applied and when. Then read the delivered database again and audit again.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `fatal: bad revision '<tag>'`, or `fatal: Not a valid object name <tag>` | The clone lacks the tag | Fetch the tags, and check the tag's name with the lead. See Release Scripts. |
| `fatal: path '<script>' does not exist in '<tag>'` | The path is not a file at the tag, or the release deleted the file | Type the path as the list showed it. Leave out a file the release deleted |
| `Msg 2714`, then `There is already an object named` and the object's name | The script was applied to the database before | Read the Feature's comments for the earlier application, and leave the script out |
| `Msg 208`, then `Invalid object name` and the object's name | The script changes a table that a script later in name order makes | Apply the script that makes the table, then this one, and have the files renamed through a pull request so that name order is the order they run in |
| `Login failed for user`, then the login's name | The password is wrong, or `SQLCMDPASSWORD` is not set | Set the variable. See Release Scripts. |
| The lead's audit reads a request of the release `not shown` | A script of the release was not applied before the lead read the database | Apply it, write the comment, and ask the lead to read the delivered database at the tag again |
| `Settings file names no designs.<database>` | The settings file has no section for that name | Add the section, or give the name the section has |
| `Settings file names no designs.<database>.server`, or `designed`, `delivered`, or `user` | The section lacks a line it needs | Add the line |
| `Tag <tag> is not in the store; run cm record load tags` | The tag load has not read the release's tag | Run the tag load |
| `Cannot reach <design-database> on <design-server>:<sql-port>: CM_DESIGN_PASSWORD is not set`, or the same with `<delivered-database>`, or with the variable the section's `password_variable` line names | The terminal has no password for a SQL login | Set the password. See Password under Design Comparison. |
| `Cannot reach <design-database> on <design-server>:<sql-port>: no answer within 15 seconds` | The server is down or blocked, or listens on another port | Check the server's name and its port in the section |
| `Cannot reach <design-database> on <design-server>:<sql-port>:`, then the server's reason, such as `Login failed` | The database is absent, or the login cannot open it | Check the database's name in the section, and have the DBA group give the login access |
| `The design of <design-database> on <design-server> has no table` | The login sees none of the database's objects, since SQL Server shows a login only the objects it has a permission on, or the database has no table | Have the DBA group give the login `VIEW DEFINITION` on the database, then read it again. See Design Databases on [CM Tables](../../Configuration/CM-Tables.md). |
| `No designed reading of <database> at <tag>`, or `No delivered reading` | The comparison needs both readings of the tag | Read the side the message names |
| `Settings file names no designs.<database>.folders` | The section does not name the scripts' folders | Add the `folders` line |
| `Settings file names no clone for <repository>; add a clone line to its table under code.repositories, or list the clone under clones in cm-local.toml` | The table of the repository the tag is in has no `clone` line | Add the line, with the folder of that repository's clone. With the split layout, list the clone under `clones` in `cm-local.toml`. See Code Repositories Section on [Settings File](../../Reference/Settings-File.md). |
| `Settings file code.clone <clone-folder> is not a Git repository` | The folder is not a clone | Name the clone's folder |
| `No release before <tag>; the audit compares two releases` | The release is the first tag the store has, and no `--since` names an earlier one | Audit a later release, or name the earlier release after `--since` |
| `No delivered reading of <database> at <tag>`, or at `<earlier-tag>` | The audit needs both readings | Read the delivered database at the release the message names. Where that release is the one before the readings began, First Audited Release says what the DBA group and you do |
| `The clone cannot give commit`, a commit's whole id, then `or its first parent` | The clone lacks the commit, and the server did not give it, often for want of the token | Set the token's variable, then audit again. The audit fetches the commit and its first parent, also into a shallow clone, and changes none of the clone's branches |
