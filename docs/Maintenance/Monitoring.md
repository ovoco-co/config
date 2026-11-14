# Monitoring

Watch the system for the signs that it is healthy, and act on the first sign that it is not. The configuration management lead reads the kit's signs, the pipeline engineer the build agent's, and the server's administrator the server's. The kits send no alert of their own, so a person reads these signs, or your site's monitoring reads them.

## Signs

| Thing to watch | Healthy sign | Section |
| --- | --- | --- |
| The scheduled check | Its last result is `0`, and a load report has this morning's time | Scheduled Check |
| The record store | `cm record status` lists the record types with their row counts | Record Store |
| The server and the token | `cm pipeline policies` reads the server and exits 0 | Server And Token |
| The token's day | The token's row on the server shows a day still ahead | Token Day |
| The build agent | The agent's service reads `Running`, and its row on the server reads Online | Build Agent |
| The server's job agent | The service `TFSJobAgent` reads `Running` | Server Job Agent |
| ATC's evidence store | Each run reads `intact`, and the store's drive has free space | Evidence Store |

## Scheduled Check

Read the last result of the task `cm checks` each morning. See Failed Run on [Scheduled Checks](../Configuration/Scheduled-Checks.md) for the command and for what each result means.

Then check that the loads ran. List the newest files of the workspace's reports folder.

PowerShell:

```powershell
Get-ChildItem <workspace-folder>\output\reports | Sort-Object LastWriteTime | Select-Object -Last 3 Name, LastWriteTime
```

Bash:

```bash
ls -lt <workspace-folder>/output/reports | head -4
```

The list has a file named `work-items-` and a file named `code-`, each with this morning's time in its name. A newest file from an earlier day means the task did not run, or stopped before the loads. A load that could not start, such as with no token in the task's environment, writes no report, and the task's last result reads `2`.

## Record Store

Read the store's row counts. Run it in the workspace folder.

PowerShell:

```powershell
cm record status
```

Bash:

```bash
cm record status
```

The command shows each record type with its count of rows, and exits 0.

```text
Record type               Rows
work_item                 435
work_item_state           291
```

A count that fell since the last reading needs a reason, such as a workspace emptied for a rehearsal. A command that stops with `in use by another run` met a load that was writing. Run it again after the load.

## Server And Token

Read the branch policies. One run shows that the server answers, that the token is good, and that each repository's gate step is in its build.

PowerShell:

```powershell
cm pipeline policies
```

Bash:

```bash
cm pipeline policies
```

The first line reads `As of` and the time the kit read the server. Each stated policy and each `Gate step` row reads `present`, and the command exits 0. The last line names the evidence file. A row that reads another result is a setting changed on the server. See [Server Setting Changes](Server-Setting-Changes.md).

A command that exits 2 with `refused the credential (401)` or `Could not reach` did not read the server. See [Server Connection](../Troubleshooting/Server-Connection.md), which has a token check that uses no part of the kit.

## Token Day

A token stops on the day chosen when it was made, and the server sends no warning. In a browser, open `<collection>/_usersSettings/tokens`, the Personal access tokens page. `<collection>` is the address of the collection. Read each token's row for the day it expires. The kit has no command that reads the day. Write the day of each token in your calendar when you make it, the build's token and the scheduled check's among them. Renew a token a few days before its day. See [Token Renewal](Token-Renewal.md).

## Build Agent

Do this on the agent's computer. The pipeline engineer checks that the agent's service runs. See Service Check on [Build Agent](../Configuration/Build-Agent.md) for the command. Then read the agent's row on the server, which reads Online while the agent takes jobs. See Check on the same page for the page and for the commands that ask the server.

An agent that reads `offline` while its service runs cannot reach the server. A pull request's build then stays queued and names no agent.

## Server Job Agent

Do this on the computer that runs Azure DevOps Server. The server's administrator does it. The server runs its background jobs in a Windows service named `TFSJobAgent`, which Windows shows as Azure DevOps Server Background Job Agent.

PowerShell:

```powershell
Get-Service TFSJobAgent
```

Bash:

```bash
powershell.exe -NoProfile -Command "Get-Service TFSJobAgent"
```

The command lists the service with the status `Running`.

```text
Status   Name               DisplayName
------   ----               -----------
Running  TFSJobAgent        Azure DevOps Server Background Job ...
```

Where the status reads `Stopped`, the server's administrator starts the service.

## Evidence Store

### Runs

Check that each ATC run's files are as the build stored them. `<evidence-store>` is the folder the settings file's `evidence_store` line names. Collect the runs first, so the check covers the builds since the last collect. The check works out each file's checksum again, so it takes longer as the store grows.

PowerShell:

```powershell
cm pipeline collect
cm pipeline runs --verify
```

Bash:

```bash
cm pipeline collect
cm pipeline runs --verify
```

The collect shows the count of run records it read and the count that were new. The second command lists each run, newest first, and its last column reads `intact`. It exits 0.

```text
Stored at             Repository    Build  Branch                Commit    Result  ATC version  Files  Evidence
2026-11-11T22:53:00Z  <repository>  1838   <integration-branch>  a10c28fc  passed  <atc-build>  31     intact
```

A run that reads `altered` or `missing` makes the command exit 1. Restore the store from its copy. See ATC Evidence Store, under Restore, on [Backups And Restores](Backups-And-Restores.md).

### Disk

Each ATC build adds a run's folder to the store, and no kit command deletes one. Read the free space of the store's drive.

PowerShell:

```powershell
Get-PSDrive (Get-Item <evidence-store>).PSDrive.Name
```

Bash:

```bash
df -h '<evidence-store>'
```

PowerShell shows the drive with its used and free space in gigabytes, and Bash shows the same with the share in use.

```text
Name           Used (GB)     Free (GB) Provider      Root
----           ---------     --------- --------      ----
C                 429.23        523.66 FileSystem    C:\
```

A full drive leaves a build no room to store its run. Ask your site for the free space it wants kept, and have the drive made larger before the store reaches it.

## Examples

On the development computer, the signs were read on the system's install and on the evaluation server. The computer had no task named `cm checks`, so no last result was there to read. The newest files of `C:\cm\projects\proto-workspace\output\reports` showed the loads had not run that morning, since the newest `code-` file was twelve days old.

```text
Name                               LastWriteTime
----                               -------------
code-20261102-140727.json          11/2/2026 8:07:39 AM
status-reviews-20261102-140759.csv 11/2/2026 8:07:59 AM
collect-20261114-160524.json       11/14/2026 10:05:26 AM
```

`cm record status` exited 0. `cm pipeline policies` read the server and exited 0 with each row `present`.

```text
As of 2026-11-14T16:05:22Z (server read)
Repository  Policy                            Result   Detail
Proto       Minimum number of reviewers       present
Proto       Work item linking                 present
Proto       Build Proto ATC build             present
Proto       Require a merge strategy          present
Proto       Required reviewers Team Leads     present
Proto       Required reviewers Project Leads  present
Proto       Required reviewers DBA            present
Proto       Gate step                         present  Proto ATC build, /azure-pipelines-atc-windows.yml
Evidence: C:\cm\projects\proto-workspace\output\evidence\policies-20261114-160522.json
```

`cm pipeline collect` read 50 run records, 8 of them new, and `cm pipeline runs --verify` read each run `intact` and exited 0.

```text
Stored at             Repository  Build  Branch         Commit    Result  ATC version     Files  Evidence
2026-11-13T16:46:53Z  Proto       2037   windows-agent  b71b7aa1  failed  6.13.0+local.2  29     intact
2026-11-12T00:09:01Z  Proto       1842   DevMaster      13bb85bf  passed  6.13.0+local.2  30     intact
```

`Get-Service TFSJobAgent` read `Running`, since the server runs on that computer. `Get-Service vstsagent*` listed no service, since the system's agent runs in a window from `C:\cm\agent\run.cmd`. Its row in the pool `Windows` read `online`. The store's drive showed its free space in both shells.

```text
Name           Used (GB)     Free (GB) Provider      Root
----           ---------     --------- --------      ----
C                 434.41        518.47 FileSystem    C:\

Filesystem      Size  Used Avail Use% Mounted on
C:              953G  435G  519G  46% /c
```

## Check

The task's last result reads `0`, and the reports folder has this morning's load reports. `cm record status` exits 0, and `cm pipeline policies` exits 0 with each row `present`. The agent's row reads Online, and `TFSJobAgent` reads `Running`. `cm pipeline runs --verify` reads each run `intact`, and the store's drive has the free space your site asks for.

## Untested

- The scheduled check's last result. The development computer has no task `cm checks`, and making one is a step of Schedule on [Scheduled Checks](../Configuration/Scheduled-Checks.md). To prove it, add the task there, let it run, and read its result and the reports folder.
- A last result of `2` from a load that could not start. To prove it, run the task with no token in its account's variables, and read the result and the reports folder.
- The agent's service. The agent of that computer runs in a window. Installing a service needs a window run as administrator and the service account's password. To prove it, run the service check on a computer whose agent is a service.
- A stopped job agent. Stopping `TFSJobAgent` needs the server's administrator, and stops the server's background jobs for each project on it. To prove what the team sees, stop the service on a test server and complete a pull request.
- A full drive. No build ran against a full store. A drive small enough to fill, such as a mounted virtual disk, needs an administrator to make. To prove the message, point a build's store at a full drive.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| The task's last result reads `2`, and the reports folder has no report of that morning | A load could not start, such as with no token in the account's variables | Set the token for the task's account. See Token For The Schedule's Account on [Scheduled Checks](../Configuration/Scheduled-Checks.md) |
| The task's last result reads `2` | A load could not run, such as with an expired token | Read the load's report. See Failed Run on [Scheduled Checks](../Configuration/Scheduled-Checks.md). |
| `refused the credential (401)` | The token expired, or lacks a scope | Renew it in each place it is set. See [Token Renewal](Token-Renewal.md). |
| `Could not reach`, then the collection's address | The server is not reachable from this computer | See Kit on [Server Connection](../Troubleshooting/Server-Connection.md). |
| A build stays queued and names no agent | The pool has no agent that is online | Start the agent. See [Build Agent](../Configuration/Build-Agent.md). |
| `Cannot find any service with service name 'TFSJobAgent'` | The computer is not the one that runs the server | Run the command on the server's computer |
| A run reads `altered` or `missing` | A file of the run changed, or is gone from the store | Restore the store. See ATC Evidence Store, under Restore, on [Backups And Restores](Backups-And-Restores.md). |
| `cm pipeline runs --verify` exits 2 | The settings file lacks the `evidence_store` line | Add the line. See Settings File on [ATC](../Configuration/ATC.md). |
