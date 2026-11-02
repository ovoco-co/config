# Set Up The Pull Request Build

Make the server run the kit on each pull request into the integration branch. A pull request asks the team to merge a branch into the integration branch. Once this page is done, each pull request starts a build, and the kit's step in it links the pull request to the Feature its branch is named by. The pipeline engineer does this once for the team's code repository. Then the pipeline engineer adds the pull request templates, as [Add The Pull Request Templates](Add-The-Pull-Request-Templates.md) gives. The same pipeline later runs the gate, which [Add The Deployment Gate To A Pipeline](Add-The-Deployment-Gate-To-A-Pipeline.md) covers.

Where the repository runs ATC in its pull request builds, use [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md) in place of this page. That page puts the kit's steps in ATC's pipeline, so one pipeline does both. For a repository beside the code repository, do this page for the code repository first, then [Add The Pull Request Build Of A Further Repository](Add-The-Pull-Request-Build-Of-A-Further-Repository.md).

## Prerequisites

- A build agent, a Linux or Windows computer that runs the server's pipelines, with Python 3.12 or later, in an agent pool the project can use. An agent pool is a named set of agents, listed under Project settings, then Agent pools. `<agent-pool>` is its name. [Set Up A Build Agent](Set-Up-A-Build-Agent.md) gives the steps.
- The kit's wheel, the file the kit installs from, in a folder on the agent that the agent's account can read. `<wheel-folder>` is that folder's path on the agent. [Build The Kit Wheel Folder](Build-The-Kit-Wheel-Folder.md) says how to make it.
- The kit installed on your own computer, and your workspace folder with the team's settings file, including its `policies` section. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) and [Set Up The Project On The Server](Set-Up-The-Project-On-The-Server.md) cover them.
- A clone of the team's code repository on your computer, the repository on the `repository` line of the settings file's `code` section. [Make A Feature And A Branch For A Setup Change](Make-A-Feature-And-A-Branch-For-A-Setup-Change.md) says what a clone is and how to make one.
- The two tokens [Require The Pipeline On Pull Requests](Require-The-Pipeline-On-Pull-Requests.md) gives under Two Tokens, and the permissions it names.

## Steps

### Start The Setup Change

Make a Feature for this work and a branch named by its id, as [Make A Feature And A Branch For A Setup Change](Make-A-Feature-And-A-Branch-For-A-Setup-Change.md) gives. Come back here with the terminal in the clone's folder, on the branch `<id>`.

### Write The Pipeline File

Write the pipeline file, `cm-pipeline.yml`, at the top of the clone. The kit prints it. Use the form for the operating system of the build agent, not of your own computer.

Where the build agent runs Linux, use these.

PowerShell:

```powershell
cm pipeline template | Set-Content -Encoding Ascii cm-pipeline.yml
```

Bash:

```bash
cm pipeline template > cm-pipeline.yml
```

Where the build agent runs Windows, use these.

PowerShell:

```powershell
cm pipeline template --agent windows | Set-Content -Encoding Ascii cm-pipeline.yml
```

Bash:

```bash
cm pipeline template --agent windows > cm-pipeline.yml
```

The command prints no line. The file's steps install the kit on the agent, link a pull request to its Feature, and, in a build of the integration branch, run the gate and keep its evidence.

### Replace The Placeholders

Open `cm-pipeline.yml` in a text editor and replace its placeholders.

| Text in the file | Replace it with |
| --- | --- |
| `<agent-pool>` | The name of the agent pool, as Agent pools under Project settings shows it |
| `<wheel-folder>` | The path of the wheel folder on the agent, such as `/opt/cm-wheels` on a Linux agent or `C:\cm-wheels` on a Windows agent |
| `CM_TOKEN`, in each `env` block | Leave it, unless your settings file has a `token_variable` line. Then type that line's name in its place |

Save the file.

### Copy The Settings File

Copy your settings file into the top of the clone, beside `cm-pipeline.yml`. In a build, the kit reads this copy.

PowerShell:

```powershell
Copy-Item <workspace-folder>\settings.toml .
```

Bash:

```bash
cp <workspace-folder>/settings.toml .
```

Open the copy in a text editor and delete the lines in this table where it has them, since each is a path on your own computer that the agent cannot reach. Delete a section's heading too, such as `[atc]`, where no line is left under it. Keep the rest of the two copies the same from now on, since a line that differs gives the build and you different results for one commit.

| Line | Section |
| --- | --- |
| `evidence_store` | `atc` |
| `clone` | `code` |
| Every line | `manual` |

Where the clone has a `cm-decisions.json` file, leave it. The gate reads it, and [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md) says what it is.

### Bring The Pipeline To The Server

Bring `cm-pipeline.yml` and `settings.toml` in by a pull request and make the pipeline, as [Require The Pipeline On Pull Requests](Require-The-Pipeline-On-Pull-Requests.md) gives, with `cm-pipeline.yml` as `<pipeline-file>`. That page ends with the Check of this page too.

The file's first line is `trigger: none`, so the pipeline runs for a pull request and when a person starts it. A merge into the integration branch does not start it, so the gate does not run then. [Add The Deployment Gate To A Pipeline](Add-The-Deployment-Gate-To-A-Pipeline.md) says how the gate gets to run.

## Check

The pull request's build links it to the Feature, as the Check of [Require The Pipeline On Pull Requests](Require-The-Pipeline-On-Pull-Requests.md) gives. To see what the link step would do for another open pull request, run this in your workspace folder, where `<id>` is that pull request's id. It reads the server and adds no link.

PowerShell:

```powershell
cm pipeline link --pull-request <id> --dry-run
```

Bash:

```bash
cm pipeline link --pull-request <id> --dry-run
```

The kit prints `Would link pull request <id> to <work-item>` for a pull request with no link yet, and `Pull request <id> is linked to <work-item> already` for one the build has linked. For a pull request a person linked to work under a change, it prints `Pull request <id> is linked to <work-item> by hand; its change is <change-id>`.

## Later Changes

| Change | Action |
| --- | --- |
| The token nears its expiry | Make a new token for the same account, open the pipeline, select Edit, then Variables, and replace the value of `cm-token` |
| A later version of the kit | Build its wheel and put it in the agent's folder in place of the earlier one, as [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) gives under Update The Kit. Each build installs the kit afresh from that folder |
| The settings file changes | Change the copy in the repository by a pull request, and the lead's copy with it |
| The agent moves from Linux to Windows, or back | Print the definition again with the other `--agent` form, replace its placeholders, and change the file by a pull request. Where the pool changed, set it on the server too. Then queue a build |
| A build failed at the link step or the gate, and the cause is put right | Queue the build again from the pull request's page, since the Build policy reads the last build |

## Failures

| Message in the build | Cause | Fix |
| --- | --- | --- |
| `python3: command not found`, or `'py' is not recognized` on a Windows agent | The agent has no Python on its path, or the definition is the form for the other operating system | Install Python 3.12 or later for the account the agent runs as, or print the definition again with the right `--agent` |
| `Could not find a version that satisfies the requirement cm-kit` | The wheel is missing from `<wheel-folder>`, or the agent's account cannot read the folder | Copy the wheel there and check the folder's permissions |
| `No settings file` | `settings.toml` is missing from the top of the repository | Add it, as Copy The Settings File gives |
| `Environment variable CM_TOKEN is not set` | The step has no `env` lines that set `CM_TOKEN` | Print the definition again, which has them |
| `refused the credential (401)` straight after setup | The pipeline has no `cm-token` variable, so the step sent the variable's name in place of a token | Add the variable, as [Require The Pipeline On Pull Requests](Require-The-Pipeline-On-Pull-Requests.md) gives |
| `refused the credential (401)` | The build's token has expired or lacks a scope | Make a token with the scopes [Require The Pipeline On Pull Requests](Require-The-Pipeline-On-Pull-Requests.md) gives under Two Tokens, and update the variable |
| `Branch <name> names no work item` | The pull request's source branch has a name other than a change's id. A pull request from such a branch fails this step until it is linked | The developer links the pull request, as [Link A Pull Request By Hand](Link-A-Pull-Request-By-Hand.md) shows, and queues the build again from the pull request's page, since the policy reads the last build |
| `<id> is a <type>; its change is <change-id>; link the pull request by hand` | The source branch is named by the id of work under a change, and the pull request has no link | The developer links the pull request, as the same page shows |
