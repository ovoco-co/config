# Worked Example

This page shows the process done once on an evaluation server, with the records it left. Use it as a pattern for your own project. The names are the evaluation server's own. Your server has other names, and your work items and pull requests have other numbers.

The settings and pipeline files the example ran with are in `../settings`. `../LAYOUT.md` says what each file is.

## Server

The project `CM-System` has four repositories. Two run ATC in their pull request build. Two run the kit's pull request build alone.

| Repository | Integration branch | Pull request build |
| --- | --- | --- |
| `CM-System` | `DevMaster` | ATC and the kit |
| `Route-Planner` | `Route-Planner-Dev` | ATC and the kit |
| `Data-Viewer` | `Data-Viewer-Dev` | The kit |
| `Workflow-Control` | `Workflow-Control-Dev` | The kit |

The work is planned in the increment `PI 26.4`, which has three sprints of two weeks.

## Accounts

A step was done signed in as the account that has the role. The table gives the accounts the example names. [Test Accounts](test-accounts.md) lists each test account, its groups and rights, and how to make, check, and remove them.

| Account | Role | Group on the server |
| --- | --- | --- |
| `cm-lead` | Configuration management lead | Configuration Management, Project Administrators |
| `ProjectLead`, `cm-projlead` | Project lead | Project Leads |
| `cm-chief` | Chief engineer | Chief Engineers |
| `cm-prodmgr` | Product management | Product Management |
| `cm-reqdev` | Requirements developer | Requirements Developers |
| `cm-build` | Build engineer | Build Engineers |
| `cm-ops1` | Operations | Operations team |
| `owner-rp` | Product owner of Route-Planner | Product Owners |
| `lead-rp`, `lead-dv` | Team lead of Route-Planner, of Data-Viewer | Team Leads |
| `scrum-rp` | Scrum master of Route-Planner | Route-Planner Team |
| `dev1-rp`, `dev2-rp` | Developers of Route-Planner | Route-Planner Team |
| `dev1-dv` | Developer of Data-Viewer | Data-Viewer Team |

## Change Request

Change request `RPC-0001` asks Route-Planner to refuse a route whose fuel reserve is below the minimum. It went from the customer's export to a completed pull request.

```mermaid
flowchart TD
    A[Customer's export RPC-0001.md] -->|cm intake convert, cm intake create| B[Feature 2937 and branch 2937]
    B -->|Product owner| D[Approved]
    D -->|Requirements developer| E[Requirement file, pull request 1312]
    D -->|Developer| G[Story 2938 and branch 2938]
    G --> H[Code, trace comment, low level requirement, test case, tests]
    H -->|Second developer and team lead approve| I[Pull request 1313 into branch 2937]
    I --> J[Pull request 1314 into Route-Planner-Dev]
    J -->|Team lead and project lead approve| K[Completed]
    K --> L[Branch build 1791 passes the gate]
```

| Step | Account | Record |
| --- | --- | --- |
| The export goes in the workspace's `inputs\cr-exports` folder | `cm-reqdev` | `RPC-0001.md`, traced to system requirement `RPS-0003` |
| `cm intake convert`, then `cm intake create --repository Route-Planner` | `cm-lead` | Feature 2937 and branch 2937 |
| The Feature gets its area and its increment | `cm-prodmgr` | Area `Route-Planner`, iteration `PI 26.4` |
| A developer tries to approve the Feature | `dev1-rp` | The server refuses the save |
| The product owner approves the Feature | `owner-rp` | State Approved |
| ATC's converter writes the requirement file | `cm-reqdev` | Pull request 1312 |
| The developer makes a User Story under the Feature | `dev1-rp` | Story 2938, in Sprint 1 |
| The developer writes the code and its ATC files | `dev1-rp` | `fuel.require_reserve`, `RPC-0001-LLR-1`, `RPC-0001-TC-1`, and the tests in `tests/test_fuel.py` |
| Review into the Feature's branch | `dev2-rp`, `lead-rp` | Pull request 1313 |
| Review into the integration branch | `lead-rp`, `cm-projlead` | Pull request 1314 |
| The lead reads the result | `cm-lead` | `cm change show 2937` lists both pull requests. `cm change list` reads each commit `authorized` |

![Pull request 1314, with its required reviewers and its Feature](../../../docs/Images/pull-request-of-a-change-request.png)

## Lost Trace Comment

A developer shortened one function of Route-Planner and deleted the trace comments of `RPB-0005-LLR-2` with the old lines. The example shows what reports it, and what stops it.

```mermaid
flowchart TD
    A[Pull request 1315 deletes the trace comments] --> B[Build 1793 passes]
    B --> C[ATC's reports name the requirement]
    C -->|Team lead reads the reports| D[Vote: Waiting for author]
    D --> E[Feature 2940 adds the gate, pull request 1316]
    E --> F[Build 1796 of pull request 1315 fails at the gate]
    F -->|Developer| G[Trace comments back, build 1797 passes]
    G --> H[Approved and completed]
```

The first build passed. The repository's quality gates counted duplicate identifiers, orphans, and failed tests. No gate counted a requirement without code. ATC wrote the loss in two reports of the build's evidence.

| Report | What it showed |
| --- | --- |
| Implementation Report | `Unimplemented Requirements` 1, where the build before had 0, with the requirement and its file |
| Traceability Gaps Report | A row for `RPB-0005-LLR-2` with no implementation |

The team lead then added a gate to `atc_config.yaml`, through a Feature and a pull request of its own.

```yaml
quality_gates:
  - gate_type: UNIMPLEMENTED_REQUIREMENTS
    threshold: 0
    settings:
      required:
        requirement_type: "LLR"
```

With the gate, the next build of pull request 1315 failed with this line.

```text
The number of unimplemented LLR requirements (1) is higher than the configured threshold (0.0).
```

![Build 1796, stopped at the quality gates](../../../docs/Images/build-stopped-by-the-trace-gate.png)

The developer put the comments back, the build passed, and the leads approved. `cm pipeline audit` then showed the finding `definition of done items open` for the pull request. Its description still had the trace item unchecked, and the server refuses an edit of a completed pull request. The lead settles that finding with a note.

![Pull request 1315, completed with one definition of done item unchecked](../../../docs/Images/pull-request-held-then-completed.png)

## Need In Two Repositories

One need reached two repositories. Route-Planner writes the fuel reserve as a line of its export, and Data-Viewer reads the line. One Feature stands for the need, with a User Story for each repository.

```mermaid
flowchart TD
    F[Feature 2941, approved by the project lead]
    F --> S1[Story 2942, area Route-Planner]
    F --> S2[Story 2943, area Data-Viewer]
    S1 --> P1[Branch 2942, pull request 1317 into Route-Planner-Dev]
    S2 --> P2[Branch 2943, pull request 1318 into Data-Viewer-Dev]
    P1 --> L[cm change show 2941 lists both pull requests]
    P2 --> L
```

| Point | What the example showed |
| --- | --- |
| The approval | The kit reads a pull request's Story, then the Feature above it. One approval of the Feature covered both pull requests |
| The approver | `ProjectLead` is in the `approvers` line of Route-Planner's table. Data-Viewer's table has no such line, so the approval counted there too |
| The link to the Feature | The Data-Viewer team reads its own area alone. Its developer could not link the Story to a Feature in the project's top area. Product management added the link |
| The reviewers | Each repository's team lead approved that repository's pull request, with the project lead |
| The branch build | Route-Planner's ran by itself. Data-Viewer's pipeline has `trigger: none`, so its branch build was queued by hand |

## Sprint Record

The Route-Planner team works in sprints. A Feature has the increment as its iteration, and a Story has the sprint. The scrum master gives each Story its story points when the sprint is planned.

| Story | Points | Feature | Result in Sprint 1 |
| --- | --- | --- | --- |
| 2938 Refuse a route below the minimum fuel reserve | 3 | 2937 | Done |
| 2942 Write the fuel reserve as a line of the route export | 2 | 2941 | Done |
| 2945 `Find the turn angle at a waypoint` | 5 | 2944 | Not done. The scrum master moved it to Sprint 2 with the reason |

The table gives the evidence of each Story that is done. The build's stored evidence has ATC's reports for the commit.

| Story | Requirement | Code | Test case | Pull requests | Build with stored evidence |
| --- | --- | --- | --- | --- | --- |
| 2938 | `RPC-0001-LLR-1` | `route_planner/fuel.py` | `RPC-0001-TC-1` | 1313, 1314 | 1791 |
| 2942 | `RPB-0006-LLR-3` | `route_planner/export.py` | `RPB-0006-TC-3` | 1317 | 1801 |

The lead reads that evidence with these commands.

| Question | Command |
| --- | --- |
| Which pull requests and commits did the change have, and who voted? | `cm change show 2941` |
| Is each commit of the branch under an approved change? | `cm change list --repository Route-Planner` |
| Did each pull request have its approvals and a passing ATC run? | `cm pipeline audit --repository Route-Planner` |
| Who reviewed each pull request? | `cm status reviews --repository Route-Planner` |
| What did the sprint finish? | `cm status metrics --iteration "CM-System\PI 26.4\Sprint 1" --area "CM-System\Route-Planner"` |

The metrics report read velocity 3 and two items finished. Story 2942 had no story points when it was closed, so the report counted none for it. Give a Story its story points when the sprint is planned.

## Kanban Board

The Operations team works without sprints. Its board has a limit on the work in progress of each column.

```mermaid
flowchart LR
    N[New] --> R[Ready, limit 4] --> D[Doing, limit 2] --> C[Check, limit 2] --> X[Closed]
```

| Column | State | Limit | Definition of done |
| --- | --- | --- | --- |
| Ready | Active | 4 | The request is understood, has an owner, and the change it needs is approved |
| Doing | Active | 2 | The work is done on the system and its record is written. The column is split into Doing and Done |
| Check | Resolved | 2 | Another person confirmed the result on the system |

The board also has a lane named Expedite for urgent work. Set the columns and the lane with the gear on the board, under Columns and Swimlanes.

The operations account made four requests and moved two into Doing. It then moved a third into Doing, and the server allowed the move. The board shows the count over the limit and accepts the move, so the team keeps the limit itself. The account moved the third request back to Ready, finished the first, and then pulled the third. Another person checked the first request and closed it. Each move is in the request's history with the person and the time.

## Release

The build engineer tagged Route-Planner's integration branch as `Release-Route-Planner-2.4.0-ER-B1`. The name has the product in it, so no other repository's tag can have the same name.

```mermaid
flowchart TD
    A[Build engineer pushes the tag] --> B[Loads: work items, code, files, tags]
    B --> C[cm release list, contents, audit]
    C --> D[Result: pass, 10 commits, 0 flagged]
    D --> E[cm governance findings: The release may ship]
    E --> F[cm release confirm]
    F --> G[cm governance close, on the chief engineer's decision]
    G --> H[Decisions file to the branch, pull request 1319]
    H --> I[The gate shows the closed release]
```

| Step | Account | Result |
| --- | --- | --- |
| A developer pushes the tag | `dev1-rp` | Refused: `TF401027: You need the Git 'CreateTag' permission` |
| The build engineer pushes the tag | `cm-build` | `* [new tag]` |
| `cm release list` | `cm-lead` | Type Engineering, tagged by `cm-build`, previous `Release-2.3.0-FR-B1` |
| `cm release audit <tag> --iteration "CM-System\PI 26.4"` | `cm-lead` | `Result: pass; commits 10, flagged 0, off branch 0` |
| `cm governance findings <tag>` | `cm-lead` | `The release may ship` |
| `cm release confirm <tag> --by cm-lead --reason "..."` | `cm-lead` | `Baseline of Release-Route-Planner-2.4.0-ER-B1 confirmed, by cm-lead, at commit e53e2ee9` |
| `cm governance close <tag> --by cm-chief --reason "..."` | `cm-lead` | `Release ... on Route-Planner-Dev is closed at commit e53e2ee9, by cm-chief` |
| `cm governance decisions --repository Route-Planner`, then a pull request with the file | `cm-lead`, approved by `cm-chief` | Pull request 1319 |

The audit also showed a `Plan:` line for each Feature made by hand on the server, and exited 1. A Feature counts as planned where `cm intake create` made it for a change request.

`cm governance close` records the close on the branch of the repository the tag is in.

![The tags of Route-Planner, with the release tag and its tagger](../../../docs/Images/release-tag.png)

![Pull request 1319, with the chief engineer as a required reviewer of the decisions file](../../../docs/Images/pull-request-decisions-file.png)

Two tags of `Data-Viewer` were made on the server's pages, with no Git command. New tag on the Tags page opened the form, and it made `Release-Data-Viewer-2.1.0-ER-B2` on the newest commit of `Data-Viewer-Dev`.

![The form New tag opens on the Tags page, before it is filled](../../../docs/Images/create-a-tag-form.png)

The menu of an older commit on the Commits page opened the same form, and it made `Release-Data-Viewer-2.1.0-ER-B1` on that commit.

![The menu of a commit on the Commits page, with Create tag](../../../docs/Images/create-tag-on-a-commit.png)

After the pull request, the gate of the branch build showed the decisions it read.

```text
Decisions: cm-decisions.json
  Control: from 2026-03-08, decided by ProjectLead; plan CM plan, branch control
  Report period: none
  Closed release: Release-Route-Planner-2.4.0-ER-B1 at commit e53e2ee9
  Acceptances: A-1, A-2, A-3
```

## Decisions

Each repository has a decisions file at its top, `cm-decisions.json`, which its builds read. The samples of two are in `../settings/route-planner` and `../settings/workflow-control`.

| Decision | Repository | Command that records it |
| --- | --- | --- |
| The control day of the integration branch | Each of the four | `cm governance control <day> --by <name> --reason <reason> --plan <plan> --repository <repository>` |
| An acceptance of commits pushed with no pull request, with a corrective action | Each of the four | `cm governance settle --from <commit> --through <commit>`, then `cm governance settle A-<n> --approve --by <name>` |
| An acceptance the chief engineer deferred | `Workflow-Control` | `cm governance settle A-<n> --defer --by <name>` |
| A report period, in which the gate reports and does not stop | `Workflow-Control` | `cm governance settle --report --until <day>`, then the approval |
| A closed release | `Route-Planner` | `cm governance close <tag> --by <name> --reason <reason>` |

## Branching Scheme

`Data-Viewer` was given a branching scheme of its own, with a test branch and a release branch for each version. The kit added the policies that protect those branches, a release was tagged and fixed on `release/2.0`, and a pull request from a branch with a long name was linked to its work item. [Branching Scheme Demonstrations](branching/README.md) has each step, with the kit's output and the server's pages.
