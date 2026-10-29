# Record The Control Change

Record the day from which the kit's rule governs the integration branch. The configuration management lead does this once for each integration branch, in its workspace folder, when the branch comes under control, on the chief engineer's decision. Where the chief engineer has not decided yet, ask for the day and come back to this page. The loads and the checks run without it, and each commit reads by the rule until the day is recorded. Commits made before that day are older than the rule, and after this step the kit reports each of them as `before control`, whatever status the rule gave it. [Changes](../Concepts/Changes.md) explains the rule.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. The settings file has the `code` section. The commands that record the day need no token. A workspace folder with no store yet makes it with `cm record create`, as [First Run](First-Run.md) gives.
- The work items and the code loaded, for the step that lists the branch. [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) shows the loads, which need a token.
- The control day. It is the day the first pull request's commits reached the integration branch, which the `Date` column of the branch list shows for those commits, and from it the rule governs the branch. The chief engineer decides it, in the form [Role Guide](../Overviews/Role-Guide.md) gives under Decision Form. Bring the chief engineer the branch list from `cm change list`, as [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) shows, and point out the rows that read `unauthorized` and the rows of the first pull request. Record the day the chief engineer gives. Where it is later than the first pull request's day, the commits between read `before control` too, and the decision form says why the chief engineer chose it.
- A clone of the repository, for reading the decisions file the integration branch has, in the step that prints the control change, as [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives under Prerequisites. The server's Files page shows the same file without a clone.
- The name of the person who decided that day.
- For a branch whose history was converted from Subversion, its last converted commit, which the conversion printed when it pushed the branch. To find it again, take the newest commit on the branch whose message has a `git-svn-id:` line.

## Steps

1. Print the control change the store has.

   PowerShell:

   ```powershell
   cm governance control
   ```

   Bash:

   ```bash
   cm governance control
   ```

   The kit prints `No control change is recorded for`, then the integration branch's name, or a row with the day recorded. Where a control commit is recorded, the line `<integration-branch> is controlled from commit <commit>, decided by <name>: <reason>` follows.

   Also read the decisions file the integration branch has. It is `cm-decisions.json` at the top of the repository, on the server's Files page with the integration branch selected, or in a clone with `git show origin/<integration-branch>:cm-decisions.json`. The builds judge by that file, and a build's log names the file and its control day on the line `Decisions:`. Where the branch has no decisions file yet, the Files page lists none and `git show` prints `fatal: path 'cm-decisions.json' does not exist`. That is the case until the first decision reaches the branch, and the builds then judge by no decision. A build reads the branch the file names and the decisions it records. Those are the control day, the control commit, and the accepted commits. It refuses a file whose branch, workspace, or network is another, or whose entries are in another form, as [Reports](../Reference/Reports.md) gives under Accepted Commits. A day in the file that the store lacks was recorded in another workspace folder, or written by hand. Confirm it with the chief engineer, or replace it by this page's steps and [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md).

2. Record the day as a dry run. `<day>` is the day, written as year, month, and day with hyphens. `<name>` is the name of the person who decided it, and `<reason>` is the reason in a few words, in quotation marks. Put quotation marks round a name that has a space in it.

   PowerShell:

   ```powershell
   cm governance control <day> --by <name> --reason <reason> --dry-run
   ```

   Bash:

   ```bash
   cm governance control <day> --by <name> --reason <reason> --dry-run
   ```

   The kit prints the branch, the day, and the name, then `Dry run: nothing written`.

3. Record the day.

   PowerShell:

   ```powershell
   cm governance control <day> --by <name> --reason <reason>
   ```

   Bash:

   ```bash
   cm governance control <day> --by <name> --reason <reason>
   ```

   The kit prints the branch's name, `is controlled from`, the day, and the name.

4. List the branch.

   PowerShell:

   ```powershell
   cm change list
   ```

   Bash:

   ```bash
   cm change list
   ```

   A commit's status in the `Status` column follows the day in its `Date` column, which is in UTC, so a commit made late in your evening can have the next day's date.

   | Commit | Status |
   | --- | --- |
   | Dated before the day | `before control`, whatever the rule gave it |
   | Dated on the day or after it | The rule's status |
   | The first pull request's commits, dated on the day | The rule's status, which is `authorized` once their change is approved |
   | A direct push dated on the day or after it | `unauthorized`, until the chief engineer accepts it |

5. For a branch whose history was converted from Subversion, record its control commit in place of a day. The control commit is the branch's last converted commit. `<commit>` is its id, or its first seven characters or more. A converted commit keeps the date Subversion gave it, so a day cannot tell the converted history from a later copy of a commit, and the control commit can. The kit records a commit the store lists on the branch, so run the code load first, as [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) shows.

   PowerShell:

   ```powershell
   cm governance control --commit <commit> --by <name> --reason <reason>
   ```

   Bash:

   ```bash
   cm governance control --commit <commit> --by <name> --reason <reason>
   ```

   The kit prints the branch's name, `is controlled from commit`, the whole id, and the name. Run the code load again. The load reads from the server the commits the control commit reaches, and the next list reads each of them `converted`. Where a control commit is recorded, the control day does not apply to the branch.

6. Give the control change to the builds, as [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives. A build makes a store of its own, so the gate in a build has the control day, or the control commit, only from the decisions file on the integration branch. Until the file is there, each build stops on each commit before the control change that the rule flags.

## Further Repositories

For a further repository's integration branch, which the settings file names in its `code.repositories` section, add `--repository <further-repository>` to each `cm governance control` command on this page. The day or the commit then applies to that branch alone. Give it to that repository's builds as the Further Repositories section of [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives.

## Check

`before control` counts as passing. The branch check and the release audit pass those commits, and they are no findings of a release audit. In a build, the commits pass once the decisions file with the day is on the integration branch, as the last step gives.

`converted` counts as passing too. A commit made after the control commit, a copy of a converted commit among them, is judged by the rule.

A commit made before the day passes, whatever status the rule gives it, and keeps its pull request and its change in the list. The rule judges the first pull request's commits and each commit after them. Where a direct push came after the first pull request, leave the control day where it is, since a day that clears the push would clear each flagged pull request commit before it too. The chief engineer accepts the push instead, as [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md) shows. The same goes for the commit that started the repository where its date is the first pull request's day. That commit then reads `unauthorized` after this page, and the chief engineer accepts it. Recording another day replaces the one the store has, and the next list follows it. The kit refuses a day after today.

## Another Repository On The Branch

The kit stores the control day, the control commit, and the accepted commits under the branch's name. When you change the `code` section's `repository` line to a repository whose integration branch has the same name, the control day and the accepted commits apply to that repository as they are. Where the branch has a control commit and the new repository's branch does not have that commit, no commit reads `converted` after the code load. Record the new repository's control commit, as the step that records a converted branch's control commit shows.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No record store: <workspace-folder>/record.db; run cm record create` | The workspace folder has no store yet | Make the store and run the loads, as [First Run](First-Run.md) gives |
| `Give --by and --reason with the day` | The command has a day and lacks the name or the reason | Add both |
| `date <day> is not year-month-day` | The day is written another way | Write it as `2026-10-07` |
| `Settings file names no code.repository`, or `code.integration_branch` | The settings file lacks the `code` section or a line of it | Add the line the message names |
| `is after today` | The day is in the future | Give a day on or before today |
| `Give the day before --by and --reason` | The command has a name or a reason and no day | Put the day after `control` |
| `No commits of <repository> on <integration-branch> in the store; run cm record load code` | The step that lists the branch needs the loads | Run the loads |
| `Give --by and --reason with the commit` | The command has a commit and lacks the name or the reason | Add both |
| `<commit> is shorter than seven characters` | The commit is given by too few characters | Give its first seven characters or more |
| `<commit> is no commit the store lists on <branch>` | The commit is on another branch, or the code load has not run since it was pushed | Run the code load, then give the last converted commit of the integration branch |
| `<commit> names more than one commit on <branch>` | Two commits start with the characters given | Give more of its id |
