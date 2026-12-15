# Repositories

Give each of the team's repositories the same setup, so the kit reads each one the same way. Each repository gets its own lines in the settings, which name its integration branch and its clone. It also gets a pull request pipeline, branch policies, and decisions of its own. The configuration management lead does this with the project administrator and the pipeline engineer, after [Server Project](Server-Project.md).

Do the sections in this order.

1. Settings File Tables. Check that each repository has its table, its clone, and its loads.
2. Repository File and Branching Scheme. Do Repository File only with the split layout.
3. Server Setup. The setup and the policy check read each repository.
4. Filled Manual.
5. Work For Each Repository. It lists the pages you follow once for each repository.

A team with one repository has one table, which `cm record start` wrote, and skips this page.

To add a repository after the workspace's start, do Added Repository on [Workspaces](../Installation/Workspaces.md) first. It gives the steps, and this page gives the lines.

## Before You Begin

- A terminal in cm-kit's workspace, with your token set. See [Workspaces](../Installation/Workspaces.md) and [Tokens](../Installation/Tokens.md).
- The name of each repository, as Repos on the server shows it.
- The integration branch of each repository, which is the branch its pull requests complete into, and its release branch where it has one.
- A clone of each repository. See Repositories under Clones on [Computer](../Installation/Computer.md).
- A second account to approve each Feature and pull request the setup opens. The server counts the votes of reviewers other than the pull request's author.

## Values

| Placeholder | Value |
| --- | --- |
| `<default-repository>` | The repository a command reads when you leave out `--repository` |
| `<repository>` | Each other repository, with one table for each |
| `<integration-branch>` | The repository's integration branch, with a name unique among the repositories' branches |
| `<release-branch>` | The branch the repository's final and maintenance releases are tagged on, where it has one |
| `<clone-folder>` | The folder of the repository's clone on this computer |
| `<pipeline>` | The name of the repository's pull request pipeline, as it is or as it will be |

## Settings File Tables

List each repository where your settings keep it. Your settings are split when the app's `settings.toml` has a `repositories` section. They are one file when it lacks that section. The split layout keeps each line in the file of the person who owns it.

| Line | Split layout | Single settings file |
| --- | --- | --- |
| The repository's project and integration branch | The repository's table under `repositories` in the app's `settings.toml`, by a pull request into the settings repository | Its table under `code.repositories` in `settings.toml` |
| Its clone on your computer | A line under `clones` in `<workspace-folder>\cm-local.toml` | A `clone` line in its table |
| Its pipeline, release branch, approvers, and area | Its own `cm-repository.toml`, on its integration branch. See Repository File | `build`, `release_branch`, `approvers`, and `area` lines in its table |
| Whether it runs ATC | `runs` under `atc` in its `cm-repository.toml` | An `atc = false` line in its table |

### Single Settings File

With a single settings file, each repository has one table in `settings.toml`, with each of its lines. The `default` line of the `code` section names the repository a command reads when you leave out `--repository`.

```toml
[code]
default = "<default-repository>"

[code.repositories."<repository>"]
integration_branch = "<integration-branch>"
release_branch = "<release-branch>"
clone = "<clone-folder>"
build = "<pipeline>"
```

Write a clone's folder with forward slashes, as in `C:/cm/projects/<repository>`. Where a repository's changes have their own approvers, such as the product owner of one version line, give them in its `approvers` line, each by account or by the name the server shows. A repository whose table leaves the line out takes the `approvers` line of the `work_tracking` section. For a repository whose `atc` line is false, the unit test audit reads `none` in its pull requests' `ATC` column, and passes that column. Where the project's areas name the repositories' products, give each repository an `area` line, such as `area = '<project>\<repository>'`. The release audit then names the planned changes of a release's own repository that it does not deliver, and a release declares its own product's problems. Code Repositories Section on [Settings File](../Reference/Settings-File.md) gives each line.

### Split Layout

With the split layout, the app's file lists the repository, and `cm-local.toml` gives its clone. The `default` line of the `code` section names the repository a command reads when you leave out `--repository`.

```toml
[code]
default = "<default-repository>"

[repositories."<repository>"]
project = "<project>"
integration_branch = "<integration-branch>"
```

```toml
[clones]
"<repository>" = "<clone-folder>"
```

The first block goes in the app's `settings.toml`, by a pull request into the settings repository, and the second in `cm-local.toml`. List the settings repository the same way, with its settings branch as `integration_branch`, so the loads read its commits, pull requests, and tags, and the audits check its commits against approved Features. The settings audit and `cm pipeline policies` leave the product checks out for it, since it has no `cm-repository.toml`, ATC gates, or pipeline of its own, and its branch has the settings policies. Where the `settings` section has a `branch` line, it names the same branch, or the settings load refuses. Without that line, the kit takes the branch from this table. With a single settings file, the repository's table has its lines in one place.

### Repository Clone

Make the clone in the folder the repository's `clone` line names. With the split layout, that is its line under `clones` in `cm-local.toml`. The files load, the line count, and the decisions file read it. `<collection>` is the collection's address, and `<project>` the project the repository is in.

PowerShell:

```powershell
git clone <collection>/<project>/_git/<repository> <clone-folder>
```

Git Bash:

```bash
git clone <collection>/<project>/_git/<repository> <clone-folder>
```

Git shows `Cloning into` and the folder, and the clone is on the repository's default branch.

### Code Load

Load the code and the tags, which read each repository.

PowerShell:

```powershell
cm --workspace <workspace-folder> record load code
cm --workspace <workspace-folder> record load tags
```

Git Bash:

```bash
cm --workspace <workspace-folder> record load code
cm --workspace <workspace-folder> record load tags
```

The kit shows each load's report. A tag name that two repositories have is refused, and the store stays as it was, so give each repository's tags names of their own, such as names with the product and the version in them.

## Repository File

Where the workspace is a clone of the settings repository, each repository keeps its own lines in `cm-repository.toml` at the top of its integration branch. Its team owns the file and changes it by a pull request. The repository's lead writes it with the configuration management lead. See Settings Split on [Workspaces](../Installation/Workspaces.md).

Make a Feature for the move, and approve it. See Feature Branch on [Pipelines](Pipelines.md). Then make the change by a Configuration Change on [Workspaces](../Installation/Workspaces.md) in `<clone-folder>`, with `<integration-branch>` as `<target-branch>` and the Feature's id as `<work-item-id>`. On its branch:

Make the file `cm-repository.toml` at the top of the clone, in a text editor, with the lines the example shows. Where the repository's own copy of the settings file has branching lines that the lead's file lacks, add them under `branching`. Then write each branch policy. A policy names the branch's work and how changes reach it. It also names the branch's owner, the branches it takes from and sends to, and when it retires. Branch Policies on [Settings File](../Reference/Settings-File.md) gives each line.

```toml
[repository]
build = "<pipeline>"

[branching]
release_branches = ["test", "release/*"]
protected_branches = ["main"]

[branch_policies."<integration-branch>"]
work = "Integration of the finished changes, ready for the next release."
changes = "By pull request, linked to an approved change, after the build passes and a team lead approves."
owner = "The team lead."
takes_from = ["[0-9]*-*", "release/*"]
sends_to = ["test", "release/*"]
retires = "When the product retires."
```

Give each release branch item and the feature branches a policy of the same form. Change the pipeline file in the same branch. See Compliance Stage on [Pipelines](Pipelines.md). Delete the repository's copy of the settings file at its top, from the one-file layout, in the same commit. The builds read the settings repository and `cm-repository.toml` in its place. Run the line `git rm settings.toml` only for a repository that has that copy.

PowerShell:

```powershell
git rm settings.toml
```

Git Bash:

```bash
git rm settings.toml
```

`<files>` are `cm-repository.toml cm-pipeline.yml`, and `<message>` is `Read the app settings from the settings repository`. Complete the pull request once its build passes and the team lead approves it. Then show the joined settings.

PowerShell:

```powershell
cm --workspace <workspace-folder> settings show --repository <repository>
```

Git Bash:

```bash
cm --workspace <workspace-folder> settings show --repository <repository>
```

The rows of the repository's own lines read `cm-repository.toml`, and its branch policies are listed after the lines. Then delete the repository's lines from its table under `repositories` in the app's `settings.toml`, which leaves `project` and `integration_branch`. Bring that change to the settings repository by a pull request.

## Branching Scheme

State the team's branching scheme in the `branching` section of the repository's `cm-repository.toml`, or of `settings.toml` with a single settings file. The kit reads the branch names from this section: which branches are release branches and which are protected. So another scheme is another section, and the rest of the settings stays as it is. Branching Section on [Settings File](../Reference/Settings-File.md) gives each line.

The diagram shows a scheme with a test branch and a main branch. A feature branch is merged into the integration branch. The integration branch is promoted into `test`, where an engineering release is tagged, and `test` is promoted into `main`, where a final release is tagged. A hotfix is made from `main`, tagged there as a maintenance release, and merged back.

```mermaid
gitGraph
    commit id: "start"
    branch DevMaster
    checkout DevMaster
    commit id: "change 1"
    branch feature
    checkout feature
    commit id: "work"
    checkout DevMaster
    merge feature id: "change 2"
    branch test
    checkout test
    commit id: "promotion" tag: "engineering release"
    checkout main
    merge test id: "to main" tag: "final release"
    branch hotfix
    checkout hotfix
    commit id: "fix"
    checkout main
    merge hotfix id: "fix in" tag: "maintenance release"
    checkout DevMaster
    merge main id: "merge back"
```

Choose the lines for your scheme from the table.

| Scheme | Lines of the `branching` section |
| --- | --- |
| One release branch, where final and maintenance releases are tagged | The repository's `release_branch` line, which names the branch, in place of a `branching` line |
| A test branch for engineering releases and a main branch for final releases | `release_branches = ["test", "main"]` |
| A release branch for each version, each named in one folder | `release_branches = ["release/*"]` |
| A test branch, a main branch, and a release branch for each version | `release_branches = ["test", "main", "release/*"]` |

Name the branches of a version in a folder, as in `release/<version>`. The server's policy for a name that ends in `*` covers each branch whose name starts with the text before it, so a branch made later is protected from its first commit.

Where the team's branch names have the work item's number inside them, add the `work_item_in_branch` line with a pattern that finds the number. The link step then links a pull request from such a branch. A settings file that leaves the line out names a feature branch by the work item's number alone.

The gate covers each release branch and each protected branch the scheme names, as it covers the integration branch. So a repository with a scheme needs its pipeline file to start a build on those branches. Show the file again with `cm pipeline template`, and bring it to the integration branch and, by a promotion, to each such branch. See Placeholders under Pipeline File on [Pipelines](Pipelines.md), and Release And Protected Branches on [Change Control](../User-Guide/cm-kit/Change-Control.md).

After a change to the section, run the code load, then check the policies. See Record Store on [Concepts](../User-Guide/cm-kit/Concepts.md) and Policy Check on [Server Project](Server-Project.md). The policy check has a row `Gate step on`, then a branch, for each release branch and protected branch the server has, and the row reads `absent` until the pipeline file with the gate step is on that branch.

## Server Setup

Run the project setup and the policy check again. Each reads every repository the settings file names: the setup gives each one its permissions, and the policy check reads each one's integration branch with its own pipeline. The first command of each pair reads the server, and the second adds what is missing.

PowerShell:

```powershell
cm --workspace <workspace-folder> project setup
cm --workspace <workspace-folder> project setup --write
cm --workspace <workspace-folder> pipeline policies
cm --workspace <workspace-folder> pipeline policies --write
```

Git Bash:

```bash
cm --workspace <workspace-folder> project setup
cm --workspace <workspace-folder> project setup --write
cm --workspace <workspace-folder> pipeline policies
cm --workspace <workspace-folder> pipeline policies --write
```

The Repository permissions table of the setup has rows for each repository. The policy check has a row for each policy of each repository's integration branch. A repository whose pipeline is still to be made reads `absent` on its build row until [Pipelines](Pipelines.md) makes it. A repository whose table lacks a `build` line reads `absent` on its `Build` row and its `Gate step` row, with `no build line in the repository's table`. The check with `--write` leaves its build policy `absent` until the line is there. Add the line, then run the check again. See Project Setup and Policies on [Server Project](Server-Project.md) for each row.

## Filled Manual

The filled manual has the default repository's values in its commands. A page that is done once for each repository is followed once with those values, and once more for each other repository with that repository's values from Values in their place. Fill the manual again after the settings change, so its commands have the settings as they are now.

PowerShell:

```powershell
cm --workspace <workspace-folder> record manual <kit-repository>\docs
```

Git Bash:

```bash
cm --workspace <workspace-folder> record manual <kit-repository>/docs
```

The kit shows the folder it wrote, `output\manual` in the workspace folder. See [Filled Manuals](../Installation/Filled-Manuals.md).

## Work For Each Repository

The table names the work that is done once for each repository, and the page that has it. For a repository after the default, follow the page with that repository's values from Values in place of the default's.

| Work | Page | For a repository after the default |
| --- | --- | --- |
| Pull request pipeline | [Pipelines](Pipelines.md), from Feature Branch to Pull Request Pipeline | `cm pipeline create` takes `--repository <repository>` |
| Pull request templates | Pull Request Templates on Pipelines | The templates go in the repository's own default branch |
| ATC setup | [ATC](ATC.md) | Left out for a repository whose `atc` line is false |
| Control change of the integration branch | Control Change on [Governance](../User-Guide/cm-kit/Governance.md) | Each command takes `--repository <repository>` |
| Decisions file | Decisions File on [Governance](../User-Guide/cm-kit/Governance.md) | `cm governance decisions --repository <repository>` writes `cm-decisions.json` at the top of the repository's clone |
| Media build | Media Build on Pipelines | Left out for a repository whose releases are not built into media. The pipeline takes `--repository <repository>` and its own name |
| ATC upgrade | ATC on [Upgrades](../Maintenance/Upgrades.md) | A repository whose file extends the compliance stage takes the upgrade from the settings repository's pull request. A repository with its own full definition takes Definition, with a Story of its own |

The commands that read, such as `cm change list`, read each repository when you leave out `--repository`.

A repository that runs ATC and that the settings files leave out builds outside the kit's gate. `cm pipeline definitions` shows its pipelines with `no` in the `Listed` column. Add it. See Repository In Another Project on [Workspaces](../Installation/Workspaces.md).

## Examples

On the development computer, the repository `Data-Viewer` was given a test branch and a release branch for each version, with `main` protected as well.

```toml
[code.repositories."Data-Viewer"]
integration_branch = "Data-Viewer-Dev"
release_branches = ["test", "release/*"]
protected_branches = ["main"]
```

`cm pipeline policies --write` added the two policies that protect each branch, and the next check showed each `present`.

```text
Data-Viewer       Minimum number of reviewers on main        present
Data-Viewer       Work item linking on main                  present
Data-Viewer       Minimum number of reviewers on test        present
Data-Viewer       Work item linking on test                  present
Data-Viewer       Minimum number of reviewers on release/*   present
Data-Viewer       Work item linking on release/*             present
```

A push to `release/1.1`, a branch made after the policies, was refused by the server.

```text
TF402455: Pushes to this branch are not permitted; you must use a pull request to update this branch.
```

The demonstrations under `src/setup/examples/branching` have each step, a release and a hotfix on a version's branch, and the server's pages as screenshots.

The system workspace names four repositories, CM-System as the default, with Route-Planner, Data-Viewer, and Workflow-Control. Server Setup's two commands read each row of each repository `present` in both runs, the plain one and the one with `--write`, and exited 0. See the Examples on [Server Project](Server-Project.md).

```text
Branch List (CM-System)                     done      code load finished 2026-11-14T16:35:21Z, 13 commits
Branch List (Data-Viewer)                   findings  code load finished 2026-11-14T16:35:21Z, 51 commits; 1 commits: unapproved 1; see Branch List (Data-Viewer)
Control Change (CM-System)                  done      controlled from 2026-10-29, by ProjectLead
Control Change (Data-Viewer)                done      controlled from 2026-03-22, by cm-chief
```

The example has two repositories' rows. `cm change list` showed each repository's list under a line with its name and its integration branch, such as `Data-Viewer (Data-Viewer-Dev)`, and exited 1 for the commits that need a person.

The code load read each repository, as in `Read: commit in CM-System 13, pull_request in CM-System 12, commit in Route-Planner 52`, and so on for the other two. The tag load read `tag in CM-System 1, tag in Route-Planner 19, tag in Data-Viewer 22, tag in Workflow-Control 17`, refused zero tags, and exited 0.

The table of `Workflow-Control` was then taken out of the system's settings file and written again from Settings File Tables. The code load before it read three repositories, and the load after it read the fourth too. The `Data-Viewer` table was given the branching lines of the example above, and the code load read each release branch the server has.

```text
Read: commit in CM-System 13, pull_request in CM-System 12, commit in Route-Planner 52, pull_request in Route-Planner 30, commit in Data-Viewer 52, pull_request in Data-Viewer 33, commit in Workflow-Control 37, pull_request in Workflow-Control 21, commit on test 41, pull_request on test 0, commit on release/1.0 41, ...
New: commit 4, pull_request 5, pull_request_work_item 4, pull_request_vote 5, pull_request_commit 13
```

The tag load refused zero tags and exited 0. Server Setup's project setup read each row `present` and exited 0. The policy check read the policies of `main`, `test`, and `release/*` `present`. It also read a `Gate step on` row for each release branch. Two branches made before the pipeline file lacked it, and their rows read `absent`, so the check exited 1 in both runs.

```text
Data-Viewer       Gate step on release/2.0                   present  Data-Viewer pull request build, /cm-pipeline.yml
Data-Viewer       Gate step on release/3.1                   absent   no /cm-pipeline.yml on release/3.1
Data-Viewer       Gate step on test                          present  Data-Viewer pull request build, /cm-pipeline.yml
```

`cm record manual` filled the manual again from the kit's clone, and its last line named the folder it wrote.

```text
Folder: C:\cm\projects\cm-workspace\output\manual
```

`cm change list` then showed the list of each of the four repositories. The branching lines were taken out of the system's settings file again after the run.

## Check

`cm change list` shows each repository's list under a line with its name and its integration branch. `cm pipeline policies` exits 0 once each row of each repository reads `present`.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file names the repository <repository> twice` | The file has more than one table for the repository, or tables whose names differ only in capital letters | Keep one table for the repository |
| `Settings file names no repository <repository>; list it under code.repositories, or under repositories in the split layout's settings.toml` | A command's `--repository` names a repository that lacks a table in the settings file | Add the table, or correct the name |
| `Settings file code.clone <clone-folder> is not a Git repository` | The folder the `clones` line names lacks a clone | Make the clone. See Repository Clone |
| A row of a repository reads `absent` in the policy check | The repository's pipeline or a policy of its branch is not made yet | Make the pipeline. See [Pipelines](Pipelines.md). Then run `cm pipeline policies --write` |
| `cm change list` shows a repository's commits with no control change | That repository's integration branch waits for its control change | Record it with `--repository`. See Control Change on [Governance](../User-Guide/cm-kit/Governance.md). |
