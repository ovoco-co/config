# Report For A Set Period

Let the gate report a flagged commit and not stop the build, for a period that ends by itself on a day you set. The configuration management lead records the period on the chief engineer's decision, for a team new to the rule while it learns to bring each commit in under an approved change. The release audit still judges each release, so a flagged commit is a finding before the release ships. A period is an acceptance whose effectivity is a period, with a cause and a corrective action like any other, as [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md) gives.

A period meant to last is a change to the branch's policy through the program's CM plan, and the kit refuses an end day further ahead than the settings file allows.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. The settings file has the `code` section.
- The longest period the team allows, in days, on the `code` section's `report_period_days` line. It is 90 days where the line is absent. [Settings File](../Reference/Settings-File.md) gives the line.
- The chief engineer's decision in writing, in the form [Role Guide](../Overviews/Role-Guide.md) gives under Decision Form, with the period's end day and the acceptance's fields. Its corrective action is the team's plan to meet the rule by the end day.
- Each build that should report runs `cm pipeline gate` without `--stop`. The deployment gate runs with `--stop`, as [Add The Deployment Gate To A Pipeline](Add-The-Deployment-Gate-To-A-Pipeline.md) gives, so a deployment stops on a flagged commit in any period.

## Steps

### Propose The Period

`<report-end-day>` is the last day of the period, as year-month-day. The other values are the acceptance's fields, as [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md) gives under Propose The Acceptance.

PowerShell:

```powershell
cm governance settle --report --until <report-end-day> --by <name> --reason <reason> --classification <class> --cause <cause> --action <action> --owner <owner> --due <due-day>
```

Bash:

```bash
cm governance settle --report --until <report-end-day> --by <name> --reason <reason> --classification <class> --cause <cause> --action <action> --owner <owner> --due <due-day>
```

The kit prints `Acceptance`, the identifier, `proposed for a report period on`, the branch, `until`, the end day, and your name, then the evidence file. The period runs from today through the end day once it is approved.

### Record The Chief Engineer's Approval

PowerShell:

```powershell
cm governance settle <acceptance-id> --approve --by <name>
```

Bash:

```bash
cm governance settle <acceptance-id> --approve --by <name>
```

The kit prints that the acceptance is approved.

### Bring The Period To The Builds

Bring the decisions file to the integration branch, as [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives. The file gives the period under `report_until`.

## Check

Print the branch's policy in effect.

PowerShell:

```powershell
cm governance control
```

Bash:

```bash
cm governance control
```

The line `Report period:` names the acceptance and `until` the end day.

In a build of the integration branch with a flagged commit, the gate's log prints `Reported, not stopped:` with the acceptance and the end day, the build goes on, and the gate's evidence file names the mode `report`. From the day after the end day the gate stops the build as before, and prints that the period ended. The release audit and the release's findings list judge each release as before.

## Untested

A build inside a period on the Windows agent, with the gate's evidence published, is still to be run end to end with a decisions file brought in by a pull request.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `End day <report-end-day> is more than <count> days after <day>` | The end day is further ahead than `report_period_days` allows | Choose an earlier end day. A longer period is a change to the branch's policy |
| `End day <report-end-day> is before <day>` | The end day has passed | Choose today or a later day |
| `Give --until, the last day of the report period, with --report` | The command lacks the end day | Add `--until` |
| `--report takes no commit` | The command names a commit or a run as well | Remove the commit, `--from`, and `--through` |
| `Report period <acceptance-id> ended <report-end-day>; the gate stops` | The period ended | Settle the flagged commits, as [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md) gives, or propose a new period with its own justification |
| `gives report period <acceptance-id>, which is proposed` | The decisions file names a period the chief engineer has not approved | Record the approval, write the file again, and bring it in |
