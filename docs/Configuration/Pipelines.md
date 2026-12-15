# Pipelines

Make the pipelines each domain runs. A pipeline is a set of steps the server runs on a build agent, from a pipeline file in a repository. On Bravo, where the development is, the pull request build links each pull request to its Feature and, in a build of the integration branch, runs the gate, which stops a build whose commit lacks an approved change. The media build of a release tag runs the release check, which stops it while the release may not ship, and writes the bill of materials. Each of those builds has a section on this page. On Alpha, the pipelines are the loads and the reports, since the development is on Bravo. The pipeline engineer does this, with the configuration management lead, after [CM Tables](CM-Tables.md), on the pool [Build Agent](Build-Agent.md) set up.

Each pipeline comes in as a setup change: a Feature the product owner approves, a branch named by its id, and a pull request another account approves.

Do the sections in this order, on Bravo.

1. Feature Branch, Pipeline File, and Pull Request Pipeline. Do the three once for each repository. With a single settings file, Settings Copy is a part of Pipeline File.
2. Pull Request Templates.
3. Decisions File.
4. Deployment Gate, for each pipeline that deploys.
5. Media Build, for each repository whose releases are built into media.
6. First Release, when the first release's tag is pushed.

Load Pipeline and Report Pipelines are Alpha's. Their pipeline files are still to come in a kit.

## Before You Begin

Each section of this page needs these. A section that needs more says so at its start.

- A terminal set up for the kits, with your own token set. See [Workspaces](../Installation/Workspaces.md).
- The repository's clone, `<clone-folder>`, which is `<projects-folder>\<repository>` from [Computer](../Installation/Computer.md).
- The settings file's `policies` section, and each repository's `build` line, which names its pull request pipeline. See [Server Project](Server-Project.md).
- The permissions `Edit build pipeline` and `Queue builds` on the pipelines, `Edit policies`, `Contribute`, `Create branch`, and `Contribute to pull requests` on the repository, and the Administrator role on the agent pool. [Server Requirements](../Reference/Server-Requirements.md) lists them under Permissions.
- A second person who can approve your pull requests, since the server counts the votes of people other than the pull request's author.
- A product owner who approves each Feature from an account other than the one that made it.

## Each Repository

Do the Bravo sections from Feature Branch to Pull Request Pipeline once for each repository the settings file lists, in that repository's clone. Each repository gets its own pipeline file, its own pipeline, and its own policies on its integration branch.

On this page `<repository>`, `<clone-folder>`, `<integration-branch>`, and `<pipeline>` are the values of the repository you are setting up. The filled manual has the default repository's values in place. For another repository, put its values in place of the default's. See [Filled Manuals](../Installation/Filled-Manuals.md).

## Two Tokens

| Token | Whose | What it is for | Where it goes |
| --- | --- | --- | --- |
| Your own | Your account | The kit's commands you run on this page. Scopes Work Items (Read), Code (Read and write), and Build (Read and execute) | The token variable of your terminal. See [Tokens](../Installation/Tokens.md). |
| The build's | An account the team keeps for builds, not a person's own | The kit's steps in each build, which write the link from a pull request to its Feature. Scopes Work Items (Read and write) and Code (Read) | The pipeline's `cm-token` variable on the server |

Keep the build's account off the settings file's `approvers` line. Use your own token for both until the team has an account for builds, and replace it when the team makes one. Note the day the build's token expires, since each build fails from that day until the variable has another token.

## Feature Branch

Do this on Bravo.

A Feature is a work item, a record on the server's Boards page that describes one change the team plans to make. The kit counts a commit into a repository as approved only where it traces to a Feature the product owner approved. A setup change, such as a pipeline file, is a change to the repository too, so it needs a Feature of its own. A branch keeps your change apart from the team's work until a pull request brings it in, and naming the branch by the Feature's id tells the pipeline which Feature the change is for.

Make the Feature in a browser.

Open the project on the server, `<collection>/<project>`. In the left bar, select Boards, then Work items. Select New Work Item at the top of the list, then Feature. A blank Feature opens with the State `New`. In the Title box, type what the change is, such as `Run the kit in the pull request build`. In the Description box, type what the change adds, such as `Adds cm-pipeline.yml and cm-repository.toml at the top of <repository>, so the kit checks each pull request.`, with your repository's name. Leave `cm-repository.toml` out where the repository has one already. The product owner reads this description to decide. Leave Area and Iteration as the project's. Select Save at the top right. The page shows the Feature's number beside its title.

That number is the Feature's id, written `<id>` on this page. Send the product owner the id and ask them to approve it. You can go on before the approval. Until then the kit reads the change as `unapproved`.

### Feature Approval

The product owner approves the Feature, from an account other than the one that made it. The account needs to be in the project's Contributors group to open the Feature, and in the product owners' group to move it into the approved state. See Groups on [Server Project](Server-Project.md).

Open Boards, then Work items. Type the id in the Filter by keyword box above the list, and select the Feature's title in the row left. Read the Description. In the State box at the top left, choose the approved state, such as `Approved`. Select Save. The History tab, the clock beside Details, shows `changed state from New to Approved` with the product owner's name.

![A Feature's History tab, with the State Graph from New to Approved and the product owner's change of state above the Feature's creation](../../src/setup/examples/screenshots/feature-history-approved.png)

### Feature's Branch

Make a branch named by the Feature's id from the integration branch, in the clone's folder, by Branch under Configuration Change on [Workspaces](../Installation/Workspaces.md). `<repository-clone>` is `<clone-folder>`, `<target-branch>` is `<integration-branch>`, and `<work-item-id>` is the Feature's id. Git shows `Switched to a new branch` and the id, and `git branch --show-current` then shows it.

## Pipeline File

### Repository's Own Files

Do this on Bravo, in the clone.

Where the repository has a pipeline file or the kit's files at its top already, read them before you write yours, so the lines another team added stay. The command lists the top's files, then shows the repository's own settings, `cm-repository.toml`.

PowerShell:

```powershell
cd <clone-folder>
git ls-tree --name-only origin/<integration-branch>
git show origin/<integration-branch>:cm-repository.toml
```

Git Bash:

```bash
cd <clone-folder>
git ls-tree --name-only origin/<integration-branch>
git show origin/<integration-branch>:cm-repository.toml
```

The first lists the files and folders at the top of the branch. The second shows the repository's own settings, or `fatal: path 'cm-repository.toml' does not exist` on a branch that lacks the file. Write it then. See Repository File on [Repositories](Repositories.md).

Where the first list has `settings.toml`, the repository has a copy of the settings file from the one-file layout. A build still reads that copy. Bring its lines into the right files, and take the copy out in the same commit as the pipeline file. See Settings Split on [Workspaces](../Installation/Workspaces.md).

Leave a `cm-decisions.json` at the top as it is. It has the branch's governance decisions, and the build reads it from the integration branch. See Decisions File on [Governance](../User-Guide/cm-kit/Governance.md).

### File

Write the pull request build's file, `cm-pipeline.yml`, at the top of the clone. The command names the workspace folder, so the kit reads your settings while the terminal stays in the clone. The file is the form for a Windows agent.

PowerShell:

```powershell
cd <clone-folder>
cm --workspace <workspace-folder> pipeline template --agent windows --repository <repository> | Set-Content -Encoding Ascii cm-pipeline.yml
```

Git Bash:

```bash
cd <clone-folder>
cm --workspace <workspace-folder> pipeline template --agent windows --repository <repository> > cm-pipeline.yml
```

The next prompt appears when the command ends. In a workspace that is a clone of the settings repository, the file extends the compliance stage. See Compliance Stage. With the one-file layout, the file has the kit's steps written out, and Placeholders gives the values to type in it.

### Placeholders

With the one-file layout, open `cm-pipeline.yml` in a text editor and replace its placeholders, then save it. The file's first lines name the integration branch under `trigger`. So the server builds the branch after each completed pull request, with the reason `individualCI`, and the build's gate step judges the merge. The file also runs for a pull request, through the branch's build policy.

Where the settings file's branching scheme names release branches or protected branches for the repository, the `trigger` has a `branches` section, and its `include` list names the integration branch and then each of those items, as the settings file writes them, such as `main` and `release/*`. A merge into such a branch then starts a build too, and its gate step judges that merge. The server reads the `trigger` from the pipeline file on the branch that changed, so the file has to be on each such branch. A promotion from the integration branch brings it. A release branch made from the integration branch has the file from its first commit, and making it starts a build of it with the reason `individualCI`.

A pull request into a release branch skips the pull request build, since the Build policy is on the integration branch alone. So the link step skips it too, and the `Work item linking` policy of the release branch waits. Link the Feature by hand on the pull request's page, under Work items. After the merge, the build of the release branch runs the gate, and its log has the line `Branch:`, the branch's name, and `release branch`.

| Text in the file | Replace it with |
| --- | --- |
| `<integration-branch>` | The repository's integration branch |
| `<agent-pool>` | The agent pool's name |
| `<wheel-folder>` | The path of cm-kit's wheel folder on the agent |
| `CM_TOKEN`, in each `env` block | Leave it, unless the settings file has a `token_variable` line. Then type that line's name |

### Settings Copy (only when you have a single settings file)

A build cannot read the settings file in your workspace folder. With a single settings file, the pipeline file has the build read `settings.toml` at the top of the repository. So put a copy there.

1. Copy the file from your workspace folder to the top of the clone.

   PowerShell:

   ```powershell
   Copy-Item <workspace-folder>\settings.toml <clone-folder>\settings.toml
   ```

   Git Bash:

   ```bash
   cp <workspace-folder>/settings.toml <clone-folder>/settings.toml
   ```

   The next prompt appears, and the clone has `settings.toml` beside `cm-pipeline.yml`.

2. Commit the copy with the pipeline file. In Pushed Branch, add both.

   PowerShell:

   ```powershell
   git add cm-pipeline.yml settings.toml
   ```

   Git Bash:

   ```bash
   git add cm-pipeline.yml settings.toml
   ```

3. Do steps 1 and 2 in each repository that gets a build. Each repository with a build has its own copy.

When you change your settings later, bring the change to each copy by a pull request. A build reads the copy on the branch it builds, and not your file. See [Pipeline Changes](../Maintenance/Pipeline-Changes.md), which also names the lines a copy keeps as its own.

A build that reads a copy shows this line and goes on. The line is a note, and the build does not fail on it.

```text
Settings: this build reads a full copy of the settings file. Split it by hand: see Settings Split on Workspaces.
```

To have one file that each build reads, move to the split layout. See Layout Choice under Settings Layouts on [Concepts](../User-Guide/cm-kit/Concepts.md).

### Compliance Stage

Where the workspace is a clone of the settings repository, the repository's pipeline file extends the compliance stage, a template the configuration management group keeps in the settings repository. The stage checks out the repository and the settings, and runs ATC with the team's own test steps. Then it links the pull request to its change, runs the gate, and keeps the evidence. A team cannot leave those steps out. File writes it when the workspace has the app's settings file.

The file has `trigger`, a `resources` section that names the settings repository on `refs/heads/<settings-branch>`, and `extends`, with the stage's parameters. `<settings-branch>` is the settings repository's integration branch, the branch the `branch` line of the app's `settings` section names. The kit writes it in. Replace these placeholders.

| Placeholder | Value |
| --- | --- |
| `<atc-wheel-folder>` | The folder of ATC's wheels and the additions' wheel on the agent |

The `changeRequestExport` parameter names the repository's folder of change request exports, such as `requirements/cr-exports`, and the stage then converts the export on each build, in the step `Convert the change request export`. Leave it `''` for a repository whose change requests come in another way, and the step reads `skipped`. A stage written by cm-kit 0.15.1 or earlier lacks the parameter, and the server refuses a pipeline file that sets it, with `Unexpected parameter 'changeRequestExport'`. Write the stage again with cm-kit 0.15.2 or a version after it, and bring it into the settings branch first. See Pin Commit under Settings Branch on [Upgrades](../Maintenance/Upgrades.md).

Put the team's own build and test steps under `steps`, in place of `[]`. They run inside ATC's steps, after ATC adapts the artifacts and before it builds the trace metrics and checks the gates, so the gates read the tests' results. A repository whose file says `runs = false` under `atc` runs its steps alone, outside ATC.

```yaml
    steps:
      - powershell: |
          py -m pytest tests --junitxml=test_results\junit.xml
        displayName: Run the tests
        workingDirectory: $(Build.SourcesDirectory)
```

When a pull request's branch name lacks a change's id, the link step posts the finding on the pull request, with what to fix, so the developer reads it where the work is done. It posts a finding once. A developer who closes the thread closes the comment, and the build still fails until the pull request is linked to its change. The build's result and the branch policy decide the merge, not the comments.

The settings file stays in the settings repository, and the repository's own lines are in `cm-repository.toml`. See Repository File on [Repositories](Repositories.md). A repository that still has a copy builds from it, and the gate's step shows `Settings: this build reads a full copy of the settings file. Split it by hand: see Settings Split on Workspaces.` Repository's Own Files says how to take the copy out.

### Pushed Branch

Commit the files in the clone, on the branch. Leave `cm-repository.toml` out of `git add` where the repository had one already and you did not change it.

PowerShell:

```powershell
git add cm-pipeline.yml cm-repository.toml
git commit -m "Add the pull request pipeline"
git push -u origin <id>
```

Git Bash:

```bash
git add cm-pipeline.yml cm-repository.toml
git commit -m "Add the pull request pipeline"
git push -u origin <id>
```

Git shows the branch it sent, ending with `branch '<id>' set up to track 'origin/<id>'`.

## Pull Request Pipeline

### Pipeline And Pool

Do this on Bravo.

In your workspace, read the pipeline the kit would make from the file on your branch of the repository, then make it. The pipeline takes the name the repository's `build` line gives, and the right to use the pool the file names.

PowerShell:

```powershell
cd <workspace-folder>
cm pipeline create --repository <repository> --branch <id> --file cm-pipeline.yml
cm pipeline create --repository <repository> --branch <id> --file cm-pipeline.yml --write
```

Git Bash:

```bash
cd <workspace-folder>
cm pipeline create --repository <repository> --branch <id> --file cm-pipeline.yml
cm pipeline create --repository <repository> --branch <id> --file cm-pipeline.yml --write
```

The first shows a row for the pipeline, a row named `Trigger from the file`, and a row for the pool, each `absent`, and exits 1. The second shows each row `added`, and exits 0.

### Pipeline In The Browser

Make the pipeline in the browser where `cm pipeline create` cannot reach the server, or for a pipeline file the kit did not write.

Open Pipelines, then Pipelines. Select New pipeline at the top right. Under Where is your code, select Azure Repos Git. Select the repository. Under Configure your pipeline, select Existing Azure Pipelines YAML file. In the box that opens, choose the Branch `<id>` and the Path of the pipeline file. Select Continue. The page shows the file. Select the arrow beside Run, then Save. Select the three dots at the top right, then Rename/move. In Name, type the repository's `build` line. Select Save. A pipeline that runs ATC with its own full definition also needs the variable `atcWheels`. Select Edit, then Variables, then New variable. In Name, type `atcWheels`. In Value, type `<atc-wheel-folder>`. Select OK, then Save. Open Project settings at the bottom left, then Agent pools, then the pool, then Security. Check that the pipeline may use the pool.

The pipeline's page shows its name, with its run list still blank.

### Build Token

On the server, open Pipelines, select the pipeline, and select Edit. Select Variables, then New variable. Type `cm-token` as the name, paste the build's token as the value, select Keep this value secret, then OK. Select Save. The page shows `Changes applied to the pipeline for all runs`. The token reaches the server through this page alone.

Where the pipeline has `cm-token` already, select it in the Variables list, replace its value, and select OK, then Save. Keep this value secret stays selected and cannot be cleared on a secret variable.

### Branch Policy

Have the server run the pipeline on each pull request into the integration branch. The command reads each repository the settings file lists, so a repository you have not set up yet has rows that read `absent`.

PowerShell:

```powershell
cm pipeline policies --write
```

Git Bash:

```bash
cm pipeline policies --write
```

The `Build <pipeline>` row reads `added`. Until the pull request that brings `cm-pipeline.yml` completes, the `Gate step` row reads `absent`, and the command exits 1. The last line is `Evidence:` and the path of the file it wrote.

### Build Policy In The Browser

Add the build policy in the browser where `cm pipeline policies --write` cannot reach the server.

Open Repos, then Branches. On the row of `<integration-branch>`, select the three dots, then Branch policies. Under Build Validation, select the plus sign. In Build pipeline, choose the pipeline. Leave Path filter blank. In Trigger, choose Automatic. In Policy requirement, choose Required. In Build expiration, choose Immediately when `<integration-branch>` is updated. In Display name, type `ATC build` for a pipeline that runs ATC, or the pipeline's name. Select Save.

Run `cm pipeline policies`. The `Build <pipeline>` row reads `present`.

### Pull Request

Open the pull request on the server.

Open Repos, then Pull requests, then New pull request at the top right. In the first branch box, choose `<id>`. In the box after `into`, choose `<integration-branch>`. In the Title box, type the change in a few words, ending with the Feature's id, such as `Run the kit in the pull request build (<id>)`. In the Description box, say what the change adds. In the Work items to link box, type `<id>`, and select the Feature when the list shows it. Leave Reviewers blank. The branch policies add the reviewer groups. Select Create. The page shows the pull request's number, and a Build row under the policies that reads queued, then running.

Once the build ends, its step `Link the pull request to its change` has a line such as `Pull request 412 linked to 377 (Feature)`, and the Feature is under Work items on the pull request's page.

The first build of a pipeline that reads the settings repository waits for the right to read it. The build's page shows that the pipeline needs permission to access a resource. Select View, then Permit, then Permit again, and the build goes on. Each build after it starts at once.

Have a reviewer other than you approve it, then select Complete. In the box that opens, set Merge type to Squash commit, and check Complete associated work items after merging, since the setup change's work ends here. The box keeps the choice made last. Select Complete merge.

Then run the policy check again. Each row reads `present`, the `Gate step` row among them, and the command exits 0.

#### Integration Branch Build

The completed pull request starts a build of the integration branch, and that build runs the gate. The gate judges the merged commit and each commit beneath it on the branch. A commit pushed to the branch before the first pull request reads `unauthorized`. The build then fails at the gate's step, under the line `Flagged commits beneath it:`.

A build has a store of its own, so it does not know your control day. Record the control day, and bring the decisions file to the branch. The next build of the branch then reads those commits as `before control`. See Decisions File, below.

### Default Branch

The kit made the pipeline with your branch as its default, since the file was on that branch alone. Set it to the integration branch, so a build you start by hand builds that branch. Open the pipeline, select Edit, then the three dots at the top right, then Triggers. Select the YAML tab, then Get sources. Select the box under Default branch for manual and scheduled builds, select All branches, type the integration branch's name in the filter, and select it. Select the arrow beside Save & queue, then Save, then Save again. Open the pipeline and select Run pipeline: Branch/tag reads the integration branch. Select Cancel.

## Pull Request Templates

Put the definition of done in each pull request's description, from two template files in the repository. The pipeline engineer does this once for each repository, after the repository has its pull request build. The developer checks each item before asking for review, and the team lead and a project lead read the items before they approve. `cm pipeline audit` reads the checked and open items when it audits a merge. See Unit Test Audit on [Change Control](../User-Guide/cm-kit/Change-Control.md).

Do this on Bravo. The section also needs the name of the integration branch, `<integration-branch>`, from the `code` section of your settings file.

### Template Files

The server fills a pull request's description from a template file in the repository's default branch when you open the pull request. The default branch is the one the repository's Branches page on the server marks as default, `<default-branch>` on this page. It can differ from the integration branch.

A template under `pull_request_template/branches/` and named for a branch applies to pull requests into that branch. The template named `pull_request_template.md` applies to the rest. Here the branch template is for pull requests into the integration branch, and the other is for pull requests into a feature branch.

The server fills the description only for a pull request made in its web portal. A pull request made another way, such as by a script that calls the server, starts with a blank description.

### Feature Branch

Make a Feature for the templates, such as `Add the pull request templates to <repository>`, and ask the product owner to approve it, as Feature Branch at the top of this page does for the pull request build. Make the Feature alone, since this branch starts from another branch. `<id>` is the Feature's id.

Make a branch named by the Feature's id from the default branch, since the server reads the templates from that branch alone. The branch's name lets the pull request build link the pull request to its Feature.

PowerShell:

```powershell
git -C <clone-folder> fetch origin
git -C <clone-folder> switch -c <id> origin/<default-branch>
```

Git Bash:

```bash
git -C <clone-folder> fetch origin
git -C <clone-folder> switch -c <id> origin/<default-branch>
```

Git shows `Switched to a new branch '<id>'`.

### Feature Branch Template

Save this text in the clone as `.azuredevops/pull_request_template.md`, and make the `.azuredevops` folder at the top of the clone. It is the definition of done for a pull request into a feature branch.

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

Where the repository has the file already, open it and compare it with this text. Keep the project's own work item type names in the first item, and bring the other items into line with the text here.

### Integration Branch Template

Save this text as `.azuredevops/pull_request_template/branches/<integration-branch>.md`, and make the two folders under `.azuredevops`. It is the definition of done for a pull request into the integration branch.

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

Before you save the file, write the integration branch's name in place of `<integration-branch>` in the last item. Leave the other values in angle brackets as they are. The developer fills them in each pull request. See Pull Request on [Development](../User-Guide/cm-kit/Development.md).

The first item is the unit test evidence the audit looks for. It has the words `unit test` in it. The settings file's `unit_test_evidence` line names those words, so keep the two the same. The audit reads a checked evidence item that still has text in angle brackets written as one word, such as `<person>`, as `unit test evidence missing`.

### Push

Commit the templates and push the branch.

PowerShell:

```powershell
git -C <clone-folder> add .azuredevops
git -C <clone-folder> commit -m "Add the pull request templates (<id>)"
git -C <clone-folder> push -u origin <id>
```

Git Bash:

```bash
git -C <clone-folder> add .azuredevops
git -C <clone-folder> commit -m "Add the pull request templates (<id>)"
git -C <clone-folder> push -u origin <id>
```

Git shows the branch it pushed, `<id>`.

### Pull Request

Open a pull request from `<id>` into `<default-branch>` on the server. Ask the second person to approve it, then complete it. The templates apply to pull requests made after that.

## Decisions File

Do this on Bravo.

Record the control day first. See Control Day on [Scheduled Checks](Scheduled-Checks.md). Then bring the decisions file, `cm-decisions.json`, to the integration branch before the gate and the media build depend on it. A build has a store of its own, so it reads the governance decisions only from that file. See Decisions File on [Governance](../User-Guide/cm-kit/Governance.md). The configuration management lead brings the file again after each decision.

## Deployment Gate

Run the kit's gate before a deploy step, so a build stops when its commit, or a commit of the branch beneath it, lacks an approved change behind it. The pipeline engineer does this once for each pipeline that deploys from the integration branch, after the repository has its pull request build. Build Steps on [Change Control](../User-Guide/cm-kit/Change-Control.md) describes the evidence file the gate leaves.

Do this on Bravo. Add the gate to each pipeline that deploys, in the repository its file is in. Do the steps once for each, with that repository's values. See [Filled Manuals](../Installation/Filled-Manuals.md).

The section also needs these.

- The work items and the code loaded in your workspace.
- The repository's pull request build, or the pipeline from [ATC](ATC.md), with `settings.toml` at the top of the repository. See Settings Copy under Pipeline File.
- The pipeline that deploys from the integration branch.
- The build's token, with the scopes Work Items (Read) and Code (Read). See Two Tokens.
- The id of a commit on the integration branch that a completed pull request brought, for Trial In A Terminal.
- A branch list in which each row passes, so the gate stops only on work that comes after the list. See Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md).
- The decisions file, `cm-decisions.json`, at the top of the repository, where the control day or an accepted commit makes a row pass. See Decisions File, above.

### Gate Runs

The repository's pull request build runs the gate in a build of the integration branch, and of each release branch and protected branch its `trigger` names, with `--stop` left off. Inside an approved report period it reports a flagged commit and the build goes on. See Report Period on [Governance](../User-Guide/cm-kit/Governance.md). The pipeline from [ATC](ATC.md) runs the gate the same way on each merge.

A pipeline that deploys stops on a flagged commit in any period. So its gate step has `--stop`, and this page adds it.

The gate judges the commit a build is made from and each commit of its branch beneath it. A build has a store of its own, so it reads the governance decisions from `cm-decisions.json` at the top of the repository. [Limits](../Introduction/Limits.md) says which commits each check covers.

### Trial In A Terminal

Run the gate on the commit in your workspace folder, before a pipeline stops on it. `<sha>` is the commit's id. The eight characters `cm change list` shows are enough.

Keep `cm-decisions.json` out of your workspace folder. The gate copies that file's decisions into the folder's store in place of the ones there, and they stay after the file is gone. So a copy made before a decision removes a control day or an acceptance you recorded since.

PowerShell:

```powershell
cm pipeline gate --commit <sha>
```

Git Bash:

```bash
cm pipeline gate --commit <sha>
```

The gate loads the work items and the branch. It shows the commit's row, ending with the status, and the path of the evidence file. Where a commit beneath it is flagged, it shows `Flagged commits beneath it:` and those rows.

The command exits 0 when the commit and each commit beneath it read `authorized`, `before control`, `accepted`, `promotion`, or `closed`. It exits 1 when one of them has another status. Settle a flagged commit before you add the gate to the pipeline. See Acceptance on [Governance](../User-Guide/cm-kit/Governance.md).

### Feature Branch

Make a Feature for this change, such as `Stop the deploy on an unapproved change`, and a branch named by its id, in the clone of the repository that has the deploying pipeline's file. Feature Branch, at the top of this page, has the steps. Go on from here on the branch `<id>`.

### Variables

Open the deploying pipeline's file. Add these lines to its `variables`. A definition has one `variables` key, so merge them into the one it has.

```yaml
variables:
  CM_WORKSPACE: $(Build.SourcesDirectory)
  CM_ENV: $(Agent.TempDirectory)\cm-env
```

### Gate Steps

Add these steps before the deploy step. A definition has one `steps` key, so merge them into the one it has. Replace `<wheel-folder>` with the path of cm-kit's wheel folder on the agent.

```yaml
steps:
  - checkout: self
    clean: true

  - script: |
      py -m venv $(CM_ENV)
      py -c "import pathlib,tomllib;p=pathlib.Path(r'$(CM_WORKSPACE)\workspace.toml');d=tomllib.loads(p.read_text(encoding='utf-8-sig')) if p.is_file() else None;line=chr(10).join(['cm-kit=='+d['kit']['version']]+[n+'=='+v for n,v in sorted(d.get('modules',{}).items())]) if d is not None else 'cm-kit';print(line)" > $(Agent.TempDirectory)\cm-kit.txt || exit 1
      $(CM_ENV)\Scripts\pip install --no-index --find-links <wheel-folder> -r $(Agent.TempDirectory)\cm-kit.txt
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

Add `clean: true` to the pipeline's own checkout step, in place of this one, in a pipeline that has one. Replace gate steps that a run of `cm pipeline template` wrote before with these. Type the name the settings file's `token_variable` line gives in place of `CM_TOKEN` in the `env` block, in a settings file with that line.

#### Step Behavior

The checkout step cleans the agent's folder, so each build starts in a clean folder, free of the store and the evidence of the build before it.

The install step installs the cm-kit version that `workspace.toml` at the top of the repository pins, and each module package at the version the file's `modules` section names, such as `cm-kit-platform`. The wheel folder needs the wheel of each. When the repository lacks `workspace.toml`, it installs the highest cm-kit version in the wheel folder. See Workspace Pin on [Workspaces](../Installation/Workspaces.md).

The gate step fails the build when the gate exits 1, or 2 where it could not judge, so the deploy step is skipped. The gate names the folder of its evidence in the pipeline variable `cmGateEvidence`. The publish step runs where that variable is set, so it keeps the evidence of a build the gate stopped too. A gate that could not judge exits 2 before it writes evidence and leaves the variable unset, so the publish step is skipped.

### Pull Request

Commit the file with the message `Add the deployment gate (<id>)`, push the branch, and complete its pull request into the integration branch. See Pipeline File and Pull Request Pipeline.

### Token

Add the `cm-token` secret variable to the deploying pipeline, with the build's token. See Build Token under Pull Request Pipeline. A pipeline's first build waits for permission to use the agent pool. See Pipeline And Pool under Pull Request Pipeline.

### Default Branch

Where the deploying pipeline's default branch on the server is another branch, set it to the integration branch. A build you queue then builds that branch. See Default Branch under Pull Request Pipeline.

## Media Build

Set up the build that writes a release's media, so it stops when the release may not ship and writes the release's software bill of materials. The pipeline engineer sets the build up once, after the repository has its pull request build. The build engineers push each release's tag, and the configuration management lead records what each build kept. See Media on [Release Delivery](../User-Guide/cm-kit/Release-Delivery.md) and Software Bill Of Materials on [Release Delivery](../User-Guide/cm-kit/Release-Delivery.md).

Do this on Bravo. Each repository whose releases are built into media has a media build of its own, from a `cm-media.yml` in its clone. Do the steps once for each such repository, with its values. See [Filled Manuals](../Installation/Filled-Manuals.md).

The section also needs these.

- The work items, the code, and the tags loaded in your workspace.
- The repository's pull request build, with `settings.toml` at the top of the repository. See Settings Copy under Pipeline File. The media build reads that copy of the settings file at the tag's commit.
- The decisions file on the integration branch. See Decisions File, above.
- A build agent at version 3.232.1 or later, which the bill of materials task needs. Agent pools, the pool, the agent, then Capabilities, shows the version on the line `Agent.Version`.
- Microsoft's `sbom-tool` program in the agent's tools folder, since Bravo's agents do not reach GitHub to download it. See SBOM Tool on [Build Agent](Build-Agent.md).
- A collection administrator, to install the SBOM Tool extension.
- The steps that build and write the program's media, from the build engineers.

### Release Check

The media build starts when a release tag is pushed. Before any step that writes media, the release check judges the release the way `cm governance findings` does. It stops the build while a finding is open or overdue, or while the release's baseline is not confirmed. Baseline Audit on [Releases](../User-Guide/cm-kit/Releases.md) settles the findings and confirms the baseline.

The check reads the decisions file from the integration branch's latest commit, not from the tag's commit. The findings are settled and the baseline confirmed after the tag is made, so the tag's commit has the file from before them.

### Bill Of Materials

A software bill of materials lists the packages a release is built from and the files it delivers, each file with its SHA-256 hash. The media build writes it with the SBOM Tool extension's task, `sbom-tool@1`, in the SPDX form, a published format for a bill of materials. The task runs Microsoft's `sbom-tool` program on the agent.

### Trial In A Terminal

Run the check on a release's tag in your workspace folder. `<tag>` is the release's tag. Keep `cm-decisions.json` out of your workspace folder, as for the trial of the gate. See Trial In A Terminal under Deployment Gate.

PowerShell:

```powershell
cm pipeline release-check --tag <tag>
```

Git Bash:

```bash
cm pipeline release-check --tag <tag>
```

The kit loads the work items, the code, and the tags. It shows `Release check of`, the tag, and the release it compares with. Then come the findings, a `Baseline:` line, the verdict, and the path of the evidence file. The verdict reads `The release may ship`, or says why the release may not ship. The command exits 0 when the release may ship, and 1 when it may not.

### SBOM Tool Extension

Have a collection administrator install the SBOM Tool extension, whose publisher is `rhyskoedijk`, in the collection. Bravo's server cannot reach the Marketplace, so the extension's `.vsix` file comes over with the other files. See [Closed Network](../Installation/Closed-Network.md). It is in `<arrival-folder>\sbom`.

On the server, open Collection settings, then Extensions. Select Browse local extensions, then Manage extensions, then Upload extension. Choose the `.vsix` file, then install the extension in the collection.

### Feature Branch

Make a Feature for the media build, such as `Run the release check in the media build`, and a branch named by its id. Feature Branch, at the top of this page, has the steps. Go on from here with the terminal in the clone's folder, on the branch `<id>`.

### Pipeline File

Write the media build's pipeline file, `cm-media.yml`, at the top of the clone.

PowerShell:

```powershell
cm pipeline template --media --agent windows | Set-Content -Encoding Ascii cm-media.yml
```

Git Bash:

```bash
cm pipeline template --media --agent windows > cm-media.yml
```

The next prompt appears when the command ends. The file's steps take the decisions file from the integration branch, install the kit, run the release check, and keep its evidence with the build.

### Placeholders

Open `cm-media.yml` in a text editor and replace its placeholders.

| Text in the file | Replace it with |
| --- | --- |
| `<release-tag-pattern>` | The form of the release tags that start a media build, with `*` for the parts that change, such as `Release-*` for each release, or `Release-*-FR-*` for final releases alone. `cm release list` lists the repository's tags |
| `<agent-pool>` | The name of the agent pool, as Agent pools under Project settings shows it |
| `<integration-branch>` | The integration branch's name, from the settings file's `code` section |
| `<wheel-folder>` | The path of cm-kit's wheel folder on the agent |
| The line that starts `# <media-steps>` | The build engineers' steps that build and write the media. Keep them after the release check step and before the publish step |
| `CM_TOKEN`, in the `env` block | Leave it, unless the settings file has a `token_variable` line. Then type that line's name in its place |

### Bill Of Materials Steps

Put the bill of materials steps after the media steps and before the step `Keep the release check's evidence with the build`. They take the place of a publish step for the media where the file has one.

The first step makes the folder the task writes in, since the task stops where the folder is absent.

```yaml
  - powershell: New-Item -ItemType Directory -Force "$(Agent.TempDirectory)/sbom"
    displayName: Make the folder for the software bill of materials
```

The task and the publish steps follow it. `<product-name>` is the product the release is a version of, and `<supplier>` the organization that supplies it. The task takes the version from the tag, since `$(Build.SourceBranchName)` is the tag's name in a build that a tag starts.

```yaml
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

Save the file.

#### Task Inputs

The task writes the bill of materials as `_manifest/spdx_2.2/manifest.spdx.json` under `manifestOutputPath`. That folder is outside the media's folder, so the media artifact keeps the media's files alone.

`enablePackageMetadataParsing` reads each package's license and supplier from the package's own files where the build restored them, such as a `node_modules` folder. It works offline. For a build that skips the package restore, the bill of materials lists each package with its version alone, its supplier and license blank.

Leave out the inputs that reach the internet, since Bravo's agents do not reach it.

| Input | What it reaches |
| --- | --- |
| `fetchLicenseInformation` | ClearlyDefined, a public service of license data, for the license of each package |
| `fetchSecurityAdvisories`, with `gitHubConnection` or `gitHubAccessToken` | The GitHub Advisory Database, for the known security advisories of each package |

### Pull Request

Commit `cm-media.yml` with the message `Add the media build pipeline (<id>)`, push the branch, and complete its pull request into the integration branch. Use `cm-media.yml` as `<pipeline-file>`. See Pipeline File and Pull Request Pipeline.

### Pipeline

Make the pipeline from the integration branch once the pull request is completed, and give it the agent pool. `<pipeline-name>` is the name the team gives the media build, in quotation marks, such as `"<project> media build"`. Run the command first with `--write` left off to see the rows, then with it.

PowerShell:

```powershell
cd <workspace-folder>
cm pipeline create --repository <repository> --branch <integration-branch> --file cm-media.yml --name <pipeline-name>
cm pipeline create --repository <repository> --branch <integration-branch> --file cm-media.yml --name <pipeline-name> --write
```

Git Bash:

```bash
cd <workspace-folder>
cm pipeline create --repository <repository> --branch <integration-branch> --file cm-media.yml --name <pipeline-name>
cm pipeline create --repository <repository> --branch <integration-branch> --file cm-media.yml --name <pipeline-name> --write
```

Each row reads `added`, or `present` where the server had it already. With the pool given, a build the tag starts runs at once. A pool row that reads `absent` after the write means your account lacks the pool's Administrator role. Ask the person who has it to run the same command. When you set the media build up again, such as for another agent pool, the pipeline and its trigger read `present` and the pool you named reads `added`.

### Token

Give the pipeline the `cm-token` variable with the build's token. See Build Token under Pull Request Pipeline. Where the pipeline has the variable already, keep it, unless the build's token changed.

## Load Pipeline

Do this on Alpha.

Make the pipeline that runs the loads in order: the work items, then the code, the tags, and the files, then `cm pipeline collect`. This pipeline's file is still to come in a kit, and until then the loads run on a schedule. See [Scheduled Checks](Scheduled-Checks.md).

## Report Pipelines

Make a pipeline for each report, with its values, such as a release tag or an iteration path, as parameters, so the CM team and the operations team start a report from its Run button. These pipelines' files are still to come in a kit.

## Changes And Actions

| Change | Action |
| --- | --- |
| The build's token nears its expiry | Make another token for the same account. Open each repository's pipeline, select Edit, then Variables, and replace the value of `cm-token` |
| Another cm-kit version | Build its wheel and add it to the agent's folder beside the wheels there, with the wheel of each module package the pin names. A build installs the versions `workspace.toml` pins, so the versions change when the pin does. See Workspace Pin on [Workspaces](../Installation/Workspaces.md) |
| The settings file changes | Change the copy in each repository by a pull request of its own, and the lead's copy with it, so the copies stay the same |
| The team adds a repository | Add its table to the settings file, fill the manual again, and do this page's Bravo steps for it. Then bring the lines you added to each other repository's copy. See Added Repository on [Workspaces](../Installation/Workspaces.md). |
| A build failed at the link step or the gate, and the cause is put right | Queue the build again from the pull request's page, since the Build policy reads the last build |

## First Release

For each release, the build engineers push the tag, and the server starts the media build. See Release Tag on [Releases](../User-Guide/cm-kit/Releases.md). A build of a tag runs `cm-media.yml` as the tagged commit has it, so a change to the file reaches only a tag made after the change.

The first build of a release stops at the release check while the release's baseline is not confirmed. Settle the release's findings and confirm its baseline. See Baseline Audit on [Releases](../User-Guide/cm-kit/Releases.md). Then bring the decisions to the builds. See Decisions File on [Governance](../User-Guide/cm-kit/Governance.md).

Queue the media build again on the tag. On the server, open Pipelines, select the media build, then Run pipeline. Under Branch/tag, select the Tags tab and the release's tag, then Run. The build reads the decisions file from the integration branch and runs the release check again.

## Examples

On the development computer, the system's project has four repositories, each with its pull request build on the pool `Windows`. Two of them, Route-Planner and the system's own repository, run the ATC pipeline in its place. The settings file names the default repository's integration branch `DevMaster`.

Repository's Own Files listed the top of Workflow-Control's integration branch.

```text
.azuredevops
README.md
cm-decisions.json
cm-pipeline.yml
pyproject.toml
settings.toml
tests
workflow_control
```

`cm pipeline template --agent windows --repository Workflow-Control` showed the file the repository has, apart from the three placeholders. The repository's file names `Workflow-Control-Dev` under `trigger`, the pool `Windows`, and the wheel folder `C:\cm\kits\cm-wheels`. The repository's `settings.toml` was the same as the workspace's, apart from the paths of the lead's computer.

`cm pipeline create` read each row `present`, and exited 0. With `--write` it read the same rows, left the server as it was, and exited 0.

```text
Part                                          Result   Detail
Pipeline Workflow-Control pull request build  present
Trigger from the file                         present
Agent pool Windows                            present
```

Data-Viewer's settings file names its release branches `release/*`, so its `trigger` names `Data-Viewer-Dev`, `main`, `test`, and `release/*`. Its release branch `release/9.117` was made from `Data-Viewer-Dev`, and the server built it, 1971, with the reason `individualCI`. A fix came into `release/9.117` by pull request 1454. The next pull request brought `Data-Viewer-Dev` in, and the server built the branch after that merge, 1975, with the reason `individualCI`. The gate judged the merge commit `promotion`, and stopped the build on the fix beneath it, whose Feature 3685 was not approved yet.

```text
Commit    Author  Date                  Pull request  Change  Type  Title  State  Approved by  Approved at  Status
bf899ffb  cm-lead 2026-11-13T13:55:54Z                                                                      promotion
Branch: release/9.117, release branch
Flagged commits beneath it:
Commit    Author  Date                  Pull request  Change  Type     Title                             State  Approved by  Approved at  Status
8fcc6878  cm-lead 2026-11-13T13:52:50Z  1454          3685    Feature  Data-Viewer 9.117: the hour c...  New                              unapproved
Decisions: cm-decisions.json
```

Once the Feature was approved, the build queued again by hand, 1976, passed. The pipeline's Runs page listed each build with its reason, Individual CI, PR automated, or Manually triggered, and its branch.

![The Runs page of Data-Viewer pull request build, with Individual CI builds of release/9.117 and Data-Viewer-Dev, and PR automated builds of pull requests](../../src/setup/examples/screenshots/pipeline-runs-with-a-release-branch-build.png)

The pull request build of Data-Viewer, 1974, installed the kit from the wheel folder and judged its merge.

```text
Looking in links: c:\cm\kits\cm-wheels
Successfully installed cffi-2.1.1 cm-kit-0.4.0 cryptography-50.0.2 pyOpenSSL-26.4.0 pycparser-3.12 python-tds-1.17.1
a7530b8e  cm-lead 2026-11-13T13:54:49Z  1455          3684    Feature  Data-Viewer: build each relea...  Approved  ProjectLead  2026-11-13T13:49:51.193Z  authorized
Decisions: cm-decisions.json
  Control: from 2026-03-22, decided by cm-chief; plan CM plan, branch control
```

Trial In A Terminal of the gate ran in the system workspace on the last commit of `DevMaster`, and exited 0.

```text
Commit    Author  Date                  Pull request  Change  Type     Title                             State     Approved by  Approved at              Status
d0b5c187  cm-lead 2026-11-13T03:22:23Z  1407          3560    Feature  CM-System: the ATC pipeline m...  Approved  ProjectLead  2026-11-13T03:19:26.67Z  authorized
Evidence: C:\cm\projects\cm-workspace\output\evidence\gate-d0b5c187-20261114-161806-1.json
```

The link step's dry run read pull request 1407 of the default repository, and 1459 of Data-Viewer with `--repository Data-Viewer`. With the option left off, the kit looked for 1459 in the default repository, and stopped with `TF401180: The requested pull request was not found.` and exit code 2.

```text
Pull request 1407 is linked to 3560 already
Pull request 1459 is linked to 3684 already
```

Media Build's trial in a terminal ran in the workspace of the project `Proto`, on its last engineering release, whose baseline is not confirmed. The check exited 1.

```text
Release check of Release-8.1.0-ER-B14, since Release-8.1.0-ER-B13
No finding
Baseline: not confirmed
The baseline is not confirmed; the release may not ship
Evidence: C:\cm\projects\proto-workspace\output\evidence\release-check-Release-8.1.0-ER-B14-20261114-162503-4.json
```

A first pull request build was brought into `legacy-converted`, a repository of the `Proto` project whose pipelines were still to make, from the workspace `C:\cm\projects\proto-workspace`. That settings file names one repository on the `code` section's lines, so the repository went in on a line under `code.repositories`, with its integration branch `master`, and its pipeline on a line under `policies.builds`. See One-Repository Form on [Settings File](../Reference/Settings-File.md).

Feature 3859 had the title and the description of Feature Branch, and the branch `3859` came from `origin/master`. Repository's Own Files listed `README.txt`, `Planner`, `atc_config.yaml`, and the ATC folders, and `git show` stopped with `fatal: path 'settings.toml' does not exist in 'origin/master'`. `cm pipeline template --agent windows --repository legacy-converted` wrote the same lines in Windows PowerShell and in Git Bash. The settings file has `token_variable = "ADO_PAT"`, so `ADO_PAT` took the place of `CM_TOKEN`.

`cm pipeline create` read each row `absent` and exited 1, in both shells. With `--write` it read each row `added` and exited 0.

```text
Part                                             Result  Detail
Pipeline legacy-converted pull request build  added
Trigger from the file                            added
Agent pool Windows                               added
```

The pipeline got its `cm-token` variable. `cm pipeline policies --write` read the repository's rows `added`, and its `Gate step` row `absent` with `no /cm-pipeline.yml on master`, and exited 1. Pull request 1531's build, 2167, linked the pull request.

```text
Pull request 1531 linked to 3859 (Feature)
```

The project lead approved, and the pull request was completed. `cm pipeline policies` then read each row `present`, the `Gate step` row among them, and exited 0. The pipeline's default branch was `3859`, and it was set to `master`.

The `Proto` project has a pipeline that deploys from `DevMaster`, with the gate steps of Deployment Gate. Its build 2124, on a commit whose Feature was approved, read the commit `authorized`, and the deploy step ran. A pull request brought a commit whose Feature was still `New`. The build on it, 2135, stopped at the gate, and the deploy step was skipped. The build kept the artifact `cm-evidence`.

```text
ae4e1a39  cm-lead 2026-11-14T21:25:43Z  1525  3853  Feature  Proto: say in the README that...  New  unapproved
Evidence: C:\cm\agent\_work\8\s\output\evidence\gate-ae4e1a39-20261114-212844-1.json
##[error]Cmd.exe exited with code '1'.
```

The product owner approved the Feature, and the next build, 2137, read the commit `authorized` and deployed.

The build's token was set on an existing `cm-token` with OK, then Save, and the page showed `Changes applied to the pipeline for all runs`. Keep this value secret was selected and could not be cleared. A pull request build with that token, 2164, showed `Pull request 1529 linked to 3857 (Feature)`.

## Check

On the pull request build, the step `Link the pull request to its change` passes, and a build of the integration branch runs the step `Stop the build when the change is not approved`, whose log has the commit's row with `authorized`, then `Decisions:` with the file's name, then the branch's policy in effect. `cm pipeline policies` reads each row `present`, and exits 0.

To see what the link step would do for another open pull request, run this in your workspace folder, where `<id>` is the pull request's id. For a pull request of a repository other than the default one, add `--repository <repository>`.

PowerShell:

```powershell
cm pipeline link --pull-request <id> --repository <repository> --dry-run
```

Git Bash:

```bash
cm pipeline link --pull-request <id> --repository <repository> --dry-run
```

The kit shows `Would link pull request <id> to <work-item>` for a pull request still to link, and `Pull request <id> is linked to <work-item> already` for one the build linked. For a pull request a person linked to work under a change, it shows `Pull request <id> is linked to <work-item> by hand; its change is <change-id>`.

The pages this page's steps point to have checks of their own.

In the server's web portal, start a pull request into the integration branch. Its description opens with `## Change`, and its definition of done starts with the unit test evidence item. A pull request into a feature branch has the other list. Abandon the two pull requests if you opened them only to check.

Queue the deploying pipeline on a commit that a completed pull request brought, where the pull request's change is approved. The step `Stop the build when the change is not approved` passes. Its log has the commit's row with the status `authorized`, then the `Evidence:` line. The deploy step runs.

Queue it on a commit whose change is unapproved, or on a commit pushed straight to the branch, outside a pull request. The gate step fails with the status `unapproved` or `unauthorized` in its log, and the deploy step is skipped. Each build after it fails too, with the commit under `Flagged commits beneath it:`, until the change is approved or the commit is accepted.

Both builds have an artifact named `cm-evidence` on their page. It has one file, `gate-<commit>-<time>-<run>.json`, with the verdict.

Open the media build the tag started. The step `Stop the build when the release may not ship` passes where the release may ship. Its log ends with `The release may ship` and the `Evidence:` line. The media steps run after it.

Where a finding is open or overdue, or the baseline is not confirmed, the step fails with the verdict in its log, and the media steps are skipped. See First Release.

The run that passes has the artifacts `media`, `sbom`, and `cm-evidence`. `cm-evidence` has the file `release-check-<tag>-<time>-<run>.json`. Select the run's published artifacts link, or Artifacts under the three dots at its top right, to see them. The Summary's count of artifacts can read 0 while the build is open.

The step `Write the software bill of materials` ends as a succeeded step. A warning on it means the task failed to write the file, and its log gives the reason.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| The Search box at the top of the page fails to find a work item by its id | The server's search extension is not set up | Type the id in the Filter by keyword box above the list of work items |
| `'py' is not recognized`, in a build | The agent's account lacks Python on its path | Install Python for the whole computer and restart the agent's service |
| `Could not find a version that satisfies the requirement cm-kit` | The wheel is missing from the agent's wheel folder, or the agent's account cannot read the folder | Copy the wheel there and check the folder's permissions |
| `No settings file`, in a build | The pipeline file is the form for a single settings file, which reads `settings.toml` at the top of the repository, and the repository lacks it | With a single settings file, put the copy at the top of the repository. See Settings Copy under Pipeline File. With the split layout, write the pipeline file again from the workspace, so it extends the compliance stage. See File under Pipeline File. |
| `refused the credential (401)`, in a build | The pipeline lacks the `cm-token` variable, or the build's token expired or lacks a scope | Set the variable with a token that has the scopes under Two Tokens |
| `CM_TOKEN is not set, and Credential Manager has no cm-kit/CM_TOKEN`, in a build | The step lacks the `env` lines that set `CM_TOKEN` | Print the definition again, which has them |
| `refused the credential (401)` straight after setup | The pipeline lacks the `cm-token` variable, so the step sent the variable's name in place of a token | Add the variable. See Pull Request Pipeline. |
| `<id> is a <type>; its change is <change-id>; link the pull request by hand` | The source branch is named by the id of work under a change, and the pull request is still unlinked | The developer links the pull request. See Pull Request on [Development](../User-Guide/cm-kit/Development.md). |
| `answered 404 for`, then an address with `pullrequests` and `TF401180`, from `cm pipeline link` | The pull request is in another repository than the default one | Add `--repository <repository>` |
| `Branch <name> names no work item` | The pull request's source branch is not named by a change's id | Link the pull request by hand, and queue the build again from the pull request's page. See Pull Request on [Development](../User-Guide/cm-kit/Development.md). |
| `Branch <id> of repository <repository> has no <pipeline-file>` | The push did not run, or the file is not at the top of the clone | Push again, and check that `git ls-files <pipeline-file>` shows the name |
| The pool row reads `different` with `the file names no agent pool` | The file still has its placeholder for the pool | Replace it, commit, push, and run the create again |
| The pool row reads `absent` with `the project has no agent pool` | The project lacks the pool | Add it under Project settings, then Agent pools, then Add pool, choosing the existing pool |
| `This pipeline needs permission to access a resource before this run can continue` | The pipeline lacks permission for the pool | Run the create with `--write` again, which gives the pool |
| The pull request lists two builds | The branch already requires another pipeline's build | Have the project administrator remove that requirement or limit it to that pipeline's folder, on the branch's Policies page |
| The product owner sees `VS800075` and cannot open the Feature | The product owner's account lacks access to the project | Add the account to the project's Contributors group. See Groups on [Server Project](Server-Project.md). |
| New Work Item leaves Feature off its list | The project's process names its change type another way, such as Change Request | Make the type the settings file's `change_types` line names |
| `fatal: 'origin/<integration-branch>' is not a commit` | The branch name is spelled another way on the server, or the fetch did not run | Run `git branch -r`, which lists the server's branches, and use the name as it shows it |
| `fatal: a branch named '<id>' already exists` | You made the branch before | Switch to it with `git switch <id>` |
| The pull request's page lacks a Build row | The pull request was opened before the server required the pipeline | Select Abandon on the pull request, then Reactivate |
| A build started by hand fails at the gate with `is not on <integration-branch> in the store` | A build started by hand from the Pipelines page runs apart from the pull request | Start a pull request's build from the pull request's page, with Re-queue beside its build |
| `is not a decisions file for <integration-branch>` | The decisions file was edited by hand, or written for another branch | Write it again with `cm governance decisions` and bring it to the branch |
| `Pipeline Artifact Task is not supported in on-premises` | The definition uses `publish:` in place of the build artifact task | Use the `PublishBuildArtifacts@1` task |
| `Settings file names no repository <repository>` in a build | The settings repository's `settings.toml`, on the branch the pipeline file names, lacks a repository of that name, or spells it another way | Add the repository under `repositories` in the app's `settings.toml`, and bring the change into the settings branch by a pull request. See Settings Branch on [Upgrades](../Maintenance/Upgrades.md). |
| `Repository <repository> has no branch <integration-branch>` | The branch's name in the repository's table differs from the server's | Copy the name from the branch list under Repos, then Branches |
| A repository's row `Build <pipeline>` reads `not stated`, naming another repository's pipeline | That repository's Build policy covers this branch too, such as one set on every repository of the project | Have the project administrator limit that policy to its own repository's branch, on the Policies page of this repository's branch |
| A pull request opens with a blank description | The pull request was not made in the web portal | Make pull requests in the web portal |
| A pull request opens with the commit messages in place of the definition of done in its description | The templates are not in the default branch yet, or a folder name or a filename differs from the ones on this page | Complete the pull request that adds the templates. Compare the folder names with the ones under Pull Request Templates and Pull Request Templates. The server does not mind capitals in them |
| A pull request into the integration branch has the feature branch list | The branch template's filename is not the integration branch's name | Rename the file to `<integration-branch>.md` and complete another pull request into the default branch |
| The pull request build reads the templates' pull request as `unapproved` | The product owner has not approved the Feature yet | Ask the product owner to approve it, then queue the build again |
| `cm pipeline audit` reads `unit test evidence missing` on a pull request whose evidence item is checked | The item does not contain the settings file's `unit_test_evidence` words, or it still has text in angle brackets written as one word, such as `<person>` | Have the developer fill in the item. Keep the words of the template's first item, or set the line to the words your template uses |
| `No commit: pass --commit or set BUILD_SOURCEVERSION` | The command ran outside a build, with `--commit` left off | Add `--commit <sha>` |
| `Commit <sha> is not on <integration-branch> in the store`, or the same with `or on a release branch or a protected branch` | The commit is on a branch the gate does not cover, or the id is mistyped. The build of a pull request runs on a merge commit the server makes to try the pull request, off every branch | Run the gate in builds of the integration branch, and of the release branches and protected branches the branching scheme names |
| `CM_TOKEN is not set, and Credential Manager has no cm-kit/CM_TOKEN` | The step lacks the `env` lines that set `CM_TOKEN` | Add them. See Deployment Gate. |
| `refused the credential (401)` straight after setup | The pipeline lacks the `cm-token` variable, so the step sent the variable's name in place of a token | Add the variable. See Deployment Gate. |
| `Pipeline Artifact Task is not supported in on-premises` | The definition uses `publish:` in place of the build artifact task | Use the `PublishBuildArtifacts@1` task. See Deployment Gate. |
| `Give eight characters or more of the commit` | The id is shorter than eight characters | Copy the id from `cm change list` |
| `Commit <sha> matches <count> commits on <integration-branch>` | The characters given begin more than one commit's id | Give more of the id |
| `is not a decisions file for <integration-branch>` | The `cm-decisions.json` in the repository was edited by hand, or was written for another branch | Ask the configuration management lead to write the file again with `cm governance decisions` and bring it to the branch |
| `names no workspace, so cm-kit 0.1.0 wrote it` | The `cm-decisions.json` in the repository was written by cm-kit 0.1.0, which left the workspace name out | Ask the configuration management lead to write the file again with `cm governance decisions` and bring it to the branch |
| `is a decisions file for workspace <workspace-name>, network <network>; this folder is` another | The `cm-decisions.json` was written in another workspace folder, such as another project's, or on another network | Ask the configuration management lead to write the file in the project's own folder and bring it to the branch |
| `The build has no tag: pass --tag, or run the check in a build that a tag starts` | The build was started from a branch, or the check ran outside a build, with `--tag` left off | Queue the build on the tag, or give `--tag <tag>` |
| `Tag <tag> is not in the store; run cm record load tags` | The tag load did not return the tag | Check the tag on the server, under Repos, then Tags |
| `fatal: path 'cm-decisions.json' does not exist`, in the build step `Take the decisions file from the integration branch` | The integration branch lacks the decisions file | Bring the decisions to the builds. See Decisions File. |
| `The baseline is not confirmed; the release may not ship`, or `is withdrawn` | The baseline was not confirmed, or the decisions file was written before the confirmation | Confirm the baseline and bring the decisions to the builds again |
| `cm-decisions.json is not a decisions file for <integration-branch>` | The file is not one the kit wrote | Write it again with `cm governance decisions` |
| The step `Write the software bill of materials` ends with a warning, and its log has `ManifestDirPath directory not found` | The folder `manifestOutputPath` names is absent | Add the step that makes the folder before the task. See Media Build. |
| The task's log has `SBOM Tool install was not found, attempting to install now`, then a download that fails | The program is neither on the agent's path nor in its tools folder | Place the program. See SBOM Tool on [Build Agent](Build-Agent.md). |
| `sbom-tool@1` is not a known task when the build starts | The SBOM Tool extension is not installed in the collection | Install it. See Media Build. |
