# Bring The Decisions To The Builds

Write the governance decisions of the integration branch, and each release's finding records and baseline confirmation, to the file a build reads, and bring the file to the branch with a pull request the chief engineer's group approves. The configuration management lead does this after each decision recorded in the workspace: a control day or a control commit, as [Record The Control Change](Record-The-Control-Change.md) gives, and an accepted commit or a withdrawn acceptance, as [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md) gives. A build has a store of its own, so it reads those decisions only from `cm-decisions.json` at the top of the repository. Until the file is on the integration branch, each build judges the commits as if the decisions were not made.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. The settings file has the `code` section. The command that writes the file needs no token.
- A clone of the repository, for the steps that give the decision to the builds. It is the clone the `clone` line of the settings file's `code` section names. Where there is none, clone as [Server Connection Faults](../Reference/Server-Connection-Faults.md) shows under Token For Git, with the variable the settings file's `token_variable` line names in place of `CM_TOKEN`, and add the `clone` line under the `code` section, such as `clone = "<clone-folder>"`, with the clone's folder.
- The commit check's environment on the path of the terminal you commit from, where the developers installed ATC's commit check in the clone. Git runs `atc-lab` at each commit, also at yours, and the kit's own environment does not have it. [Set Up ATC On Your Workstation](Set-Up-ATC-On-Your-Workstation.md) gives the command under After A Restart.
- The pull request pipeline set up, with `settings.toml` and the pipeline's file on the integration branch, as [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) gives. A build of the integration branch reads both, and the server queues no build of the branch until the pipeline's file is on it.
- The chief engineer's decision recorded in the workspace, with the name of the person who decided.

## Steps

1. Write the decisions file.

   PowerShell:

   ```powershell
   cm governance decisions
   ```

   Bash:

   ```bash
   cm governance decisions
   ```

   The kit writes `output/decisions/decisions.json` and prints its path, then a line that says a build reads the file as `cm-decisions.json` in its workspace folder. For a build, that folder is the top of the repository, which is where the next step puts the file. The file has the control day, the control commit where one is recorded, and each accepted commit of the integration branch.

2. Copy the file to the top of the clone, beside `settings.toml`, under the name `cm-decisions.json`. The copy replaces a `cm-decisions.json` already there, which the builds read until then and whose decisions your store may lack. Before you copy, compare your file with the clone's. Where the clone's file has a control day, a control commit, or an accepted commit your file lacks, record that decision in your workspace from the file's entry, as the page that records it gives, and write the file again. `<clone-folder>` is the folder of the clone.

   PowerShell:

   ```powershell
   Copy-Item output\decisions\decisions.json <clone-folder>\cm-decisions.json
   ```

   Bash:

   ```bash
   cp output/decisions/decisions.json <clone-folder>/cm-decisions.json
   ```

3. Make the Feature and the branch for the kit's own files, as [Make A Feature And A Branch For A Setup Change](Make-A-Feature-And-A-Branch-For-A-Setup-Change.md) gives, with a title such as `Keep the kit's own files in <repository>`. The product owner approves the Feature once, and each later decisions file uses it again, on a new branch named by its id. Where the server still has the branch of an earlier decisions file, delete it first under Repos, then Branches, then the three dots beside it, so the new branch of the same name can be pushed. Come back here when the branch is made and checked out.

4. Commit the file on that branch and push it. `<work-item>` is the Feature's id, which is the branch's name.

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

   Where the server refuses the push with `TF402455`, a blocking policy covers every branch of the repository, and the Failures table of [Branch And Open A Pull Request That Traces](Branch-And-Open-A-Pull-Request-That-Traces.md) gives the cause. Push the file on a branch of another name, and link the pull request to the Feature yourself, as [Link A Pull Request By Hand](Link-A-Pull-Request-By-Hand.md) shows.

5. Open the pull request from the branch into the integration branch, as [Branch And Open A Pull Request That Traces](Branch-And-Open-A-Pull-Request-That-Traces.md) shows in its step that opens the pull request. The server adds the reviewers its policies require. The team lead and a project lead vote on it from accounts other than yours, like any other. Where the branch has the required reviewer for the decisions file, the server lists `<decision-group>` as a required reviewer too, and a member of that group votes. That vote is the server's record of the decision.

6. Once the votes and the build pass, complete the pull request yourself with a squash merge, as the team completes each pull request it opens. In the box that opens, clear Complete associated work items after merging, so the Feature stays approved for the next decisions file. The box keeps the choice made last.

## Further Repositories

For a further repository's integration branch, which the settings file names in its `code.repositories` section, add `--repository <further-repository>` to the command in the first step. The kit writes the file under `output/decisions/<further-repository>`, so the code repository's file stays as it is. In the second step, copy that file to the top of the further repository's clone, `<further-clone-folder>`.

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

Make the branch in that clone, and open the pull request into `<further-branch>`. The further repository's builds read the file as their own branch's, and refuse the code repository's file with `is not a decisions file for <further-branch>`.

## Check

Have the build engineer queue the pipeline on the integration branch after the pull request with the file is completed, as [Act On A Stopped Build](Act-On-A-Stopped-Build.md) gives under Queue A Build Of A Commit. The gate step's log names the file and the control day it read on the line `Decisions:`, and the gate judges the commit being built and the commits beneath it by those decisions.

A build reads the branch the file names and the decisions it records. Those are the control day, the control commit, and the accepted commits, and the build reads no other entry, as [Reports](../Reference/Reports.md) gives under Accepted Commits. The file replaces the decisions in the store of the folder the gate runs in. It has the control day too, so a build with the file has the same control day as the lead's store.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `is not a decisions file for <integration-branch>` in a build's log | The `cm-decisions.json` in the repository was edited by hand, or was written for another branch | Write the file again with `cm governance decisions` and bring it to the branch |
| `names no workspace, so an earlier version of the kit wrote it` | The `cm-decisions.json` in the repository was written by an earlier version of the kit | Write the file again with `cm governance decisions` and bring it to the branch |
| `is a decisions file for workspace <workspace-name>, network <network>; this folder is` another | The `cm-decisions.json` was written in another workspace folder, such as the folder of another project, or on another network | Write the file in the project's own workspace folder and bring it to the branch |
| ``Executable `atc-lab` not found``, under each check of the commit | Git ran the clone's commit check from a terminal whose path lacks the check's environment. The kit's environment is another one | Go to the top of the clone and set the path, as [Set Up ATC On Your Workstation](Set-Up-ATC-On-Your-Workstation.md) gives under After A Restart, then commit again |
| `no commit brought` in the unit test audit | The branch was pushed before the commit was made, and the pull request was completed. The server completed it with no merge commit and left the integration branch as it was | The row stays in each later audit. Write the pull request's entry in `review-notes.md`, as [Run The Unit Test Audit](Run-The-Unit-Test-Audit.md) gives under Completed Without Review, then commit the file and open a pull request again |
| `File /<pipeline-file> not found in repository` when a build is queued | The pipeline's file is not on the branch the build runs on, so the pipeline setup is not complete | Complete the pull request that brings the pipeline's file, as [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) gives, then queue the build again |
| A reviewer sees `VS800075` and cannot vote | The reviewer's account has no access to the project. A member of a group such as `<decision-group>` also needs the project's Contributors group | Add the account to the project's Contributors group, as [Set Up The Project On The Server](Set-Up-The-Project-On-The-Server.md) gives under Add The People To The Groups |
