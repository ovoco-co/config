# Repositories

Give each of the team's repositories the same setup, so the kit reads each one the same way. A team that keeps each version line of its product in a repository of its own has several repositories. Each one gets a table in the settings file, an integration branch with a name of its own, a clone, a pull request pipeline, and its own policies and decisions. The configuration management lead does this with the project administrator and the pipeline engineer, after [Server Project](Server-Project.md), and again when the team adds a repository.

A team with one repository has one table, which `cm record start` wrote, and skips this page.

## Before You Begin

- A terminal in cm-kit's workspace, with your token set. See [Workspaces](../Installation/Workspaces.md) and [Tokens](../Installation/Tokens.md).
- The name of each repository, as Repos on the server shows it.
- The integration branch of each repository, which is the branch its pull requests complete into, and its release branch where it has one.
- A clone of each repository. See Repositories under Clones on [Computer](../Installation/Computer.md).

## Values

| Placeholder | Value |
| --- | --- |
| `<default-repository>` | The repository a command reads where you name none |
| `<repository>` | Each other repository, with one table for each |
| `<integration-branch>` | The repository's integration branch, with a name no other repository's branch has |
| `<release-branch>` | The branch the repository's final and maintenance releases are tagged on, where it has one |
| `<clone-folder>` | The folder of the repository's clone on this computer |
| `<pipeline>` | The name of the repository's pull request pipeline, as it is or as it will be |

## Settings File Tables

Open `<workspace-folder>\settings.toml`, and give each repository a table under `code.repositories`, with the same lines in each. The table's name is the repository's name in quotation marks. The `default` line of the `code` section names the repository a command reads where you name none.

```toml
[code]
default = "<default-repository>"

[code.repositories."<default-repository>"]
integration_branch = "<integration-branch>"
clone = "<clone-folder>"
build = "<pipeline>"

[code.repositories."<repository>"]
integration_branch = "<integration-branch>"
release_branch = "<release-branch>"
clone = "<clone-folder>"
build = "<pipeline>"
```

Write a clone's folder with forward slashes, as in `C:/cm/projects/<repository>`. Give each repository an integration branch with a name of its own, since the store keeps a branch's decisions under the branch's name. Where a repository's changes have their own approvers, such as the product owner of one version line, add an `approvers` line to its table, with the names as the server shows them. Without the line, the `approvers` line of the `work_tracking` section applies. Where a repository runs no ATC, add `atc = false` to its table, and the unit test audit asks no ATC run of its pull requests. Code Repositories Section on [Settings File](../Reference/Settings-File.md) gives each line, and the repositories each command reads.

Then load the code and the tags, which read each repository.

PowerShell:

```powershell
cm record load code
cm record load tags
```

Bash:

```bash
cm record load code
cm record load tags
```

The kit prints each load's report. A tag name that two repositories have is refused, and the store stays as it was, so give each repository's tags names of their own, such as names with the product and the version in them.

## Server Setup

Run the project setup and the policy check again. Each reads every repository the settings file names: the setup gives each one its permissions, and the policy check reads each one's integration branch with its own pipeline. The first command of each pair reads the server, and the second adds what is missing.

PowerShell:

```powershell
cm project setup
cm project setup --write
cm pipeline policies
cm pipeline policies --write
```

Bash:

```bash
cm project setup
cm project setup --write
cm pipeline policies
cm pipeline policies --write
```

The Repository permissions table of the setup has rows for each repository. The policy check has a row for each policy of each repository's integration branch. A repository whose pipeline is not made yet reads `absent` on its build row until [Pipelines](Pipelines.md) makes it. A repository whose table has no `build` line reads `absent` on its `Build` row and its `Gate step` row, with `no build line in the repository's table`. The check with `--write` adds no build policy for it. Add the line, then run the check again. See Project Setup and Policies on [Server Project](Server-Project.md) for each row.

## Filled Copy For Each Repository

Fill the manual again. The filled copy has the default repository's values, and each other repository gets a whole copy of its own, with that repository's values in place.

PowerShell:

```powershell
cm record manual <kit-repository>\docs
```

Bash:

```bash
cm record manual <kit-repository>/docs
```

The last line of the report is `Each repository's copy:`, with the folder of each other repository's copy, `output\manual\repositories\<repository>`. Follow a page that is done once for each repository in that repository's copy.

## Work For Each Repository

The table names the work that is done once for each repository, and the page that has it.

| Work | Page | For a repository after the default |
| --- | --- | --- |
| The pull request build, its pipeline, and its branch policy | [Pipelines](Pipelines.md), from Feature And Branch to Pull Request Pipeline | Follow the page in the repository's filled copy. `cm pipeline create` takes `--repository <repository>` |
| The pull request templates | Pull Request Templates on Pipelines | The templates go in the repository's own default branch |
| ATC, where the repository runs it | [ATC](ATC.md) | Follow the page in the repository's filled copy |
| The control change of its integration branch | Control Change on [Governance](../User-Guide/Governance.md) | Give `--repository <repository>`, since a command that records reads one repository |
| The decisions file its builds read | Decisions File on Pipelines | `cm governance decisions --repository <repository>` writes the file under `output\decisions\<repository>` |
| The media build, where its releases are built into media | Media Build on Pipelines | The pipeline takes `--repository <repository>` and its own name |

The commands that read, such as `cm change list` and `cm record resume`, read each repository with no option.

## Check

`cm record resume` shows each branch step once for each repository, with the repository's name after the step, such as `Control Change (<repository>)`. `cm change list` prints each repository's list under a line with its name and its integration branch. `cm pipeline policies` exits 0 once each row of each repository reads `present`.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file names the repository <repository> twice` | The file has more than one table for the repository, or tables whose names differ only in capital letters | Keep one table for the repository |
| `Settings file names the integration branch <integration-branch> twice; give each repository a branch of its own` | Two repositories name the same integration branch | Give each repository's integration branch a name of its own on the server, and write it in its table |
| `Settings file names no repository <repository>; list it under code.repositories` | A command's `--repository` names a repository with no table | Add the table, or correct the name |
| A row of a repository reads `absent` in the policy check | The repository's pipeline or a policy of its branch is not made yet | Make the pipeline. See [Pipelines](Pipelines.md). Then run `cm pipeline policies --write` |
| `cm record resume` names a control change for a repository as next | That repository's integration branch has no control change | Record it with `--repository`. See Control Change on [Governance](../User-Guide/Governance.md). |
