# Roles

Each role that works with the system has a section below. Starting Point says what the role already knows and can do, and what it wants from the system, so each page can say what its reader brings. Your Work says what the role does. Handed To You and Handed On name what passes between the role and others. Read By The Kit says what the kits take from the role's work. Where a section says the kit, it means cm-kit. [Glossary](../Reference/Glossary.md) lists each role in its Roles table, and [Manual](../Manual.md) names each role's first page under First Page For Each Reader. [Exchanges](../Reference/Exchanges.md) describes each handoff between roles in one place.

## Project Administrator

### Starting Point

You run projects on the server: groups, permissions, policies, and iterations. The kit's settings file is new to you. You want the project set up the way the kit reads it, once, without coming back to fix it.

### Your Work

You set up the project on the server, following [Server Project](../Configuration/Server-Project.md). The configuration management lead gives you the values the settings file names, and that page takes you through them one by one.

### Handed To You

- The lead's list of settings values, and the names of the people who go in each group you make.
- A policy that reads `absent` or `different` in the lead's policy check, and a person the server refuses to let vote, push, or tag.
- A request for a Feature field's reference name, from the requirements developer or the lead.
- The lead's request to publish the manual as the project's wiki.

### Handed On

You give the lead each name as the server shows it. The lead then checks the policies with `cm pipeline policies`.

### Read By The Kit

The kit reads the moves into the approved state and the values of the fields you added. It reads the group each vote counted for, and the branch policies.

## Pipeline Engineer

### Starting Point

You write and run the server's YAML pipelines and keep a build agent. Building ATC and the kit's wheels is new to you. You want each build to run ATC and the gate and keep their evidence where the lead names.

### Your Work

You set up the build agent and the pipelines. [Build Agent](../Configuration/Build-Agent.md) and [Pipelines](../Configuration/Pipelines.md) have the steps, and [ATC](../Configuration/ATC.md) adds ATC to the pipeline. You also build your ATC's wheel from your clone of ATC and the program's patches, and make ATC's wheel folder. [Kits](../Installation/Kits.md) has the steps, under ATC Wheel Folder.

For ATC's evidence, the store step writes to the folder the lead names. Where the pipeline extends the compliance stage, the stage takes the folder from the `evidence_store` line of the app's settings file, so the lead changes it there and writes the stage again. With one settings file, you set the store step's `evidenceRoot` variable to that folder, and to the restored store's path after a restore. Where the lead's computer cannot open that folder, you bring the lead its contents before a collect. Evidence Store on [ATC](../Configuration/ATC.md) explains how the folder and the settings file go together.

### Handed To You

- The kit's wheel, from the configuration management lead.
- The project, set up by the project administrator.
- A build that fails with `refused the credential (401)`, or waits for an offline agent.
- A `build` policy that reads `absent` or `different` in the lead's check, since the build validation policy is yours.

### Handed On

- The pipeline's name, the evidence store's path, and each agent's checkout folder, to the lead for the settings file. You know an agent's checkout folder after the pipeline's first build on that agent.
- The ATC wheel folder, to the developers.
- The name of each pipeline that runs the gate, to the build engineer, when the pipeline gains the gate's step.

### Read By The Kit

The kit reads the pipeline's name from the build validation policy. It reads the token the pipeline's `env` line passes from its `cm-token` variable to the variable the settings file's `token_variable` line names, which is `CM_TOKEN` unless the line names another. With the split layout, it reads `settings.toml` and `workspace.toml` from the settings repository, at the tag the pipeline file's `ref:` line names, and `cm-repository.toml` from the top of the integration branch. With one settings file, it reads `settings.toml` at the top of the repository. It also reads the evidence store.

## Requirements Developer

### Starting Point

You turn the customer's change requests into requirements, and you work in Git and on the server's work items. The kit's export and ATC's requirement files are new to you. You want each change request to be a Feature with a branch and a complete requirement file.

### Your Work

You record the customer's change requests in the kit and make a Feature and a feature branch for each one. Change Request Export on [Change Requests](../User-Guide/cm-kit/Change-Requests.md) has the steps. You also have ATC write a requirement file for each change request in the repository, and complete the files. Requirement Files on [Change Requests](../User-Guide/cm-kit/Change-Requests.md) has those steps.

Before you complete the requirement files, ask the responsible engineers about safety and security. See Responsible Engineer below.

Where the project's change requests are on the server already as work items of another type, a Feature is still made for each. See Work Items on [Server Requirements](../Reference/Server-Requirements.md). Convert the export and create the Features first. Then settle with the lead whether they are closed or parented under the Features.

### Handed To You

- The export, which you take from the customer's tracker, or which the customer sends you.
- The project's workspace folder, from the configuration management lead, so you can add the `intake` sections to its settings file. The lead also gives you the names of the responsible engineers.
- The reference name of each Feature field those sections name, from the project administrator.
- The parents report's table of requirements that lack a parent paragraph, from the lead, for a release. See Requirements Lacking A Parent on [Trace Reports](../User-Guide/cm-kit/Trace-Reports.md).

### Handed On

- The ids of the Features the create report lists as `created`, to the product owner for approval. A Feature `cm intake create` makes is titled with the change request's number and title. The fields the export maps are filled in, and its description is the text of the document's `## Description` section. The request's rows are in the requirement file, so tell the owner to read the file too.
- The feature branches' names, which are the same ids, to the developers.
- The branch's name and each requirement file's path, to the product owner once the files are pushed, so the owner reads the safety and security lines before approving.
- The branch's name, to the developers once the files are pushed, so they bring the files into their work.

The developer, not you, fills the Feature's requirement field with the requirement's identifier.

### Read By The Kit

The kit reads the `intake` sections of the settings file and the export's documents. It reads the Features and branches it made for you. Once the work item load has run, `cm intake list` shows each Feature with its approval. Where the settings file names the requirements folder, the list also says whether each change request's requirement file is in that folder.

## Product Owner

### Starting Point

You decide which changes the team works, on the server's board. You need no Git and no command line. You want each approval you give to count, and to see which changes wait on you.

### Your Work

You approve a change by moving its work item into the approved state on the server. Your approval says the team refined the change and it is ready to work. The customer's board approved each change request before it reached the team, and your approval comes after that one.

To approve, open the Feature, or the Bug whose Parent field is blank, choose the approved state in its State box, and save. The server records your name and the time you saved, and the kit shows them as `Approved by` and `Approved at`. The approved state's name is the settings file's `approved_state` line, `Approved` unless the line names another. The move needs `Edit work items in this node` on the project's area. You also need to be in the product owners' group. See Groups on [Server Project](../Configuration/Server-Project.md).

The kit reads a move on a Feature or a parentless Bug alone. Where the project keeps its change requests as work items of its own type, your approval goes on the Feature made for each. See Work Items on [Server Requirements](../Reference/Server-Requirements.md).

| Fact | Effect |
| --- | --- |
| Your approval stands while the change moves on to later states | A Feature that is active or closed still reads as approved |
| Moving a change back to the state it started in, or to a state the settings file names as withdrawn, such as `Removed`, withdraws your approval | The change's commits read `unapproved`, and its builds stop at the gate |
| A Bug whose Parent field is blank is a change in its own right | It waits on your approval like a Feature. A Bug filed under a Feature is covered by that Feature's approval |
| The settings file can list the people who may approve | An approval by a person off that list does not count. Tell the configuration management lead before another person approves in your place |

### Safety And Security Lines

Before you approve a change, read whether its requirements bear on safety and on security. The responsible engineers decide that, and the requirement file has their answer on its safety and security lines. See [ATC Artifacts](../Reference/ATC-Artifacts.md).

Open the file on the server's Files page with the branch the requirements developer named selected, or under the Files tab of the pull request the Feature links. The pull request's description names the engineers who answered. Where it says instead that the answer is the requirements developer's own reading, ask the engineers before you approve. Where their answer differs from the file's, have the requirements developer correct the file, with the rationale line a `Yes` needs, and read it again before you approve.

A Feature for a database change takes the requirement file of the change it serves. Read the Feature's description, which gives the items Database Change on [Development](../User-Guide/cm-kit/Development.md) lists. Then read the safety and security lines of that change's requirement file, which the Feature links under Related.

### Handed To You

- A Feature to approve, by its id, from the person who made it. The requirements developer sends the ids of Features made from change requests. A developer sends the id of a Feature for a database change. The pipeline engineer sends the id of the Feature for the pipeline setup. See [Pipelines](../Configuration/Pipelines.md) and [ATC](../Configuration/ATC.md).
- A stopped build's `unapproved` or `bypassed` row, from the build engineer. See Stopped Builds on [Change Control](../Troubleshooting/Change-Control.md).

A Feature made from a change request is titled with the request's number and title. The fields the export maps are filled in, and its description is the text of the document's `## Description` section. The requirement file has the request's rows, and the requirements developer names it to you with its branch. You approve a setup Feature on its description, which says what its pull request brings, and on the pull request's files.

### Handed On

Where you will not approve a change whose work is merged, the commit goes to the chief engineer, who has the work reverted and accepts the commit. Where the settings file lists the people who may approve, your name on its `approvers` line is spelled as the server shows it in the work item's History tab.

The pull request that brings the requirement files to the integration branch completes after you approve the Feature it links. The person who completes it keeps that order. The server's branch policies read the pull request's link and its build, not the Feature's state. The configuration management lead can send you the approved changes report, which lists the changes in the approved state. Requirement Files on ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md) says where the file is, and Product Owner on [Questions](../Reference/Questions.md) lists the questions the lead can answer for you.

## Responsible Engineer

### Starting Point

You know the product's safety and security concerns. You need no Git and no command line. You want each requirement that bears on safety or security marked as one before it is worked.

### Your Work

You decide whether a requirement bears on safety and on security.

### Handed To You

Each change request the requirements developer is about to turn into a requirement file, with the export document's text. It comes before the developer starts Requirement Files on [Change Requests](../User-Guide/cm-kit/Change-Requests.md). The configuration management lead gives the requirements developer your name.

### Handed On

You give the requirements developer `Yes` or `No` for safety, and `Yes` or `No` for security, with the reason for a `Yes`. The developer writes the answers on the file's `Safety Relevant` and `Security Relevant` lines and your reasons on the rationale lines, and names you in the pull request's description. See Requirements on [ATC Artifacts](../Reference/ATC-Artifacts.md). The product owner reads the lines before approving the change.

### Read By The Kit

ATC reads your answers on the requirement file's safety and security lines. It refuses a file whose line reads `UNSPECIFIED`, so the pull request's build stops until your answer is written. The kit reads ATC's run and leaves the lines to ATC. See Questions With No Command on [Questions](../Reference/Questions.md).

## Developer

### Starting Point

You write the product's code and tests in Git and open pull requests on the server. ATC and the trace comments it reads may be new to you. You want your commit accepted and your build passing on the first push.

### Your Work

Your work is on the server and in the repository, and the kit reads it there. Developer Work on [Development](../User-Guide/cm-kit/Development.md) follows your work from the change that asks for it to the build of the integration branch. Pull Request on [Development](../User-Guide/cm-kit/Development.md) and ATC Files on [Development](../User-Guide/cm-kit/Development.md) have the steps.

### Handed To You

- An approved change, by the Feature's id and its branch, from the requirements developer.
- The work item under that Feature that is yours, from your team lead.
- A requirement file from the requirements developer, where you run ATC.
- The review's comments.

### Handed On

A pull request that links your work item, with its definition of done filled, and the change's requirement field filled with the requirements the work implements.

### Read By The Kit

The kit reads your work from the server and the repository. It reads the pull request's link to your work item, and follows it to the change. It reads the checked and open items of the definition of done, the unit test evidence item among them. Where you run ATC, it reads, through ATC's run, the trace comments round the code and the identifiers and tags of the ATC files. Stopped Builds on [Development](../User-Guide/cm-kit/Development.md) says what to do when a build or the unit test audit names your pull request.

## Reviewer

### Starting Point

You read code and vote on pull requests on the server. You need no command line for the votes. You want your vote to count and the matrix or transfer you read to be the right one.

### Your Work

You read a pull request and vote on it. Review on [Development](../User-Guide/cm-kit/Development.md) has the steps. The kit counts two votes as approvals, Approve and Approve with suggestions, and reads who voted and when. The server does not count a vote from the account that opened the pull request, so you vote from another account than the author's.

For a release, you read its traceability matrix, which lists each requirement beside the code and the tests that trace to it. The configuration management lead gives you the matrix and says which rows stay and why. See Matrix Lists on [Trace Reports](../User-Guide/cm-kit/Trace-Reports.md).

For a transfer, you read the files before they cross between networks, and the requester names you on the transfer request. Transfer on [Transfers](../User-Guide/cm-kit/Transfers.md) has the steps. Before a transfer of the record export, the files you read are the ones Warehouse on [Reports](../User-Guide/cm-kit/Reports.md) writes.

### Read By The Kit

A pull request completed before a person other than its author approved it reads `self-approved` or `no approval` in the peer review report and the unit test audit, and the team lead answers for it. Where the configuration management lead asks you to read merged work after such a finding, your reading goes in the lead's note, which is the one record of it.

## Team Lead

### Starting Point

You lead developers and review their pull requests on the server. You want each pull request into the integration branch to meet the definition of done before you approve it.

### Your Work

You and a project lead approve each pull request into the integration branch, and that approval is the unit test audit. Before you vote, read the definition of done in the description, and its unit test evidence item. Review on [Development](../User-Guide/cm-kit/Development.md) has the steps.

Each group needs a voter other than the pull request's author among its members. A vote from a member of both groups counts for both, and the audit then names that one person as team lead and project lead. The developer who opened the pull request completes it as a squash once it is approved. The kit reads from the server who completed it, and its checks judge the votes alone.

A developer's branch sometimes has the commits of another pull request in it, such as the pipeline setup's or the requirement files'. That other pull request completes first. The developer then merges the integration branch into their branch, pushes, and completes after the votes. See Integration Branch Changes under Developer Work on [Development](../User-Guide/cm-kit/Development.md).

### Votes That Count

Your vote counts as the team lead's when the server records it as a member of the group the settings file's `team_lead_group` line names. That is `Team Leads` unless the line names another, in the server's form `[<project>]\Team Leads`. The server records the group on a vote only where the group is on the pull request's reviewer list, which the required reviewers policy puts there. A vote given as an individual reviewer, or on a pull request completed before the policy existed, counts as an individual reviewer's vote alone. The vote has to be Approve or Approve with suggestions, given after the developer's last push.

### Release Branch

A release branch is a branch whose Limit merge types policy allows the Basic merge alone. See Branch Policies on [Server Requirements](../Reference/Server-Requirements.md). The configuration management lead names it to you.

Where your team keeps one, bring the integration branch into it with a pull request from the integration branch into the release branch. Complete it with the server's `Merge (no fast forward)`, which is the Basic merge. The branch's commits then reach the release branch as themselves, and the release audit reads them there. You need `Contribute` on the release branch, which Server Requirements lists under Permissions.

### Handed To You

| Report | What it brings you |
| --- | --- |
| Peer review report | A pull request completed before a person other than its author approved it. Tell the configuration management lead how that work was reviewed, so the answer can go with the report |
| Unit test audit | A pull request completed with the branch policies bypassed, with its link to a change missing, or before a person other than its author approved it. With ATC's evidence store named in the settings file, also one whose latest ATC run failed or whose run the store lacks. For you to say why |
| Component list | The components a change touched, for you to say which the change did not affect. The configuration management lead marks the ones you name. Excerpt on [Model Excerpts](../User-Guide/cm-kit/Model-Excerpts.md) |

The unit test audit's findings that come to you are these, each with what you do. Unit Test Audit on [Change Control](../User-Guide/cm-kit/Change-Control.md) says what goes in the configuration management lead's note.

| Finding | What you do |
| --- | --- |
| `team lead approval missing` | Read the merged work, and give the lead your reading for the note. Where you approved and the vote did not count, one of these happened. You opened the pull request. A push after your vote reset it. You voted before the project administrator added you to the group. The group's name in the settings file differs from the server's, which the lead checks |
| `approval before the last push` | Read the changes of the last push, for the note |
| `self-approved`, or `no approval` | Have another person read the merged work, for the note |
| `definition of done items open`, or `unit test evidence missing` | Ask the developer why, and give the answer for the note |
| `more than one change:`, then ids | Have the developer remove the links to work under the wrong change |
| `policies bypassed` | Say why the pull request was completed with the policies bypassed |
| `ATC gates failed`, or `no ATC run` | Say why the pull request was completed with its ATC run failed, or have the lead collect the runs. The store's runs come from builds of a pull request's commits, so a pull request that brought zero commits stays `no ATC run`. Unit Test Audit on [Change Control](../User-Guide/cm-kit/Change-Control.md) |

A pull request completed with the branch policies bypassed and its change unapproved reads `bypassed`, and the checks stop on it. Team Lead on [Questions](../Reference/Questions.md) lists the questions the lead can answer for you.

## Project Lead

### Starting Point

You lead the project and approve pull requests on the server with the team lead. You want the unit test audit to pass on the votes you give.

### Your Work

You approve each pull request into the integration branch with the team lead, and the two approvals are the unit test audit. Before you vote, read the definition of done in the description, and its unit test evidence item. Review on [Development](../User-Guide/cm-kit/Development.md) has the steps.

### Votes That Count

Your vote counts as a project lead's when the server records it as a member of the group the settings file's `project_lead_group` line names. That is `Project Leads` unless the line names another, in the server's form `[<project>]\Project Leads`. The server records the group on a vote only where the group is on the pull request's reviewer list, which the required reviewers policy puts there. A vote given as an individual reviewer, or on a pull request completed before the policy existed, counts as an individual reviewer's vote alone. The vote has to be Approve or Approve with suggestions, given after the developer's last push. A vote from a member of your group and the team lead group counts for both.

### Handed To You

Two of the unit test audit's findings come to you.

- `project lead approval missing` is a pull request completed before a member of your group approved it. Read the merged work, and give the configuration management lead your reading for the note.
- `approval before the last push` is a pull request a developer pushed to after your approval. Read the changes of the last push.

Where you approved and the vote did not count, one of these happened. You opened the pull request. A push after your vote reset it. You voted before the project administrator added you to the group. The group's name in the settings file differs from the server's, which the lead checks.

## Build Engineer

### Starting Point

You know Git tags and the server's pipelines. You want each release tagged at the right commit and each stopped build moving again.

### Your Work

You tag each release's commit, and you act when the gate stops a build. Release Tag on [Releases](../User-Guide/cm-kit/Releases.md) and Stopped Builds on [Change Control](../Troubleshooting/Change-Control.md) have the steps.

### Handed To You

- The commit a release is built from, which the configuration management lead names when the release is due. For a release the lead names by its version alone, tag the head of the integration branch in the form the repository's tags follow, and tell the lead the commit and the form. See Release Tag on [Releases](../User-Guide/cm-kit/Releases.md).
- A build that fails at the gate's step.
- The name of each pipeline that runs the gate, from the pipeline engineer.
- A request for a build of the integration branch at a commit, from the lead, such as the one a tag marks, so the store gets a run of that commit. See Build Of One Commit on [Change Control](../Troubleshooting/Change-Control.md).

### Handed On

You give the lead the tag's name, and each flagged row of a stopped build to the person its status names. Build Engineer on [Questions](../Reference/Questions.md) lists the questions the lead can answer for you.

### Read By The Kit

The kit reads the tag's name, which it matches against the forms the settings file's `release.types` lines give, who tagged it, and the commit it marks. It keeps a stopped build's `cm-evidence` artifact.

## Configuration Management Lead

### Starting Point

You know configuration management practice, Git, PowerShell, and the server. You run the kits on your computer. You want every change tied to an approval, every release recorded and audited, and the status reports true.

### Your Work

You run cm-kit, and you keep the CM database with the CMDB module. [Installation](../Installation.md) sets the system up, and [User Guide](../User-Guide.md) groups your daily pages by occasion, from loading the work to a release. [Exchanges](../Reference/Exchanges.md) lists each handoff. This table gives the ones that come to you and the ones you make.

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
| From the service owners | The facts of each shared service for the register, in the columns [Service Files](../Reference/Service-Files.md) lists, through the CMDB module's exchange where the team runs it |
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

### Shared Services

The shared services the team runs are your record too. You load their register and list those near the end of support. Service Register on [Shared Services](../User-Guide/cm-kit/Shared-Services.md) has the steps. You also check the requests and changes on the server against the register. See Service Request on [Shared Services](../User-Guide/cm-kit/Shared-Services.md) and Service Change on [Shared Services](../User-Guide/cm-kit/Shared-Services.md). You name the work item types the requests and the changes are, from the project's types. See Service Section on [Settings File](../Reference/Settings-File.md).

### Read By The Kit

The kit reads your settings file, the names you type after `--by`, `--owner`, `--agent`, and the like, and the decisions file you bring to the integration branch.

## Analyst

### Starting Point

You know the configuration management lead's questions and can run commands in PowerShell or Git Bash. You work from the lead's workspace folders. You want each check run and each report shown on time.

### Your Work

You run the loads and the checks with the configuration management lead, from the lead's workspace folder for each project, and you show the status reports. [User Guide](../User-Guide.md) names you beside the lead on those pages, and [Questions](../Reference/Questions.md) lists the lead's questions, which are yours too.

### Handed On

You give the lead the result of each check and each report you run, with the files under `output/reports`, and the lead hands the result to its readers. See [Exchanges](../Reference/Exchanges.md). A flagged row goes to the lead the same way. The lead takes it to the person this table names, who acts on it or decides, and the lead records the decision.

| Finding | Where it shows | Who acts or decides |
| --- | --- | --- |
| A commit that reads `unauthorized` | The branch check. See Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md) | The chief engineer |
| A commit that reads `unlinked` | The branch check | The developer, who links the pull request to work under a Feature or a parentless Bug. See Pull Request on [Development](../User-Guide/cm-kit/Development.md). Where the project keeps its changes as work items of another type, the configuration management lead, who names the type in the `change_types` line |
| A commit that reads `unapproved` | The branch check | The product owner, who approves the change. Where the owner will not approve it, the chief engineer |
| A commit that reads `bypassed` | The branch check | The product owner, who approves the change, or the chief engineer. The team lead says why the pull request was completed with the policies bypassed |
| A pull request the unit test audit flags | Unit Test Audit on [Change Control](../User-Guide/cm-kit/Change-Control.md) | The team lead, or the project lead for its own approval |

## Chief Engineer

### Starting Point

You decide for the program: findings, control days, pushed commits, and the Software Version Description. You need no command line. You want each decision you make recorded once, in the form the kit reads.

### Release Findings

You decide what happens to a finding of a release audit. A finding is a commit the audit flags, or a difference in the release's database design that the design audit or the design comparison found. See Design Audit on [Database Designs](../User-Guide/cm-kit/Database-Designs.md).

The configuration management lead brings you the findings list of a release. For each finding, you either have its cause fixed or accept it with a reason. The lead records an acceptance under your name with `cm governance accept`, and `cm governance findings` shows what was recorded. See Baseline Audit on [Releases](../User-Guide/cm-kit/Releases.md). Where the release delivers an increment, the lead also gives you the `Plan:` lines of the audit's plan comparison and the files of each change, which the findings list leaves out. An acceptance can be withdrawn, and the finding is then open again.

An accepted finding lets the one release ship. It does not change the branch check or the gate, which go on stopping on the commit until the commit itself is accepted.

### Control Day

You also decide the control day, which is the first day the rule governs the integration branch. The lead brings you the branch list from `cm change list`. Its `Date` column is in UTC, so a commit made late in the evening can have the next day's date.

The control day is the day of the first pull request's commits, which is the first day a commit reached the branch through a pull request. A commit dated before that day reads `before control`, and passes the branch check, the release audit, and the gate in a build that has the decisions file. The review reports still list its pull request. A commit dated on or after that day is judged by the rule, so the first pull request's own commits read `authorized` once their change is approved.

A direct push made after the first pull request does not move the control day. Moving the day past that push would mark it, and every pull request commit before it, `before control`, and the checks would pass them all as they stand. Accept each such push as a commit on the branch instead, and the lead records it with `cm governance settle`. The lead records the day. See Control Change on [Governance](../User-Guide/cm-kit/Governance.md).

### Pushed Commits

The lead also brings you a commit pushed straight to the integration branch, outside a pull request, which the branch check and the gate report as `unauthorized`. Each build of the branch stops on that commit, and it stays on the branch whatever is done after it, so you accept the commit with a reason. Where the work itself is not wanted, you also have it reverted by another pull request.

Before you decide, read the files the commit changed. A pushed commit is outside each change, so `cm change show` leaves out its files. Read them on the server's commit page. In the project, open Repos, then Commits, choose the integration branch, and open the commit whose id the branch list's `Commit` column gives. The lead brings you that page with the row. See Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md).

A commit whose change the product owner will not approve comes to you the same way. For that commit, `cm change show <change-id>` lists the files under `Files:`, where `<change-id>` is the number in the row's `Change` column. The lead records the acceptance under your name with `cm governance settle`, and the commit then passes the branch check, the gate, and each release audit. See Acceptance on [Governance](../User-Guide/cm-kit/Governance.md).

### Software Version Description

You review the Software Version Description before it goes. The lead gives you its evidence, which is the list of what the release contains and the audit with its open findings. See [Deliverable Evidence](../Reference/Deliverable-Evidence.md). Order Of Work on Release Kinds on [Concepts](../User-Guide/cm-kit/Concepts.md) says which kinds of release take the review. Chief Engineer on [Questions](../Reference/Questions.md) lists the questions the lead can answer for you.

### Decision Form

The lead records each decision with the kit. Give the lead each decision in writing, in a note or a message, with the values the lead types, so each name, reason, and day the lead types is yours. Your name is spelled as the server shows it. The table gives what you write for each kind of decision, and the command the lead records it with. [Exchanges](../Reference/Exchanges.md) names this table on the rows that pass a decision to the lead.

| Decision | What you write | How the lead records it |
| --- | --- | --- |
| Control day | The integration branch and the day, written as year, month, and day with hyphens. Your name, the reason in a few words, and the part of the program's CM plan that names the milestone | `cm governance control <day> --by <name> --reason <reason> --plan <plan-reference>`. See Control Change on [Governance](../User-Guide/cm-kit/Governance.md) |
| Control from an audited release | The tag of the last release audited before the kit, where the record of that audit is kept, and the result of comparing the tag's build with its recorded media. Your name, the reason, and the plan's part | `cm governance control --tag <control-tag> --audit <audit-reference> --by <name> --reason <reason> --plan <plan-reference>`. See Control Change on [Governance](../User-Guide/cm-kit/Governance.md) |
| Fields of an acceptance | With the lead, before the lead proposes it. The classification is `minor` or `major` by the criteria of the program's CM plan. The justification says what happens if the acceptance is refused. Then the cause, the corrective action with its owner and due day, and any limitations. For a run, its first and last commits from the branch list's `Commit` column. Whether the work stands or is reverted by another pull request. Where it is reverted, the lead proposes the acceptance after the pull request that reverts it completes | `cm governance settle <commit>`, or `--from <from-commit> --through <through-commit>`, with the fields. See Acceptance on [Governance](../User-Guide/cm-kit/Governance.md) |
| Disposition of an acceptance | The acceptance's identifier, after reading its evidence file, and whether it is approved, deferred, disapproved, or closed once its corrective action is done. Your name, and the reason where you give one | `cm governance settle <acceptance-id> --approve --by <name>`, or `--defer`, `--disapprove`, or `--close`. See Acceptance on [Governance](../User-Guide/cm-kit/Governance.md) |
| Moved due day of a corrective action | The acceptance's identifier and the day, when you review it at a release audit | `cm governance settle <acceptance-id> --reschedule --due <due-day> --by <name>`. See Acceptance on [Governance](../User-Guide/cm-kit/Governance.md) |
| Report period | Its end day, within the days the settings file's `report_period_days` line allows, and the acceptance's fields, its corrective action being the team's plan to meet the rule by that day | `cm governance settle --report --until <report-end-day>` with the fields, then its approval. See Report Period on [Governance](../User-Guide/cm-kit/Governance.md) |
| Close of an audited release | The release's tag, once its findings list reads that it may ship. Your name, the reason, and the classification of the findings accepted at its audit | `cm governance close <tag> --by <name> --reason <reason>`. See Baseline Audit on [Releases](../User-Guide/cm-kit/Releases.md) |
| Owner of a finding | The release's tag and the finding's value in the `Commit` column of the findings list. The owner's name and the due date | `cm governance assign <tag> <commit> --owner <owner> --due <day>`. See Baseline Audit on [Releases](../User-Guide/cm-kit/Releases.md) |
| Acceptance of a finding | The release's tag and the finding's value in the `Commit` column. Your name and the reason | `cm governance accept <tag> <commit> --by <name> --reason <reason>`. See Baseline Audit on [Releases](../User-Guide/cm-kit/Releases.md) |
| Withdrawal of an acceptance or a close | The acceptance's identifier, or the release's tag and the finding, or the closed release's tag, and the word that it is withdrawn | The same command with `--withdraw` |
| Withdrawal of a control commit or a control release | The branch, your name, and the reason | `cm governance control --withdraw --by <name> --reason <reason>`. See Control Change on [Governance](../User-Guide/cm-kit/Governance.md) |
| Review of the Software Version Description | That the description may go with the release, or what stops it | In the lead's note, which is the review's one record |

## DBA Group

### Starting Point

You write and review SQL scripts for the program's databases and run them on the database servers. The kit's database folders and readings are new to you. You want each script merged, proved, and at the release's tag in the delivered database.

### Your Work

You script each database change a developer asks for, and you review the scripts the other members of the group write. Write the script under the database's folder, and bring it through a pull request that links the Feature. Database Change on [Development](../User-Guide/cm-kit/Development.md) has the steps. Another member of the group approves the pull request, since the branch policy names the group as a required reviewer of the database folders, and the server does not count the author's own vote. The team lead and a project lead approve it as they do every pull request into the integration branch.

Before the merge, prove a script in a transaction you roll back, and apply it to neither database. See Database Change on [Development](../User-Guide/cm-kit/Development.md). Keep the design database current with each script you merge.

### Design And Delivered Databases

You keep the design database, which the Database Design Description is built from, and the delivered database, which the release's scripts build. The settings file's `designs` section names both, on its `designed` and `delivered` lines, with the server they are on. You give the configuration management lead's login the right to read both. See Design Databases on [CM Tables](../Configuration/CM-Tables.md).

Where the team has neither database yet, make both on that server, named after the database. The developer's Feature gives that name on its `Database` line, and the lead writes it after `designs.` in the settings file. The design database has `_Design` after the name and the delivered database `_Delivered`, so `Planner` has `Planner_Design` and `Planner_Delivered`, unless the lead asks for other names. Give the lead the two names with the server and its port, and the lead writes the `designs` section from them. See the Database names and server row of [Exchanges](../Reference/Exchanges.md). The definition scripts are the first database change you bring through a pull request, under the first change's Feature or under a Feature of their own. See Database Change on [Development](../User-Guide/cm-kit/Development.md).

### Release Scripts

When a release is tagged, apply the release's scripts to the delivered database, in name order, and tell the lead. Release Scripts on [Database Designs](../User-Guide/cm-kit/Database-Designs.md) has the steps. The lead then reads both databases at the tag, and tells you when the readings are kept. Hold the next release's scripts until that message, since a reading taken after one of them credits that release's change to this one.

Each time you apply a script, write a comment on the script's Feature that names the database and the script, and says at which commit or tag you applied it and when. The lead reads the comment where the audit says a request is `not shown`.

The lead's audit of the design compares the readings at two releases, so it begins with the second release you apply scripts for, and the lead's comparison alone covers the first. To have the audit credit the first release's scripts too, take the delivered database back to the release before it and have the lead read it there. See Return To The Release Before on [Database Designs](../User-Guide/cm-kit/Database-Designs.md). The kit reads a database that has at least one table, so this works where the release before leaves a table in the database.

### Handed To You

- A Feature the product owner approved, whose description gives the change. See Database Change on [Development](../User-Guide/cm-kit/Development.md).
- The audit's findings, from the lead.

| Finding | Meaning | What you do |
| --- | --- | --- |
| A change that reads `not requested` | The delivered database's design changed outside the scripts of the linked pull requests | Find who changed the database. Bring the change through a pull request linked to a Feature, or take it out |
| A request that reads `not shown` | A script asked for a change, and the delivered database does not show it | Apply the script to the delivered database |
| A difference between the design and delivered databases | The Database Design Description describes another database than the one that ships | Correct the design database or the scripts |

After each fix, the configuration management lead reads the database again, and runs the audit or the comparison again. A finding the next run does not find reads `resolved`. One the chief engineer accepts reads `accepted`, and the release may ship with it.

### Read By The Kit

The kit reads three things from your work. It reads the scripts under the folders the settings file's `designs` section names, in each commit of a release. It reads the pull request's link to the Feature. It reads the objects of the two databases, from SQL Server's own list.

## Systems Engineering Lead

### Starting Point

You keep the architecture model in your modeling tool. You need no command line. You want the excerpt for a change to show the components the change touched.

### Your Work

You extract the part of the architecture model that a change touched, as an excerpt, in your modeling tool. Extract the components and interfaces the names file lists from the architecture model, in the form your modeling tool writes, and keep the excerpt with the model.

Where the file names a component the model lacks, leave it out of the excerpt. Tell the configuration management lead and the database designer, who keeps the file to component map. The component for files outside the product, such as `Pipeline And Kit Files`, is one of these. See File To Component Map on [Model Excerpts](../User-Guide/cm-kit/Model-Excerpts.md).

### Handed To You

The names file of a change, from the configuration management lead, after the lead listed the change's components and the team lead read the list. See Excerpt on [Model Excerpts](../User-Guide/cm-kit/Model-Excerpts.md). The file is a CSV file with a `Kind` column and a `Name` column. See Names File on [Excerpt Files](../Reference/Excerpt-Files.md).

A `component` row names a component the change's files belong to, spelled as the file to component map spells it. An `interface` row names an interface with one of those components on a side, and gives the interface's name alone. Where you need the component on each side, ask the lead for the interfaces sheet, or read the sides in the model. The file leaves out the components the team lead marked as not affected. It names components and interfaces alone, so it can cross to your network.

### Read By The Kit

The kit keeps the component list and the names file. The excerpt stays with the model, outside the kit. Decisions on [Concepts](../User-Guide/cm-kit/Concepts.md) lists the component list check among the readings that say a release is ready, and `cm excerpt check` reads whether each change has its list.

## Product Security Engineer

### Starting Point

You scan releases and build the monthly and quarterly updates. You want your results loaded in the form the kit reads, so a release's scan row is right.

### Your Work

You scan a release and report its findings, and you build the monthly and quarterly updates. The configuration management lead loads your results into the kit. An update you build is tagged and recorded like a release. See Order Of Work under Release Kinds on [Concepts](../User-Guide/cm-kit/Concepts.md).

### Handed To You

The release's tag, from the configuration management lead, once the release is tagged and due to ship. The lead also tells you the form the results are loaded in.

### Handed On

You give the lead the count of findings each scan tool reported, by category, in the scans sheet. Scans Sheet on [Release Files](../Reference/Release-Files.md) shows its layout. A row names a scan tool and a category of finding, and gives the count of findings and the day of the scan. Spell each category as the security manager spells it, since the kit compares your categories with the manager's blocking categories.

Where a scan tool writes a SARIF file, you can give the lead that file in place of the sheet, and the kit counts the findings at each level. One load reads a sheet or SARIF files, not both. So where one tool writes a SARIF file and another reports counts, put the counts of each tool in the sheet. Where a release's scans block it, the lead takes the findings to the security manager, and you answer the manager's questions about them.

### Read By The Kit

The kit reads the sheet or the file through the lead's load, and keeps a release scan record for a tool and a category. See Scans on [Releases](../User-Guide/cm-kit/Releases.md). It records the tool and the category, and leaves out who ran the scan. `cm release status` reads `clear`, `blocked`, or `exception` from those records, and the lead can tell you which.

## Security Manager

### Starting Point

You set the program's security policy. You need no command line. You want each release with a blocking finding stopped until you grant an exception.

### Your Work

You name the categories of finding that stop a release, and you grant an exception where a release ships with a blocking finding. The configuration management lead records both with the kit.

### Handed To You

- First, the configuration management lead's request for the blocking categories, before the first release's scans are loaded.
- Later, a release whose `Scans` row reads `blocked`, with the count of findings in a blocking category.

### Handed On

You give the lead the categories, and the lead writes them on the settings file's `blocking_categories` line. See Release Section on [Settings File](../Reference/Settings-File.md).

For an exception, you give the lead, in writing, your name as the server shows it and a reference that says where the exception is written down, such as a memo's number. The lead records it with `cm release exception`. See Scans on [Releases](../User-Guide/cm-kit/Releases.md). The lead can record it only while the release's scans read `blocked`. An exception stays with the release when another scans sheet is loaded. The lead brings you each blocking finding that sheet adds. Give another reference for an exception that still stands, and the lead records it in place of the first.

### Read By The Kit

The kit reads the `blocking_categories` line, and the name and the reference the lead types after `--by` and `--reference`. It keeps the exception as a release decision record, and `cm release status` then reads `exception` with your name and the reference.

## Field Service Lead

### Starting Point

You schedule installs at the sites. You need no command line. You want each site running the release it should, and each difference found before the site does.

### Your Work

You schedule the installs at the sites, and act on each difference the site comparison lists. The configuration management lead runs the comparison and brings it to you.

### Handed To You

The site comparison, from the configuration management lead, after the monthly install reports are loaded. It is a CSV file with one row for a site system whose latest install differs from what the system should run. Site Comparison on [Reports](../Reference/Reports.md) gives its columns. The Check section of Site Comparison on [Sites](../User-Guide/cm-kit/Sites.md) says what each value of the `Difference` column means and what is done next.

### Handed On

You give the lead an answer for each row.

- For `release differs` or `updates differ`, say whether the sheet or the install is right.
- For `not installed`, say when the install is planned.
- For `not expected`, say whether the site system goes on the sheet.

Where the sheet is wrong, the lead has it corrected at its source, and loads it again. See Expected Installs on [Sites](../User-Guide/cm-kit/Sites.md). Where the install is wrong or late, the lead waits for the next report.

### Read By The Kit

The kit reads the sheet of what each site system should run and the install table, and compares the two. Your answers reach the kit through the lead's corrections to the sheet.

## Field Service Representative

### Starting Point

You install releases at sites. You need no command line. You want each install reported once, in the table the lead loads.

### Your Work

You install releases and updates at a site, and report each install. The configuration management lead loads your install table into the kit.

### Handed To You

The media of a release or an update, checked against its record before it shipped, and the install schedule from the field service lead.

### Handed On

You give the configuration management lead each install in the install table, when the monthly reports are due. Install Table on [Install Files](../Reference/Install-Files.md) shows its layout, and says what goes in each column. A row names the site system and the day of the install, and says what the system runs after the install. Write the date as year, month, and day with hyphens, as in `2026-10-01`, and fill the `Case` cell where the install was done under a service case or work order.

### Read By The Kit

The kit reads the table through the lead's load, and keeps an install record for a row. See Site Comparison on [Sites](../User-Guide/cm-kit/Sites.md). It knows an install by its site, system, date, and release, so a row you send again corrects the install's other cells, and the install stays one record. A row whose date is written another way is skipped, and the lead asks you for the correction.

## Records Team

### Starting Point

You know the records your team keeps, such as people or software. You need no command line, only the workbook. You want your records in the CM database right, and confirmed on each cycle.

### Your Work

A records team is a team that keeps record types in the CM database, such as the people records or the software records. You fill in the workbook of the record types your team keeps, and return it. On the cycle the configuration management lead keeps, you confirm that your records are still right.

### Handed To You

- The workbook of your team's record types, from the configuration management lead, written by the CMDB module from the records the database has.
- The records due for your confirmation, on the lead's cycle.

### Handed On

You return the filled workbook to the lead, with each record your team added or corrected.

### Read By The Kit

The CMDB module reads the returned workbook through the lead's run, into the data files or into a working set. It checks each record against the model before the lead loads it into the CM tables.

## Platform Maintainer

### Starting Point

You keep the platform team's records and can run `cm` commands. You want the platform's baselines in the CM database to match what the platform ships.

### Your Work

You keep the platform team's records. They are the CMDB records of the platform's Systems, versions, documents, and baselines, in the CM database, as every team's records are. You keep them through the platform team's workbook. You read the platform baselines with `cm platform list` and `cm platform show`. See Platform Baselines in the platform module's pages.

### Handed To You

- The two Systems and the authorities the configuration management lead names in the app's settings file.
- A baseline the program's change board or the program office approved, to record.

### Handed On

You bring each change to the records through the platform team's workbook, which the configuration management lead takes in.

### Read By The Kit

cm-kit-platform reads the Baseline and Version records from the CM database. It reads the two Systems and the authorities from the app's settings file.
