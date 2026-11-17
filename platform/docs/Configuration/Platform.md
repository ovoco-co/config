# Platform

Give the platform module the two Systems and the authorities in the app's settings file, and the folder of the platform's records in the platform repository's own file. The configuration management lead writes the app's section. The platform team writes the repository's section, through its own pull request. After this page, `cm platform list` and `cm platform show` read the platform's baselines. See [Platform Baselines](../User-Guide/Platform/Platform-Baselines.md).

## Platform Section

Add the section `[platform]` to the app's settings file, `settings.toml`. Each line is required.

```toml
[platform]
fielded_system = "<fielded-system>"
lab_system = "<lab-system>"
ccb = "<program-ccb>"
chief_engineer = "<chief-engineer>"
issm = "<issm>"
isso = "<isso>"
```

| Line | Value |
| --- | --- |
| `fielded_system` | The Name of the System record whose baselines are fielded baselines |
| `lab_system` | The Name of the System record whose baselines are lab baselines. It differs from the fielded one |
| `ccb` | The program office's change board, which approves a Class I change |
| `chief_engineer` | The program office's chief engineer, who concurs with a Class II change |
| `issm` | The lab's information system security manager, who approves a lab change within the accreditation |
| `isso` | The lab's information system security officer, who approves a lab change under delegated authority |

`cm settings check` reads the section with the package installed. Without the package, the kit refuses the section as one it does not know.

## Repository Section

The platform repository is one of the app's repositories. Add it to the app's `repositories` section, with its project and its integration branch, by the settings repository's pull request. See Repositories In The Settings File on [Workspaces](../Installation/Workspaces.md).

```toml
[repositories.<platform-repository>]
project = "<project>"
integration_branch = "<integration-branch>"
```

The platform team then writes the repository's own `cm-repository.toml` at the top of its integration branch, through its own pull request. It needs the folder of the platform's CMDB-kit records, relative to the top of the repository, and a policy for the integration branch and for the feature branches, as each repository's file has. See Repository File on [Repositories](Repositories.md).

```toml
[platform]
data_folder = "<data-folder>"

[branch_policies."<integration-branch>"]
work = "The platform's records: its Systems, its baselines, and the versions they list."
changes = "By pull request, with the board decision that approved the baseline."
owner = "The platform team lead."
takes_from = ["[0-9]*-*"]
sends_to = []
retires = "When the platform retires."

[branch_policies."[0-9]*-*"]
work = "One change to the platform's records, named by its work item."
changes = "Any commit by the platform team member who owns the change."
owner = "The platform team member who owns the change."
takes_from = ["<integration-branch>"]
sends_to = ["<integration-branch>"]
retires = "When its pull request completes."
```

## Check

`cm settings check` reports no fault in either section.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file: platform.<line> is missing` | The app's section lacks a line | Add the line |
| `Settings file: platform.fielded_system and platform.lab_system name one System` | Both kinds name the same System | Name the lab's own System on `lab_system` |
| `cm-repository.toml of <repository>: platform.data_folder has to be relative to the top of the repository` | The data folder is written from the drive or the root | Write it from the top of the repository, such as `cmdb` |
| `cm-repository.toml of <platform-repository> has no policy for its integration branch` | The repository's file lacks the integration branch's policy | Add the `branch_policies` table. See Repository Section |
| `cm-repository.toml of <platform-repository> has no policy for its feature branches` | The repository's file lacks the feature branches' policy | Add it. See Repository Section |
| `Settings file has no section platform` | The package is not installed where `cm` runs | Install it. See Platform Module on [Kits](../Installation/Kits.md) |
