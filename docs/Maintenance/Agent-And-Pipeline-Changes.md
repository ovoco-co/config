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

Git Bash:

```bash
powershell.exe -NoProfile -Command "Get-Service vstsagent* | Restart-Service; Get-Service vstsagent*"
```

The last command lists the agent's service with the status `Running`.

### Another Pool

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

`remove` prints that it removed the service and the agent from the pool. The configuration prints that the settings were saved, and starts the service. Then change each pipeline's pool. See Pipeline.

An agent that runs in a window of its own has no service. Stop it with Ctrl+C in its window first. Then `remove` prints `Succeeded: Removing agent from the server`, `Succeeded: Removing .credentials`, and `Succeeded: Removing .agent`. Configure it again without `--runAsService` and `--windowsLogonAccount`, and start it. See Agent Run By Hand on [Build Agent](../Configuration/Build-Agent.md).

### Kit Wheel

The agent installs cm-kit from the wheel folder its pipelines name, which is the system's `<wheel-folder>` on the CMDB server, so the wheel [Upgrades](Upgrades.md) gave the system reaches the next build. Where an agent reads a folder of its own, `<agent-kit-folder>`, copy the kit's wheel and its `kit-core` wheel there too.

PowerShell:

```powershell
Copy-Item <wheel-folder>\cm_kit-*.whl, <wheel-folder>\kit_core-*.whl <agent-kit-folder> -Force
```

Git Bash:

```bash
cp -f <wheel-folder>/cm_kit-*.whl <wheel-folder>/kit_core-*.whl <agent-kit-folder>/
```

The command prints no line. The next build's step `Install the kit from the wheel folder` names the new wheel. The ATC pipeline's step installs the kit again only when the kit's wheel or a `kit-core` wheel changed, and prints `installed already` otherwise.

## Pipeline

Change a pipeline after its settings, its pool, or its token change, and queue a build again once a cause is put right. Each pipeline reads its file from the repository and the app's settings from the settings repository at a tag, so a change to them comes in by a pull request, as a setup change. The pipeline engineer does this, with the configuration management lead for the settings file.

### Settings Tag

A change to the app's settings reaches a repository's builds when its pipeline file names the new tag. So one change cannot break each build at once. Bring the change to the settings repository by a pull request the configuration management group approves. Then tag the new commit, in the workspace folder, which is the settings repository's clone.

PowerShell:

```powershell
cd <workspace-folder>
git pull
git tag -a <settings-tag> -m "<what changed>"
git push origin <settings-tag>
```

Git Bash:

```bash
cd <workspace-folder>
git pull
git tag -a <settings-tag> -m "<what changed>"
git push origin <settings-tag>
```

Git shows `* [new tag]` and the tag. Run `cm pipeline policies --write`, which lets pipelines extend the compliance stage at the new tag, and the `Required template` row reads `added`. In each repository, make a Feature and a branch named by its id. Change the `ref: refs/tags/` line of the pipeline file to the new tag, and bring it in by a pull request. See Feature And Branch on [Pipelines](../Configuration/Pipelines.md). The next build's evidence file names the tag under `settings`.

A repository not yet moved keeps a copy of the settings file. Bring the changed lines to the copy by a pull request, without the paths of the lead's computer. See Compliance Stage on [Pipelines](../Configuration/Pipelines.md).

### Another Pool

Where the agent moved to another pool, change the pool's name on the pipeline file's `pool` line, or the `agentPool` variable of the ATC pipeline, by a pull request as above. Once it completes, give the pipeline its right to use the new pool. `<pipeline-file>` is the pipeline's file, such as `cm-pipeline.yml`.

PowerShell:

```powershell
cd <workspace-folder>
cm pipeline create --branch <integration-branch> --file <pipeline-file> --write
```

Git Bash:

```bash
cd <workspace-folder>
cm pipeline create --branch <integration-branch> --file <pipeline-file> --write
```

The pipeline and its trigger read `present`, and the new pool reads `added`. Each repository's pipeline takes `--repository <repository>` after `create`, and the media build `--name <pipeline-name>`.

### Build Token

Where the build's token changed, replace the value of each pipeline's `cm-token` variable. See New Token on [Token Renewal](Token-Renewal.md).

### Build Queued Again

The server's Build policy reads a pull request's last build, so queue it again once the cause of a failure is put right, such as a link made by hand, a token replaced, or a wheel copied. Open the pull request, and select Re-queue beside its build on the Overview page. The new build's reason is `pullRequest`, and the pull request's checks wait for it. A build started by hand from the Pipelines page is no pull request's build, and its gate judges the pull request's trial merge, which is not on the integration branch.

## Examples

On the development computer, the system's agent, in the pool `Windows`, runs in a window from `C:\cm\agent\run.cmd`, and no service runs it. Its pipelines install cm-kit from `C:\cm\kits\cm-wheels`, so the agent has no folder of its own to copy a wheel to. The kit's wheel there was built again and copied over the earlier file of the same version. The next builds of `CM-System` and `Route-Planner`, 2086 and 2087, installed it again.

```text
Looking in links: c:\cm\kits\cm-wheels
Processing c:\cm\kits\cm-wheels\cm_kit-0.4.0-py3-none-any.whl
Successfully installed cm-kit-0.4.0
```

A second agent, in its own folder, `C:\cm\agent2`, ran by hand in the pool `Windows`. It moved to a new pool, `Windows 2`. It was stopped, and `remove` asked `Enter authentication type (press enter for Integrated)`. With Enter it printed the three `Succeeded` lines of Another Pool. The configuration in `Windows 2`, without the service options, printed `Settings Saved.`, and the agent read `Listening for Jobs`.

The deploying pipeline of the `Proto` project names its pool on its `pool` line. Pull request 1529 changed the line to `Windows 2`. After it was completed, the create in the `Proto` workspace read the new pool `added`, and exited 0.

```text
Part                   Result   Detail
Pipeline Proto         present
Trigger from the file  present
Agent pool Windows 2   added
```

The next build, 2170, ran on the agent in `Windows 2` without waiting for a permission, and passed. Pull request 1532 put the `pool` line back to `Windows`.

The `Proto` project's settings file had six sections the repository's copy lacked, among them `release.types` and `release`, which the media build's release check reads. Feature 3858 and its branch copied the lead's file to the top of the `Proto` clone. `git diff settings.toml` printed the CRLF warning, then the new sections and each `clone` line, the `evidence_store` line, and the `manual` section. Those lines were deleted, and the diff then showed the six sections, with the copy's `evidence_store` line and `manual` section gone. Pull request 1530 brought the file in, with `settings.toml` alone.

Pull request 1525 came from a branch named `deploy-note`, which names no work item. Its build stopped at the link step with `Branch deploy-note names no work item`. The Feature was linked by hand under Work items on the pull request's page, and Re-queue beside the build started build 2132, with the reason `pullRequest`. Its link step printed `Pull request 1525 is linked to 3853 by hand; its change is 3853`, and it passed.

![The Overview page of a pull request after Re-queue, with the build queued and the Feature under Work items](../../src/setup/examples/screenshots/pull-request-build-queued-again.png)

The build's token changed on each pipeline. See the Examples of [Token Renewal](Token-Renewal.md).

`cm pipeline create --branch Data-Viewer-Dev --repository Data-Viewer` read the pipeline, its trigger, and the pool `Windows` `present`, and exited 0.

## Check

The agent's row under Collection settings, Agent pools, the pool, Agents reads Online, and a build queued after the change passes, its install step naming the new wheel where it changed.

The pull request's build passes, `cm pipeline policies` reads each row `present` and exits 0, and a build in the new pool runs without waiting for a permission.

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
| A build started by hand fails at the gate with `is not on <integration-branch> in the store` | The build is no pull request's build | Select Re-queue beside the build on the pull request's page |
