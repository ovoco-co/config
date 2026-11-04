# Accept A Commit On The Branch

Settle a commit the rule flags on the integration branch: correct it where its trace can be restored, and where it cannot, record an acceptance of it that the chief engineer approves, and give that decision to the builds. The configuration management lead does this when a branch check or a build flags a commit. A commit pushed without a pull request is the usual case for an acceptance; a commit whose change the product owner will not approve is another. One acceptance can cover a run of flagged commits, such as the commits of the weeks after control while the team learns to link its pull requests. Until each flagged commit is settled, the branch check exits 1, the gate stops each build of the branch, and a release audit that covers the commit fails. [Change](../Overviews/Change.md) explains the rule, and [Report For A Set Period](Report-For-A-Set-Period.md) covers a period in which the gate reports and does not stop.

An acceptance is the team's own disposition on its development line. It stands in for no deviation or waiver against the customer's baselines.

## Words On This Page

| Word | What it is |
| --- | --- |
| Acceptance | A record that names the flagged commits it covers, why they are accepted, what caused them, and the action that keeps them from recurring, with its owner and due day. Its identifier is `A-` and a number |
| Run | The commits from one commit through a later one on the branch. The kit reads the run from the server's history, so it covers the commits merged in between |
| Disposition | The chief engineer's decision on an acceptance: `approved`, `deferred`, `disapproved`, or `closed` once its corrective action is done. It is `proposed` until then |

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. The settings file has the `code` section.
- The work items and the code loaded, as [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) shows. Proposing a run reads the server's history, so it needs a token with the scope Code (Read), as [Make A Personal Access Token](Make-A-Personal-Access-Token.md) gives.
- For an acceptance, the fields the chief engineer and you agree, in the form [Role Guide](../Overviews/Role-Guide.md) gives under Decision Form: the classification, `minor` or `major`, by the criteria of the program's CM plan; the justification; the cause; the corrective action, with its owner and due day. The chief engineer reads each commit's files on the server's commit page first, as [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) shows under Person Who Pushed.
- The finding's owner recorded, where the commit is a finding of a release, as [Run The Baseline Audit](Run-The-Baseline-Audit.md) shows under Assign The Findings. The finding then reads `resolved` once the commit is accepted.

## Steps

### List The Flagged Commits

PowerShell:

```powershell
cm change list
```

Bash:

```bash
cm change list
```

Each row that does not read `authorized`, `before control`, `accepted`, `converted`, `promotion`, or `closed` is flagged. The `Commit` column has each commit's id as the next steps need it. The rows run newest first.

### Correct What Can Be Corrected

Correct a commit first where its trace can be restored, so an acceptance covers only the commits that cannot be.

| Status | Correction |
| --- | --- |
| `unlinked` | The developer links the pull request to its Feature or parentless Bug, as [Link A Pull Request By Hand](Link-A-Pull-Request-By-Hand.md) shows |
| `unapproved` | The product owner approves the change, where they will |
| `bypassed` | The product owner approves the change, and the team lead says why the policies were bypassed |

Load the work items and the code again, and list the branch. A corrected commit reads `authorized`. The commits still flagged are the ones to accept, such as a commit pushed without a pull request, which reads `unauthorized`.

### Propose The Acceptance

For one commit, give its id. `<commit>` is the id from the list. `<name>` is your name. `<reason>` is the justification, `<class>` the classification, `<cause>` the cause, `<action>` the corrective action, `<owner>` its owner, and `<due-day>` its due day as year-month-day. Put quotation marks round each value that has a space in it.

PowerShell:

```powershell
cm governance settle <commit> --by <name> --reason <reason> --classification <class> --cause <cause> --action <action> --owner <owner> --due <due-day>
```

Bash:

```bash
cm governance settle <commit> --by <name> --reason <reason> --classification <class> --cause <cause> --action <action> --owner <owner> --due <due-day>
```

For a run, give `--from <from-commit>` and `--through <through-commit>` in place of the commit. `<from-commit>` is the oldest flagged commit of the run, the lowest in the list, and `<through-commit>` the newest, the highest.

PowerShell:

```powershell
cm governance settle --from <from-commit> --through <through-commit> --by <name> --reason <reason> --classification <class> --cause <cause> --action <action> --owner <owner> --due <due-day>
```

Bash:

```bash
cm governance settle --from <from-commit> --through <through-commit> --by <name> --reason <reason> --classification <class> --cause <cause> --action <action> --owner <owner> --due <due-day>
```

The kit prints `Acceptance A-1 proposed for`, the count of its commits, the branch, and your name, then a row for each commit it covers, with its pull request, status, and date. The commits of the run that pass are left out and keep their status. A line `Evidence:` names the file that keeps the list. The commits read as before until the chief engineer approves. `--description <description>`, `--limitations <limitations>`, and `--closure <closure>` add those fields, and `--dry-run` checks the proposal and leaves the store as it was.

### Record The Chief Engineer's Decision

Send the chief engineer the identifier and the evidence file. The chief engineer reads the list and gives you the decision in writing, as [Role Guide](../Overviews/Role-Guide.md) gives under Decision Form. Record it with the identifier. `<acceptance-id>` is the identifier the proposal printed, and `<name>` the chief engineer's name.

PowerShell:

```powershell
cm governance settle <acceptance-id> --approve --by <name>
```

Bash:

```bash
cm governance settle <acceptance-id> --approve --by <name>
```

The kit prints `Acceptance`, the identifier, the branch, `is approved by`, and the name. Where the chief engineer defers or disapproves it, record that with `--defer` or `--disapprove` in place of `--approve`, with `--reason <reason>`. The acceptance stays on record either way. The kit refuses an approval where a commit of the acceptance reads otherwise than when you proposed it, and names each such commit. Propose it again then.

### Bring The Decision To The Builds

Give the decision to the builds, as [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives. Until the decisions file with the approved acceptance is on the integration branch, each build stops on the commits as before.

### Follow The Corrective Action

List the acceptances.

PowerShell:

```powershell
cm governance settled
```

Bash:

```bash
cm governance settled
```

The kit prints a row for each acceptance, with its classification, disposition, what it covers, and its corrective action's owner, due day, and state. An action open past its due day reads `overdue`. Each release's findings list names the approved acceptances whose action is open, under `Corrective actions open:`, so the chief engineer reviews each one at least once a release. Where the chief engineer sets a new due day, record it.

PowerShell:

```powershell
cm governance settle <acceptance-id> --reschedule --due <due-day> --by <name>
```

Bash:

```bash
cm governance settle <acceptance-id> --reschedule --due <due-day> --by <name>
```

Once the action is done, record the close. The commits stay accepted.

PowerShell:

```powershell
cm governance settle <acceptance-id> --close --by <name> --reason <reason>
```

Bash:

```bash
cm governance settle <acceptance-id> --close --by <name> --reason <reason>
```

Bring each of these to the builds as Bring The Decision To The Builds gives.

## Further Repositories

For a commit on a further repository's integration branch, which the settings file names in its `code.repositories` section, add `--repository <further-repository>` to each `cm governance settle` and `cm governance settled` command on this page. Find the commit with `cm change list --repository <further-repository>`. Give the acceptance to that repository's builds as the Further Repositories section of [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives.

## Withdraw An Acceptance

To take an acceptance back, record its withdrawal with your name. The record stays, with who withdrew it and when, and its commits read their own status again in the next list.

PowerShell:

```powershell
cm governance settle <acceptance-id> --withdraw --by <name>
```

Bash:

```bash
cm governance settle <acceptance-id> --withdraw --by <name>
```

A commit an earlier version of the kit accepted on its own is listed under the acceptances, and is withdrawn by its id in place of the identifier. Give the withdrawal to the builds as [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives.

## Check

List the branch again. Each commit the approved acceptance covers reads `accepted` in the `Status` column, and `accepted` counts as passing. The command exits 0 once each row passes. `cm change list --json` gives each row's own status beside it, and the acceptance that covers it.

Once the file is on the integration branch, the commits read `accepted` in the builds as well, and the gate passes when the commit being built and the commits beneath it pass, as [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives under Check. The build's log names the acceptance on its line `Acceptances:`.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Commit <commit> is not on <integration-branch> in the store` | The id is mistyped, or names a commit on another branch | Copy the id from `cm change list` |
| `Give eight characters or more of the commit` | The id given is shorter than eight characters | Copy the id from `cm change list` |
| `Commit <commit> matches <count> commits on <integration-branch>` | The eight or more characters given begin more than one commit's id | Give more of the id |
| `No commit of these needs an acceptance; each passes` | Each commit given passes already | Leave it as it is |
| `Give --reason, --classification` and the other fields | The proposal lacks a field | Add each field the message names |
| `is covered by <acceptance-id>, which is in effect` | An approved acceptance covers the commit already | Leave it as it is, or withdraw that acceptance first |
| `does not reach commit <from-commit>; give the older first` | The `--through` commit is older than the `--from` commit, or on another line | Give the oldest flagged commit as `--from` and the newest as `--through` |
| `<acceptance-id>'s commits changed since it was proposed` | A commit was corrected, or flagged otherwise, after the proposal | Propose the acceptance again |
| `<acceptance-id> is <disposition>; it cannot be approved` | The acceptance was disapproved or closed already | Propose a new acceptance |
| `Give <acceptance-id> one of --approve` and the others | The identifier was given with no disposition | Add the disposition the chief engineer gave |
| `has no acceptance to withdraw` | The commit has no acceptance of an earlier kit | Withdraw the acceptance by its identifier |
| `Environment variable <token-variable> is not set` | Proposing a run reads the server | Set the token, as [Make A Personal Access Token](Make-A-Personal-Access-Token.md) gives |
| `No commits of <repository> on <integration-branch> in the store; run cm record load code` | The list needs the loads | Run the loads |
| `No work items in the store; run cm record load work-items` | The list needs the loads | Run the loads |
| `unrecognized arguments`, then part of a value | A value with a space in it has no quotation marks round it | Put quotation marks round the value |
