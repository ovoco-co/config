# Monitoring

Watch the system for the signs that it is healthy, and act on the first sign that it is not. The configuration management lead reads the kit's signs, the pipeline engineer the build agent's, and the server's administrator the server's. Those roles read these signs, or your site's monitoring reads them for them. After this page, you know where each sign is, what a healthy reading looks like, and which page puts a bad one right.

## Signs

| Thing to watch | Healthy sign | Section |
| --- | --- | --- |
| The scheduled check | Its last result is `0`, and a load report has this morning's time | Scheduled Check |
| The record store | `cm record status` lists the record types with their row counts | Record Store |
| The server | `cm pipeline policies` reads the server and exits 0 | Server |
| The token | The same run reads the server with the token | Token |
| The token's day | The token's row on the server shows a day still ahead | Token Day |
| The build agent | The agent's service reads `Running`, and its row on the server reads Online | Build Agent |
| The server's job agent | The service `TFSJobAgent` reads `Running` | Server Job Agent |
| ATC's evidence store | Each run reads `intact`, and the store's drive has free space | Evidence Store |
| Each repository's settings | `cm settings check` shows `No fault: each repository's settings agree with the app's`, or each fault reads `expected` | Settings Audit |

## Scheduled Check

Read the last result of the task `cm checks` each morning. See Failed Run on [Scheduled Checks](../Troubleshooting/Scheduled-Checks.md) for the command and for what each result means.

Then check that the loads ran. List the newest files of the workspace's reports folder.

PowerShell:

```powershell
Get-ChildItem <workspace-folder>\output\reports | Sort-Object LastWriteTime | Select-Object -Last 3 Name, LastWriteTime
```

Git Bash:

```bash
ls -lt <workspace-folder>/output/reports | head -4
```

The list has a file named `work-items-` and a file named `code-`, each with this morning's time in its name. A newest file from before today means the task did not run, or stopped before the loads. A load that could not start, such as with the token missing from the task's environment, leaves the reports folder as it was, and the task's last result reads `2`.

## Record Store

Read the store's row counts. Run it in the workspace folder.

PowerShell:

```powershell
cm record status
```

Git Bash:

```bash
cm record status
```

The command shows each record type with its count of rows, and exits 0.

```text
Record type               Rows
work_item                 435
work_item_state           291
```

A count that fell since the last reading needs a reason, such as a workspace made again in a new folder. A command that stops with `in use by another run` met a load that was writing. Run it again after the load.

## Server

Read the branch policies. One run shows that the server answers and that each repository's gate step is in its build.

PowerShell:

```powershell
cm pipeline policies
```

Git Bash:

```bash
cm pipeline policies
```

The first line reads `As of` and the time the kit read the server. Each stated policy and each `Gate step` row reads `present`, and the command exits 0. The last line names the evidence file. A row that reads another result is a setting changed on the server. See [Server Setting Changes](Server-Setting-Changes.md).

## Token

The same run proves the token. A run that reads the server and exits 0 used a good token. A command that exits 2 with `refused the credential (401)` or `Could not reach` did not read the server. Check the token on its own, outside the kit. See Token Check on [Server Connection](../Troubleshooting/Server-Connection.md). Renew an expired token. See [Token Renewal](Token-Renewal.md).

## Token Day

A token stops on the day chosen when it was made, and the Personal access tokens page is the one place that shows the day. In a browser, open `<collection>/_usersSettings/tokens`, that page. `<collection>` is the address of the collection. Read each token's row for the day it expires. Write the day of each token in your calendar when you make it, the build's token and the scheduled check's among them. Renew a token a few days before its day. See [Token Renewal](Token-Renewal.md).

## Build Agent

Do this on the agent's computer. The pipeline engineer checks that the agent's service runs. See Service Check on [Build Agent](../Configuration/Build-Agent.md) for the command. Then read the agent's row on the server, which reads Online while the agent takes jobs. See Check on the same page for the page and for the commands that ask the server.

An agent that reads `offline` while its service runs cannot reach the server. A pull request's build then stays queued, waiting for an agent.

## Server Job Agent

Do this on the computer that runs Azure DevOps Server. The server's administrator does it. The server runs its background jobs in a Windows service named `TFSJobAgent`, which Windows shows as Azure DevOps Server Background Job Agent.

PowerShell:

```powershell
Get-Service TFSJobAgent
```

Git Bash:

```bash
powershell.exe -NoProfile -Command "Get-Service TFSJobAgent"
```

The command lists the service with the status `Running`.

```text
Status   Name               DisplayName
------   ----               -----------
Running  TFSJobAgent        Azure DevOps Server Background Job ...
```

While the job agent is stopped, a build queued reads `notStarted`, also with an agent online. Where the status reads `Stopped`, the server's administrator starts the service in a PowerShell window run as administrator, or in Git Bash run as administrator.

PowerShell:

```powershell
Start-Service TFSJobAgent
Get-Service TFSJobAgent
```

Git Bash:

```bash
powershell.exe -NoProfile -Command "Start-Service TFSJobAgent; Get-Service TFSJobAgent"
```

The service reads `Running`. A queued build starts within a few minutes, and reads `inProgress`.

## Evidence Store

### Runs

Check that each ATC run's files are as the build stored them. `<evidence-store>` is the folder the settings file's `evidence_store` line names. Collect the runs first, so the check covers the builds since the last collect. The check works out each file's checksum again, so it takes longer as the store grows.

PowerShell:

```powershell
cm pipeline collect
cm pipeline runs --verify
```

Git Bash:

```bash
cm pipeline collect
cm pipeline runs --verify
```

The collect shows the count of run records it read and the count it stored for the first time. The second command lists each run, newest first, and its last column reads `intact`. It exits 0.

```text
Stored at             Repository    Build  Branch                Commit    Result  ATC version  Files  Evidence
2026-11-11T22:53:00Z  <repository>  1838   <integration-branch>  a10c28fc  passed  <atc-build>  31     intact
```

A run that reads `altered` or `missing` makes the command exit 1. Restore the store from its copy. See Evidence Store Restore on [Restores](Restores.md).

### Disk

Each ATC build adds a run's folder to the store, and the store keeps each one until a person deletes it. Read the free space of the store's drive.

PowerShell:

```powershell
Get-PSDrive (Get-Item <evidence-store>).PSDrive.Name
```

Git Bash:

```bash
df -h '<evidence-store>'
```

PowerShell shows the drive with its used and free space in gigabytes, and Bash shows the same with the share in use.

```text
Name           Used (GB)     Free (GB) Provider      Root
----           ---------     --------- --------      ----
C                 429.23        523.66 FileSystem    C:\
```

A build's store step fails on a full drive. A copy onto it stops with `There is not enough space on the disk.` Ask your site for the free space it wants kept, and have the drive made larger before the store reaches it.

## Settings Audit

Check that each repository's own settings agree with the app's, where the workspace is a clone of the settings repository. Run it each week, and after a change to the app's file or to a repository's file. The audit reads the server with the token you stored in Credential Manager. See Stored Token on [Tokens](../Installation/Tokens.md). Where the settings repository is listed under `repositories`, the audit leaves it out of the checks of a repository's own file, its ATC gates, and its pipeline, since the settings repository keeps the app's settings and builds no product.

PowerShell:

```powershell
cm --workspace <workspace-folder> settings check
```

Git Bash:

```bash
cm --workspace <workspace-folder> settings check
```

The kit shows `No fault: each repository's settings agree with the app's` and exits 0. Where it finds a fault, it shows a table with the columns `Repository`, `Fault`, `Line`, and `Detail`, and exits 1. A table `Workspaces:` follows. It lists this workspace and each workspace the `workspaces` section of `cm-local.toml` names, with the cm-kit version it pins and whether its environment is built. The last line names the evidence file it wrote.

The audit also checks the installed kit against the wheel folder the line `kit.wheels` in `cm-local.toml` names. It compares each file of each installed wheel with its copy in the folder by SHA-256. It checks the environment that runs the audit and the environment of each listed workspace. `pip` and `setuptools` come with Python's `venv` and are left out. In the table these faults name the wheel or the workspace in the `Repository` column.

| Fault | Cause | Fix |
| --- | --- | --- |
| `Old layout` | The repository keeps its lines in the app's `repositories` section | Move it. See Repository File on [Repositories](../Configuration/Repositories.md) |
| `No file` | The repository's integration branch lacks `cm-repository.toml`, and the app's file lacks lines for the repository | Bring its file in. See Repository File on Repositories |
| `Not checked` | The server did not give the repository's file, such as after a refused token | Read the detail, and run the audit again once the cause is put right |
| `Wrong file` | A line is in a file it does not belong in | Move the line to the file the detail names |
| `Bad file` | The repository's file cannot be read, or a branch policy lacks a line | Correct the file by a pull request |
| `Retired section` | The repository's file has a retired section the modules skip, such as `[platform]` | Take the section out by a pull request. The kit reads past it until then |
| `Unexpected repository` | A repository the app does not list has a `cm-repository.toml` | Add it to the app's `repositories` section, or delete its file |
| `Fewer gates` | The repository's `atc_config.yaml` lacks a gate the app's `minimum_gates` line names | Add the gate to its `quality_gates` section. See Quality Gate Thresholds on [ATC](../Configuration/ATC.md) |
| `Empty group` | A reviewer group has zero people in it, its nested groups counted, so a pull request it must approve waits | Add a person to the group |
| `Ambiguous group` | A reviewer group's name matches groups in more than one project | Name the group in full in the app's file, as `[<project>]\<group>` |
| `Changed pipeline` | A build ran another revision of its pipeline, or another commit of the compliance stage, than the build before it on the same branch | Read the pipeline's history on the server, and check that the change was approved. After an upgrade, the pin commit's pull request into the settings branch is the approval |
| `Not checked`, on the line `kit.wheels` | `cm-local.toml` leaves out the line `kit.wheels`, or the folder it names is not there | Add the line `kit.wheels`. See Workspace Pin on [Workspaces](../Installation/Workspaces.md) |
| `Changed wheel` | A file of an installed wheel differs from its copy in the wheel folder | Read the files the detail names, then build the environment again. See Workspace Pin on [Workspaces](../Installation/Workspaces.md) |
| `Not in wheel folder` | The wheel folder lacks a wheel of an installed package's name and version | Uninstall it, or add its wheel to the folder by a change |
| `No pin` | The workspace lacks `workspace.toml`, so it runs whichever kit is typed | Run `cm workspace upgrade` in it |
| `No environment` | The workspace pins a version whose environment is not built | Run `cm workspace environment` in it |
| `Bad pin` | The workspace's `workspace.toml` cannot be read, or has a format number higher than the kit reads | Read the detail, and correct the file |
| `Other settings ref` | The repository's pipeline file reads the settings repository at a tag or another branch than the settings branch | Change its `ref:` line to the settings branch. See Pipeline Files under Settings Branch Setup on [Workspaces](../Installation/Workspaces.md) |

A fault the team agreed to keep for a time is listed in the app's file, under `settings`, with its reason, its approval, and its end day. The audit then shows it as `expected` until that day. See Settings Section on [Settings File](../Reference/Settings-File.md).

## Examples

On the development computer, the signs were read on the system's install and on the evaluation server. The task `cm checks` runs `cm-checks.ps1` in `C:\cm\projects\proto-workspace`. It ran first as the signed-in account, then as the service account. See Schedule on [Scheduled Checks](../Configuration/Scheduled-Checks.md).

Started with the token missing from the account's variables, the task's last result read `2`, and the reports folder's newest file was from the run before, since the loads could not start.

```text
Last Run Time:                        11/14/2026 3:51:12 PM
Last Result:                          2
```

With the token set in the account's variables, the next run's last result read `0`. The newest files of the reports folder were that run's `work-items-` and `code-` reports.

```text
Last Run Time:                        11/14/2026 3:52:29 PM
Last Result:                          0

Name                            LastWriteTime
----                            -------------
code-20261114-215158.json       11/14/2026 3:52:27 PM
work-items-20261114-215237.json 11/14/2026 3:52:38 PM
code-20261114-215242.json       11/14/2026 3:53:03 PM
```

Run as the service account, the task's last result read `1`, since a commit needed a person. The newest files were that run's `work-items-20261115-000452.json` and `code-20261115-000456.json`.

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

`cm pipeline collect` read 50 run records and stored 8 of them for the first time, and `cm pipeline runs --verify` read each run `intact` and exited 0.

```text
Stored at             Repository  Build  Branch         Commit    Result  ATC version     Files  Evidence
2026-11-13T16:46:53Z  Proto       2037   windows-agent  b71b7aa1  failed  6.13.0+local.2  29     intact
2026-11-12T00:09:01Z  Proto       1842   DevMaster      13bb85bf  passed  6.13.0+local.2  30     intact
```

`Get-Service TFSJobAgent` read `Running`, since the server runs on that computer. `Get-Service vstsagent*` listed the system's agent's service as `Running`. The store's drive showed its free space in both shells.

```text
Name           Used (GB)     Free (GB) Provider      Root
----           ---------     --------- --------      ----
C                 434.41        518.47 FileSystem    C:\

Filesystem      Size  Used Avail Use% Mounted on
C:              953G  435G  519G  46% /c
```

The job agent was stopped with `Stop-Service TFSJobAgent`, as administrator, and `Get-Service TFSJobAgent` read `Stopped`. A build of the `Route-Planner` ATC pipeline, 2193, queued then, read `notStarted` after 90 seconds. `Start-Service TFSJobAgent` brought it back.

```text
Status   Name               DisplayName
------   ----               -----------
Running  TFSJobAgent        Azure DevOps Server Background Job ...
```

After 90 seconds, build 2193 read `inProgress`.

The Disk check ran on a full drive, a 16 MB virtual disk made with `diskpart` as the drive `Q:` and filled with `fsutil file createnew`. The PowerShell check read `0.00` free.

```text
Name           Used (GB)     Free (GB) Provider      Root
----           ---------     --------- --------      ----
Q                   0.01          0.00 FileSystem    Q:\
```

A copy of a stored run, `C:\cm\evidence\Route-Planner\CM-System\385`, onto the drive stopped with `There is not enough space on the disk.` The virtual disk was then detached and deleted.

## Check

The task's last result reads `0`, and the reports folder has this morning's load reports. `cm record status` exits 0, and `cm pipeline policies` exits 0 with each row `present`. The agent's row reads Online, and `TFSJobAgent` reads `Running`. `cm pipeline runs --verify` reads each run `intact`, and the store's drive has the free space your site asks for.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| The task's last result reads `2`, and that morning's report is missing from the reports folder | A load could not start, such as with the token missing from the account's variables | Set the token for the task's account. See Token For The Schedule's Account on [Scheduled Checks](../Configuration/Scheduled-Checks.md) |
| The task's last result reads `2` | A load could not run, such as with an expired token | Read the load's report. See Failed Run on [Scheduled Checks](../Troubleshooting/Scheduled-Checks.md). |
| `refused the credential (401)` | The token expired, or lacks a scope | Renew it in each place it is set. See [Token Renewal](Token-Renewal.md). |
| `Could not reach`, then the collection's address | The server is not reachable from this computer | See Kit on [Server Connection](../Troubleshooting/Server-Connection.md). |
| A build stays queued, waiting for an agent | Each agent of the pool is offline | Start the agent. See [Build Agent](../Configuration/Build-Agent.md). |
| A build reads `notStarted` and does not start, with an agent online | The server's job agent, `TFSJobAgent`, is stopped | Start the service. See Server Job Agent. |
| `There is not enough space on the disk.`, from a build's store step or a copy into the store | The evidence store's drive is full | Have the drive made larger, or the store moved to a larger one. See Disk. |
| A request to queue a build with the scheduled check's token answers `401` | That token has read scopes alone | Queue builds with a token that has the scope Build (Read and execute). See [Tokens](../Installation/Tokens.md). |
| `Cannot find any service with service name 'TFSJobAgent'` | The computer is not the one that runs the server | Run the command on the server's computer |
| A run reads `altered` or `missing` | A file of the run changed, or is gone from the store | Restore the store. See Evidence Store Restore on [Restores](Restores.md). |
| `cm pipeline runs --verify` exits 2 | The settings file lacks the `evidence_store` line | Add the line. See Settings File on [ATC](../Configuration/ATC.md). |
