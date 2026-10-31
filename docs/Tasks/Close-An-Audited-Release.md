# Close An Audited Release

Close a release whose audit is decided, so the gate judges only the commits after it. The configuration management lead does this on the chief engineer's decision, once each finding of the release's audit is accepted or resolved. A closed release is the team's internal baseline of its development line, tied to the commit its tag marks. It neither sets nor changes a customer baseline, which changes only through the customer's change process. [Baselines And Audits](../Concepts/Baselines-And-Audits.md) explains how the two relate.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs.
- The release audited, and each of its findings accepted or resolved, so its findings list reads `The release may ship`, as [Run The Baseline Audit](Run-The-Baseline-Audit.md) gives.
- The chief engineer's decision to close it, in writing, in the form [Role Guide](../Overviews/Role-Guide.md) gives under Decision Form. Where findings were accepted at the audit, the classification of the acceptance the close makes of them.
- The release's tag annotated, as [Tag A Release](Tag-A-Release.md) gives.
- Each build agent with the kit that reads a closed release. A build with an earlier kit reads no closed release, and stops on the flagged commits beneath it as before. Put the kit's wheel in the agent's wheel folder before the decisions file that closes a release reaches the integration branch, as [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) gives under Update The Kit.

## Steps

### Read The Findings

`<tag>` is the release's tag.

PowerShell:

```powershell
cm governance findings <tag>
```

Bash:

```bash
cm governance findings <tag>
```

The verdict line under the findings reads `The release may ship`. A table of the corrective actions still open can follow it.

### Record The Close

`<name>` is the chief engineer's name, and `<reason>` the reason in a few words. Add `--classification <class>` where findings were accepted at the audit.

PowerShell:

```powershell
cm governance close <tag> --by <name> --reason <reason>
```

Bash:

```bash
cm governance close <tag> --by <name> --reason <reason>
```

The kit prints `Release`, the tag, the branch, `is closed at commit`, and the first eight characters of the commit its tag marks. Where findings were accepted at the audit, a line names the acceptance the close made of them.

### Load The Code

The code load keeps the commits the closed release's commit reaches, from the server's history.

PowerShell:

```powershell
cm record load code
```

Bash:

```bash
cm record load code
```

### Bring The Close To The Builds

Bring the decisions file to the integration branch, as [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives. The file gives the close under `closed_releases`.

## Check

List the branch.

PowerShell:

```powershell
cm change list
```

Bash:

```bash
cm change list
```

A commit the release's commit reaches reads `closed` where its own status does not pass, and `closed` passes. A commit after the release is judged by the rule as before. `cm governance control` prints the line `Closed release:` with the tag and its commit.

In each build, the gate checks that the closed release's commit is still on the integration branch and that its tag still marks that commit on the server. Where either fails, the gate stops the build and its log names the release. Each tag load names a closed release whose tag moved, on its line `Closed releases whose tag moved:`, and exits 1.

A later release audit judges the commits since the release before, as before, so closing a release changes no release audit.

## Withdraw A Close

PowerShell:

```powershell
cm governance close <tag> --withdraw --by <name>
```

Bash:

```bash
cm governance close <tag> --withdraw --by <name>
```

The record stays, marked withdrawn, and after the next code load the commits read their own status again. Bring the withdrawal to the builds the same way.

## Untested

A build of the integration branch on the Windows agent, with a decisions file that closes a release brought in by a pull request, is still to be run end to end.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Release <tag> may not ship: <count> findings open or overdue` | A finding is still open | Have each finding accepted or resolved, as [Run The Baseline Audit](Run-The-Baseline-Audit.md) gives |
| `Give --classification for the <count> findings accepted at the audit` | Findings were accepted at the audit, and the close makes them an acceptance | Add the classification the chief engineer gives |
| `No tag <tag> in the store; run cm record load tags` | The tag load has not read the tag | Run `cm record load tags` |
| `Closed release <tag>: its commit <commit> is not on <integration-branch>` | The branch's history no longer has the release's commit | Ask the chief engineer. Withdraw the close, and investigate how the branch was rewritten |
| `Closed release <tag>: its tag marks <commit> on the server, not <commit>` | The tag was moved after the close | Ask the build engineers why the tag moved. Withdraw the close, or put the tag back |
| `Release <tag> is not closed on <integration-branch>` | `--withdraw` named a release that is not closed | Check the tag against `cm governance control` |
