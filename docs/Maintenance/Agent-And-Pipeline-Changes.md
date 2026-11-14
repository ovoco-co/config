# Agent And Pipeline Changes

Keep a build agent and its pipelines running after a change. The Agent section covers a change on the agent's computer, and the Pipeline section a change to a pipeline's settings file, pool, or token. The agent runs as a Windows service, as [Build Agent](../Configuration/Build-Agent.md) set it up, and finds a program on the path its service account had when the service started. The pipeline engineer does this after a program is installed or updated on the agent's computer, when the agent moves to another pool, and when a kit's wheel changes.

## Agent

### Agent Restart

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

### Another Pool

Take the agent out of its pool, then configure it again in the other pool, as a service under the same account. Run the commands in `<agent-folder>`, in a PowerShell window run as administrator. `remove` asks how to sign in to the server. Answer `integrated`, which uses your Windows account. The configuration asks for the service account's password.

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

`remove` prints that it removed the service and the agent from the pool. The configuration prints that the settings were saved, and starts the service. Then change each pipeline's pool. See Pipeline.

### Kit Wheel

The agent installs cm-kit from the wheel folder its pipelines name, which is the system's `<wheel-folder>` on the CMDB server, so the wheel [Upgrades](Upgrades.md) gave the system reaches the next build. Where an agent reads a folder of its own, `<agent-kit-folder>`, copy the wheel there too.

PowerShell:

```powershell
Copy-Item <wheel-folder>\cm_kit-*.whl <agent-kit-folder> -Force
```

Bash:

```bash
cp -f <wheel-folder>/cm_kit-*.whl <agent-kit-folder>/
```

The command prints no line. The next build's step `Install the kit from the wheel folder` names the new wheel. The ATC pipeline's step installs the kit again only when the wheel's file changed, and prints `installed already` otherwise.

## Pipeline

Change a pipeline after its settings, its pool, or its token change, and queue a build again once a cause is put right. Each pipeline reads its file and the settings file's copy from the repository, so a change to them comes in by a pull request, as a setup change. The pipeline engineer does this, with the configuration management lead for the settings file.

### Settings File Copy

A line that differs between the lead's settings file and the repository's copy gives the builds and the lead different results for one commit. After the lead's file changes, make a Feature and a branch named by its id copy the file to the top of the clone. Then delete each `clone` line, the `evidence_store` line, and the `manual` section, which name folders on the lead's computer. See Feature And Branch on [Pipelines](../Configuration/Pipelines.md). See Pipeline File on Pipelines.

PowerShell:

```powershell
cd <clone-folder>
Copy-Item <workspace-folder>\settings.toml .
git diff settings.toml
```

Bash:

```bash
cd <clone-folder>
cp <workspace-folder>/settings.toml .
git diff settings.toml
```

The diff shows the lines that changed. On Windows it first prints `warning: in the working copy of 'settings.toml', LF will be replaced by CRLF the next time Git touches it`, which changes no line of the comparison. Once those lines are out of it, commit the file, push the branch, and bring it in by a pull request, with `settings.toml` alone. See Pipeline File on Pipelines and Pull Request Pipeline on Pipelines.

### Another Pool

Where the agent moved to another pool, change the pool's name on the pipeline file's `pool` line, or the `agentPool` variable of the ATC pipeline, by a pull request as above. Once it completes, give the pipeline its right to use the new pool. `<pipeline-file>` is the pipeline's file, such as `cm-pipeline.yml`.

PowerShell:

```powershell
cd <workspace-folder>
cm pipeline create --branch <integration-branch> --file <pipeline-file> --write
```

Bash:

```bash
cd <workspace-folder>
cm pipeline create --branch <integration-branch> --file <pipeline-file> --write
```

The pipeline and its trigger read `present`, and the new pool reads `added`. Each repository's pipeline takes `--repository <repository>` after `create`, and the media build `--name <pipeline-name>`.

### Build Token

Where the build's token changed, replace the value of each pipeline's `cm-token` variable. See New Token on [Token Renewal](Token-Renewal.md).

### Build Queued Again

The server's Build policy reads a pull request's last build, so queue it again once the cause of a failure is put right, such as a link made by hand, a token replaced, or a wheel copied. Open the pull request, and select Queue beside its build on the Overview page. A build started by hand from the Pipelines page is no pull request's build, and its gate judges the pull request's trial merge, which is not on the integration branch.

## Examples

On the development computer, the system's agent, in the pool `Windows`, runs in a window from `C:\cm\agent\run.cmd`, and no service runs it. Its pipelines install cm-kit from `C:\cm\kits\cm-wheels`, so the agent has no folder of its own to copy a wheel to. The kit's wheel there was built again and copied over the earlier file of the same version. The next builds of `CM-System` and `Route-Planner`, 2086 and 2087, installed it again.

```text
Looking in links: c:\cm\kits\cm-wheels
Processing c:\cm\kits\cm-wheels\cm_kit-0.4.0-py3-none-any.whl
Successfully installed cm-kit-0.4.0
```

The lead's settings file was copied to the top of the `Data-Viewer` clone, on its integration branch. `git diff settings.toml` printed the CRLF warning, then marked as added each `clone` line, the `evidence_store` line, and the `manual` section. The copy was then put back with `git checkout -- settings.toml`, since the settings had no change for the builds.

`cm pipeline create --branch Data-Viewer-Dev --repository Data-Viewer` read the pipeline, its trigger, and the pool `Windows` `present`, and exited 0.

## Check

The agent's row under Collection settings, Agent pools, the pool, Agents reads Online, and a build queued after the change passes, its install step naming the new wheel where it changed.

The pull request's build passes, `cm pipeline policies` reads each row `present` and exits 0, and a build in the new pool runs without waiting for a permission.

## Untested

These steps were not run on the development computer.

- Agent Restart. The agent runs in a window, with no service to restart. Restarting a service needs a window run as administrator.
- Another Pool, for the agent and for a pipeline. The system has one agent, in one pool, and the agent stays in it. Moving it needs the agent's configuration removed and made again, as administrator, with the service account's password.
- Build Token. Setting a pipeline's `cm-token` is the CM Lead's alone.
- Build Queued Again from a pull request's Overview page. Queue a failed pull request's build there, and read that the new build is the pull request's.
- The settings file's copy brought in by a pull request. Make a Feature and a branch, copy the file, take the lines out, and complete the pull request.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Restart-Service` says it cannot open the service | The window was not run as administrator | Open PowerShell as administrator, and restart again |
| The agent's row reads Offline after the restart | The service did not start, or the computer cannot reach the server | Start the service, and read the newest file under `_diag` in the agent's folder |
| A build still fails with `'py' is not recognized` | Python was installed for one account, not for the whole computer | Install it for the whole computer, and restart the service |
| A build waits with `This pipeline needs permission to access a resource` | The pipeline is not allowed the new pool | Give the pool. See Pipeline. |
| `No settings file`, in a build | The copy is missing from the top of the repository | Bring it in by a pull request |
| The pool row reads `absent` with `the project has no agent pool` | The project lacks the new pool | Add it under Project settings, then Agent pools, then Add pool, choosing the existing pool |
| `This pipeline needs permission to access a resource before this run can continue` | The pipeline is not yet allowed the new pool | Run the create with `--write`, which gives the pool |
| A build started by hand fails at the gate with `is not on <integration-branch> in the store` | The build is no pull request's build | Queue it from the pull request's page |
