# Development

You are a developer. This guide follows one piece of work from the change that asks for it to the build of the integration branch, and says what you do at each point and who to go to when a build stops. You work on the server and in your clone, and the configuration management lead runs the kit's commands. The kit reads what you leave on the server. Each point links the section that has its commands.

## Developer Work

### Change Arrival

Your work starts from a change. A change is a Feature, or a Bug whose Parent field is blank.

A customer's change request arrives as an export from the customer's tracker. The requirements developer converts it, and the kit makes a Feature for it on the server and a branch named by the Feature's id. A problem the team finds itself is filed as a Bug.

The product owner approves a change by moving it into the approved state on the server. That move is the team's approval, which says the change is ready to work, and the server records who made it and when. A customer's change request was approved by the customer's board before it arrived. The team then splits the Feature into Stories, Tasks, and Bugs, and you work one of those. Your work item is under the Feature, so the Feature is its change.

The requirements developer tells you of the change, and gives you the Feature's id, which is also its branch's name. The same person gives you the path and the branch of the requirement file. See the rows Feature and feature branch, and Requirement files, on [Exchanges](../../Reference/Exchanges.md). Your team lead gives you the Story, Task, or Bug under the Feature that you work. A Feature made from a change request has the request's Description section as its description. Read the request's whole text in the requirement file or in the export document.

Before you start, check that the Feature above your work item is approved. Pull Request shows under Change Above Your Work Item how you reach the Feature from it on the server and read its state and its approval. The configuration management lead can find the change with `cm change show <work-item>`, and read its state with `cm change show <change-id>`. `<work-item>` is your work item's id, and `<change-id>` is the id of the change above it. See [Questions](../../Reference/Questions.md).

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

Pull Request gives the commands for a branch of your own and for the pull request.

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

Where the requirement file for your change is on the requirements developer's branch and that branch's pull request has yet to complete, ATC Files says under Requirement File On Another Branch when to merge that branch too.

A branch of your own that you make from the integration branch starts with that branch's commits, so it has that branch's work from the start. Pull Request gives that command.

### Finished Work

A piece of work is done when the rows of this table are true.

| Condition | Checked by |
| --- | --- |
| The change above your work item is approved | The gate, in a build of the integration branch, and the branch check |
| The code has its trace comments, and the change has its ATC files | ATC, on your workstation and in the pull request's build. ATC Files says which files a change needs |
| The change's requirement field names the change's requirement and your low level requirements, as ATC spells them | The trace reports of a release, which the configuration management lead produces. ATC Files says under Requirement Field how you fill the field |
| The definition of done in the pull request's description is filled, with its unit test evidence item | The unit test audit, which the configuration management lead runs. Pull Request gives the item's form under Definition Of Done |
| The unit tests are in the same pull request as the code they test | The reviewers, on the Files page of the pull request. ATC's quality gates check that the tests pass, and, where the settings file names ATC's evidence store, the unit test audit shows the configuration management lead each pull request's ATC result |
| The pull request into the integration branch is linked to your work item | The link step in the pull request's build, and the server's policy on linked work items |
| A person other than you approved the pull request | The server's reviewer policy, and the peer review report |
| The pull request's build passed | The server's build policy |
| The pull request is completed | The branch check, which then lists your commits with the change's id and the status `authorized` |

A repository can lack the place or the build step a unit test needs. Write the ATC files of the change all the same, the test procedure among them, and say in the pull request's description what is missing and why. ATC Files says under Test And Test Procedure what the reviewer and the reports then show.

| What is missing | What you do with the test | Unit test evidence item |
| --- | --- | --- |
| The repository's test project. Your computer has the language's compiler | Write the test as a program of its own, build it, and run it | Write the run |
| The repository's test project, and the language's compiler on your computer | Write the test procedure alone | Leave it unchecked, with the reason in it |
| The repository's build step that runs the tests | Write the test | Leave it unchecked, with the reason in it |

Pull Request gives the item's form for each case under Definition Of Done.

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

Pull Request shows how to add the link to a pull request that is open already.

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
| The link step ends with `Branch <name> names no work item` | The pull request lacks a link to a work item under a change | You. Add the link, then select Re-queue beside the build. See Pull Request. |
| The link step ends with `<id> is a <type>; its change is <change-id>; link the pull request by hand` | Your branch is named by the id of a Story, a Task, or a Bug under a Feature, and the pull request lacks a link | You. Add the link and select Re-queue |
| A step ends with `refused the credential (401)` | The pipeline's token expired. Each pull request's build fails until it is replaced | The pipeline engineer |
| The build waits and does not start | The build agent is offline | The pipeline engineer |
| An ATC step fails | A quality gate failed, or a trace comment or an ATC file has a fault | You. Failed Run on [Change Control](../../Troubleshooting/Change-Control.md) says how to read the result and fix it |
| The build passed and the server still refuses to complete the pull request | A branch policy is unmet, such as the approvals or the linked work item | You for the link, and the reviewers for the approvals |
| A build of the integration branch fails at `Stop the build when the change is not approved` after your pull request was completed | The gate flagged a commit. The build engineer reads the commit's status in the log and sends it on | The table below says who, by status |

In the rows about the link step, `<name>` is the branch's name, `<id>` is the work item's id, `<type>` is its type, and `<change-id>` is the id of the change above it. The line reads `its change is none` where the work item's parents end before a Feature or a parentless Bug.

| Status of your commit | Meaning | Who acts |
| --- | --- | --- |
| `unapproved` | The change above your work item is still to be approved, or its approval was withdrawn | The product owner, who approves the change on the server |
| `unlinked` | Your pull request lacks a link to a work item under a change | You. Add the link to the completed pull request. See Pull Request. |
| `bypassed` | The pull request was completed with the branch policies bypassed, and the change behind it is still to be approved | You for a missing link, then the product owner for the approval |
| `unauthorized` | The commit was pushed straight to the integration branch, outside a pull request | The configuration management lead, who takes it to the chief engineer |

A flagged commit stays on the branch, so the builds of the branch stay stopped until its cause is fixed or the chief engineer accepts the commit. Stopped Builds on [Change Control](../../Troubleshooting/Change-Control.md) is the build engineer's section for this.

The unit test audit reads each completed pull request after the fact, and the configuration management lead brings you the findings you act on.

| Finding of the unit test audit | What you do |
| --- | --- |
| `no change linked` | Add the link to the completed pull request. See Pull Request. |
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
| Make your branch, open the pull request, and link it | Pull Request |
| Ask for a change to a database | Database Change |
| Write the trace comments and the ATC files | ATC Files |
| Run the build's ATC checks on your computer before you push | Failed Run on [Change Control](../../Troubleshooting/Change-Control.md), under Build Checks |
| Add a link the build did not add | Pull Request |
| Fix a commit ATC refused, or a failed ATC run | Refused Commit and Failed Run on [Change Control](../../Troubleshooting/Change-Control.md) |
| Ask for a shared service, such as a build agent | Service Request on [Shared Services](Shared-Services.md) |

Change Rule on [Concepts](Concepts.md) explains how the kit gets from a commit to its change, and ATC Runs on [Change Control](Change-Control.md) says what ATC does and what the kit does. [Questions](../../Reference/Questions.md) lists the questions the configuration management lead can answer for you. [Exchanges](../../Reference/Exchanges.md) lists what passes between you and the other roles, and [Roles](../../Introduction/Roles.md) has a section for each of them.

## ATC Files

Write the files ATC reads for one change, from the requirement to the commit. A developer does this for each change that alters code, on the branch the change is worked on. You write a low level requirement, a comment in the code that names it, a test case, and a test procedure, and you check each one as you go. [ATC Artifacts](../../Reference/ATC-Artifacts.md) has the full form of each file, and [Trace Comments](../../Reference/Trace-Comments.md) the full rules for the comment. Pull Request covers the branch and the pull request.

This section needs the following.

- ATC and the commit check on your computer, and a terminal at the top of your clone, where `atc_config.yaml` is. Developer Computers on [ATC](../../Configuration/ATC.md) gets you there. In a terminal you opened after the setup, set the path again, unless you ran the command under Account Path on [ATC](../../Configuration/ATC.md), which keeps the path for your account. See After A Restart on [ATC](../../Configuration/ATC.md).
- Your branch checked out. Developer Work gives the commands under Branch Checkout.
- The change request's number, such as `CR1001`. It is the customer's number for the request, and the product owner or the requirements developer can give it to you. Where ATC's conversion wrote the change's requirement file, the file is named by the number, so the number finds you that file. The kit ties your files to the change by the pull request's link to your work item, so the kit finds the change through that link. Write it at the start of your commit message, for a reader, as the commit step does. Write it in a file's name or in an identifier where your repository's names have it there, and in a folder that is yet to have ATC files. See Repository Conventions.
- The identifier of the requirement your work comes under. That requirement is in a file whose name ends in `.req.md`, in a folder `atc_config.yaml` names for requirements. ATC writes the file from the change request's export, and the requirements developer runs that conversion. The examples use the high level requirement `CR1001-HLR-1`. When those folders lack a requirement for your change, the file is still on the requirements developer's branch, and Requirement File On Another Branch says what to do. ATC refuses a low level requirement whose parent is missing from the requirement files.
- The folder for each type of file. Open `atc_config.yaml` and look under `adaption`, then under `requirements`, `source_code`, `test_cases`, and `test_procedures`, for the lines named `directory_paths`. The examples use the folders `atc_config.yaml` names in the sample repository. ATC reads the folders those lines name, with the folders inside them, alone. Code in another folder stays out of the trace, also where a file of the same name is in a folder ATC reads. Work in the copy that is in the folder `directory_paths` names. A repository can have a second copy of a source file outside those folders, such as one at the top of the repository. ATC passes over that copy. Whether the two copies are kept the same is your team's rule, so ask your team lead. Where you changed one copy and left the other as it was, say so in the pull request's description, so the reviewer knows.
- The form your repository's test procedures have. Under `adaption`, `test_procedures` in `atc_config.yaml`, look at the `plugin_id` of each entry. A plugin is ATC's word for the part of ATC that reads one format of file, and the `plugin_id` line names it. With `test_procedures_source_comments`, the procedures are comments in the test source, and the entry's `directory_paths` line is the folder of the test source. The steps on this page show that form. With `test_procedures_json`, a procedure is a file of its own whose name ends in `.tpw.json`, and Test And Test Procedure says what differs.

### Low Level Requirement

Write the low level requirement, in the folder for low level requirements. First choose its file.

- A file in that folder whose requirements name the same requirement after `Trace Parent` as yours does, for the component you are changing. Add your requirement at its end.
- A file of your own beside the others, named as they are named, such as for the component and the feature your change adds. Make it in a folder that lacks a file of the first kind. A file for the same component whose requirements name another parent is not the file to add to.

ATC reads the requirement the same way from both and ties it to the rest by its identifier. So the choice changes one thing, which is where a reviewer finds the requirement.

This page makes a file and names it for the change request, as in `low_level_requirements/CR1001.req.md`. It starts the identifier with the change request's number. Name the requirement above yours after `Trace Parent`.

```markdown
# CR1001 Low Level Requirements

## Low Level Requirements

### Low Level Requirement (CR1001-LLR-1)

- `Name` Threat level comparison
- `Software Level` D
- `Safety Relevant` No
- `Security Relevant` No
- `Verification Method` Test
- `Relations`
  - `Trace Parent` CR1001-HLR-1
- `Body` The route filter shall drop a route whose threat level exceeds the selected level.
```

To add the requirement to a file that is there, leave out the first two headings. Write the lines from `### Low Level Requirement` down under the file's last requirement, with a blank line above them.

Give `Software Level` the letter the requirement above has, or a letter nearer A. ATC refuses a level lower than the parent's.

Where the neighboring requirements write the parent as a link, write yours the same way. ATC reads the parent's identifier from the end of the link's target. See Parent Links on [ATC Artifacts](../../Reference/ATC-Artifacts.md).

### Requirements Check

Check the requirements.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -p 1 adapt -t requirements
```

Git Bash:

```bash
atc-lab -c atc_config.yaml -p 1 adapt -t requirements
```

ATC shows a line for each folder and file it reads. The command exits 0, and near the end of its output is the line `All requirements were validated successfully!`. ATC shows that line once for each entry under `adaption`, `requirements` in `atc_config.yaml`. A repository with an entry for its high level requirements and an entry for its low level requirements shows it twice. Where the command shows a line with `ERROR`, it exits 1. Correct what the line names and run the command again.

Near the top of its output, ATC shows a line with `Branch:` and a name, as in `Branch: main`. ATC takes that name from `atc_config.yaml`, in place of Git. It shows the `branch` line under `command_data`, and `main` where the file leaves that line out. So this check and the checks after it on this page can show `Branch: main` while you are on another branch. Each check reads the files in your folder whichever name it shows. Failed Run says more under Build Checks.

Once the check passes, write the identifier in the change's requirement field, with the change's requirement before it. See Requirement Field.

### Requirement Field

Your work item can have a field that names the requirements the work is done against. The kit's trace reports read a change's requirements from that field. Requirement Field on [Trace Reports](Trace-Reports.md) says how the configuration management lead finds the field.

Fill the field once you have written the low level requirement. Open the change on the server. Write the change's requirement and each low level requirement you wrote in the field, as ATC spells them. Put a comma or a semicolon between two, such as `CR1001-HLR-1; CR1001-LLR-1`, and save. The traceability matrix lists a change whose field is blank under `Changes That Name No Requirement`.

### Code And Trace Comment

Write the code, and put a trace comment round it. The start comment and the end comment name the low level requirement. Put them inside the function, under its first line, or round the whole function where your repository's other trace comments are there.

```csharp
namespace Planner
{
    public class RouteFilter
    {
        public bool Keep(int routeLevel, int selectedLevel)
        {
            /// @RequirementSourceStart CR1001-LLR-1
            return routeLevel <= selectedLevel;
            /// @RequirementSourceEnd CR1001-LLR-1
        }
    }
}
```

### Trace Comments Check

Check the trace comments.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -p 1 adapt -t source_code
```

Git Bash:

```bash
atc-lab -c atc_config.yaml -p 1 adapt -t source_code
```

The command exits 0, and its output has the line `All source code traces were validated successfully!!`.

### Test Case

Write the test case, in a file in the folder for test cases, such as `test_cases/CR1001.tc.md`. Name the low level requirement after `Requirement`. Where your repository lists tags for test cases, add a line such as `` - `Tags` planning `` under `Name`, with a tag from the list. The paragraphs under the example say how to choose what goes in its tables.

```markdown
# CR1001 Test Cases

## Test Case (CR1001-TC-1)

### Summary

- `Relations`
  - `Requirement` CR1001-LLR-1
- `Name` Route filter threshold
- `Purpose` Verify the filter drops a route above the selected threat level.
- `Assumptions` The planner is loaded with one route.
- `Constraints` None
- `Testing Method` Requirements based unit test
- `Pass/Fail Criteria` Expected outputs match.

### Equivalence Class Partitions

#### Inputs

| Name          | Equivalence Class | Description        |
| ------------- | ----------------- | ------------------ |
| routeLevel    | 3                 | Route threat level |
|               | 2                 |                    |
| selectedLevel | 2                 | Selected level     |

#### Expected Outputs

| Name | Equivalence Class | Description |
| ---- | ----------------- | ----------- |
| keep | F                 |             |
|      | T                 |             |

### Sub-Cases Table

- `Condition` keep = routeLevel <= selectedLevel
- `Inputs`
  - routeLevel
  - selectedLevel
- `Expected Outputs`
  - keep
- `Preconditions` One route loaded.
- `Objectives` Verify the comparison at and above the boundary.
- `Pass/Fail Criteria` The table's expected output matches.

| routeLevel | selectedLevel | keep | Sub Case Labels              | Notes           | Sub-Case ID     |
| ---------- | ------------- | ---- | ---------------------------- | --------------- | --------------- |
| 3 (T)      | 2 (T)         | F    | NORMAL_RANGE_BOUNDARY_VALUES | Above the level | CR1001-TC-1-SC1 |
| 2 (T)      | 2 (T)         | T    | NORMAL_RANGE_BOUNDARY_VALUES | At the level    | CR1001-TC-1-SC2 |
```

The inputs table lists the values your sub-cases use for each input, under `Equivalence Class`. ATC's documents use that term for a part of an input's possible values that the code handles one way. One value from such a part stands for the rest of it, so a test case needs one sub-case for each part and not one for each value. The example's requirement drops a route above the selected level. So the example has one route level above the selected level and one at it, which is the boundary between the two parts. The expected outputs table lists the values of each output the same way.

An input that is text, such as a key or a status, is written the same way. Write one line in the table for each value a sub-case uses. [ATC Artifacts](../../Reference/ATC-Artifacts.md) has a whole test case for such an input, under Equivalence Classes.

Give each sub-case a row, with a value for each input and each expected output, a label, and an identifier of its own. Write a value as the inputs table or the expected outputs table has it, since ATC compares the two as text. The label under `Sub Case Labels` says what kind of test the sub-case is, in ATC's own words. A label that starts `NORMAL_RANGE` is for a sub-case that tests normal inputs and conditions, and one that starts `ROBUSTNESS` is for one that tests abnormal inputs and conditions. ATC Artifacts lists the labels with ATC's meaning for each, under Sub-Case Labels.

The `Condition` line above the rows is required. ATC's documents call it the boolean equation that says how the inputs are evaluated to give the outputs. ATC refuses a table that lacks the `Condition` line and accepts any words after it, so write the rule your sub-cases test.

In a sub-case's row, a value has a letter in parentheses after it, as in `3 (T)`. ATC calls the letter a truth value, and this manual calls the letter with its parentheses a truth marker.

| Marker | Meaning |
| --- | --- |
| `(T)` | True. ATC's own documents give `10.0 (T)` as a value that makes its equivalence class `> 9.9` true |
| `(F)` | False |
| `(X)` | A third marker ATC accepts, which its source calls an indeterminate state |

ATC checks that a marker is there, and accepts either one. A value that is itself `T` or `F` stands as its own marker. A number or other text needs one, in an input column and in an expected output column, so an expected output of 2 is written `2 (T)`.

### Test Cases Check

Check the test cases.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -p 1 adapt -t test_cases
```

Git Bash:

```bash
atc-lab -c atc_config.yaml -p 1 adapt -t test_cases
```

The command exits 0, and its output has the line `All Test Cases were validated successfully!`.

### Test And Test Procedure

Write the test, and put the test procedure above the test method as comments. Give `@procedureId` the test method's own name. ATC ties the test's result to the procedure by that name, and `atc-lab` stops the commit check and the build on a procedure named otherwise. See Repository Conventions. Name the test case after `@testCaseId` and each sub-case the test covers after `@subCase`. The lines at the top of the file that start with `@global` give the values each procedure in the file has, so a test file that has them already needs the lines above the method only.

```csharp
/// @globalTestType RBUT
/// @globalFormalTestEnvRationale Unit tests run on the build agent only.
/// @globalFormalTestEnvs DTE
/// @globalSupportedTestEnvs DTE
/// @globalAssumptions The route list is loaded from a fixture.
/// @globalConstraints None
/// @globalIsAutomated True
/// @globalSupportedSoftwareConfigs DTE
/// @globalSupportedAssets LINUX
namespace Planner.Tests
{
    public class RouteFilterTests
    {
        /// @procedureId FiltersAtTheBoundary
        /// @testCaseId CR1001-TC-1
        /// @subCase CR1001-TC-1-SC1
        /// @subCase CR1001-TC-1-SC2
        /// @testStep Keep a route at the selected level and drop one above it.
        public void FiltersAtTheBoundary() { }
    }
}
```

The example's test method has the comments alone, to show them. Yours has the test in it.

Where your repository has its procedures in `.tpw.json` files, write the test in the test source with these comments left out, and write the procedure as a file in the folder `atc_config.yaml` names for test procedures. [ATC Artifacts](../../Reference/ATC-Artifacts.md) has an example of the file and its rules under Test Procedure Files. Give `procedureId` the test method's name there too, also where the folder's other procedure files have identifiers of another form, since ATC ties a result to a procedure by that name alone.

Your own build runs the tests, in a step the pipeline engineer adds to the pull request build. See [ATC](../../Configuration/ATC.md). Ask your team lead how the team runs its tests on a workstation, since each team runs them its own way.

A repository can have procedure files and lack a test project, so the test is yet to have a place to go. Write the procedure all the same, with the steps the test is to do. ATC writes the path after `globalScriptFileSourcePath` into its record of the procedure and leaves the file unopened, so the check passes on a path to a file that is still to be written. Ask your team lead where the team's unit tests are to be kept.

Then write the test as far as your computer lets you, and say in the pull request's description what you did and why, so the reviewer knows what to look for on the Files page.

| Your computer has | What you do | Unit test evidence item |
| --- | --- | --- |
| The language's compiler | Write the test as a program of its own at the path the procedure's `globalScriptFileSourcePath` line names. Build it against the code it tests and run it. Commit the test's source and not the program you built, and say in the description how you built and ran it | Write the run. See Pull Request. |
| A computer that lacks a compiler, or a tool that runs the tests | Write the test where you can, or the procedure alone | Leave it unchecked, with the reason in it. See Pull Request. |

Until a build runs the test, the configuration management lead's test trace shows the procedure's result as `UNSPECIFIED` or blank, and shows the requirement as `failing`. ATC Runs on [Change Control](Change-Control.md) says why under Run Result. The build runs the test once the pipeline engineer adds a test step to the build. See ATC Pipeline on [ATC](../../Configuration/ATC.md).

### Test Procedures Check

Check the test procedures.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -p 1 adapt -t test_procedures
```

Git Bash:

```bash
atc-lab -c atc_config.yaml -p 1 adapt -t test_procedures
```

The command exits 0, and its output has the line `All Test Procedures were validated successfully!!`. Above it is a line such as `Extracted 1 test procedures from 1 source files`, which counts the test files with a procedure in them. For procedures in files of their own the line reads `Extracted 1 test procedures from 1 .tpw.json files`. A count that leaves your file out means ATC does not read the folder the file is in.

### Test Done By Hand

A test a person does, with no automated test to run it, traces through a manual verification. It records that the requirement was verified by demonstration, inspection, or analysis, with the steps and the result. It needs no test code and no trace comment.

Write the manual verification in a file in the folder for manual verifications, such as `manual_verifications/CR1001.ver.md`. Name the requirement after `Requirement`, and write the steps you did and the result after `Pass / Fail`.

```markdown
# CR1001 Manual Verifications

## Verification (CR1001-VER-1)

- `Name` Route filter demonstration
- `Verification Method` Demonstration
- `Purpose` Demonstrate the filter on the planning workstation.
- `Relations`
  - `Requirement` CR1001-HLR-1
- `Environment`
  - Planning workstation with the release candidate installed.
- `Acceptance Criteria` A route above the selected level is not offered.
- `Pass / Fail` PASS
- `Step Performed`
  - Load a route above the selected level.
  - Open the route list.
  - Confirm the route is not listed.
- `Verification Date` 09/23/2026
```

`Verification Method` is `Demonstration`, `Inspection`, or `Analysis`. [ATC Artifacts](../../Reference/ATC-Artifacts.md) gives the file's rules under Manual Verifications.

A test case your team keeps in a Word document traces only once it is in a test case file. Write a test case for it with the requirement, the purpose, and the pass and fail criteria from the document. See Test Case. Then record each run of it by hand in a manual verification.

Check the manual verifications.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -p 1 adapt -t manual_verifications
```

Git Bash:

```bash
atc-lab -c atc_config.yaml -p 1 adapt -t manual_verifications
```

The command exits 0.

The configuration management lead's test trace shows `yes` under `By hand` for the requirement. Its state still comes from its automated tests alone: `unverified` where no test case names it, and `failing` where a test case names it and no build has run a test for it. See Test Trace on [Reports](../../Reference/Reports.md).

### Commit

Stage the files and commit. The folder names here are the ones this page uses, so type your repository's own folders in their place. Where you made `.pre-commit-config.yaml` or changed `.gitignore` during the setup, name those files in the first command too, as in `git add .gitignore .pre-commit-config.yaml low_level_requirements source_code test_cases tests`.

PowerShell:

```powershell
git add low_level_requirements source_code test_cases tests
git commit -m "CR1001: drop a route above the selected threat level"
```

Git Bash:

```bash
git add low_level_requirements source_code test_cases tests
git commit -m "CR1001: drop a route above the selected threat level"
```

Git runs the checks, then records the commit.

```text
validate requirements....................................................Passed
validate test cases......................................................Passed
validate test procedures.................................................Passed
validate source code traces..............................................Passed
[<branch> 7a43e11] CR1001: drop a route above the selected threat level
 4 files changed, 95 insertions(+)
 create mode 100644 low_level_requirements/CR1001.req.md
 create mode 100644 source_code/RouteFilter.cs
 create mode 100644 test_cases/CR1001.tc.md
 create mode 100644 tests/RouteFilterTests.cs
```

The brackets have your branch's name and the first characters of the commit's id. Git shows a `create mode` line for each file the commit adds, so a commit with `.pre-commit-config.yaml` in it has a line for that file too, and a higher count of files.

Where a check shows `Failed`, Git stops before the commit. Refused Commit on [Change Control](../../Troubleshooting/Change-Control.md) shows how to find the message, and the tables under Troubleshooting list each message with its fix.

### Trace Lists

Each check before this one in this section reads one type of file at a time. They accept a name that is missing from the other types of file, such as a trace comment with a mistyped requirement. To see that your files are tied to each other, build the trace on your computer and read ATC's lists. The first command reads each type of file and writes the trace under the build name `local`.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -i local --pipeline_id 1 metrics -t trace_metrics
```

Git Bash:

```bash
atc-lab -c atc_config.yaml -i local --pipeline_id 1 metrics -t trace_metrics
```

The command shows a line for each folder and file it reads, and ends with exit code 0. Among its lines are some marked `WARNING` that start `There appear to be no plugins configured for`, each with the name of a type of artifact, and each with the line `No plugin instances are configured.` under it. They are normal. Each one names a type of file that `atc_config.yaml` leaves out, and ATC goes on past it.

Then show the requirements with the code that implements them.

PowerShell:

```powershell
(Get-Content atc_output\*\local\exports\atc\TRACE_METRICS\*-implementation.imp.tm.export.json | ConvertFrom-Json) | Select-Object requirement_id, status, source_function, source_start_line | Format-Table
```

Git Bash:

```bash
python3 -c "import json, glob
for f in glob.glob('atc_output/*/local/exports/atc/TRACE_METRICS/*-implementation.imp.tm.export.json'):
    for r in json.load(open(f)):
        print(r['requirement_id'], r['status'], r['source_function'], r['source_start_line'])"
```

Your low level requirement reads `POPULATED`, with the function your trace comment is in. PowerShell shows a table, and Bash shows the same values with spaces between them.

```text
requirement_id status      source_function source_start_line
-------------- ------      --------------- -----------------
CR1001-HLR-1   UNPOPULATED                                 0
CR1001-LLR-1   POPULATED   Keep                            8
```

The list has a row for each requirement in the repository, so it has rows for other people's requirements too. Find the rows with your identifiers, and leave the others as they are, whatever they read.

| Row | Meaning |
| --- | --- |
| A high level requirement reads `UNPOPULATED` | It reads this way by design, since trace comments name the low level requirements under it |
| A row with a blank identifier reads `UNPOPULATED`, with a blank function and line 0 | The row is a design element, which is traced through the requirements it names. A repository with design elements has such a row, often the last one, and the row is information alone |
| A row reads `ORPHAN` | A trace comment names an identifier missing from the requirement files. Where the comment is yours, correct its identifier |
| Your low level requirement reads `UNPOPULATED` | Each trace comment names another identifier. Correct the identifier in your start comment and your end comment |
| A `POPULATED` row's function is the name of a call or a constructor inside the block | `function_regex` matched that line. See Function Name on [Trace Comments](../../Reference/Trace-Comments.md). Where the trace is yours, move the call out of the block or close the block above it. Where it is another change's, leave the row and tell the team lead |

Then show the requirements with their tests.

PowerShell:

```powershell
(Get-Content atc_output\*\local\exports\atc\TRACE_METRICS\*-verification.ver.tm.export.json | ConvertFrom-Json) | Select-Object requirement_id, test_case_id, sub_case_id, test_procedure_id, @{n="status";e={$_.flags.status}} | Format-Table
```

Git Bash:

```bash
python3 -c "import json, glob
for f in glob.glob('atc_output/*/local/exports/atc/TRACE_METRICS/*-verification.ver.tm.export.json'):
    for r in json.load(open(f)):
        print(r['requirement_id'], r['test_case_id'], r['sub_case_id'], r['test_procedure_id'], r['flags']['status'])"
```

Your low level requirement has a row for each sub-case, with the test case and the test procedure, and reads `POPULATED`. This list too has rows for the requirements of other people's work. A requirement of theirs that reads `UNVERIFIED` is theirs to settle.

```text
requirement_id test_case_id sub_case_id     test_procedure_id    status
-------------- ------------ -----------     -----------------    ------
CR1001-HLR-1                                                     UNVERIFIED
CR1001-LLR-1   CR1001-TC-1  CR1001-TC-1-SC1 FiltersAtTheBoundary POPULATED
CR1001-LLR-1   CR1001-TC-1  CR1001-TC-1-SC2 FiltersAtTheBoundary POPULATED
```

| Row | Meaning |
| --- | --- |
| A requirement reads `UNVERIFIED`, with its test case, sub-case, and procedure blank | Each test case names another requirement. A high level requirement reads this way where the test cases name the low level requirements under it, as `CR1001-HLR-1` does above. Where the row is your low level requirement, write its test case, or correct the line after `Requirement` in the test case you wrote |
| A row with its requirement and test case blank reads `UNVERIFIED` | The row is a design element that each test case passes over. A repository with design elements has such a row for each one, and the row is yours to act on only where your change wrote the design element |
| The requirement reads `UNVERIFIED`, with its test case blank, and other rows read `ORPHAN` with your test case | The test case names an identifier missing from the requirement files. Correct the line after `Requirement` |
| The requirement has its test case and sub-case, a blank `test_procedure_id`, and reads `UNVERIFIED` | The procedure names another test case or another sub-case. Correct the lines after `@testCaseId` and `@subCase` |
| A row with its requirement blank, a procedure's name, and `ORPHAN` | That procedure names a test case or a sub-case missing from the test cases |
| A row with its requirement, test case, and procedure blank reads `ORPHAN` | A results file in the folder `atc_config.yaml` names for test results names a test that each procedure leaves out. Where the test is yours, give its procedure the test method's name. Where the test is another person's, leave the row |

The test procedures check and the commit check stop on a procedure whose identifier differs from its test method. The command that writes this list does not. For a procedure in a `.tpw.json` file, which `atc-lab` leaves to you, the row reads `POPULATED` with the identifier you wrote, and in the build the test's result reaches the procedure only where the results file names the test by that identifier. [ATC Artifacts](../../Reference/ATC-Artifacts.md) says under Result Tie how you tell.

The `atc_output` folder is ATC's working folder. Keep it out of Git, with the line `atc_output/` in `.gitignore`.

### Checks Before The Push

Before you push, run on your computer the checks the pull request build runs. A fault then shows on your computer, before the push, and not in a build after it.

First read the two lists under Trace Lists, which show whether your files are tied to each other. Then run `pre_build` and `post_build`. Failed Run on [Change Control](../../Troubleshooting/Change-Control.md) gives the commands under Build Checks, and says when to set `PYTHONPATH` first.

- `pre_build` reads each type of file in the repository in one run and checks it, as each check before it in this section does for one type.
- `post_build` works out the trace measures from those files and checks the quality gates, which are the thresholds in `atc_config.yaml` that fail a build.

### Push

Push the branch and open the pull request. See Pull Request. The pull request build reads the same files. Where the build has a step that runs the tests, ATC ties each test's result to its procedure.

### Division Of Work

ATC records the ties you write down in trace comments, and those comments alone tie code to a requirement.

| Work | Done by |
| --- | --- |
| Write the low level requirement, and name the requirement above it | You |
| Put the trace comment round the code | You |
| Write the test case, and name the requirement it verifies | You |
| Write the test, and the comments above it that name the test case | You |
| Check that each file is written correctly | ATC, at each commit on your computer and again in the pull request build |
| Tie the requirement to its code, its test case, and its test procedure | ATC, from the names in your files |
| Run the test and write its result | The build |
| Tie the result to the test procedure | ATC, in the build, by the test's name in the results file |
| Write the design element, where the repository keeps them | You |
| Stop a pull request with a mistake in a file or a failed quality gate | The build |

A repository keeps design elements where `atc_config.yaml` has an entry named `design_elements` under `adaption`. A change that alters a component's design then adds a design element to that component's design document, in the folder the entry names, with the change's requirement after `Trace Parent` and in the form of the document's other elements. [ATC Artifacts](../../Reference/ATC-Artifacts.md) shows the block under Design Elements. The reviewer looks for the element, since the definition of done for a pull request into the feature branch names design elements among the ATC artifacts.

### Repository Conventions

The examples on this page name a file for the change request and start each identifier with the change request's number. That naming is this page's own suggestion. A repository that has ATC files already has its own naming, and its naming wins. Before you write a file, open a file of the same type in the same folder, and write yours the way that one is written. In a folder that is yet to have ATC files, write this page's form, which is a file named for the change request and identifiers that start with its number.

| On this page | In your repository |
| --- | --- |
| A file named for the change request, such as `CR1001.req.md` | ATC reads a file by the end of its name, which is `.req.md`, `.tc.md`, or `.tpw.json`. The start of the name is yours, so name the file the way the folder's other files are named. A repository can name them for the component the file describes |
| An identifier that starts with the change request's number, such as `CR1001-LLR-1` | ATC accepts an identifier in another form, such as `rf-llr-2`, and asks that each artifact of the type has one of its own. Follow the identifiers the folder's other files have. A test procedure is the exception, since its identifier is its test method's name, as the row for the procedure says. The converted requirement file names the change's requirement by the change request's number alone, such as `CR1001`, so write that after `Trace Parent` as its file spells it, whatever form your own identifiers take |
| The lines of each example | ATC refuses a file that lacks a line [ATC Artifacts](../../Reference/ATC-Artifacts.md) marks as required. Your repository's files can have more lines, such as `Data Rights` and `Export Control` on a requirement. ATC accepts a requirement with such a line or with the line left out, so write the lines the neighboring files have |
| The lines `atc_config.yaml` asks for | A field in an `allowed_custom_fields` list of `atc_config.yaml` is required in your repository. ATC refuses an artifact that lacks it, with `ATCVR-CF-0001` and the field's name |
| Trace comments inside the function, under its first line | ATC also reads the comments round the whole function, with the start comment above the function's first line and the end comment under its last. Both places record the function's name. Put yours where the file's other trace comments are. [Trace Comments](../../Reference/Trace-Comments.md) shows both |
| `Testing Method` with the words `Requirements based unit test` | ATC asks for the line and accepts any text after it. Use the words the other test cases use. A short word there, such as `SDIT`, is your repository's own. ATC accepts any word there and reads it as text, so ask your team lead what the word stands for |
| A test procedure named for its test method, such as `FiltersAtTheBoundary` | ATC ties the test's result to the procedure by the method's name, and `atc-lab` stops the commit check and the build on a procedure named otherwise. [ATC Artifacts](../../Reference/ATC-Artifacts.md) says under Result Tie which procedures it passes over |
| Sub-cases as rows of a table | ATC also reads a sub-case written under a heading of its own, such as `### Sub-Case (CR1001-TC-1-SC1)`. [ATC Artifacts](../../Reference/ATC-Artifacts.md) shows that form. Use the form the other test cases use |
| Tags | Tag Lists below says how to tell whether your repository asks for tags |

### Tag Lists

A tag is a label on a test case, a trace comment, or a test procedure. A repository can list the tags it accepts. Open `atc_config.yaml` and look under `adaption`, then under `test_cases`, `source_code`, and `test_procedures`, for an entry named `tag_configuration` with a list named `allowable_tags`.

| List under | What ATC then asks for |
| --- | --- |
| `test_cases` | A `Tags` line with a tag from the list, in the summary of each test case. ATC refuses a test case that lacks the `Tags` line, so write the line before the first check |
| `source_code` | A trace comment passes with its tag left out. ATC refuses a tag that is outside the list. Where the other trace comments have a `@Tag` line, write the same line. See [Trace Comments](../../Reference/Trace-Comments.md). |
| `test_procedures` | A test procedure passes with its tag left out. ATC refuses a tag that is outside the list. Where the other procedures have a tag, write the same one |

ATC accepts any tag on a type the tag lists leave out, and a tag is optional there.

### Requirement File On Another Branch

The requirements developer writes the requirement file on a branch of their own, with a pull request into the integration branch. That pull request completes once the product owner approved the change. Ask the requirements developer for the file's path and its branch, and take one of these routes.

| Route | When | What you do |
| --- | --- | --- |
| Wait for their pull request | Your work can wait for the approval | After it completes, merge the integration branch into yours. See Integration Branch Changes under Developer Work. The file is then in your branch |
| Merge their branch | Your work cannot wait, or a pull request ahead of theirs keeps it open | Merge the requirements developer's branch into yours. Their commits are then in your pull request too, so say in its description which commits are theirs, and ask the team lead to complete their pull request before yours. Your last merge of the integration branch then brings in their squash, and your pull request's Files page shows your change alone |

## Pull Request

Do your work so the kit can tie your commits to the change they were made for. A developer does this for each Story, Task, or Bug they work. You work on the server and in your clone. The kit reads one thing you leave on the server, which is the link from your pull request to your work item. Your branch's name, your commit messages, and the pull request's title are yours to word. Change Rule on [Concepts](Concepts.md) explains what the kit does with the link.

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

Do the work and commit it. ATC Files gives the files a change needs and the commit, and says under Requirement Field how you fill the change's requirement field.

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

The integration branch's template has these items. An item is true as the table says.

| Item | True when |
| --- | --- |
| Unit test evidence | You wrote the plan's file and its run in the item, with your values in place of the angle brackets |
| Feature, Story, or Bug linked under Work items | The pull request links the work item you worked. From the feature branch, the build's link step adds the link |
| Trace comments and artifacts in place | Each member the change adds or alters has its trace comments, and the change has its requirement, its test case, and its test procedure. See ATC Files |
| Every pull request into the feature branch completed | Each pull request into the change's feature branch is completed or abandoned. Ask the team lead where several people work on the change |
| `<integration-branch>` merged into this branch just before the pull request completes | You merged the integration branch into your branch after its last change, and pushed. See Integration Branch Changes |

A branch of your own, cut from the integration branch, has no feature branch behind it. On its pull request, check the item on the feature branch's pull requests, since the feature branch has zero of them waiting.

The evidence item takes these values.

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

Link a pull request to the work item it was done under, where the pull request build did not add the link. A developer does this for a pull request whose source branch has a name other than a change's id. The kit follows the link to the change, so the link can be to the change itself or to a Story, a Task, or a Bug under it. Pull Request covers the usual case, where you add the link in the form as you open the pull request.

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

An evidence item left unchecked, with the plan's file, then `not run` and the reason, is the developer's answer where the test is still to be run. The same item with `not applicable` and the reason answers for a change to a pipeline or configuration file. Pull Request gives both forms under Definition Of Done. Read the reason. Where it stands, say so in a comment, with what you read in place of the run, and vote. The audit reads the item as `definition of done items open`, and the developer gives the configuration management lead the same reason.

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
- The id of the change your work is under, which is the Feature or the parentless Bug the code that reads the database change is made for. Pull Request says under Change Above Your Work Item how you find it.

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

Save the Feature, and ask the product owner to approve it. A database change Feature takes its requirement file from the linked change, so the owner reads the description's items and the safety and security lines of that change's requirement file. See Product Owner on [Roles](../../Introduction/Roles.md). The product owner moves the Feature to the approved state. The settings file gives that state's name on the `approved_state` line of its `work_tracking` section. See Pull Request.

### Feature Id For The DBA Group

Give the DBA group the Feature's id, which is the number beside its title.

### Result Of The Request

The Feature's `State` box reads the approved state, and its Links tab lists the change your work is under, under Related. When the pull request of the DBA group member links it, the Feature's Development group lists the pull request.

### Database Script

Script an approved database change in the repository and bring it to the integration branch through a pull request that another member of the DBA group approves. A member of the DBA group does this for each database change a developer asks for. Keep each database file in the repository, so that the review covers it and the release's design audit reads it. Design Audit on [Database Designs](Database-Designs.md) explains the audit, which ties each change your script made to the Feature.

This section needs the following.

- The Feature's id, approved by the product owner.
- Membership of the DBA group on the server, and `Contribute`, `Create branch`, and `Contribute to pull requests` on the repository. [Server Requirements](../../Reference/Server-Requirements.md) lists them under Permissions. A credential for the push, with the variable your settings file's `token_variable` line names in place of `CM_TOKEN`. See Token For Git on [Server Connection](../../Troubleshooting/Server-Connection.md).
- A clone of the repository, and Git on your computer. Pull Request gives the branch, the push, and the link.
- The database's folder in the repository, `<scripts-folder>`. The configuration management lead chooses it, and the lead's settings file names it on the `folders` line of the database's `designs` section. The lead gives it to the project administrator too, whose branch policy for the DBA group covers it with the path filter `/<scripts-folder>/*`, which the server's Policies page and `cm pipeline policies` show. Where the lead has not written the section yet, read the folder from that filter, dropping its leading slash and its `/*`. Where the folder is still to be made, your first script makes it, and the policy covers the folder from then on.
- The branch policy that makes the DBA group a required reviewer of the database folders. The server's Policies page names it Automatically included reviewers, and `cm pipeline policies` names it `Required reviewers`. A project administrator adds it. See Review Policies on [Server Requirements](../../Reference/Server-Requirements.md).

### Branch

Make your branch from the integration branch. See Pull Request.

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

Push the branch, open the pull request into the integration branch, and link the Feature in the form's `Work items to link` box. See Pull Request. A branch named by the Feature's id gets its link from the build's link step.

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

On the development computer, a change was written in the repository `Proto` by this page's steps, on the branch of Feature 3687. `Proto` keeps its procedures in `.tpw.json` files, names its files for the component, and lists the tag `llr`. So the change followed those forms.

| File | What was added |
| --- | --- |
| `low_level_requirements/range-ring-view-ring-count.req.md` | `DLN-1042-LLR-117`, with the parent written as a link to `DLN-1042` |
| `source_code/RangeRingView.cs` | The function `LimitedRingCount`, with its trace comment and `@Tag llr` |
| `test_cases/range-ring-view-ring-count.tc.md` | `DLN-1042-TC-117`, with two sub-cases written under headings of their own |
| `test_procedures/range-ring-view-ring-count.tpw.json` | The procedure `RingCountStopsAtTen`, named for its test method |
| `test_procedures/RangeRingViewRingCount.cs` | The test, as a program of its own |

Each check passed, and the commit check ran at the commit. The commit ran in Bash. The check of the procedures ran again in PowerShell, in the clone `C:\cm\projects\Proto` with ATC's commands on the path.

```text
PS C:\cm\projects\Proto> atc-lab -c atc_config.yaml -p 1 adapt -t test_procedures
INFO: Extracted 8 test procedures from 8 .tpw.json files.
INFO: All Test Procedures were validated successfully!!
```

```text
$ git commit -m "DLN-1042: draw no more than 10 range rings"
validate requirements....................................................Passed
validate test cases......................................................Passed
validate test procedures.................................................Passed
validate source code traces..............................................Passed
validate design elements.................................................Passed
[3687 2091288] DLN-1042: draw no more than 10 range rings
 5 files changed, 127 insertions(+)
```

The push and pull request 1471 started build 2017. Its step `Adapt artifacts` ran `pre_build`, which read each type of file and ended `Finished adapting pre-build artifacts.` Its step `Run the tests` built and ran each procedure's test program and showed `RingCountStopsAtTen: pass` and `tests: 8, failed: 0`. Its step `Build trace metrics, reports, and quality gates` ran `post_build`.

```text
INFO: There are no quality gates defined, so this check passes by default.
Added the commit to 0 CSV reports.
```

The pull request was completed, and the lead tagged the merge `Release-8.1.0-ER-B14`. The pipeline file then named another evidence store, so build 2018 of `DevMaster` stored its run there, and the lead's workspace was missing a build of B14. After the file named the system's store, builds 2106 to 2108 of `DevMaster` stored their runs in it, and the lead tagged that commit `Release-8.1.0-ER-B15`. After the tag load and the collect, the test trace showed the requirement with the test's result.

```text
PS C:\cm\projects\proto-workspace> cm status test-trace Release-8.1.0-ER-B15
Release-8.1.0-ER-B15, builds read: 2106, 2107, 2108. 8 requirements verified, 0 failing, 6 unverified, and 0 tests ran with no requirement.
Requirement       Type    State       By hand  Test case        Procedure            Sub-case             Result  Build
DLN-1042-LLR-117  LLR     verified             DLN-1042-TC-117  RingCountStopsAtTen  DLN-1042-TC-117-SC1  PASS    2108
DLN-1042-LLR-117  LLR     verified             DLN-1042-TC-117  RingCountStopsAtTen  DLN-1042-TC-117-SC2  PASS    2108
```

The command exited 1, since six requirements read `unverified`.

## Troubleshooting

| Message or problem | Cause | Fix |
| --- | --- | --- |
| The Search box at the top of the page returns zero results for a work item's id | The server's search extension is not set up | Type the id in the Filter by keyword box above the list of work items |
| `TF402455: Pushes to this branch are not permitted; you must use a pull request to update this branch.`, at the push | A blocking branch policy, such as a build policy whose scope is every branch of the repository, covers the branch you pushed to. The server refuses a push to a branch under such a policy, and accepts a push that makes a branch | Tell the project administrator, who narrows the policy to the integration branch. Until then, push your commits as a branch of your own. Open a pull request from it into the feature branch and complete that. Then open the pull request into the integration branch from the feature branch |
| `Branch <name> names no work item` | The pull request lacks a link to a work item under a change | Add the link, then select Re-queue beside the build on the pull request. See Pull Request. |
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
| The audit reads your change `not requested` | The pull request does not link the Feature, or the script is outside the folders the audit reads | Link the Feature, or move the script, and audit again. See Pull Request. |

### Stops Before ATC Starts

`atc-lab` shows these as plain lines and exits 2, except where the row says the command exits 1. Those messages are ATC's own, showed before it reads a file, and `atc-lab` exits with ATC's code.

| Message | Cause | Fix |
| --- | --- | --- |
| A file and a line number, then `the annotation testStep has no value`, then `1 annotations have no value. Fix them in the test procedure files and run again.` | A test procedure comment has a name with its text left out, such as `/// @testStep` alone on its line. The name in the message is the one in your comment | Write the text after the name, or delete the line |
| `The pipeline ID 'abc' is not a whole number` | The value after `-p` or `--pipeline_id` is not a number | Type `-p 1` for a run by hand |
| `No pipeline ID was given` | The value after `-p` is missing | Type `-p 1` |
| `git is not installed or not on the path` | Git is missing from the path in this terminal | Open a terminal that has Git |
| `The installed ATC is`, then a version, then `and lab/ATC_VERSION names`, then another | The installed ATC is another release than the one your additions were made for | Install again. See Developer Computers on [ATC](../../Configuration/ATC.md). |
| A file and a line number, then `the procedure CR1001-TP-1 annotates the test method FiltersAtTheBoundary; name the procedure FiltersAtTheBoundary`, then `1 procedures differ from their test methods. Name each procedure for its test method, renaming the two together, and run again.` | A procedure's `@procedureId` differs from the name of the test method under it, most often after a test was renamed. ATC would pass the build with the procedure's result blank | Give the procedure the method's name, and rename the two together |
| A file and a line number, then `the procedure EachLevel annotates a parameterized test; ATC's JUnit plugin names each case's result apart, such as EachLevel/0, so the procedure links no result`, then `1 procedures annotate parameterized tests, which ATC links no result to. Annotate a test that is not parameterized, or mark the procedure @automated false, and run again.` | The procedure is above a Google Test `TEST_P` or a pytest test under `parametrize`, whose cases each have a result of their own name | Annotate a test that is not parameterized, or mark the procedure `@automated false` |
| `Error: Invalid value for '--artifact_type' / '-t'` | The type's name after `-t` is mistyped | Use a name from the list in the message |
| ``Executable `atc-lab` not found`` | The path of the terminal or of Visual Studio lacks the environment's folder | Set the path. See After A Restart on [ATC](../../Configuration/ATC.md). |
| `Failed to read configuration file`, then a path, then `does not exist` | The terminal is not at the top of the clone. This one exits 1 | Go to the folder with `atc_config.yaml` |
| `unrecognized plugin_id`, then an id that starts with `plugins.`, from `validate`, which ends with `Issues to address:` and a count. This one exits 1 | `atc_config.yaml` names a plugin of the repository's own, and `PYTHONPATH` is not the top of the clone | Set `PYTHONPATH`, and run the command again. See Build Checks under Failed Run on [Change Control](../../Troubleshooting/Change-Control.md). |
| `Couldn't create a class object from plugins.`, then the plugin's name, then `No module named 'plugins'`, from `post_build`. This one exits 1 | `atc_config.yaml` names a plugin of the repository's own, and `PYTHONPATH` is not the top of the clone | Set `PYTHONPATH`, and run the command again. See Build Checks under Failed Run on [Change Control](../../Troubleshooting/Change-Control.md). |
| `UnicodeEncodeError`, then `charmap`, then a line with `\u2705`, from `validate` in Windows PowerShell | The output of `validate` goes through a pipe or into a file, and Windows PowerShell cannot write the check mark of ATC's summary there. In a window that shows the output itself, the command passes. This one exits 1 | Run `$env:PYTHONUTF8 = "1"` in the window, then the command again |

### Requirements

| Message | Cause | Fix |
| --- | --- | --- |
| `ATCVR-REQ-0009: Missing Name` | The requirement lacks the `Name` line, or the field's name is missing its backticks | Add the line, with the name in backticks |
| `ATCVR-REQ-0010: Missing Body` | The `Body` line is missing | Add the text of the requirement after `Body` |
| `ATCVR-REQ-0006: Missing or Invalid Safety Relevant Value` | The `Safety Relevant` line is missing, or has a value other than `Yes` or `No` | Add or correct the line |
| `ATCVR-REQ-0007: Missing or Invalid Security Relevant Value` | The `Security Relevant` line is missing, or has a value other than `Yes` or `No` | Add or correct the line |
| `ATCVR-REQ-0011: Missing or Invalid Verification Method` | The `Verification Method` line is missing, or has a value other than `Test`, `Demonstration`, `Inspection`, or `Analysis` | Add or correct the line |
| `ATCVR-REQ-0012: Missing Verification Method Rationale` | The method is missing, or is other than `Test` and lacks a rationale | Correct the method, or add a `Verification Method Rationale` line |
| `ATCVR-REQ-0016: Missing or Invalid Software Level and/or Level of Rigor` | The `Software Level` line is missing | Add the line |
| `ATCVR-REQ-0015: Missing or Invalid Development Assurance Level and/or Level of Rigor` | A system requirement that lacks the `Development Assurance Level` line | Add the line. See Requirements on [ATC Artifacts](../../Reference/ATC-Artifacts.md). |
| `ATCVR-REQ-0045: Lower Software Level than Parent(s)` | The level is lower than the level of the requirement above, or is missing | Give the parent's letter, or a letter nearer A |
| `ATCVR-REQ-0042: Missing Trace Parent, Derived Rationale, or specified as Trace Child` | The requirement's `Relations` lines are missing | Add the `Relations` and `Trace Parent` lines |
| `ATCVR-REQ-0023: Non Existent Trace Parents`, then an identifier | The identifier is missing from the requirement files. Where the parent is written as a link, the identifier is the text ATC read after the `#` in the link's target, and it is blank where the target lacks a `#` | Correct the identifier. For a link, [ATC Artifacts](../../Reference/ATC-Artifacts.md) says under Parent Links what ATC reads. Where the parent's file is on the requirements developer's branch, get the file. See Requirement File On Another Branch. |
| `ATCVR-REQ-0043: Missing Derived Rationale` | A derived requirement lacks the `Derived Rationale` line | Add the line |
| `ATCVR-REQ-0040: Missing Safety Relevant Rationale` | `Safety Relevant` is `Yes` and the requirement's reason is missing | Add a `Safety Relevant Rationale` line |
| `ATCVR-REQ-0032: Lack of Safety Relevant Parent` | `Safety Relevant` is `Yes` and the requirement above reads `No` | Correct the value. A safety relevant requirement has a parent that reads `Yes` too |
| `ATCVR-REQ-0003: Duplicate ID`, then an identifier | Another requirement has the same identifier. ATC names both files | Give yours an identifier of its own |
| A requirement and its file, then `has a duplicate 'Verification Method' field. Check that there are no missing Markdown headers.` | The requirement has the same field on a second line. The field in the message is the one in your file | Delete the second line. The message also tells you to look for a heading that is missing above a later requirement |
| `ATCVR-CF-0001 - A custom field`, then a name in parentheses, then `specified in the configuration does not exist` | `atc_config.yaml` lists that field under `allowed_custom_fields`, and the requirement lacks a line for it. ATC shows the same message for another type of artifact that lacks a field its list names | Add the line, written the way the neighboring files write it |

### Test Cases

| Message | Cause | Fix |
| --- | --- | --- |
| `ATCVR-TC-0004: Missing Name` | The `Name` line is missing from the summary | Add the line |
| `ATCVR-TC-0005: Missing Purpose` | The `Purpose` line is missing | Add the line |
| `ATCVR-TC-0008: Missing Testing Method` | The `Testing Method` line is missing | Add the line |
| `ATCVR-TC-0009: No requirement or design element relations` | The `Relations` lines are missing | Add `Relations` with a `Requirement` line under it |
| `ATCVR-TC-0003: ID is used more than once` | Another test case has the same identifier | Give yours an identifier of its own |
| `ATCVR-TC-SC-0002: Duplicate Sub-Case ID`, then an identifier | Another sub-case has the same identifier | Give each sub-case its own |
| `KeyError`, then `SubCaseLabel.` and a label, at the end of `post_build`, and a line for each sub-case that `has the label` and `which this ATC accepts and cannot count` | ATC's release 6.13.0 is installed, and a sub-case has one of the four labels its summary does not count. The line names the sub-case and its file | Ask the pipeline engineer for your build `6.14.0+local.1`, or ATC 6.14.0, which counts them. See ATC on [Upgrades](../../Maintenance/Upgrades.md). On the release, use another label. See Sub-Case Labels on [ATC Artifacts](../../Reference/ATC-Artifacts.md). |
| `ATCVR-TC-SC-0004`, then a sub-case, then `Invalid Sub-Case types` | A label under `Sub Case Labels` is not on ATC's list. `NORMAL_RANGE_VALUES` is a common one | Use a label on the list, such as `NORMAL_RANGE_BOUNDARY_VALUES` or `NORMAL_RANGE_OTHER` |
| `ATCVR-TC-SCP-0003`, then `INPUT parameter` or `EXPECTED_OUTPUT parameter`, a name, and `with no truth value` | A value in a sub-case lacks its truth marker after it. The name is the input or the expected output the value belongs to. A number in an expected output column needs the marker as an input does | Write the value as `3 (T)`. A value that is itself `T` or `F` stands as its own marker. [ATC Artifacts](../../Reference/ATC-Artifacts.md) says what the markers are, under Truth Markers |
| `ATCVR-TC-SCP-0005`, then `INPUT parameter value` or `EXPECTED_OUTPUT parameter value`, a name and a value, and `that isn't in the equivalence class` | A sub-case uses a value the inputs table or the expected outputs table lacks. ATC compares the text as written, so `true` does not match `T` | Add the value to the table, or write it in the sub-case as the table has it |
| `ATCVR-TC-SCW-0003: No Sub-Case condition found` | The sub-cases lack the `Condition` line | Add the line above the rows of the table, or in the sub-case under its heading, with the rule the sub-cases test |
| `ATCVR-TC-SCW-0002: No Sub-Case preconditions found` | A sub-case written under a heading of its own lacks the `Preconditions` line | Add the line |
| `ATCVR-TAG-VAL: Has invalid tags`, then `Valid tags are` and a list | The repository lists the tags a test case can have, and this one has another tag, or lacks the `Tags` line. For a test case that lacks the line, the message goes straight to `Valid tags are` | Add a `Tags` line with a tag from the list |

### Test Procedures

The rows name the lines of a test source file. A test procedure file has the same lines with the `@` left out, and ATC shows the same messages for it. [ATC Artifacts](../../Reference/ATC-Artifacts.md) says under Test Procedure Files what each line is.

| Message | Cause | Fix |
| --- | --- | --- |
| `ATCVR-TP-0004: Missing or Invalid Test Type` | The `@globalTestType` line is missing from the top of the file, or has a value outside ATC's list | Add the line, with `RBUT` or `DBUT` |
| `ATCVR-TP-0005: Missing Formal Test Environment Rationale` | The `@globalFormalTestEnvRationale` line is missing | Add the line |
| `ATCVR-TP-0006: Missing Formal Test Environments` | The `@globalFormalTestEnvs` line is missing | Add the line |
| `ATCVR-TP-0007: Missing Supported Test Environments` | The `@globalSupportedTestEnvs` line is missing | Add the line |
| `ATCVR-TP-0008: Missing Assumptions` | The `@globalAssumptions` line is missing | Add the line |
| `ATCVR-TP-0009: Missing Constraints` | The `@globalConstraints` line is missing | Add the line, with the procedures' constraints, or `None` for procedures free of them |
| `ATCVR-TP-0011: Missing Supported Software Configurations` | The `@globalSupportedSoftwareConfigs` line is missing | Add the line |
| `ATCVR-TP-0012: Missing Supported Assets` | The `@globalSupportedAssets` line is missing | Add the line |
| `ATCVR-TP-0015: Missing Non-Automated Rationale` | The file lacks the `@globalIsAutomated` line, or the line reads `False` and the file's reason is missing | Write `@globalIsAutomated True` for an automated test. For a procedure run by hand, add a `@globalNonAutomatedRationale` line with the reason |
| `Schema Validation failed in`, a `.tpw.json` file, then `'True' is not of type 'boolean'` | `globalIsAutomated` in a test procedure file has quotation marks round its value | Write `true` or `false` as a bare word |
| `ATCVR-TP-0010: Missing Test Steps` | The procedure lacks a `@testStep` line | Add one line for each step |
| `ATCVR-TP-0013: Missing Test Case and Sub Case information` | The procedure has `@testCase` in place of `@testCaseId`, or lacks its test case | Write `@testCaseId`, and a `@subCase` line for each sub-case |
| `ATCVR-TP-0018: Non-Requirements Based Test Procedure should not trace to a Test Case or Sub Case` | The file's test type is other than `RBUT` and the procedure names a test case | Set the type to `RBUT`, or take the test case lines out |
| `ATCVR-TP-0003: Duplicate ID`, then a name | Another procedure has the same `@procedureId` | Give each procedure an identifier of its own, such as the name of its test method |
| `ATCVR-TAG-VAL: Has invalid tags`, then `Valid tags are` and a list | The repository lists the tags a test procedure can have, and the procedure has a tag outside the list | Use a tag from the list, or take the tag out |
| `Schema Validation failed in`, a `.tpw.json` file, then `'globalScriptFileSourcePath' is a required property`, with `ATCVR-TP-0016: Missing Procedure Path` and `ATCVR-TP-0017: Missing Procedure File` above it | A test procedure file lacks the `globalScriptFileSourcePath` line | Add the line, with the path of the test's source file |
| `Schema Validation failed in`, a `.tpw.json` file, then `'subCaseId' is a required property`, with `ATCVR-TP-0014: Incomplete test case traces` above it | An entry under `testCases` names a test case and leaves out its sub-case | Add the `subCaseId` line to the entry |

### Trace Comments

| Message | Cause | Fix |
| --- | --- | --- |
| `Requirement`, an identifier, then `from line`, a number, and `not closed` | A start comment lacks an end comment with the same identifier. The message names the requirement and the line alone | Find the file with the search under Correction. Add the end comment, or correct its identifier |
| `Requirement`, an identifier, then `not found for closing statement on line`, and a number | An end comment lacks a start comment with the same identifier above it | Add the start comment, or correct the identifier |
| `ATCVR-SRT-0003: Missing Function or Missing Function Justification` | The comments are above the first function of the file, so ATC finds the function missing | Put the comments inside the function. For a requirement that a function outside the code meets, give a justification line. See Function Name on [Trace Comments](../../Reference/Trace-Comments.md). |
| `ATCVR-TAG-VAL: Has invalid tags`, then `Valid tags are` and a list | The `@Tag` line has a tag outside the repository's list | Use a tag from the list |

### Other Files

| Message | Cause | Fix |
| --- | --- | --- |
| `ATCVR-DES-0014: Missing Data Rights` | A design element lacks the `Data Rights` line | Add the line, with the words your document's marking uses |
| `ATCVR-DES-0013: Missing Export Control Value` | A design element lacks the `Export Control` line | Add the line |
| `File ended while still capturing design element body` | A design element lacks its end comment | Add the end comment, with the same identifier as the start |
| `ATCVR-MV-0006: Missing Parent Requirement IDs and Parent Design Element IDs` | A manual verification lacks its requirement and its design element | Add `Relations` with a `Requirement` line |
| `ATCVR-MV-0007: Invalid Verification Method` | The method is other than `Demonstration`, `Inspection`, or `Analysis` | Correct the line |
| `ATCVR-MV-0008: Missing or Invalid Verification Date` | The date is missing, or in another form | Write the date as month, day, and year with slashes |
| `ATCVR-ICD-0006: Missing Version` | An interface control document lacks the `Version` line | Add the line |
| `ATCVR-CCBA-0004: Missing description` | A coverage by analysis block lacks the `@Description` line | Add the line |
| `ATCVR-CCBA-0003: Missing or Invalid Analysis Type Value` | The `@AnalysisType` line is missing, or has a value outside ATC's list | Write `ANALYSIS_STD`, or the value your team uses |
| `The number of start and end lines are different` | A coverage by analysis block lacks its end comment | Add `@CoverageByAnalysisEnd` |

### Mistakes The Checks Accept

The commit check and `pre_build` both pass on these. The lists under Trace Lists show the first three. A build whose `atc_config.yaml` has the gate `ORPHAN_ARTIFACT_COUNT` stops on the first and the third.

| Mistake | Result | Fix |
| --- | --- | --- |
| A trace comment names a requirement missing from the requirement files | The requirement you meant reads `UNPOPULATED`, and a row with the mistyped identifier reads `ORPHAN` | Correct the identifier in both comments |
| A test case names a requirement missing from the requirement files | The requirement reads `UNVERIFIED` | Correct the line after `Requirement` |
| A test procedure names a test case or a sub-case missing from the test cases | The requirement reads `UNVERIFIED` with its procedure blank, and the procedure reads `ORPHAN` | Correct the lines after `@testCaseId` and `@subCase` |
| A procedure in a `.tpw.json` file has an identifier other than the test's name in the build's results file | The build leaves the test's result untied, so the requirement's result is blank | Give the procedure the test method's name, and change the two together when you rename a test. [ATC Artifacts](../../Reference/ATC-Artifacts.md) says under Result Tie how you tell |
| A test file is in a folder outside the ones ATC reads | The check passes and passes over the file's procedures | Move the file to the folder `atc_config.yaml` names for test procedures |
| A source file is outside the folders `atc_config.yaml` names for source code, also where a file of the same name is inside them | The check passes and passes over the file's trace comments | Work in the copy that is in a folder the `directory_paths` line under `source_code` names |
