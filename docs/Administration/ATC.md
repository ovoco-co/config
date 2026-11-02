# ATC

Set ATC up in each domain. Alpha runs ATC's change request converter and model pull. Bravo runs ATC in each build and stores its evidence. The pipeline engineer does this once for each repository, and each developer sets ATC up on a workstation.

## Steps

### Make A Feature And A Branch For ATC (A/B)

Make the Feature and the branch the ATC configuration comes in on. For the commands, see [Make A Feature And A Branch For A Setup Change](../Tasks/Make-A-Feature-And-A-Branch-For-A-Setup-Change.md).

### Make The ATC Folders (A/B)

Make the folders ATC reads. For the commands, see [Add ATC To A Repository](../Tasks/Add-ATC-To-A-Repository.md).

### Write The ATC Configuration (A/B)

Write `atc_config.yaml` at the top of the clone. For the commands, see [Add ATC To A Repository](../Tasks/Add-ATC-To-A-Repository.md).

### Run ATC By Hand (A/B)

Run `pre_build` and `post_build` once by hand, and read their results. For the commands, see [Add ATC To A Repository](../Tasks/Add-ATC-To-A-Repository.md).

### Add The Output Folder To The Ignore File (A/B)

Add ATC's output folder to the repository's `.gitignore` file. For the commands, see [Add ATC To A Repository](../Tasks/Add-ATC-To-A-Repository.md).

### Check The Configuration (A/B)

Check the configuration with ATC's `validate`, which runs first in each pipeline. For the commands, see [Add ATC To A Repository](../Tasks/Add-ATC-To-A-Repository.md).

### Bring The Configuration In By A Pull Request (A/B)

Commit `atc_config.yaml` and the folders, and bring them in by a pull request. For the commands, see [Add ATC To A Repository](../Tasks/Add-ATC-To-A-Repository.md).

### Run The Change Request Converter (A)

Write the requirement files from the change request export. For the commands, see [Write Requirement Files From A Change Request Export](../Tasks/Write-Requirement-Files-From-A-Change-Request-Export.md).

### Run The Model Pull (A)

Pull the model ATC reads. No kit page has these commands.

### Make The Evidence Store's Folder (B)

Make the evidence store, and give the agent's account write access to it. For the commands, see [Run ATC In The Pull Request Build](../Tasks/Run-ATC-In-The-Pull-Request-Build.md).

### Add ATC To The Pull Request Build (B)

Add ATC's steps and the kit's steps to the pull request build. For the commands, see [Run ATC In The Pull Request Build](../Tasks/Run-ATC-In-The-Pull-Request-Build.md).

### Set The Quality Gate Thresholds (B)

Set each quality gate's starting threshold from the first build's figures. No kit page has these commands.

### Collect ATC's Runs (B)

Add the `atc` section to the settings file, and collect the run records. For the commands, see [Use ATC With The Kit](../Tasks/Use-ATC-With-The-Kit.md).

### Set Up ATC On A Workstation (B)

Install ATC in a developer's clone, and the check that runs before each commit. For the commands, see [Set Up ATC On Your Workstation](../Tasks/Set-Up-ATC-On-Your-Workstation.md).
