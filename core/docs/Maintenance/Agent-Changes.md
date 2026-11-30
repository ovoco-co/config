# Agent Changes

Keep a build agent running after a change on its computer. The agent runs as a Windows service, set up on [Build Agent](../Configuration/Build-Agent.md), and finds a program on the path its service account had when the service started. The pipeline engineer does this after a program is installed or updated on the agent's computer, when the agent moves to another pool, and when a kit's wheel changes. An agent of another version than the kits' builds pass on is replaced on this page too. After this page, the agent reads Online and its next build passes.

<!-- vale Kit.HeadingVerb = NO -->
## Restart After An Install
<!-- vale Kit.HeadingVerb = YES -->

Restart the agent's service, so it finds the program installed or updated since it started. Run it in a PowerShell window run as administrator. The service finishes the job it is running before it stops.

PowerShell:

```powershell
Get-Service vstsagent* | Restart-Service
Get-Service vstsagent*
```

Git Bash:

```bash
powershell.exe -NoProfile -Command "Get-Service vstsagent* | Restart-Service; Get-Service vstsagent*"
```

The last command lists the agent's service with the status `Running`.

## Another Pool

Take the agent out of its pool, then configure it again in the other pool, as a service under the same account. Run the commands in `<agent-folder>`, in a PowerShell window run as administrator. `remove` asks `Enter authentication type (press enter for Integrated)`. Press Enter, which signs in with your Windows account. The configuration asks for the service account's password. `<agent-pool>` is the other pool.

PowerShell:

```powershell
cd <agent-folder>
.\config.cmd remove
.\config.cmd --url <collection> --auth integrated --pool <agent-pool> --agent <agent-name> --runAsService --windowsLogonAccount <service-account>
```

Git Bash:

```bash
cd <agent-folder>
./config.cmd remove
./config.cmd --url <collection> --auth integrated --pool <agent-pool> --agent <agent-name> --runAsService --windowsLogonAccount <service-account>
```

`remove` shows that it removed the service and the agent from the pool. The configuration shows that the settings were saved, and starts the service. Then change each pipeline's pool. See Another Pool on [Pipeline Changes](Pipeline-Changes.md).

An agent that runs in a window of its own runs as long as that window is open. Stop it with Ctrl+C in its window first. Then `remove` shows `Succeeded: Removing agent from the server`, `Succeeded: Removing .credentials`, and `Succeeded: Removing .agent`. Configure it again with the second command above, leaving out `--runAsService` and `--windowsLogonAccount`, and start it. See Agent Run By Hand on [Build Agent](../Configuration/Build-Agent.md).

## Another Server Address

Do this when the server's address changes, such as from an IP address to the server's name. The agent keeps the address it was configured with in the file `.agent` in its folder, so take it out of its pool and configure it again with `<collection>` at the new address. Run the commands in `<agent-folder>`, in a PowerShell window run as administrator. `remove` asks `Enter authentication type (press enter for Integrated)`. Press Enter. The configuration asks for the service account's password.

PowerShell:

```powershell
cd <agent-folder>
.\config.cmd remove
.\config.cmd --url <collection> --auth integrated --pool <agent-pool> --agent <agent-name> --runAsService --windowsLogonAccount <service-account>
Get-Content .agent
```

Git Bash:

```bash
cd <agent-folder>
./config.cmd remove
./config.cmd --url <collection> --auth integrated --pool <agent-pool> --agent <agent-name> --runAsService --windowsLogonAccount <service-account>
cat .agent
```

`remove` shows that it removed the service and the agent from the pool. The configuration shows that the settings were saved, and starts the service. `.agent` names the new address on its `serverUrl` line. `--auth integrated` signs in as your Windows account, which the product supports for a Windows agent on Azure DevOps Server. See the product's page on agent sign-in, under Integrated.

## Agent Version

Replace an agent whose version is not 4.275.0, the version the kits' builds pass on. A version before 3.232.1 cannot run the task that writes the bill of materials, and a major version after 4 is not proven with the kits. The agent keeps its folder, `<agent-folder>`, its pool, and its name. The steps below take the agent out of the pool, delete the folder's files, and put version 4.275.0 in it. Queue the next build after the last step.

### Version

Read the agent's version, in `<agent-folder>`.

PowerShell:

```powershell
cd <agent-folder>
.\config.cmd --version
```

Git Bash:

```bash
cd <agent-folder>
./config.cmd --version
```

The command shows the version alone, such as `5.282.0`. Where it shows `4.275.0`, the agent is at the kits' version, and this section ends here.

### Package

Download `vsts-agent-win-x64-4.275.0.zip` and check its hash. See Download on [Build Agent](../Configuration/Build-Agent.md). Give its path as `agent-package` in the `manual` section of `cm-local.toml`, and fill the manual again, so the commands below have it. See Lines To Add on [Filled Manuals](../Installation/Filled-Manuals.md).

### Agent Removal

Stop the agent. An agent that runs in a window of its own stops with Ctrl+C in its window. An agent that runs as a service stops with `Get-Service vstsagent* | Stop-Service`, in a PowerShell window run as administrator. Then take it out of the pool, and delete its folder.

PowerShell:

```powershell
cd <agent-folder>
.\config.cmd remove
cd ..
Remove-Item -Recurse -Force <agent-folder>
```

Git Bash:

```bash
cd <agent-folder>
./config.cmd remove
cd ..
rm -rf <agent-folder>
```

`remove` asks `Enter authentication type (press enter for Integrated)`. Press Enter. It shows that it removed the agent from the pool, and the service where there was one. An agent the command shows as not configured is out of the pool already. Delete its folder all the same. A folder that keeps the replaced version's files makes an agent of two versions, which runs neither.

### Replacement Agent

Extract the package into the folder you emptied, and read its version. See Extraction on Build Agent.

PowerShell:

```powershell
mkdir <agent-folder>; cd <agent-folder>
Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::ExtractToDirectory("<agent-package>", "$PWD")
.\config.cmd --version
```

Git Bash:

```bash
mkdir -p <agent-folder> && cd <agent-folder>
powershell.exe -NoProfile -Command "Expand-Archive -Path '$(cygpath -w <agent-package>)' -DestinationPath ."
./config.cmd --version
```

The last command shows `4.275.0`. Configure the agent in its pool under its name, the way it ran before. An agent that ran in a window of its own runs as you: see Agent Run By Hand on Build Agent. An agent that ran as a service runs as `<service-account>`: see Service Setup on Build Agent. Account's Name on [Accounts](../Installation/Accounts.md) says which yours was.

### Build Check

Queue a build of a repository whose pipeline asks for the pool. Its log names the agent, and its first PowerShell step passes.

## Kit Wheel On The Agent

The agent installs cm-kit from the wheel folder its pipelines name, which is the system's `<wheel-folder>` on the CMDB server, so the wheel [Upgrades](Upgrades.md) gave the system reaches the next build. Where an agent reads a folder of its own, `<agent-kit-folder>`, copy each wheel of the wheel folder there too. A build installs the kit, `kit-core`, and each module package the workspace's pin lists, such as `cm-kit-platform`, so the folder needs each of their wheels.

PowerShell:

```powershell
Copy-Item <wheel-folder>\*.whl <agent-kit-folder> -Force
```

Git Bash:

```bash
cp -f <wheel-folder>/*.whl <agent-kit-folder>/
```

The next prompt appears when the command ends. The next build's step `Install the kit from the wheel folder` names the wheel you copied. The ATC pipeline's step installs the kit again only when the kit's wheel or a `kit-core` wheel changed, and shows `installed already` otherwise.

## Examples

On the development computer, the system's agent, in the pool `Windows`, runs in a window from `C:\cm\agent\run.cmd`. Its pipelines install cm-kit from `C:\cm\kits\cm-wheels`, the system's wheel folder, so the wheel reaches the agent there. The kit's wheel there was built again and copied over the folder's wheel of the same version. The next builds of `CM-System` and `Route-Planner`, 2086 and 2087, installed it again.

```text
Looking in links: c:\cm\kits\cm-wheels
Processing c:\cm\kits\cm-wheels\cm_kit-0.4.0-py3-none-any.whl
Successfully installed cm-kit-0.4.0
```

A second agent, in its own folder, `C:\cm\agent2`, ran by hand in the pool `Windows`. It moved to the pool `Windows 2`, made for it. It was stopped, and `remove` asked `Enter authentication type (press enter for Integrated)`. With Enter it showed the three `Succeeded` lines of Another Pool. The configuration in `Windows 2`, with the service options left out, showed `Settings Saved.`, and the agent read `Listening for Jobs`.

On Nov 23, 2026 the system's agent, in `C:\cm\agent`, moved from the server's IP address to its name, `http://<server>/`, with the steps of Another Server Address. `.agent` then named `http://<server>/`.

## Check

The agent's row under Collection settings, Agent pools, the pool, Agents reads Online, and a build queued after the change passes. Its install step names the kit's wheel, the one you copied where the wheel changed.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Restart-Service` says it cannot open the service | The window was not run as administrator | Open PowerShell as administrator, and restart again |
| The agent's row reads Offline after the restart | The service did not start, or the computer cannot reach the server | Start the service, and read the newest file under `_diag` in the agent's folder |
| A build still fails with `'py' is not recognized` | Python was installed for one account, not for the whole computer | Install it for the whole computer, and restart the service |
