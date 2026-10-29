# Accept A Commit On The Branch

Record that a named person accepted a commit the rule flags on the integration branch, and give that decision to the builds. The configuration management lead does this on the chief engineer's decision, when a flagged commit cannot be made to pass. A commit pushed without a pull request is the usual case; a commit whose change the product owner will not approve is another. The commit stays in the branch's history either way, also where a later pull request reverts its work. Until it is accepted, the branch check exits 1, the gate stops each build of the branch, and a release audit that covers the commit fails. [Changes](../Concepts/Changes.md) explains the rule.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. The settings file has the `code` section. These commands need no token.
- The work items and the code loaded. [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) shows the loads, which need a token.
- The name of the person who accepted the commit, and the reason in a few words. The chief engineer gives both in writing, in the form [Role Guide](../Overviews/Role-Guide.md) gives under Decision Form. The chief engineer reads the commit's files on the server's commit page first, as [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) shows under Person Who Pushed.
- The finding's owner recorded, where the commit is a finding of a release, as [Run The Baseline Audit](Run-The-Baseline-Audit.md) shows in the step that assigns an owner. The finding then reads `resolved` once the commit is accepted. Without an owner it leaves the list, and the record does not show it was a finding.

## Steps

1. List the branch, and find the row of the flagged commit. The `Commit` column has the commit's id as the next steps need it.

   PowerShell:

   ```powershell
   cm change list
   ```

   Bash:

   ```bash
   cm change list
   ```

2. Record the acceptance as a dry run. `<commit>` is the id from the list, `<name>` is the person who accepted the commit, and `<reason>` is the reason, in quotation marks. Put quotation marks round a name that has a space in it.

   PowerShell:

   ```powershell
   cm governance settle <commit> --by <name> --reason <reason> --dry-run
   ```

   Bash:

   ```bash
   cm governance settle <commit> --by <name> --reason <reason> --dry-run
   ```

   The kit prints the commit, the branch, and the name, then `Dry run: nothing written`.

3. Record the acceptance.

   PowerShell:

   ```powershell
   cm governance settle <commit> --by <name> --reason <reason>
   ```

   Bash:

   ```bash
   cm governance settle <commit> --by <name> --reason <reason>
   ```

   The kit prints `Commit`, the first eight characters of the commit's id, the branch, `is accepted by`, and the name.

4. List the accepted commits.

   PowerShell:

   ```powershell
   cm governance settled
   ```

   Bash:

   ```bash
   cm governance settled
   ```

   The kit prints a row for each accepted commit, with the person, the reason, and the time.

5. Give the decision to the builds, as [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives. Until the decisions file with the acceptance is on the integration branch, each build stops on the commit as before.

## Further Repositories

For a commit on a further repository's integration branch, which the settings file names in its `code.repositories` section, add `--repository <further-repository>` to each `cm governance settle` and `cm governance settled` command on this page. Find the commit with `cm change list --repository <further-repository>`. Give the acceptance to that repository's builds as the Further Repositories section of [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives.

## Check

List the branch again. The accepted commit reads `accepted` in the `Status` column, and `accepted` counts as passing. The command exits 0 once each row passes.

Once the file is on the integration branch, the commit reads `accepted` in the builds as well, and the gate passes when the commit being built and the commits beneath it pass, as [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives under Check.

To take an acceptance back, run `cm governance settle <commit> --withdraw`. The commit reads its earlier status again in the next list. Give the withdrawal to the builds the same way, as [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Commit <commit> is not on <integration-branch> in the store` | The id is mistyped, or names a commit on another branch | Copy the id from `cm change list` |
| `Give eight characters or more of the commit` | The id given is shorter than eight characters | Copy the id from `cm change list` |
| `Commit <commit> matches <count> commits on <integration-branch>` | The eight or more characters given begin more than one commit's id | Give more of the id |
| `reads authorized; it needs no acceptance`, or the same with `before control` | The commit passes already | Leave it as it is |
| `Give --by and --reason with the commit` | The command lacks the name or the reason | Add both |
| `--withdraw takes the commit alone` | The command has `--withdraw` with a name or a reason | Remove `--by` and `--reason` |
| `has no acceptance to withdraw` | The commit is not accepted | Check the id against `cm governance settled` |
| `No commits of <repository> on <integration-branch> in the store; run cm record load code` | The list needs the loads | Run the loads |
| `No work items in the store; run cm record load work-items` | The list needs the loads | Run the loads |
| `unrecognized arguments`, then part of a name | A name with a space in it has no quotation marks round it | Put quotation marks round the name |
