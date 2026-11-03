# Closed Network Files

Gather in Alpha the installers, the wheel folders, and the tools Bravo installs, and bring them into Bravo, where no computer reaches the internet. Bravo installs each program, kit, and tool from these files alone. The configuration management lead gathers the files, the data transfer agent moves them, and the receiver on Bravo checks them.

## Steps

### Gather The Installers (A)

Download the Python installer at the version ATC's wheel folder is built for, and the Git for Windows installer. ATC's folder fits only the Python version its packages were downloaded for, so the two go together. For the commands, see [Set Up A Windows Computer](../Tasks/Set-Up-A-Windows-Computer.md), under Programs.

### Build The Kits' Wheel Folder (A)

Build cm-kit's wheel folder, with its wheel and the wheel of `python-tds`. For the commands, see [Build The Kit Wheel Folder](../Tasks/Build-The-Kit-Wheel-Folder.md).

### Build CMDB-kit's Wheel Folder (A)

Build CMDB-kit's wheel folder, `<cmdb-wheel-folder>`, with its wheel and the wheel of `python-tds`. The wheel contains the kit's model. For the commands, see CMDB-kit's manual, page Install The Kit From A Wheel Folder, from Build The Wheel to Download The Dependency. For the commands, see [Build The Kit Wheel Folder](../Tasks/Build-The-Kit-Wheel-Folder.md).

### Build ATC's Wheel Folder (A)

Build ATC's wheel folder for Windows and Bravo's Python version, with ATC's release and build wheels, the additions, `pre-commit`, and each package they need, and try it with no package index. For the commands, see [Install ATC With The Additions](../Tasks/Install-ATC-With-The-Additions.md), under Make The Wheel Folder.

### Download The Agent Package (A)

Download the build agent's package for Windows, at version 3.232.1 or later, which the bill of materials task needs. For the commands, see [Set Up A Build Agent](../Tasks/Set-Up-A-Build-Agent.md), under Get The Agent Package.

### Download The SBOM Tool (A)

Download Microsoft's `sbom-tool` program for Windows, which the media build runs to write the bill of materials. For the commands, see [Record The Software Bill Of Materials](../Tasks/Record-The-Software-Bill-Of-Materials.md), under Place The SBOM Tool On The Agent.

### Download The SBOM Extension (A)

Download the SBOM Tool extension's `.vsix` file, which Bravo's server installs by upload. For the commands, see [Record The Software Bill Of Materials](../Tasks/Record-The-Software-Bill-Of-Materials.md).

### Move The Files To Bravo (A/B)

Move the files as a transfer. The first transfer brings the kits themselves, so the receiving network checks it as the page gives under First Transfer To A Network. For the commands, see [Request And Record A Transfer](../Tasks/Request-And-Record-A-Transfer.md).

### Put The Zarf Package On The Machine (B)

Put the Zarf package, from which Bravo installs ATC, on the computer. The configuration management lead names what is in the package. No kit page has these commands.
