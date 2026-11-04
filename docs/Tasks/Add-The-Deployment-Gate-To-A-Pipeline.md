# Add The Deployment Gate To A Pipeline

Run the kit's gate before a deploy step, so a build stops when its commit, or a commit of the branch beneath it, has no approved change behind it. The pipeline engineer does this once for a pipeline that deploys from the integration branch. Where the repository runs ATC, the pipeline from [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md) runs the gate on each merge already, and this page is for the pipeline that deploys. [Pipeline](../Overviews/Pipeline.md) describes the file the gate leaves.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder, with the work items and the code loaded. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs, and [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) shows the loads.
- The pipeline from [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md), or from [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md) where the repository runs ATC, with its `cm-token` variable, and `settings.toml` at the top of the repository.
- `Edit build pipeline` on the pipeline, which [Server Requirements](../Reference/Server-Requirements.md) lists under Permissions.
- A personal access token in that variable with the scopes Work Items (Read and write) and Code (Read). The gate itself only reads, and Work Items (Read) and Code (Read) are enough for a pipeline that runs the gate and no link step.
- The id of a commit on the integration branch that a completed pull request brought, for the trial under Try The Gate From Your Terminal.
- A branch list in which each row passes, so the gate stops only on new work. [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) shows the list. Where the control day or an accepted commit makes a row pass, the file `cm-decisions.json` is at the top of the repository, as [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md) shows.

## Steps

### Try The Gate From Your Terminal

Try the gate from your own terminal, in your workspace folder, with the token in `CM_TOKEN`. Keep `cm-decisions.json` out of your workspace folder. The gate copies that file's decisions into the folder's store in place of the ones there, and they stay after the file is gone, so an old copy removes a control day or an acceptance you recorded since. `<sha>` is the commit's id, and the eight characters `cm change list` prints are enough. [Run The Gate From Your Terminal](Run-The-Gate-From-Your-Terminal.md) has this step by itself, for a person who is not setting up a pipeline.

PowerShell:

```powershell
cm pipeline gate --commit <sha>
```

Bash:

```bash
cm pipeline gate --commit <sha>
```

The gate loads the work items and the branch, then prints the commit's row and the path of the evidence file. The row ends with the status. Where a commit of the branch beneath it is flagged, the gate prints `Flagged commits beneath it:` and those rows as well. Where the folder has a `cm-decisions.json`, the gate prints `Decisions:` with the file, then the branch's policy in effect. The command exits 0 when the commit and each commit beneath it read `authorized`, `before control`, `accepted`, `converted`, `promotion`, or `closed`, and 1 when one of them has another status.

### Choose The Pipeline That Runs The Gate

The pipeline from the pull request build page has the gate in it already, and so does the pipeline from [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md). Their gate runs without `--stop`, so inside an approved report period it reports a flagged commit and the build goes on, as [Report For A Set Period](Report-For-A-Set-Period.md) gives. A deployment stops on a flagged commit in any period, so copy the steps below, with `--stop`, into the pipeline that deploys. Queue the pull request pipeline before a deployment only where the team has no report period.

### Copy The Steps Into The Deploying Pipeline

Add the lines under `variables` to the `variables` of the deploying pipeline's definition, and the lines under `steps` before its deploy step. A definition has one `variables` key and one `steps` key, so merge these into the ones it has. Replace `<wheel-folder>` with the folder on the agent that has the wheel. These lines are for a Linux agent and a pipeline that builds no pull request, so the gate step has no `condition` line, and the publish step runs where the gate wrote its evidence.

| Case | What to do |
| --- | --- |
| The agent is on Windows | Take the install step, the gate step, and the publish step from the output of `cm pipeline template --agent windows`, and leave out the link step. Add `--stop` to the gate step's command, remove its `condition` line, and keep the publish step's `condition` line as the output gives it. Take the `CM_WORKSPACE` and `CM_ENV` lines under `variables` from that output as well |
| The definition has gate steps already, printed for another agent or by an earlier run of `cm pipeline template` | Replace them with these lines |
| The pipeline's default branch on the server is another branch | Set it to the integration branch, as the Check of [Require The Pipeline On Pull Requests](Require-The-Pipeline-On-Pull-Requests.md) gives at its end. A build you queue then builds that branch unless you choose another |

```yaml
variables:
  CM_WORKSPACE: $(Build.SourcesDirectory)
  CM_ENV: $(Agent.TempDirectory)/cm-env

steps:
  - checkout: self
    clean: true
  - script: |
      python3 -m venv $(CM_ENV)
      $(CM_ENV)/bin/pip install --no-index --find-links <wheel-folder> cm-kit
    displayName: Install the kit from the wheel folder

  - script: $(CM_ENV)/bin/cm pipeline gate --stop --commit $(Build.SourceVersion)
    displayName: Stop the build when the change is not approved
    env:
      CM_TOKEN: $(cm-token)

  - task: PublishBuildArtifacts@1
    displayName: Keep the gate's evidence with the build
    condition: and(always(), ne(variables['cmGateEvidence'], ''))
    inputs:
      PathtoPublish: $(Build.SourcesDirectory)/output/evidence
      ArtifactName: cm-evidence
```

The gate step's `--stop` stops a flagged commit inside a report period too. The checkout step cleans the agent's folder, so the build starts with no store and no evidence of an earlier build. Where the deploying pipeline has a checkout step of its own, add `clean: true` to that one. The gate step fails the build when the gate exits 1, or exits 2 because it could not judge, so the steps after it are skipped. The gate names the folder it wrote its evidence to in the pipeline variable `cmGateEvidence`, and the publish step runs where that variable is set, so the evidence is kept for a build the gate stopped with exit 1 as well. A gate that could not judge writes no evidence file, sets no variable, and the publish step is skipped.

### Add The Token Variable

Add the `cm-token` secret variable to the deploying pipeline, with the same token. The first build of a pipeline that is new waits for permission to use the agent pool, as [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) describes.

## Gate Runs

The pipeline from the pull request build page starts for a pull request and when a person queues it. It does not start for a merge into the integration branch. So until its steps are in the pipeline that builds the product, the gate judges a commit only when a person queues that pipeline. The pipeline from [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md) starts for a merge into the integration branch as well, and runs the gate in that build.

The gate judges the commit a build is made from and each commit of the integration branch beneath it. A build has a store of its own, so it reads the governance decisions from `cm-decisions.json` at the top of the repository. [Limits](../Overviews/Limits.md) says which commits each check covers.

## Check

Queue the pipeline on a commit that a completed pull request brought, where the pull request's change is approved. The step named `Stop the build when the change is not approved` passes, and its log has the commit's row with the status `authorized`, then the `Evidence:` line. The deploy step runs.

Queue it on a commit whose change is unapproved, or on a commit pushed without a pull request. The gate step fails with the status `unapproved` or `unauthorized` in its log, and the deploy step is skipped. A later build fails too, with the commit under `Flagged commits beneath it:`, until the change is approved or the commit is accepted.

Both builds have an artifact named `cm-evidence` on their page. It has one file, `gate-<commit>-<time>-<run>.json`, with the verdict.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No commit: pass --commit or set BUILD_SOURCEVERSION` | The command ran outside a build without `--commit` | Add `--commit <sha>` |
| `Commit <sha> is not on <integration-branch> in the store` | The commit is on another branch, or the id given is mistyped. This includes the build of a pull request, whose commit is a merge the server makes only to try the pull request | Run the gate in builds of the integration branch |
| `Environment variable CM_TOKEN is not set` | The step has no `env` lines that set `CM_TOKEN` | Add them, as in the steps |
| `refused the credential (401)` straight after setup | The pipeline has no `cm-token` variable, so the step sent the variable's name in place of a token | Add the variable to the pipeline |
| `Pipeline Artifact Task is not supported in on-premises` | The definition uses `publish:` in place of the build artifact task | Use the `PublishBuildArtifacts@1` task, as in the steps |
| `Give eight characters or more of the commit` | The id given is shorter than eight characters | Copy the id from `cm change list` |
| `Commit <sha> matches <count> commits on <integration-branch>` | The eight or more characters given begin more than one commit's id | Give more of the id |
| `is not a decisions file for <integration-branch>` | The `cm-decisions.json` in the repository was edited by hand, or was written for another branch | Ask the configuration management lead to write the file again with `cm governance decisions` and bring it to the branch |
| `names no workspace, so an earlier version of the kit wrote it` | The `cm-decisions.json` in the repository was written by an earlier version of the kit | Ask the configuration management lead to write the file again with `cm governance decisions` and bring it to the branch |
| `is a decisions file for workspace <workspace-name>, network <network>; this folder is` another | The `cm-decisions.json` was written in another workspace folder, such as the folder of another project, or on another network | Ask the configuration management lead to write the file in the project's own folder and bring it to the branch |
