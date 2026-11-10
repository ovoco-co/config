# Build Agent

Give the pipelines a computer to run on. A build agent is the program that takes a pipeline's job from Azure DevOps Server, runs its steps on its own computer, and sends the log back. A pool is a named group of agents, and a pipeline names the pool it runs in. The pipeline engineer does this once for each agent computer, after [Server Project](Server-Project.md) and before [Pipelines](Pipelines.md).

On Alpha the agent runs on the CMDB server, beside the kits, and runs the loads, the reports, ATC's change request converter, and the model pull. The loads sign in to the CM database with the kits' Windows service account, so the agent runs as a service under that account. On Bravo the agent runs the pull request builds, ATC, and the gate. Until Information Assurance approves Bravo's build agent, the configuration management lead runs ATC and the loads by hand on a CM workstation, and Bravo's agent waits for that approval.

The steps are for a Windows agent, which both domains run. A Linux agent, such as one in WSL on a development computer, has its own section below.

## Values

| Placeholder | Value |
| --- | --- |
| `<agent-pool>` | The pool's name. Keep Windows agents and Linux agents in pools of their own, since a pipeline's steps are written for one system |
| `<agent-name>` | A name for the agent, such as the computer's name |
| `<agent-folder>` | The agent's folder, such as `C:\agent`. Keep its path short, since a build makes deep folders under it |
| `<agent-package>` | The path of the agent's package, `vsts-agent-win-x64-<agent-version>.zip` for Windows |
| `<service-account>` | The Windows account the agent's service runs as, as `domain\name`. On Alpha, the kits' service account |

## Prerequisites

- A computer for the agent that reaches the collection's address, set up so it has the programs the agent's steps call. See [Computer](Computer.md).
- The Administrator role on the agent pool for your account. The role is set under Collection settings, then Agent pools, then the pool, then Security. Make The Pool makes the pool where you need one.
- A personal access token with the scope Agent Pools (Read and manage), where the server does not know your Windows account. See [Tokens](Tokens.md). The agent uses it once, to register. A token can do no more than its account, so the account needs the Administrator role as well.

## Programs On The Agent

The agent runs a step as the account the agent runs as, and finds a program on the path that account has when the agent starts. Install each program for the whole computer, and start the agent again after you install one. See [Computer](Computer.md). An agent can miss a program that is installed for your account alone.

| Program | Used by | Where it comes from |
| --- | --- | --- |
| Python 3.12 or later, as `py` | The pipeline's install step, which makes the kit's environment. `py --version` checks it | [Computer](Computer.md) |
| Git and Git Large File Storage | A step that calls `git`, and a checkout of a repository that keeps large files outside its history. The agent's package has a Git of its own for the checkout step. `git --version` and `git lfs version` check them | [Computer](Computer.md) |
| cm-kit's wheel folder, `<wheel-folder>` | The install step. The agent's account has to be able to read it. Where the agent is on another computer than the one that built the wheel, copy the folder there whole, or share it. A missing wheel fails the install step with `No matching distribution found for` and the package's name | [Kit Installs](Kit-Installs.md) |
| ATC's wheel folder, `<atc-wheel-folder>` | The step that installs ATC and the additions, for a repository that runs ATC | [Kit Installs](Kit-Installs.md), for the agent's Python version |
| Microsoft's `sbom-tool`, in `<agent-folder>\_work\_tool` | The media build's task that writes the bill of materials, on an agent that does not reach GitHub | Put The SBOM Tool In The Agent's Tools Folder, below |

## Steps

### Check The Agents That Exist (A/B)

Where the pool has agents already, you may need no new one. Open Collection settings, then Agent pools, then the pool, then Agents, and read each agent's row. An agent serves the pipelines when its row reads Online, its computer has the programs above, and its wheel folders have the kits' wheels. Where no agent in the pool serves, set one up with the steps below, or name a pool that has one on the pipeline's `pool` line and add that pool to the project. See Pool Permission For A Pipeline.

### Make The Pool (A/B)

Where the agent is to join a new pool, open the project, then Project settings, then Agent pools, and select Add pool. Choose New, then Self-hosted as the pool type, type the pool's name, leave Grant access permission to all pipelines clear, and select Create. The pool is then on the collection's list and the project's both. A pipeline gets its permission for the pool. See Pool Permission For A Pipeline.

### Get The Agent Package (A/B)

On Alpha, open the collection, select Collection settings, then Agent pools, then the pool, then New agent. Select the Windows tab, and select Download. The Download button fetches the package from the internet. The task that writes the bill of materials needs version 3.232.1 or later. On Bravo, the package is in `<arrival-folder>\agent`, from [Closed Network Files](Closed-Network-Files.md), downloaded on Alpha for the version Bravo's server names.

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

The folder then has the configuration script, `config.cmd`, the run script, `run.cmd`, and the folders `bin` and `externals`.

### Configure The Agent As A Service (A/B)

Configure the agent to run as a Windows service under `<service-account>`, so it starts with the computer and its steps sign in to the CM database as that account. Run the command in a PowerShell window run as administrator, in `<agent-folder>`. `--auth integrated` signs the agent in to the server with your Windows account, where the server knows it. Where it does not, give `--auth pat` in its place, and paste the token at the prompt, where it does not show.

The script asks for what the command leaves out. Press Enter to accept `_work` as the work folder, which is where the agent checks repositories out, and type the service account's password at its prompt.

PowerShell:

```powershell
.\config.cmd --url <collection> --auth integrated --pool <agent-pool> --agent <agent-name> --runAsService --windowsLogonAccount <service-account>
```

Bash:

```bash
./config.cmd --url <collection> --auth integrated --pool <agent-pool> --agent <agent-name> --runAsService --windowsLogonAccount <service-account>
```

The script connects to the server, adds the agent to the pool, prints a line that the settings were saved, and installs and starts the service.

Where the server's address starts with `https` and its certificate comes from an authority of your own, add `--gitUseSChannel`, which has the agent's Git read the computer's trusted certificates.

### Check The Service (A/B)

PowerShell:

```powershell
Get-Service vstsagent*
```

Bash:

```bash
powershell.exe -NoProfile -Command "Get-Service vstsagent*"
```

The command lists the agent's service with the status `Running`. A service runs as an account of its own, so check the programs under Programs On The Agent for that account.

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

Where the agent takes the place of another agent in the pool, retire the other one once a build has run on the new one. Stop the other agent, then turn it off on the server, so the server sends it no job while its last signal is still fresh. Open Collection settings, then Agent pools, then the pool, then Agents, and turn its Enabled switch off. A build the server gave the stopped agent before that fails with `We stopped hearing from agent` and the agent's name. Run that build again. Then run `.\config.cmd remove` in the other agent's folder, or delete its row on the Agents tab where its folder is gone.

## Agent Run By Hand

An agent can run in a window of its own in place of a service, such as on a development computer that tries the pipelines. It stops when you close the window or sign out. Configure it without `--runAsService` and `--windowsLogonAccount`. Add `--unattended --work _work` to answer the script's questions on the command line, so the script takes `_work` as the work folder and answers `N` to running as a service and to signing in to Windows by itself.

PowerShell:

```powershell
.\config.cmd --url <collection> --auth integrated --pool <agent-pool> --agent <agent-name> --unattended --work _work
.\run.cmd
```

Bash:

```bash
./config.cmd --url <collection> --auth integrated --pool <agent-pool> --agent <agent-name> --unattended --work _work
./run.cmd
```

The agent prints `Scanning for tool capabilities.`, then `Connecting to the server.`, then a line that ends `Listening for Jobs`. Keep the window open. The agent takes jobs while it runs, and prints a line for each job. Press Ctrl+C in its window to stop it. The pool then shows the agent as offline, and a build that asks for the pool waits until an agent is online again.

Where you answer the script's questions yourself and answer `Y` to signing in to Windows by itself without a window run as administrator, the script ends with `Needs Administrator privileges for configuring agent with autologon`. The settings were saved before that line, so the agent still runs.

## Linux Agent

A Linux agent, such as one in WSL, the Linux that runs inside Windows, takes the Linux package and runs the steps in Bash. Install Python, its `venv` module, which the install steps use to make an environment, and Git for the whole computer with the system's package manager. On Ubuntu, the usual system in WSL, run `sudo apt update`, then `sudo apt install -y python3 python3-venv git`. `python3 --version` then prints the version, which has to be 3.12 or later.

On the New agent page, select the Linux tab, and download the `.tar.gz` package. The browser saves the file in Windows, and WSL reaches it under `/mnt/c`, such as `/mnt/c/Users/<windows-account>/Downloads/vsts-agent-linux-x64-<agent-version>.tar.gz`. Keep the agent's folder in your Linux home folder, such as `~/agent`, and not under `/mnt/c`, where Linux programs run slowly and some fail. Run the configuration script as the account the agent is to run as. `--auth pat` makes the script ask for the token, and you paste it at the prompt, where it does not show.

On the Linux computer:

```sh
mkdir ~/agent && cd ~/agent
tar zxf <agent-package>
./config.sh --url <collection> --auth pat --pool <agent-pool> --agent <agent-name>
./run.sh
```

The configuration prints a line that the settings were saved, and `run.sh` prints the same lines as `run.cmd` does. To run it as a service, install the service with the package's script after the configuration.

On the Linux computer:

```sh
sudo ./svc.sh install
sudo ./svc.sh start
sudo ./svc.sh status
```

The last command prints the service's state, which reads `active (running)`. `sudo ./svc.sh stop` stops it.

Where the server's address starts with `https` and its certificate comes from an authority of your own, add `--sslcacert <certificate-file>` to the configuration, where `<certificate-file>` is the path of that authority's certificate in PEM form. Windows trusts the company's authority where WSL does not, so an agent in WSL needs the option even where Windows reaches the server with no warning. To get the file, open the collection in Edge, select the padlock beside the address, then Connection is secure, then the certificate icon. On the Details tab choose the top certificate of the hierarchy, select Export, and save it as `Base64-encoded ASCII, single certificate`. WSL reaches the saved file under `/mnt/c`, as it reaches the package.

## Pool Permission For A Pipeline

A pipeline has to be allowed to use a pool before a build of it can run there. The first build of a pipeline waits with the message `This pipeline needs permission to access a resource before this run can continue`. Open the build, select View, select Permit, and select Permit again to confirm. The server asks once for a pipeline and a pool.

You can give the permission before the first build. Open Project settings, then Agent pools, then the pool, then Security. Under Pipeline permissions, select the plus sign and choose the pipeline.

The pipeline names the pool on its `pool` line. See [Pipelines](Pipelines.md). A project uses only the pools listed under Project settings, then Agent pools. Where the pool is not on that list, select Add pool there and choose the pool from the collection's pools, before a pipeline of the project names it.

## Later Changes

| Change | Action |
| --- | --- |
| A program is installed or updated on the agent's computer | Start the agent again, so it finds the program. See [Agent Changes](Agent-Changes.md). |
| The agent moves to another pool or another server | Take the agent out of its pool and configure it again. See [Agent Changes](Agent-Changes.md). |
| The token used to register the agent expires | No action. The agent registered once and signs in afterward with a key of its own in its folder |
| The kit has a later version | Put its wheel in the agent's wheel folder. See [Kit Upgrades](Kit-Upgrades.md). |

## Check

Open Collection settings, then Agent pools, then the pool, then Agents. The agent's row reads Online while the agent runs, and Offline when it is stopped.

You can ask the server from a terminal as well. Put a token with the scope Agent Pools (Read) in the token variable. The commands below are the server's own, and read no settings file. The first command lists the pools with the id of each. `<pool-id>` in the second command is your pool's id from that list.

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

PowerShell prints a row for each agent, with `status` reading `online`, `enabled` reading `True`, and `version` 3.232.1 or later. Bash prints the same as one line of JSON, with `"status":"online"` after the agent's name. [Pipelines](Pipelines.md) then runs the first build in the pool.

## Untested

The agent was configured with `--auth integrated --unattended --work _work` and run by hand with `run.cmd`, and pull request builds and branch builds ran on it. See Agent Run By Hand. Retire An Agent It Replaces has run. Configure The Agent As A Service, with `--runAsService` and `--windowsLogonAccount`, has not been run, and neither has the download from the browser or a Linux agent. A run on a computer with no agent proves them, ending with a load that signs in to the CM database from a build.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Basic authentication requires a secure connection` | A token was given to a server whose address starts with `http`, and the agent sends a token over `https` alone | Configure with `--auth integrated` where the server knows your account, or use the server's `https` address |
| The script says access is denied, or that you cannot add an agent to the pool | Your account lacks the Administrator role on the pool, or the token lacks Agent Pools (Read and manage) | Ask the pool's administrator for the role, and make the token with that scope |
| The script says configuring a service needs administrator rights | The PowerShell window was not run as administrator | Open PowerShell as administrator, and configure again |
| `The SSL connection could not be established` | The agent does not trust the authority that signed the server's certificate | On Windows, configure with `--gitUseSChannel` and have the certificate added to the computer's trusted roots. On Linux, configure with `--sslcacert <certificate-file>` |
| `Must not run with sudo` from `config.sh` | The script was started as the administrator account | Run it as the account the agent is to run as |
| `Must run as sudo` from `svc.sh` | The service script needs the administrator account | Put `sudo` before it |
| A line that dependencies are missing, which names `./bin/installdependencies.sh` | The Linux computer lacks libraries the agent needs | Run `sudo ./bin/installdependencies.sh` in the agent's folder. It uses the system's package manager, so the computer needs its package source |
| `Error reported in diagnostic logs` after `Settings Saved.`, with the newest file under `_diag` naming `CustomerIntelligence/Events is not authorized` | The server refused the agent's usage report, sent after the settings were saved | None. The same file ends `Agent configuration completed successfully`, and the agent runs |
| The agent's row reads Offline | The service or the agent's window is stopped, or the computer cannot reach the server | Start the service, or run the agent again. Where it runs and stays offline, read the newest file under `_diag` in the agent's folder |
| A build fails with `'py' is not recognized`, or `python3: command not found` | The agent's account has no Python on its path, or the agent started before Python was installed | Install Python for the whole computer and start the agent again. See [Agent Changes](Agent-Changes.md). |
| A build cannot find a program your own terminal finds | The program is on your account's path and not on the agent's | Install it for the whole computer, and start the agent again |
| A load in a build fails to sign in to the CM database | The service runs as another account than the kits' service account | Configure the agent again with `--windowsLogonAccount` and the kits' service account |
| A build waits with `This pipeline needs permission to access a resource` | The pipeline is not yet allowed to use the pool | Permit it. See Pool Permission For A Pipeline. |
