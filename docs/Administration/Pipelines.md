# Pipelines

Make the pipelines each domain runs. A pipeline is a set of steps the server runs on a build agent, from a pipeline file in a repository. On Bravo, where the development is, the pull request build links each pull request to its Feature and, in a build of the integration branch, runs the gate, which stops a build whose commit has no approved change. The media build of a release tag runs the release check, which stops it while the release may not ship, and writes the bill of materials. Each of those builds has a page of its own, and its step on this page links that page. On Alpha, which has no development, the pipelines are the loads and the reports. The pipeline engineer does this, with the configuration management lead, after [CM Database](CM-Database.md), on the pool [Build Agent](Build-Agent.md) set up.

Each pipeline comes in as a setup change: a Feature the product owner approves, a branch named by its id, and a pull request another account approves.

## Each Repository

Do the Bravo steps from Make A Feature And A Branch to Set The Pipeline's Default Branch once for each repository the settings file lists, in that repository's clone. Each repository gets its own pipeline file, its own pipeline, and its own policies on its integration branch.

On this page `<repository>`, `<clone-folder>`, `<integration-branch>`, and `<pipeline>` are the values of the repository you are setting up. The filled manual has the default repository's values in place, and a filled copy for each other repository has that repository's. See [Filled Manuals](Filled-Manuals.md). So follow this page in the repository's own copy.

## Two Tokens

| Token | Whose | What it is for | Where it goes |
| --- | --- | --- | --- |
| Your own | Your account | The kit's commands you run on this page. Scopes Work Items (Read), Code (Read and write), and Build (Read and execute) | The token variable of your terminal. See [Tokens](Tokens.md). |
| The build's | An account the team keeps for builds, not a person's own | The kit's steps in each build, which write the link from a pull request to its Feature. Scopes Work Items (Read and write) and Code (Read) | The pipeline's `cm-token` variable on the server |

Keep the build's account off the settings file's `approvers` line. Where the team keeps no account for builds, use your own token for both and replace it when the team makes one. Note the day the build's token expires, since each build fails from that day until the variable has a new token.

## Prerequisites

- A terminal set up for the kits, with your own token set. See [Workspaces](Workspaces.md).
- The settings file's `policies` section, and each repository's `build` line, which names its pull request pipeline. See [Server Project](Server-Project.md).
- The repository's clone, `<clone-folder>`, which is `<projects-folder>\<repository>` from [Computer](Computer.md).
- `Edit build pipeline` and `Queue builds` on the pipelines, `Edit policies` on the repository, and the Administrator role on the agent pool.
- A second person who can approve your pull requests, since the server counts no author's vote on their own.

## Steps

### Make A Feature And A Branch (B)

A Feature is a work item, a record on the server's Boards page that describes one change the team plans to make. The kit counts a commit into a repository as approved only where it traces to a Feature the product owner approved. A setup change, such as a pipeline file, is a change to the repository too, so it needs a Feature of its own. A branch keeps your change apart from the team's work until a pull request brings it in, and naming the branch by the Feature's id tells the pipeline which Feature the change is for.

In a browser, open the project on the server, select Boards, then Work items. Select New Work Item, then Feature, and a blank Feature opens. In the Title box, type what the change is, such as `Run the kit in the pull request build`. In the Description box, type what the change adds, such as `Adds cm-pipeline.yml and settings.toml at the top of <repository>, so the kit checks each pull request.`, with your repository's name. The product owner reads this description to decide whether to approve the change.

Select Save. The server gives the Feature a number, shown beside its title. That number is the Feature's id, written `<id>` on this page.

Send the product owner the id and ask them to approve it. To approve, the product owner opens the Feature, changes its State box to the approved state, and selects Save. The product owner's account needs to be in the project's Contributors group to open the Feature. You can go on before the approval. Until then the kit reads the change as `unapproved`.

Make a branch named by the id from the integration branch, in the clone's folder. Where Git cannot sign in with your Windows account, first make `$pair`, then write `git -c http.extraHeader="Authorization: Basic $pair" fetch origin` in place of `git fetch origin`. See Token For Git on [Server Connection Faults](../Reference/Server-Connection-Faults.md).

PowerShell:

```powershell
cd <clone-folder>
git fetch origin
git checkout -b <id> origin/<integration-branch>
```

Bash:

```bash
cd <clone-folder>
git fetch origin
git checkout -b <id> origin/<integration-branch>
```

Git prints `Switched to a new branch '<id>'` and `branch '<id>' set up to track 'origin/<integration-branch>'`. `git branch --show-current` then prints `<id>`.

### Read The Repository's Own Files (B)

Where the repository has a pipeline file or a settings file at its top already, read them before you write yours, so the lines another team added stay. The command lists the top's files, then prints the settings file the integration branch has.

PowerShell:

```powershell
git ls-tree --name-only origin/<integration-branch>
git show origin/<integration-branch>:settings.toml
```

Bash:

```bash
git ls-tree --name-only origin/<integration-branch>
git show origin/<integration-branch>:settings.toml
```

The first lists the files and folders at the top of the branch. The second prints the settings file, or `fatal: path 'settings.toml' does not exist` where the branch has none.

### Write The Pipeline File (B)

Write the pull request build's file, `cm-pipeline.yml`, at the top of the clone. The kit prints it, in the form for a Windows agent. Where the repository is to run ATC, write the ATC pipeline from [ATC](ATC.md) in its place later. The file's steps install the kit on the agent, link a pull request to its Feature, and, in a build of the integration branch, run the gate and keep its evidence.

PowerShell:

```powershell
cm pipeline template --agent windows | Set-Content -Encoding Ascii cm-pipeline.yml
```

Bash:

```bash
cm pipeline template --agent windows > cm-pipeline.yml
```

The command prints no line. For a Linux agent, give `--agent linux`, and the file's steps run in Bash. Where the clone has a `cm-decisions.json` file at its top, leave it. The gate reads it. See [Accept A Commit On The Branch](../Tasks/Accept-A-Commit-On-The-Branch.md).

### Replace The Placeholders (B)

Open `cm-pipeline.yml` in a text editor and replace its placeholders, then save it. The file's first line is `trigger: none`, so it runs for a pull request and when a person starts it.

| Text in the file | Replace it with |
| --- | --- |
| `<agent-pool>` | The agent pool's name |
| `<wheel-folder>` | The path of cm-kit's wheel folder on the agent |
| `CM_TOKEN`, in each `env` block | Leave it, unless the settings file has a `token_variable` line. Then type that line's name |

### Copy The Settings File To The Clone (B)

Copy your settings file to the top of the clone, beside the pipeline file. A build reads this copy. Then open the copy and delete the lines that are paths on your own computer, which the agent cannot reach, and a section's heading where no line is left under it. Each repository's clone has the same copy. Keep the copies the same as yours from then on, except for those lines. Where the repository had a settings file, keep the lines it has that yours lacks, and add them to yours.

PowerShell:

```powershell
Copy-Item <workspace-folder>\settings.toml .
```

Bash:

```bash
cp <workspace-folder>/settings.toml .
```

| Line | Section |
| --- | --- |
| `evidence_store` | `atc` |
| `clone` | Each table under `code.repositories` |
| Each line | `manual` |

### Send The Branch To The Server (B)

PowerShell:

```powershell
git add cm-pipeline.yml settings.toml
git commit -m "Add the pull request pipeline"
git push -u origin <id>
```

Bash:

```bash
git add cm-pipeline.yml settings.toml
git commit -m "Add the pull request pipeline"
git push -u origin <id>
```

Git prints the branch it sent, ending with `branch '<id>' set up to track 'origin/<id>'`.

### Make The Pipeline And Give It The Pool (B)

In your workspace, read the pipeline the kit would make from the file on your branch of the repository, then make it. The pipeline takes the name the repository's `build` line gives, and the right to use the pool the file names.

PowerShell:

```powershell
cd <workspace-folder>
cm pipeline create --repository <repository> --branch <id> --file cm-pipeline.yml
cm pipeline create --repository <repository> --branch <id> --file cm-pipeline.yml --write
```

Bash:

```bash
cd <workspace-folder>
cm pipeline create --repository <repository> --branch <id> --file cm-pipeline.yml
cm pipeline create --repository <repository> --branch <id> --file cm-pipeline.yml --write
```

The first prints a row for the pipeline, a row named `Trigger from the file`, and a row for the pool, each `absent`, and exits 1. The second prints each row `added`, and exits 0.

### Give The Pipeline The Build's Token (B)

On the server, open Pipelines, select the pipeline, and select Edit. Select Variables, then New variable. Type `cm-token` as the name, paste the build's token as the value, select Keep this value secret, then OK. Select Save, then Save again. The kit sends no token to the server, so you set it on the web page.

### Require The Pipeline On The Branch (B)

Have the server run the pipeline on each pull request into the integration branch. The command reads each repository the settings file lists, so a repository you have not set up yet has rows that read `absent`.

PowerShell:

```powershell
cm pipeline policies --write
```

Bash:

```bash
cm pipeline policies --write
```

The `Build <pipeline>` row reads `added`. Until the pull request that brings `cm-pipeline.yml` completes, the `Gate step` row reads `absent`, and the command exits 1. The last line is `Evidence:` and the path of the file it wrote.

### Open And Complete The Pull Request (B)

On the server, open Repos, then Pull requests, then New pull request. Choose `<id>` as the branch to merge from and `<integration-branch>` as the branch to merge into, give it a title, say in the description what it adds, and select Create. The server starts a build for it. Once the build ends, its step `Link the pull request to its change` has a line such as `Pull request 412 linked to 377 (Feature)`, and the Feature is under Work items on the pull request's page.

Have a reviewer other than you approve it, then select Complete. In the box that opens, set Merge type to Squash commit, leave Complete associated work items after merging checked, since the setup change's work ends here, and select Complete merge.

Then run the policy check again. Each row reads `present`, the `Gate step` row among them, and the command exits 0.

### Set The Pipeline's Default Branch (B)

The kit made the pipeline with your branch as its default, since the file was on that branch alone. Set it to the integration branch, so a build you start by hand builds that branch. Open the pipeline, select Edit, then the three dots at the top right, then Triggers. Select the YAML tab, then Get sources. Select the box under Default branch for manual and scheduled builds, select All branches, type the integration branch's name in the filter, and select it. Select the arrow beside Save & queue, then Save, then Save again. Open the pipeline and select Run pipeline: Branch/tag reads the integration branch. Select Cancel.

### Add The Pull Request Templates (B)

Put the definition of done in each new pull request, from two template files in the repository's default branch. See [Pull Request Templates](Pull-Request-Templates.md).

### Bring The Decisions To The Builds (B)

Record the control day first. See Record The Control Day First on [Scheduled Checks](Scheduled-Checks.md). Then bring the decisions file, `cm-decisions.json`, to the integration branch before the gate and the media build depend on it. A build has a store of its own, so it reads the governance decisions only from that file. See [Bring The Decisions To The Builds](../Tasks/Bring-The-Decisions-To-The-Builds.md). The configuration management lead brings the file again after each decision.

### Add The Deployment Gate (B)

Add the gate, with `--stop`, before the deploy step of each pipeline that deploys from the integration branch. See [Deployment Gate](Deployment-Gate.md).

### Add The Media Build (B)

Make the build a release tag starts. It runs the release check before the media steps and writes the release's software bill of materials. See [Media Build](Media-Build.md).

### Make The Load Pipeline (A)

Make the pipeline that runs the loads in order: the work items, then the code, the tags, and the files, then `cm pipeline collect`. No kit has this pipeline's file yet. Until it has, the loads run on a schedule. See [Scheduled Checks](Scheduled-Checks.md).

### Make The Report Pipelines (A)

Make a pipeline for each report, with its values, such as a release tag or an iteration path, as parameters, so the CM team and the operations team start a report from its Run button. No kit has these pipelines' files yet.

## Later Changes

| Change | Action |
| --- | --- |
| The build's token nears its expiry | Make a new token for the same account. Open each repository's pipeline, select Edit, then Variables, and replace the value of `cm-token` |
| A later version of the kit | Build its wheel and put it in the agent's folder in place of the earlier one. See [Kit Upgrades](Kit-Upgrades.md). Each build installs the kit from that folder |
| The settings file changes | Change the copy in each repository by a pull request of its own, and the lead's copy with it, so the copies stay the same |
| The team adds a repository | Add its table to the settings file, fill the manual again, and do this page's Bravo steps for it. Then bring the settings file's new lines to each other repository's copy. See Repository Added Later on [Workspace Start](Workspace-Start.md). |
| The agent moves from Linux to Windows, or back | Print the definition again with the other `--agent` form, replace its placeholders, and change the file by a pull request. Where the pool changed, set it on the server too. Then queue a build |
| A build failed at the link step or the gate, and the cause is put right | Queue the build again from the pull request's page, since the Build policy reads the last build |

## Check

On the pull request build, the step `Link the pull request to its change` passes, and a build of the integration branch runs the step `Stop the build when the change is not approved`, whose log has the commit's row with `authorized`, then `Decisions:` with the file's name, then the branch's policy in effect. `cm pipeline policies` reads each row `present`, and exits 0.

To see what the link step would do for another open pull request, run this in your workspace folder, where `<id>` is the pull request's id.

PowerShell:

```powershell
cm pipeline link --pull-request <id> --dry-run
```

Bash:

```bash
cm pipeline link --pull-request <id> --dry-run
```

The kit prints `Would link pull request <id> to <work-item>` for a pull request with no link yet, and `Pull request <id> is linked to <work-item> already` for one the build linked. For a pull request a person linked to work under a change, it prints `Pull request <id> is linked to <work-item> by hand; its change is <change-id>`.

The pages the later steps point to have checks of their own.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `'py' is not recognized`, in a build | The agent's account has no Python on its path | Install Python for the whole computer and restart the agent's service |
| `Could not find a version that satisfies the requirement cm-kit` | The wheel is missing from the agent's wheel folder, or the agent's account cannot read the folder | Copy the wheel there and check the folder's permissions |
| `No settings file`, in a build | `settings.toml` is missing from the top of the repository | Add it. See Copy The Settings File To The Clone. |
| `refused the credential (401)`, in a build | The pipeline has no `cm-token` variable, or the build's token expired or lacks a scope | Set the variable with a token that has the scopes under Two Tokens |
| `Environment variable CM_TOKEN is not set`, in a build | The step has no `env` lines that set `CM_TOKEN` | Print the definition again, which has them |
| `refused the credential (401)` straight after setup | The pipeline has no `cm-token` variable, so the step sent the variable's name in place of a token | Add the variable. See Give The Pipeline The Build's Token. |
| `<id> is a <type>; its change is <change-id>; link the pull request by hand` | The source branch is named by the id of work under a change, and the pull request has no link | The developer links the pull request. See [Link A Pull Request By Hand](../Tasks/Link-A-Pull-Request-By-Hand.md). |
| `Branch <name> names no work item` | The pull request's source branch is not named by a change's id | Link the pull request by hand, and queue the build again from the pull request's page. See [Link A Pull Request By Hand](../Tasks/Link-A-Pull-Request-By-Hand.md). |
| `Branch <id> of repository <repository> has no <pipeline-file>` | The push did not run, or the file is not at the top of the clone | Push again, and check that `git ls-files <pipeline-file>` prints the name |
| The pool row reads `different` with `the file names no agent pool` | The file still has its placeholder for the pool | Replace it, commit, push, and run the create again |
| The pool row reads `absent` with `the project has no agent pool` | The project lacks the pool | Add it under Project settings, then Agent pools, then Add pool, choosing the existing pool |
| `This pipeline needs permission to access a resource before this run can continue` | The pipeline has no permission for the pool | Run the create with `--write` again, which gives the pool |
| The pull request lists two builds | The branch already requires another pipeline's build | Have the project administrator remove that requirement or limit it to that pipeline's folder, on the branch's Policies page |
| The product owner sees `VS800075` and cannot open the Feature | The product owner's account has no access to the project | Add the account to the project's Contributors group. See Add The People To The Groups on [Server Project](Server-Project.md). |
| New Work Item offers no Feature | The project's process names its change type another way, such as Change Request | Make the type the settings file's `change_types` line names |
| `fatal: 'origin/<integration-branch>' is not a commit` | The branch name is spelled another way on the server, or the fetch did not run | Run `git branch -r`, which lists the server's branches, and use the name as it shows it |
| `fatal: a branch named '<id>' already exists` | You made the branch before | Switch to it with `git switch <id>` |
| The pull request lists no build | The pull request was opened before the server required the pipeline | Select Abandon on the pull request, then Reactivate |
| A build started by hand fails at the gate with `is not on <integration-branch> in the store` | A build started by hand from the Pipelines page is no pull request's build | Start a pull request's build from the pull request's page, with Queue beside its build |
| `is not a decisions file for <integration-branch>` | The decisions file was edited by hand, or written for another branch | Write it again with `cm governance decisions` and bring it to the branch |
| `Pipeline Artifact Task is not supported in on-premises` | The definition uses `publish:` in place of the build artifact task | Use the `PublishBuildArtifacts@1` task |
| `Settings file names no repository <repository>; list it under code.repositories` in a build | The repository's copy of `settings.toml` lacks the repository's table, or names it with another spelling | Copy the settings file again, and bring it in by a pull request. See Copy The Settings File To The Clone. |
| `Repository <repository> has no branch <integration-branch>` | The branch's name in the repository's table differs from the server's | Copy the name from the branch list under Repos, then Branches |
| A repository's row `Build <pipeline>` reads `not stated`, naming another repository's pipeline | That repository's Build policy covers this branch too, such as one set on every repository of the project | Have the project administrator limit that policy to its own repository's branch, on the Policies page of this repository's branch |
