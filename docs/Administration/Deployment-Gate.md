# Deployment Gate

Run the kit's gate before a deploy step, so a build stops when its commit, or a commit of the branch beneath it, has no approved change behind it. The pipeline engineer does this once for each pipeline that deploys from the integration branch, after [Pipelines](Pipelines.md). [Pipeline](../Overviews/Pipeline.md) describes the evidence file the gate leaves.

## Gate Runs

The pull request build from [Pipelines](Pipelines.md) runs the gate in a build of the integration branch, without `--stop`. Inside an approved report period it reports a flagged commit and the build goes on. See [Report For A Set Period](../Tasks/Report-For-A-Set-Period.md). The pipeline from [ATC](ATC.md) runs the gate the same way on each merge.

A pipeline that deploys stops on a flagged commit in any period. So its gate step has `--stop`, and this page adds it.

The gate judges the commit a build is made from and each commit of the integration branch beneath it. A build has a store of its own, so it reads the governance decisions from `cm-decisions.json` at the top of the repository. [Limits](../Overviews/Limits.md) says which commits each check covers.

## Each Repository

Add the gate to each pipeline that deploys, in the repository its file is in. Do the steps once for each, in that repository's filled copy of this page. See [Filled Manuals](Filled-Manuals.md).

## Prerequisites

- A terminal set up for the kits, with your own token set and the work items and the code loaded. See [Workspaces](Workspaces.md).
- The pull request build from [Pipelines](Pipelines.md), or the pipeline from [ATC](ATC.md), with `settings.toml` at the top of the repository.
- The pipeline that deploys from the integration branch, and `Edit build pipeline` on it. [Server Requirements](../Reference/Server-Requirements.md) lists the permission under Permissions.
- The build's token, with the scopes Work Items (Read) and Code (Read). See Two Tokens on [Pipelines](Pipelines.md).
- The id of a commit on the integration branch that a completed pull request brought, for Try The Gate From Your Terminal.
- A branch list in which each row passes, so the gate stops only on new work. See [Check A Branch Before Integration Testing](../Tasks/Check-A-Branch-Before-Integration-Testing.md).
- The decisions file, `cm-decisions.json`, at the top of the repository, where the control day or an accepted commit makes a row pass. See Bring The Decisions To The Builds on [Pipelines](Pipelines.md).

## Steps

### Try The Gate From Your Terminal (B)

Run the gate on the commit in your workspace folder, before a pipeline stops on it. `<sha>` is the commit's id. The eight characters `cm change list` shows are enough.

Keep `cm-decisions.json` out of your workspace folder. The gate copies that file's decisions into the folder's store in place of the ones there, and they stay after the file is gone. So an old copy removes a control day or an acceptance you recorded since.

PowerShell:

```powershell
cm pipeline gate --commit <sha>
```

Bash:

```bash
cm pipeline gate --commit <sha>
```

The gate loads the work items and the branch. It shows the commit's row, ending with the status, and the path of the evidence file. Where a commit beneath it is flagged, it shows `Flagged commits beneath it:` and those rows.

The command exits 0 when the commit and each commit beneath it read `authorized`, `before control`, `accepted`, `converted`, `promotion`, or `closed`. It exits 1 when one of them has another status. Settle a flagged commit before you add the gate to the pipeline. See [Accept A Commit On The Branch](../Tasks/Accept-A-Commit-On-The-Branch.md).

### Make A Feature And A Branch (B)

Make a Feature for this change, such as `Stop the deploy on an unapproved change`, and a branch named by its id, in the clone of the repository that has the deploying pipeline's file. See Make A Feature And A Branch on [Pipelines](Pipelines.md). Come back here on the branch `<id>`.

### Add The Variables (B)

Open the deploying pipeline's file. Add these lines to its `variables`. A definition has one `variables` key, so merge them into the one it has.

On a Windows agent:

```yaml
variables:
  CM_WORKSPACE: $(Build.SourcesDirectory)
  CM_ENV: $(Agent.TempDirectory)\cm-env
```

On a Linux agent:

```yaml
variables:
  CM_WORKSPACE: $(Build.SourcesDirectory)
  CM_ENV: $(Agent.TempDirectory)/cm-env
```

### Add The Gate Steps (B)

Add these steps before the deploy step. A definition has one `steps` key, so merge them into the one it has. Replace `<wheel-folder>` with the path of cm-kit's wheel folder on the agent.

On a Windows agent:

```yaml
steps:
  - checkout: self
    clean: true

  - script: |
      py -m venv $(CM_ENV)
      $(CM_ENV)\Scripts\pip install --no-index --find-links <wheel-folder> cm-kit
    displayName: Install the kit from the wheel folder

  - script: $(CM_ENV)\Scripts\cm pipeline gate --stop --commit $(Build.SourceVersion)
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

On a Linux agent:

```yaml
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

Where the pipeline has a checkout step of its own, add `clean: true` to that one in place of this one. Where it has gate steps already, from an earlier run of `cm pipeline template`, replace them with these. Where the settings file has a `token_variable` line, type that line's name in place of `CM_TOKEN` in the `env` block.

#### Step Behavior

The checkout step cleans the agent's folder, so the build starts with no store and no evidence of an earlier build.

The gate step fails the build when the gate exits 1, or 2 where it could not judge, so the deploy step is skipped. The gate names the folder of its evidence in the pipeline variable `cmGateEvidence`. The publish step runs where that variable is set, so it keeps the evidence of a build the gate stopped too. A gate that could not judge writes no evidence and sets no variable, and the publish step is skipped.

### Bring The Change In (B)

Commit the file with the message `Add the deployment gate (<id>)`, push the branch, and complete its pull request into the integration branch. See Send The Branch To The Server and Open And Complete The Pull Request on [Pipelines](Pipelines.md).

### Give The Pipeline The Token (B)

Add the `cm-token` secret variable to the deploying pipeline, with the build's token. See Give The Pipeline The Build's Token on [Pipelines](Pipelines.md). Where the pipeline is new, its first build waits for permission to use the agent pool. See Make The Pipeline And Give It The Pool on [Pipelines](Pipelines.md).

### Set The Default Branch (B)

Where the deploying pipeline's default branch on the server is another branch, set it to the integration branch. A build you queue then builds that branch. See Set The Pipeline's Default Branch on [Pipelines](Pipelines.md).

## Check

Queue the deploying pipeline on a commit that a completed pull request brought, where the pull request's change is approved. The step `Stop the build when the change is not approved` passes. Its log has the commit's row with the status `authorized`, then the `Evidence:` line. The deploy step runs.

Queue it on a commit whose change is unapproved, or on a commit pushed without a pull request. The gate step fails with the status `unapproved` or `unauthorized` in its log, and the deploy step is skipped. A later build fails too, with the commit under `Flagged commits beneath it:`, until the change is approved or the commit is accepted.

Both builds have an artifact named `cm-evidence` on their page. It has one file, `gate-<commit>-<time>-<run>.json`, with the verdict.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No commit: pass --commit or set BUILD_SOURCEVERSION` | The command ran outside a build without `--commit` | Add `--commit <sha>` |
| `Commit <sha> is not on <integration-branch> in the store` | The commit is on another branch, or the id is mistyped. The build of a pull request is on no branch, since its commit is a merge the server makes only to try the pull request | Run the gate in builds of the integration branch |
| `Environment variable CM_TOKEN is not set` | The step has no `env` lines that set `CM_TOKEN` | Add them. See Add The Gate Steps. |
| `refused the credential (401)` straight after setup | The pipeline has no `cm-token` variable, so the step sent the variable's name in place of a token | Add the variable. See Give The Pipeline The Token. |
| `Pipeline Artifact Task is not supported in on-premises` | The definition uses `publish:` in place of the build artifact task | Use the `PublishBuildArtifacts@1` task. See Add The Gate Steps. |
| `Give eight characters or more of the commit` | The id is shorter than eight characters | Copy the id from `cm change list` |
| `Commit <sha> matches <count> commits on <integration-branch>` | The characters given begin more than one commit's id | Give more of the id |
| `is not a decisions file for <integration-branch>` | The `cm-decisions.json` in the repository was edited by hand, or was written for another branch | Ask the configuration management lead to write the file again with `cm governance decisions` and bring it to the branch |
| `names no workspace, so an earlier version of the kit wrote it` | An earlier version of the kit wrote the `cm-decisions.json` in the repository | Ask the configuration management lead to write the file again with `cm governance decisions` and bring it to the branch |
| `is a decisions file for workspace <workspace-name>, network <network>; this folder is` another | The `cm-decisions.json` was written in another workspace folder, such as another project's, or on another network | Ask the configuration management lead to write the file in the project's own folder and bring it to the branch |
