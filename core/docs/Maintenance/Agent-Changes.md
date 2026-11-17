# Agent Changes

Keep a build agent running after a change on its computer. The agent runs as a Windows service, set up on [Build Agent](../Configuration/Build-Agent.md), and finds a program on the path its service account had when the service started. The pipeline engineer does this after a program is installed or updated on the agent's computer, when the agent moves to another pool, and when a kit's wheel changes. After this page, the agent reads Online and its next build passes.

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

An agent that runs in a window of its own has no service. Stop it with Ctrl+C in its window first. Then `remove` shows `Succeeded: Removing agent from the server`, `Succeeded: Removing .credentials`, and `Succeeded: Removing .agent`. Configure it again without `--runAsService` and `--windowsLogonAccount`, and start it. See Agent Run By Hand on [Build Agent](../Configuration/Build-Agent.md).

## Kit Wheel On The Agent

The agent installs cm-kit from the wheel folder its pipelines name, which is the system's `<wheel-folder>` on the CMDB server, so the wheel [Upgrades](Upgrades.md) gave the system reaches the next build. Where an agent reads a folder of its own, `<agent-kit-folder>`, copy the kit's wheel and its `kit-core` wheel there too.

PowerShell:

```powershell
Copy-Item <wheel-folder>\cm_kit-*.whl, <wheel-folder>\kit_core-*.whl <agent-kit-folder> -Force
```

Git Bash:

```bash
cp -f <wheel-folder>/cm_kit-*.whl <wheel-folder>/kit_core-*.whl <agent-kit-folder>/
```

The command shows no line. The next build's step `Install the kit from the wheel folder` names the new wheel. The ATC pipeline's step installs the kit again only when the kit's wheel or a `kit-core` wheel changed, and shows `installed already` otherwise.

## Examples

On the development computer, the system's agent, in the pool `Windows`, runs in a window from `C:\cm\agent\run.cmd`, and no service runs it. Its pipelines install cm-kit from `C:\cm\kits\cm-wheels`, so the agent has no folder of its own to copy a wheel to. The kit's wheel there was built again and copied over the earlier file of the same version. The next builds of `CM-System` and `Route-Planner`, 2086 and 2087, installed it again.

```text
Looking in links: c:\cm\kits\cm-wheels
Processing c:\cm\kits\cm-wheels\cm_kit-0.4.0-py3-none-any.whl
Successfully installed cm-kit-0.4.0
```

A second agent, in its own folder, `C:\cm\agent2`, ran by hand in the pool `Windows`. It moved to a new pool, `Windows 2`. It was stopped, and `remove` asked `Enter authentication type (press enter for Integrated)`. With Enter it showed the three `Succeeded` lines of Another Pool. The configuration in `Windows 2`, without the service options, showed `Settings Saved.`, and the agent read `Listening for Jobs`.

## Check

The agent's row under Collection settings, Agent pools, the pool, Agents reads Online, and a build queued after the change passes, its install step naming the new wheel where it changed.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Restart-Service` says it cannot open the service | The window was not run as administrator | Open PowerShell as administrator, and restart again |
| The agent's row reads Offline after the restart | The service did not start, or the computer cannot reach the server | Start the service, and read the newest file under `_diag` in the agent's folder |
| A build still fails with `'py' is not recognized` | Python was installed for one account, not for the whole computer | Install it for the whole computer, and restart the service |
