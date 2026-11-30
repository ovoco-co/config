# Platform

Give the platform module the two Systems and the authorities in the app's settings file. The configuration management lead writes the section. After this page, `cm platform list` and `cm platform show` read the platform's baselines from the CM database. See [Platform Baselines](../User-Guide/Platform/Platform-Baselines.md).

The platform's records are CMDB records in the CM database, as every CI's are. A platform baseline is a Baseline record whose product is the fielded or the lab System. The platform team keeps its records through its workbook, and the lead loads them. See Workbooks and Records, in the CMDB module's User Guide.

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
| `fielded_system` | The Name of the System record whose baselines are fielded baselines, as its records in the CM database have it. The software list's reader names each release from it |
| `lab_system` | The Name of the System record whose baselines are lab baselines. It differs from the fielded one |
| `ccb` | The program office's change board, which approves a Class I change |
| `chief_engineer` | The program office's chief engineer, who concurs with a Class II change |
| `issm` | The lab's information system security manager, who approves a lab change within the accreditation |
| `isso` | The lab's information system security officer, who approves a lab change under delegated authority |

Commit the section, and each change to it, by a Configuration Change. `<files>` is `settings.toml`. See Configuration Change on [Workspaces](../Installation/Workspaces.md).

`cm settings check` reads the section with the package installed. On a computer where `cm-kit-platform` is not installed, `cm` refuses the section with `Settings file has no section platform`.

## Check

`cm settings check` shows `No fault: each repository's settings agree with the app's`, and exits 0.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file: platform.<line> is missing` | The section lacks a line | Add the line |
| `Settings file: platform.fielded_system and platform.lab_system name one System` | Both kinds name the same System | Name the lab's own System on `lab_system` |
| `Settings file has no section platform` | The package is not installed where `cm` runs | Install it. See Platform Module on [Kits](../Installation/Kits.md) |
| `Retired section`, from `cm settings check`, on a repository's `[platform]` section | A repository's `cm-repository.toml` has the `[platform]` section a lower version of the package read | Take the section out by a pull request. The kit reads past it until then |
