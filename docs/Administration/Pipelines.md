# Pipelines

Make the pipelines each domain runs. A pipeline is a set of steps the server runs on a build agent, from a pipeline file in a repository. On Bravo, where the development is, the pull request build links each pull request to its Feature and, in a build of the integration branch, runs the gate, which stops a build whose commit has no approved change. The media build of a release tag runs the release check, which stops it while the release may not ship, and writes the bill of materials. On Alpha, which has no development, the pipelines are the loads and the reports. The pipeline engineer does this, with the configuration management lead, after [CM Database](CM-Database.md), on the pool [Build Agent](Build-Agent.md) set up.

Each pipeline comes in as a setup change: a Feature the product owner approves, a branch named by its id, and a pull request another account approves.

## Two Tokens

| Token | Whose | What it is for | Where it goes |
| --- | --- | --- | --- |
| Your own | Your account | The kit's commands you run on this page. Scopes Work Items (Read), Code (Read and write), and Build (Read and execute) | The token variable of your terminal, as [Tokens](Tokens.md) gives |
| The build's | An account the team keeps for builds, not a person's own | The kit's steps in each build, which write the link from a pull request to its Feature. Scopes Work Items (Read and write) and Code (Read) | The pipeline's `cm-token` variable on the server |

Keep the build's account off the settings file's `approvers` line. Where the team keeps no account for builds, use your own token for both and replace it when the team makes one. Note the day the build's token expires, since each build fails from that day until the variable has a new token.

## Prerequisites

- A terminal opened as [Workspaces](Workspaces.md) gives, with your own token set.
- The settings file's `policies` section, from [Server Project](Server-Project.md), whose `build` line names the pull request pipeline.
- The code repository's clone, `<clone-folder>`, which is `<projects-folder>\<repository>` from [Computer](Computer.md).
- `Edit build pipeline` and `Queue builds` on the pipelines, `Edit policies` on the repository, and the Administrator role on the agent pool.
- A second person who can approve your pull requests, since the server counts no author's vote on their own.

## Steps

### Make A Feature And A Branch (B)

Make the Feature for the setup change. In a browser, open the project, select Boards, then Work items, then New Work Item, then Feature. Type the title, such as `Run the kit in the pull request build`, and in Description what the change adds, such as `Adds cm-pipeline.yml and settings.toml at the top of <repository>, so the kit checks each pull request.` Select Save. The number beside the title is the Feature's id, `<id>`. Send the product owner the id and ask them to approve it, which they do by setting its State to the approved state and saving. Until then the kit reads the change as `unapproved`, and you can go on.

Make a branch named by the id from the integration branch.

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

Git prints `Switched to a new branch '<id>'` and `branch '<id>' set up to track 'origin/<integration-branch>'`.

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

The command prints no line.

### Replace The Placeholders (B)

Open `cm-pipeline.yml` in a text editor and replace its placeholders, then save it. The file's first line is `trigger: none`, so it runs for a pull request and when a person starts it.

| Text in the file | Replace it with |
| --- | --- |
| `<agent-pool>` | The agent pool's name |
| `<wheel-folder>` | The path of cm-kit's wheel folder on the agent |
| `CM_TOKEN`, in each `env` block | Leave it, unless the settings file has a `token_variable` line. Then type that line's name |

### Copy The Settings File To The Clone (B)

Copy your settings file to the top of the clone, beside the pipeline file. A build reads this copy. Then open the copy and delete the lines that are paths on your own computer, which the agent cannot reach, and a section's heading where no line is left under it. Keep the two copies the same from then on, except for those lines. Where the repository had a settings file, keep the lines it has that yours lacks, and add them to yours.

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
| `clone` | `code` |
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

In your workspace, read the pipeline the kit would make from the file on your branch, then make it. The pipeline takes the name the `build` line gives, and the right to use the pool the file names.

PowerShell:

```powershell
cd <workspace-folder>
cm pipeline create --branch <id> --file cm-pipeline.yml
cm pipeline create --branch <id> --file cm-pipeline.yml --write
```

Bash:

```bash
cd <workspace-folder>
cm pipeline create --branch <id> --file cm-pipeline.yml
cm pipeline create --branch <id> --file cm-pipeline.yml --write
```

The first prints a row for the pipeline, a row named `Trigger from the file`, and a row for the pool, each `absent`, and exits 1. The second prints each row `added`, and exits 0.

### Give The Pipeline The Build's Token (B)

On the server, open Pipelines, select the pipeline, and select Edit. Select Variables, then New variable. Type `cm-token` as the name, paste the build's token as the value, select Keep this value secret, then OK. Select Save, then Save again. The kit sends no token to the server, so you set it on the web page.

### Require The Pipeline On The Branch (B)

Have the server run the pipeline on each pull request into the integration branch.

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

Put the definition of done in each new pull request. The server reads the templates from the repository's default branch, `<default-branch>`, the one the Branches page marks as default. Make a Feature for the templates as under Make A Feature And A Branch, and a branch named by its id from the default branch, so its pull request's build links it.

PowerShell:

```powershell
git -C <clone-folder> fetch origin
git -C <clone-folder> switch -c <id> origin/<default-branch>
```

Bash:

```bash
git -C <clone-folder> fetch origin
git -C <clone-folder> switch -c <id> origin/<default-branch>
```

Save this text in the clone as `.azuredevops/pull_request_template.md`, the definition of done for a pull request into a feature branch. Where the repository has the file already, keep its work item type names in the first item, and bring the other items into line.

```markdown
## Change

<!-- What the change does, in a sentence or two. -->

## Definition of Done

- [ ] Feature, Story, or Bug linked under Work items (the pull request build links the Feature from the branch)
- [ ] Trace comments around each member added or altered
- [ ] ATC artifacts in place: unit test cases, manual verifications, design elements
- [ ] Pre-commit hook run on each commit
- [ ] Feature branch merged into this branch just before the pull request completes
```

Save this text as `.azuredevops/pull_request_template/branches/<integration-branch>.md`, the definition of done for a pull request into the integration branch, with the integration branch's name in place of `<integration-branch>` in its last item. The first item is the unit test evidence the audit looks for, and has the words `unit test` in it. The other values in angle brackets stay, for the developer to fill.

```markdown
## Change

<!-- What the change delivers, in a sentence or two. -->

## Definition of Done

- [ ] Unit test evidence: plan <file>, run by <person> on <YYYY-MM-DD>, <outcome>
- [ ] Feature, Story, or Bug linked under Work items (the pull request build links the Feature from the branch)
- [ ] Trace comments and artifacts in place
- [ ] Every pull request into the feature branch completed
- [ ] <integration-branch> merged into this branch just before the pull request completes
```

Commit the templates and push the branch.

PowerShell:

```powershell
git -C <clone-folder> add .azuredevops
git -C <clone-folder> commit -m "Add the pull request templates"
git -C <clone-folder> push -u origin <id>
```

Bash:

```bash
git -C <clone-folder> add .azuredevops
git -C <clone-folder> commit -m "Add the pull request templates"
git -C <clone-folder> push -u origin <id>
```

Git prints the branch it pushed. Open a pull request from `<id>` into `<default-branch>` and complete it once it is approved. The templates apply from that completion on.

### Bring The Decisions To The Builds (B)

A build has a store of its own, so it reads the governance decisions, such as the control day, only from `cm-decisions.json` at the top of the repository. Bring the file to the integration branch before the gate and the media build depend on it. The control day is recorded first, as [Scheduled Checks](Scheduled-Checks.md) gives under Record The Control Day First. The configuration management lead does this again after each decision, as [Bring The Decisions To The Builds](../Tasks/Bring-The-Decisions-To-The-Builds.md) gives.

Make a Feature for the kit's own files, such as `Keep the kit's own files in <repository>`, as under Make A Feature And A Branch. The product owner approves it once, and each later decisions file uses it again. Make its branch from the integration branch as the server has it now.

PowerShell:

```powershell
cd <clone-folder>
git fetch origin
git switch -C <work-item> origin/<integration-branch>
cd <workspace-folder>
cm governance decisions
Copy-Item output\decisions\decisions.json <clone-folder>\cm-decisions.json
```

Bash:

```bash
cd <clone-folder>
git fetch origin
git switch -C <work-item> origin/<integration-branch>
cd <workspace-folder>
cm governance decisions
cp output/decisions/decisions.json <clone-folder>/cm-decisions.json
```

`<work-item>` is that Feature's id. Git prints `Switched to a new branch`. The kit writes `output/decisions/decisions.json`, prints its path, and a line that says a build reads it as `cm-decisions.json`. Commit and push it.

PowerShell:

```powershell
cd <clone-folder>
git add cm-decisions.json
git commit -m "Bring the governance decisions to the builds"
git push -u origin <work-item>
```

Bash:

```bash
cd <clone-folder>
git add cm-decisions.json
git commit -m "Bring the governance decisions to the builds"
git push -u origin <work-item>
```

Open the pull request into the integration branch. The server lists `<decision-group>` as a required reviewer, and a member of that group votes, beside the team lead and a project lead. Complete it with a squash merge, and clear Complete associated work items after merging, so the Feature stays approved for the next decisions file.

### Try The Gate From Your Terminal (B)

Before a pipeline stops on the gate, run it on a commit of the integration branch that a completed pull request brought. `<sha>` is the commit's id, eight characters of it or more. Keep `cm-decisions.json` out of your workspace folder: the gate copies a decisions file's entries into the folder's store in place of the ones there.

PowerShell:

```powershell
cm pipeline gate --commit <sha>
```

Bash:

```bash
cm pipeline gate --commit <sha>
```

The gate loads the work items and the branch, prints the commit's row with its status and the path of the evidence file, and exits 0 when the commit and each commit beneath it pass. Where a commit beneath it is flagged, it prints `Flagged commits beneath it:` and those rows, and exits 1. Settle those before you add the gate to a pipeline that deploys, as [Accept A Commit On The Branch](../Tasks/Accept-A-Commit-On-The-Branch.md) gives.

### Add The Deployment Gate (B)

The pull request build runs the gate in a build of the integration branch without `--stop`, so inside an approved report period it reports a flagged commit and the build goes on. A pipeline that deploys stops on a flagged commit in any period. Add these lines to the pipeline that deploys from the integration branch, by a setup change as above: the lines under `variables` to its `variables`, and the lines under `steps` before its deploy step. Merge them into the keys it has, since a definition has one of each. Replace `<wheel-folder>` with the wheel folder on the agent. Where the pipeline has a checkout step of its own, add `clean: true` to it in place of this one.

```yaml
variables:
  CM_WORKSPACE: $(Build.SourcesDirectory)
  CM_ENV: $(Agent.TempDirectory)\cm-env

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

Add the `cm-token` secret variable to that pipeline, as under Give The Pipeline The Build's Token. The gate step fails the build when the gate exits 1, or 2 where it could not judge, so the deploy step is skipped. The publish step keeps the evidence of a build the gate stopped too.

### Add The Media Build (B)

The media build starts when a release tag is pushed, runs the release check before the build engineers' media steps, and keeps the check's evidence. The check judges the release as `cm governance findings` does, and stops the build while a finding is open or overdue, or the release's baseline is not confirmed. It reads the decisions file from the integration branch's latest commit, since the findings are settled after the tag is made.

Make a Feature and a branch for it, as under Make A Feature And A Branch, and write the file at the top of the clone.

PowerShell:

```powershell
cm pipeline template --media --agent windows | Set-Content -Encoding Ascii cm-media.yml
```

Bash:

```bash
cm pipeline template --media --agent windows > cm-media.yml
```

Open `cm-media.yml` and replace its placeholders, then save it.

| Text in the file | Replace it with |
| --- | --- |
| `<release-tag-pattern>` | The form of the release tags that start a media build, with `*` for the parts that change, such as `Release-*`. `cm release list` lists the repository's tags |
| `<agent-pool>` | The agent pool's name |
| `<integration-branch>` | The integration branch's name |
| `<wheel-folder>` | The path of cm-kit's wheel folder on the agent |
| The line that starts `# <media-steps>` | The build engineers' steps that build and write the media, after the release check step and before the publish step |

Commit it with the message `Add the media build pipeline (<id>)`, push, and bring it in by a pull request, as under Send The Branch To The Server and Open And Complete The Pull Request. Once the pull request completes, make the pipeline from the integration branch. `<pipeline-name>` is the name the team gives it, in quotation marks, such as `"<project> media build"`.

PowerShell:

```powershell
cd <workspace-folder>
cm pipeline create --branch <integration-branch> --file cm-media.yml --name <pipeline-name>
cm pipeline create --branch <integration-branch> --file cm-media.yml --name <pipeline-name> --write
```

Bash:

```bash
cd <workspace-folder>
cm pipeline create --branch <integration-branch> --file cm-media.yml --name <pipeline-name>
cm pipeline create --branch <integration-branch> --file cm-media.yml --name <pipeline-name> --write
```

Each row reads `added`, or `present` where the server had it already. Where the pool row reads `absent` after the write, your account lacks the pool's Administrator role, and the person who has it runs the same command. Give the pipeline the `cm-token` variable, as under Give The Pipeline The Build's Token.

### Add The Bill Of Materials To The Media Build (B)

The media build writes the release's software bill of materials with the SBOM Tool extension, whose publisher is `rhyskoedijk`. Bravo's server cannot reach the Marketplace, so a collection administrator uploads the extension's `.vsix` file, from `<arrival-folder>\sbom`. On the server, open Collection settings, then Extensions, then Browse local extensions, then Manage extensions, then Upload extension, choose the file, and install it in the collection. The agent needs version 3.232.1 or later, and `sbom-tool` in its tools folder, as [Build Agent](Build-Agent.md) gives.

In a setup change as above, open `cm-media.yml` and put these steps after the media steps and before the step `Keep the release check's evidence with the build`. They take the place of a publish step for the media where the file has one. `<product-name>` is the product the release is a version of, and `<supplier>` the organization that supplies it. The first step makes the folder the task writes in, since the task stops where the folder is absent.

```yaml
  - powershell: New-Item -ItemType Directory -Force "$(Agent.TempDirectory)/sbom"
    displayName: Make the folder for the software bill of materials

  - task: sbom-tool@1
    displayName: Write the software bill of materials
    inputs:
      command: generate
      buildSourcePath: $(Build.SourcesDirectory)
      buildArtifactPath: $(Build.ArtifactStagingDirectory)
      manifestOutputPath: $(Agent.TempDirectory)/sbom
      enablePackageMetadataParsing: true
      packageName: <product-name>
      packageVersion: $(Build.SourceBranchName)
      packageSupplier: <supplier>

  - task: PublishBuildArtifacts@1
    displayName: Keep the media
    inputs:
      PathtoPublish: $(Build.ArtifactStagingDirectory)
      ArtifactName: media

  - task: PublishBuildArtifacts@1
    displayName: Keep the software bill of materials
    inputs:
      PathtoPublish: $(Agent.TempDirectory)/sbom
      ArtifactName: sbom
```

Leave out the task's inputs `fetchLicenseInformation` and `fetchSecurityAdvisories`, which reach services on the internet. The task writes `_manifest/spdx_2.2/manifest.spdx.json` under the `sbom` folder, outside the media's folder. Bring the file in by a pull request. A build of a tag runs `cm-media.yml` as the tagged commit has it, so the task reaches the next tag made after that pull request completes.

### Add A Further Repository's Build (B)

Where the settings file names a further repository, such as a second product's code, give it its own pull request build. Name it in your settings file, with its integration branch and the name of its pipeline, which differs from the `build` line's.

```toml
[code.repositories]
"<further-repository>" = "<further-branch>"

[policies.builds]
"<further-repository>" = "<further-pipeline>"
```

Add `code.repositories` below the `code` section's lines, and `policies.builds` below the `policies` section's lines and its `policies.required_reviewers` sections. Then, in the further repository's clone, `<further-clone-folder>`, do the steps from Make A Feature And A Branch to Open And Complete The Pull Request, with `<further-branch>` in place of the integration branch, and `--repository <further-repository>` added to each `cm pipeline create` command after `create`. For a repository that runs ATC, write its pipeline from [ATC](ATC.md), with its `atcVenv` variable a folder named by the repository. Bring the settings file's new lines to the code repository's copy by a setup change of its own, so the copies stay the same. Where `cm governance control --repository <further-repository>` names a control day, bring the further repository its own decisions file, with `cm governance decisions --repository <further-repository>`, which writes it under `output/decisions/<further-repository>`.

### Make The Load Pipeline (A)

Make the pipeline that runs the loads in order: the work items, then the code, the tags, and the files, then `cm pipeline collect`. No kit has this pipeline's file yet. Until it has, the loads run on a schedule, as [Scheduled Checks](Scheduled-Checks.md) gives.

### Make The Report Pipelines (A)

Make a pipeline for each report, with its values, such as a release tag or an iteration path, as parameters, so the CM team and the operations team start a report from its Run button. No kit has these pipelines' files yet.

## Check

On the pull request build, the step `Link the pull request to its change` passes, and a build of the integration branch runs the step `Stop the build when the change is not approved`, whose log has the commit's row with `authorized`, then `Decisions:` with the file's name, then the branch's policy in effect. `cm pipeline policies` reads each row `present`, and exits 0.

On the media build of a release whose baseline is confirmed, the step `Stop the build when the release may not ship` ends with `The release may ship`, and the run has the artifacts `media`, `sbom`, and `cm-evidence`. The first build of a release stops at the check while its baseline is not confirmed. After the baseline audit, bring the decisions to the builds and queue the media build again on the tag: open Pipelines, the media build, Run pipeline, the Tags tab under Branch/tag, the tag, then Run.

A new pull request into the integration branch opens with `## Change` and the unit test evidence item.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `'py' is not recognized`, in a build | The agent's account has no Python on its path | Install Python for the whole computer and restart the agent's service |
| `Could not find a version that satisfies the requirement cm-kit` | The wheel is missing from the agent's wheel folder, or the agent's account cannot read the folder | Copy the wheel there and check the folder's permissions |
| `No settings file`, in a build | `settings.toml` is missing from the top of the repository | Add it, as Copy The Settings File To The Clone gives |
| `refused the credential (401)`, in a build | The pipeline has no `cm-token` variable, or the build's token expired or lacks a scope | Set the variable with a token that has the scopes under Two Tokens |
| `Branch <name> names no work item` | The pull request's source branch is not named by a change's id | Link the pull request by hand, as [Link A Pull Request By Hand](../Tasks/Link-A-Pull-Request-By-Hand.md) gives, and queue the build again from the pull request's page |
| `Branch <id> of repository <repository> has no <pipeline-file>` | The push did not run, or the file is not at the top of the clone | Push again, and check that `git ls-files <pipeline-file>` prints the name |
| The pool row reads `different` with `the file names no agent pool` | The file still has its placeholder for the pool | Replace it, commit, push, and run the create again |
| The pool row reads `absent` with `the project has no agent pool` | The project lacks the pool | Add it under Project settings, then Agent pools, then Add pool, choosing the existing pool |
| `This pipeline needs permission to access a resource before this run can continue` | The pipeline has no permission for the pool | Run the create with `--write` again, which gives the pool |
| The pull request lists no build | The pull request was opened before the server required the pipeline | Select Abandon on the pull request, then Reactivate |
| A build started by hand fails at the gate with `is not on <integration-branch> in the store` | A build started by hand from the Pipelines page is no pull request's build | Start a pull request's build from the pull request's page, with Queue beside its build |
| A new pull request's description has the commit messages and no definition of done | The templates are not on the default branch yet, or a folder or filename differs | Complete the templates' pull request, and compare the names with the ones on this page |
| `fatal: path 'cm-decisions.json' does not exist`, in the media build's step `Take the decisions file from the integration branch` | The integration branch has no decisions file | Bring the decisions to the builds |
| `The baseline is not confirmed; the release may not ship` | The baseline was not confirmed, or the decisions file was written before the confirmation | Confirm the baseline, and bring the decisions to the builds again |
| `is not a decisions file for <integration-branch>` | The decisions file was edited by hand, or written for another branch | Write it again with `cm governance decisions` and bring it to the branch |
| `ManifestDirPath directory not found`, under the bill of materials task | The folder `manifestOutputPath` names is absent | Add the step that makes the folder before the task |
| `SBOM Tool install was not found, attempting to install now`, then a download that fails | `sbom-tool` is not in the agent's tools folder | Place it, as [Build Agent](Build-Agent.md) gives |
| `Pipeline Artifact Task is not supported in on-premises` | The definition uses `publish:` in place of the build artifact task | Use the `PublishBuildArtifacts@1` task |
