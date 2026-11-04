# Build The Kit Wheel Folder

Make the wheel folder, which is the folder the kit installs from. It has the kit's own wheel and the wheel of the one package the kit installs with. The configuration management lead does this on the computer that has the kit's repository and an internet connection. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) covers the install. This folder is the kit's alone. ATC's wheel folder is another, which [Install ATC With The Additions](Install-ATC-With-The-Additions.md) makes.

## Prerequisites

- A copy of the kit's repository on the computer.
- Python 3.12 or later on the computer.
- An internet connection, or a package index the computer can reach. The build downloads `setuptools`, the tool that makes the wheel, and Download The TDS Client Wheel fetches the wheel the kit installs with.

## Steps

### Go To The Repository

Go to the repository. `<kit-repository>` is the folder your copy of the repository is in.

PowerShell:

```powershell
cd <kit-repository>
```

Bash:

```bash
cd <kit-repository>
```

### Build The Wheel

Build the wheel. Where the computer reaches a package index of your organization and not the internet, add `--index-url <index-address>` to this command and to the command under Download The TDS Client Wheel, where `<index-address>` is the address of that index.

PowerShell:

```powershell
py -m pip wheel . --no-deps --wheel-dir dist
```

Bash:

```bash
python3 -m pip wheel . --no-deps --wheel-dir dist
```

The output has the line `Successfully built cm-kit` at or near its end. The wheel is in the `dist` folder, named `cm_kit-<version>-py3-none-any.whl`, where `<version>` is the kit's version. The build leaves `build` and `cm_kit.egg-info` beside it in the repository's folder, which you can delete, or build from a copy of the repository.

### Copy The Wheel

Copy the wheel to the wheel folder. `<wheel-folder>` is that folder, on this computer or on a drive you take to the other one.

PowerShell:

```powershell
Copy-Item dist\cm_kit-*.whl <wheel-folder>
```

Bash:

```bash
cp dist/cm_kit-*.whl <wheel-folder>
```

### Download The TDS Client Wheel

Download the wheel of `python-tds`, the client the warehouse commands reach SQL Server with. It is the one package the kit installs with, and its one wheel installs on Windows and on Linux. `--only-binary=:all:` asks for a wheel that is already built.

PowerShell:

```powershell
py -m pip download python-tds --only-binary=:all: --dest <wheel-folder>
```

Bash:

```bash
python3 -m pip download python-tds --only-binary=:all: --dest <wheel-folder>
```

The output ends with the line `Successfully downloaded python-tds`.

## Check

List the wheel folder.

PowerShell:

```powershell
Get-ChildItem <wheel-folder>
```

Bash:

```bash
ls <wheel-folder>
```

The folder has the kit's wheel, `cm_kit-<version>-py3-none-any.whl`, and the wheel of `python-tds`, whose name starts with `python_tds` and ends in `py3-none-any.whl`. A wheel whose name ends in `none-any.whl` installs on Windows and on Linux.

Build the folder again when the repository changes. A wheel built before a module was added installs a `cm` without that module's commands.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No matching distribution found for setuptools` | The computer cannot reach a package index | Build on a computer with an internet connection. Where you have a package index of your own, add `--index-url` and its address to the build command |
| `Directory '.' is not installable` | The terminal is in another folder than the repository | Go to `<kit-repository>` and run the build again |
| `either --no-deps must be set, or --only-binary=:all: must be set` | A download command lacks `--only-binary=:all:` | Run the download again as Download The TDS Client Wheel gives it |
