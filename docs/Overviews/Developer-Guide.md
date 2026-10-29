# Developer Guide

This page is for a developer. It follows one piece of work from the change that asks for it to the build of the integration branch, and says what you do at each point and who to go to when a build stops. You run no kit command. The kit reads what you leave on the server, and the configuration management lead runs its checks. The steps themselves are on the task pages this page names.

## Change Arrival

Your work starts from a change. A change is a Feature, or a Bug with no parent.

A customer's change request arrives as an export from the customer's tracker. The requirements developer converts it, and the kit makes a Feature for it on the server and a branch named by the Feature's id. A problem the team finds itself is filed as a Bug.

The product owner approves a change by moving it into the approved state on the server. That move is the team's approval, which says the change is ready to work, and the server records who made it and when. A customer's change request was approved by the customer's board before it arrived. The team then splits the Feature into Stories, Tasks, and Bugs, and you work one of those. Your work item is under the Feature, so the Feature is its change.

The server tells you of no change. The requirements developer gives you the Feature's id, which is also its branch's name, and the path and the branch of the requirement file, as [Exchanges](../Reference/Exchanges.md) lists under Feature and feature branch and under Requirement files. Your team lead gives you the Story, Task, or Bug under the Feature that you work. A Feature made from a change request has no description, so read the request's text in the requirement file or in the export document.

Before you start, check that the Feature above your work item is approved. [Branch And Open A Pull Request That Traces](../Tasks/Branch-And-Open-A-Pull-Request-That-Traces.md) shows in the step that opens your work item how you reach the Feature from it on the server and read its state and its approval. The configuration management lead can answer the same question for you with `cm change show <work-item>`, which names the change above a work item, as [Questions](../Reference/Questions.md) lists.

Work on a change that is still to be approved can be reviewed and merged. Its commits then read `unapproved` in the branch check, and a build of the integration branch stops on them until the product owner approves the change.

## Branches

| Branch | Made by | Name | Use |
| --- | --- | --- | --- |
| Integration branch | The team, once, when the repository was set up | A name the team chose. Branch Checkout below says how you learn it | Finished work. Pull requests complete into it, and builds are made from it |
| Feature branch | The kit, when the requirements developer creates the Feature | The Feature's id, such as `1234` | The work of one Feature made from a customer change request |
| Your own branch | You | Any name | Your work on one Story, Task, or Bug |

Work on the feature branch where your Feature has one. A pull request from that branch into the integration branch needs no link from you, since the build adds the link to the Feature. Where you work on a branch of your own, you add the link, as Pull Request Form says.

Do not push a commit straight to the integration branch. Such a commit has no pull request, so it belongs to no change. It reads `unauthorized`, and builds of the branch stop on it until the chief engineer accepts it.

Your commit messages and the pull request's title are yours to word. The kit reads the change from the pull request's linked work item and from no other place. A work item's number in a message helps a reader and sets no link.

[Branch And Open A Pull Request That Traces](../Tasks/Branch-And-Open-A-Pull-Request-That-Traces.md) gives the commands for a branch of your own and for the pull request.

## Branch Checkout

A clone starts on the repository's default branch, which can be another branch than the one your work goes on. Check out the feature branch before you change a file.

Your team names the integration branch, and the commands on this page write it as `<integration-branch>`. The settings file gives it on the `integration_branch` line of its `code` section. A copy of the manual that was filled with your values shows each such command a second time, under `PowerShell, with your values:` or `Bash, with your values:`, with the name in it. Where your copy shows the commands once, read the name on the server, where it is the target branch of a pull request your team completed. The configuration management lead, who keeps the settings file, has it too.

The feature branch is named by the Feature's work item id and no other text. A server can have another branch with the id in its name, such as `feature/1234`. The kit's branch is the one named `1234`, which the kit made with the Feature, and the build's link step reads that name.

Do the parts of this section in the order they are in. The large file setting comes first, since a checkout or a merge can wait on a large file with no prompt.

### Large File Setting

A repository can keep large files, such as images, in Git Large File Storage. It lists the kinds of file it keeps there in a file named `.gitattributes`, on lines that have `filter=lfs`. A checkout or a merge that brings such a file in can wait with no prompt, while Git tries to sign in to the server for the file. Find out before your first checkout whether the integration branch has such files. `<integration-branch>` is the integration branch's name. Run these in your clone.

PowerShell:

```powershell
git fetch origin
git grep -n "filter=lfs" origin/<integration-branch> -- "*.gitattributes"
```

Bash:

```bash
git fetch origin
git grep -n "filter=lfs" origin/<integration-branch> -- "*.gitattributes"
```

The fetch prints the branches it brought from the server, or no line where your clone has them. Where the branch has large files, the second command prints a line for each kind, such as this one for image files.

```text
origin/<integration-branch>:.gitattributes:1:*.png filter=lfs diff=lfs merge=lfs -text
```

Where it prints no line, the branch has no large file, and you go on to the checkout. Where it prints a line, run these two commands in the clone before the checkout.

PowerShell:

```powershell
git config lfs.fetchexclude "*"
git lfs install --skip-smudge --local
```

Bash:

```bash
git config lfs.fetchexclude "*"
git lfs install --skip-smudge --local
```

The first command prints no line. The second prints `Updated Git hooks.` and `Git LFS initialized.` A checkout or a merge in the clone then ends without waiting. It leaves each large file as a pointer file, which is a few lines of text that stand for the file. The setting stays with the clone. [Server Connection Faults](../Reference/Server-Connection-Faults.md) says more under Large Files, and gives the command that fetches the files themselves under Real Files.

### Checkout Commands

`<change-id>` is the Feature's id. Run these in your clone.

PowerShell:

```powershell
git branch -r
git checkout <change-id>
```

Bash:

```bash
git branch -r
git checkout <change-id>
```

`git branch -r` lists the branches the server has, each with `origin/` before its name. The checkout prints `Switched to a new branch`, then the id, and `set up to track`, then `origin/` and the id. `git status` then starts with `On branch` and the id.

Where the checkout prints `did not match any file(s) known to git`, the server has no branch of that name. Ask the requirements developer whether the Feature has its branch, or work on a branch of your own.

### Start Of Work Merge

The feature branch was made when the Feature was, so the integration branch can have work the feature branch lacks. Bring that work into the feature branch before you change a file.

PowerShell:

```powershell
git merge origin/<integration-branch>
```

Bash:

```bash
git merge origin/<integration-branch>
```

Git prints `Already up to date.` when your branch has the integration branch's commits. Otherwise it prints the files the merge brought in, and the word `Fast-forward` where your branch had no commit of its own. The merge is in your clone alone. You push it later with your own commits, as Integration Branch Changes says.

Where the requirement file for your change is on the requirements developer's branch and that branch's pull request has yet to complete, [Write The ATC Files For A Change](../Tasks/Write-The-ATC-Files-For-A-Change.md) says under Requirement File On Another Branch when to merge that branch too.

A branch of your own that you make from the integration branch starts with that branch's commits, so it needs no merge at the start. [Branch And Open A Pull Request That Traces](../Tasks/Branch-And-Open-A-Pull-Request-That-Traces.md) gives that command.

## Finished Work

A piece of work is done when the rows of this table are true.

| Condition | Checked by |
| --- | --- |
| The change above your work item is approved | The gate, in a build of the integration branch, and the branch check |
| The code has its trace comments, and the change has its ATC files | ATC, on your workstation and in the pull request's build. [Write The ATC Files For A Change](../Tasks/Write-The-ATC-Files-For-A-Change.md) says which files a change needs |
| The change's requirement field names the change's requirement and your low level requirements, as ATC spells them | The trace reports of a release, which the configuration management lead produces. [Write The ATC Files For A Change](../Tasks/Write-The-ATC-Files-For-A-Change.md) says under Prerequisites how you fill the field |
| The definition of done in the pull request's description is filled, with its unit test evidence item | The unit test audit, which the configuration management lead runs. [Branch And Open A Pull Request That Traces](../Tasks/Branch-And-Open-A-Pull-Request-That-Traces.md) gives the item's form in the step that fills the definition of done |
| The unit tests are in the same pull request as the code they test | The reviewers, on the Files page of the pull request. ATC's quality gates check that the tests pass, and, where the settings file names ATC's evidence store, the unit test audit shows the configuration management lead each pull request's ATC result |
| The pull request into the integration branch is linked to your work item | The link step in the pull request's build, and the server's policy on linked work items |
| A person other than you approved the pull request | The server's reviewer policy, and the peer review report |
| The pull request's build passed | The server's build policy |
| The pull request is completed | The branch check, which then lists your commits with the change's id and the status `authorized` |

A repository can lack the place or the build step a unit test needs. Write the ATC files of the change all the same, the test procedure among them, and say in the pull request's description what is missing and why. [Write The ATC Files For A Change](../Tasks/Write-The-ATC-Files-For-A-Change.md) says in the step that writes the test what the reviewer and the reports then show.

| What the repository lacks | What you do with the test | Unit test evidence item |
| --- | --- | --- |
| A test project, and your computer has the language's compiler | Write the test as a program of its own, build it, and run it | Write the run |
| A test project, and your computer has no compiler | Write the test procedure alone | Leave it unchecked, with the reason in it |
| A build step that runs the tests | Write the test | Leave it unchecked, with the reason in it |

[Branch And Open A Pull Request That Traces](../Tasks/Branch-And-Open-A-Pull-Request-That-Traces.md) gives the item's form for each case in the step that fills the definition of done.

The configuration management lead sees your finished work through the kit's reports. [Run The Unit Test Audit](../Tasks/Run-The-Unit-Test-Audit.md) shows the list the lead reads, which has each completed pull request with its review and, where the settings file names ATC's evidence store, the result of its latest ATC run. [ATC](../Concepts/ATC.md) lists the kit's other commands that show an ATC run, under ATC Results In The Kit.

## Pull Request Form

Open the pull request on the server, from your branch into the integration branch. The kit reads the pull requests into the integration branch and no others. A review done on a pull request into another branch, such as one into a feature branch, is on the server and is absent from the kit's reports.

| Box in the form | What to put there | Reason |
| --- | --- | --- |
| Source branch | Your branch | The build's link step reads its name |
| Target branch | The integration branch | The kit reads the pull requests into that branch |
| Title | Your own words | The kit shows the title in its reports and reads no change from it |
| Description | The definition of done the template put there, with each item checked and the unit test evidence item filled, then what you changed and how you tested it. The server refuses a description longer than 4000 characters, so the long account of a change goes in the commit messages | The reviewers read it. The unit test audit reads the checked and open items, and the unit test evidence item |
| Reviewers | The people your team has review this work | The server adds the team lead group and the project lead group |
| Work items to link | The id of the Story, Task, or Bug you worked, or of the change itself | The kit follows this link to the change |

The link is the one thing the kit needs from you. The kit starts at the linked work item and reads its parent, then that parent's parent, until it reaches a Feature or a Bug with no parent. That work item is the change, and the product owner's approval of it is what authorizes your commits. A pull request with no link, or with a link that leads to no change, fails its build at the link step. Where such a pull request is completed all the same, its commits read `unlinked`, and builds of the integration branch stop on them.

A project can file its changes as work items of a type of its own, such as a change request type. The configuration management lead names that type in the settings file's `change_types` line, and the kit then reads such an item as a change, as it reads a Feature. Ask the lead which types the line names.

Link the work item the work was done under, and no other. A link to a work item under another Feature ties your commits to that Feature's approval.

[Link A Pull Request By Hand](../Tasks/Link-A-Pull-Request-By-Hand.md) shows how to add the link to a pull request that is open already.

## Integration Branch Changes

Other people's work reaches the integration branch while you do yours. Bring it into your branch at the start of your work, as Start Of Work Merge says under Branch Checkout. Bring it in again before you open the pull request, and again before the pull request is completed, so the build tests your work together with theirs.

Where the repository has large files, do Large File Setting under Branch Checkout before the first merge. Without the setting, a merge can print `Updating files: 100%` and then wait, with no prompt, while Git tries to sign in for a large file. Press Ctrl+C in the window, and do the fix under Stopped Merge on [Server Connection Faults](../Reference/Server-Connection-Faults.md).

`<branch>` is your branch, and `<integration-branch>` is the branch pull requests complete into.

PowerShell:

```powershell
git fetch origin
git checkout <branch>
git merge origin/<integration-branch>
```

Bash:

```bash
git fetch origin
git checkout <branch>
git merge origin/<integration-branch>
```

Git prints `Already up to date.` when your branch has the integration branch's commits, or the files the merge changed. Where it prints `CONFLICT`, open each file it names, settle the lines both sides changed, and commit.

A branch of yours can have another pull request's commits in it, such as the requirement files' branch merged in. When that pull request completes as a squash, the integration branch gets one new commit with the same changes, and the server marks your pull request `conflicts`. This merge then prints `CONFLICT` for each file both sides changed in the same place. Open each file. Where your branch's version has both sides' lines, keep it. Where your branch has no line of its own in the file, keep the integration branch's version. Then commit.

The merge is in your clone until you push. Push when your work is ready for the pull request's build, and not at the start of your work. Make the last merge and its push before you ask for the review, since the reviewers vote after your last push. After that push, check the item of the definition of done on the merge, since a completed pull request's description accepts no edit the audit reads. Where your branch has another pull request's commits, that pull request completes first, and your last merge brings its squash in. The team lead sets the order, as [Role Guide](Role-Guide.md) says under Team Lead.

PowerShell:

```powershell
git push
```

Bash:

```bash
git push
```

On an open pull request, a push that changes the pull request's merge result starts the build again. A merge of the integration branch into your branch often leaves the merge result as it was. Such a push starts no build, and the server keeps the last build as current. With the reviewer policy that [Server Requirements](../Reference/Server-Requirements.md) gives, a push also resets the approvals already given, and the reviewers approve again. Whether a build starts or not, the unit test audit reads a vote given before the push as `approval before the last push`, so the reviewers vote after your last push. Where the server refuses the push with `TF402455`, a blocking branch policy covers the branch, and [Branch And Open A Pull Request That Traces](../Tasks/Branch-And-Open-A-Pull-Request-That-Traces.md) lists the message under Failures with the fix.

You complete your pull request as a squash once it is approved, and the kit ties the one commit it makes to your pull request.

## Review

The reviewers are people other than you. The team lead and a project lead approve a pull request into the integration branch, and their approval is the unit test audit. The server does not count your own vote, as [Role Guide](Role-Guide.md) says under Reviewer. When the server lists the pull request for the reviewers it names a group and no person, so tell the team lead and the project lead yourself that it waits for their votes. You complete the pull request once they have approved and the build has passed.

A reviewer writes each finding as a comment on the pull request. Answer or fix each one, and mark its thread as resolved.

A reviewer checks these things.

| Check | Where the reviewer looks |
| --- | --- |
| The change does what the work item asks | The Files page of the pull request |
| The linked work item is the one the work was done under | The Work items section of the Overview page |
| The unit tests are in the pull request and cover the change | The Files page |
| The trace comments name the right requirement, and the ATC files are there | The Files page, and ATC's status on the pull request |
| The build passed | The checks on the Overview page |

The kit does not read the code or the comments. It reads who voted and how, and it reports two cases to the team lead. The peer review report marks a pull request `self-approved` when its one approval is from the person who opened it, and `no approval` when it was completed with none.

## Pull Request Build

The server starts a build when you open the pull request and again on each push. The build runs these steps in this order.

| Step | Run by | Result |
| --- | --- | --- |
| Link the pull request to its change | The kit | The pull request has its work item link, or the step fails and names the reason |
| Check the trace, build the code, run the tests, and judge the quality gates | ATC | The build fails when a quality gate fails, and ATC posts its status on the pull request. A quality gate is a threshold ATC checks the build's trace measures against |
| Store the run | ATC | The run's files are kept as evidence, whether the run passed or failed |

The server's branch policies then decide whether the pull request can be completed. They ask for a passed build, a linked work item, and the approvals.

The kit's gate is a separate step. It runs in a build of the integration branch, after your pull request is completed, and stops that build when a commit on the branch has no approved change behind it.

ATC also checks a commit on your workstation before the commit is made. [Set Up ATC On Your Workstation](../Tasks/Set-Up-ATC-On-Your-Workstation.md) gives the setup.

## Stopped Builds

Open the failed build from the pull request's Overview page and select the step with the red mark. The last lines of its log say why it stopped.

| What you see | Meaning | Who acts |
| --- | --- | --- |
| The link step ends with `Branch <name> names no work item` | The pull request has no link to a work item under a change | You. Add the link, as [Link A Pull Request By Hand](../Tasks/Link-A-Pull-Request-By-Hand.md) shows, then select Re-queue beside the build |
| The link step ends with `<id> is a <type>; its change is <change-id>; link the pull request by hand` | Your branch is named by the id of a Story, a Task, or a Bug under a Feature, and the pull request has no link | You. Add the link and select Re-queue |
| A step ends with `refused the credential (401)` | The pipeline's token has expired. Each pull request's build fails until it is replaced | The pipeline engineer |
| The build waits and does not start | The build agent is offline | The pipeline engineer |
| An ATC step fails | A quality gate failed, or a trace comment or an ATC file has a fault | You. [Fix A Refused Commit Or A Failed ATC Run](../Tasks/Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md) says how to read the result and fix it |
| The build passed and the server still refuses to complete the pull request | A branch policy is unmet, such as the approvals or the linked work item | You for the link, and the reviewers for the approvals |
| A build of the integration branch fails at `Stop the build when the change is not approved` after your pull request was completed | The gate flagged a commit. The build engineer reads the commit's status in the log and sends it on | The table below says who, by status |

In the rows about the link step, `<name>` is the branch's name, `<id>` is the work item's id, `<type>` is its type, and `<change-id>` is the id of the change above it.

| Status of your commit | Meaning | Who acts |
| --- | --- | --- |
| `unapproved` | The change above your work item has no approval that stands | The product owner, who approves the change on the server |
| `unlinked` | Your pull request links no work item under a change | You. Add the link to the completed pull request, as [Link A Pull Request By Hand](../Tasks/Link-A-Pull-Request-By-Hand.md) shows |
| `bypassed` | The pull request was completed with the branch policies bypassed, and no approved change is behind it | You for a missing link, then the product owner for the approval |
| `unauthorized` | The commit was pushed to the integration branch without a pull request | The configuration management lead, who takes it to the chief engineer |

A flagged commit stays on the branch, so the builds of the branch stay stopped until its cause is fixed or the chief engineer accepts the commit. [Act On A Stopped Build](../Tasks/Act-On-A-Stopped-Build.md) is the build engineer's page for this.

The unit test audit reads each completed pull request after the fact, and the configuration management lead brings you the findings you act on.

| Finding of the unit test audit | What you do |
| --- | --- |
| `no change linked` | Add the link to the completed pull request, as [Link A Pull Request By Hand](../Tasks/Link-A-Pull-Request-By-Hand.md) shows |
| `more than one change:`, then ids | Remove the links to work under the wrong change, so the pull request links one change |
| `definition of done items open` | Say why the item was left unchecked, for the lead's note |
| `unit test evidence missing` | Give the lead the unit test plan and its run, for the lead's note. The server accepts no edit of a completed pull request's description that the audit would read |

## Changes Outside Source Code

The kit judges a commit by its pull request and its links, and not by the kind of file it changes. A change that is no source code takes the same route wherever its files are in the repository.

| Change | Route |
| --- | --- |
| A database change | Ask for it with a Feature that has no customer change request number, as [Ask For A Database Change](../Tasks/Ask-For-A-Database-Change.md) gives it. The product owner approves it, and a member of the DBA group scripts it in the repository and brings it through a pull request another member approves |
| A configuration file, such as a pipeline definition or the kit's `settings.toml` at the top of the repository | Change it on a branch and open a linked pull request, like other work |
| A document kept in the repository | Change it on a branch and open a linked pull request |
| A controlled document kept in the library | The document's owner approves the revision, and the records owner registers it, as [Register A Document Revision](../Tasks/Register-A-Document-Revision.md) shows |

The file `cm-decisions.json` at the top of the repository is the one file you leave alone. The kit writes it, and the configuration management lead brings it to the branch.

## Pages For The Steps

| Step | Page |
| --- | --- |
| Install Python and Git on a Windows computer, and clone the repository | [Set Up A Windows Computer](../Tasks/Set-Up-A-Windows-Computer.md) |
| Check out the branch your work goes on | Branch Checkout, on this page |
| Set up ATC on your computer | [Set Up ATC On Your Workstation](../Tasks/Set-Up-ATC-On-Your-Workstation.md) |
| Make your branch, open the pull request, and link it | [Branch And Open A Pull Request That Traces](../Tasks/Branch-And-Open-A-Pull-Request-That-Traces.md) |
| Ask for a change to a database | [Ask For A Database Change](../Tasks/Ask-For-A-Database-Change.md) |
| Write the trace comments and the ATC files | [Write The ATC Files For A Change](../Tasks/Write-The-ATC-Files-For-A-Change.md) |
| Run the build's ATC checks on your computer before you push | [Fix A Refused Commit Or A Failed ATC Run](../Tasks/Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md), under Build Checks |
| Add a link the build did not add | [Link A Pull Request By Hand](../Tasks/Link-A-Pull-Request-By-Hand.md) |
| Fix a commit ATC refused, or a failed ATC run | [Fix A Refused Commit Or A Failed ATC Run](../Tasks/Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md) |
| Ask for a shared service, such as a build agent | [Ask For A Shared Service](../Tasks/Ask-For-A-Shared-Service.md) |

[Changes](../Concepts/Changes.md) explains how the kit gets from a commit to its change, and [ATC](../Concepts/ATC.md) says what ATC does and what the kit does. [Questions](../Reference/Questions.md) lists the questions the configuration management lead can answer for you. [Exchanges](../Reference/Exchanges.md) lists what passes between you and the other roles, and [Role Guide](Role-Guide.md) has a section for each of them.
