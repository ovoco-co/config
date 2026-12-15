# Build Agent

Give the pipelines a computer to run on. A build agent is the program that takes a pipeline's job from Azure DevOps Server, runs its steps on its own computer, and sends the log back. A pool is a named group of agents, and a pipeline names the pool it runs in. The pipeline engineer does this once for each agent computer, after [Server Project](Server-Project.md) and before [Pipelines](Pipelines.md). When you finish, an agent in the pool runs as a service and takes the pipelines' jobs.

Do the sections in this order.

1. Programs On The Agent. Check that the computer has each program a build calls.
2. Pool. Use a pool that has an agent, or make a pool.
3. Agent Package. Get the package and extract it.
4. Agent Service. Set the agent up as a service, and check it.
5. SBOM Tool, only on Bravo.
6. Pool Permission For A Pipeline, when the first build waits for it.
7. Check.

To try the pipelines on a development computer, do Agent Run By Hand in place of Agent Service.

The two networks use the agent for different work.

- On Alpha, the agent runs on the CMDB server, beside the kits. It runs the loads, the reports, ATC's change request converter, and the model pull. The loads sign in to the CM database with the kits' Windows service account, so the agent runs as a service under that account.
- On Bravo, the agent runs the pull request builds, ATC, and the gate. Until Information Assurance approves Bravo's build agent, the configuration management lead runs ATC and the loads by hand on a CM workstation.

The steps are for a Windows agent, which both networks run.

## Before You Begin

- A computer for the agent that reaches the collection's address, set up so it has the programs the agent's steps call. See [Computer](../Installation/Computer.md).
- The Administrator role on the agent pool for your account. The role is set under Collection settings, then Agent pools, then the pool, then Security. Pool Of Its Own makes the pool where you need one.
- A personal access token with the scope Agent Pools (Read and manage), for a server that signs you in by token in place of your Windows account. See [Tokens](../Installation/Tokens.md). The agent uses it once, to register. A token acts with its account's rights alone, so the account needs the Administrator role as well.

## Values

| Placeholder | Value |
| --- | --- |
| `<agent-pool>` | The pool's name |
| `<agent-name>` | A name for the agent, such as the computer's name |
| `<agent-folder>` | The agent's folder, `C:\cm\agent` in the folder layout of [Computer](../Installation/Computer.md). Keep its path short, since a build makes deep folders under it |
| `<agent-package>` | The path of the agent's package, `vsts-agent-win-x64-<agent-version>.zip` for Windows |
| `<service-account>` | The Windows account the agent's service runs as, as `domain\name`. On Alpha, the kits' service account |

## Programs On The Agent

The agent runs a step as the account the agent runs as, and finds a program on the path that account has when the agent starts. Install each program for the whole computer, and start the agent again after you install one. See [Computer](../Installation/Computer.md). An agent can miss a program that is installed for your account alone.

| Program | Used by | Where it comes from |
| --- | --- | --- |
| Python 3.12 or later, as `py` | The pipeline's install step, which makes the kit's environment. `py --version` checks it | [Computer](../Installation/Computer.md) |
| Git and Git Large File Storage | A step that calls `git`, and a checkout of a repository that keeps large files outside its history. The agent's package has a Git of its own for the checkout step. `git --version` and `git lfs version` check them | [Computer](../Installation/Computer.md) |
| cm-kit's wheel folder, `<wheel-folder>` | The install step. The agent's account has to be able to read it. Where the agent is on another computer than the one that built the wheel, copy the folder there whole, or share it. A missing wheel fails the install step with `No matching distribution found for` and the package's name | [Kits](../Installation/Kits.md) |
| ATC's wheel folder, `<atc-wheel-folder>` | The step that installs ATC and the additions, for a repository that runs ATC | [Kits](../Installation/Kits.md), for the agent's Python version |
| Microsoft's `sbom-tool`, in `<agent-folder>\_work\_tool` | The media build's task that writes the bill of materials, on an agent that does not reach GitHub | See SBOM Tool, below. |

## Pool

### Agents In Place

A pool with agents in place may serve the pipelines as it is. Open Collection settings, then Agent pools, then the pool, then Agents, and read each agent's row. An agent serves the pipelines when its row reads Online, its computer has the programs above, and its wheel folders have the kits' wheels. Set one up with the steps below when each agent in the pool fails one of those, or name a pool that has one on the pipeline's `pool` line and add that pool to the project. See Pool Permission For A Pipeline.

### Pool Of Its Own

Make a pool for the agent where it is to have a pool of its own. Open the project, then Project settings, then Agent pools, and select Add pool. The form's title is Add agent pool. Under Pool to link, choose New. Where the form also asks for the pool type, choose Self-hosted. Type the pool's name, leave Grant access permission to all pipelines clear, and select Create.

![The Add agent pool form, with New chosen under Pool to link, a pool's name typed, and Grant access permission to all pipelines clear](../../src/setup/examples/screenshots/add-agent-pool-form.png)
 The pool is then on the collection's list and the project's both. A pipeline gets its permission for the pool. See Pool Permission For A Pipeline.

## Agent Package

### Download

On Alpha, open the collection, select Collection settings, then Agent pools, then the pool, then New agent. Select the Windows tab, and select Download. The Download button fetches the package from the internet. Take version 4.275.0, the version the kits' builds pass on. The kits are proven with major version 4 alone. The task that writes the bill of materials needs version 3.232.1 or later. The dialog Get the agent offers the version the server was installed with, often one below 4.275.0, so download the package from the 4.275.0 release of the azure-pipelines-agent project on GitHub. Each release's notes give the Windows x64 package's address and its SHA-256 hash. Check the hash. See Agent Package on [Closed Network](../Installation/Closed-Network.md).

![The Get the agent dialog on the Windows tab, whose Download and commands name agent version 2.213.2](../../src/setup/examples/screenshots/get-the-agent-dialog-with-an-earlier-version.png)
 On Bravo, the package is in `<arrival-folder>\agent`, from [Closed Network](../Installation/Closed-Network.md), downloaded on Alpha for the version Bravo's server names.

### Extraction

Make the agent's folder and extract the package into it. Use a folder with zero other files in it. Retire an agent whose files are in the folder and delete its files first, or give another folder. See Agent Version on [Agent Changes](../Maintenance/Agent-Changes.md). Files of two versions in one folder make an agent that runs neither.

PowerShell:

```powershell
mkdir <agent-folder>; cd <agent-folder>
Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::ExtractToDirectory("<agent-package>", "$PWD")
```

Git Bash:

```bash
mkdir -p <agent-folder> && cd <agent-folder>
powershell.exe -NoProfile -Command "Expand-Archive -Path '$(cygpath -w <agent-package>)' -DestinationPath ."
```

The folder then has the configuration script, `config.cmd`, the run script, `run.cmd`, the script `reauth.cmd`, and the folders `bin` and `externals`.

## Agent Service

### Service Setup

Configure the agent to run as a Windows service under `<service-account>`, so it starts with the computer and its steps sign in to the CM database as that account. See Service Account on [Accounts](../Installation/Accounts.md). Run the command in a PowerShell window run as administrator, in `<agent-folder>`. `--auth integrated` signs the agent in to the server with your Windows account, where the server knows it. Where it does not, give `--auth pat` in its place, and paste the token at the prompt, where it does not show.

Where an agent is configured in the folder already, such as one that ran by hand, take it out first with `.\config.cmd remove`. The script shows `Succeeded: Removing agent from the server`.

The script asks for what the command leaves out. Press Enter to accept `_work` as the work folder, which is where the agent checks repositories out, and type the service account's password at its prompt.

PowerShell:

```powershell
.\config.cmd --url <collection> --auth integrated --pool <agent-pool> --agent <agent-name> --runAsService --windowsLogonAccount <service-account>
```

Git Bash:

```bash
./config.cmd --url <collection> --auth integrated --pool <agent-pool> --agent <agent-name> --runAsService --windowsLogonAccount <service-account>
```

The script connects to the server, adds the agent to the pool, shows a line that the settings were saved, and installs and starts the service.

Where the server's address starts with `https` and its certificate comes from an authority of your own, add `--gitUseSChannel`, which has the agent's Git read the computer's trusted certificates.

### Work Folder Owner

A service account that takes over an agent finds work folders that another account made. Git refuses a repository that another account owns, and the checkout step fails. Tell Git to trust the agent's work folders for each account on the computer. Run this as administrator. Type `<agent-folder>` with forward slashes, such as `C:/cm/agent`, and keep the quotation marks.

PowerShell:

```powershell
git config --system --add safe.directory '<agent-folder>/_work/*'
git config --system --get-all safe.directory
```

Git Bash:

```bash
git config --system --add safe.directory '<agent-folder>/_work/*'
git config --system --get-all safe.directory
```

The first command ends at the next prompt. The second lists the agent's work folders, ending in `/_work/*`.

### Folder Rights

Give the service account Modify on the agent's folder, so a build can clean and reset its checkout, and on the evidence store, where ATC's pipeline saves each run. Run this as administrator. `(OI)(CI)` passes the right on to the files and folders inside, and `/T` changes the files there already. `MSYS_NO_PATHCONV=1` keeps Git Bash from reading the options that start with `/` as paths.

PowerShell:

```powershell
icacls <agent-folder> /grant '<service-account>:(OI)(CI)M' /T
icacls <evidence-store> /grant '<service-account>:(OI)(CI)M'
```

Git Bash:

```bash
MSYS_NO_PATHCONV=1 icacls '<agent-folder>' /grant '<service-account>:(OI)(CI)M' /T
MSYS_NO_PATHCONV=1 icacls '<evidence-store>' /grant '<service-account>:(OI)(CI)M'
```

`icacls` ends each command with `Successfully processed`, the count of files, and `Failed processing 0 files`. `icacls <agent-folder>` then lists `<service-account>:(OI)(CI)(M)` first.

### Agent Environments

The pipeline's install steps make Python environments in the agent's folder, with names that end in `-venv`. An environment made while the agent ran as another account runs that account's Python, which the service account cannot open. Delete them, and the next build makes them again as the service account.

PowerShell:

```powershell
Remove-Item -Recurse -Force <agent-folder>\*-venv
```

Git Bash:

```bash
rm -rf <agent-folder>/*-venv
```

The command ends at the next prompt.

### Python Registration

The install step runs `py`, which finds the Pythons registered for the account it runs as. Install Python for all users, so the service account finds it. See Installers on [Computer](../Installation/Computer.md).

Register Python for all users by hand when it is installed in a folder for all users and `py` run as the service account still stops with `No installed Python found!`. Run this as administrator. `<python-folder>` is the folder of the install, such as `C:\Python314`, and `<python-version>` its version, such as `3.14`.

PowerShell:

```powershell
New-Item -Force 'HKLM:\Software\Python\PythonCore\<python-version>\InstallPath' -Value '<python-folder>\'
New-ItemProperty -Force 'HKLM:\Software\Python\PythonCore\<python-version>\InstallPath' -Name ExecutablePath -Value '<python-folder>\python.exe'
Get-ItemProperty 'HKLM:\Software\Python\PythonCore\<python-version>\InstallPath'
```

Git Bash:

```bash
powershell.exe -NoProfile -Command "New-Item -Force 'HKLM:\Software\Python\PythonCore\<python-version>\InstallPath' -Value '<python-folder>\'"
powershell.exe -NoProfile -Command "New-ItemProperty -Force 'HKLM:\Software\Python\PythonCore\<python-version>\InstallPath' -Name ExecutablePath -Value '<python-folder>\python.exe'"
powershell.exe -NoProfile -Command "Get-ItemProperty 'HKLM:\Software\Python\PythonCore\<python-version>\InstallPath'"
```

The last command lists `(default)` with the folder and `ExecutablePath` with its `python.exe`. Start the agent's service again after this step and after each step above. See Service Check.

### Service Check

Read the agent's service, the account it runs as, and its state.

PowerShell:

```powershell
Get-CimInstance Win32_Service | Where-Object Name -like 'vstsagent*' | Select-Object Name, StartName, State
```

Git Bash:

```bash
powershell.exe -NoProfile -Command "Get-CimInstance Win32_Service | Where-Object Name -like 'vstsagent*' | Select-Object Name, StartName, State"
```

The command lists the agent's service, `vstsagent.` then the server, the pool, and the agent's name. `StartName` is the service account, with `.\` before the name for an account of the computer itself, and `State` reads `Running`.

Start the service again as administrator, and read it again.

PowerShell:

```powershell
Restart-Service vstsagent*
Get-Service vstsagent*
```

Git Bash:

```bash
powershell.exe -NoProfile -Command "Restart-Service vstsagent*; Get-Service vstsagent*"
```

The service reads `Running`. A service runs as an account of its own, so check the programs under Programs On The Agent for that account. Then queue a build in the pool. Its checkout and install steps pass.

## SBOM Tool

Do this on Bravo.

Bravo's agent cannot download `sbom-tool`, so place it in the agent's tools folder, from `<arrival-folder>\sbom`, under the name the task looks for.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <agent-folder>\_work\_tool
Copy-Item <arrival-folder>\sbom\sbom-tool-win-x64.exe <agent-folder>\_work\_tool\sbom-tool.exe
```

Git Bash:

```bash
mkdir -p <agent-folder>/_work/_tool
cp <arrival-folder>/sbom/sbom-tool-win-x64.exe <agent-folder>/_work/_tool/sbom-tool.exe
```

PowerShell lists the folder, also where it was there already, and Bash ends at the next prompt. An agent's first job makes the `_work\_tool` folder, with zero files in it. The media build's step `Write the software bill of materials` then runs `<agent-folder>\_work\_tool\sbom-tool.exe`, in place of the line `SBOM Tool install was not found`.

## Retired Agent

Where the agent takes the place of another agent in the pool, retire the other one once a build has run on the agent you set up. Stop the other agent, then turn it off on the server, so the server gives each job to the agents that run while the other's last signal is still fresh. Open Collection settings, then Agent pools, then the pool, then Agents, and turn its Enabled switch off. A build the server gave the stopped agent before that fails with `We stopped hearing from agent` and the agent's name. Run that build again. Then run `.\config.cmd remove` in the other agent's folder, or, for an agent whose folder is gone, delete its row on the Agents tab.

## Agent Run By Hand

An agent can run in a window of its own in place of a service, such as on a development computer that tries the pipelines. It stops when you close the window or sign out. Start it from Command Prompt or Windows PowerShell 5.1, the window titled Windows PowerShell. `$PSVersionTable.PSVersion` shows `5.1` there. An agent started from a PowerShell 7 window passes that window's modules to its steps, and each PowerShell step then fails before it runs. Leave `--runAsService` and `--windowsLogonAccount` out of the configure command. Add `--unattended --work _work` to answer the script's questions on the command line, so the script takes `_work` as the work folder and answers `N` to running as a service and to signing in to Windows by itself.

PowerShell:

```powershell
.\config.cmd --url <collection> --auth integrated --pool <agent-pool> --agent <agent-name> --unattended --work _work
.\run.cmd
```

Git Bash:

```bash
./config.cmd --url <collection> --auth integrated --pool <agent-pool> --agent <agent-name> --unattended --work _work
./run.cmd
```

The configuration shows `Successfully added the agent`, `Testing agent connection.`, and a line that ends `Settings Saved.`. The agent shows `Scanning for tool capabilities.`, then `Connecting to the server.`, then a line that ends `Listening for Jobs`. Keep the window open. The agent takes jobs while it runs, and shows a line for each job. Press Ctrl+C in its window to stop it. The pool then shows the agent as offline, and a build that asks for the pool waits until an agent is online again.

You can answer the script's questions yourself. An answer of `Y` to signing in to Windows by itself, from a window run with your own rights, ends the script with `Needs Administrator privileges for configuring agent with autologon`. The settings were saved before that line, so the agent still runs.

## Pool Permission For A Pipeline

A pipeline has to be allowed to use a pool before a build of it can run there. The first build of a pipeline waits with the message `This pipeline needs permission to access a resource before this run can continue`. Open the build, select View, select Permit, and select Permit again to confirm. The server asks once for a pipeline and a pool.

You can give the permission before the first build. Open Project settings, then Agent pools, then the pool, then Security. Under Pipeline permissions, select the plus sign and choose the pipeline.

The pipeline names the pool on its `pool` line. See [Pipelines](Pipelines.md). A project uses only the pools listed under Project settings, then Agent pools. Where the pool is not on that list, select Add pool there and choose the pool from the collection's pools, before a pipeline of the project names it.

## Changes And Actions

| Change | Action |
| --- | --- |
| A program is installed or updated on the agent's computer | Start the agent again, so it finds the program. See [Agent Changes](../Maintenance/Agent-Changes.md). |
| The agent moves to another pool or another server | Take the agent out of its pool and configure it again. See [Agent Changes](../Maintenance/Agent-Changes.md). |
| The token used to register the agent expires | Leave the agent as it is. The agent registered once and signs in afterward with a key of its own in its folder |
| cm-kit moves to another version | Put its wheel in the agent's wheel folder. See [Upgrades](../Maintenance/Upgrades.md). |

## Examples

On the development computer, the system's agent is in the pool `Windows`, in the folder `C:\cm\agent`, and runs as a service under the service account. The pool `Linux` has an agent that is switched off, and the pipelines name the pool `Windows`.

Agents In Place was read for that pool. The project's Agent pools page listed `Default` and `Windows`. The Add pool form showed New and Existing under Pool to link, a Name box, a Description box, and Grant access permission to all pipelines. Those were all its fields. The form was closed with Cancel, since the pool was in place.

Check's PowerShell commands listed the pools and the agent, with the computer's name in place of `<agent-name>`.

```text
id name
-- ----
 1 Default
 3 Windows
 4 Linux

name         status enabled version
----         ------ ------- -------
<agent-name> online    True 4.275.0
```

Check's Bash commands in Git Bash showed the same agent as one line of JSON, which began `{"count":1,"value":[`. The agent's `_work\_tool` folder had `sbom-tool.exe`.

A second agent ran the page's steps beside the system's agent, then was retired. Get the agent offered version 2.213.2, so the package was version 4.275.0 from the GitHub release. Its SHA-256 hash matched the release notes. The Bash block of Extraction, then the PowerShell block, extracted it into `C:\cm\agent2`, and each left `bin`, `config.cmd`, `externals`, `reauth.cmd`, and `run.cmd`.

Agent Run By Hand configured the agent in the pool `Windows` and started it. At its first job the agent showed `Downgrading agent to a lower version` and `Downloading 2.213.2 agent`. Its log under `_diag` then read `failed after 3 download attempts` and `Ignore agent update exception`. The agent stayed at 4.275.0 and ran the job, a pull request build of another worker, which passed. Check's PowerShell commands listed both agents.

```text
name         status enabled version
----         ------ ------- -------
<agent-name> online    True 4.275.0
<agent-name>-2 online   True 4.275.0
```

SBOM Tool copied `sbom-tool.exe` into the second agent's `_work\_tool`, in Git Bash, then in PowerShell. With the system's agent turned off, the media build of a release tag ran on the second agent and passed, with the artifacts `media`, `sbom`, and `cm-evidence`. Its task ran `C:\cm\agent2\_work\_tool\sbom-tool.exe`, in place of the line `SBOM Tool install was not found`.

The steps of Pool Of Its Own made the pool `Windows 2` in the `Proto` project. The form had Existing greyed, since each of the collection's pools was in the project already. The second agent moved to that pool. See the Examples of [Agent Changes](../Maintenance/Agent-Changes.md).

Retired Agent then ran with the second agent as the one retired, since the system's agent stays. The second agent was stopped and turned off, and `.\config.cmd remove` showed `Succeeded: Removing agent from the server`. Its folder and the pool `Windows 2` were then deleted.

Agent Service ran on the system's agent, which had run by hand in a window of the signed-in account. The service account was made with `New-LocalUser`, and its password set with `-PasswordNeverExpires`. `.\config.cmd remove` took the agent out. Then `config.cmd` with `--runAsService` and `--windowsLogonAccount` configured it again under the same name. The service read `Running`, was started again, and read `Running`. The agent was online in the pool. Service Check then listed it in PowerShell and in Git Bash.

```text
Name                              StartName              State
----                              ---------              -----
vstsagent.172.Windows.<computer>  .\<service-account>    Running
```

Builds of the `Route-Planner` ATC pipeline then failed in turn, each on a right the service account lacked. Each fix below is a section of Agent Service.

| Build | Step and message | Fix |
| --- | --- | --- |
| 2188 | The checkout, with `'git config --get remote.origin.url' failed with exit code: 1` | Work Folder Owner |
| 2189 | The checkout, with `Unable to run "git clean -ffdx" and "git reset --hard HEAD"` | Folder Rights, on `C:\cm\agent` and on `C:\cm\evidence` |
| 2190 | The install step, with `did not find executable at 'C:\Users\<windows-account>\AppData\Local\Python\pythoncore-3.14-64\python.exe': Access is denied` | Agent Environments, which deleted `Route-Planner-atc-venv` and `Route-Planner-test-venv` |
| 2191 | The install step, with `No installed Python found!` | Python Registration |

Build 2192 passed. The Python installer for all users, run right after the other installs, exited 1601, so Python Registration wrote the keys by hand for `C:\Python314`. Afterward, `git config --system --get-all safe.directory` showed `C:/cm/agent/_work/*`, and `icacls C:\cm\agent` listed the service account first.

```text
C:\cm\agent <computer>\<service-account>:(OI)(CI)(M)
```

## Check

Open Collection settings, then Agent pools, then the pool, then Agents. The agent's row reads Online while the agent runs, and Offline when it is stopped.

You can ask the server from a terminal as well. Put a token with the scope Agent Pools (Read) in the token variable. The commands below are the server's own, and read the server alone. The first command lists the pools with the id of each. `<pool-id>` in the second command is your pool's id from that list.

PowerShell:

```powershell
$pair = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":$env:<token-variable>"))
$auth = @{ Authorization = "Basic $pair" }
(Invoke-RestMethod -Headers $auth "<collection>/_apis/distributedtask/pools?api-version=7.0").value | Select-Object id, name
(Invoke-RestMethod -Headers $auth "<collection>/_apis/distributedtask/pools/<pool-id>/agents?api-version=7.0").value | Select-Object name, status, enabled, version
```

Git Bash:

```bash
curl -s -u ":$<token-variable>" "<collection>/_apis/distributedtask/pools?api-version=7.0"
curl -s -u ":$<token-variable>" "<collection>/_apis/distributedtask/pools/<pool-id>/agents?api-version=7.0"
```

PowerShell shows a row for each agent, with `status` reading `online`, `enabled` reading `True`, and `version` 3.232.1 or later. Bash shows the same as one line of JSON, with `"status":"online"` after the agent's name. [Pipelines](Pipelines.md) then runs the first build in the pool.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Basic authentication requires a secure connection` | A token was given to a server whose address starts with `http`, and the agent sends a token over `https` alone | Configure with `--auth integrated` where the server knows your account, or use the server's `https` address |
| The script says access is denied, or that you cannot add an agent to the pool | Your account lacks the Administrator role on the pool, or the token lacks Agent Pools (Read and manage) | Ask the pool's administrator for the role, and make the token with that scope |
| The script says configuring a service needs administrator rights | The PowerShell window was not run as administrator | Open PowerShell as administrator, and configure again |
| `The SSL connection could not be established` | The agent does not trust the authority that signed the server's certificate | Configure with `--gitUseSChannel` and have the certificate added to the computer's trusted roots |
| `Must not run with sudo` from `config.sh` | The script was started as the administrator account | Run it as the account the agent is to run as |
| `Must run as sudo` from `svc.sh` | The service script needs the administrator account | Put `sudo` before it |
| `Error reported in diagnostic logs` after `Settings Saved.`, with the newest file under `_diag` naming `CustomerIntelligence/Events is not authorized` | The server refused the agent's usage report, sent after the settings were saved | Leave it. The same file ends `Agent configuration completed successfully`, and the agent runs |
| The dialog Get the agent keeps loading, or Download names a version before 3.232.1 | The server offers an agent package at an address its maker retired | Download the package from the azure-pipelines-agent releases on GitHub. See Download |
| A build's first PowerShell step fails with `The member AuditToString is already present`, then `The 'ConvertTo-SecureString' command was found in the module 'Microsoft.PowerShell.Security', but the module could not be loaded` | The agent was started from a PowerShell 7 window. Its steps run Windows PowerShell 5.1, which then reads PowerShell 7's modules and fails to load its own | Stop the agent with Ctrl+C, and start `run.cmd` again from Command Prompt or Windows PowerShell 5.1. See Agent Run By Hand. Windows starts an agent that runs as a service, so this happens to an agent run by hand alone |
| `Downgrading agent to a lower version`, then `Downloading 2.213.2 agent`, at the agent's first job | The server offers its own agent package, a version below the agent's, and the agent tries to fetch it from an address its maker retired | Leave it. The download fails, and the agent keeps its version and runs the job. The message names the variable `AZP_AGENT_DOWNGRADE_DISABLED`, which stops the attempt where it is `true` before the agent starts |
| `'git config --get remote.origin.url' failed with exit code: 1`, in the checkout step | The work folders belong to the account the agent ran as before, and Git refuses a repository another account owns | Add the work folders to Git's safe folders. See Work Folder Owner. |
| `Unable to run "git clean -ffdx" and "git reset --hard HEAD"`, in the checkout step | The service account cannot change the files in the agent's work folders | Give it Modify on `<agent-folder>` and on `<evidence-store>`. See Folder Rights. |
| `did not find executable at`, then a `python.exe` under a person's `AppData` folder, then `Access is denied` | The agent's `-venv` environments were made by another account, from that account's own Python | Delete them, and queue the build again. See Agent Environments. |
| `No installed Python found!`, in the install step | Python was installed for one account alone, so `py` run as the service account finds the installs for all users alone | Install Python for all users, or register it by hand. See Python Registration. |
| The Python installer for all users exits 1601, or `0x80070641` | Windows Installer could not be reached, as can happen right after other installs | Register the Python for all users by hand. See Python Registration. |
| The agent's row reads Offline | The service or the agent's window is stopped, or the computer cannot reach the server | Start the service, or run the agent again. Where it runs and stays offline, read the newest file under `_diag` in the agent's folder |
| A build fails with `'py' is not recognized`, or `python3: command not found` | Python is missing from the path of the agent's account, or the agent started before Python was installed | Install Python for the whole computer and start the agent again. See [Agent Changes](../Maintenance/Agent-Changes.md). |
| A build cannot find a program your own terminal finds | The program is on your account's path and not on the agent's | Install it for the whole computer, and start the agent again |
| A load in a build fails to sign in to the CM database | The service runs as another account than the kits' service account | Configure the agent again with `--windowsLogonAccount` and the kits' service account |
| A build waits with `This pipeline needs permission to access a resource` | The pipeline is not yet allowed to use the pool | Permit it. See Pool Permission For A Pipeline. |
