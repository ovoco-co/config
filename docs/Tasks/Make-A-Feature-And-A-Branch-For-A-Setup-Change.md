# Make A Feature And A Branch For A Setup Change

Make the Feature and the branch for a change to the team's code repository that sets the repository up, such as adding a pipeline file. [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) and [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md) send you here first, and you go back to them when the branch is made.

A Feature is a work item, which is a record on the server's Boards page that describes one change the team plans to make. The kit counts a commit into the code repository as approved only where it traces to a Feature the product owner has approved. A setup change is a change to the repository too, so it needs a Feature of its own. A branch keeps your change apart from the team's work until a pull request brings it in, and naming the branch by the Feature's id tells the pipeline which Feature the change is for.

## Prerequisites

- An account on the server that can make work items in the project.
- A clone of the team's code repository on your computer. A clone is a copy of the repository that Git keeps in step with the server. The code repository is the one on the `repository` line of the settings file's `code` section, written `<repository>` on this page, and `<clone-folder>` is the clone's folder. Where you have no clone yet, open the repository on the server under Repos, select Clone, copy the address it shows, and run `git clone` with that address in the folder you want the clone under. Where Git cannot sign in with your Windows account, give it a personal access token in a header, as [Server Connection Faults](../Reference/Server-Connection-Faults.md) gives under Token For Git.
- The name of the integration branch, the branch the team's pull requests complete into, written `<integration-branch>`. It is on the `integration_branch` line of the settings file's `code` section.

## Steps

### Open A Blank Feature

In a browser, open the project on the server, select Boards, then Work items. Select New Work Item, then Feature. A blank Feature opens.

### Type The Title

In the Title box, type what the change is, such as `Run the kit in the pull request build`.

### Type The Description

In the Description box, type what the change adds, such as `Adds cm-pipeline.yml and settings.toml at the top of <repository>, so the kit checks each pull request.`, with your repository's name. The product owner reads this description to decide whether to approve the change.

### Save The Feature

Select Save. The server gives the Feature a number, shown beside its title. That number is the Feature's id, written `<id>` on this page and on the page that sent you here.

### Ask For Approval

Send the product owner the Feature's id and ask them to approve it. To approve, the product owner opens the Feature and changes its State box to `Approved`, or to the state your team uses for an approval, then selects Save. You can go on before then. Until the approval, the kit reads the change as `unapproved`. The product owner's account needs to be in the project's Contributors group to open the Feature.

### Make The Branch

Open a terminal in the clone's folder, fetch the server's branches, and make a branch named by the Feature's id from the integration branch. Where Git cannot sign in with your Windows account, first make `$pair` as [Server Connection Faults](../Reference/Server-Connection-Faults.md) gives under Token For Git, then write `git -c http.extraHeader="Authorization: Basic $pair" fetch origin` in place of `git fetch origin`.

PowerShell:

```powershell
cd <clone-folder>
git fetch origin
git checkout -b <id> origin/<integration-branch>
```

Bash:

```bash
cd <clone-folder>
git fetch origin
git checkout -b <id> origin/<integration-branch>
```

## Check

Git prints `Switched to a new branch '<id>'` and `branch '<id>' set up to track 'origin/<integration-branch>'`. `git branch --show-current` prints `<id>`. The Feature's page shows the id and the description you typed. Go back to the page that sent you here.

## Failures

| Problem | Cause | Fix |
| --- | --- | --- |
| `fatal: 'origin/<integration-branch>' is not a commit` | The branch name is spelled another way on the server, or the fetch did not run | Run `git branch -r`, which lists the server's branches, and use the name as it shows it |
| `fatal: a branch named '<id>' already exists` | You made the branch before | Switch to it with `git switch <id>` |
| The product owner sees `VS800075` and cannot open the Feature | The product owner's account has no access to the project | Add the account to the project's Contributors group, as [Set Up The Project On The Server](Set-Up-The-Project-On-The-Server.md) gives under Add The People To The Groups |
| New Work Item offers no Feature | The project's process names its change type another way, such as Change Request | Make the type the settings file's `change_types` line names |
