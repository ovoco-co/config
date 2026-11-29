# Development

You are a developer. This guide follows one piece of work from the change that asks for it to the build of the integration branch, and says what you do at each point and who to go to when a build stops. You work on the server and in your clone, and the configuration management lead runs the kit's commands. The kit reads what you leave on the server. Each point links the section that has its commands.

## Developer Work

### Change Arrival

Your work starts from a change. A change is a Feature, or a Bug whose Parent field is blank.

A customer's change request arrives as an export from the customer's tracker. The requirements developer converts it, and the kit makes a Feature for it on the server and a branch named by the Feature's id. A problem the team finds itself is filed as a Bug.

The product owner approves a change by moving it into the approved state on the server. That move is the team's approval, which says the change is ready to work, and the server records who made it and when. A customer's change request was approved by the customer's board before it arrived. The team then splits the Feature into Stories, Tasks, and Bugs, and you work one of those. Your work item is under the Feature, so the Feature is its change.

The requirements developer tells you of the change, and gives you the Feature's id, which is also its branch's name. The same person gives you the path and the branch of the requirement file. See the rows Feature and feature branch, and Requirement files, on [Exchanges](../../Reference/Exchanges.md). Your team lead gives you the Story, Task, or Bug under the Feature that you work. A Feature made from a change request has the request's Description section as its description. Read the request's whole text in the requirement file or in the export document.

Before you start, check that the Feature above your work item is approved. Branch And Pull Request shows under Change Above Your Work Item how you reach the Feature from it on the server and read its state and its approval. The configuration management lead can find the change with `cm change show <work-item>`, and read its state with `cm change show <change-id>`. `<work-item>` is your work item's id, and `<change-id>` is the id of the change above it. See [Questions](../../Reference/Questions.md).

Work on a change that is still to be approved can be reviewed and merged. Its commits then read `unapproved` in the branch check, and a build of the integration branch stops on them until the product owner approves the change.

### Integration Branch Check

Before you start, check that the last build of the integration branch passed. A build that failed at the gate stops each merge into the branch until the commits it flagged are settled.

Open Pipelines, then select the repository's ATC pipeline. Select the Branch filter above the list, and choose the integration branch. Read the first row. A green check means the last build passed, so go on with the work. A red cross means it failed. Select the row, then the failed step. A failed step `Stop the build when the change is not approved` lists each flagged commit with its status in its log. Send the list to the configuration management lead.

The configuration management lead reads the same with `cm pipeline ready --repository <repository>`, and adds `--feature <id>` to check the Feature's approval too. The command shows the last build, its failed step, each flagged commit, and `Ready` with `yes` or `no`. It exits 0 where the branch is ready and 1 where it is not. The chief engineer accepts or settles each flagged commit. See Control Change on [Governance](Governance.md).

### Branches

| Branch | Made by | Name | Use |
| --- | --- | --- | --- |
| Integration branch | The team, once, when the repository was set up | A name the team chose. Branch Checkout below says how you learn it | Finished work. Pull requests complete into it, and builds are made from it |
| Feature branch | The kit, when the requirements developer creates the Feature | The Feature's id, such as `1234` | The work of one Feature made from a customer change request |
| Your own branch | You | Any name | Your work on one Story, Task, or Bug |

Work on the feature branch where your Feature has one. A pull request from that branch into the integration branch gets its link to the Feature from the build. Where you work on a branch of your own, you add the link. See Pull Request Form.

Do not push a commit straight to the integration branch. The kit ties a commit to its change through the commit's pull request, so a commit pushed straight to the branch reads `unauthorized`. Builds of the branch stop on it until the chief engineer accepts it.

Your commit messages and the pull request's title are yours to word. The kit reads the change from the pull request's linked work item alone. A work item's number in a message helps a reader, and the kit passes over it.

Branch And Pull Request gives the commands for a branch of your own and for the pull request.

### Branch Checkout

A clone starts on the repository's default branch, which can be another branch than the one your work goes on. Check out the feature branch before you change a file.

Your team names the integration branch, and the commands on this page write it as `<integration-branch>`. The settings file gives it on the `integration_branch` line of its `code` section. A copy of the manual that was filled with your values shows each such command a second time, under `PowerShell, with your values:` or `Bash, with your values:`, with the name in it. Where your copy shows the commands once, read the name on the server, where it is the target branch of a pull request your team completed. The configuration management lead, who keeps the settings file, has it too.

The feature branch is named by the Feature's work item id alone. A server can have another branch with the id in its name, such as `feature/1234`. The kit's branch is the one named `1234`, which the kit made with the Feature, and the build's link step reads that name.

Do the parts of this section in the order they are in. The large file setting comes first, since a checkout or a merge can stop at its last line while Git tries to sign in to the server for a large file.

#### Large File Setting

A repository can keep large files, such as images, in Git Large File Storage. It lists the kinds of file it keeps there in a file named `.gitattributes`, on lines that have `filter=lfs`. A checkout or a merge that brings such a file in can stop at its last line and wait while Git tries to sign in to the server for the file. Check before your first checkout whether the integration branch has such files. `<integration-branch>` is the integration branch's name. Run these in your clone.

PowerShell:

```powershell
git fetch origin
git grep -n "filter=lfs" origin/<integration-branch> -- "*.gitattributes"
```

Git Bash:

```bash
git fetch origin
git grep -n "filter=lfs" origin/<integration-branch> -- "*.gitattributes"
```

The fetch shows the branches it brought from the server. Where your clone has them already, the next prompt appears when the fetch ends. Where the branch has large files, the second command shows a line for each kind, such as this one for image files.

```text
origin/<integration-branch>:.gitattributes:1:*.png filter=lfs diff=lfs merge=lfs -text
```

Where the next prompt follows the second command straight away, the branch keeps its files in Git itself, and you go on to the checkout. Where it shows a line, run these two commands in the clone before the checkout.

PowerShell:

```powershell
git config lfs.fetchexclude "*"
git lfs install --skip-smudge --local
```

Git Bash:

```bash
git config lfs.fetchexclude "*"
git lfs install --skip-smudge --local
```

After the first command, the next prompt appears. The second shows `Updated Git hooks.` and `Git LFS initialized.` A checkout or a merge in the clone then runs to its end. It leaves each large file as a pointer file, which is a few lines of text that stand for the file. The setting stays with the clone. [Server Connection](../../Troubleshooting/Server-Connection.md) says more under Large Files, and gives the command that fetches the files themselves under Real Files.

#### Checkout Commands

`<change-id>` is the Feature's id. Run these in your clone.

PowerShell:

```powershell
git branch -r
git checkout <change-id>
```

Git Bash:

```bash
git branch -r
git checkout <change-id>
```

`git branch -r` lists the branches the server has, each with `origin/` before its name. The checkout shows `Switched to a new branch`, then the id, and `set up to track`, then `origin/` and the id. `git status` then starts with `On branch` and the id.

Where the checkout shows `did not match any file(s) known to git`, the id is missing from the branches `git branch -r` listed. Ask the requirements developer whether the Feature has its branch, or work on a branch of your own.

#### Start Of Work Merge

The feature branch was made when the Feature was, so the integration branch can have work the feature branch lacks. Bring that work into the feature branch before you change a file.

PowerShell:

```powershell
git merge origin/<integration-branch>
```

Git Bash:

```bash
git merge origin/<integration-branch>
```

Git shows `Already up to date.` when your branch has the integration branch's commits. Otherwise it shows the files the merge brought in, and the word `Fast-forward` where your branch had the integration branch's commits alone. The merge is in your clone alone. You push it later with your own commits. See Integration Branch Changes.

Where the requirement file for your change is on the requirements developer's branch and that branch's pull request has yet to complete, ATC Files For A Change on [ATC Files](ATC-Files.md) says under Requirement File On Another Branch when to merge that branch too.

A branch of your own that you make from the integration branch starts with that branch's commits, so it has that branch's work from the start. Branch And Pull Request gives that command.

### Finished Work

A piece of work is done when the rows of this table are true.

| Condition | Checked by |
| --- | --- |
| The change above your work item is approved | The gate, in a build of the integration branch, and the branch check |
| The code has its trace comments, and the change has its ATC files | ATC, on your workstation and in the pull request's build. ATC Files For A Change on [ATC Files](ATC-Files.md) says which files a change needs |
| The change's requirement field names the change's requirement and your low level requirements, as ATC spells them | The trace reports of a release, which the configuration management lead produces. ATC Files For A Change on [ATC Files](ATC-Files.md) says under Requirement Field how you fill the field |
| The definition of done in the pull request's description is filled, with its unit test evidence item | The unit test audit, which the configuration management lead runs. Branch And Pull Request gives the item's form under Definition Of Done |
| The unit tests are in the same pull request as the code they test | The reviewers, on the Files page of the pull request. ATC's quality gates check that the tests pass, and, where the settings file names ATC's evidence store, the unit test audit shows the configuration management lead each pull request's ATC result |
| The pull request into the integration branch is linked to your work item | The link step in the pull request's build, and the server's policy on linked work items |
| A person other than you approved the pull request | The server's reviewer policy, and the peer review report |
| The pull request's build passed | The server's build policy |
| The pull request is completed | The branch check, which then lists your commits with the change's id and the status `authorized` |

A repository can lack the place or the build step a unit test needs. Write the ATC files of the change all the same, the test procedure among them, and say in the pull request's description what is missing and why. ATC Files For A Change on [ATC Files](ATC-Files.md) says under Test And Test Procedure what the reviewer and the reports then show.

| What is missing | What you do with the test | Unit test evidence item |
| --- | --- | --- |
| The repository's test project. Your computer has the language's compiler | Write the test as a program of its own, build it, and run it | Write the run |
| The repository's test project, and the language's compiler on your computer | Write the test procedure alone | Leave it unchecked, with the reason in it |
| The repository's build step that runs the tests | Write the test | Leave it unchecked, with the reason in it |

Branch And Pull Request gives the item's form for each case under Definition Of Done.

The configuration management lead sees your finished work through the kit's reports. Unit Test Audit on [Change Control](Change-Control.md) shows the list the lead reads, which has each completed pull request with its review and, where the settings file names ATC's evidence store, the result of its latest ATC run. ATC Runs on [Change Control](Change-Control.md) lists the kit's other commands that show an ATC run, under ATC Results In The Kit.

### Pull Request Form

Open the pull request on the server, from your branch into the integration branch. The kit reads the pull requests into the integration branch alone, and its reports list the reviews of those pull requests. A review done on a pull request into another branch, such as one into a feature branch, stays on the server.

| Box in the form | What to put there | Reason |
| --- | --- | --- |
| Source branch | Your branch | The build's link step reads its name |
| Target branch | The integration branch | The kit reads the pull requests into that branch |
| Title | Your own words | The kit shows the title in its reports, and reads the change from the link |
| Description | The definition of done the template put there, with each item checked and the unit test evidence item filled, then what you changed and how you tested it. The server refuses a description longer than 4000 characters, so the long account of a change goes in the commit messages | The reviewers read it. The unit test audit reads the checked and open items, and the unit test evidence item |
| Reviewers | The people your team has review this work | The server adds the team lead group and the project lead group |
| Work items to link | The id of the Story, Task, or Bug you worked, or of the change itself | The kit follows this link to the change |

The link is the one thing the kit needs from you. The kit starts at the linked work item and reads its parent, then that parent's parent, until it reaches a Feature or a Bug whose Parent field is blank. That work item is the change, and the product owner's approval of it is what authorizes your commits. The link step fails the build of a pull request that lacks the link, or whose link stops at a work item before it reaches a Feature or a Bug whose Parent field is blank. Where such a pull request is completed all the same, its commits read `unlinked`, and builds of the integration branch stop on them.

A project can file its changes as work items of a type of its own, such as a change request type. The configuration management lead names that type in the settings file's `change_types` line, and the kit then reads such an item as a change, as it reads a Feature. Ask the lead which types the line names.

Link the work item the work was done under, alone. A link to a work item under another Feature ties your commits to that Feature's approval.

Branch And Pull Request shows how to add the link to a pull request that is open already.

### Integration Branch Changes

Other people's work reaches the integration branch while you do yours. Bring it into your branch at the start of your work. See Start Of Work Merge under Branch Checkout. Bring it in again before you open the pull request, and again before the pull request is completed, so the build tests your work together with theirs.

Where the repository has large files, do Large File Setting under Branch Checkout before the first merge. A merge in a clone that lacks the setting can show `Updating files: 100%` and then stop at that line while Git tries to sign in for a large file. Press Ctrl+C in the window, and do the fix under Stopped Merge on [Server Connection](../../Troubleshooting/Server-Connection.md).

`<branch>` is your branch, and `<integration-branch>` is the branch pull requests complete into.

PowerShell:

```powershell
git fetch origin
git checkout <branch>
git merge origin/<integration-branch>
```

Git Bash:

```bash
git fetch origin
git checkout <branch>
git merge origin/<integration-branch>
```

Git shows `Already up to date.` when your branch has the integration branch's commits, or the files the merge changed. Where it shows `CONFLICT`, open each file it names, settle the lines both sides changed, and commit.

A branch of yours can have another pull request's commits in it, such as the requirement files' branch merged in. When that pull request completes as a squash, the integration branch gets one commit with the same changes, and the server marks your pull request `conflicts`. This merge then shows `CONFLICT` for each file both sides changed in the same place. Open each file. Keep your branch's version of a file that has both sides' lines. Keep the integration branch's version of a file that the other pull request alone changed. Then commit.

The merge is in your clone until you push. Push when your work is ready for the pull request's build, and not at the start of your work. Make the last merge and its push before you ask for the review, since the reviewers vote after your last push. After that push, check the item of the definition of done on the merge, since the server keeps a completed pull request's description as it was at completion. Where your branch has another pull request's commits, that pull request completes first, and your last merge brings its squash in. The team lead sets the order. See Team Lead on [Roles](../../Introduction/Roles.md).

PowerShell:

```powershell
git push
```

Git Bash:

```bash
git push
```

On an open pull request, a push that changes the pull request's merge result starts the build again. A merge of the integration branch into your branch often leaves the merge result as it was. After such a push, the server keeps the last build as the current one, and the Overview page shows that build. With the reviewer policy that [Server Requirements](../../Reference/Server-Requirements.md) gives, a push also resets the approvals already given, and the reviewers approve again. Whether a build starts or not, the unit test audit reads a vote given before the push as `approval before the last push`, so the reviewers vote after your last push. Where the server refuses the push with `TF402455`, a blocking branch policy covers the branch. The Troubleshooting table at the end of this chapter has the message and the fix.

You complete your pull request as a squash once it is approved, and the kit ties the one commit it makes to your pull request.

### Review

The reviewers are people other than you. The team lead and a project lead approve a pull request into the integration branch, and their approval is the unit test audit. The server does not count your own vote. See Reviewer on [Roles](../../Introduction/Roles.md). When the server lists the pull request for the reviewers it names the reviewer groups alone, so tell the team lead and the project lead yourself that it waits for their votes. You complete the pull request once they approved and the build passed.

A reviewer writes each finding as a comment on the pull request. Answer or fix each one, and mark its thread as resolved.

A reviewer checks these things.

| Check | Where the reviewer looks |
| --- | --- |
| The change does what the work item asks | The Files page of the pull request |
| The linked work item is the one the work was done under | The Work items section of the Overview page |
| The unit tests are in the pull request and cover the change | The Files page |
| The trace comments name the right requirement, and the ATC files are there | The Files page, and ATC's status on the pull request |
| The build passed | The checks on the Overview page |

The kit does not read the code or the comments. It reads who voted and how, and it reports two cases to the team lead. The peer review report marks a pull request `self-approved` when its one approval is from the person who opened it, and `no approval` when it was completed before a reviewer approved.

### Pull Request Build

The server starts a build when you open the pull request and again on each push. The build runs these steps in this order.

| Step | Run by | Result |
| --- | --- | --- |
| Link the pull request to its change | The kit | The pull request has its work item link, or the step fails and names the reason |
| Check the trace, build the code, run the tests, and judge the quality gates | ATC | The build fails when a quality gate fails, and ATC posts its status on the pull request. A quality gate is a threshold ATC checks the build's trace measures against |
| Store the run | ATC | The run's files are kept as evidence, whether the run passed or failed |

The server's branch policies then decide whether the pull request can be completed. They ask for a passed build, a linked work item, and the approvals.

The kit's gate is a separate step. It runs in a build of the integration branch, after your pull request is completed, and stops that build when a commit on the branch reads `unapproved`, `unlinked`, `bypassed`, or `unauthorized`. Where the team's branching scheme names release branches or protected branches, it runs the same way after a pull request into one of them.

ATC also checks a commit on your workstation before the commit is made. Developer Computers on [ATC](../../Configuration/ATC.md) gives the setup.

### Stopped Builds

Open the failed build from the pull request's Overview page and select the step with the red mark. The last lines of its log say why it stopped.

| What you see | Meaning | Who acts |
| --- | --- | --- |
| The link step ends with `Branch <name> names no work item` | The pull request lacks a link to a work item under a change | You. Add the link, then select Re-queue beside the build. See Branch And Pull Request. |
| The link step ends with `<id> is a <type>; its change is <change-id>; link the pull request by hand` | Your branch is named by the id of a Story, a Task, or a Bug under a Feature, and the pull request lacks a link | You. Add the link and select Re-queue |
| A step ends with `refused the credential (401)` | The pipeline's token expired. Each pull request's build fails until it is replaced | The pipeline engineer |
| The build waits and does not start | The build agent is offline | The pipeline engineer |
| An ATC step fails | A quality gate failed, or a trace comment or an ATC file has a fault | You. Refused Commit Or Failed Run on [ATC Files](ATC-Files.md) says how to read the result and fix it |
| The build passed and the server still refuses to complete the pull request | A branch policy is unmet, such as the approvals or the linked work item | You for the link, and the reviewers for the approvals |
| A build of the integration branch fails at `Stop the build when the change is not approved` after your pull request was completed | The gate flagged a commit. The build engineer reads the commit's status in the log and sends it on | The table below says who, by status |

In the rows about the link step, `<name>` is the branch's name, `<id>` is the work item's id, `<type>` is its type, and `<change-id>` is the id of the change above it. The line reads `its change is none` where the work item's parents end before a Feature or a parentless Bug.

| Status of your commit | Meaning | Who acts |
| --- | --- | --- |
| `unapproved` | The change above your work item is still to be approved, or its approval was withdrawn | The product owner, who approves the change on the server |
| `unlinked` | Your pull request lacks a link to a work item under a change | You. Add the link to the completed pull request. See Branch And Pull Request. |
| `bypassed` | The pull request was completed with the branch policies bypassed, and the change behind it is still to be approved | You for a missing link, then the product owner for the approval |
| `unauthorized` | The commit was pushed straight to the integration branch, outside a pull request | The configuration management lead, who takes it to the chief engineer |

A flagged commit stays on the branch, so the builds of the branch stay stopped until its cause is fixed or the chief engineer accepts the commit. Stopped Builds on [Change Control](Change-Control.md) is the build engineer's section for this.

The unit test audit reads each completed pull request after the fact, and the configuration management lead brings you the findings you act on.

| Finding of the unit test audit | What you do |
| --- | --- |
| `no change linked` | Add the link to the completed pull request. See Branch And Pull Request. |
| `more than one change:`, then ids | Remove the links to work under the wrong change, so the pull request links one change |
| `definition of done items open` | Say why the item was left unchecked, for the lead's note |
| `unit test evidence missing` | Give the lead the unit test plan and its run, for the lead's note. The server keeps a completed pull request's description as it was at completion |

### Changes Outside Source Code

The kit judges a commit by its pull request and its links, and not by the kind of file it changes. A change to files other than source code takes the same route wherever its files are in the repository.

| Change | Route |
| --- | --- |
| A database change | Ask for it with a Feature whose customer change request number field is blank. See Database Change. The product owner approves it, and a member of the DBA group scripts it in the repository and brings it through a pull request another member approves |
| A configuration file, such as a pipeline definition or the kit's `settings.toml` at the top of the repository | Change it on a branch and open a linked pull request, like other work |
| A document kept in the repository | Change it on a branch and open a linked pull request |
| A controlled document kept in the library | The document's owner approves the revision, and the records owner registers it. See Document Revision on [Documents](Documents.md). |

The file `cm-decisions.json` at the top of the repository is the one file you leave alone. The kit writes it, and the configuration management lead brings it to the branch.

### Pages For The Steps

| Step | Page |
| --- | --- |
| Install Python and Git on a Windows computer, and clone the repository | [Computer](../../Installation/Computer.md) |
| Check out the branch your work goes on | Branch Checkout, on this page |
| Set up ATC on your computer | Developer Computers on [ATC](../../Configuration/ATC.md) |
| Make your branch, open the pull request, and link it | Branch And Pull Request |
| Ask for a change to a database | Database Change |
| Write the trace comments and the ATC files | ATC Files For A Change on [ATC Files](ATC-Files.md) |
| Run the build's ATC checks on your computer before you push | Refused Commit Or Failed Run on [ATC Files](ATC-Files.md), under Build Checks |
| Add a link the build did not add | Branch And Pull Request |
| Fix a commit ATC refused, or a failed ATC run | Refused Commit Or Failed Run on [ATC Files](ATC-Files.md) |
| Ask for a shared service, such as a build agent | Service Request on [Shared Services](Shared-Services.md) |

Rule on [Change Control](Change-Control.md) explains how the kit gets from a commit to its change, and ATC Runs on [Change Control](Change-Control.md) says what ATC does and what the kit does. [Questions](../../Reference/Questions.md) lists the questions the configuration management lead can answer for you. [Exchanges](../../Reference/Exchanges.md) lists what passes between you and the other roles, and [Roles](../../Introduction/Roles.md) has a section for each of them.

## Branch And Pull Request

Do your work so the kit can tie your commits to the change they were made for. A developer does this for each Story, Task, or Bug they work. You work on the server and in your clone. The kit reads one thing you leave on the server, which is the link from your pull request to your work item. Your branch's name, your commit messages, and the pull request's title are yours to word. Rule on [Change Control](Change-Control.md) explains what the kit does with the link.

This section needs the following.

- A clone of the repository, and Git on your computer. A credential for the push. See Token For Git on [Server Connection](../../Troubleshooting/Server-Connection.md).
- `Contribute`, `Create branch`, and `Contribute to pull requests` on the repository. [Server Requirements](../../Reference/Server-Requirements.md) lists them under Permissions.
- The id of the work item you are working, which is the number beside its title on the server. It can be a Story, a Task, or a Bug under a Feature, or the Feature itself, or a Bug whose Parent field is blank. Where your piece of work lacks a work item, add a Story under its Feature.

### Story Under The Feature

Where your piece of work lacks a work item on the server, add a User Story for it under the Feature it is work on. Where you have the work item's id, go on to check the change above your work item.

On the server, open the Feature. In its Related Work group, select Add link, then New item. Choose `User Story` as the work item type and `Child` as the link type, and give the Story a title that says the piece of work. Select OK, then save the Story.

The Story's page shows its id beside its title. Use the Story's id as the work item's id from here on. The Story is work on the Feature, and the Feature stays the change, so the Feature's approval covers the Story.

### Change In Several Repositories

Where one need reaches several repositories, one Feature stands for it, with a Story under it for each repository. Each Story has its own branch and its own pull request, in its own repository. The kit follows each pull request's Story to the Feature, so the Feature's one approval covers them, and `cm change show <change-id>` lists each pull request under the Feature.

The person who approves the Feature has to count as an approver in each of the repositories. See Code Repositories Section on [Settings File](../../Reference/Settings-File.md), which gives the `approvers` line of a repository's table.

A team that reads its own area alone cannot open a Feature in another area, and cannot link a Story to it. Ask the person who made the Feature to add the Story as its child.

### Story For A Second Repository

Add the Story for each repository after the first.

Open the Feature. In Related Work, select Add link, then New item. Choose Link type `Child` and Work item type `User Story`. In Title, type the repository and the piece of work, such as `<repository>: the ATC build extends the compliance stage`. Select OK, then Save. The Story's page shows its id. Make the branch named by that id in the repository, from its integration branch. Open its pull request with the Story's id in Work items to link. See Pull Request.

A Story may be in another project than its Feature, such as a Story of a product repository under a Feature of the settings repository's project. The Story is made in its own repository's project, and the Feature's link reaches it.

### Change Above Your Work Item

On the server, open your work item and look at the change above it. The change is the Feature your work item is under. A Feature, or a Bug whose Parent field is blank, is its own change.

Open Boards, then Work items. Type the work item's id in the Filter by keyword box above the list, and select the work item's title in the row left. The server opens the work item. Find the group named Related Work on the work item's page. The line under `Parent` is the work item above yours. Select that line to open the parent. Go up the same way to the Feature.

Check that the product owner approved the change. The `State` box at the top of the change's page has its state. An approved change can be in the approved state or in a later one, such as a state that says work started. Your team names the approved state. The settings file gives it on the `approved_state` line of its `work_tracking` section, shown here with `<approved-state>` for the name.

```toml
[work_tracking]
approved_state = "<approved-state>"
```

A copy of the manual that was filled with your values shows the line a second time, under `With your values:`, with the state's name in it. Where your copy has the line once, ask the configuration management lead, who keeps the settings file. The kit reads the state as `Approved` where the settings file leaves the line out.

The History tab, which is the clock symbol beside the Details tab, shows the approval itself. Its list has a line that reads `changed state from`, then the state the change left, `to`, and the approved state, with the name of the person who made the move before it and the time beside it.

Work on a change that is still to be approved can be reviewed and merged. The branch check then lists its commits as `unapproved`, and a build that runs the gate on that merge stops, until the product owner approves the change.

### Branches

Fetch the branches from the server.

PowerShell:

```powershell
git fetch origin
```

Git Bash:

```bash
git fetch origin
```

The command shows the branches it fetched. Where your clone has them already, the next prompt appears when it ends. A repository can keep large files in Git Large File Storage, and the checkout under Your Branch can then stop at its last line while Git tries to sign in for a large file. Developer Work shows under Large File Setting how to tell, and gives the setting to make first.

### Your Branch

Make your branch from the integration branch. `<branch>` is a name you choose, and `<integration-branch>` is the branch pull requests complete into. A copy of the manual that was filled with your values shows the command a second time with the integration branch's name in it. Where your copy shows it once, Developer Work says under Branch Checkout where to read the name.

PowerShell:

```powershell
git checkout -b <branch> origin/<integration-branch>
```

Git Bash:

```bash
git checkout -b <branch> origin/<integration-branch>
```

Git shows that the branch is set up to track `origin/<integration-branch>`, and `Switched to a new branch` with the branch's name.

### Commit

Do the work and commit it. ATC Files For A Change on [ATC Files](ATC-Files.md) gives the files a change needs and the commit, and says under Requirement Field how you fill the change's requirement field.

### Push

Push the branch. First check that `git log -1` shows your commit. The server accepts a push of a branch that has the integration branch's commits alone. A pull request completed from such a branch brings the integration branch the commits it had, so each unit test audit after it reads the pull request `no commit brought`.

PowerShell:

```powershell
git push -u origin <branch>
```

Git Bash:

```bash
git push -u origin <branch>
```

Git shows `* [new branch]` and the branch's name. Where it shows `! [remote rejected]` and `TF402455`, the server refused the push, and the Troubleshooting table has the row. A line that reads `Locking support detected on remote` is advice from Git Large File Storage, and the push goes on. [Server Connection](../../Troubleshooting/Server-Connection.md) has its row under Git.

### Pull Request

Open the pull request on the server. The kit reads the pull requests into the integration branch alone, and its reports list the reviews of those pull requests.

Open Repos, then Pull requests, then New pull request at the top right. In the first branch box, choose your branch. In the box after `into`, choose the integration branch. In the Title box, type the change in a few words, ending with the work item's id. The Description box has the integration branch's template. Under Change, write what the change delivers in a sentence or two. Leave Reviewers as the form has it. The branch policies add the reviewer groups when you create the pull request.

### Work Item Link

In the form's `Work items to link` box, type your work item's id and select the work item when the server lists it. A pull request from the Feature's own branch gets the link from the build, so leave this box as it is. Then select Create. The page shows the pull request's number, and a Build row under the policies that reads queued, then running.

### Definition Of Done

Fill the definition of done in the pull request's description. The server put it there from the repository's template. A pull request opened another way than the server's form lacks the template's text, so paste the template's items into the description first. See [Pipelines](../../Configuration/Pipelines.md).

Check each item that is true, and write the unit test evidence item with your values in place of the angle brackets. On a pull request from the feature branch, the item on the linked work item is true once the build's link step added the link, so check that item after the build passes. The server accepts a description of 4000 characters at most, and the Troubleshooting table has its message, so keep the long account of what you changed for the commit messages.

| In the template | Your value |
| --- | --- |
| `<file>` | The unit test plan's file |
| `<person>` | Who ran the plan |
| `<YYYY-MM-DD>` | The day it ran |
| `<outcome>` | Its result, such as `pass` |

```text
- [x] Unit test evidence: plan tests/RouteFilterTests.cs, run by Pat Lee on 2026-10-24, pass
```

The unit test audit, which the configuration management lead runs, reads each item. An item left unchecked reads `definition of done items open`. An evidence item left out, or checked with a value still in angle brackets, reads `unit test evidence missing`.

Where you wrote the test and it is still to be run, because the build lacks a step that runs the tests and your computer lacks a tool that runs them, write the item with the plan's file, then `not run` and the reason in place of the person, the day, and the outcome, and leave it unchecked.

```text
- [ ] Unit test evidence: plan tests/RouteFilterTests.cs, not run, the build has no step that runs the tests
```

For a change to a pipeline or configuration file, write `not applicable` and what the change is in place of the plan and the run, and leave the item unchecked in the same way. A change proved by a run in place of a unit test, such as a requirement file that `pre_build` checked, names the files the run checked as the plan and the run's exit code as the outcome, and checks the item. See Pull Request under Requirement Files on [Change Requests](Change-Requests.md).

The reviewer reads the reason in the item. The unit test audit reads such a pull request as `definition of done items open` and `unit test evidence missing`, since the evidence item stays unchecked. When the configuration management lead asks about either, give the same reason.

### Build

Wait for the pull request's build. Its step named `Link the pull request to its change` follows your link up to the change and passes.

### Review

Ask for the review. First merge the integration branch into your branch and push, and then check the item of the definition of done on that merge, since the votes follow your last push. See Integration Branch Changes under Developer Work. Then tell the team lead and the project lead that the pull request waits for their votes. The server lists it for the members of each reviewer group, and names the groups alone.

### Completion

Complete the pull request as a squash after the team lead and a project lead approve and the build passes.

On the pull request, check that each row under the policies reads approved or succeeded. Select Complete at the top right, and a box opens. In Merge type, choose Squash commit. Leave Complete associated work items after merging cleared for a Feature with more work to come. Check it for a setup change whose work ends here. Leave Delete the branch after merging checked. Select Complete merge. The page shows Completed, and the commit on the integration branch.

A build of the integration branch starts from the merge. To complete the pull request by itself once the votes come, select Set auto-complete in place of Complete, choose Squash commit, and select Set auto-complete. Where the branch's Limit merge types policy allows Squash alone, the `Require a merge strategy` row reads rejected until you choose `Squash changes when merging` in that dialog, and then clears. The row waits for that choice alone.

### Feature Branch

A Feature made from a customer change request has a branch on the server already, named by the Feature's id. A pull request from that branch gets its link to the Feature from the build's link step. `<change-id>` is the Feature's id. A push to the feature branch can be refused with `TF402455` where a blocking policy covers every branch of the repository, and the Troubleshooting table has the row.

PowerShell:

```powershell
git checkout <change-id>
```

Git Bash:

```bash
git checkout <change-id>
```

Git shows `Switched to a new branch`, then the id, and `set up to track`, then `origin/` and the id. Where the clone has the branch already, it shows `Switched to branch`, then the id.

### Result

The pull request's Overview page shows your work item under Work items. The build's link step shows a line like this one, where `<id>` is the pull request's id, `<work-item>` is your work item, and `<change-id>` is the Feature or Bug above it.

```text
Pull request <id> is linked to <work-item> by hand; its change is <change-id>
```

For a pull request from the feature branch, which Feature Branch describes, the step adds the link itself. It shows the first of these lines on the build that adds the link, and the second on a later build, where the link is there already.

```text
Pull request <id> linked to <work-item> (Feature)
Pull request <id> is linked to <work-item> already
```

The second line also shows on the first build where another pipeline on the branch added the link before the kit's step ran. The link is there, and the line confirms it.

After the pull request is completed, the branch check lists your commits with the change's id and the status `authorized`, as long as the change is approved.

### Link By Hand

Link a pull request to the work item it was done under, where the pull request build did not add the link. A developer does this for a pull request whose source branch has a name other than a change's id. The kit follows the link to the change, so the link can be to the change itself or to a Story, a Task, or a Bug under it. Branch And Pull Request covers the usual case, where you add the link in the form as you open the pull request.

This section needs the following.

- An open pull request into the integration branch, and `Contribute to pull requests` on the repository, which lets you edit its links. [Server Requirements](../../Reference/Server-Requirements.md) lists it under Permissions.
- The id of the work item the work was done under.

Open the pull request on the server and stay on its Overview page.

In the Work items section at the side of the page, select the plus sign.

Type the work item's id, and select the work item when the server lists it.

The work item appears under Work items.

### Build Queued Again

Queue the pull request's build again. In the list of checks at the top of the Overview page, select Re-queue beside the build.

The build's link step shows `Pull request <id> is linked to <work-item> by hand; its change is <change-id>`, and the step passes. In that line `<id>` is the pull request's id, `<work-item>` is the work item you linked, and `<change-id>` is the Feature or Bug above it.

### Completed Pull Request

A pull request that is completed already takes a link the same way, from its Overview page. After the link is added, give the configuration management lead the pull request's id. The lead runs the loads, and the pull request's commits then have their change.

### Result Of A Link By Hand

The pull request's build passes. After the pull request is completed and the loads have run, `cm change list` shows its commits with the change's id in the `Change` column.

## Review

Review a pull request into the integration branch and give a vote the kit counts. A reviewer does this for each pull request the team asks them to read. The team lead and a project lead do it for each pull request into the integration branch, since their two approvals are the unit test audit. You vote on the server. The kit reads who voted, how, and when, and the configuration management lead reads the result in Unit Test Audit on [Change Control](Change-Control.md). [Roles](../../Introduction/Roles.md) says what reaches each of the three roles.

This section needs the following.

- `Contribute to pull requests` on the repository, which lets you vote. [Server Requirements](../../Reference/Server-Requirements.md) lists it under Permissions.
- An account other than the one that opened the pull request and the one that pushed its last commit. The server records those votes, and its policies count the votes of the other accounts. On a merge back, the last push is the completion of the hotfix, so the person who completed it does not approve the merge back.
- For the DBA group's approval of a database script, membership of the group the settings file's `policies.required_reviewers` section names. The pull request's Reviewers list shows the group as required where the change has a file under the policy's path.
- The pull request's Files page, which shows the change in the browser. `git diff` against the integration branch in a clone that fetched the branch shows the same. Where the repository runs ATC and you run its check of the trace comments yourself, a clone at the pull request's branch and `atc-lab`. See Developer Computers on [ATC](../../Configuration/ATC.md). Where you have neither, the build's `atc/quality-gates` status on the Overview page is the check.
- For the team lead's approval or a project lead's, membership of the group the settings file names on the `team_lead_group` or `project_lead_group` line of its `code` section. The groups are `Team Leads` and `Project Leads` unless the lines name others, and the server writes a group as `[<project>]\Team Leads`. The project administrator adds you to the group. A vote from an account outside the group counts as a reviewer's, and not as the lead's. Each group needs a voter other than the author among its members. A member of both groups gives one vote, which the server counts for both, and the unit test audit then names that person as team lead and project lead.

### Linked Work Item

Open the pull request on the server, on its Overview page. Under Work items, check that the linked work item is the one the work was done under. The kit follows that link to the change, so a link to work under another Feature ties the commits to the wrong approval.

### Definition Of Done

Read the definition of done in the description. Each item is checked, and the unit test evidence item has a value in place of each angle bracket, in this form.

```text
- [x] Unit test evidence: plan tests/RouteFilterTests.cs, run by Pat Lee on 2026-10-24, pass
```

Where an item is open, or the evidence item still has a value in angle brackets, ask the developer to fill it before you vote. The unit test audit reads each open item as `definition of done items open`, and an evidence item left unfilled as `unit test evidence missing`.

An evidence item left unchecked, with the plan's file, then `not run` and the reason, is the developer's answer where the test is still to be run. The same item with `not applicable` and the reason answers for a change to a pipeline or configuration file. Branch And Pull Request gives both forms under Definition Of Done. Read the reason. Where it stands, say so in a comment, with what you read in place of the run, and vote. The audit reads the item as `definition of done items open`, and the developer gives the configuration management lead the same reason.

The item on the integration branch merge is true once the developer merged the integration branch into the branch and pushed the merge, and that push comes before your vote. See Integration Branch Changes under Developer Work.

### Work

On the Files page, check the work. The change does what the work item asks. The unit tests are in the pull request and cover the change. The trace comments name the right requirement, and the ATC files are there, where you run ATC. [Trace Comments](../../Reference/Trace-Comments.md) lists under Reviewer Checks the mistakes ATC accepts and a reviewer looks for. Where the evidence item says the test is written and not run, read the test as the plan, and check that its cases are the ones the requirement names.

A pull request that changes files other than code is read against the page for those files.

| The pull request changes | What you read it against |
| --- | --- |
| A database script | The items of the Feature's description. See Database Change, where the group member opens the pull request. Its evidence item is the script's proving run |
| A requirement file | Its lines, and its safety and security lines against the description's account of who answered them. See Requirements on [ATC Artifacts](../../Reference/ATC-Artifacts.md). |
| A pipeline file | The steps [ATC](../../Configuration/ATC.md) gives |

### Build

On the Overview page, check that the pull request's build passed. Hold your vote while the build fails. The developer follows the Troubleshooting table and queues the build again. The build you read can be older than the last push and still count. After a push that leaves the merge result as it was, which a merge of the integration branch into the branch often does, the server keeps the last build as the current one.

### Findings

Write each finding as a comment on the pull request. On the Files page, select the line, type in the box, and select Comment. Wait for the developer's answer or fix before you vote on a change that does not do what the work item asks, a trace comment that names the wrong requirement, or a failed build. A finding the developer can act on after the merge, such as the wording of a test case, goes as a comment with Approve with suggestions. See Vote. A push after your vote means you review the pull request again.

### Vote

Vote. Open Repos, then Pull requests, then the pull request. Select Approve at the top right, or the arrow beside it, then Approve with suggestions where you have comments the developer can act on after the merge. The kit counts those two votes alone as approvals. Wait for author and Reject are not approvals. Give your vote after the developer's last push, which is the merge of the integration branch into the branch. A vote given before the last push does not cover that push's changes, and the unit test audit reads it as `approval before the last push`.

The pull request's Overview page shows your vote beside your name, and the branch's required reviewer policy reads as met. After the pull request completes and the configuration management lead runs the loads, the unit test audit's `Approvers` column names you, with `team lead` or `project lead` in parentheses where your vote counted for the group.

## Database Change

Ask for a change to a database's tables or its data with a Feature on the server, so the DBA group makes the change and the kit can tie it to your request. A developer does this when a piece of work needs a table, a column, a key, or default data that the database does not have. You write the Feature on the server. A member of the DBA group writes the script, and the product owner approves your Feature first. Ask before you write the code that reads the change, so the DBA group scripts it while your code is reviewed.

This section needs the following.

- `Edit work items in this node` on the project's area, which lets you create a Feature. [Server Requirements](../../Reference/Server-Requirements.md) lists it under Permissions.
- The change you need, worked out with the DBA group where you are not sure. Description, below, lists what the DBA group needs.
- The database's name, and the table's name for a change to a table, from the DBA group. The configuration management lead writes the same name after `designs.` in the settings file, and that section's `designed` and `delivered` lines name the two databases made from it. A table's name is in the group's definition scripts under the database's folder in the repository.
- The id of the change your work is under, which is the Feature or the parentless Bug the code that reads the database change is made for. Branch And Pull Request says under Change Above Your Work Item how you find it.

### Feature

On the server, create the Feature. Open Boards, then Work items, select New Work Item, and choose Feature. Type a title that says what the database gains, such as `Record each order's region`.

### Change Request Fields

Leave the field for a customer change request's number and the field for its CR Type blank. A database change comes from the team, and the two blank fields tell a reader of the Feature so. The project administrator added both fields to the Feature's form and tells you their names as the form shows them. The form can group them under a heading of the project's own. The configuration management lead can also read both fields from the settings file's `intake.fields` section. The kit itself tells a customer's change from the team's own by the change request record `cm intake create` makes, and not by these fields.

### Description

Write the description. Give each item of this table on a line of its own, so the DBA group can script the change from the description alone.

| Item | What to write |
| --- | --- |
| Database | The database the change is in, by the name the DBA group gives it. The list at the start of Database Change says where the name comes from |
| Kind | Structure, for a table, a column, or a key, or data, for rows the database starts with |
| New table | For a table the database does not have, its name and what it is for |
| Columns | Each column to add or change, with the table it is in, its type, and whether it takes NULL |
| Existing rows | The value a column added to a table with rows gets in those rows |

### Link To The Change

Link the change your work is under to the Feature as a related work item, so the product owner and the DBA group open the change and its requirement file from your Feature. Select the Links tab on the Feature's form, select Add link, then Existing item, choose the link type `Related`, type the change's id, and select OK. The Links tab then lists the change under Related. The server keeps the link on the Links tab alone, so name the change there as well as in the description.

### Feature Approval

Save the Feature, and ask the product owner to approve it. A database change Feature takes its requirement file from the linked change, so the owner reads the description's items and the safety and security lines of that change's requirement file. See Product Owner on [Roles](../../Introduction/Roles.md). The product owner moves the Feature to the approved state. The settings file gives that state's name on the `approved_state` line of its `work_tracking` section. See Branch And Pull Request.

### Feature Id For The DBA Group

Give the DBA group the Feature's id, which is the number beside its title.

### Result Of The Request

The Feature's `State` box reads the approved state, and its Links tab lists the change your work is under, under Related. When the pull request of the DBA group member links it, the Feature's Development group lists the pull request.

### Database Script

Script an approved database change in the repository and bring it to the integration branch through a pull request that another member of the DBA group approves. A member of the DBA group does this for each database change a developer asks for. Keep each database file in the repository, so that the review covers it and the release's design audit reads it. Design Audit on [Database Designs](Database-Designs.md) explains the audit, which ties each change your script made to the Feature.

This section needs the following.

- The Feature's id, approved by the product owner.
- Membership of the DBA group on the server, and `Contribute`, `Create branch`, and `Contribute to pull requests` on the repository. [Server Requirements](../../Reference/Server-Requirements.md) lists them under Permissions. A credential for the push, with the variable your settings file's `token_variable` line names in place of `CM_TOKEN`. See Token For Git on [Server Connection](../../Troubleshooting/Server-Connection.md).
- A clone of the repository, and Git on your computer. Branch And Pull Request gives the branch, the push, and the link.
- The database's folder in the repository, `<scripts-folder>`. The configuration management lead chooses it, and the lead's settings file names it on the `folders` line of the database's `designs` section. The lead gives it to the project administrator too, whose branch policy for the DBA group covers it with the path filter `/<scripts-folder>/*`, which the server's Policies page and `cm pipeline policies` show. Where the lead has not written the section yet, read the folder from that filter, dropping its leading slash and its `/*`. Where the folder is still to be made, your first script makes it, and the policy covers the folder from then on.
- The branch policy that makes the DBA group a required reviewer of the database folders. The server's Policies page names it Automatically included reviewers, and `cm pipeline policies` names it `Required reviewers`. A project administrator adds it. See Review Policies on [Server Requirements](../../Reference/Server-Requirements.md).

### Branch

Make your branch from the integration branch. See Branch And Pull Request.

### Script

Write the change as a script under `<scripts-folder>`, in a file whose name ends `.sql`. For a structure change, write the `CREATE TABLE`, `ALTER TABLE`, or `DROP TABLE` statement, or change the table's definition script where the folder keeps one script for each table. For default data, change the data script. Build the change from the Feature's description. Start the file's name with the next number in the folder, so that name order is the order the folder's scripts run in. The group applies a release's scripts in that order. See Release Scripts on [Database Designs](Database-Designs.md). A script that adds a column is a file such as `<scripts-folder>/042-add-region.sql`, with the line `ALTER TABLE dbo.Orders ADD Region varchar(8) NULL;`. The audit ties the script to the Feature by the pull request's link, so name the file by its number and its change alone.

Where the folder lacks a definition script for the table the Feature changes, write that table's definition script in the same pull request and say so in the description. The audit then credits the table and its key to the Feature, along with the change it asked for. The folder's first definition scripts come in through a pull request too, since the branch's Work item linking policy requires a linked work item of each pull request. They come under the first change's Feature, or under a Feature of their own that a developer makes for them.

### Related Files

Where the folder keeps a script that builds the whole database, or a stored procedure or function the change touches, change those files too, with the tools you build them with. Keep them in the database's folder.

### Proof Of The Script

Prove the script on the design database before you commit it. Run it in a transaction you roll back, with the tool you run SQL in, such as SQL Server Management Studio or `sqlcmd`, and read the object it makes before the rollback. For the script that adds `Region`, the batch is this one.

```sql
BEGIN TRANSACTION;
ALTER TABLE dbo.Orders ADD Region varchar(8) NULL;
SELECT name FROM sys.columns WHERE object_id = OBJECT_ID('dbo.Orders') AND name = 'Region';
ROLLBACK TRANSACTION;
```

The query shows `Region`, and the rollback leaves the database as it was. Apply the script to neither database yet. A script applied before the merge puts a change into the design database that the integration branch does not have.

### Commit

Commit the files. `<message>` is a line that says what the change does.

PowerShell:

```powershell
git add <scripts-folder>
git commit -m "<message>"
```

Git Bash:

```bash
git add <scripts-folder>
git commit -m "<message>"
```

Git shows a line with your branch's name and the start of the commit's id, then the count of files changed.

### Pull Request

Push the branch, open the pull request into the integration branch, and link the Feature in the form's `Work items to link` box. See Branch And Pull Request. A branch named by the Feature's id gets its link from the build's link step.

Fill in the definition of done in the pull request's description. An item left open reads `definition of done items open` in the unit test audit.

| Item | What you write |
| --- | --- |
| Unit test evidence | The script's file as the plan, yourself as the person who ran it, the day of the proving run, and `pass`. The unit test audit reads the item as evidence |
| Feature, Story, or Bug linked under Work items | Checked, once the Feature is linked |
| Trace comments and artifacts in place | Checked. The item covers code changes, not a database script |
| Every pull request into the feature branch completed | Checked. The item covers code changes, not a database script |
| The integration branch merged into this branch | Checked, once you merged the integration branch into your branch before completion |

Under the change, name the Feature's items the script answers, such as its `Columns` and `Existing rows` items, so the reviewing member checks the script against them.

### Pull Request Approval

Have another member of the DBA group review and approve the pull request. See Review. The pull request's Reviewers list names the DBA group under Required, since the pull request changes a file under the database's folder. The approving member votes from an account other than yours. The pull request completes once that member, the team lead, and a project lead approve it, as for every pull request into the integration branch, and the branch's other policies pass, such as its build and the linked Feature.

Your own approval shows under Optional, beside your name, and the group policies count the other members' votes. Until another member approves, the DBA group's line under Required reads `0 of 1 approvals (creator excluded)`, and the Overview page reads `required reviewers must approve`. The page offers Set auto-complete in place of Complete. A completion asked for then fails with `The pull request needs to be approved by all required reviewers before it can be completed.` or `Required reviewers policy needs 1 approvals but it only has 0.`

![The pull request's Overview page, with the DBA group under Required at 0 of 1 approvals, creator excluded, and the author's own approval under Optional](../../../src/setup/examples/screenshots/pull-request-waiting-for-the-dba-group.png)

One person can be in the DBA group and in the team lead group or the project lead group. That person's one approval counts for each group they are in.

Where the DBA group's line reads approved after your own vote, the policy counts the author's vote. The Troubleshooting table has the row.

### Script On The Design Database

Apply the script to the design database once the pull request completes, with the tool you run SQL in. Where the configuration management lead is reading the databases at a tag, wait for the lead's word that the readings are kept. See Design Comparison on [Database Designs](Database-Designs.md). Then write a comment on the Feature that names the database and the script, and says at which commit you applied it and when. The delivered database takes the script with the release's others at the tag. See Release Scripts on [Database Designs](Database-Designs.md).

### Result Of The Script

The pull request's Reviewers list shows the DBA group's approval, and the pull request completes. The design database has the object the script makes, and the Feature has your comment. At the first release audited after this one, Design Audit on [Database Designs](Database-Designs.md) lists each change your script made with the Feature's id under `Requested by`, since the audit compares the delivered database's readings at two releases.

## Examples

On the development computer, a database change went through the project `Proto` on the evaluation server, whose repository `Proto` has the integration branch `DevMaster`. The settings file of the workspace `C:\cm\projects\proto-workspace` named the DBA group with the database's two folders, and the branch had the group's policy.

```toml
[[policies.required_reviewers]]
group = "DBA"
filename_patterns = ["/Planner/database/*", "/Viewer/database/*"]
```

The `designs.Planner` section named the folder `Planner/database` and the design database `PROTO_DESIGN`. Two accounts did the work, and both were members of the DBA group. `cm-lead` was the developer, the team lead, and the product owner, through each role's group. `ProjectLead` was the team lead and the project lead.

`cm-lead` created Feature 3752, `Keep each operator's range ring color`, with the description's items, and linked the change it serves, Feature 2121, as `Related`. As the product owner, `cm-lead` moved it to `Approved`. `cm-lead` then made the branch in the clone `C:\cm\projects\Proto` and wrote the script `Planner/database/004-add-range-ring-color.sql`, the folder's next number. The script adds `RangeRingColor`, `varchar(16)`, not null, with the default `Green` for the existing rows.

The proving run ran the script in a transaction on `PROTO_DESIGN` with `sqlcmd`. The query showed `RangeRingColor` before the rollback, and returned zero rows after it.

```text
PS C:\cm\projects\Proto> git checkout -b dba-3752-ring-color origin/DevMaster
Switched to a new branch 'dba-3752-ring-color'
branch 'dba-3752-ring-color' set up to track 'origin/DevMaster'.
PS C:\cm\projects\Proto> git add Planner/database
PS C:\cm\projects\Proto> git commit -m "Add the RangeRingColor column to OperatorDisplayPreference"
validate requirements....................................................Passed
validate test cases......................................................Passed
validate test procedures.................................................Passed
validate source code traces..............................................Passed
validate design elements.................................................Passed
[dba-3752-ring-color b620df5] Add the RangeRingColor column to OperatorDisplayPreference
 1 file changed, 6 insertions(+)
 create mode 100644 Planner/database/004-add-range-ring-color.sql
PS C:\cm\projects\Proto> git push -u origin dba-3752-ring-color
 * [new branch]      dba-3752-ring-color -> dba-3752-ring-color
```

The repository has ATC's commit check, so the commit needed ATC's commands on the path. The first commit, made in a terminal whose path lacked them, stopped with `Executable atc-lab not found` on each check. See Developer Computers on [ATC](../../Configuration/ATC.md).

`cm-lead` opened pull request 1490 into `DevMaster`, linked to Feature 3752, with the definition of done filled. The server added the DBA group, the team lead group, and the project lead group under Required. `cm-lead` approved the pull request. The DBA group's policy and the team lead group's policy still waited, each at `0 of 1 approvals (creator excluded)`.

![The pull request's Overview page, with the DBA group under Required at 0 of 1 approvals, creator excluded, and the author's own approval under Optional](../../../src/setup/examples/screenshots/pull-request-waiting-for-the-dba-group.png)

The page offered Set auto-complete in place of Complete. A completion asked of the server then was refused.

```text
The pull request needs to be approved by all required reviewers before it can be completed.
```

`ProjectLead` approved. The one vote counted for the DBA group, the team lead group, and the project lead group. Each policy then read approved, and the pull request completed as a squash, as commit `c632d246` on `DevMaster`. `cm-lead` applied the script to `PROTO_DESIGN` and wrote a comment on the Feature that names the database, the script, and the commit.

The DBA group's policy on `DevMaster` has `Allow requestors to approve their own changes` cleared, and `cm pipeline policies` reads it `present`.

The required reviewer policies of the project `CM-System` were made with the option selected, and `cm pipeline policies` read each `different`.

```text
CM-System         Required reviewers Team Leads              different  creatorVoteCounts true on the server, false in the settings file
```

The option was cleared on each, and the check read each `present` and exited 0. The Troubleshooting table has the steps.

## Troubleshooting

| Message or problem | Cause | Fix |
| --- | --- | --- |
| The Search box at the top of the page returns zero results for a work item's id | The server's search extension is not set up | Type the id in the Filter by keyword box above the list of work items |
| `TF402455: Pushes to this branch are not permitted; you must use a pull request to update this branch.`, at the push | A blocking branch policy, such as a build policy whose scope is every branch of the repository, covers the branch you pushed to. The server refuses a push to a branch under such a policy, and accepts a push that makes a branch | Tell the project administrator, who narrows the policy to the integration branch. Until then, push your commits as a branch of your own. Open a pull request from it into the feature branch and complete that. Then open the pull request into the integration branch from the feature branch |
| `Branch <name> names no work item` | The pull request lacks a link to a work item under a change | Add the link, then select Re-queue beside the build on the pull request. See Branch And Pull Request. |
| `<id> is a <type>; its change is <change-id>; link the pull request by hand` | The source branch is named by the id of a Story, a Task, or a Bug under a Feature, and the pull request lacks a link | Add the link by hand, then select Re-queue beside the build |
| `refused the credential (401)` | The pipeline's token expired. Each pull request's build fails until it is replaced | Tell the pipeline engineer |
| The build waits and does not start | The build agent is offline | Tell the pipeline engineer |
| `A description for a pull request must not be longer than 4000 characters.`, when the pull request is created or its description saved | The description is over the server's limit | Shorten it. Keep the definition of done and the unit test evidence item, and put the long account of the change in the commit messages |
| `Branch <name> names no work item`, after the link is added | The linked work item's parents end before they reach a Feature, and the item is other than a parentless Bug | Link the pull request to a work item under the change, or give the work item its parent on the server. Where the project files its changes as work items of a type of its own, each needs a Feature, which the requirements developer makes and [Server Requirements](../../Reference/Server-Requirements.md) says under Work Items. See Change Request Export on [Change Requests](Change-Requests.md). Ask the configuration management lead whether the Feature for yours is made |
| `team lead approval missing`, or `project lead approval missing` | The group's members are still to approve the pull request, the voter opened the pull request, or the group's name on the server is not the one the settings file names | A member of the group reads the merged work, and the configuration management lead notes it. See Unit Test Audit on [Change Control](Change-Control.md). Where you are in the group and your vote did not count, have the configuration management lead check the group's name in the settings file |
| `approval before the last push` | The developer pushed after you approved | Read the changes of the last push, and have the lead note it |
| `self-approved`, or `no approval` | The one approval is the developer's own, or the pull request completed before a reviewer approved | Another person reads the merged work, and the lead notes it |
| `definition of done items open` | An item in the description was left unchecked | Ask the developer why, and have the lead note it |
| `unit test evidence missing` | The evidence item was not filled, or was checked with a value still in angle brackets | Ask the developer for the unit test plan and its run, and have the lead note it |
| Your vote is not offered, or the server refuses it | You lack `Contribute to pull requests` on the repository | Have the project administrator give it |
| The group's line stays at 0 approvals after your vote, and you are in the group | You voted before the project administrator added you to the group. The server records the groups a vote counts for when the vote is given | Select `Reset feedback` in the vote menu and vote again. A push after your vote resets it for you, and the fresh vote counts for your groups |
| The configuration management lead's branch check, `cm change list`, lists the pull request's commits as `unapproved` | The product owner has not approved the Feature | Have the product owner approve it. The lead's next loads read the approval |
| The DBA group asks what a column's type is, or what existing rows take | The description lacks an item of the table | Add the item to the description |
| The product owner or the DBA group asks which change the database change serves | The Feature names the change in its description and not under Links | Add the related link. See Database Change. |
| The DBA group reads another name for the database than the description gives | The description's `Database` item has a name taken from a folder or a component, and not the name the DBA group gave | Ask the DBA group for the name and correct the item before the group scripts the change |
| `The pull request needs to be approved by all required reviewers before it can be completed.` | The DBA group's members are still to approve it | Have a member of the DBA group approve it |
| `Required reviewers policy needs 1 approvals but it only has 0.`, at Complete | The group's approval waits for a member other than the author. The Reviewers list reads `0 of 1 approvals (creator excluded)` beside the group | Have another member of the group approve it |
| The DBA group's line reads approved after the author's own vote, and `cm pipeline policies` reads `different` with `creatorVoteCounts true on the server` | The required reviewer policy has `Allow requestors to approve their own changes` selected, so the author's vote counts for the group | Have a project administrator open the repository's Policies page for the integration branch, select the group under Automatically included reviewers, clear `Allow requestors to approve their own changes`, and select Save. The check then reads `present` |
| The DBA group is not among the reviewers | The branch policy does not cover the folder, or the file is outside it | Have a project administrator add the folder to the policy, or move the script into the database's folder |
| The pull request's build fails before its first step, since the branch lacks the pipeline definition file | The pull request that brings the pipeline's definition file to the integration branch is open, so a branch cut from the integration branch lacks the pipeline file and the reviewer may not vote. See [Pipelines](../../Configuration/Pipelines.md). | Merge that pull request's branch into yours, name its commit in your pull request's description, and push again. Merge the integration branch into your branch once more before your pull request completes |
| The audit reads your change `not requested` | The pull request does not link the Feature, or the script is outside the folders the audit reads | Link the Feature, or move the script, and audit again. See Branch And Pull Request. |
