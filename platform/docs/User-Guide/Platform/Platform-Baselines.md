# Platform Baselines

List the platform baselines and show what each contains. The platform maintainer and the configuration management lead read them, and an auditor reads them for a review. Each baseline is a CMDB-kit Baseline record whose product is the fielded System or the lab System that the Platform Section names. A fielded baseline is the equipment configured for the customer's sites, and the program office approves its changes by engineering change proposal. A lab baseline is the development lab's equipment, and the program's own change board approves its changes.

## Before You Begin

- cm-kit and cm-kit-platform installed. See Platform Module on [Kits](../../Installation/Kits.md).
- The Platform Section in the app's settings file. See [Platform](../../Configuration/Platform.md).
- The folder of the platform's CMDB-kit records, such as the data folder of a clone of the platform repository.
- A personal access token with Code (Read) in `CM_TOKEN`, since the kit reads each repository's file from the server.

## Baseline List

List the platform baselines, a row for each. A row gives the baseline's kind, fielded or lab, and whether it is a new baseline or a change to one. It also gives the baseline's state and its version. `<platform-records-folder>` is the folder of the records.

PowerShell:

```powershell
cm platform list --from <platform-records-folder>
cm platform list --from <platform-records-folder> --kind lab
```

Git Bash:

```bash
cm platform list --from <platform-records-folder>
cm platform list --from <platform-records-folder> --kind lab
```

The kit prints a row for each platform baseline, fielded ones first. A baseline that names another in `supersedes` reads `out-of-band`, and each other reads `quarterly`. A Baseline of another product is left out.

## Baseline Contents

Show one platform baseline. `<platform-baseline>` is the baseline's Name.

PowerShell:

```powershell
cm platform show <platform-baseline> --from <platform-records-folder>
```

Git Bash:

```bash
cm platform show <platform-baseline> --from <platform-records-folder>
```

The kit prints the baseline's kind, its state, and its version. It then prints the install procedures it names among its documents, and each member with the software it is a version of and its version number. The last line names the board decision that approved it, or `none recorded`.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `The settings file has no platform section` | The app's settings file lacks the Platform Section | Add it. See Platform Section on [Platform](../../Configuration/Platform.md) |
| `<platform-baseline> is no platform baseline in` and the folder | The Name is of no Baseline of the fielded or the lab System | Check the Name with `cm platform list` |
| `No folder of records:` and the folder | The folder given to `--from` is absent | Give the folder of the records |
