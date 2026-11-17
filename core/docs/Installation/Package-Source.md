# Package Source

Learn where the kits' Python packages come from, and check that a wheel folder has what an install needs. A wheel folder is a folder of wheel files, the files Python installs a package from. The configuration management lead or the pipeline engineer reads this page before [Kits](Kits.md), and comes back to it when a folder lacks a package. After this page, you know which folder each install reads, and you can prove a folder is complete before an install or a transfer.

Before Kits, read Wheel Folders and do Package Index. A wheel folder is absent until Kits builds it. Do Dependencies and Folder Check on a folder after its build.

## Wheel Folders

The wheel folders are the one source of packages for the kits. An install reads a wheel folder and no other place. The install commands of this manual say so to `pip`, the program that installs Python packages, with two options. `--no-index` tells `pip` to ask no package index. `--find-links` names the folder `pip` reads in its place.

| Folder | Wheels in it | Installs that read it |
| --- | --- | --- |
| `<wheel-folder>` | cm-kit's wheel, and the wheels of the packages cm-kit needs | Your cm-kit environment, and the builds' step `Install the kit from the wheel folder` |
| `<cmdb-wheel-folder>` | CMDB-kit's wheel, and the wheels of the same packages | Your CMDB-kit environment |
| `<atc-wheel-folder>` | ATC's wheels, the additions' wheel, and the wheels of the packages they need | ATC's environment, and the ATC pipeline's install step |

A package gets into a folder on Alpha alone, by a build or a download. See [Kits](Kits.md). Bravo has no package index, so its folders arrive by a recorded transfer. See [Closed Network](Closed-Network.md).

List a folder to see its wheels, once [Kits](Kits.md) has built it.

PowerShell:

```powershell
Get-ChildItem <wheel-folder> -Name
```

Git Bash:

```bash
ls <wheel-folder>
```

The list has the kit's own wheel, such as `cm_kit-0.2.0-py3-none-any.whl`, and one wheel for each package the kit needs. A name that ends in `none-any.whl` installs on any computer. A name with `win_amd64` in it installs on 64-bit Windows alone. A name with a tag such as `cp314` in it installs with that Python version alone, which for `cp314` is Python 3.14.

## Package Index

Do this on Alpha.

A package index is a server that `pip` downloads packages from. Only the builds and the downloads of [Kits](Kits.md) ask one. Where Alpha reaches the internet, `pip` asks the Python project's index and you set no value. Where Alpha reaches an index of its own, each of those commands takes `--index-url <index-address>`. `<index-address>` is the address of that index, which the person who runs it gives you.

Read whether this computer's `pip` settings name an index already.

PowerShell:

```powershell
py -m pip config list
```

Git Bash:

```bash
py -m pip config list
```

The command shows no line where no setting names an index. A line that starts `global.index-url` gives the index `pip` asks when a command names none. A line that starts `:env:.index-url` comes from the variable `PIP_INDEX_URL`, and `:env:.cert` from `PIP_CERT`.

## Dependencies

Do this on Alpha.

A kit's wheel names the packages the kit needs, and each of those names the packages it needs in turn. Download them from the wheel itself, so the folder gets the packages this version of the kit names. The command reads the kit's wheel in the folder and saves each package's wheel beside it. `--find-links` lets pip take `kit-core` from the folder, since no package index offers it. `<version>` is the version in the name of the kit's wheel you install, such as `0.4.0`. A folder keeps the wheels of earlier versions after an upgrade, and the command takes one wheel alone. `--only-binary=:all:` takes wheels alone, since a source package would need a compiler on the computer that installs it.

PowerShell:

```powershell
py -m pip download --only-binary=:all: --find-links <wheel-folder> --dest <wheel-folder> <wheel-folder>\cm_kit-<version>-py3-none-any.whl
```

Git Bash:

```bash
py -m pip download --only-binary=:all: --find-links <wheel-folder> --dest <wheel-folder> <wheel-folder>/cm_kit-<version>-py3-none-any.whl
```

The last line starts `Successfully downloaded` and names the kit with each package it needs, such as `cm-kit kit-core pyOpenSSL cryptography cffi pycparser python-tds`. The command shows `File was already downloaded` for a wheel the folder had. For CMDB-kit, give `<cmdb-wheel-folder>` and `cmdb_kit-<version>-py3-none-any.whl`. ATC's folder has a download of its own. See Packages on [Kits](Kits.md).

### Index Of Its Own

Where Alpha reaches an index of its own, add `--index-url <index-address>` to the download. `<index-address>` ends in `/simple/`. An index with an `https` address proves who it is with a certificate. `pip` trusts it where the authority that signed that certificate is in Windows' trusted root authorities. Where the authority is the company's own and Windows lacks it, add `--cert <certificate-file>` too. `<certificate-file>` is the authority's certificate as a file in PEM form. See Trusted Certificate on [Server Connection](../Troubleshooting/Server-Connection.md).

PowerShell:

```powershell
py -m pip download --only-binary=:all: --dest <wheel-folder> --index-url <index-address> --cert <certificate-file> <wheel-folder>\cm_kit-<version>-py3-none-any.whl
```

Git Bash:

```bash
py -m pip download --only-binary=:all: --dest <wheel-folder> --index-url <index-address> --cert <certificate-file> <wheel-folder>/cm_kit-<version>-py3-none-any.whl
```

The first line is `Looking in indexes:` and the index's address. A package the folder lacks gets a line that starts `Downloading`, and a package it has gets `File was already downloaded`. The last line starts `Successfully downloaded`. Leave `--cert` out where Windows trusts the index already. With `--cert`, `pip` trusts that authority and the authorities Windows trusts.

A variable can name the index and the certificate for each command of the window. Set `PIP_INDEX_URL` to `<index-address>` and `PIP_CERT` to `<certificate-file>`. `py -m pip config list` then shows them on the lines `:env:.index-url` and `:env:.cert`.

The download takes the wheels for this computer's Python version. A folder for a computer with another version gets a second download for that version. See Kit Wheel Folders And Manuals on [Closed Network](Closed-Network.md).

## Folder Check

Check that a folder is complete before an install reads it, and before a transfer moves it. With `--dry-run` the command installs no package. It works out the install from the folder alone and shows what it would install. It reaches no network, so it gives the same result on Bravo.

PowerShell:

```powershell
py -m pip install --dry-run --ignore-installed --no-index --find-links <wheel-folder> cm-kit
py -m pip install --dry-run --ignore-installed --no-index --find-links <cmdb-wheel-folder> cmdb-kit
```

Git Bash:

```bash
py -m pip install --dry-run --ignore-installed --no-index --find-links <wheel-folder> cm-kit
py -m pip install --dry-run --ignore-installed --no-index --find-links <cmdb-wheel-folder> cmdb-kit
```

Each command's last line starts `Would install` and names the kit with each package it needs.

```text
Would install cffi-2.1.1 cm-kit-0.12.5 cryptography-50.0.2 kit-core-0.5.0 pyOpenSSL-26.4.0 pycparser-3.12 python-tds-1.17.1
```

A folder that lacks a package ends with `No matching distribution found for` and the package's name. Download the package under Dependencies, and check again.

### Other Python Version

Check a folder for a computer with another Python version, such as Bravo's, from this computer. `<python-version>` is that computer's version, such as `3.14`.

PowerShell:

```powershell
py -m pip install --dry-run --ignore-installed --no-index --find-links <wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: cm-kit
```

Git Bash:

```bash
py -m pip install --dry-run --ignore-installed --no-index --find-links <wheel-folder> --platform win_amd64 --python-version <python-version> --implementation cp --only-binary=:all: cm-kit
```

The last line starts `Would install` where the folder serves that version. A folder made for another version ends with `No matching distribution found for cffi`. For ATC's folder, see Trial Without An Index on [Kits](Kits.md).

## Examples

On the development computer, the system's wheel folders kept the wheels of each version of the kits the system installed. `Get-ChildItem C:\cm\kits\cm-wheels -Name` listed four of cm-kit's.

```text
cffi-2.1.1-cp314-cp314-win_amd64.whl
cm_kit-0.1.0-py3-none-any.whl
cm_kit-0.2.0-py3-none-any.whl
cm_kit-0.2.1-py3-none-any.whl
cm_kit-0.4.0-py3-none-any.whl
cryptography-50.0.2-cp311-abi3-win_amd64.whl
pycparser-3.12-py3-none-any.whl
pyopenssl-26.4.0-py3-none-any.whl
python_tds-1.17.1-py3-none-any.whl
```

`py -m pip config list` showed no line. The download of Dependencies, given the four wheels by `cm_kit-*.whl`, stopped at once.

```text
ERROR: Cannot install cm-kit 0.1.0 (from C:\cm\kits\cm-wheels\cm_kit-0.1.0-py3-none-any.whl) and cm-kit 0.2.0 (from C:\cm\kits\cm-wheels\cm_kit-0.2.0-py3-none-any.whl) because these package versions have conflicting dependencies.
ERROR: ResolutionImpossible: for help visit https://pip.pypa.io/en/latest/topics/dependency-resolution/#dealing-with-dependency-conflicts
```

Given `cm_kit-0.4.0-py3-none-any.whl` alone, it read the folder and saved no file, since the folder had each wheel.

```text
Processing c:\cm\kits\cm-wheels\cm_kit-0.4.0-py3-none-any.whl
  File was already downloaded c:\cm\kits\cm-wheels\cm_kit-0.4.0-py3-none-any.whl
Collecting python-tds (from cm-kit==0.4.0)
  File was already downloaded c:\cm\kits\cm-wheels\python_tds-1.17.1-py3-none-any.whl
...
Successfully downloaded cm-kit pyOpenSSL cryptography cffi pycparser python-tds
```

Folder Check ended with `Would install` for both folders, and the check at `--python-version 3.14` did too. The check at `--python-version 3.12` ended with `No matching distribution found for cffi>=2.0.0`, since the folder's `cffi` wheel is for Python 3.14 alone.

```text
Would install cffi-2.1.1 cm-kit-0.4.0 cryptography-50.0.2 pyOpenSSL-26.4.0 pycparser-3.12 python-tds-1.17.1
Would install cffi-2.1.1 cmdb-kit-0.3.0 cryptography-50.0.2 pyOpenSSL-26.4.0 pycparser-3.12 python-tds-1.17.1
```

On Nov 17, 2026, with cm-kit 0.12.5 and CMDB-kit 0.3.5 in the folders, Folder Check in PowerShell named `kit-core` among cm-kit's packages.

```text
Would install cffi-2.1.1 cm-kit-0.12.5 cryptography-50.0.2 kit-core-0.5.0 pyOpenSSL-26.4.0 pycparser-3.12 python-tds-1.17.1
Would install cffi-2.1.1 cmdb-kit-0.3.5 cryptography-50.0.2 pyOpenSSL-26.4.0 pycparser-3.12 python-tds-1.17.1
```

The same download and checks in Git Bash gave the same last lines.

Index Of Its Own ran against the Python project's index at `https://pypi.org/simple/`, which stood in for an index of the company's own. The download without `--cert` read the index, since Windows trusts its authority. With `--cert` naming a PEM file of that authority, the download gave the same lines.

```text
Looking in indexes: https://pypi.org/simple/
Processing c:\cm\kits\cm-wheels\cm_kit-0.4.0-py3-none-any.whl
  File was already downloaded c:\cm\kits\cm-wheels\cm_kit-0.4.0-py3-none-any.whl
Collecting python-tds (from cm-kit==0.4.0)
  File was already downloaded c:\cm\kits\cm-wheels\python_tds-1.17.1-py3-none-any.whl
...
Successfully downloaded cm-kit pyOpenSSL cryptography cffi pycparser python-tds
```

With `--cert` naming another authority's file, the download still read the index with `200`, since `pip` keeps the authorities Windows trusts. With `PIP_INDEX_URL` and `PIP_CERT` set in the window, `py -m pip config list` showed the variables.

```text
:env:.cert='C:\\Users\\<windows-account>\\AppData\\Local\\Temp\\index-authority.pem'
:env:.index-url='https://pypi.org/simple/'
```

The Bash block in Git Bash showed `Looking in indexes: https://pypi.org/simple/` first and `Successfully downloaded` last.

## Check

`pip install --dry-run` with `--no-index` ends with `Would install` for cm-kit's folder and for CMDB-kit's folder, on Alpha. The same check ends with `Would install` at Bravo's Python version for each folder a transfer moves.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `No matching distribution found for cm-kit`, from the folder check | The folder lacks the kit's own wheel, or the folder's name is mistyped | List the folder. Build the wheel into it. See [Kits](Kits.md). |
| `No matching distribution found for cffi`, or for another package | The folder lacks that package's wheel, or has it for another Python version | Download the packages under Dependencies, at the version of the computer that installs |
| `Could not find a version that satisfies the requirement`, from a download | The computer reaches no package index, or the index lacks the package | Add `--index-url <index-address>`, or ask the person who runs the index for the package |
| `There was a problem confirming the ssl certificate`, then `terminated in a root certificate which is not trusted` | Windows lacks the authority that signed the index's certificate | Add `--cert <certificate-file>`. See Index Of Its Own |
| `ProxyError('Cannot connect to proxy.'`, then `No matching distribution found` | The proxy variables name a proxy that does not answer, or the index is out of reach | Correct `HTTPS_PROXY`, or set `NO_PROXY` to the index's server. See Proxy on [Server Connection](../Troubleshooting/Server-Connection.md) |
| `Cannot install cm-kit`, then two versions, then `conflicting dependencies`, and `ResolutionImpossible`, from a download | The command named more than one of the kit's wheels, as `cm_kit-*.whl` does in a folder that keeps earlier versions | Name the one wheel, with its version |
| `WARNING: Location`, then the folder, then `is ignored` | The folder after `--find-links` is mistyped, or Kits has not built it yet | Correct the folder in the command, or build the folder. See [Kits](Kits.md). |
| `Cannot find path`, or `No such file or directory`, from the list | The folder is mistyped, or Kits has not built it yet | Correct the folder, or build it. See [Kits](Kits.md). |
