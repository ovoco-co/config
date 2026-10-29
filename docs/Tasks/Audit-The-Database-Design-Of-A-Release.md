# Audit The Database Design Of A Release

Compare the delivered database's design at a release with its design at the release before, and name for each difference the change whose database script asked for it. A difference no script asked for means the delivered database was changed outside a reviewed change. The configuration management lead does this at each release, where the team keeps a design database, after reading the delivered database at both releases. [Role Guide](../Overviews/Role-Guide.md) says under DBA Group who makes the databases, and a team with none skips this page and the design rows of Release Readiness on [Baselines And Audits](../Concepts/Baselines-And-Audits.md). [Read And Compare The Database Designs](Read-And-Compare-The-Database-Designs.md) gives the readings, and [Release](../Overviews/Release.md) describes the module.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs.
- The release's tag and the tag of the release before in the store, with the code load run. [Load And Audit A Release](Load-And-Audit-A-Release.md) shows both loads, which need a token.
- A reading of the delivered database at each of the two releases, as [Read And Compare The Database Designs](Read-And-Compare-The-Database-Designs.md) gives it. Each reading is taken after the DBA group applies that release's scripts to the delivered database at the tag and tells you, and before the group applies a later script, as [Apply The Scripts Of A Release](Apply-The-Scripts-Of-A-Release.md) gives it. First Audited Release says which release the audits begin at.
- A `folders` line in the database's `designs` section. It lists the folders of the repository that the database's scripts are in. You name the folders with the DBA group, and the project administrator covers the same folders with the required reviewers policy's path filter, as [Exchanges](../Reference/Exchanges.md) gives under Database folders. [Settings File](../Reference/Settings-File.md) gives the line under Designs Section.
- A clone of the repository on this computer, named by the `clone` line of the settings file's `code` section, as [Settings File](../Reference/Settings-File.md) gives it under Code Section. The audit reads each commit's scripts from the clone. Where the clone lacks a commit, the audit fetches it from the server with a personal access token with the scope Code (Read), in the `CM_TOKEN` environment variable or the variable the settings file's `token_variable` line names. Set the variable where the clone may be behind the server, or is a shallow clone. [Load The Work Items](Load-The-Work-Items.md) shows how to set it. The audit reads no database, so it needs no SQL password.

## Steps

1. Run the audit. `<tag>` is the release's tag, and `<database>` is the name after `designs.` in the settings file's section. The command compares with the release before, which the kit finds as [Releases](../Concepts/Releases.md) explains under Earlier Release. To compare with another release, add `--since <earlier-tag>`, where `<earlier-tag>` is that release's tag.

   PowerShell:

   ```powershell
   cm release design-audit <tag> --database <database>
   ```

   Bash:

   ```bash
   cm release design-audit <tag> --database <database>
   ```

   The first line reads `<database> from <earlier-tag> to <tag>:`, then the counts, as in `2 changes, 0 not requested, 0 not shown`. Where the release changed the design, a table of the changes follows, then the lists Check describes, where they have rows. A release that did not change the design prints `0 changes, 0 not requested, 0 not shown` and no table. The last line reads `Evidence:` and the path of the evidence file, `output/evidence/design-audit-<database>-<tag>-` and the time, ending `.json`.

## Check

The audit exits 0 when each change of the design was asked for by a script and each script's request shows in the design. It exits 1 otherwise, and 2 for each message under Failures.

| Column | Meaning |
| --- | --- |
| `Change` | `added`, `removed`, or `retyped` |
| `Object type` | `table`, `column`, `key`, `function`, or `stored procedure` |
| `Table` | The table a column or a key is in |
| `Object` | The object's name |
| `Before` | A column's type at the release before, for a retyped column |
| `After` | A column's type at the release |
| `Requested by` | The change whose script asked for it, or `not requested` |

The audit reads the commits the release audit judges for the release, which are the commits on the integration branch since the release before. A commit's scripts are the files under the `folders` lines whose names end `.sql`, as the commit changed them against its first parent. The DBA group applies the same files to the delivered database at the tag, in name order, as [Apply The Scripts Of A Release](Apply-The-Scripts-Of-A-Release.md) gives it. A script asks for a table, a column, or a key that it creates, alters, or drops, and for a procedure or function it creates or drops. A rename with `sp_rename` asks for the old name dropped and the new one added. A script that drops an object and creates it again asks for the create alone, and the audit reads no request from a comment or a string. The audit reads a procedure's creation and removal, and not a change to its body, since a design reading has a procedure's name and not its body.

| List | Meaning |
| --- | --- |
| `Requested and not shown` | A change's script asked for the object, and the design at the release does not show it |
| `Asked for by a commit made for no change` | A commit that no change brought asked for the object. It credits no change, so the object reads `not requested` |
| `Not in a design reading` | A script that adds data, such as default data, and asks for no design change. A design reading cannot show it, so it is listed and is no gap |

Each change not requested and each request not shown is a finding of the release, and `cm governance findings <tag>` lists it with its id. It stops the release until the next audit does not find it or the chief engineer accepts it. [Run The Baseline Audit](Run-The-Baseline-Audit.md) gives the steps. For a change not requested, have the DBA group find who changed the database, and either take the change out or bring it through a linked pull request. A pull request brings the change in the next release, whose audit credits it, so for this release the chief engineer accepts the finding or the object comes out. For a request not shown, have the DBA group apply the script to the delivered database; the comments on the request's Feature say what the group applied and when. Then read the delivered database again and audit again.

## First Audited Release

The readings begin at the first release the DBA group applies scripts for under the kit. That release has no reading at the release before, so the audit begins at the second release, and the comparison alone covers the first.

To audit the first release as well, have the group take the delivered database back to the release before, as [Apply The Scripts Of A Release](Apply-The-Scripts-Of-A-Release.md) gives under Return To An Earlier Release, and read it there. The group then applies the scripts again at the tag, and you read again and audit. Where the release before leaves no table in the delivered database, the kit refuses the reading, as [Read And Compare The Database Designs](Read-And-Compare-The-Database-Designs.md) lists under Failures, and the audit begins at the second release.

## Untested

Your delivered database has not been audited. To prove the step, read it at two releases on your server, audit the later release, and check one credited change against its pull request by hand. The audit of the first release the group applies scripts for is untested too. To prove it, have the DBA group take the delivered database back to the release before, as [Apply The Scripts Of A Release](Apply-The-Scripts-Of-A-Release.md) gives under Return To An Earlier Release, read it there, have the group apply the scripts again, read again, and audit.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file names no designs.<database>` | The settings file has no section for that name | Add the section, or give the name the section has |
| `Settings file names no designs.<database>.folders` | The section does not name the scripts' folders | Add the `folders` line |
| `Settings file names no code.clone` | The settings file names no clone | Add the `clone` line to the `code` section |
| `Settings file code.clone <clone-folder> is not a Git repository` | The folder is not a clone | Name the clone's folder |
| `No release before <tag>; the audit compares two releases` | The release is the first tag the store has, and no `--since` names an earlier one | Audit a later release, or name the earlier release after `--since` |
| `No delivered reading of <database> at <tag>`, or at `<earlier-tag>` | The audit needs both readings | Read the delivered database at the release the message names. Where that release is the one before the readings began, First Audited Release says what the DBA group and you do |
| `The clone cannot give commit`, a commit's whole id, then `or its first parent` | The clone lacks the commit, and the server did not give it, often for want of the token | Set the token's variable, then audit again. The audit fetches the commit and its first parent, also into a shallow clone, and changes none of the clone's branches |
| `Tag <tag> is not in the store; run cm record load tags` | The tag load has not read the release's tag | Run the tag load |
