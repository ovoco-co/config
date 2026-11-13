# Package Source

Learn where the Python packages of the kits come from, and check that a wheel folder has what an install needs. A wheel folder is a folder of wheel files, the files Python installs a package from. The configuration management lead or the pipeline engineer reads this page before [Kits](Kits.md), and comes back to it when a folder lacks a package. Before Kits, read Wheel Folders and do Package Index. A wheel folder is absent until Kits builds it. Run the list, Dependencies, and Folder Check on a folder after its build.

The `Bash:` blocks are for Git Bash on Windows, where `py` starts Python.

## Wheel Folders

The wheel folders are the one source of packages for the kits. An install reads a wheel folder and no other place. The install commands of this manual say so to `pip`, the program that installs Python packages, with two options. `--no-index` tells `pip` to ask no package index. `--find-links` names the folder `pip` reads in its place.

| Folder | Wheels in it | Installs that read it |
| --- | --- | --- |
| `<wheel-folder>` | cm-kit's wheel, and the wheels of the packages cm-kit needs | Your cm-kit environment, and the builds' step `Install the kit from the wheel folder` |
| `<cmdb-wheel-folder>` | CMDB-kit's wheel, and the wheels of the same packages | Your CMDB-kit environment |
| `<atc-wheel-folder>` | ATC's wheels, the additions' wheel, and the wheels of the packages they need | ATC's environment, and the ATC pipeline's install step |

A package gets into a folder on Alpha alone, by a build or a download. See [Kits](Kits.md). Bravo has no package index, so its folders arrive by a recorded transfer. See [Closed Network](Closed-Network.md). The test area has wheel folders of its own. See [Test Area](Test-Area.md).

List a folder to see its wheels, once [Kits](Kits.md) has built it.

PowerShell:

```powershell
Get-ChildItem <wheel-folder> -Name
```

Bash:

```bash
ls <wheel-folder>
```

The list has the kit's own wheel, such as `cm_kit-0.2.0-py3-none-any.whl`, and one wheel for each package the kit needs. A name that ends in `none-any.whl` installs on any computer. A name with `win_amd64` in it installs on 64-bit Windows alone. A name with a tag such as `cp314` in it installs with that Python version alone, here Python 3.14.

## Package Index

Do this on Alpha.

A package index is a server that `pip` downloads packages from. Only the builds and the downloads of [Kits](Kits.md) ask one. Where Alpha reaches the internet, `pip` asks the Python project's index and you set no value. Where Alpha reaches an index of its own, each of those commands takes `--index-url <index-address>`. `<index-address>` is the address of that index, which the person who runs it gives you.

Read whether this computer's `pip` settings name an index already.

PowerShell:

```powershell
py -m pip config list
```

Bash:

```bash
py -m pip config list
```

The command prints no line where no setting names an index. A line that starts `global.index-url` gives the index `pip` asks when a command names none.

## Dependencies

Do this on Alpha.

A kit's wheel names the packages the kit needs, and each of those names the packages it needs in turn. Download them from the wheel itself, so the folder gets the packages this version of the kit names. The command reads the kit's wheel in the folder and saves each package's wheel beside it. `--only-binary=:all:` takes wheels alone, since a source package would need a compiler on the computer that installs it.

PowerShell:

```powershell
py -m pip download --only-binary=:all: --dest <wheel-folder> (Get-ChildItem <wheel-folder>\cm_kit-*.whl).FullName
```

Bash:

```bash
py -m pip download --only-binary=:all: --dest <wheel-folder> <wheel-folder>/cm_kit-*.whl
```

The last line starts `Successfully downloaded` and names the kit with each package it needs, such as `cm-kit pyOpenSSL cryptography cffi pycparser python-tds`. The command prints `File was already downloaded` for a wheel the folder had. For CMDB-kit, give `<cmdb-wheel-folder>` and `cmdb_kit-*.whl`. ATC's folder has a download of its own. See Packages on [Kits](Kits.md).

The download takes the wheels for this computer's Python version. A folder for a computer with another version gets a second download for that version. See Kit Wheel Folders And Manuals on [Closed Network](Closed-Network.md).

## Folder Check

Check that a folder is complete before an install reads it, and before a transfer moves it. With `--dry-run` the command installs no package. It works out the install from the folder alone and shows what it would install.

PowerShell:

```powershell
py -m pip install --dry-run --ignore-installed --no-index --find-links <wheel-folder> cm-kit
py -m pip install --dry-run --ignore-installed --no-index --find-links <cmdb-wheel-folder> cmdb-kit
```

Bash:

```bash
py -m pip install --dry-run --ignore-installed --no-index --find-links <wheel-folder> cm-kit
py -m pip install --dry-run --ignore-installed --no-index --find-links <cmdb-wheel-folder> cmdb-kit
```

Each command's last line starts `Would install` and names the kit with each package it needs.

```text
Would install cffi-2.1.1 cm-kit-0.2.0 cryptography-50.0.2 pyOpenSSL-26.4.0 pycparser-3.12 python-tds-1.17.1
```

A folder that lacks a package ends with `No matching distribution found for` and the package's name. Download the package under Dependencies, and check again.

### Other Python Version

Check a folder for a computer with another Python version, such as Bravo's, from this computer. `<python-version>` is that computer's version, such as `3.14`.

PowerShell:

```powershell
py -m pip install --dry-run --ignore-installed --no-index --find-links <wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: cm-kit
```

Bash:

```bash
py -m pip install --dry-run --ignore-installed --no-index --find-links <wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: cm-kit
```

The last line starts `Would install` where the folder serves that version. A folder made for another version ends with `No matching distribution found for cffi`. For ATC's folder, see Trial Without An Index on [Kits](Kits.md).

## Check

`pip install --dry-run` with `--no-index` ends with `Would install` for cm-kit's folder and for CMDB-kit's folder, on Alpha. The same check ends with `Would install` at Bravo's Python version for each folder a transfer moves.

## Untested

The download with `--index-url <index-address>`. The downloads of this page ran against the Python project's index. To prove it, run the command of Dependencies on a computer that reaches an index of its own alone.

The folder check on a computer with no network. The checks ran with `--no-index` on a computer that could reach the internet. To prove it, run Folder Check on Bravo after the first transfer.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `No matching distribution found for cm-kit`, from the folder check | The folder lacks the kit's own wheel, or the folder's name is mistyped | List the folder. Build the wheel into it. See [Kits](Kits.md). |
| `No matching distribution found for cffi`, or for another package | The folder lacks that package's wheel, or has it for another Python version | Download the packages under Dependencies, at the version of the computer that installs |
| `Could not find a version that satisfies the requirement`, from a download | The computer reaches no package index, or the index lacks the package | Add `--index-url <index-address>`, or ask the person who runs the index for the package |
| `WARNING: Location`, then the folder, then `is ignored` | The folder after `--find-links` is mistyped, or Kits has not built it yet | Correct the folder in the command, or build the folder. See [Kits](Kits.md). |
| `Cannot find path`, or `No such file or directory`, from the list | The folder is mistyped, or Kits has not built it yet | Correct the folder, or build it. See [Kits](Kits.md). |
