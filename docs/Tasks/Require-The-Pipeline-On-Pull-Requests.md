# Require The Pipeline On Pull Requests

Bring a pipeline file into the team's code repository by a pull request, make the pipeline on the server from it, and have the server run it on each pull request into the integration branch. A pipeline is a set of steps the server runs on a build agent, the computer that does the work. [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) and [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md) send you here once the file is on your branch, and say which file it is. `<pipeline-file>` on this page is that file's name, such as `cm-pipeline.yml`.

## Two Tokens

You need two personal access tokens. [Make A Personal Access Token](Make-A-Personal-Access-Token.md) says how to make each one.

| Token | Whose | What it is for | Where it goes |
| --- | --- | --- | --- |
| Your own | Your account | The kit's commands you run on your computer on this page. Scopes Work Items (Read), Code (Read and write), and Build (Read and execute) | The `CM_TOKEN` environment variable in your terminal, or the variable the settings file's `token_variable` line names |
| The build's | An account the team keeps for builds, not a person's own | The kit's steps in each build, which write the link from a pull request to its Feature. Scopes Work Items (Read and write) and Code (Read) | The pipeline's `cm-token` variable on the server |

Keep the build's account off the settings file's `approvers` line, as [Server Requirements](../Reference/Server-Requirements.md) says under Permissions. Where the team keeps no account for builds, use your own token for both and replace it when the team makes one. Note the day the build's token expires, since each pull request's build fails from that day until you put a new token in the variable.

## Prerequisites

- Your branch, named by the Feature's id `<id>`, with `<pipeline-file>` and `settings.toml` at the top of the clone, from the page that sent you here.
- The settings file's `policies` section with its `build` line, the name the pipeline is to have, such as `<project> pull request build`. [Set Up The Project On The Server](Set-Up-The-Project-On-The-Server.md) adds the section. The kit makes the pipeline under that name. For a further repository, its line in the `policies.builds` section names the pipeline, and each `cm pipeline create` command on this page takes `--repository <further-repository>` after `create`, as [Add The Pull Request Build Of A Further Repository](Add-The-Pull-Request-Build-Of-A-Further-Repository.md) gives.
- A terminal with the kit installed, and your own token in the variable Two Tokens gives. `<workspace-folder>` is the folder with your own copy of the settings file, where you run the kit.
- A second person who can approve your pull request, since the server counts no author's vote on their own pull request.
- The agent pool the pipeline file names, in the project's list under Project settings, then Agent pools. A project that lacks the pool gets it there with Add pool, choosing the existing pool.
- `Edit build pipeline` and `Queue builds` on the pipelines, `Edit policies` on the repository, and the Administrator role on the agent pool, which [Server Requirements](../Reference/Server-Requirements.md) lists under Permissions.

## Steps

### Send The Branch To The Server

In the clone's folder, save `<pipeline-file>` and `settings.toml` on your branch and send the branch to the server.

PowerShell:

```powershell
cd <clone-folder>
git add <pipeline-file> settings.toml
git commit -m "Add the pull request pipeline"
git push -u origin <id>
```

Bash:

```bash
cd <clone-folder>
git add <pipeline-file> settings.toml
git commit -m "Add the pull request pipeline"
git push -u origin <id>
```

Git prints the branch it sent, ending with a line that reads `branch '<id>' set up to track 'origin/<id>'`.

### Read The Planned Pipeline

Go to your workspace folder and read the pipeline the kit would make. The file is on your branch alone until the pull request completes, so the command reads it there.

PowerShell:

```powershell
cd <workspace-folder>
cm pipeline create --branch <id> --file <pipeline-file>
```

Bash:

```bash
cd <workspace-folder>
cm pipeline create --branch <id> --file <pipeline-file>
```

The table has a row for the pipeline the `build` line names, a row named `Trigger from the file`, and a row for the pipeline's right to use the agent pool the file names. Each reads `absent` the first time, and the command exits 1. This run only reads the server.

### Make The Pipeline

Make the pipeline and give it the pool.

PowerShell:

```powershell
cm pipeline create --branch <id> --file <pipeline-file> --write
```

Bash:

```bash
cm pipeline create --branch <id> --file <pipeline-file> --write
```

Each row reads `added`, and the command exits 0. With the pool given, the pipeline's first build runs without waiting for a person to permit it. With the trigger, a pull request that completes into a branch the file's `trigger` lines name starts a build of that branch. A pipeline made before the kit gave it the trigger reads `absent` on that row, and the command adds the trigger.

### Give The Pipeline The Build Token

Give the pipeline the build's token. On the server, open Pipelines, select the pipeline, and select Edit. Select Variables, then New variable. Type `cm-token` as the name, paste the build's token as the value, select Keep this value secret, then OK. Add any other variable the page that sent you lists the same way. Select Save, then Save again. The kit sends no token to the server, so you set the token on the web page.

### Require The Pipeline On The Branch

Have the server run the pipeline on each pull request into the integration branch.

PowerShell:

```powershell
cm pipeline policies --write
```

Bash:

```bash
cm pipeline policies --write
```

The `Build <pipeline>` row reads `added`. Until the pull request that brings `<pipeline-file>` completes, the `Gate step` row reads `absent`, naming the pipeline's file on the integration branch, and the command exits 1. Once that pull request completes, the row reads `present`, and the command exits 0 where the branch's other policies are in place. Its last line is `Evidence:` and the path of the file it wrote, under the workspace's `output/evidence` folder. A row that reads `not stated` is a policy on the branch that no line of the settings file states, such as another pipeline's requirement, with its policy number. It does not change the exit code. The server now requires the pipeline's build to pass before a pull request into the integration branch can complete.

### Open The Pull Request

Open the pull request. A pull request asks the team to merge your branch into the integration branch, and the reviewers approve it there. On the server, open Repos, then Pull requests, and select New pull request. Choose `<id>` as the branch to merge from and `<integration-branch>` as the branch to merge into. Give it a title, say in the description what it adds, and select Create. The branch policy counts neither the vote of the person who made the pull request nor that of the person who pushed its last commit, so the reviewers approve it from other accounts. Since the server now requires the pipeline, it starts a build for the pull request as you create it.

## Check

Open the pull request you made under Open The Pull Request. Its Overview page lists the build under the required checks. Where the build shows as not started, select Queue beside it.

When the build ends, open it and select the step named `Link the pull request to its change`. Its log has a line like this one, where the first number is the pull request's id and the second is the Feature's.

```text
Pull request 412 linked to 377 (Feature)
```

The Feature appears under Work items on the pull request's Overview page, and the build shows as passed. Have a reviewer other than you approve the pull request, then select Complete. The server keeps Complete greyed out until that approval and the passed build are both there. In the box that opens, set Merge type to Squash commit, as the team completes each pull request. The box Complete associated work items after merging is checked, and closes the Feature, which keeps its approval. Leave it checked for a setup change, whose work ends with this pull request, and select Complete merge. Last, set the pipeline's default branch to the integration branch, so a build you start by hand builds that branch. The kit made the pipeline with your branch, `<id>`, as its default branch, since the file was on that branch alone.

### Open The Triggers

Open the pipeline, select Edit, then the three dots at the top right, then Triggers.

### Get The Sources

Select the YAML tab, then Get sources.

### Choose The Default Branch

Select the box under Default branch for manual and scheduled builds. It opens on the `Mine` tab, which lists only the branches you made, so select All branches. Type the integration branch's name in the filter, then select it.

### Save The Pipeline

Select the arrow beside Save & queue, then Save. In the box that opens, select Save. The comment can stay empty.

### Confirm The Default Branch

Open the pipeline again and select Run pipeline. Branch/tag reads the integration branch. Select Cancel.

## Failures

| Problem | Cause | Fix |
| --- | --- | --- |
| `Branch <id> of repository <repository> has no <pipeline-file>` | The push did not run, or the file is not at the top of the clone | Run Send The Branch To The Server again, and check that `git ls-files <pipeline-file>` prints the name |
| The pool row reads `different` with `the file names no agent pool` | The file still has its placeholder for the pool | Replace it as the page that sent you says, commit, push, and run Read The Planned Pipeline again |
| The pool row reads `absent` with `the project has no agent pool` | The project has no queue for the pool the file names | Add the pool to the project under Project settings, then Agent pools, then Add pool, choosing the existing pool |
| `refused the credential (401)` in the build | The pipeline has no `cm-token` variable, or the build's token has expired or lacks a scope | Set the variable as Give The Pipeline The Build Token gives, with a token that has the scopes Two Tokens names |
| `This pipeline needs permission to access a resource before this run can continue` | The pipeline has no permission for the agent pool, such as after the pool changed | Run Make The Pipeline again, which gives the pool the file names |
| The pull request lists no build at all | The pull request was opened before the server required the pipeline | Select Abandon on the pull request, then Reactivate. The server then reads the requirement and starts the build |
| A build you started by hand from the Pipelines page fails at the gate with `is not on <integration-branch> in the store`, and skips the link step | A build started by hand is no pull request's build, so it runs the gate on the pull request's trial merge | Start a pull request's build from the pull request's Overview page, with Queue beside its build |
| The product owner sees `VS800075` and cannot open the Feature | The product owner's account has no access to the project | Add the account to the project's Contributors group, as [Set Up The Project On The Server](Set-Up-The-Project-On-The-Server.md) gives under Add The People To The Groups |
| The pull request lists two builds | The branch already requires another pipeline's build | Have the project administrator remove that requirement or limit it to that pipeline's folder, on the branch's Policies page |
