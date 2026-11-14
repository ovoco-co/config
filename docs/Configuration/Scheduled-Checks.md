# Scheduled Checks

Have the computer load the work items and the code and run the branch check each morning, so a commit with no approved change is found on the day it appears, and report a failed run. The configuration management lead sets this up once in each domain, after [ATC](ATC.md), and after [Test Area](../Installation/Test-Area.md) on Alpha. The check runs as a task of Windows Task Scheduler, under the kits' service account, whether or not a person is signed in. A check reads the store, so the script loads it first.

## Before You Begin

- cm-kit's workspace, and a terminal set up for the kits. See [Workspaces](../Installation/Workspaces.md).
- A token with the scopes Work Items (Read) and Code (Read), made by the account the team keeps for builds, since a person's token ends when that person leaves. See Two Tokens on [Pipelines](Pipelines.md).
- The password of the kits' service account, `<service-account>`, which Task Scheduler asks for once.

## Reporting Schedule

The configuration management lead also sets the reporting schedule, the days on which the status reports are run. The script can run those reports too. Add their commands after the loads. See Status Reports on [Reports](../User-Guide/Reports.md).

## Control Day

Record the day from which each commit on the integration branch needs an approved change. Without it, the commit that started the repository, and each one before the team took up the kit, reads `unauthorized`, and each run ends with 1. `<day>` is the day, written as year, month, and day with hyphens. `<name>` is the person who decided it, `<reason>` the reason in a few words, and `<plan-reference>` the part of the CM plan that names the milestone. Leave `--plan` out where the plan names none. Put quotation marks round a value with a space in it. Run it with `--dry-run` first, which leaves the store as it was.

PowerShell:

```powershell
cd <workspace-folder>
cm governance control <day> --by <name> --reason <reason> --plan <plan-reference> --dry-run
cm governance control <day> --by <name> --reason <reason> --plan <plan-reference>
```

Bash:

```bash
cd <workspace-folder>
cm governance control <day> --by <name> --reason <reason> --plan <plan-reference> --dry-run
cm governance control <day> --by <name> --reason <reason> --plan <plan-reference>
```

The kit prints the branch's name, `is controlled from`, the day, and the name. A commit dated before the day reads `before control`. A commit pushed without a pull request after the day reads `unauthorized` until it is accepted. See Acceptance on [Governance](../User-Guide/Governance.md). On Bravo, bring the decision to the builds. See Decisions File on [Pipelines](Pipelines.md).

## Check Script

### Script

Write the script `cm-checks.ps1` in the workspace folder. Task Scheduler runs it in PowerShell, from either shell. The script names the kit by its full path, since a scheduled task has no path line of yours. It stops with exit code 2 where a load could not run, such as when the token expired, so it checks no store that is out of date. Otherwise it ends with the branch check's exit code, which is 1 when a commit needs a person.

PowerShell:

```powershell
@'
$cm = "<kit-env>\Scripts\cm.exe"
& $cm --workspace "<workspace-folder>" record load work-items
if ($LASTEXITCODE -ge 2) { exit 2 }
& $cm --workspace "<workspace-folder>" record load code
if ($LASTEXITCODE -ge 2) { exit 2 }
& $cm --workspace "<workspace-folder>" change list
exit $LASTEXITCODE
'@ | Set-Content -Encoding Ascii <workspace-folder>\cm-checks.ps1
```

Bash:

```bash
cat > <workspace-folder>/cm-checks.ps1 <<'EOF'
$cm = "<kit-env>\Scripts\cm.exe"
& $cm --workspace "<workspace-folder>" record load work-items
if ($LASTEXITCODE -ge 2) { exit 2 }
& $cm --workspace "<workspace-folder>" record load code
if ($LASTEXITCODE -ge 2) { exit 2 }
& $cm --workspace "<workspace-folder>" change list
exit $LASTEXITCODE
EOF
```

The command prints no line, and the folder has `cm-checks.ps1`. In PowerShell the line `'@` starts at the left edge, with no space before it.

A load that ran and ends with 1 loaded the record and named an item in its report, such as a work item deleted on the server. The script goes on from it, so read the load reports under `output/reports` now and then.

### Run By Hand

Run it once, with the build account's token in the token variable.

PowerShell:

```powershell
$env:<token-variable> = "<token>"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File <workspace-folder>\cm-checks.ps1
$LASTEXITCODE
```

Bash:

```bash
export <token-variable>=<token>
powershell.exe -NoProfile -ExecutionPolicy Bypass -File <workspace-folder>/cm-checks.ps1
echo $?
```

The kit prints both load reports, then the branch list, and the exit code is 0 where each commit passes.

## Schedule

### Token For The Schedule's Account

The task runs as `<service-account>`, so that account's own variables need the token. Open a PowerShell window as that account, and set the variable for it, where it lasts across sessions. Keep the token out of the script file. `runas` asks for the account's password.

PowerShell:

```powershell
runas /user:<service-account> "powershell.exe -NoExit -Command [Environment]::SetEnvironmentVariable('<token-variable>', '<token>', 'User')"
```

Bash:

```bash
runas //user:<service-account> "powershell.exe -NoExit -Command [Environment]::SetEnvironmentVariable('<token-variable>', '<token>', 'User')"
```

A PowerShell window opens as the account, sets the variable, and stays open. Close it.

### Scheduler

Add a task that runs the script each day at 6:00 AM as the service account, whether or not it is signed in. `/RP` with no value makes `schtasks` ask for the account's password. In Git Bash, `MSYS_NO_PATHCONV=1` keeps Bash from reading the options that start with `/` as paths.

PowerShell:

```powershell
schtasks /Create /TN "cm checks" /TR "powershell.exe -NoProfile -ExecutionPolicy Bypass -File <workspace-folder>\cm-checks.ps1" /SC DAILY /ST 06:00 /RU <service-account> /RP
```

Bash:

```bash
MSYS_NO_PATHCONV=1 schtasks /Create /TN "cm checks" /TR "powershell.exe -NoProfile -ExecutionPolicy Bypass -File <workspace-folder>\cm-checks.ps1" /SC DAILY /ST 06:00 /RU <service-account> /RP
```

`schtasks` asks for the password, then prints `SUCCESS: The scheduled task "cm checks" has successfully been created.`

## Failed Run

Read the last run's result each morning, or have your site's monitoring read it. The result is the script's exit code: `0` where each commit passes, `1` where a commit needs a person, and `2` where a load could not run.

PowerShell:

```powershell
schtasks /Query /TN "cm checks" /V /FO LIST | Select-String "Last Run Time|Last Result"
```

Bash:

```bash
MSYS_NO_PATHCONV=1 schtasks /Query /TN "cm checks" /V /FO LIST | grep -E "Last Run Time|Last Result"
```

The command prints the time of the last run and its result. On a result of 1, read the branch list in the newest report under `output/reports`, and act on each row that does not pass. See Branch List on [Change Control](../User-Guide/Change-Control.md). On 2, read the load's report for the reason, such as an expired token. See [Token Renewal](../Maintenance/Token-Renewal.md).

## Examples

On the development computer, the workspace is `C:\cm\projects\cm-workspace`, and `<kit-env>` is `C:\cm\env\kit-env`. `cm governance control` with no day printed the policy in effect on each repository's integration branch, with the control day the lead recorded for each. Control Day's dry run on the default repository printed the decision and left the store as it was.

```text
DevMaster is controlled from 2026-10-29, decided by ProjectLead
Dry run: nothing written
```

The workspace had `cm-checks.ps1` already. Script's PowerShell block wrote the file again, and its SHA-256 hash was the same before and after.

Run By Hand ran the script in Windows PowerShell with the token set. Both loads printed their reports, and the branch list printed each repository's list. The script exited 1, since Data-Viewer and Workflow-Control had commits that need a person.

```text
Load work-items, 2026-11-14T16:56:05Z to 2026-11-14T16:56:06Z
New: work_item 2, work_item_state 1, iteration 0, work_item_field 0
Load code, 2026-11-14T16:56:06Z to 2026-11-14T16:56:19Z
New: commit 1, pull_request 1, pull_request_work_item 1, pull_request_vote 1, pull_request_commit 2
CM-System (DevMaster)
Route-Planner (Route-Planner-Dev)
Data-Viewer (Data-Viewer-Dev)
Workflow-Control (Workflow-Control-Dev)
```

The example has the reports' `New` lines and the lines that open each repository's list.

## Check

After the scheduled time, `output/reports` in the workspace has a load report from that time, with the time in its name, and the task's `Last Result` reads `0`.

To run another check on the schedule, add its command to the script after the loads. A check that counts days, such as `cm service support` or `cm document deliveries`, counts up to the day its sheet was last loaded, so load the sheet in the script first.

## Untested

Token For The Schedule's Account, Scheduler, Failed Run, and Check have not run. They need the kits' service account and its password, and the system has no service account. Its agent runs as the signed-in account, and the computer has no task named `cm checks`. The run that proves them is the four steps on a computer with the service account, then `Last Result` reading `0` after the scheduled time.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Environment variable CM_TOKEN is not set`, in the load report | The service account has no token variable | Give it the token. See Schedule. |
| `refused the credential (401)` | The token expired | Renew it, for the service account too. See [Token Renewal](../Maintenance/Token-Renewal.md). |
| `record.db is in use by another run` | A person ran a command while the script was writing | Let the next scheduled run go ahead |
| `ERROR: The user name or password is incorrect.`, from `schtasks` | The service account's password was typed wrong | Run the command again |
| PowerShell refuses to run `cm-checks.ps1` by hand | The computer's execution policy blocks scripts | Start it as the scheduler line does, with `powershell.exe -ExecutionPolicy Bypass -File cm-checks.ps1`, where your site allows it |
