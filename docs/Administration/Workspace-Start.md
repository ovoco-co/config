# Workspace Start

Make each kit's workspace folder and write its settings file. Each command takes your values in place of its placeholders. The configuration management lead does this once on each computer that runs the kits.

## Steps

### Start cm-kit's Workspace (A/B)

Make cm-kit's workspace folder, its settings file, and its store with `cm record start`. Where the clone's default branch is not the integration branch, give `--integration-branch` with the integration branch's name. For the commands, see [Set Up The Settings File](../Tasks/Set-Up-The-Settings-File.md), under Start The Workspace.

### Start CMDB-kit's Workspace (A/B)

Make CMDB-kit's workspace folder with `cmdb start`. Where CMDB-kit is installed from a wheel, give `--model` with the model folder of the kit's clone. For the commands, see CMDB-kit's manual, page Start The Workspace, under Start The Folder.

### Check CMDB-kit's Settings File (A/B)

Check that CMDB-kit's settings file has its sign-in, port, and data lines. For the commands, see CMDB-kit's manual, page Set Up The Settings File, under File.
