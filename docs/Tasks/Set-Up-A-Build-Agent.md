# Set Up A Build Agent

Set up a build agent on a Windows computer or on a Linux computer, so that the kit's pipeline has a computer to run on. A build agent is the program that takes a pipeline's job from Azure DevOps Server, runs its steps on its own computer, and sends the log back. The pipeline engineer does this once for a computer, before [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md). In the blocks below, PowerShell is for the Windows computer and Bash is for the Linux computer.

## Prerequisites

- A computer for the agent that reaches the collection's address. On Windows, [Set Up A Windows Computer](Set-Up-A-Windows-Computer.md) installs what the agent's steps call.
- An agent pool on the server for the agent to join. A pool is a named group of agents, and a pipeline names the pool it runs in. `<agent-pool>` is the pool's name. Keep Windows agents and Linux agents in pools of their own, since a pipeline's steps are written for one system. Make The Pool makes one where you need one.
- The Administrator role on that pool for your account. The role is set under Collection settings, then Agent pools, then the pool, then Security.
- On Linux, or on a Windows computer whose account the server does not know, a personal access token with the scope Agent Pools (Read and manage). The agent uses it once, to register. [Make A Personal Access Token](Make-A-Personal-Access-Token.md) gives the steps. A token can do no more than its account, so the account needs the role above as well.
- The agent package for the computer's system, which Get The Agent Package gets.

## Programs On The Agent

The agent runs a step as the account the agent itself runs as. It finds a program on the path that account has when the agent starts, so start the agent again after you install one.

| Program | Used by | Check |
| --- | --- | --- |
| Python 3.12 or later, as `py` on Windows and `python3` on Linux | The pipeline's install step, which makes the kit's environment | `py --version` or `python3 --version` |
| Git | The checkout step on Linux, and a step that calls `git` on either system. The Windows package has a Git of its own for the checkout step | `git --version` |
| Git Large File Storage | A checkout of a repository that keeps large files that way | `git lfs version` |
| The kit's wheel and the wheels of the packages it needs, in `<wheel-folder>` | The install step. The agent's account has to be able to read the folder. Where the agent is on another computer than the one that built the wheel, copy the folder there whole, or share it | The folder has the file `cm_kit-<version>-py3-none-any.whl` and each wheel [Build The Kit Wheel Folder](Build-The-Kit-Wheel-Folder.md) downloads. A missing wheel fails the install step with `No matching distribution found for` and the package's name |
| ATC's wheel folder, in `<atc-wheel-folder>` | The pipeline's step that installs ATC and the additions, for a repository that runs ATC | The folder [Install ATC With The Additions](Install-ATC-With-The-Additions.md) makes under Make The Wheel Folder, for the agent's Python version |
| Microsoft's `sbom-tool`, in the agent's `_work\_tool` folder | The media build's task that writes the bill of materials, on an agent that does not reach GitHub | [Record The Software Bill Of Materials](Record-The-Software-Bill-Of-Materials.md) places it under Place The SBOM Tool On The Agent |

On Linux, install a program for the whole computer, with the system's package manager. An agent can miss a program that is installed under your home folder alone.

A Linux agent can run in WSL, the Linux that runs inside Windows. On Ubuntu, the usual system in WSL, `sudo apt install -y python3 python3-venv git` installs Python, its `venv` module, which the install steps use to make an environment, and Git. Run `sudo apt update` before it. `python3 --version` then prints the version, which has to be 3.12 or later.

## Steps

### Make The Pool

Make the pool, where the agent is to join a new one. Open the project, then Project settings, then Agent pools, and select Add pool. Choose New, then Self-hosted as the pool type, type the pool's name, leave Grant access permission to all pipelines clear, and select Create. The pool is then on the collection's list and the project's both. A pipeline gets its permission for the pool on its own, as Pool Permission For A Pipeline says.

### Get The Agent Package

In a browser, open the collection, select Collection settings, then Agent pools, then the pool, then New agent. Select the tab for the computer's system, which is Windows or Linux, and select Download. The Download button fetches the package from the internet. On a network with no internet, download the package on a computer that reaches it, for the same system and the version the server's page names, and bring it in as [Closed Network Files](../Administration/Closed-Network-Files.md) gives. The task that writes the bill of materials needs version 3.232.1 or later. `<agent-package>` is the path of the downloaded file, which is a `.zip` file for Windows and a `.tar.gz` file for Linux. For an agent in WSL, choose Linux. The browser saves the file in Windows, and WSL reaches it under `/mnt/c`, such as `/mnt/c/Users/<windows-account>/Downloads/vsts-agent-linux-x64-<agent-version>.tar.gz`.

### Extract The Package

Make a folder for the agent and extract the package into it. `<agent-folder>` is that folder, such as `C:\agent` on Windows or `agent` in the home folder on Linux. Keep its path short on Windows, since a build makes deep folders under it. In WSL, keep it in your Linux home folder, such as `~/agent`, and not under `/mnt/c`, where Linux programs run slowly and some fail.

PowerShell:

```powershell
mkdir <agent-folder>; cd <agent-folder>
Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::ExtractToDirectory("<agent-package>", "$PWD")
```

Bash:

```bash
mkdir <agent-folder> && cd <agent-folder>
tar zxf <agent-package>
```

The folder then has the configuration script, which is `config.cmd` on Windows and `config.sh` on Linux. It has the run script beside it, which is `run.cmd` or `run.sh`, and the folders `bin` and `externals`.

### Configure The Agent

Configure the agent, as the account it is to run as. `<collection>` is the address of the collection, and `<agent-name>` is a name you choose for the agent, such as the computer's name. On Windows, where the server knows your account, `--auth integrated` signs in with your Windows account. On Linux, `--auth pat` makes the script ask for the token, and you paste it at the prompt, where it does not show.

PowerShell:

```powershell
.\config.cmd --url <collection> --auth integrated --pool <agent-pool> --agent <agent-name>
```

Bash:

```bash
./config.sh --url <collection> --auth pat --pool <agent-pool> --agent <agent-name>
```

The script asks for what the command left out. Press Enter to accept `_work` as the work folder, which is where the agent checks repositories out. It then connects to the server, adds the agent to the pool, and prints a line that the settings were saved. On Windows it then asks whether to run the agent as a service, and whether to sign in to Windows by itself and start the agent when the computer starts. Answer `N` to both for an agent you start by hand. Signing in by itself needs a PowerShell window run as administrator. Where you answer `Y` without one, the script ends with `Needs Administrator privileges for configuring agent with autologon`. The settings were saved before that line, so the agent still runs.

To answer the script's questions on the command line, add `--unattended --work _work`. The script then takes `N` for both questions.

Where the server's address starts with `https` and its certificate comes from an authority of your own, add the option for it. On Windows add `--gitUseSChannel`, which has the agent's Git read the computer's trusted certificates. On Linux add `--sslcacert <certificate-file>`, where `<certificate-file>` is the path of that authority's certificate in PEM form. Windows trusts the company's authority where WSL does not, so an agent in WSL needs the option even where Windows reaches the server with no warning. To get the file, open the collection in Edge, select the padlock beside the address, then Connection is secure, then the certificate icon. On the Details tab choose the top certificate of the hierarchy, select Export, and save it as `Base64-encoded ASCII, single certificate`. WSL reaches the saved file under `/mnt/c`, as it reaches the package.

### Run The Agent

PowerShell:

```powershell
.\run.cmd
```

Bash:

```bash
./run.sh
```

The agent prints `Scanning for tool capabilities.`, then `Connecting to the server.`, then a line that ends `Listening for Jobs`. Keep the window open. The agent takes jobs while this command runs, and it prints a line for each job it runs.

### Stop The Agent

Press Ctrl+C in its window when you need to stop the agent. The agent finishes and the window returns to its prompt. The pool then shows the agent as offline, and a build that asks for the pool waits until an agent is online again.

### Retire An Agent It Replaces

Where the agent takes the place of another agent in the pool, retire the other one once a build has run on the new one. Stop the other agent, then turn it off on the server, so that the server sends it no job while its last signal is still fresh. Open Collection settings, then Agent pools, then the pool, then Agents, and turn its Enabled switch off. A build the server gave the stopped agent before that fails with `We stopped hearing from agent` and the agent's name; run the build again. Then, in the other agent's folder, run the configuration script with `remove`, or delete its row on the Agents tab where its folder is gone.

## Agent As A Service

An agent you start by hand stops when you sign out. To have it start with the computer, run it as a service.

On Windows, give the configuration command the option `--runAsService`, or answer `Y` when the script asks. Configuring a service needs a PowerShell window run as administrator. On Linux, install the service with the script the package has, from the agent's folder, after the configuration.

PowerShell:

```powershell
Get-Service vstsagent*
```

Bash:

```bash
sudo ./svc.sh install
sudo ./svc.sh start
sudo ./svc.sh status
```

On Windows the command lists the agent's service with the status `Running`. On Linux the last command prints the service's state, which reads `active (running)`. `sudo ./svc.sh stop` stops it. A service runs as an account of its own, so check the programs under Programs On The Agent for that account.

## Pool Permission For A Pipeline

A pipeline has to be allowed to use a pool before a build of it can run there. The first build of a pipeline waits with the message `This pipeline needs permission to access a resource before this run can continue`. Open the build, select View, select Permit, and select Permit again to confirm. The server asks once for a pipeline and a pool.

You can give the permission before the first build. Open Project settings, then Agent pools, then the pool, then Security. Under Pipeline permissions, select the plus sign and choose the pipeline.

The pipeline names the pool. In the kit's pipeline definition, `<agent-pool>` on the `pool` line is the pool's name, as [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) shows. A project uses only the pools listed under Project settings, then Agent pools. Where the pool is not on that list, select Add pool there and choose the pool from the collection's pools, before a pipeline of the project names it.

## Agents That Exist

Where the pool has agents already, you may need no new one. Open Collection settings, then Agent pools, then the pool, then Agents, and read each agent's row. An agent serves the pipeline when its row reads Online, its computer has the programs the Programs On The Agent table names, and its `<wheel-folder>` has the kit's wheel and the wheels [Build The Kit Wheel Folder](Build-The-Kit-Wheel-Folder.md) downloads. Where no agent in the pool serves, set one up with the steps above, or name a pool that has one on the pipeline's `pool` line and add that pool to the project, as Pool Permission For A Pipeline says.

## Check

See whether the agent is online. In a browser, open Collection settings, then Agent pools, then the pool, then Agents. The agent's row reads Online while the agent runs and Offline when it is stopped.

You can ask the server from a terminal as well. Put a token with the scope Agent Pools (Read) in the `CM_TOKEN` environment variable. The commands below are the server's own. They read the token from that variable and read no settings file. The first command lists the pools with the id of each. `<pool-id>` in the second command is your pool's id from that list.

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

PowerShell prints a table with a row for each agent of the pool. The `status` column reads `online` or `offline`, and `enabled` reads `True` for an agent that may take jobs. Bash prints the same answer as one line of JSON, with `"status":"online"` after the agent's name.

Then run a build in the pool. [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) makes the kit's pipeline and checks its first build.

## Later Changes

| Change | Action |
| --- | --- |
| A program is installed or updated on the agent's computer | Stop the agent and start it again, so it finds the program |
| The agent moves to another pool or another server | In the agent's folder, run the configuration script with `remove`, which takes the agent out of the pool. Then configure it again |
| The token used to register the agent expires | No action. The agent registered once and signs in afterward with a key of its own in its folder |
| The kit has a later version | Put its wheel in `<wheel-folder>` in place of the earlier one |

## Untested

On Windows, Extract The Package, Configure The Agent with `--auth integrated --unattended --work _work`, Run The Agent, and Retire An Agent It Replaces have been run, and a pull request build and a branch build then ran on the new agent. Get The Agent Package from the browser, the service, and the steps on Linux have not been run from this page. A walk of them on a computer with no agent, ending with a build that runs in the pool, proves them.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Basic authentication requires a secure connection` from the configuration script | You gave a token to a server whose address starts with `http`, and the agent sends a token over `https` alone | On Windows, where the server knows your account, configure with `--auth integrated`. Otherwise use the server's `https` address |
| The configuration script says access is denied, or that you cannot add an agent to the pool | Your account lacks the Administrator role on the pool, or the token lacks Agent Pools (Read and manage) | Ask the pool's administrator for the role, and make the token with that scope |
| `The SSL connection could not be established` from the configuration script or the running agent | The agent does not trust the authority that signed the server's certificate | Configure with `--sslcacert <certificate-file>` on Linux. On Windows, have the certificate added to the computer's trusted roots |
| `Must not run with sudo` from `config.sh` | The script was started as the administrator account | Run it as the account the agent is to run as |
| `Must run as sudo` from `svc.sh` | The service script needs the administrator account | Put `sudo` before it |
| A line that dependencies are missing, which names `./bin/installdependencies.sh` | The Linux computer lacks libraries the agent needs | Run `sudo ./bin/installdependencies.sh` in the agent's folder. It uses the system's package manager, so the computer needs its package source |
| `Error reported in diagnostic logs` after `Settings Saved.`, with the newest file under `_diag` naming `CustomerIntelligence/Events is not authorized` | The server refused the agent's usage report, which the agent sends after it saved its settings | None. The same file ends `Agent configuration completed successfully`, and the agent runs |
| The agent's row reads Offline | The agent is stopped, or its computer cannot reach the server | Start the agent. Where it runs and stays offline, read the newest file under `_diag` in the agent's folder |
| A build fails with `python3: command not found`, or `'py' is not recognized` | The agent's account has no Python on its path, or the agent started before Python was installed | Install Python for the whole computer and start the agent again |
| A build cannot find a program that your own terminal finds | The program is on your account's path and not on the agent's | Install it for the whole computer and start the agent again |
| A build waits with `This pipeline needs permission to access a resource` | The pipeline is not yet allowed to use the pool | Permit it, as under Pool Permission For A Pipeline |
