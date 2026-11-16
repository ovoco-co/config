# Installation

Install cm-kit-platform into cm-kit's environment on each computer of the platform team's network. The configuration management lead does this after cm-kit is installed. See Package Beside cm-kit on Kits, in the Installation part of cm-kit's manual.

## Package Wheel

Build the package's wheel from cm-kit's repository. `<kit-repository>` is the folder of your copy of cm-kit's repository, and `<package-wheel-folder>` is the folder the wheel goes in.

PowerShell:

```powershell
py -m pip wheel --no-deps --wheel-dir <package-wheel-folder> <kit-repository>\platform
```

Git Bash:

```bash
py -m pip wheel --no-deps --wheel-dir <package-wheel-folder> <kit-repository>/platform
```

The command ends with `Successfully built cm-kit-platform`, and the folder has `cm_kit_platform` and its version in a wheel's name.

## Package Install

Install the wheel into cm-kit's environment.

PowerShell:

```powershell
<kit-env>\Scripts\pip install --no-index --find-links <package-wheel-folder> --find-links <wheel-folder> cm-kit-platform
<kit-env>\Scripts\cm --help
```

Git Bash:

```bash
<kit-env>/Scripts/pip install --no-index --find-links <package-wheel-folder> --find-links <wheel-folder> cm-kit-platform
<kit-env>/Scripts/cm --help
```

`cm --help` lists the module `platform` with `cm-kit-platform` and its version, and lists `cm platform list` and `cm platform show` under `commands:`.

## Check

`cm --help` lists the module. On a computer of another network, the package is not installed, and `cm --help` lists no `platform`.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `cm-kit-platform <version> works with cm-kit <range>; this is cm-kit <version>, so cm leaves out its module` | The installed cm-kit is outside the versions the package takes | Install the package's release for your cm-kit, or bring cm-kit to a version the package takes |
| `invalid choice: 'platform'` | The package is not installed in the environment `cm` runs from | Install it there. See Package Install |
