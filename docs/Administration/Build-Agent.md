# Build Agent

Give the pipelines a computer to run on. A build agent is the program that takes a pipeline's job from Azure DevOps Server, runs its steps on its own computer, and sends the log back. A pool is a named group of agents, and a pipeline names the pool it runs in. The pipeline engineer does this once for each agent computer, after [Server Project](Server-Project.md) and before [Pipelines](Pipelines.md).

On Alpha the agent runs on the CMDB server, beside the kits, and runs the loads, the reports, ATC's change request converter, and the model pull. The loads sign in to the CM database with the kits' Windows service account, so the agent runs as a service under that account. On Bravo the agent runs the pull request builds, ATC, and the gate. Until Information Assurance approves Bravo's build agent, the configuration management lead runs ATC and the loads by hand on a CM workstation, and Bravo's agent waits for that approval.

## Values

| Placeholder | Value |
| --- | --- |
| `<agent-pool>` | The pool's name. Keep Windows agents and Linux agents in pools of their own, since a pipeline's steps are written for one system |
| `<agent-name>` | A name for the agent, such as the computer's name |
| `<agent-folder>` | The agent's folder, such as `C:\agent`. Keep its path short, since a build makes deep folders under it |
| `<agent-package>` | The path of the agent's package, `vsts-agent-win-x64-<agent-version>.zip` |
| `<service-account>` | The Windows account the agent's service runs as, as `domain\name`. On Alpha, the kits' service account |

## Programs On The Agent

The agent runs a step as the account the agent runs as, and finds a program on the path that account has when the agent starts. Install each program for the whole computer, as [Computer](Computer.md) gives, and start the agent again after you install one.

| Program | Used by | Where it comes from |
| --- | --- | --- |
| Python 3.12 or later, as `py` | The pipeline's install step, which makes the kit's environment | [Computer](Computer.md) |
| Git and Git Large File Storage | A step that calls `git`, and a checkout of a repository that keeps large files outside its history. The agent's package has a Git of its own for the checkout step | [Computer](Computer.md) |
| cm-kit's wheel folder, `<wheel-folder>` | The install step. The service account has to be able to read it | [Kit Installs](Kit-Installs.md) |
| ATC's wheel folder, `<atc-wheel-folder>` | The step that installs ATC and the additions, for a repository that runs ATC | [Kit Installs](Kit-Installs.md), for the agent's Python version |
| Microsoft's `sbom-tool`, in `<agent-folder>\_work\_tool` | The media build's task that writes the bill of materials, on an agent that does not reach GitHub | Put The SBOM Tool In The Agent's Tools Folder, below |

## Steps

### Check The Agents That Exist (A/B)

Where the pool has agents already, you may need no new one. Open Collection settings, then Agent pools, then the pool, then Agents, and read each agent's row. An agent serves the pipelines when its row reads Online, its computer has the programs above, and its wheel folders have the kits' wheels.

### Make The Pool (A/B)

Where the agent is to join a new pool, open the project, then Project settings, then Agent pools, and select Add pool. Choose New, then Self-hosted as the pool type, type the pool's name, leave Grant access permission to all pipelines clear, and select Create. Your account needs the Administrator role on the pool, set under Collection settings, then Agent pools, then the pool, then Security. A pipeline gets its permission for the pool when [Pipelines](Pipelines.md) makes it.

### Get The Agent Package (A/B)

On Alpha, open Collection settings, then Agent pools, then the pool, then New agent, select the Windows tab, and select Download. The task that writes the bill of materials needs version 3.232.1 or later. On Bravo, the package is in `<arrival-folder>\agent`, from [Closed Network Files](Closed-Network-Files.md).

### Extract The Package (A/B)

Make the agent's folder and extract the package into it.

PowerShell:

```powershell
mkdir <agent-folder>; cd <agent-folder>
Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::ExtractToDirectory("<agent-package>", "$PWD")
```

Bash:

```bash
mkdir -p <agent-folder> && cd <agent-folder>
powershell.exe -NoProfile -Command "Expand-Archive -Path '<agent-package>' -DestinationPath '<agent-folder>'"
```

The folder then has `config.cmd`, `run.cmd`, and the folders `bin` and `externals`.

### Configure The Agent As A Service (A/B)

Configure the agent to run as a Windows service under `<service-account>`, so it starts with the computer and its steps sign in to the CM database as that account. Run the command in a PowerShell window run as administrator, in `<agent-folder>`. `--auth integrated` signs the agent in to the server with your Windows account, where the server knows it. The script asks for what the command leaves out. Press Enter to accept `_work` as the work folder, where the agent checks repositories out, and type the service account's password at its prompt.

PowerShell:

```powershell
.\config.cmd --url <collection> --auth integrated --pool <agent-pool> --agent <agent-name> --runAsService --windowsLogonAccount <service-account>
```

Bash:

```bash
./config.cmd --url <collection> --auth integrated --pool <agent-pool> --agent <agent-name> --runAsService --windowsLogonAccount <service-account>
```

The script connects to the server, adds the agent to the pool, prints a line that the settings were saved, and installs and starts the service. Where the server's address starts with `https` and its certificate comes from an authority of your own, add `--gitUseSChannel`, which has the agent's Git read the computer's trusted certificates.

### Check The Service (A/B)

PowerShell:

```powershell
Get-Service vstsagent*
```

Bash:

```bash
powershell.exe -NoProfile -Command "Get-Service vstsagent*"
```

The command lists the agent's service with the status `Running`.

### Put The SBOM Tool In The Agent's Tools Folder (B)

Bravo's agent cannot download `sbom-tool`, so place it in the agent's tools folder, from `<arrival-folder>\sbom`, under the name the task looks for.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <agent-folder>\_work\_tool
Copy-Item <arrival-folder>\sbom\sbom-tool-win-x64.exe <agent-folder>\_work\_tool\sbom-tool.exe
```

Bash:

```bash
mkdir -p <agent-folder>/_work/_tool
cp <arrival-folder>/sbom/sbom-tool-win-x64.exe <agent-folder>/_work/_tool/sbom-tool.exe
```

PowerShell prints the folder it made, and Bash prints no line. The media build's log then has no line `SBOM Tool install was not found`.

### Retire An Agent It Replaces (A/B)

Where the agent takes the place of another agent in the pool, retire the other one once a build has run on the new one. Stop the other agent, then open Collection settings, then Agent pools, then the pool, then Agents, and turn its Enabled switch off, so the server sends it no job. A build the server gave the stopped agent before that fails with `We stopped hearing from agent` and the agent's name. Run that build again. Then run `.\config.cmd remove` in the other agent's folder, or delete its row on the Agents tab where its folder is gone.

## Check

Open Collection settings, then Agent pools, then the pool, then Agents. The agent's row reads Online. From a terminal, with a token with the scope Agent Pools (Read) in the token variable, the server lists the pools with their ids, then the agents of `<pool-id>`, one of them.

PowerShell:

```powershell
$pair = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":$env:<token-variable>"))
$auth = @{ Authorization = "Basic $pair" }
(Invoke-RestMethod -Headers $auth "<collection>/_apis/distributedtask/pools?api-version=7.0").value | Select-Object id, name
(Invoke-RestMethod -Headers $auth "<collection>/_apis/distributedtask/pools/<pool-id>/agents?api-version=7.0").value | Select-Object name, status, enabled, version
```

Bash:

```bash
curl -s -u ":$<token-variable>" "<collection>/_apis/distributedtask/pools?api-version=7.0"
curl -s -u ":$<token-variable>" "<collection>/_apis/distributedtask/pools/<pool-id>/agents?api-version=7.0"
```

PowerShell prints a row for each agent, with `status` reading `online` and `enabled` reading `True`, and `version` 3.232.1 or later. Bash prints the same as one line of JSON. [Pipelines](Pipelines.md) then runs the first build in the pool.

## Untested

The agent has been configured with `--auth integrated --unattended --work _work` and run by hand with `run.cmd`, and pull request builds and branch builds ran on it. Configure The Agent As A Service, with `--runAsService` and `--windowsLogonAccount`, has not been run. A run on a computer with no agent proves it, ending with a load that signs in to the CM database from a build.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Basic authentication requires a secure connection` | A token was given to a server whose address starts with `http` | Configure with `--auth integrated`, or use the server's `https` address |
| The script says access is denied, or that you cannot add an agent to the pool | Your account lacks the Administrator role on the pool | Ask the pool's administrator for the role |
| The script says configuring a service needs administrator rights | The PowerShell window was not run as administrator | Open PowerShell as administrator, and configure again |
| `The SSL connection could not be established` | The agent does not trust the authority that signed the server's certificate | Configure with `--gitUseSChannel`, and have the certificate added to the computer's trusted roots |
| `Error reported in diagnostic logs` after `Settings Saved.`, with the newest file under `_diag` naming `CustomerIntelligence/Events is not authorized` | The server refused the agent's usage report, sent after the settings were saved | None. The same file ends `Agent configuration completed successfully`, and the agent runs |
| The agent's row reads Offline | The service is stopped, or the computer cannot reach the server | Start the service. Where it runs and stays offline, read the newest file under `_diag` in the agent's folder |
| A build fails with `'py' is not recognized` | The service account has no Python on its path, or the agent started before Python was installed | Install Python for the whole computer and restart the service, as [Agent Changes](Agent-Changes.md) gives |
| A build cannot find a program your own terminal finds | The program is on your account's path and not on the service account's | Install it for the whole computer, and restart the service |
| A load in a build fails to sign in to the CM database | The service runs as another account than the kits' service account | Configure the agent again with `--windowsLogonAccount` and the kits' service account |
| A build waits with `This pipeline needs permission to access a resource` | The pipeline is not yet allowed to use the pool | Open the build, select View, then Permit, and Permit again |
