# Branching Scheme Demonstrations

Three demonstrations of the kit's branching scheme, run from Nov 11 to Nov 13, 2026 on the development computer's Azure DevOps Server, in the repository `Data-Viewer` of the project `CM-System`. They show a team's own branches, stated in the repository's settings, with the kit checking and protecting them. Each output below is the one recorded at the run. Readings On Nov 29, 2026, at the end, gives what the same commands show now, and why some lines differ.

The kit names no branch of its own. The `branching` section of a repository's `cm-repository.toml` says which branches are release branches, which are protected, and how a branch's name gives its work item. With one settings file, the section is in `settings.toml`. Another scheme is another section. The sample sections are in `../../settings/branching`.

| Demonstration | What it shows |
| --- | --- |
| Protected Branches | The kit finds the branches that lack a policy, adds the policies, and the server then refuses a push with no pull request, also to a branch made later |
| Release On A Version's Branch | A final release and a maintenance release on `release/2.0`, a hotfix that reads `not merged back`, and the same hotfix after its merge back |
| Long Branch Name | A pull request from a branch named `2.0-change-3373-jdoe` is linked to work item 3373 |

## Scheme

`Data-Viewer`'s integration branch is in its table of the app's `settings.toml`, in the settings repository.

```toml
[repositories.Data-Viewer]
project = "CM-System"
integration_branch = "Data-Viewer-Dev"
```

Its scheme is the `branching` section of its own `cm-repository.toml`, at the top of the repository. The last line is the one Long Branch Name adds.

```toml
[branching]
release_branches = ["test", "release/*"]
protected_branches = ["main"]
work_item_in_branch = "-(?:fix|change)-([0-9]+)-"
```

The same file gives each kind of branch a written policy, in its `branch_policies` tables. A policy says what work goes on the branch and how it takes changes. It names the branch's owner, the branches it takes from and sends to, and when it retires. `cm settings check` checks the tables, and `cm settings show` prints them. The kit records each policy and does not stop a merge that breaks one. See Branching Scheme on the manual's Repositories page.

The diagram shows what the second demonstration did on those branches.

```mermaid
gitGraph
    commit id: "earlier work"
    branch Data-Viewer-Dev
    checkout Data-Viewer-Dev
    commit id: "changes"
    branch release/2.0
    checkout release/2.0
    commit id: "promotion 1345" tag: "2.0.0-FR-B1"
    branch hotfix
    checkout hotfix
    commit id: "fix"
    checkout release/2.0
    merge hotfix id: "hotfix 1346" tag: "2.0.1-FR-B2"
    checkout Data-Viewer-Dev
    merge release/2.0 id: "merge back 1347"
```

## Protected Branches

Check the policies. The kit shows a row for each policy that protects each branch the scheme names.

PowerShell:

```powershell
cm pipeline policies
```

Git Bash:

```bash
cm pipeline policies
```

Each row for a protected branch read `absent`, and the command exited 1.

```text
Data-Viewer       Minimum number of reviewers on main        absent
Data-Viewer       Work item linking on main                  absent
Data-Viewer       Minimum number of reviewers on test        absent
Data-Viewer       Work item linking on test                  absent
Data-Viewer       Minimum number of reviewers on release/*   absent
Data-Viewer       Work item linking on release/*             absent
```

Add the policies.

PowerShell:

```powershell
cm pipeline policies --write
```

Git Bash:

```bash
cm pipeline policies --write
```

Each row read `added`. The next check read each `present` and exited 0. Data-Viewer has no `main` branch yet, and its policies are in place, so the branch takes changes by pull request alone from the moment it is made. The server has the two policies for `release/*` matched by the start of the name, so they cover a branch made later.

![The branch policies of the release branches, on the server's settings page](../../../../docs/Images/branch-policies-of-the-release-branches.png)

A push to `release/1.0` with no pull request was refused, and so was a push to `test`. The branch `release/1.1` was then made, after the policies, and a push to it was refused as well.

```text
TF402455: Pushes to this branch are not permitted; you must use a pull request to update this branch.
```

The server's list of branches shows the policy mark beside `test` and beside each branch under `release`.

![The branches of Data-Viewer, each protected branch with its policy mark](../../../../docs/Images/branches-with-their-policies.png)

## Release On A Version's Branch

The branch `release/2.0` was made from an earlier commit of the integration branch.

Pull request 1345 promoted the integration branch into `release/2.0`. It was linked to Feature 3370, approved by the project lead, and completed as a plain merge. The final release was tagged on the branch as `Release-Data-Viewer-2.0.0-FR-B1`.

A fix was then made on a branch from `release/2.0`, named by its Feature, 3371. Pull request 1346 brought it into `release/2.0`, linked to that Feature and approved.

![Pull request 1346, the hotfix into the release branch](../../../../docs/Images/pull-request-of-a-hotfix.png)

The maintenance release was tagged as `Release-Data-Viewer-2.0.1-FR-B2`. The tag `B1` had been made a moment before the hotfix's merge, on the commit of the final release. A tag is left where it is, so the next build's tag was made on the commit that has the fix. Tag Rules on the manual's Releases chapter gives that rule.

Load the record, then read the release's status.

PowerShell:

```powershell
cm record load work-items
cm record load code
cm record load tags
cm release status Release-Data-Viewer-2.0.1-FR-B2
```

Git Bash:

```bash
cm record load work-items
cm record load code
cm record load tags
cm release status Release-Data-Viewer-2.0.1-FR-B2
```

The code load's report had a count for each release branch. The status's `Branch` row named the branch of the tag's commit.

```text
Gate               present        Data-Viewer pull request build, /cm-pipeline.yml, read 2026-11-12T04:18:17Z
Branch             release/2.0    release branch
```

Audit the release.

PowerShell:

```powershell
cm release audit Release-Data-Viewer-2.0.1-FR-B2
```

Git Bash:

```bash
cm release audit Release-Data-Viewer-2.0.1-FR-B2
```

The hotfix read `not merged back`, and the audit failed.

```text
Release Release-Data-Viewer-2.0.1-FR-B2 in Data-Viewer since Release-Data-Viewer-2.0.1-FR-B1, as of 2026-11-12T04:33:09Z
Commit    Author  Date                  Pull request  Change  Type     Title                                     State     Approved by  Status
614e15a8  cm-lead 2026-11-12T04:32:48Z  1346          3371    Feature  The viewer shows a wrong hour for a p...  Approved  ProjectLead  not merged back
Result: fail; commits 1, flagged 1, off branch 0
```

Pull request 1347 merged `release/2.0` back into the integration branch, linked to the same Feature. Its build passed, the project lead approved it for both reviewer groups, and it was completed as a plain merge. After the next code load, the same audit passed.

```text
614e15a8  cm-lead 2026-11-12T04:32:48Z  1346          3371    Feature  The viewer shows a wrong hour for a p...  Approved  ProjectLead  authorized
Result: pass; commits 1, flagged 0, off branch 0
```

The audit of the final release read the promotion and each change it brought as `authorized`.

```text
Release Release-Data-Viewer-2.0.0-FR-B1 in Data-Viewer since Release-3.3.0-FR-B1, as of 2026-11-12T04:33:09Z
Result: pass; commits 8, flagged 0, off branch 0
```

## Long Branch Name

A branch was named `2.0-change-3373-jdoe`. The name starts with the version and the kind of work. The work item's number comes next, and the developer's name is last. Pull request 1349 was opened from it with no work item linked.

Run the link step, as the pull request's build does.

PowerShell:

```powershell
cm pipeline link --pull-request 1349 --repository Data-Viewer
```

Git Bash:

```bash
cm pipeline link --pull-request 1349 --repository Data-Viewer
```

With no pattern in the scheme, the step named no work item.

```text
Branch 2.0-change-3373-jdoe names no work item
```

This line was then added to the `branching` section, now in Data-Viewer's `cm-repository.toml`.

```toml
[branching]
work_item_in_branch = "-(?:fix|change)-([0-9]+)-"
```

The same command linked the pull request, and a second run left it as it was.

```text
Pull request 1349 linked to 3373 (Feature)
Pull request 1349 is linked to 3373 already
```

![Pull request 1349, from the branch with a long name, with Feature 3373 linked](../../../../docs/Images/pull-request-from-a-long-branch-name.png)

## Other Schemes

Each file in `../../settings/branching` is a `branching` section for one scheme. Copy the one that fits into the repository's `cm-repository.toml`, or into `settings.toml` with one settings file, and change the names to the team's own.

| File | Scheme |
| --- | --- |
| `test-and-main.toml` | A test branch for engineering releases and a main branch for formal releases |
| `release-branch-for-each-version.toml` | A release branch for each version, each named in one folder |
| `test-main-and-release-branches.toml` | A test branch, a main branch, and a release branch for each version |

A team with one release branch needs no section. It gives the branch on the repository's `release_branch` line.

## Readings On Nov 29, 2026

The same commands were run again on Nov 29, 2026, with cm-kit 0.22.0, in the system's workspace.

`cm pipeline policies` read each policy of Data-Viewer `present`, those of the protected branches among them, and exited 0.

`cm release status Release-Data-Viewer-2.0.1-FR-B2` read the `Gate` and `Branch` rows otherwise than at the run. Data-Viewer's pipeline file now extends the compliance stage, so the gate is the stage's. Pull request 1347 merged the release branch back, so the tag's commit is on the integration branch too, and the kit names the integration branch first.

```text
Gate               present          the compliance stage runs it
Branch             Data-Viewer-Dev  integration branch
```

`cm release audit Release-Data-Viewer-2.0.1-FR-B2` read the hotfix's commit, `614e15a8`, as `authorized`, and passed.

`cm release audit Release-Data-Viewer-2.0.0-FR-B1` passed, and read the release against another tag than at the run. The engineering tags `Release-Data-Viewer-2.1.0-ER-B1` to `B4` were made after the demonstrations, and the audit now reads the release since `Release-Data-Viewer-2.1.0-ER-B1`, with one commit, the promotion.

```text
Release Release-Data-Viewer-2.0.0-FR-B1 in Data-Viewer since Release-Data-Viewer-2.1.0-ER-B1, as of 2026-11-27T21:05:15Z
Result: pass; commits 1, flagged 0, off branch 0
```

The server also has `release/9.117`, which pull request 1456 made on Nov 13 by promoting the integration branch to it. No demonstration uses it. Pull request 1349, from the long branch name, is still active, since the demonstration needed its link alone.

## Limits

- A family of release branches is named in one folder, as in `release/2.0`. The server's policy covers the branches whose names start with the folder.
- The demonstrations ran from the kit's source on the development computer, against the server's interface. The pull requests were made through that interface, and not by a developer in Visual Studio.
