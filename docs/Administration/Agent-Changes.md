# Agent Changes

Keep a build agent running after a change on its computer. The agent runs as a Windows service, as [Build Agent](Build-Agent.md) set it up, and finds a program on the path its service account had when the service started. The pipeline engineer does this after a program is installed or updated on the agent's computer, when the agent moves to another pool, and when a kit's wheel changes.

## Steps

### Restart The Agent After An Install (A/B)

Restart the agent's service, so it finds the program installed or updated since it started. Run it in a PowerShell window run as administrator. The service finishes the job it is running before it stops.

PowerShell:

```powershell
Get-Service vstsagent* | Restart-Service
Get-Service vstsagent*
```

Bash:

```bash
powershell.exe -NoProfile -Command "Get-Service vstsagent* | Restart-Service; Get-Service vstsagent*"
```

The last command lists the agent's service with the status `Running`.

### Move The Agent To Another Pool (A/B)

Take the agent out of its pool, then configure it again in the other pool, as a service under the same account. Run the commands in `<agent-folder>`, in a PowerShell window run as administrator. `remove` asks how to sign in to the server; answer `integrated`, which uses your Windows account. The configuration asks for the service account's password.

PowerShell:

```powershell
cd <agent-folder>
.\config.cmd remove
.\config.cmd --url <collection> --auth integrated --pool <agent-pool> --agent <agent-name> --runAsService --windowsLogonAccount <service-account>
```

Bash:

```bash
cd <agent-folder>
./config.cmd remove
./config.cmd --url <collection> --auth integrated --pool <agent-pool> --agent <agent-name> --runAsService --windowsLogonAccount <service-account>
```

`remove` prints that it removed the service and the agent from the pool. The configuration prints that the settings were saved, and starts the service. Then change each pipeline's pool, as [Pipeline Changes](Pipeline-Changes.md) gives.

### Replace The Kit's Wheel On The Agent (A/B)

The agent installs cm-kit from the wheel folder its pipelines name, which is the system's `<wheel-folder>` on the CMDB server, so the wheel [Kit Upgrades](Kit-Upgrades.md) gave the system reaches the next build. Where an agent reads a folder of its own, `<agent-kit-folder>`, copy the wheel there too.

PowerShell:

```powershell
Copy-Item <wheel-folder>\cm_kit-*.whl <agent-kit-folder> -Force
```

Bash:

```bash
cp -f <wheel-folder>/cm_kit-*.whl <agent-kit-folder>/
```

The command prints no line. The next build's step `Install the kit from the wheel folder` names the new wheel. The ATC pipeline's step installs the kit again only when the wheel's file changed, and prints `installed already` otherwise.

## Check

The agent's row under Collection settings, Agent pools, the pool, Agents reads Online, and a build queued after the change passes, its install step naming the new wheel where it changed.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Restart-Service` says it cannot open the service | The window was not run as administrator | Open PowerShell as administrator, and restart again |
| The agent's row reads Offline after the restart | The service did not start, or the computer cannot reach the server | Start the service, and read the newest file under `_diag` in the agent's folder |
| A build still fails with `'py' is not recognized` | Python was installed for one account, not for the whole computer | Install it for the whole computer, and restart the service |
| A build waits with `This pipeline needs permission to access a resource` | The pipeline is not allowed the new pool | Give the pool, as [Pipeline Changes](Pipeline-Changes.md) gives |
