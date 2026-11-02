# Bring The Decisions To The Builds

Write the governance decisions of the integration branch, and each release's finding records and baseline confirmation, to the file a build reads, and bring the file to the branch with a pull request the chief engineer's group approves. The configuration management lead does this after each decision recorded in the workspace.

| Decision | Recorded as |
| --- | --- |
| A control day, an audited release, or a converted commit | [Record The Control Change](Record-The-Control-Change.md) |
| An acceptance approved, closed, or withdrawn, and a new due day of its corrective action | [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md) |
| A report period approved or withdrawn | [Report For A Set Period](Report-For-A-Set-Period.md) |
| A release closed or its close withdrawn | [Close An Audited Release](Close-An-Audited-Release.md) |

A build has a store of its own, so it reads those decisions only from `cm-decisions.json` at the top of the repository. Until the file is on the integration branch, each build judges the commits as if the decisions were not made.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. The settings file has the `code` section. The command that writes the file needs no token.
- A clone of the repository, for the steps that give the decision to the builds. It is the clone the `clone` line of the settings file's `code` section names. Where there is none, clone as [Server Connection Faults](../Reference/Server-Connection-Faults.md) shows under Token For Git, with the variable the settings file's `token_variable` line names in place of `CM_TOKEN`, and add the `clone` line under the `code` section, such as `clone = "<clone-folder>"`, with the clone's folder.
- The commit check's environment on the path of the terminal you commit from, where the developers installed ATC's commit check in the clone. Git runs `atc-lab` at each commit, also at yours, and the kit's own environment does not have it. [Set Up ATC On Your Workstation](Set-Up-ATC-On-Your-Workstation.md) gives the command under After A Restart.
- The pull request pipeline set up, with `settings.toml` and the pipeline's file on the integration branch, as [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) gives. A build of the integration branch reads both, and the server queues no build of the branch until the pipeline's file is on it.
- The chief engineer's decision recorded in the workspace, with the name of the person who decided.
- The kit's wheel on each build agent at the version that reads each entry the file has. A build with an earlier kit reads no acceptance's disposition, report period, or closed release, so it stops where the lead's kit would pass. Put the wheel in the agent's wheel folder first, as [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) gives under Update The Kit.

## Steps

### Make The Feature And The Branch

Make the Feature and the branch for the kit's own files, as [Make A Feature And A Branch For A Setup Change](Make-A-Feature-And-A-Branch-For-A-Setup-Change.md) gives, with a title such as `Keep the kit's own files in <repository>`. The product owner approves the Feature once, and each later decisions file uses it again, on a new branch named by its id. Make the branch from the integration branch as the server has it now, so the next steps compare your file with the file the builds read.

For a later decisions file, the branch of an earlier one may still be on the server and in your clone. Delete it on the server first, under Repos, then Branches, then the three dots beside it. Then fetch, and make your clone's branch of that name again from the integration branch. `<work-item>` is the Feature's id.

PowerShell:

```powershell
git fetch origin
git switch -C <work-item> origin/<integration-branch>
```

Bash:

```bash
git fetch origin
git switch -C <work-item> origin/<integration-branch>
```

Git prints `Switched to and reset branch` and the name, or `Switched to a new branch` the first time. Where Git cannot sign in to fetch, give it the token as [Server Connection Faults](../Reference/Server-Connection-Faults.md) shows under Token For Git.

### Write The Decisions File

PowerShell:

```powershell
cm governance decisions
```

Bash:

```bash
cm governance decisions
```

The kit writes `output/decisions/decisions.json` and prints its path, then a line that says a build reads the file as `cm-decisions.json` in its workspace folder. For a build, that folder is the top of the repository, which is where Copy The File To The Clone puts the file. The file has the branch's decisions, whose entries [Reports](../Reference/Reports.md) gives under Decisions File.

### Copy The File To The Clone

Copy the file to the top of the clone, beside `settings.toml`, under the name `cm-decisions.json`. The copy replaces a `cm-decisions.json` already there, which the builds read until then and whose decisions your store may lack. Before you copy, compare your file with the clone's. Where the clone's file has a decision your file lacks, record that decision in your workspace from the file's entry, as the page that records it gives, and write the file again. `<clone-folder>` is the folder of the clone.

PowerShell:

```powershell
Copy-Item output\decisions\decisions.json <clone-folder>\cm-decisions.json
```

Bash:

```bash
cp output/decisions/decisions.json <clone-folder>/cm-decisions.json
```

### Commit And Push The File

`<work-item>` is the Feature's id, which is the branch's name.

PowerShell:

```powershell
git add cm-decisions.json
git commit -m "Bring the governance decisions to the builds"
git log -1
git push -u origin <work-item>
```

Bash:

```bash
git add cm-decisions.json
git commit -m "Bring the governance decisions to the builds"
git log -1
git push -u origin <work-item>
```

`git log -1` shows your commit. Where the clone's commit check printed `Failed` or ``Executable `atc-lab` not found``, Git made no commit, and the Failures table gives the fix. A branch pushed with no commit of its own can still be made a pull request and completed, and that pull request then reads `no commit brought` in each later unit test audit.

Where Git cannot sign in to push, give it the token as [Server Connection Faults](../Reference/Server-Connection-Faults.md) shows under Token For Git.

Where the server refuses the push with `TF402455`, a blocking policy covers every branch of the repository, and the Failures table of [Branch And Open A Pull Request That Traces](Branch-And-Open-A-Pull-Request-That-Traces.md) gives the cause. Push the file on a branch of another name, and link the pull request to the Feature yourself, as [Link A Pull Request By Hand](Link-A-Pull-Request-By-Hand.md) shows.

### Open The Pull Request

Open the pull request from the branch into the integration branch, as [Branch And Open A Pull Request That Traces](Branch-And-Open-A-Pull-Request-That-Traces.md) shows under Start The Pull Request. The server adds the reviewers its policies require. The team lead and a project lead vote on it from accounts other than yours, like any other. Where the branch has the required reviewer for the decisions file, the server lists `<decision-group>` as a required reviewer too, and a member of that group votes. That vote is the server's record of the decision.

### Complete The Pull Request

Once the votes and the build pass, complete the pull request yourself with a squash merge, as the team completes each pull request it opens. In the box that opens, clear Complete associated work items after merging, so the Feature stays approved for the next decisions file. The box keeps the choice made last.

## Further Repositories

For a further repository's integration branch, which the settings file names in its `code.repositories` section, work in a clone of that repository, `<further-clone-folder>`. Where you have none, clone it as the Prerequisites give for the code repository; the settings file names no clone of a further repository. Make a Feature of its own for its kit files, such as `Keep the kit's own files in <further-repository>`, and its branch, under Make The Feature And The Branch, from `origin/<further-branch>`. Add `--repository <further-repository>` to the command under Write The Decisions File. The kit writes the file under `output/decisions/<further-repository>`, so the code repository's file stays as it is. Under Copy The File To The Clone, copy that file to the top of the further repository's clone, `<further-clone-folder>`.

PowerShell:

```powershell
cm governance decisions --repository <further-repository>
Copy-Item output\decisions\<further-repository>\decisions.json <further-clone-folder>\cm-decisions.json
```

Bash:

```bash
cm governance decisions --repository <further-repository>
cp output/decisions/<further-repository>/decisions.json <further-clone-folder>/cm-decisions.json
```

Open the pull request into `<further-branch>`. The further repository's builds read the file as their own branch's, and refuse the code repository's file with `is not a decisions file for <further-branch>`.

## Check

Have the build engineer queue the pipeline on the integration branch after the pull request with the file is completed, as [Act On A Stopped Build](Act-On-A-Stopped-Build.md) gives under Queue A Build Of A Commit. The gate step's log prints `Decisions:` with the file's name, then the branch's policy in effect, one line each: `Control`, `Report period`, `Closed release`, and `Acceptances`. They read as `cm governance control` reads them in your workspace. The gate judges the commit being built and the commits beneath it by those decisions.

Where the log prints the decisions on the line `Decisions:` alone, ending with a count of accepted commits, the agent's kit is older than the file: it reads no acceptance's disposition, report period, or closed release. Put the kit's wheel on the agent, as the Prerequisites give, and queue the build again.

The file replaces the decisions in the store of the folder the gate runs in, so a build with the file has the same control point, acceptances, report period, and closed releases as the lead's store.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `is not a decisions file for <integration-branch>` in a build's log | The `cm-decisions.json` in the repository was edited by hand, or was written for another branch | Write the file again with `cm governance decisions` and bring it to the branch |
| `names no workspace, so an earlier version of the kit wrote it` | The `cm-decisions.json` in the repository was written by an earlier version of the kit | Write the file again with `cm governance decisions` and bring it to the branch |
| `is a decisions file for workspace <workspace-name>, network <network>; this folder is` another | The `cm-decisions.json` was written in another workspace folder, such as the folder of another project, or on another network | Write the file in the project's own workspace folder and bring it to the branch |
| ``Executable `atc-lab` not found``, under each check of the commit | Git ran the clone's commit check from a terminal whose path lacks the check's environment. The kit's environment is another one | Go to the top of the clone and set the path, as [Set Up ATC On Your Workstation](Set-Up-ATC-On-Your-Workstation.md) gives under After A Restart, then commit again |
| `no commit brought` in the unit test audit | The branch was pushed before the commit was made, and the pull request was completed. The server completed it with no merge commit and left the integration branch as it was | The row stays in each later audit. Write the pull request's entry in `review-notes.md`, as [Run The Unit Test Audit](Run-The-Unit-Test-Audit.md) gives under Completed Without Review, then commit the file and open a pull request again |
| `File /<pipeline-file> not found in repository` when a build is queued | The pipeline's file is not on the branch the build runs on, so the pipeline setup is not complete | Complete the pull request that brings the pipeline's file, as [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) gives, then queue the build again |
| `accepts commit <commit> under acceptance <acceptance-id>, which is proposed` in a build's log | The file was edited by hand, or written before the approval | Record the approval, write the file again, and bring it to the branch |
| `gives report period <acceptance-id>, which is proposed` in a build's log | The same, for a report period | The same |
| `Closed release <tag>:` in a build's log | The closed release's commit left the branch, or its tag moved | Follow [Close An Audited Release](Close-An-Audited-Release.md) under Failures |
| A reviewer sees `VS800075` and cannot vote | The reviewer's account has no access to the project. A member of a group such as `<decision-group>` also needs the project's Contributors group | Add the account to the project's Contributors group, as [Set Up The Project On The Server](Set-Up-The-Project-On-The-Server.md) gives under Add The People To The Groups |
