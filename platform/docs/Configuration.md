# Configuration

Give the package the two Systems and the authorities in the app's settings file, and the folder of the platform's records in the platform repository's own file. The configuration management lead writes the app's section. The platform team writes the repository's section, through its own pull request.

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

Add the section `[platform]` to the platform repository's `cm-repository.toml`, with the folder of the platform's CMDB-kit records, relative to the top of the repository.

```toml
[platform]
data_folder = "<data-folder>"
```

## Check

`cm settings check` reports no fault in either section.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file: platform.<line> is missing` | The app's section lacks a line | Add the line |
| `Settings file: platform.fielded_system and platform.lab_system name one System` | Both kinds name the same System | Name the lab's own System on `lab_system` |
| `cm-repository.toml of <repository>: platform.data_folder has to be relative to the top of the repository` | The data folder is written from the drive or the root | Write it from the top of the repository, such as `cmdb` |
| `Settings file has no section platform` | The package is not installed where `cm` runs | Install it. See Package Install on [Installation](Installation.md) |
