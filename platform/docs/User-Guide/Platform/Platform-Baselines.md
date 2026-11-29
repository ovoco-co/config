# Platform Baselines

List the platform baselines and show what each contains. The platform maintainer and the configuration management lead read them, and an auditor reads them for a review. Each baseline is the CMDB module Baseline record in the CM database, whose product is the fielded System or the lab System that the Platform Section names. A fielded baseline is the equipment configured for the customer's sites, and the program office approves its changes by engineering change proposal. A lab baseline is the development lab's equipment, and the program's own change board approves its changes.

## Before You Begin

- cm-kit and cm-kit-platform installed. See Platform Module on [Kits](../../Installation/Kits.md).
- The Platform Section in the app's settings file. See [Platform](../../Configuration/Platform.md).
- The `warehouse` section of the settings, which names the SQL Server and the CM database. See [Warehouse](../../Configuration/Warehouse.md).
- The platform's records loaded into the CM database, as every CI's are. See Load on Records, in the CMDB module's User Guide.
- A personal access token with Code (Read) in `CM_TOKEN`, since the kit reads each repository's file from the server.

## Baseline List

List the platform baselines, a row for each. A row gives the baseline's kind, fielded or lab, and whether it is a first baseline or a change to one. It also gives the baseline's state and its version.

PowerShell:

```powershell
cm platform list
cm platform list --kind lab
```

Git Bash:

```bash
cm platform list
cm platform list --kind lab
```

The kit reads the Baselines from the CM database and shows a row for each platform baseline, fielded ones first. A baseline that names another in `supersedes` reads `out-of-band`, and each other reads `quarterly`. A Baseline of another product is left out.

## Baseline Contents

Show one platform baseline. `<platform-baseline>` is the baseline's Name.

PowerShell:

```powershell
cm platform show <platform-baseline>
```

Git Bash:

```bash
cm platform show <platform-baseline>
```

The kit shows the baseline's kind, its state, and its version. It then shows the install procedures it names among its documents, and each member with the software it is a version of and its version number. The last line names the board decision that approved it, or `none recorded`.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `The settings file has no platform section` | The app's settings file lacks the Platform Section | Add it. See Platform Section on [Platform](../../Configuration/Platform.md) |
| `Settings file names no warehouse.server`, or the same for `warehouse.cm_database` | The settings file lacks the `warehouse` section, or the section lacks the line | Add it. See [Warehouse](../../Configuration/Warehouse.md) |
| `<platform-baseline> is no platform baseline in the CM database` | The Name differs from each Baseline of the fielded and the lab System | Check the Name with `cm platform list` |
| `Cannot reach`, the CM database, and the server | The server is down, or the sign-in the `warehouse` section names is refused | Check the server and the sign-in. See Troubleshooting on [Warehouse](../../Configuration/Warehouse.md) |
| `cm platform list` shows `No platform baseline` | The platform's records are not loaded into the CM database | Load them. See Load on Records, in the CMDB module's User Guide |
