# Pipeline Changes

Change a pipeline after its settings, its pool, or its token change, and queue a build again once a cause is put right. Each pipeline reads its file and the settings file's copy from the repository, so a change to them comes in by a pull request, as a setup change. The pipeline engineer does this, with the configuration management lead for the settings file.

## Steps

### Change The Settings File's Copy (A/B)

A line that differs between the lead's settings file and the repository's copy gives the builds and the lead different results for one commit. After the lead's file changes, make a Feature and a branch named by its id, as [Pipelines](Pipelines.md) gives under Make A Feature And A Branch, copy the file to the top of the clone, and delete the lines that are paths on the lead's computer, as Pipelines gives under Copy The Settings File To The Clone.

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

The diff shows the lines that changed. Once the path lines are out of it, commit the file, push the branch, and bring it in by a pull request, as Pipelines gives under Send The Branch To The Server and Open And Complete The Pull Request, with `settings.toml` alone.

### Give A Pipeline Another Pool (A/B)

Where the agent moved to another pool, change the pool's name on the pipeline file's `pool` line, or the `agentPool` variable of the ATC pipeline, by a pull request as above. Once it completes, give the pipeline its right to use the new pool. `<pull-requests-pipeline-file>` is the pipeline's file, such as `cm-pipeline.yml`.

PowerShell:

```powershell
cd <workspace-folder>
cm pipeline create --branch <integration-branch> --file <pull-requests-pipeline-file> --write
```

Bash:

```bash
cd <workspace-folder>
cm pipeline create --branch <integration-branch> --file <pull-requests-pipeline-file> --write
```

The pipeline and its trigger read `present`, and the new pool reads `added`. A further repository's pipeline takes `--repository <further-repository>` after `create`, and the media build `--name <pipeline-name>`.

### Replace The Build's Token (A/B)

Where the build's token changed, replace the value of each pipeline's `cm-token` variable, as [Token Renewal](Token-Renewal.md) gives under Set It In Each Place.

### Queue A Build Again (A/B)

The server's Build policy reads a pull request's last build, so queue it again once the cause of a failure is put right, such as a link made by hand, a token replaced, or a wheel copied. Open the pull request, and select Queue beside its build on the Overview page. A build started by hand from the Pipelines page is no pull request's build, and its gate judges the pull request's trial merge, which is not on the integration branch.

## Check

The pull request's build passes, `cm pipeline policies` reads each row `present` and exits 0, and a build in the new pool runs without waiting for a permission.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No settings file`, in a build | The copy is missing from the top of the repository | Bring it in by a pull request |
| The pool row reads `absent` with `the project has no agent pool` | The project lacks the new pool | Add it under Project settings, then Agent pools, then Add pool, choosing the existing pool |
| `This pipeline needs permission to access a resource before this run can continue` | The pipeline is not yet allowed the new pool | Run the create with `--write`, which gives the pool |
| A build started by hand fails at the gate with `is not on <integration-branch> in the store` | The build is no pull request's build | Queue it from the pull request's page |
