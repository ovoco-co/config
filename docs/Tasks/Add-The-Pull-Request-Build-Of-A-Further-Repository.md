# Add The Pull Request Build Of A Further Repository

Give a further repository a pull request build of its own, so each pull request into its integration branch is linked to its Feature and its merges pass the gate. A further repository is one the team keeps beside the code repository, such as a second product's code, which the settings file names in its `code.repositories` section. The pipeline engineer does this once for each further repository, after the code repository's build is set up.

The further repository has its own pipeline file, its own pipeline on the server, and its own branch policies. Its clone has a copy of the same settings file the code repository's clone has. In a build, the server names the repository it checked out, and the kit's link step and gate read that repository and its integration branch. Where the repository runs ATC, it has its own ATC configuration and its own ATC runs, and the evidence store keeps them apart from the code repository's.

## Prerequisites

- The code repository's pull request build, from [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) or [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md).
- An agent pool the project can use, `<agent-pool>`, whose agents have the kit's wheel folder, as that page needed. The further repository's pool can differ from the code repository's. A further repository that does not run ATC can use a Linux or a Windows pool, with the pipeline file's form for that pool's operating system. The build's token is the same as the code repository's.
- The further repository on the server, with its integration branch, `<further-branch>`. `<further-repository>` is the repository's name as Repos on the server shows it.
- A clone of the further repository on your computer. [Make A Feature And A Branch For A Setup Change](Make-A-Feature-And-A-Branch-For-A-Setup-Change.md) says how to make one. `<further-clone-folder>` is its folder.
- For a repository that is to run ATC, its `atc_config.yaml`, from [Add ATC To A Repository](Add-ATC-To-A-Repository.md), done in the further repository's clone.
- The name the further repository's pipeline is to have, such as `<further-repository> pull request build`. It is `<further-pipeline>` on this page, and has to differ from the name on the settings file's `build` line.

## Steps

### Name The Further Repository

Open your own copy of the settings file in a text editor, in your workspace folder. Name the further repository and its integration branch in the `code.repositories` section, and its pipeline in the `policies.builds` section. Where the file lacks a section, add it: `code.repositories` below the `code` section's lines, and `policies.builds` below the `policies` section's lines and its `policies.required_reviewers` sections. Save the file. [Settings File](../Reference/Settings-File.md) gives each section's lines.

```toml
[code.repositories]
"<further-repository>" = "<further-branch>"

[policies.builds]
"<further-repository>" = "<further-pipeline>"
```

### Read The Further Branch Policies

Check that the kit reads the further repository's branch on the server. Run this in your workspace folder.

PowerShell:

```powershell
cm pipeline policies
```

Bash:

```bash
cm pipeline policies
```

The table has rows for the further repository after the code repository's. Each of its rows reads `absent`, since its branch has no policies yet, and its row `Build <further-pipeline>` names the pipeline the kit is to make. The command exits 1. Make The Pipeline adds the policies. A message `Repository <further-repository> has no branch <further-branch>` means a name differs from the server's. Correct it in the settings file and run the command again.

### Start The Setup Change

Make a Feature for this work and a branch named by its id, as [Make A Feature And A Branch For A Setup Change](Make-A-Feature-And-A-Branch-For-A-Setup-Change.md) gives. On that page, use the further repository's clone, `<further-clone-folder>`, and its integration branch, `<further-branch>`, in place of the code repository's. Come back here with the terminal in the further repository's clone, on the branch `<id>`.

### Write The Pipeline File

Put the pipeline file at the top of the clone. For the kit's pipeline alone, follow Write The Pipeline File and Replace The Placeholders on [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md). For a repository that runs ATC, follow [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md) from Find The Additions Folder to Add A Test Step, in this clone. Under Copy The Definition, skip the Feature and the branch, which you made here, and copy the definition alone. Under Edit The Definition, give the `atcVenv` variable a folder named by the further repository, so its ATC environment is apart from the code repository's on the agent. The evidence store of Make The Evidence Store Folder serves this repository too. Then come back here.

### Copy The Settings File

Copy your settings file into the top of the clone, beside the pipeline file, and delete the lines that are paths on your own computer, as Copy The Settings File on [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) gives. The copy is the same as the code repository's copy, once that one has this page's lines too.

PowerShell:

```powershell
Copy-Item <workspace-folder>\settings.toml .
```

Bash:

```bash
cp <workspace-folder>/settings.toml .
```

### Make The Pipeline

Bring the pipeline file and `settings.toml` in by a pull request and make the pipeline, as [Require The Pipeline On Pull Requests](Require-The-Pipeline-On-Pull-Requests.md) gives. Under that page's Read The Planned Pipeline and Make The Pipeline, add `--repository <further-repository>` to the command, so the kit reads the file on your branch of the further repository and makes the pipeline under `<further-pipeline>`.

PowerShell:

```powershell
cm pipeline create --repository <further-repository> --branch <id> --file <pipeline-file> --write
```

Bash:

```bash
cm pipeline create --repository <further-repository> --branch <id> --file <pipeline-file> --write
```

Under that page's Require The Pipeline On The Branch, the kit adds the Build policy on the further repository's integration branch with `<further-pipeline>`. Under its Open The Pull Request, open it into `<further-branch>`.

### Bring The Settings To The Code Repository

Bring the settings file's new lines into the code repository's copy, so the two copies stay the same. Make a Feature and a branch named by its id in the code repository's clone, as [Make A Feature And A Branch For A Setup Change](Make-A-Feature-And-A-Branch-For-A-Setup-Change.md) gives. Copy your settings file into the top of that clone, as Copy The Settings File gives. Then save the file on the branch, send the branch, and open the pull request into the integration branch, as [Require The Pipeline On Pull Requests](Require-The-Pipeline-On-Pull-Requests.md) gives under Send The Branch To The Server and Open The Pull Request, with `settings.toml` alone in place of the pipeline file.

### Read The Control Decisions

Read whether the further repository's integration branch has a control day, a control commit, or accepted commits.

PowerShell:

```powershell
cm governance control --repository <further-repository>
cm governance settled --repository <further-repository>
```

Bash:

```bash
cm governance control --repository <further-repository>
cm governance settled --repository <further-repository>
```

Where they print `No control change is recorded for <further-branch>` and `No commit on <further-branch> is accepted`, the builds need no decisions file yet, and this page is done. Otherwise give the builds the decisions file, as the Further Repositories section of [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives.

## Check

The further repository's pull request build has a step named `Link the pull request to its change`, whose log has a line like `Pull request 412 linked to 377 (Feature)`, with the pull request's id and the Feature's id, `<id>`. Run the policy check in your workspace folder.

PowerShell:

```powershell
cm pipeline policies
```

Bash:

```bash
cm pipeline policies
```

The further repository's row `Build <further-pipeline>` reads `present`. The code repository's rows read as before, and its builds link and judge as before.

Each command that takes `--repository` reads the further repository with it, and the code repository without it. [Settings File](../Reference/Settings-File.md) lists which commands read which repositories.

## Failures

| Problem | Cause | Fix |
| --- | --- | --- |
| `Settings file names no repository <further-repository>; give code.repository or a name under code.repositories` in the build | The clone's `settings.toml` lacks the further repository's line, or names it with another spelling | Copy the settings file again, as Copy The Settings File gives, and bring it in by a pull request |
| `Settings file policies.builds names the repository <further-repository>, which neither code section names` | The repository is named under `policies.builds` and not under `code.repositories`, or with another spelling | Name it under both, as Name The Further Repository gives |
| `Repository <further-repository> has no branch <further-branch>` | The branch's name differs from the server's | Copy the name from the branch list under Repos, then Branches |
| The further repository's row `Build <pipeline>` reads `not stated`, naming the code repository's pipeline | The code repository's Build policy covers this branch too, such as one set on every repository of the project | Have the project administrator limit that policy to the code repository's branch, on the Policies page of the further repository's branch |
| The further repository's build stops at the gate with `is not on <further-branch> in the store` | The build's commit is not on the further repository's integration branch, such as a build started by hand from another branch | Start the build from the pull request's page, or from `<further-branch>` |
| `refused the credential (401)` in the further repository's build | Its pipeline has no `cm-token` variable | Add the variable, as [Require The Pipeline On Pull Requests](Require-The-Pipeline-On-Pull-Requests.md) gives under Give The Pipeline The Build Token |
