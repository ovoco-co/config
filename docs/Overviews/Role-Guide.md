# Role Guide

Each role the kit depends on has a section below. A section says what reaches the role and what the role does with it. It also says what the role hands on, and what the kit reads from the role's work. [Glossary](../Reference/Glossary.md) lists every role in its Roles table, and [Manual](../Manual.md) names each role's first page under Readers. [Exchanges](../Reference/Exchanges.md) is the one place each handoff between roles is described.

## Project Administrator

You set up the project on the server, as [Set Up The Project On The Server](../Tasks/Set-Up-The-Project-On-The-Server.md) gives it. What reaches you is the configuration management lead's list of the values the settings file names, which that page's steps give one by one, and the names of the people who go in each group you make. You hand the lead each name as the server shows it, and the lead checks the policies with `cm pipeline policies`. A policy that reads `absent` or `different` in that check, and a person whom the server refuses to vote, push, or tag, come back to you. A request for a Feature field's reference name comes to you too, from the requirements developer or the lead, and so does the request to publish the manual as the project's wiki, from the lead.

The kit reads the moves into the approved state and the values of the fields you added. It reads the group each vote counted for, and the branch policies.

## Pipeline Engineer

You set up the build agent and the pipeline, as the pages under Pipeline Setup on [Tasks](../Tasks.md) give it. What reaches you is the kit's wheel from the configuration management lead, the project from the project administrator, and a build that fails with `refused the credential (401)` or waits for an offline agent. You hand the lead the pipeline's name, the evidence store's path, and each agent's checkout folder, for the settings file. An agent's checkout folder is known after the pipeline's first build on that agent. You hand the developers the ATC wheel folder, and you build ATC's wheels, as [Add ATC To A Repository](../Tasks/Add-ATC-To-A-Repository.md) gives under Wheel Folder. You hand the build engineer the name of each pipeline that runs the gate, when the pipeline gains the gate's step. A `build` policy that reads `absent` or `different` in the lead's check comes to you, since the build validation policy is yours. For ATC's evidence, you set the store step's `evidenceRoot` variable to the folder the lead names, and to the restored store's path after a restore. Where the lead's computer cannot open that folder, you bring the lead its contents before a collect. The step of [Use ATC With The Kit](../Tasks/Use-ATC-With-The-Kit.md) that chooses the evidence store's path says how the folder and the settings file go together.

The kit reads the pipeline's name, from the build validation policy, and the token the pipeline's `env` line passes from its `cm-token` variable to the variable the settings file's `token_variable` line names, `CM_TOKEN` unless it names another. It reads `settings.toml` at the top of the repository, and the evidence store.

## Requirements Developer

You record the customer's change requests in the kit and make a Feature and a feature branch for each one, as [Convert A Change Request Export](../Tasks/Convert-A-Change-Request-Export.md) gives it. You also have ATC write a requirement file for each change request in the repository and complete the files, as [Write Requirement Files From A Change Request Export](../Tasks/Write-Requirement-Files-From-A-Change-Request-Export.md) gives it. What reaches you is the export, which you take from the customer's tracker or the customer sends you. The configuration management lead tells you the place of the workspace folder for the project the export is for, and you add the `intake` sections to its settings file. The project administrator gives you the reference name of each Feature field those sections name. Where the project's change requests are on the server already as work items of another type, a Feature is made for each, as [Server Requirements](../Reference/Server-Requirements.md) says under Work Items. You convert the export and create the Features without waiting on a decision about those items, and then settle with the lead whether they are closed or parented under the Features, as the Convert page says. The lead also gives you the names of the responsible engineers, whom you ask about safety and security before you complete the requirement files, as Responsible Engineer says below.

You hand the product owner the ids of the Features the create report lists as `created`, for approval, and you hand the developers the feature branches' names, which are the same ids. A Feature `cm intake create` makes has the change request's number, its title, and the fields copied from the export, and no description, so you tell the owner that the request's text is in the export document and in the requirement file. Once the requirement files are pushed, you hand the product owner the branch's name and each file's path, so the owner reads the safety and security lines before approving, and you hand the developers the branch's name, so they bring the files into their work. The developer, not you, fills the Feature's requirement field with the requirement's identifier. For a release, the lead sends you the parents report's table of requirements that lack a parent paragraph, as [Produce The Trace Reports Of A Release](../Tasks/Produce-The-Trace-Reports-Of-A-Release.md) gives under Requirements Lacking A Parent.

The kit reads the `intake` sections of the settings file and the export's documents. It reads the Features and branches it made for you, and `cm intake list` shows each Feature with its approval once the work item load has run. Where the settings file names the requirements folder, the list also says whether each change request's requirement file is in that folder.

## Product Owner

You approve a change by moving its work item into the approved state on the server. Your approval says the change is ready to work, after the team has refined it. The customer's board approved each change request before it reached the team, and your approval comes after that one. Open the Feature, or the Bug that has no parent, choose the approved state in its State box, and save. The server records your name and the time you saved, and the kit shows them as `Approved by` and `Approved at`. The kit reads a move on a Feature or a parentless Bug and on no work item of another type, so where the project keeps its change requests as work items of its own type, your approval goes on the Feature made for each, as [Server Requirements](../Reference/Server-Requirements.md) says under Work Items. The approved state's name is the settings file's `approved_state` line, `Approved` unless the line names another, and the move needs `Edit work items in this node` on the project's area.

What reaches you is a Feature to approve, and a stopped build's `unapproved` or `bypassed` row from the build engineer, as [Act On A Stopped Build](../Tasks/Act-On-A-Stopped-Build.md) gives it. The server tells you of no Feature. The requirements developer gives you the ids of the Features made from the change requests, the developer gives you the id of a Feature for a database change, and the pipeline engineer gives you the id of the Feature for the kit's pipeline setup, as [Set Up The Pull Request Build](../Tasks/Set-Up-The-Pull-Request-Build.md) and [Run ATC In The Pull Request Build](../Tasks/Run-ATC-In-The-Pull-Request-Build.md) give it. A Feature made from a change request has the request's number, its title, and the fields copied from the export, and no description. The request's text is in the requirement file, which the requirements developer names to you with its branch. A setup Feature has no requirement file. Its description says what its pull request brings, and you approve it on the description and the pull request's files. Where you will not approve a change whose work is merged, the commit goes to the chief engineer, who has the work reverted and accepts the commit. Where the settings file lists the people who may approve, your name on its `approvers` line is spelled as the server shows it in the work item's History tab.

| Fact | Effect |
| --- | --- |
| Your approval stands while the change moves on to later states | A Feature that is active or closed still reads as approved |
| Moving a change back to the state it started in, or to a state the settings file names as withdrawn, such as `Removed`, withdraws your approval | The change's commits read `unapproved`, and its builds stop at the gate |
| A Bug with no parent is a change in its own right | It waits on your approval like a Feature. A Bug filed under a Feature is covered by that Feature's approval |
| The settings file can list the people who may approve | An approval by a person off that list does not count. Tell the configuration management lead before another person approves in your place |

Before you approve a change, read whether its requirements bear on safety and on security. The responsible engineers decide that, and the requirement file has their answer on its safety and security lines, as [ATC Artifacts](../Reference/ATC-Artifacts.md) shows. Open the file on the server's Files page with the branch the requirements developer named selected, or under the Files tab of the pull request the Feature links. The pull request's description names the engineers who answered. Where it says instead that the answer is the requirements developer's own reading, ask the engineers before you approve. Where their answer differs from the file's, have the requirements developer correct the file, with the rationale line a `Yes` needs, and read it again before you approve.

A Feature for a database change has no requirement file of its own. Read its description, which gives the items [Ask For A Database Change](../Tasks/Ask-For-A-Database-Change.md) lists, and read the safety and security lines of the requirement file of the change the database change serves, which the Feature links under Related.

The pull request that brings the requirement files to the integration branch completes after you approve the Feature it links. The person who completes it keeps that order; the server's branch policies read the pull request's link and its build, not the Feature's state. The configuration management lead can send you the approved changes report, which lists the changes in the approved state. [ATC](ATC.md) says where the file is under Requirement Files, and [Questions](../Reference/Questions.md) lists under Product Owner the questions the lead can answer for you.

## Responsible Engineer

You decide whether a requirement bears on safety and on security. What reaches you is each change request the requirements developer is about to turn into a requirement file, with the export document's text, before the developer starts [Write Requirement Files From A Change Request Export](../Tasks/Write-Requirement-Files-From-A-Change-Request-Export.md). The configuration management lead gives the requirements developer your name. You hand the requirements developer `Yes` or `No` for safety and `Yes` or `No` for security, with the reason for a `Yes`. The developer writes the answers on the file's `Safety Relevant` and `Security Relevant` lines and your reasons on the rationale lines, as [ATC Artifacts](../Reference/ATC-Artifacts.md) shows under Requirements, and names you in the pull request's description. The product owner reads the lines before approving the change.

The kit reads no line of yours. ATC refuses a requirement file whose safety or security line reads `UNSPECIFIED`, so the pull request's build stops until your answer is written. The kit has no command that reads the lines; [Questions](../Reference/Questions.md) says so under Questions With No Command.

## Developer

You run no kit command. [Developer Guide](Developer-Guide.md) follows your work from the change that asks for it to the build of the integration branch, and [Branch And Open A Pull Request That Traces](../Tasks/Branch-And-Open-A-Pull-Request-That-Traces.md) and [Write The ATC Files For A Change](../Tasks/Write-The-ATC-Files-For-A-Change.md) give the steps. What reaches you is an approved change, a requirement file from the requirements developer where you run ATC, and the review's comments. The server tells you of no change. The requirements developer gives you the Feature's id and its branch, and your team lead gives you the work item under that Feature that is yours. You hand on a pull request that links your work item, with its definition of done filled, and the change's requirement field filled with the requirements the work implements.

The kit reads your work from the server and the repository. It reads the pull request's link to your work item, and follows it to the change. It reads the checked and open items of the definition of done, the unit test evidence item among them. Where you run ATC, it reads the trace comments round the code and the identifiers and tags of the ATC files, through ATC's run. The Developer Guide says under Stopped Builds what to do when a build or the unit test audit names your pull request.

## Reviewer

You read a pull request and vote on it, as [Review And Approve A Pull Request](../Tasks/Review-And-Approve-A-Pull-Request.md) gives it. The kit counts Approve and Approve with suggestions as approvals and no other vote, and it reads who voted and when. The server does not count a vote from the account that opened the pull request, so you vote from another account than the author's. A pull request completed with no approval from a person other than the one who opened it reads `self-approved` or `no approval` in the peer review report and the unit test audit, and the team lead answers for it. Where the configuration management lead asks you to read merged work after such a finding, your reading goes in the lead's note, which is the one record of it.

For a release, you read its traceability matrix, which lists each requirement beside the code and the tests that trace to it. The configuration management lead gives you the matrix and says which rows stay and why, as [Produce The Trace Reports Of A Release](../Tasks/Produce-The-Trace-Reports-Of-A-Release.md) gives under Matrix Lists.

For a transfer, you read the files before they cross between networks, and the requester names you on the transfer request. [Request And Record A Transfer](../Tasks/Request-And-Record-A-Transfer.md) gives the steps. Before a transfer of the record export, the files you read are the ones [Export The Records For The Warehouse](../Tasks/Export-The-Records-For-The-Warehouse.md) writes.

## Team Lead

You and a project lead approve each pull request into the integration branch, and that approval is the unit test audit. Each group needs a voter other than the pull request's author among its members. A vote from a member of both groups counts for both, and the audit then names that one person as team lead and project lead. The developer who opened the pull request completes it as a squash once it is approved. The kit reads from the server who completed it and makes no check of that person. A developer's branch sometimes has the commits of another pull request in it, such as the pipeline setup's or the requirement files'. That other pull request completes first. The developer then merges the integration branch into their branch, pushes, and completes after the votes, as [Developer Guide](Developer-Guide.md) gives under Integration Branch Changes.

Your vote counts as the team lead's when the server records it as a member of the group the settings file's `team_lead_group` line names, `Team Leads` unless the line names another, in the server's form `[<project>]\Team Leads`. The server records the group on a vote only where the group is on the pull request's reviewer list, which the required reviewers policy puts there. A vote given as an individual reviewer, or on a pull request completed before the policy existed, counts for no group. The vote has to be Approve or Approve with suggestions, given after the developer's last push. Before you vote, read the definition of done in the description, and its unit test evidence item. [Review And Approve A Pull Request](../Tasks/Review-And-Approve-A-Pull-Request.md) gives the steps.

| Report | What reaches you |
| --- | --- |
| Peer review report | A pull request completed with no approval from a person other than the one who opened it. Tell the configuration management lead how that work was reviewed, so the answer can go with the report |
| Unit test audit | A pull request completed with the branch policies bypassed, with no change linked, or with no approval from another person. Where the settings file names ATC's evidence store, also one whose latest ATC run failed or that has no ATC run. For you to say why |
| Component list | The components a change touched, for you to say which the change did not affect. The configuration management lead marks the ones you name, as [Produce A Model Excerpt](../Tasks/Produce-A-Model-Excerpt.md) gives in the step that has you read the list |

The unit test audit's findings that reach you are these, each with what you do. [Run The Unit Test Audit](../Tasks/Run-The-Unit-Test-Audit.md) says under Completed Without Review what goes in the configuration management lead's note.

| Finding | What you do |
| --- | --- |
| `team lead approval missing` | Read the merged work, and give the lead your reading for the note. Where you approved and the vote did not count, one of these happened. You opened the pull request. A later push reset your vote. You voted before the project administrator added you to the group. The group's name in the settings file differs from the server's, which the lead checks |
| `approval before the last push` | Read the changes of the last push, for the note |
| `self-approved`, or `no approval` | Have another person read the merged work, for the note |
| `definition of done items open`, or `unit test evidence missing` | Ask the developer why, and give the answer for the note |
| `more than one change:`, then ids | Have the developer remove the links to work under the wrong change |
| `policies bypassed` | Say why the pull request was completed with the policies bypassed |
| `ATC gates failed`, or `no ATC run` | Say why the pull request was completed with its ATC run failed, or have the lead collect the runs. A pull request that brought no commit had no build, so it has no run to collect, as [Run The Unit Test Audit](../Tasks/Run-The-Unit-Test-Audit.md) says under Completed Without Review |

A release branch is a branch whose Limit merge types policy allows the Basic merge alone, as [Server Requirements](../Reference/Server-Requirements.md) gives under Branch Policies. The configuration management lead names it to you. Where no branch of the repository has that policy, the team keeps none, and you make no such merge. Where your team keeps one, you bring the integration branch into it with a pull request from the integration branch into the release branch, completed with the server's `Merge (no fast forward)`, which is the Basic merge. The branch's commits then reach the release branch as themselves, and the release audit reads them there. You need `Contribute` on the release branch, which Server Requirements lists under Permissions.

A pull request completed with the branch policies bypassed, with no approved change behind it, reads `bypassed`, and the checks stop on it. [Questions](../Reference/Questions.md) lists under Team Lead the questions the lead can answer for you.

## Project Lead

You approve each pull request into the integration branch with the team lead, and the two approvals are the unit test audit. Your vote counts as a project lead's when the server records it as a member of the group the settings file's `project_lead_group` line names, `Project Leads` unless the line names another, in the server's form `[<project>]\Project Leads`. The server records the group on a vote only where the group is on the pull request's reviewer list, which the required reviewers policy puts there. A vote given as an individual reviewer, or on a pull request completed before the policy existed, counts for no group. The vote has to be Approve or Approve with suggestions, given after the developer's last push. Before you vote, read the definition of done in the description, and its unit test evidence item. [Review And Approve A Pull Request](../Tasks/Review-And-Approve-A-Pull-Request.md) gives the steps.

Two of the unit test audit's findings reach you. `project lead approval missing` is a pull request no member of your group approved. Read the merged work and give the configuration management lead your reading for the note. `approval before the last push` is a pull request a developer pushed to after your approval. Read the changes of the last push. Where you approved and the vote did not count, one of these happened. You opened the pull request. A later push reset your vote. You voted before the project administrator added you to the group. The group's name in the settings file differs from the server's, which the lead checks. A vote from a member of your group and the team lead group counts for both.

## Build Engineer

You tag each release's commit, as [Tag A Release](../Tasks/Tag-A-Release.md) gives it, and you act when the gate stops a build, as [Act On A Stopped Build](../Tasks/Act-On-A-Stopped-Build.md) gives it. What reaches you is the commit a release is built from, which the configuration management lead names when the release is due, and a build that fails at the gate's step. Where the lead has named no commit, tag the head of the integration branch in the form the repository's tags follow, and tell the lead the commit and the form, as Tag A Release gives under Prerequisites. The pipeline engineer gives you the name of each pipeline that runs the gate. The lead also asks you for a build of the integration branch at a commit, such as the one a tag marks, when the store has no run of that commit. Act On A Stopped Build gives the steps under Queue A Build Of A Commit. You hand the lead the tag's name, and each flagged row of a stopped build to the person its status names. [Questions](../Reference/Questions.md) lists under Build Engineer the questions the lead can answer for you.

The kit reads the tag's name, which it matches against the forms the settings file's `release.types` lines give, who tagged it, and the commit it marks. It keeps a stopped build's `cm-evidence` artifact.

## Configuration Management Lead

You run the kit. [Tasks](../Tasks.md) groups your pages by occasion, from the first run to a release. [Exchanges](../Reference/Exchanges.md) lists each handoff, and this table gives the ones that reach you and the ones you make.

| From or to | What |
| --- | --- |
| From the project administrator | The names the settings file needs, as the server shows them |
| From the pipeline engineer | The pipeline's name and the paths the `atc` section needs |
| From the build engineer | Each release's tag |
| From the DBA group | The names of the design and delivered databases, with the server they are on and its port. Access for the lead's login to both. The group's message that the delivered database is at a release's tag |
| To the DBA group and the project administrator | The database folders the scripts go in, which the `folders` line and the path filter name |
| From the product security engineers and the field service representatives | The scan results, and the install reports |
| From the security manager | The blocking categories, and each exception with its reference |
| From the chief engineer | The decisions you record, each written in the form the Decision Form table under Chief Engineer gives |
| From the analyst | The result of each check and each report the analyst ran, and a flagged row of the branch check or the unit test audit |
| From the service owners | The facts of each shared service for the register, in the columns [Service Files](../Reference/Service-Files.md) lists, through CMDB-kit's exchange where the team runs it |
| From the server | The service requests and service changes, which the work item load reads from the work item types the settings file's `service` section names |
| To the project administrator | A policy that reads `absent` or `different`, a person the server refuses, and the work item types and the field you chose for the service requests and changes |
| To the service owners | The support report before the monthly status report, and the requests that name their services |
| To the change board | The impact list of a service change, before the board decides |
| To the pipeline engineer | The kit's wheel, the `build` policy's fault, and where ATC's evidence goes |
| To the build engineer | The commit to tag, and the request for a build of a commit |
| To the integration test leader and the team lead | The branch check and the unit test audit, also where an analyst ran them |
| To the developer | The unit test audit's findings on their pull request |
| To the requirements developer | The responsible engineers' names, and the parents report of a release |
| To the product owner | The approved changes report |
| To the team lead | The component list |
| To the systems engineering lead | The names file of a change's components |
| To the chief engineer | The findings of a release, its `Plan:` lines and files, and the evidence of the Software Version Description. The word that a promotion was recorded while findings are open |
| To the product security engineer | The release's tag, and the form the scan results are loaded in |
| To the security manager | A release whose `Scans` row reads `blocked`, for an exception |
| To the DBA group | Each release's tag, the design findings, and your message that the readings at the tag are kept |
| To the person who writes the release's document | The changes the release installs |
| To the field service lead | The site comparison |
| To the integration branch | The decisions file, by a pull request |

The shared services the team runs are your record too. You load their register and list those near the end of support, as [Register The Shared Services](../Tasks/Register-The-Shared-Services.md) gives, and you check the requests and changes on the server against the register, as [Ask For A Shared Service](../Tasks/Ask-For-A-Shared-Service.md) and [Record A Service Change](../Tasks/Record-A-Service-Change.md) give. Where the project has no work item type of its own for a request or a change, you choose among its types, as [Settings File](../Reference/Settings-File.md) gives under Service Section.

The kit reads your settings file, the names you type after `--by`, `--owner`, `--agent`, and the like, and the decisions file you bring to the integration branch.

## Analyst

You run the loads and the checks with the configuration management lead, from the lead's workspace folder for each project, and you print the status reports. [Tasks](../Tasks.md) names you beside the lead on those pages, and [Questions](../Reference/Questions.md) lists the lead's questions, which are yours too. You give the lead the result of each check and each report you run, with the files under `output/reports`, and the lead hands the result to its readers, as [Exchanges](../Reference/Exchanges.md) gives it. A flagged row goes to the lead the same way. The lead takes it to the person this table names, who acts on it or decides, and the lead records the decision.

| Finding | Where it shows | Who acts or decides |
| --- | --- | --- |
| A commit that reads `unauthorized` | The branch check, as [Check A Branch Before Integration Testing](../Tasks/Check-A-Branch-Before-Integration-Testing.md) gives it | The chief engineer |
| A commit that reads `unlinked` | The branch check | The developer, who links the pull request to work under a Feature or a parentless Bug, as [Link A Pull Request By Hand](../Tasks/Link-A-Pull-Request-By-Hand.md) shows. Where the project keeps its changes as work items of another type, the configuration management lead, who names the type in the `change_types` line |
| A commit that reads `unapproved` | The branch check | The product owner, who approves the change. Where the owner will not approve it, the chief engineer |
| A commit that reads `bypassed` | The branch check | The product owner, who approves the change, or the chief engineer. The team lead says why the pull request was completed with the policies bypassed |
| A pull request the unit test audit flags | [Run The Unit Test Audit](../Tasks/Run-The-Unit-Test-Audit.md) | The team lead, or the project lead for its own approval |

## Chief Engineer

You decide what happens to a finding of a release audit. A finding is a commit the audit flags, or a difference in the release's database design that the design audit or the design comparison found, as [Audit The Database Design Of A Release](../Tasks/Audit-The-Database-Design-Of-A-Release.md) gives it. The configuration management lead brings you the findings list of a release. For each finding you either have its cause fixed or accept it with a reason. The lead records an acceptance under your name with `cm governance accept`, as [Run The Baseline Audit](../Tasks/Run-The-Baseline-Audit.md) gives it, and `cm governance findings` shows what was recorded. Where the release delivers an increment, the lead also gives you the `Plan:` lines of the audit's plan comparison and the files of each change, which the findings list leaves out. An acceptance can be withdrawn, and the finding is then open again.

You also decide the control day, which is the first day the rule governs the integration branch. The lead brings you the branch list from `cm change list`. Its `Date` column is in UTC, so a commit made late in the evening can have the next day's date. The control day is the day of the first pull request's commits, which is the first day a commit reached the branch through a pull request. A commit dated before that day reads `before control` and passes the branch check, the release audit, and the gate in a build that has the decisions file; the review reports still list its pull request. A commit dated on or after that day is judged by the rule, so the first pull request's own commits read `authorized` once their change is approved. A direct push made after the first pull request does not move the control day. Moving it later would pass that push, and every pull request commit before it, without a judgment by the rule. You accept each such push as a commit on the branch instead, and the lead records it with `cm governance settle`. The lead records the day as [Record The Control Change](../Tasks/Record-The-Control-Change.md) gives it.

The lead also brings you a commit pushed to the integration branch without a pull request, which the branch check and the gate report as `unauthorized`. Each build of the branch stops on that commit, and it stays on the branch whatever is done later, so you accept the commit with a reason. Where the work itself is not wanted, you also have it reverted by a new pull request. Before you decide, read the files the commit changed. A pushed commit belongs to no change, so `cm change show` does not list its files; read them on the server's commit page. In the project on the server, open Repos, then Commits, choose the integration branch, and open the commit whose id the branch list's `Commit` column gives. The lead brings you that page with the row, as [Check A Branch Before Integration Testing](../Tasks/Check-A-Branch-Before-Integration-Testing.md) gives under Person Who Pushed. A commit whose change the product owner will not approve reaches you the same way. For that commit, `cm change show <change-id>` lists the files under `Files:`, where `<change-id>` is the number in the row's `Change` column. The lead records the acceptance under your name with `cm governance settle`, as [Accept A Commit On The Branch](../Tasks/Accept-A-Commit-On-The-Branch.md) gives it, and the commit then passes the branch check, the gate, and each release audit.

An accepted finding lets the one release ship. It does not change the branch check or the gate, which go on stopping on the commit until the commit itself is accepted.

You review the Software Version Description before it goes. The lead gives you its evidence, which is the list of what the release contains and the audit with its open findings, as [Deliverable Evidence](../Reference/Deliverable-Evidence.md) lists it. [Release](Release.md) says under Order Of Work which kinds of release take the review. [Questions](../Reference/Questions.md) lists under Chief Engineer the questions the lead can answer for you.

### Decision Form

You run no kit command, and the lead records each decision. Give the lead each decision in writing, in a note or a message, with the values the lead types, so the lead composes no name, reason, or day. Your name is spelled as the server shows it. The table gives what you write for each kind of decision, and the command the lead records it with. [Exchanges](../Reference/Exchanges.md) names this table on the rows that pass a decision to the lead.

| Decision | What you write | How the lead records it |
| --- | --- | --- |
| Control day | The integration branch and the day, written as year, month, and day with hyphens. Your name, the reason in a few words, and the part of the program's CM plan that names the milestone | `cm governance control <day> --by <name> --reason <reason> --plan <plan-reference>`, as [Record The Control Change](../Tasks/Record-The-Control-Change.md) gives it |
| Control from an audited release | The tag of the last release audited before the kit, where the record of that audit is kept, and the result of comparing the tag's build with its recorded media. Your name, the reason, and the plan's part | `cm governance control --tag <control-tag> --audit <audit-reference> --by <name> --reason <reason> --plan <plan-reference>`, as the same page gives it |
| Fields of an acceptance | With the lead, before the lead proposes it: the classification, `minor` or `major` by the criteria of the program's CM plan; the justification, including what happens without the acceptance; the cause; the corrective action, its owner, and its due day; and any limitations. For a run, its first and last commits from the branch list's `Commit` column. Whether the work stands or is reverted by a new pull request, and where it is reverted, that the lead proposes the acceptance after the pull request that reverts it completes | `cm governance settle <commit>`, or `--from <from-commit> --through <through-commit>`, with the fields, as [Accept A Commit On The Branch](../Tasks/Accept-A-Commit-On-The-Branch.md) gives it |
| Disposition of an acceptance | The acceptance's identifier, after reading its evidence file, and whether it is approved, deferred, disapproved, or closed once its corrective action is done. Your name, and the reason where you give one | `cm governance settle <acceptance-id> --approve --by <name>`, or `--defer`, `--disapprove`, or `--close`, as the same page gives it |
| New due day of a corrective action | The acceptance's identifier and the day, when you review it at a release audit | `cm governance settle <acceptance-id> --reschedule --due <due-day> --by <name>`, as the same page gives it |
| Report period | Its end day, no further ahead than the settings file's `report_period_days` allows, and the acceptance's fields, its corrective action being the team's plan to meet the rule by that day | `cm governance settle --report --until <report-end-day>` with the fields, then its approval, as [Report For A Set Period](../Tasks/Report-For-A-Set-Period.md) gives it |
| Close of an audited release | The release's tag, once its findings list reads that it may ship. Your name, the reason, and the classification of the findings accepted at its audit | `cm governance close <tag> --by <name> --reason <reason>`, as [Close An Audited Release](../Tasks/Close-An-Audited-Release.md) gives it |
| Owner of a finding | The release's tag and the finding's value in the `Commit` column of the findings list. The owner's name and the due date | `cm governance assign <tag> <commit> --owner <owner> --due <day>`, as [Run The Baseline Audit](../Tasks/Run-The-Baseline-Audit.md) gives it |
| Acceptance of a finding | The release's tag and the finding's value in the `Commit` column. Your name and the reason | `cm governance accept <tag> <commit> --by <name> --reason <reason>`, as the same page gives it |
| Withdrawal of an acceptance or a close | The acceptance's identifier, or the release's tag and the finding, or the closed release's tag, and the word that it is withdrawn | The same command with `--withdraw` |
| Review of the Software Version Description | That the description may go with the release, or what stops it | In the lead's note. The kit keeps no record of the review |

## DBA Group

You script each database change a developer asks for, and you review the scripts the other members of the group write. What reaches you is a Feature the product owner approved, whose description gives the change, as [Ask For A Database Change](../Tasks/Ask-For-A-Database-Change.md) gives it. You write the script under the database's folder and bring it through a pull request that links the Feature, as [Make A Database Change](../Tasks/Make-A-Database-Change.md) gives it. Another member of the group approves the pull request, since the branch policy names the group as a required reviewer of the database folders; the server does not count the author's own vote. The team lead and a project lead approve it as they do every pull request into the integration branch.

You keep the design database, which the Database Design Description is built from, and the delivered database, which the release's scripts build. The settings file's `designs` section names both, on its `designed` and `delivered` lines, and the server they are on. You give the configuration management lead's login the right to read both, as [Give The Lead Access To The Database Designs](../Tasks/Give-The-Lead-Access-To-The-Database-Designs.md) gives it.

Where the team has neither database yet, you make both on that server. Name them after the database. The developer's Feature gives that name on its `Database` line, and the lead writes it after `designs.` in the settings file. The design database has `_Design` after the name and the delivered database `_Delivered`, so `TPS` has `TPS_Design` and `TPS_Delivered`, unless the configuration management lead asks for other names. Give the lead the two names with the server and its port, as the Database names and server row of [Exchanges](../Reference/Exchanges.md) gives it, and the lead writes the `designs` section from them. The definition scripts are the first database change you bring through a pull request, under the first change's Feature or under a Feature of their own, as [Make A Database Change](../Tasks/Make-A-Database-Change.md) gives it.

Before the merge, prove a script in a transaction you roll back, as Make A Database Change gives it, and apply it to neither database. Keep the design database current with each script you merge. When a release is tagged, apply the release's scripts to the delivered database, in name order, and tell the lead, as [Apply The Scripts Of A Release](../Tasks/Apply-The-Scripts-Of-A-Release.md) gives it. The lead then reads both databases at the tag and tells you when the readings are kept. Between the tag and that message, apply no script to either database, since a reading taken after a later script credits the next release's change to this one. Each time you apply a script, write a comment on the script's Feature that names the database and the script and says at which commit or tag you applied it and when. The lead reads the comment where the audit says a request is `not shown`.

The lead's audit of the design compares the readings at two releases, so it begins with the second release you apply scripts for, and the lead's comparison alone covers the first. To have the audit credit the first release's scripts too, take the delivered database back to the release before it and have the lead read it there, as Apply The Scripts Of A Release gives under Return To An Earlier Release. The kit refuses a reading of a database with no table, so this works only where the release before leaves a table in the database.

The kit reads three things from your work. It reads the scripts under the folders the settings file's `designs` section names, in each commit of a release. It reads the pull request's link to the Feature. It reads the objects of the two databases, from SQL Server's own list.

| What reaches you | Meaning | What you do |
| --- | --- | --- |
| A change that reads `not requested` | The delivered database's design changed, and no script of a linked pull request asked for it | Find who changed the database. Bring the change through a pull request linked to a Feature, or take it out |
| A request that reads `not shown` | A script asked for a change, and the delivered database does not show it | Apply the script to the delivered database |
| A difference between the design and delivered databases | The Database Design Description describes another database than the one that ships | Correct the design database or the scripts |

After each fix, the configuration management lead reads the database again and runs the audit or the comparison again. A finding the next run does not find reads `resolved`. One the chief engineer accepts reads `accepted`, and the release may ship with it.

## Systems Engineering Lead

You extract the part of the architecture model that a change touched, as an excerpt. You run no kit command. What reaches you is the names file of a change, from the configuration management lead, after the lead has listed the change's components and the team lead has read the list, as [Produce A Model Excerpt](../Tasks/Produce-A-Model-Excerpt.md) gives it. The file is a CSV file with a `Kind` column and a `Name` column, as [Excerpt Files](../Reference/Excerpt-Files.md) shows under Names File.

A `component` row names a component the change's files belong to, spelled as the file to component map spells it. An `interface` row names an interface with one of those components on a side, and gives the interface's name alone. Where you need the component on each side, ask the configuration management lead for the interfaces sheet, or read the sides in the model. The file leaves out the components the team lead marked as not affected. It names no file of the repository, so it can cross to your network.

You extract those components and interfaces from the architecture model, in the form your modeling tool writes, and you keep the excerpt with the model. Where the file names a component the model lacks, leave it out of the excerpt, and tell the configuration management lead and the database designer, who keeps the file to component map. The component for files outside the product, such as `Pipeline And Kit Files`, is one of these, as the step of [Fix The File To Component Map](../Tasks/Fix-The-File-To-Component-Map.md) that adds a row explains.

The kit keeps the component list and the names file, and no record of the excerpt. It reads no line of yours. [Governance](Governance.md) lists the component list check among the readings that say a release is ready, and `cm excerpt check` reads whether each change has its list, not whether the excerpt is written.

## Product Security Engineer

You scan a release and report its findings, and you build the monthly and quarterly updates. You run no kit command. What reaches you is the release's tag, from the configuration management lead, once the release is tagged and due to ship. The lead also tells you the form the results are loaded in.

You hand the lead the count of findings each scan tool reported, by category, in the scans sheet, whose layout [Release Files](../Reference/Release-Files.md) shows under Scans Sheet. A row names a scan tool and a category of finding, and gives the count of findings and the day of the scan. Spell each category as the security manager spells it, since the kit compares your categories with the manager's blocking categories.

Where a scan tool writes a SARIF file, you can hand the lead that file in place of the sheet, and the kit counts the findings at each level. One load reads a sheet or SARIF files, not both. So where one tool writes a SARIF file and another reports counts, put the counts of each tool in the sheet. Where a release's scans block it, the lead takes the findings to the security manager, and you answer the manager's questions about them.

The kit reads the sheet or the file through the lead's load, as [Record Scan Results And The Promotion Decision](../Tasks/Record-Scan-Results-And-The-Promotion-Decision.md) gives it, and keeps a release scan record for a tool and a category. It records no scanner's name. `cm release status` reads `clear`, `blocked`, or `exception` from those records, and the lead can tell you which. An update you build is tagged and recorded like a release, as [Release](Release.md) gives under Order Of Work.

## Security Manager

You name the categories of finding that stop a release, and you grant an exception where a release ships with a blocking finding. You run no kit command. What reaches you first is the configuration management lead's request for the blocking categories, before the first release's scans are loaded. You hand the lead the categories, and the lead writes them on the settings file's `blocking_categories` line, as [Settings File](../Reference/Settings-File.md) gives under Release Section.

Later, the lead brings you a release whose `Scans` row reads `blocked`, with the count of findings in a blocking category. For an exception, you hand the lead, in writing, your name as the server shows it and a reference that says where the exception is written down, such as a memo's number. The lead records it with `cm release exception`, as [Record Scan Results And The Promotion Decision](../Tasks/Record-Scan-Results-And-The-Promotion-Decision.md) gives it. An exception stays with the release when a later scans sheet is loaded. So where a later sheet adds a blocking finding, the lead brings it to you, and where the exception still stands, you give a new reference for it.

The kit reads the `blocking_categories` line, and the name and the reference the lead types after `--by` and `--reference`. It keeps the exception as a release decision record, and `cm release status` then reads `exception` with your name and the reference.

## Field Service Lead

You schedule the installs at the sites and act on each difference the site comparison lists. You run no kit command. What reaches you is the site comparison, from the configuration management lead, after the monthly install reports are loaded. It is a CSV file with one row for a site system whose latest install differs from what the system should run, and [Reports](../Reference/Reports.md) gives its columns under Site Comparison. The Check section of [Load Install Reports And Run The Site Comparison](../Tasks/Load-Install-Reports-And-Run-The-Site-Comparison.md) says what each value of the `Difference` column means and what is done next.

You hand the lead an answer for each row. For `release differs` or `updates differ`, say whether the sheet or the install is right. For `not installed`, say when the install is planned. For `not expected`, say whether the site system goes on the sheet. Where the sheet is wrong, the lead has it corrected at its source, as [Record What A Site Should Run](../Tasks/Record-What-A-Site-Should-Run.md) gives, and loads it again. Where the install is wrong or late, the lead waits for the next report.

The kit reads no line of yours. It reads the sheet of what each site system should run and the install table, and compares the two.

## Field Service Representative

You install releases and updates at a site and report each install. You run no kit command. What reaches you is the media of a release or an update, checked against its record before it shipped, and the install schedule from the field service lead. You hand the configuration management lead each install in the install table, whose layout [Install Files](../Reference/Install-Files.md) shows under Install Table, when the monthly reports are due. A row names the site system and the day of the install, and says what the system runs after the install, and Install Files says what goes in each column. Write the date as year, month, and day with hyphens, as in `2026-10-01`, and fill the `Case` cell where the install was done under a service case or work order.

The kit reads the table through the lead's load, as [Load Install Reports And Run The Site Comparison](../Tasks/Load-Install-Reports-And-Run-The-Site-Comparison.md) gives it, and keeps an install record for a row. It knows an install by its site, system, date, and release, so a row you send again corrects the install's other cells and adds no second install. A row whose date is written another way is skipped, and the lead asks you for the correction.
