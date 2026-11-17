# Pipeline Changes

Change a pipeline after its settings, its pool, or its token change, and queue a build again once a cause is put right. Each pipeline reads its file from the repository and the app's settings from the settings repository at a tag, so a change to either comes in by a pull request, as a setup change. The pipeline engineer does this, with the configuration management lead for the settings file. After this page, the pipeline's next build runs with the change and passes.

## Settings Copy

A change to the app's settings reaches a repository's builds once its pipeline file names a tag of the settings repository that has the change. So one change cannot break each build at once. The configuration management lead brings the change to the settings repository by a pull request the configuration management group approves, and tags it. The pipeline engineer then moves each repository's `ref:` line to the tag. See Tag and Tag Move under Settings Tag on [Upgrades](Upgrades.md). The next build's evidence file names the tag under `settings`.

A repository not yet moved to the settings repository keeps a copy of the settings file at its top. Bring the changed lines to the copy by a pull request, without the paths of the lead's computer. See Compliance Stage on [Pipelines](../Configuration/Pipelines.md).

## Another Pool

Where the agent moved to another pool, change the pool's name on the pipeline file's `pool` line, or the `agentPool` variable of the ATC pipeline, by a pull request, as a setup change. See Feature Branch on [Pipelines](../Configuration/Pipelines.md). Once it completes, give the pipeline its right to use the new pool. `<pipeline-file>` is the pipeline's file, such as `cm-pipeline.yml`.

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

## Build Token

Where the build's token changed, replace the value of each pipeline's `cm-token` variable. See New Token on [Token Renewal](Token-Renewal.md).

## Build Queued Again

The server's Build policy reads a pull request's last build, so queue it again once the cause of a failure is put right, such as a link made by hand, a token replaced, or a wheel copied. Open the pull request, and select Re-queue beside its build on the Overview page. The new build's reason is `pullRequest`, and the pull request's checks wait for it. A build started by hand from the Pipelines page is no pull request's build, and its gate judges the pull request's trial merge, which is not on the integration branch.

## Examples

The deploying pipeline of the `Proto` project names its pool on its `pool` line. Pull request 1529 changed the line to `Windows 2`. After it was completed, the create in the `Proto` workspace read the new pool `added`, and exited 0.

```text
Part                   Result   Detail
Pipeline Proto         present
Trigger from the file  present
Agent pool Windows 2   added
```

The next build, 2170, ran on the agent in `Windows 2` without waiting for a permission, and passed. Pull request 1532 put the `pool` line back to `Windows`.

The `Proto` project's settings file had six sections the repository's copy lacked, among them `release.types` and `release`, which the media build's release check reads. Feature 3858 and its branch copied the lead's file to the top of the `Proto` clone. `git diff settings.toml` showed the CRLF warning, then the new sections and each `clone` line, the `evidence_store` line, and the `manual` section. Those lines were deleted, and the diff then showed the six sections, with the copy's `evidence_store` line and `manual` section gone. Pull request 1530 brought the file in, with `settings.toml` alone.

Pull request 1525 came from a branch named `deploy-note`, which names no work item. Its build stopped at the link step with `Branch deploy-note names no work item`. The Feature was linked by hand under Work items on the pull request's page, and Re-queue beside the build started build 2132, with the reason `pullRequest`. Its link step showed `Pull request 1525 is linked to 3853 by hand; its change is 3853`, and it passed.

![The Overview page of a pull request after Re-queue, with the build queued and the Feature under Work items](../../src/setup/examples/screenshots/pull-request-build-queued-again.png)

The build's token changed on each pipeline. See the Examples of [Token Renewal](Token-Renewal.md).

`cm pipeline create --branch Data-Viewer-Dev --repository Data-Viewer` read the pipeline, its trigger, and the pool `Windows` `present`, and exited 0.

## Check

The pull request's build passes, `cm pipeline policies` reads each row `present` and exits 0, and a build in the new pool runs without waiting for a permission.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| A build waits with `This pipeline needs permission to access a resource` | The pipeline is not allowed the new pool | Give the pool. See Another Pool. |
| `No settings file`, in a build | The copy is missing from the top of the repository | Bring it in by a pull request |
| The pool row reads `absent` with `the project has no agent pool` | The project lacks the new pool | Add it under Project settings, then Agent pools, then Add pool, choosing the existing pool |
| `This pipeline needs permission to access a resource before this run can continue` | The pipeline is not yet allowed the new pool | Run the create with `--write`, which gives the pool |
| A build started by hand fails at the gate with `is not on <integration-branch> in the store` | The build is no pull request's build | Select Re-queue beside the build on the pull request's page |
