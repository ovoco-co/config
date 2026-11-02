# Pipelines

Make the pipelines each domain runs. Alpha runs the loads and the reports. Bravo runs the pull request builds, the gate, and the release checks. The pipeline engineer does this once for each repository, and the configuration management lead brings the decisions to the builds.

## Steps

### Make A Feature And A Branch (A/B)

Make the Feature and the branch for the setup change. For the commands, see [Make A Feature And A Branch For A Setup Change](../Tasks/Make-A-Feature-And-A-Branch-For-A-Setup-Change.md).

### Compare With The Repository's Files (A/B)

Read the pipeline file and settings file the repository already has, so the next steps keep their lines. No kit page has these commands.

### Write The Pipeline File (A/B)

Write the pipeline file at the top of the clone. For a repository that runs ATC, write it from [Run ATC In The Pull Request Build](../Tasks/Run-ATC-In-The-Pull-Request-Build.md) in place of the page below. For the commands, see [Set Up The Pull Request Build](../Tasks/Set-Up-The-Pull-Request-Build.md).

### Copy The Settings File To The Clone (A/B)

Copy the settings file beside the pipeline file, keeping the lines the repository's copy has that yours lacks. For the commands, see [Set Up The Pull Request Build](../Tasks/Set-Up-The-Pull-Request-Build.md).

### Push The Branch (A/B)

Commit the pipeline file and the settings file on your branch, and push it. For the commands, see [Require The Pipeline On Pull Requests](../Tasks/Require-The-Pipeline-On-Pull-Requests.md).

### Make The Pipeline And Give It The Pool (A/B)

Make the pipeline from the file on your branch, and let it run on the agent pool. For the commands, see [Require The Pipeline On Pull Requests](../Tasks/Require-The-Pipeline-On-Pull-Requests.md).

### Give The Pipeline The Build's Token (A/B)

Give the pipeline the token it signs in with. For the commands, see [Require The Pipeline On Pull Requests](../Tasks/Require-The-Pipeline-On-Pull-Requests.md).

### Require The Pipeline On Pull Requests (B)

Have the server run the pipeline on each pull request into the integration branch. For the commands, see [Require The Pipeline On Pull Requests](../Tasks/Require-The-Pipeline-On-Pull-Requests.md).

### Bring The Files In By A Pull Request (A/B)

Open the pull request that brings the pipeline file and the settings file in. For the commands, see [Require The Pipeline On Pull Requests](../Tasks/Require-The-Pipeline-On-Pull-Requests.md).

### Add The Pull Request Templates (B)

Put the definition of done in each new pull request, after the pull request build. For the commands, see [Add The Pull Request Templates](../Tasks/Add-The-Pull-Request-Templates.md).

### Make The Load Pipeline (A)

Make the pipeline that runs the loads in order. No kit page has these commands.

### Make The Report Pipelines (A)

Make a pipeline for each report, with its values as parameters. No kit page has these commands.

### Add The Deployment Gate (B)

Stop a build of a commit with no approved change behind it. For the commands, see [Add The Deployment Gate To A Pipeline](../Tasks/Add-The-Deployment-Gate-To-A-Pipeline.md).

### Add The Release Check To The Media Build (B)

Stop a media build while the release may not ship. For the commands, see [Add The Release Check To A Media Build](../Tasks/Add-The-Release-Check-To-A-Media-Build.md).

### Add The Bill Of Materials To The Media Build (B)

Install the SBOM Tool extension from the `.vsix` file Closed Network Files brought in, by upload on the server, and add its task to the media build, leaving out the inputs that reach the internet. For the commands, see [Record The Software Bill Of Materials](../Tasks/Record-The-Software-Bill-Of-Materials.md).

### Bring The Decisions To The Builds (B)

Write the decisions file and bring it to the integration branch. For the commands, see [Bring The Decisions To The Builds](../Tasks/Bring-The-Decisions-To-The-Builds.md).

### Add A Further Repository's Build (B)

Give each further repository its own pull request build, and check its policies. For the commands, see [Add The Pull Request Build Of A Further Repository](../Tasks/Add-The-Pull-Request-Build-Of-A-Further-Repository.md).
