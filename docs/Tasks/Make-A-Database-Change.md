# Make A Database Change

Script an approved database change in the repository and bring it to the integration branch through a pull request that another member of the DBA group approves. A member of the DBA group does this for each database change a developer asks for, as [Ask For A Database Change](Ask-For-A-Database-Change.md) gives. Keep each database file in the repository, so that the review covers it and the release's design audit reads it. [Audit The Database Design Of A Release](Audit-The-Database-Design-Of-A-Release.md) explains the audit, which ties each change your script made to the Feature.

## Prerequisites

- The Feature's id, approved by the product owner.
- Membership of the DBA group on the server, and `Contribute`, `Create branch`, and `Contribute to pull requests` on the repository. [Server Requirements](../Reference/Server-Requirements.md) lists them under Permissions. A credential for the push, as [Server Connection Faults](../Reference/Server-Connection-Faults.md) gives under Token For Git, with the variable your settings file's `token_variable` line names in place of `CM_TOKEN`.
- A clone of the repository, and Git on your computer. [Branch And Open A Pull Request That Traces](Branch-And-Open-A-Pull-Request-That-Traces.md) gives the branch, the push, and the link, from Fetch The Branches to Link The Work Item.
- The database's folder in the repository, `<scripts-folder>`. The configuration management lead chooses it, and the lead's settings file names it on the `folders` line of the database's `designs` section. The lead gives it to the project administrator too, whose branch policy for the DBA group covers it with the path filter `/<scripts-folder>/*`, which the server's Policies page and `cm pipeline policies` show. Where the lead has not written the section yet, read the folder from that filter, without its leading slash and `/*`. Where the repository has no such folder yet, your first script makes it, and the policy covers the folder from then on.
- The branch policy that makes the DBA group a required reviewer of the database folders. The server's Policies page names it Automatically included reviewers, and `cm pipeline policies` names it `Required reviewers`. A project administrator adds it, as [Server Requirements](../Reference/Server-Requirements.md) gives under Review Policies.

## Steps

### Make The Branch

Make your branch from the integration branch, as [Branch And Open A Pull Request That Traces](Branch-And-Open-A-Pull-Request-That-Traces.md) shows.

### Write The Script

Write the change as a script under `<scripts-folder>`, in a file whose name ends `.sql`. For a structure change, write the `CREATE TABLE`, `ALTER TABLE`, or `DROP TABLE` statement, or change the table's definition script where the folder keeps one script for each table. For default data, change the data script. Build the change from the Feature's description. Start the file's name with the next number in the folder, so that name order is the order the folder's scripts run in; the group applies a release's scripts in that order, as [Apply The Scripts Of A Release](Apply-The-Scripts-Of-A-Release.md) gives it. A script that adds a column is a file such as `<scripts-folder>/042-add-region.sql`, with the line `ALTER TABLE dbo.Orders ADD Region varchar(8) NULL;`. The audit ties the script to the Feature by the pull request's link, so the file's name needs no Feature id.

Where the folder has no definition script for the table the Feature changes, write that table's definition script in the same pull request and say so in the description. The audit then credits the table and its key to the Feature, along with the change it asked for. The folder's first definition scripts come in through a pull request too, since the branch's Work item linking policy requires a linked work item of each pull request. They come under the first change's Feature, or under a Feature of their own that a developer makes for them, as [Ask For A Database Change](Ask-For-A-Database-Change.md) shows.

### Change The Related Files

Where the folder keeps a script that builds the whole database, or a stored procedure or function the change touches, change those files too, with the tools you build them with. Keep them in the database's folder.

### Prove The Script

Prove the script on the design database before you commit it. Run it in a transaction you roll back, with the tool you run SQL in, such as SQL Server Management Studio or `sqlcmd`, and read the object it makes before the rollback. For the script that adds `Region`, the batch is this one.

```sql
BEGIN TRANSACTION;
ALTER TABLE dbo.Orders ADD Region varchar(8) NULL;
SELECT name FROM sys.columns WHERE object_id = OBJECT_ID('dbo.Orders') AND name = 'Region';
ROLLBACK TRANSACTION;
```

The query prints `Region`, and the rollback leaves the database as it was. Apply the script to neither database yet. A script applied before the merge puts a change into the design database that the integration branch does not have.

### Commit The Files

Commit the files. `<message>` is a line that says what the change does.

PowerShell:

```powershell
git add <scripts-folder>
git commit -m "<message>"
```

Bash:

```bash
git add <scripts-folder>
git commit -m "<message>"
```

Git prints a line with your branch's name and the start of the commit's id, then the count of files changed.

### Open The Pull Request

Push the branch, open the pull request into the integration branch, and link the Feature in the form's `Work items to link` box, as [Branch And Open A Pull Request That Traces](Branch-And-Open-A-Pull-Request-That-Traces.md) gives it. A branch named by the Feature's id is linked by the build's link step without the box.

Fill in the definition of done in the pull request's description. An item left open reads `definition of done items open` in the unit test audit.

| Item | What you write |
| --- | --- |
| Unit test evidence | The script's file as the plan, yourself as the person who ran it, the day of the proving run, and `pass`. The unit test audit reads the item as evidence |
| Feature, Story, or Bug linked under Work items | Checked, once the Feature is linked |
| Trace comments and artifacts in place | Checked. A database script has none |
| Every pull request into the feature branch completed | Checked. A database script has none |
| The integration branch merged into this branch | Checked, once you have merged the integration branch into your branch before completion |

Under the change, name the Feature's items the script answers, such as its `Columns` and `Existing rows` items, so the reviewing member checks the script against them.

### Get The Approval

Have another member of the DBA group review and approve the pull request, as [Review And Approve A Pull Request](Review-And-Approve-A-Pull-Request.md) gives it. The pull request's Reviewers list names the DBA group as required, since the pull request changes a file under the database's folder. The approving member votes from an account other than yours, since the server does not count the author's vote. The pull request completes once that member, the team lead, and a project lead approve it, as for every pull request into the integration branch, and the branch's other policies pass, such as its build and the linked Feature.

### Apply The Script

Apply the script to the design database once the pull request completes, with the tool you run SQL in. Where the configuration management lead is reading the databases at a tag, wait for the lead's word that the readings are kept, as [Read And Compare The Database Designs](Read-And-Compare-The-Database-Designs.md) shows under Check. Then write a comment on the Feature that names the database and the script, and says at which commit you applied it and when. The delivered database takes the script with the release's others at the tag, as [Apply The Scripts Of A Release](Apply-The-Scripts-Of-A-Release.md) shows.

## Check

The pull request's Reviewers list shows the DBA group's approval, and the pull request completes. The design database has the object the script makes, and the Feature has your comment. At the first release audited after this one, [Audit The Database Design Of A Release](Audit-The-Database-Design-Of-A-Release.md) lists each change your script made with the Feature's id under `Requested by`, since the audit compares the delivered database's readings at two releases.

## Untested

The DBA group's policy on your server is untested. To prove it, with two accounts, open a pull request that changes a file under a database folder from one, and check that it does not complete before a member of the DBA group approves it from the other.

## Failures

| Message or problem | Cause | Fix |
| --- | --- | --- |
| `The pull request needs to be approved by all required reviewers before it can be completed.` | No member of the DBA group has approved it | Have a member of the DBA group approve it |
| The DBA group is not among the reviewers | The branch policy does not cover the folder, or the file is outside it | Have a project administrator add the folder to the policy, or move the script into the database's folder |
| The pull request's build fails before its first step, since the branch has no pipeline definition file | The pull request that brings the pipeline's definition file to the integration branch is open, as [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) shows, so a branch cut from the integration branch has no pipeline file and the reviewer may not vote | Merge that pull request's branch into yours, name its commit in your pull request's description, and push again. Merge the integration branch into your branch once more before your pull request completes |
| The audit reads your change `not requested` | The pull request does not link the Feature, or the script is outside the folders the audit reads | Link the Feature as [Link A Pull Request By Hand](Link-A-Pull-Request-By-Hand.md) gives, or move the script, and audit again |
