# Kit Upgrades

Bring the kits and ATC up to a later version. Alpha builds the new wheels and tries them in the test area. Bravo installs them from its wheel folder. The configuration management lead or the pipeline engineer does this.

## Schedule

Upgrade after a new kit version. Upgrade the agent's kit before a decisions file that closes a release reaches the integration branch, since an earlier kit cannot read the file's newer entries.

## Steps

### Bring The Repositories Up To Date (A)

Pull each kit's clone and the additions' clone, and build CMDB-kit's new wheel into `<cmdb-wheel-folder>`. For CMDB-kit, see CMDB-kit's manual, page Install The Kit From A Wheel Folder, under Check, where it gives the update. For the commands, see [Install The Kit From A Folder](../Tasks/Install-The-Kit-From-A-Folder.md), under Update The Kit.

### Rebuild ATC And The Additions (A)

Build what changed in ATC and the additions. For the commands, see [Try A Change In The Test Area](../Tasks/Try-A-Change-In-The-Test-Area.md), under Build ATC In The Test Area.

### Build The New Kit Wheels (A)

Build each kit's new wheel. For the commands, see [Try A Change In The Test Area](../Tasks/Try-A-Change-In-The-Test-Area.md), under Build The Kit Wheel.

### Try The New Wheels In The Test Area (A)

Put the new wheels in the test area, and run the test builds. For the commands, see [Try A Change In The Test Area](../Tasks/Try-A-Change-In-The-Test-Area.md), under Run The Test Builds.

### Give The Wheels To The System (A)

Copy the wheels to the system's wheel folders and the agent, once the test builds pass. For the commands, see [Try A Change In The Test Area](../Tasks/Try-A-Change-In-The-Test-Area.md), under Give The Wheels To The System.

### Bring The New Wheels To Bravo (B)

Bring the wheels the test builds passed into Bravo, each kit's and ATC's, as Closed Network Files gives under Move The Files To Bravo. For the commands, see [Request And Record A Transfer](../Tasks/Request-And-Record-A-Transfer.md).

### Install The Later Wheels (A/B)

Install each later wheel over the one you have, cm-kit's as the page below gives, and CMDB-kit's into `<cmdb-env>` with `--force-reinstall --no-deps`, as CMDB-kit's manual, page Install The Kit From A Wheel Folder, gives under Check. For the commands, see [Apply A Model Change](../Tasks/Apply-A-Model-Change.md).

### Add The Tables cm-kit's Store Lacks (A/B)

Add the tables of the record types the store lacks. For the commands, see [Apply A Model Change](../Tasks/Apply-A-Model-Change.md).

### Read cm-kit's Status (A/B)

Read the store's status. For the commands, see [Apply A Model Change](../Tasks/Apply-A-Model-Change.md).

### Build The CM Tables The Model Adds (A/B)

Create the CM tables a later model adds. For the commands, see CMDB-kit's manual, page Build The CM Tables, under Apply.

### Move The Pipeline To The New ATC Build (B)

Move the pull request build to the new build of ATC. Bravo has no clone of the additions, so start at Put The New Build On The Agent, with the wheels Bravo received. For the commands, see [Run ATC In The Pull Request Build](../Tasks/Run-ATC-In-The-Pull-Request-Build.md), under Move The Pipeline To A New Build.
