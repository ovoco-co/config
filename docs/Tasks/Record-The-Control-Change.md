# Record The Control Change

Record the point from which the kit's rule governs the integration branch. The configuration management lead does this once for each integration branch, in its workspace folder, when the branch comes under control, on the chief engineer's decision. Where the chief engineer has not decided yet, ask and come back to this page. The loads and the checks run without it, and each commit reads by the rule until the control change is recorded. [Change](../Overviews/Change.md) explains the rule.

The control point takes one of three forms.

| Form | When | What the earlier commits read |
| --- | --- | --- |
| A day | The branch's history began in Git, and the rule governs from the day the first pull request's commits reached it | `before control` |
| An audited release | Control starts from a release that was audited before the kit was in use, by its tag | `before control` |
| A converted commit | The branch's history was converted from Subversion, and the rule governs from its last converted commit | `converted` |

Each form takes the part of the program's CM plan that names the milestone at which the branch comes under control, as its plan reference.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Workspaces](../Administration/Workspaces.md) says what a terminal you open later needs. The settings file has the `code` section. The commands that record the control change need no token. A workspace folder with no store yet makes it with `cm record create`. See [First Run](First-Run.md).
- The work items and the code loaded, and for an audited release the tags. See [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md). The loads need a token.
- The chief engineer's decision, in the form [Role Guide](../Overviews/Role-Guide.md) gives under Decision Form, with the plan reference where the program's CM plan names the milestone. Bring the chief engineer the branch list from `cm change list`, and point out the rows that read `unauthorized` and the rows of the first pull request.
- For a day, the day. It is the day the first pull request's commits reached the integration branch, which the `Date` column of the branch list shows for those commits. Where the chief engineer chooses a later day, the commits between read `before control` too, and the decision form says why.
- For an audited release, its tag, `<control-tag>`, and where the record of its audit is kept, `<audit-reference>`, such as a document number or a folder.
- For a converted branch, its last converted commit, which the conversion printed when it pushed the branch. To find it again, take the newest commit on the branch whose message has a `git-svn-id:` line.
- A clone of the repository, or the server's Files page, for reading the decisions file the integration branch has.

## Steps

### Read The Policy In Effect

PowerShell:

```powershell
cm governance control
```

Bash:

```bash
cm governance control
```

The kit prints `Policy in effect on`, the branch, and a line for each part of the branch's policy. The line `Control:` reads `none`, or names the control point recorded, who decided it, and its plan reference.

Also read the decisions file the integration branch has. It is `cm-decisions.json` at the top of the repository, on the server's Files page with the integration branch selected, or in a clone with `git show origin/<integration-branch>:cm-decisions.json`. The builds judge by that file, and a build's log prints the same lines under `Decisions:`. Where the branch has no decisions file yet, the Files page lists none and `git show` prints `fatal: path 'cm-decisions.json' does not exist`. The builds then judge by no decision. A build refuses a file whose branch, workspace, or network is another, or whose entries are in another form. See Decisions File on [Reports](../Reference/Reports.md). A control point in the file that the store lacks was recorded in another workspace folder, or written by hand. Confirm it with the chief engineer, or replace it by this page's steps.

### Record A Day

`<day>` is the day, written as year, month, and day with hyphens. `<name>` is the name of the person who decided it, and `<reason>` is the reason in a few words. `<plan-reference>` is the part of the CM plan that names the milestone. Leave `--plan` out where the plan names none, and the policy reads `not stated`. Put quotation marks round each value that has a space in it. Run it with `--dry-run` first to check it, and the store stays as it was.

PowerShell:

```powershell
cm governance control <day> --by <name> --reason <reason> --plan <plan-reference>
```

Bash:

```bash
cm governance control <day> --by <name> --reason <reason> --plan <plan-reference>
```

The kit prints the branch's name, `is controlled from`, the day, and the name. A commit dated before the day reads `before control`, whatever status the rule gave it. A commit's `Date` is in UTC, so a commit made late in your evening can have the next day's date.

| Commit | Status |
| --- | --- |
| Dated before the day | `before control`, whatever the rule gave it |
| Dated on the day or after it | The rule's status |
| The first pull request's commits, dated on the day | The rule's status, which is `authorized` once their change is approved |
| A direct push dated on the day or after it | `unauthorized`, until it is accepted |

### Record An Audited Release

In place of a day, record the release audited before the kit as the control point. Where the release's media is recorded, compare the tag's build with it first with `cm release verify`, and give the chief engineer the result for the decision form.

PowerShell:

```powershell
cm governance control --tag <control-tag> --audit <audit-reference> --by <name> --reason <reason> --plan <plan-reference>
```

Bash:

```bash
cm governance control --tag <control-tag> --audit <audit-reference> --by <name> --reason <reason> --plan <plan-reference>
```

The kit prints that the branch is controlled from the release, with the first eight characters of the commit its tag marks. Run the code load again. The load reads from the server the commits that commit reaches, and the next list reads each of them `before control`. Where a release is recorded, the control day does not apply to the branch.

### Record A Converted Commit

For a branch whose history was converted from Subversion, record its last converted commit in place of a day. `<commit>` is its id, or its first seven characters or more. A converted commit keeps the date Subversion gave it, so a day cannot tell the converted history from a later copy of a commit, and the control commit can. The kit records a commit the store lists on the branch, so run the code load first.

PowerShell:

```powershell
cm governance control --commit <commit> --by <name> --reason <reason> --plan <plan-reference>
```

Bash:

```bash
cm governance control --commit <commit> --by <name> --reason <reason> --plan <plan-reference>
```

The kit prints the branch's name, `is controlled from commit`, the whole id, and the name. Run the code load again, and the next list reads each commit the control commit reaches `converted`.

### List The Branch

PowerShell:

```powershell
cm change list
```

Bash:

```bash
cm change list
```

The earlier commits read. See the table at the top of this page.

### Bring The Control Change To The Builds

Give the control change to the builds. See [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md). A build makes a store of its own, so the gate in a build has the control point only from the decisions file on the integration branch. Until the file is there, each build stops on each commit before the control change that the rule flags.

## Each Repository

Each repository's integration branch has a control change of its own. The commands on this page work on the default repository's branch. For another repository, add `--repository <repository>` to each `cm governance control` command, and the control change applies to that branch alone. Record one for each repository the team governs. Then bring each to its repository's builds. See Each Repository on [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md).

## Check

`cm governance control` names the control point and its plan reference on its line `Control:`. `before control` and `converted` count as passing. The branch check and the release audit pass those commits, and they are no findings of a release audit. In a build, the commits pass once the decisions file with the control change is on the integration branch.

A commit made after the control point is judged by the rule. Where a direct push came after the first pull request, leave the control day where it is, since a day that clears the push would clear each flagged pull request commit before it too. Accept the push instead. See [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md). The same goes for the commit that started the repository where its date is the first pull request's day. Recording another control point replaces the one the store has, and the next list follows it. The kit refuses a day after today.

## Another Repository On The Branch

The kit stores the control change and the acceptances under the branch's name. When you change the settings file's default repository to a repository whose integration branch has the same name, they apply to that repository as they are. Where the branch has a control commit and the new repository's branch does not have that commit, no commit reads `converted` or `before control` by it after the code load. Record the new repository's control point by this page's steps.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No record store: <workspace-folder>/record.db; run cm record create` | The workspace folder has no store yet | Make the store and run the loads. See [First Run](First-Run.md). |
| `Give --by and --reason with the day`, or with the commit or the tag | The command lacks the name or the reason | Add both |
| `date <day> is not year-month-day` | The day is written another way | Write it as `2026-10-07` |
| `Settings file lists no repository; add a table for each under code.repositories` | The settings file lists no repository | Add a table for each repository. See Code Repositories Section on [Settings File](../Reference/Settings-File.md). |
| `is after today` | The day is in the future | Give a day on or before today |
| `Give the day before --by and --reason` | The command has a name or a reason and no day, commit, or tag | Put the day after `control` |
| `Give --audit, where the record of the earlier audit is kept` | The tag form lacks the audit reference | Add `--audit` |
| `No tag <control-tag> in the store; run cm record load tags` | The tag load has not read the tag | Run the tag load |
| `No commits of <repository> on <integration-branch> in the store; run cm record load code` | Listing the branch needs the loads | Run the loads |
| `<commit> is shorter than seven characters` | The commit is given by too few characters | Give its first seven characters or more |
| `<commit> is no commit the store lists on <branch>` | The commit, or the tag's commit, is on another branch, or the code load has not run since it was pushed | Run the code load, then give a commit of the integration branch |
| `<commit> names more than one commit on <branch>` | Two commits start with the characters given | Give more of its id |
