# First Change

Take a project from an installed kit to one change that reads `authorized`. The configuration management lead does this once for each project, with the project administrator for the steps on the server. This page gives the order. Each step names the page and the section that has its commands, says what you have when it is done, and says what to watch for there.

The page leaves the builds to [Build Agent](../Configuration/Build-Agent.md) and [Pipelines](../Configuration/Pipelines.md). A change reads `authorized` in the kit before a build exists.

## Before You Begin

- The kit installed, and a workspace started from your repository list. See [Workspaces](../Installation/Workspaces.md).
- A token stored for the loads. See [Tokens](../Installation/Tokens.md).
- For step 3 and after, the rights and the token under Before You Begin on [Server Project](../Configuration/Server-Project.md).

## Path

1. Load the work items and the code. See Work Item Load on [Records](../User-Guide/cm-kit/Records.md), and Loads under Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md). The loads only read the server. You are done when the code load's `Read:` line counts the commits of each repository.

2. List each branch. See List under Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md). You are done when `cm change list` shows each commit with a status. A commit with no approved change reads `unauthorized`, and at this step that is what you expect.

3. Choose what the setup makes. See Settings Choices under Project Setup on [Server Project](../Configuration/Server-Project.md). You are done when each line you want is in the settings file.

4. Run the setup. See Setup Run on Server Project. Run the form that reads first, and read its first line. It names each project a new state or field reaches. You are done when the form that adds has run, and each row of the work item types and of the groups reads `present`.

5. Add the people to the groups. See Members on Server Project. A change needs a product owner other than its author, and a pull request needs a lead other than its author.

6. Take away the rights the kit leaves. See Permissions on Server Project. You are done when `cm project setup` exits 0.

7. State the branch policies, and add them. See Policies on Server Project. You are done when each row but `Build` and `Gate step` reads `present`. Those two wait for the pipeline.

8. Record the control day, where the branch has commits from before its first pull request. See Repository History on [Workspaces](../Installation/Workspaces.md). You are done when each commit dated before the day reads `before control`.

9. Take one change through. A person makes a Feature, and a product owner approves it from another account. See Your Work under Product Owner on [Roles](Roles.md). A developer makes a branch named for the Feature's number, and opens a pull request linked to the Feature. A lead approves it from another account, and it is completed. See Branches, Pull Request Form, and Review under Developer Work on [Development](../User-Guide/cm-kit/Development.md).

10. Load the work items and the code again, and list the branch. See the sections of steps 1 and 2. You are done when the pull request's commit reads `authorized`, with the Feature, its state, and the product owner who approved it on the same row.

That row shows the whole of the kit's rule at work. Each change after it is the same.

## Examples

On the development computer, a trial project was made on a process of its own, with one repository and one commit. The steps were done in order, from accounts of the roles they name.

After step 4, each row the project lacked read `added`. After step 6, `cm project setup` read each row `present` and exited 0. After step 7, each policy row but `Build` and `Gate step` read `present`.

For step 9, one account made a Feature, and a product owner's account moved it to the approved state. A branch named for the Feature's number took one commit. A pull request linked to the Feature was approved from the product owner's account, which is in both lead groups, and was completed. The server showed each of its policies as approved.

```text
policy: Minimum number of reviewers = approved
policy: Work item linking = approved
policy: Required reviewers = approved
policy: Required reviewers = approved
```

After step 10, the branch list read so.

```text
Commit    Author  Date                  Pull request  Change  Type     State     Approved by  Status
a78ce714  <name>  2026-12-15T02:21:18Z  2697          7335    Feature  Approved  <name>       authorized
eb176f2d  <name>  2026-12-15T01:06:23Z                                                        unauthorized
```

The second row is the commit that started the repository, pushed with no pull request on the same day as the first pull request. A control day leaves such a commit as it is. It takes an acceptance. See Acceptance on [Governance](../User-Guide/cm-kit/Governance.md).

## Check

`cm change list` shows the commit of your change as `authorized`. `cm project setup` exits 0. `cm pipeline policies` shows each row but `Build` and `Gate step` as `present`.

Next, make the builds, so the gate checks each change as it arrives. See [Build Agent](../Configuration/Build-Agent.md), then [Pipelines](../Configuration/Pipelines.md).

A build has a store of its own, so it does not know your control day or your acceptances. Once a repository has a build, bring them to it. See Decisions File on [Governance](../User-Guide/cm-kit/Governance.md).
