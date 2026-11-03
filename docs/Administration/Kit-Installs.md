# Kit Installs

Install cm-kit, CMDB-kit, and ATC with its additions. Alpha builds the wheels from the clones and installs from its wheel folder. Bravo installs the kits and the additions from a wheel folder, and ATC from its Zarf package. The configuration management lead or the pipeline engineer does this once on each computer that runs the kits.

## Steps

### Build cm-kit's Wheel (A)

Build cm-kit's wheel from its clone. For the commands, see [Build The Kit Wheel Folder](../Tasks/Build-The-Kit-Wheel-Folder.md).

### Build CMDB-kit's Wheel (A)

Build CMDB-kit's wheel from its clone into `<cmdb-wheel-folder>`, and download the wheel of `python-tds` beside it. For the commands, see CMDB-kit's manual, page Install The Kit From A Wheel Folder, under Build The Wheel.

### Make The Kits' Wheel Folder (A)

Make the folder of the wheels, `C:\cm\kits`, which has a folder for each kit's wheels apart from ATC's. For the commands, see [Set Up The System](../Tasks/Set-Up-The-System.md), under Make The Folders.

### Copy The Kits' Wheels To The Wheel Folder (A)

Copy cm-kit's wheel into its wheel folder. CMDB-kit's wheel is built into its own wheel folder, `<cmdb-wheel-folder>`. For CMDB-kit, see CMDB-kit's manual, page Install The Kit From A Wheel Folder, under Build The Wheel. For the commands, see [Build The Kit Wheel Folder](../Tasks/Build-The-Kit-Wheel-Folder.md).

### Download The Python TDS Wheel (A)

Download the wheel of `python-tds`, which both kits use to reach SQL Server, into the kits' wheel folder. For the commands, see [Build The Kit Wheel Folder](../Tasks/Build-The-Kit-Wheel-Folder.md).

### Make The Build Environment (A)

Make the Python environment the additions' clone builds ATC's wheels in. For the commands, see [Install ATC With The Additions](../Tasks/Install-ATC-With-The-Additions.md), under Make The Wheel Folder.

### Build The ATC Wheels (A)

Build ATC's release wheels and its build wheels into ATC's wheel folder, which is separate from the kits'. For the commands, see [Install ATC With The Additions](../Tasks/Install-ATC-With-The-Additions.md), under Make The Wheel Folder.

### Build The Additions Wheel (A)

Build the wheel of the additions into ATC's wheel folder. For the commands, see [Install ATC With The Additions](../Tasks/Install-ATC-With-The-Additions.md), under Make The Wheel Folder.

### Download ATC's Packages (A)

Download the packages ATC needs into ATC's wheel folder, so it installs with no package index. For the commands, see [Install ATC With The Additions](../Tasks/Install-ATC-With-The-Additions.md), under Make The Wheel Folder.

### Check ATC's Wheel Folder Installs Offline (A)

Check that ATC's wheel folder installs with no package index. For the commands, see [Install ATC With The Additions](../Tasks/Install-ATC-With-The-Additions.md), under Make The Wheel Folder.

### Make cm-kit's Environment (A/B)

Make the virtual environment cm-kit installs into. For the commands, see [Install The Kit From A Folder](../Tasks/Install-The-Kit-From-A-Folder.md).

### Install cm-kit From The Wheel Folder (A/B)

Install cm-kit from the wheel folder, with no package index. For the commands, see [Install The Kit From A Folder](../Tasks/Install-The-Kit-From-A-Folder.md).

### Activate cm-kit's Environment (A/B)

Activate the environment in the terminal you work in. For the commands, see [Install The Kit From A Folder](../Tasks/Install-The-Kit-From-A-Folder.md), under Later Terminals.

### Make CMDB-kit's Environment (A/B)

Make CMDB-kit's virtual environment in `<cmdb-env>`, a folder of its own beside cm-kit's `<kit-env>`, as Set Up The System lists under Folder Layout. The command takes the full path, so run it from any folder. For the commands, see CMDB-kit's manual, page Install The Kit From A Wheel Folder, under Make The Environment.

### Install CMDB-kit From The Wheel Folder (A/B)

Install CMDB-kit from `<cmdb-wheel-folder>` into `<cmdb-env>`, with no package index. For the commands, see CMDB-kit's manual, page Install The Kit From A Wheel Folder, under Install From The Wheel Folder.

### Put CMDB-kit's Command On The Path (A/B)

Put the `cmdb` command on the terminal's path by activating `<cmdb-env>`, then move to CMDB-kit's workspace folder, `<cmdb-workspace-folder>`, before you run `cmdb`. For the commands, see CMDB-kit's manual, page Open A Terminal For The Kit, under Make The Command Available.

### Install ATC And The Additions (A)

Install ATC's release, your build, and the additions from the wheel folder. For the commands, see [Install ATC With The Additions](../Tasks/Install-ATC-With-The-Additions.md), under Install.

### Install ATC From The Zarf Package (B)

Install ATC from its Zarf package. The configuration management lead names what is in the package and which build of ATC it is, and whether the additions' wheel folder from Closed Network Files has `pre-commit` and the packages ATC needs. No kit page has these commands.

### Install The Additions From The Wheel Folder (B)

Install the additions over ATC from the wheel folder. For the commands, see [Install ATC With The Additions](../Tasks/Install-ATC-With-The-Additions.md), under Install.

### Check Each Install (A/B)

Check that `cm`, `cmdb`, and `atc` each print their version or help. For ATC, see [Install ATC With The Additions](../Tasks/Install-ATC-With-The-Additions.md), under Install. For CMDB-kit, see CMDB-kit's manual, page Install The Kit From A Wheel Folder, under Check. For the commands, see [Install The Kit From A Folder](../Tasks/Install-The-Kit-From-A-Folder.md).
