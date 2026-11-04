# Manual

This manual is for the people who run the kit and the people whose work it reads. The kit is a command-line program named `cm`. It reads the work items, pull requests, and commits that Azure DevOps Server records. Its first job is to report whether a commit on the integration branch came from an approved change. It also keeps the rest of the configuration management record, such as the status reports, the audit of a release, and the comparison of what the sites run.

To set up the configuration management system, follow [Administration](Administration.md) from its first Setup page, [Computer](Administration/Computer.md). It takes you from a new Windows account to your filled copy of this manual, and of CMDB-kit's. To try the kit, follow [First Run](Tasks/First-Run.md). That one page takes you from the kit's repository to a checked branch. To learn what the kit is before you run it, read [Kit Overview](Overviews/Kit-Overview.md).

## Page Kinds

| Kind | Purpose |
| --- | --- |
| [Overviews](Overviews.md) | Each module with the ideas it rests on |
| [Tasks](Tasks.md) | One task, step by step |
| [Administration](Administration.md) | Setup and upkeep of the whole system, in each domain |
| [Reference](Reference.md) | A catalog to look things up in |

## Readers

Find your role in the table. The second column says what the kit asks of you, and the third is the page to start at.

| Reader | Part in the work | Start at |
| --- | --- | --- |
| A manager deciding whether to adopt the kit | Reads what it gives and what it asks | [Kit Summary](Overviews/Kit-Summary.md) |
| A person trying the kit for the first time | Runs the kit against a project they can read | [First Run](Tasks/First-Run.md) |
| Configuration management lead or analyst | Runs the loads, the checks, and the reports | [Role Guide](Overviews/Role-Guide.md), then [Tasks](Tasks.md), which groups the lead's tasks by occasion. [Questions](Reference/Questions.md) lists the questions each role asks, with the command that answers each |
| Requirements developer | Converts an export, makes the Features, writes the requirement files with ATC, and reads the parents report of a release | [Role Guide](Overviews/Role-Guide.md), then [Convert A Change Request Export](Tasks/Convert-A-Change-Request-Export.md) and [Write Requirement Files From A Change Request Export](Tasks/Write-Requirement-Files-From-A-Change-Request-Export.md) |
| Product owner | Approves a change on the server. Runs no kit command | [Role Guide](Overviews/Role-Guide.md) |
| Developer | Links each pull request to its work item, and writes the ATC files of a change where the team runs ATC. Runs no kit command | [Developer Guide](Overviews/Developer-Guide.md) |
| Reviewer | Reads a pull request and votes on it, or reads a transfer's files before they cross. Runs no kit command | [Role Guide](Overviews/Role-Guide.md), then [Review And Approve A Pull Request](Tasks/Review-And-Approve-A-Pull-Request.md) |
| Team lead | Approves pull requests into the integration branch, answers for the pull requests the peer review report and the unit test audit flag, and says which components a change did not affect | [Role Guide](Overviews/Role-Guide.md), then [Review And Approve A Pull Request](Tasks/Review-And-Approve-A-Pull-Request.md) |
| Project lead | Approves pull requests into the integration branch with the team lead. Runs no kit command | [Role Guide](Overviews/Role-Guide.md), then [Review And Approve A Pull Request](Tasks/Review-And-Approve-A-Pull-Request.md) |
| Build engineer | Tags a release, and acts when the gate stops a build | [Role Guide](Overviews/Role-Guide.md), then [Tag A Release](Tasks/Tag-A-Release.md) and [Act On A Stopped Build](Tasks/Act-On-A-Stopped-Build.md) |
| Pipeline engineer | Sets up the build agent, puts the kit's wheel where the agent reads it, and sets up the pipeline | [Role Guide](Overviews/Role-Guide.md), then [Set Up A Build Agent](Tasks/Set-Up-A-Build-Agent.md), [Set Up The Pull Request Build](Tasks/Set-Up-The-Pull-Request-Build.md), and [Add The Pull Request Templates](Tasks/Add-The-Pull-Request-Templates.md). A pipeline engineer whose team runs ATC follows [Add ATC To A Repository](Tasks/Add-ATC-To-A-Repository.md) and [Run ATC In The Pull Request Build](Tasks/Run-ATC-In-The-Pull-Request-Build.md) in place of Set Up The Pull Request Build |
| Project administrator | Sets up the project on the server for the kit. Runs no kit command | [Role Guide](Overviews/Role-Guide.md), then [Set Up The Project On The Server](Tasks/Set-Up-The-Project-On-The-Server.md) |
| Integration test leader | Judges a branch ready for integration testing from the branch list and the unit test audit, which the configuration management lead gives them, and reads the test trace of a release | [Reports](Reference/Reports.md), under Branch List |
| Chief engineer | Decides on the findings of a release audit, and on the control day | [Role Guide](Overviews/Role-Guide.md) |
| Records owner | Registers approved document revisions and their reviews | [Register A Document Revision](Tasks/Register-A-Document-Revision.md) and [Record A Document Review](Tasks/Record-A-Document-Review.md) |
| Data manager | Records the deliverable submissions, and assembles the evidence behind a deliverable | [Record A Deliverable Submission](Tasks/Record-A-Deliverable-Submission.md) and [Assemble The Evidence Behind A Deliverable](Tasks/Assemble-The-Evidence-Behind-A-Deliverable.md) |
| Requester, data transfer agent, or receiver of a transfer | Asks for, approves, or checks on arrival a move of files between networks | [Request And Record A Transfer](Tasks/Request-And-Record-A-Transfer.md) |
| A person who receives software from another organization | Records each file received, with its hash | [Record A Library Receipt](Tasks/Record-A-Library-Receipt.md) |
| Database designer | Keeps the file to component map, and builds the warehouse's tables | [Fix The File To Component Map](Tasks/Fix-The-File-To-Component-Map.md) and [Build The Warehouse Tables](Tasks/Build-The-Warehouse-Tables.md) |
| Systems engineering lead | Extracts the components and interfaces a change touched from the architecture model as an excerpt. Runs no kit command | [Role Guide](Overviews/Role-Guide.md) |
| DBA group | Scripts each database change, reviews the changes the other members script, applies each release's scripts to the delivered database, and gives the configuration management lead's login access to the databases. Runs no kit command | [Role Guide](Overviews/Role-Guide.md), then [Make A Database Change](Tasks/Make-A-Database-Change.md) |
| Product security engineer | Scans a release, gives the configuration management lead the count of findings by category or the scan tool's SARIF file, and builds the monthly and quarterly updates. Runs no kit command | [Role Guide](Overviews/Role-Guide.md), then [Release Files](Reference/Release-Files.md) |
| Security manager | Names the categories of finding that stop a release, and grants the exceptions the configuration management lead records. Runs no kit command | [Role Guide](Overviews/Role-Guide.md) |
| Field service lead | Schedules the installs, and acts on each difference the site comparison lists. Runs no kit command | [Role Guide](Overviews/Role-Guide.md), then [Reports](Reference/Reports.md) under Site Comparison |
| Field service representative | Installs releases and updates at a site, and reports each install in the install table. Runs no kit command | [Role Guide](Overviews/Role-Guide.md), then [Install Files](Reference/Install-Files.md) |
| An auditor | Reads how far the kit's claim goes | [Limits](Overviews/Limits.md) |
| A person asking for a shared service | Makes a work item on the server | [Ask For A Shared Service](Tasks/Ask-For-A-Shared-Service.md) |
| Service owner | Keeps a shared service, gives the configuration management lead its facts for the register, and takes the requests and changes that name it. Runs no kit command | [Register The Shared Services](Tasks/Register-The-Shared-Services.md), then [Record A Service Change](Tasks/Record-A-Service-Change.md) |
| Change board | Approves a change to a shared service on the server. Runs no kit command | [Record A Service Change](Tasks/Record-A-Service-Change.md) |

A command in this manual has placeholders in angle brackets for your own values. [Fill The Manual With Your Values](Tasks/Fill-The-Manual-With-Your-Values.md) writes a copy of the manual that shows each command again with your values in place, ready to copy and paste.

On a Windows computer, [Set Up A Windows Computer](Tasks/Set-Up-A-Windows-Computer.md) installs the programs the kit relies on. A command that reaches the server needs a token, which [Make A Personal Access Token](Tasks/Make-A-Personal-Access-Token.md) covers. Where a command, Git, or a build fails to connect to the server, find the message on [Server Connection Faults](Reference/Server-Connection-Faults.md).

A word this manual uses in its own sense is in the [Glossary](Reference/Glossary.md).
