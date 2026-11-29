# Scheduled Checks

Have the computer load the work items and the code and run the branch check each morning, so a commit pushed outside an approved change is found on the day it appears, and report a failed run. The configuration management lead sets this up once in each domain, after [ATC](ATC.md). After this page, the loads and the branch check run each morning, and a failed run leaves a sign you can read. The check runs as a task of Windows Task Scheduler, under the kits' service account, whether or not a person is signed in. A check reads the store, so the script loads it first.

## Before You Begin

- cm-kit's workspace, and a terminal set up for the kits. See [Workspaces](../Installation/Workspaces.md).
- A token with the scopes Work Items (Read) and Code (Read), made by the account the team keeps for builds, since a person's token ends when that person leaves. See Two Tokens on [Pipelines](Pipelines.md).
- The password of the kits' service account, `<service-account>`, which Task Scheduler asks for once.
- An account with administrator rights on the computer, for Service Account Rights and for a run of the task by hand.

## Reporting Schedule

The configuration management lead also sets the reporting schedule, the days on which the status reports are run. The script can run those reports too. Add their commands after the loads. See Status Reports on [Reports](../User-Guide/cm-kit/Reports.md).

## Control Day

Record the day from which each commit on the integration branch needs an approved change. Until it is recorded, the commit that started the repository, and each one before the team took up the kit, reads `unauthorized`, and each run ends with 1. `<day>` is the day, written as year, month, and day with hyphens. `<name>` is the person who decided it, `<reason>` the reason in a few words, and `<plan-reference>` the part of the CM plan that names the milestone. Give `--plan` only for a plan that names the milestone. Put quotation marks round a value with a space in it. Run it with `--dry-run` first, which leaves the store as it was.

PowerShell:

```powershell
cd <workspace-folder>
cm governance control <day> --by <name> --reason <reason> --plan <plan-reference> --dry-run
cm governance control <day> --by <name> --reason <reason> --plan <plan-reference>
```

Git Bash:

```bash
cd <workspace-folder>
cm governance control <day> --by <name> --reason <reason> --plan <plan-reference> --dry-run
cm governance control <day> --by <name> --reason <reason> --plan <plan-reference>
```

The kit shows the branch's name, `is controlled from`, the day, and the name. A commit dated before the day reads `before control`. A commit pushed straight to the branch after the day, outside a pull request, reads `unauthorized` until it is accepted. See Acceptance on [Governance](../User-Guide/cm-kit/Governance.md). On Bravo, bring the decision to the builds. See Decisions File on [Pipelines](Pipelines.md).

## Check Script

### Script

Write the script `cm-checks.ps1` in the workspace folder. Task Scheduler runs it in PowerShell, from either shell. The script names the kit by its full path, since a scheduled task reads the path of the account it runs as. It stops with exit code 2 where a load could not run, such as when the token expired, so it checks only a store the loads have just brought up to date. Otherwise it ends with the branch check's exit code, which is 1 when a commit needs a person.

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

Git Bash:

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

The next prompt appears when the command ends, and the folder has `cm-checks.ps1`. In PowerShell the line `'@` starts at the left edge, in the first column.

A load that ran and ends with 1 loaded the record and named an item in its report, such as a work item deleted on the server. The script goes on from it, so read the load reports under `output/reports` now and then.

### Run By Hand

Run it once, with the build account's token in the token variable.

PowerShell:

```powershell
$env:<token-variable> = "<token>"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File <workspace-folder>\cm-checks.ps1
$LASTEXITCODE
```

Git Bash:

```bash
export <token-variable>=<token>
powershell.exe -NoProfile -ExecutionPolicy Bypass -File <workspace-folder>/cm-checks.ps1
echo $?
```

The kit shows both load reports, then the branch list, and the exit code is 0 where each commit passes.

## Schedule

### Token For The Schedule's Account

The task runs as `<service-account>`, so that account's own variables need the token. Open a PowerShell window as that account, and set the variable for it, where it lasts across sessions. Keep the token out of the script file. `runas` asks for the account's password.

PowerShell:

```powershell
runas /user:<service-account> "powershell.exe -NoExit -Command [Environment]::SetEnvironmentVariable('<token-variable>', '<token>', 'User')"
```

Git Bash:

```bash
runas //user:<service-account> "powershell.exe -NoExit -Command [Environment]::SetEnvironmentVariable('<token-variable>', '<token>', 'User')"
```

A PowerShell window opens as the account, sets the variable, and stays open. Close it.

### Service Account Rights

Do these before the task runs as the service account. Make the kits' environments from a Python installed for all users, since the account cannot open a Python installed for your account alone. See Service Account Environments on [Kits](../Installation/Kits.md).

Give the account Modify on the workspace folder, where the loads write the store and the reports. Run this in a PowerShell window run as administrator. The right passes on to the files inside.

PowerShell:

```powershell
icacls <workspace-folder> /grant '<service-account>:(OI)(CI)M'
```

Git Bash:

```bash
MSYS_NO_PATHCONV=1 icacls '<workspace-folder>' /grant '<service-account>:(OI)(CI)M'
```

`icacls` shows `Successfully processed 1 files; Failed processing 0 files`.

Give the account the right Log on as a batch job, which Task Scheduler needs to start a task as the account while it is not signed in. `secedit` saves the computer's user rights to a file, the commands add the account to the right's line, and `secedit` applies the file. Run this as administrator. The Bash block passes the same lines to PowerShell.

PowerShell:

```powershell
$sid = (New-Object System.Security.Principal.NTAccount('<service-account>')).Translate([System.Security.Principal.SecurityIdentifier]).Value
secedit /export /cfg $env:TEMP\rights.inf /areas USER_RIGHTS
(Get-Content $env:TEMP\rights.inf) -replace '^(SeBatchLogonRight = .*)$', "`$1,*$sid" | Set-Content -Encoding Unicode $env:TEMP\rights.inf
secedit /configure /db $env:TEMP\rights.sdb /cfg $env:TEMP\rights.inf /areas USER_RIGHTS
Select-String SeBatchLogonRight $env:TEMP\rights.inf
```

Git Bash:

```bash
powershell.exe -NoProfile -Command - <<'EOF'
$sid = (New-Object System.Security.Principal.NTAccount('<service-account>')).Translate([System.Security.Principal.SecurityIdentifier]).Value
secedit /export /cfg $env:TEMP\rights.inf /areas USER_RIGHTS
(Get-Content $env:TEMP\rights.inf) -replace '^(SeBatchLogonRight = .*)$', "`$1,*$sid" | Set-Content -Encoding Unicode $env:TEMP\rights.inf
secedit /configure /db $env:TEMP\rights.sdb /cfg $env:TEMP\rights.inf /areas USER_RIGHTS
Select-String SeBatchLogonRight $env:TEMP\rights.inf
EOF
```

`secedit` says the task completed after each run, and the last line shows `SeBatchLogonRight` with the account's security identifier, `*S-1-5-21-` and its numbers, at its end. When the next prompt follows the `secedit` lines straight away, the file lacks the `SeBatchLogonRight` line. Add the line `SeBatchLogonRight = *` and the identifier under `[Privilege Rights]` in that case, and apply the file again.

### Scheduler

Add a task that runs the script each day at 6:00 AM as the service account, whether or not it is signed in. `/RP` given as the last word, with its value left out, makes `schtasks` ask for the account's password. In Git Bash, `MSYS_NO_PATHCONV=1` keeps Bash from reading the options that start with `/` as paths.

PowerShell:

```powershell
schtasks /Create /TN "cm checks" /TR "powershell.exe -NoProfile -ExecutionPolicy Bypass -File <workspace-folder>\cm-checks.ps1" /SC DAILY /ST 06:00 /RU <service-account> /RP
```

Git Bash:

```bash
MSYS_NO_PATHCONV=1 schtasks /Create /TN "cm checks" /TR "powershell.exe -NoProfile -ExecutionPolicy Bypass -File <workspace-folder>\cm-checks.ps1" /SC DAILY /ST 06:00 /RU <service-account> /RP
```

`schtasks` asks for the password, then shows `SUCCESS: The scheduled task "cm checks" has successfully been created.` Where the account lacks Log on as a batch job, it also shows `WARNING: The task is registered, but may fail to start. Batch logon privilege needs to be enabled for the task principal.` Give the account the right under Service Account Rights. The registered task stays as it is.

Before the computer has a service account, leave out `/RU <service-account> /RP`. The task then runs as you, with your sign-in, and only while you are signed in. Its `Logon Mode` reads `Interactive only`. Set the token in your own account's variables for it. See Token For Your Account on [Tokens](../Installation/Tokens.md).

### Unscheduled Run

Start the task once, so you need not wait for the morning. Then read its result. See Failed Run. A task that runs as another account than yours needs a PowerShell window run as administrator to start or read it. From an ordinary window, `schtasks` shows `ERROR: Access is denied.`

PowerShell:

```powershell
schtasks /Run /TN "cm checks"
```

Git Bash:

```bash
MSYS_NO_PATHCONV=1 schtasks /Run /TN "cm checks"
```

`schtasks` shows `SUCCESS: Attempted to run the scheduled task "cm checks".` The task runs in the background, and its `Status` reads `Running` until the script ends.

## Failed Run

Read the last run's result each morning, or have your site's monitoring read it. The result is the script's exit code: `0` where each commit passes, `1` where a commit needs a person, and `2` where a load could not run.

PowerShell:

```powershell
schtasks /Query /TN "cm checks" /V /FO LIST | Select-String "Last Run Time|Last Result"
```

Git Bash:

```bash
MSYS_NO_PATHCONV=1 schtasks /Query /TN "cm checks" /V /FO LIST | grep -E "Last Run Time|Last Result"
```

The command shows the time of the last run and its result. Before the task's first run, `Last Run Time` reads `11/30/1999 12:00:00 AM` and `Last Result` reads `267011`, which is Windows' code for a task that has not run yet. On a result of 1, read the branch list in the newest report under `output/reports`, and act on each row that does not pass. See Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md). On 2, read the load's report for the reason, such as an expired token. See [Token Renewal](../Maintenance/Token-Renewal.md). A run whose report is missing from the reports folder stopped before its first load, such as when the token variable is missing from the account the task runs as.

## Examples

On the development computer, the workspace was the `Proto` project's, `C:\cm\projects\proto-workspace`, and `<kit-env>` was `C:\cm\env\kit-env`. The settings file has `token_variable = "ADO_PAT"`, so the token variable was `ADO_PAT`. `cm governance control`, run to read the policy, showed the policy in effect on the integration branch, with the control day the lead recorded. Control Day's dry run, with that day, showed the decision and left the store as it was.

```text
Policy in effect on DevMaster
Control: from 2026-10-12, decided by cm-lead; plan not stated
DevMaster is controlled from 2026-10-12, decided by cm-lead
Dry run: nothing written
```

Script's PowerShell block wrote `cm-checks.ps1`. Its Bash block wrote the same lines with Unix line ends, so their SHA-256 hashes differed, and a comparison of their lines found them the same. Windows PowerShell runs either.

Scheduler's Bash block first ran with `/RU` and `/RP` left out, so the task ran as the signed-in account. It made the task and showed the `SUCCESS` line. Failed Run's query in Git Bash then read the task before its first run.

```text
Next Run Time:                        11/15/2026 6:00:00 AM
Logon Mode:                           Interactive only
Last Run Time:                        11/30/1999 12:00:00 AM
Last Result:                          267011
Run As User:                          cm-lead
```

The task was deleted with `schtasks /Delete /TN "cm checks" /F` and made again with the PowerShell block. `ADO_PAT` was missing from the account's variables at that point. Unscheduled Run started the task, and Failed Run read `2`. The reports folder kept the files it had, since the script stopped before its first load.

```text
Last Run Time:                        11/14/2026 3:51:12 PM
Last Result:                          2
```

A token with the scopes Work Items (Read) and Code (Read) was made and set in the account's variables as `ADO_PAT`. Run By Hand ran the script in Windows PowerShell with the token in the terminal. Both loads showed their reports, and the branch list read each commit `authorized`.

```text
Load work-items, 2026-11-14T21:51:54Z to 2026-11-14T21:51:56Z
New: work_item 9, work_item_state 5, iteration 0, work_item_field 0
Load code, 2026-11-14T21:51:58Z to 2026-11-14T21:52:27Z
New: commit 1, pull_request 1, pull_request_work_item 1, pull_request_vote 1, pull_request_commit 2
Commit    Author  Date                  Pull request  Change  Type     Title                             State     Approved by  Approved at               Status
5d49d40a  cm-lead 2026-11-14T21:42:00Z  1528          3856    Feature  Point the ring count procedur...  Approved  cm-lead      2026-11-14T21:35:29.333Z  authorized
```

Run By Hand's Bash block in Git Bash showed `0`. Unscheduled Run started the task again, and Failed Run's PowerShell and Bash blocks each read `0`. The reports folder had the `work-items-` and `code-` reports of that run.

```text
Last Run Time:                        11/14/2026 3:52:29 PM
Last Result:                          0
```

The example has the reports' `New` lines and the first row of the branch list.

The task was then made again to run as the service account, with `/RU` and `/RP`. The account's `ADO_PAT` was set in its own variables. `schtasks` made the task and showed the batch logon warning.

```text
WARNING: The task is registered, but may fail to start. Batch logon privilege needs to be enabled for the task principal.
```

The account was given Log on as a batch job with `secedit`, as an administrator. Unscheduled Run, from an ordinary window, showed `ERROR: Access is denied.`, and from a window run as administrator it started the task. The first run read `2` and stopped before writing a report, since the environments under `C:\cm\env` were made from the signed-in account's Python. They were made again under Service Account Environments on Kits, and the account was given Modify on `C:\cm\projects\proto-workspace`. The next run read `1`, and wrote both load reports. Result 1 means a commit on the branch needs a person. See Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md).

```text
Last Result:                          1

Name                            LastWriteTime
----                            -------------
work-items-20261115-000452.json 11/14/2026 6:04:55 PM
code-20261115-000456.json       11/14/2026 6:05:04 PM
```

## Check

After the scheduled time, `output/reports` in the workspace has a load report from that time, with the time in its name, and the task's `Last Result` reads `0`.

To run another check on the schedule, add its command to the script after the loads. A check that counts days, such as `cm service support` or `cm document deliveries`, counts up to the day its sheet was last loaded, so load the sheet in the script first.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Environment variable CM_TOKEN is not set`, in the load report | The token variable is missing from the service account's variables | Give it the token. See Schedule. |
| `refused the credential (401)` | The token expired | Renew it, for the service account too. See [Token Renewal](../Maintenance/Token-Renewal.md). |
| `record.db is in use by another run` | A person ran a command while the script was writing | Let the next scheduled run go ahead |
| `record.db is format 1; cm-kit`, then the version, `writes format 2`, in the load report | A higher cm-kit version was installed, and the store waits for its upgrade | Run `cm workspace upgrade` in the workspace. See Workspace Upgrade on [Upgrades](../Maintenance/Upgrades.md) |
| `cm.lock is in use by another run` | `cm workspace upgrade` was running when the task started | Let the next scheduled run go ahead |
| `ERROR: The user name or password is incorrect.`, from `schtasks` | The service account's password was typed wrong | Run the command again |
| `WARNING: The task is registered, but may fail to start. Batch logon privilege needs to be enabled for the task principal.`, from `schtasks /Create` | The service account lacks the right Log on as a batch job | Give it the right. See Service Account Rights. |
| `ERROR: Access is denied.`, from `schtasks /Run` or `schtasks /Query` | The task runs as another account, and your window is an ordinary one, not run as administrator | Open PowerShell as administrator, and run the command again |
| `Last Result` reads `2`, the reports folder's newest report is from a run before it, and the script runs in your own window | The kits' environments were made from a Python installed for your account alone, which the service account cannot open | Make the environments again from a Python installed for all users. See Service Account Environments on [Kits](../Installation/Kits.md). |
| `Last Result` reads `267011` | The task has not run since it was made | Wait for the scheduled time, or start it. See Unscheduled Run. |
| `Last Result` reads `2`, and the reports folder's newest report is from a run before it | The token variable is missing from the account the task runs as, so the script stopped before its first load | Set the token for that account. See Schedule. |
| PowerShell refuses to run `cm-checks.ps1` by hand | The computer's execution policy blocks scripts | Start it as the scheduler line does, with `powershell.exe -ExecutionPolicy Bypass -File cm-checks.ps1`, where your site allows it |
