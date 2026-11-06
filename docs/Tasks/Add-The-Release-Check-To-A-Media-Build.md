# Add The Release Check To A Media Build

Set up the build that writes a release's media so it stops when the release may not ship. The build starts when a release tag is pushed. Before any step that writes media, the kit judges the release as `cm governance findings` judges it, and stops the build while a finding is open or overdue, or while the release's baseline is not confirmed. The pipeline engineer sets the build up once. The build engineers push each release's tag. The configuration management lead brings the decisions to the build once the release's baseline is confirmed. [Run The Baseline Audit](Run-The-Baseline-Audit.md) settles the findings and confirms the baseline. [Add The Deployment Gate To A Pipeline](Add-The-Deployment-Gate-To-A-Pipeline.md) covers the builds of the integration branch.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder, with the work items, the code, and the tags loaded. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs.
- The pull request pipeline set up, with `settings.toml` at the top of the repository, as [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) gives. The media build reads that copy of the settings file at the tag's commit.
- The decisions file on the integration branch, as [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives. The media build reads it from the branch's latest commit, not from the tag's commit, since the findings are settled and the baseline confirmed after the tag is made.
- `Edit build pipeline` on the pipelines, and the Administrator role on the project's agent pool for Make The Pipeline, which [Server Requirements](../Reference/Server-Requirements.md) lists under Permissions. A personal access token with the scopes Work Items (Read) and Code (Read) for the build, as [Require The Pipeline On Pull Requests](Require-The-Pipeline-On-Pull-Requests.md) gives under Two Tokens.
- The steps that build and write the program's media, from the build engineers. They go after the check.

## Steps

### Try The Check From Your Terminal

Try the check from your own terminal, in your workspace folder, with the token in `CM_TOKEN`. `<tag>` is a release's tag. Keep `cm-decisions.json` out of your workspace folder, as [Add The Deployment Gate To A Pipeline](Add-The-Deployment-Gate-To-A-Pipeline.md) says under Try The Gate From Your Terminal.

PowerShell:

```powershell
cm pipeline release-check --tag <tag>
```

Bash:

```bash
cm pipeline release-check --tag <tag>
```

The kit loads the work items, the code, and the tags. It prints `Release check of`, the tag, and the release it compares with, then the findings, a `Baseline:` line, the verdict, and the path of the evidence file. The verdict reads `The release may ship`, or says why the release may not ship. The command exits 0 when the release may ship, and 1 when it may not.

### Make A Feature And A Branch

Make a Feature for this work and a branch named by its id, as [Make A Feature And A Branch For A Setup Change](Make-A-Feature-And-A-Branch-For-A-Setup-Change.md) gives. Come back here with the terminal in the clone's folder, on the branch `<id>`.

### Write The Pipeline File

Write the media build's pipeline file, `cm-media.yml`, at the top of the clone. Use the form for the operating system of the build agent.

Where the build agent runs Linux, use these.

PowerShell:

```powershell
cm pipeline template --media | Set-Content -Encoding Ascii cm-media.yml
```

Bash:

```bash
cm pipeline template --media > cm-media.yml
```

Where the build agent runs Windows, use these.

PowerShell:

```powershell
cm pipeline template --media --agent windows | Set-Content -Encoding Ascii cm-media.yml
```

Bash:

```bash
cm pipeline template --media --agent windows > cm-media.yml
```

The command prints no line. The file's steps take the decisions file from the integration branch, install the kit, run the release check, and keep its evidence with the build.

### Replace The Placeholders

Open `cm-media.yml` in a text editor and replace its placeholders.

| Text in the file | Replace it with |
| --- | --- |
| `<release-tag-pattern>` | The form of the release tags that start a media build, with `*` for the parts that change, such as `Release-*` for every release, or `Release-*-FR-*` for final releases alone. `cm release list` lists the tags the repository has |
| `<agent-pool>` | The name of the agent pool, as Agent pools under Project settings shows it |
| `<integration-branch>` | The integration branch's name, as the settings file's `code` section gives it |
| `<wheel-folder>` | The path of the wheel folder on the agent |
| The line that starts `# <media-steps>` | The steps that build and write the media. Keep them after the release check step and before the publish step |
| `CM_TOKEN`, in the `env` block | Leave it, unless the repository's `settings.toml`, at the top of the clone, has a `token_variable` line. Then type that line's name in its place |

Save the file.

### Bring The File In By A Pull Request

Bring `cm-media.yml` in by a pull request, as [Require The Pipeline On Pull Requests](Require-The-Pipeline-On-Pull-Requests.md) gives under Send The Branch To The Server and Open The Pull Request, with `cm-media.yml` as `<media-pipeline-file>`. Write the commit message as `Add the media build pipeline (<id>)`, with the Feature's id.

### Make The Pipeline

Make the pipeline and give it the agent pool, once the pull request is completed. Run the command in your workspace folder. `<integration-branch>` is the branch the file is now on, and `<pipeline-name>` is the name the team gives the media build, in quotation marks, such as `"Rehearsal media build"`. Run it first without `--write` to see the rows, then with it.

PowerShell:

```powershell
cm pipeline create --branch <integration-branch> --file cm-media.yml --name <pipeline-name> --write
```

Bash:

```bash
cm pipeline create --branch <integration-branch> --file cm-media.yml --name <pipeline-name> --write
```

Each row reads `added`, or `present` where the server had it already, as [Require The Pipeline On Pull Requests](Require-The-Pipeline-On-Pull-Requests.md) explains under Make The Pipeline. Where the media build is set up again, such as for another agent pool, the pipeline and its trigger read `present` and the new pool reads `added`. With the pool given, a build the tag starts runs without waiting for a person to permit it. Where the pool row reads `absent` after the write, your account lacks the pool's Administrator role. Ask the person who has it to run the same command.

### Give The Pipeline The Token

Give the pipeline the build's token, as [Require The Pipeline On Pull Requests](Require-The-Pipeline-On-Pull-Requests.md) gives under Give The Pipeline The Build Token. Where the pipeline has the variable already, keep it, unless the build's token has changed.

### Let The Media Build Pass

For each release, the build engineers push the tag, as [Tag A Release](Tag-A-Release.md) gives, and the server starts the media build. The first build of a release stops at the release check while the release's baseline is not confirmed.

Settle the release's findings and confirm its baseline, as [Run The Baseline Audit](Run-The-Baseline-Audit.md) gives. Then bring the decisions to the builds, as [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives. The decisions file then has the release's findings and its confirmation.

Queue the media build again on the tag. On the server, open Pipelines, select the media build, then Run pipeline. Under Branch/tag, select the Tags tab and the release's tag, then Run. The build reads the decisions file from the integration branch and runs the release check again.

## Check

Open the media build the tag started. The step named `Stop the build when the release may not ship` passes where the release may ship, and its log ends with `The release may ship` and the `Evidence:` line. The media steps run after it.

Where a finding is open or overdue, or the baseline is not confirmed, the step fails with the verdict in its log, and the media steps are skipped. Settle the release as Let The Media Build Pass gives, bring the decisions to the builds, and queue the media build again on the tag. To queue it, open Pipelines, select the media build, then Run pipeline. Under Branch/tag, select the Tags tab and the release's tag, then Run.

The run has an artifact named `cm-evidence`, with the file `release-check-<tag>-<time>-<run>.json`. Select the run's published artifacts link, or Artifacts under the three dots at its top right, to see it. The Summary's count of artifacts can read 0 while the build is open.

The check exits 0 when the release may ship, 1 when it may not, and 2 when it cannot judge, with the message in the Failures table.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `The build has no tag: pass --tag, or run the check in a build that a tag starts` | The build was started from a branch, or the check ran outside a build with no `--tag` | Queue the build on the tag, or give `--tag <tag>` |
| `Tag <tag> is not in the store; run cm record load tags` | The tag load did not return the tag | Check the tag on the server, under Repos, then Tags |
| `fatal: path 'cm-decisions.json' does not exist`, in the build step `Take the decisions file from the integration branch` | The integration branch has no decisions file | Bring the decisions to the builds, as the prerequisites give |
| `The baseline is not confirmed; the release may not ship`, or `is withdrawn` | The baseline was not confirmed, or the decisions file was written before the confirmation | Confirm the baseline and bring the decisions to the builds again |
| `cm-decisions.json is not a decisions file for <integration-branch>` | The file is not one the kit wrote | Write it again with `cm governance decisions` |
