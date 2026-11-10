# Tasks

Do the daily work once the system is set up. Setup, installs, upgrades, and the pipelines are on [Administration](Administration.md), and a task page names the Administration page it needs under Prerequisites.

A task page covers one task. It says who does the task and lists what you need before you start. Its steps say what you see after each one, and it ends with a check and the failures you can meet.

## Terminal

A task's commands run in a terminal that has the kit's environment active and, for a task that reads the server, the token set. Both last as long as the terminal window. See [Workspaces](Administration/Workspaces.md) for a terminal you open later.

## Run A Step Again

The workspace folder, the settings file, and the store stay as they were between runs. Each task page runs again on its own, in the same folder, once the pages its Prerequisites name have run. Run only the page you want to do again. [Find The Next Step](Tasks/Find-The-Next-Step.md) names the first page the folder does not show done, and [Rehearsals](Administration/Rehearsals.md) empties the folder so the pages start again from the top. A load or a collect changes only what differs from the server or the evidence. A check only reads. A report writes one more file beside the earlier ones.

These steps replace, add, or refuse when run again.

| Step | A second run |
| --- | --- |
| A step that adds a section to the settings file, such as `[intake]`, `[atc]`, `[atc.specifications]`, `[release.types]`, or `[warehouse]` | A second copy of the section makes the file invalid, and each command then refuses with `Settings file <path> is not valid TOML`. Where the file has the section already, leave the step out |
| [Write Requirement Files From A Change Request Export](Tasks/Write-Requirement-Files-From-A-Change-Request-Export.md) | The converter writes its files again. Copy into the requirements folder only the files it does not have, or the copy replaces the files you completed |
| [Load And Audit A Release](Tasks/Load-And-Audit-A-Release.md), [Run The Baseline Audit](Tasks/Run-The-Baseline-Audit.md), and [Produce A Model Excerpt](Tasks/Produce-A-Model-Excerpt.md) | Each audit and each excerpt adds a record and a file. The earlier ones stay |
| [Run The Gate From Your Terminal](Tasks/Run-The-Gate-From-Your-Terminal.md) | Each run adds a gate record and an evidence file. The gate takes the control day and the acceptances from a `cm-decisions.json` in the folder, in place of those in the store, so write that file again after each decision. See Accept A Commit On The Branch. |
| The release check of Try The Check From Your Terminal on [Media Build](Administration/Media-Build.md) | A second run of the check changes no record but its own run record and evidence file |
| [Declare The Problems A Release Ships With](Tasks/Declare-The-Problems-A-Release-Ships-With.md) | A second run leaves the first declaration as it was, and lists it with each problem's state now |
| [Write The Software Version Description](Tasks/Write-The-Software-Version-Description.md) | A second load of the values sheet replaces the rows of each tag it has. A second description writes one more file beside the first |
| [Record The Software Bill Of Materials](Tasks/Record-The-Software-Bill-Of-Materials.md) | A second record of a tag's bill of materials replaces the first. The comparisons change no record |
| [Record The Control Change](Tasks/Record-The-Control-Change.md), [Close An Audited Release](Tasks/Close-An-Audited-Release.md), and the decisions of [Run The Baseline Audit](Tasks/Run-The-Baseline-Audit.md) and [Record Scan Results And The Promotion Decision](Tasks/Record-Scan-Results-And-The-Promotion-Decision.md) | A second decision replaces the first, with its name, reason, and time |
| [Accept A Commit On The Branch](Tasks/Accept-A-Commit-On-The-Branch.md) and [Report For A Set Period](Tasks/Report-For-A-Set-Period.md) | A second proposal makes another acceptance with the next identifier. The kit refuses a proposal of a commit an acceptance in effect covers, and a disposition that does not follow the one the acceptance has |
| [Record What A Site Should Run](Tasks/Record-What-A-Site-Should-Run.md), [Register The Shared Services](Tasks/Register-The-Shared-Services.md), [Fix The File To Component Map](Tasks/Fix-The-File-To-Component-Map.md), [Record A Deliverable Submission](Tasks/Record-A-Deliverable-Submission.md), [Record Scan Results And The Promotion Decision](Tasks/Record-Scan-Results-And-The-Promotion-Decision.md), and [Record And Verify Media](Tasks/Record-And-Verify-Media.md) | A second load replaces what the store has with the sheet or folder, and removes each row you left off |
| [Read And Compare The Database Designs](Tasks/Read-And-Compare-The-Database-Designs.md) | A second reading of the same database, side, and tag replaces the first. A second comparison writes one more evidence file |
| [Audit The Database Design Of A Release](Tasks/Audit-The-Database-Design-Of-A-Release.md) | A second audit writes one more evidence file |
| [Request And Record A Transfer](Tasks/Request-And-Record-A-Transfer.md) | Each request makes another transfer, with the next number. Approve a transfer once. Receiving again records the transfer from the latest check |
| [Tag A Release](Tasks/Tag-A-Release.md) | Git refuses a tag that exists. Make a tag with the next build number |
| A step that makes a branch, such as on [Branch And Open A Pull Request That Traces](Tasks/Branch-And-Open-A-Pull-Request-That-Traces.md) | Git refuses a branch that exists. Switch to it with `git switch <branch>` in place of making it |
| A step done on the server's web pages, such as a new token, a pipeline, a wiki, or a service request | Each time makes another. Do it again only to replace the one you have |
| [Backups](Administration/Backups.md) | A copy to the same backup folder replaces the earlier copy. Use a folder for each day you keep |

## First Use

Do Load The Work Items, then Check A Branch Before Integration Testing, then Record The Control Change, once the Setup pages of [Administration](Administration.md) are done. They are the first pages of Branch Checks. Read them in the filled manual from there on. See [Filled Manuals](Administration/Filled-Manuals.md).

First Run is a trial of the kit on one page, for a person who has the kit's repository and wants to see it work before setting the system up. Find The Next Step names the next page a workspace folder needs.

| Page | Task | Done by |
| --- | --- | --- |
| [First Run](Tasks/First-Run.md) | Go from the kit's repository to a checked branch on one page | A person trying the kit |
| [Find The Next Step](Tasks/Find-The-Next-Step.md) | See which pages the workspace folder shows done, and which page to open next | Configuration management lead |

## Branch Checks

The configuration management lead or an analyst does these before an integration test build, and on the reporting schedule, which the lead sets. Record the control change once, after the first loads.

To update the record before a report, run the loads and the collect one after another. [Record](Overviews/Record.md) gives the whole sequence under Record Update, with what each command reads. Load The Work Items and Check A Branch Before Integration Testing give the load commands. Run The Unit Test Audit and Produce A Status Report send you to those steps, so one run of the loads serves every page you follow in the same session.

| Page | Task | Done by |
| --- | --- | --- |
| [Load The Work Items](Tasks/Load-The-Work-Items.md) | Bring the work items and their state history into the store | Configuration management lead or analyst |
| [Check A Branch Before Integration Testing](Tasks/Check-A-Branch-Before-Integration-Testing.md) | List the integration branch's commits with the change behind each | Configuration management lead or analyst |
| [Record The Control Change](Tasks/Record-The-Control-Change.md) | Record the day, the audited release, or the converted commit from which the rule governs the integration branch | Configuration management lead |
| [Accept A Commit On The Branch](Tasks/Accept-A-Commit-On-The-Branch.md) | Correct a flagged commit, or record an acceptance of it or of a run that the chief engineer approves | Configuration management lead |
| [Run The Gate From Your Terminal](Tasks/Run-The-Gate-From-Your-Terminal.md) | See what a build of a commit would do, before a release or when a build stopped | Configuration management lead |

## Governance

The configuration management lead does these once the pipelines are set up, and again after each decision. The builds read the decisions from the repository, so a decision reaches them only once it is brought to the integration branch.

| Page | Task | Done by |
| --- | --- | --- |
| [Check The Branch Policies](Tasks/Check-The-Branch-Policies.md) | Check that the server enforces the branch policies the settings file states, and keep the result as evidence | Configuration management lead |
| [Use ATC With The Kit](Tasks/Use-ATC-With-The-Kit.md) | Read ATC's run records and each run's evidence, and see each pull request's and release's ATC result | Configuration management lead |
| [Bring The Decisions To The Builds](Tasks/Bring-The-Decisions-To-The-Builds.md) | Write the decisions file and bring it to the integration branch with the chief engineer's approval | Configuration management lead |
| [Report For A Set Period](Tasks/Report-For-A-Set-Period.md) | Let the gate report a flagged commit and not stop the build, for a period that ends by itself | Configuration management lead |

## Change Requests

The requirements developer does these when an export arrives from the customer's tracker.

The responsible engineers decide whether a requirement bears on safety and on security, and the product owner reads their answer before approving the change. [ATC](Overviews/ATC.md) says under Requirement Files where the answer is recorded, and [Change](Overviews/Change.md) lists it with the other decisions.

| Page | Task | Done by |
| --- | --- | --- |
| [Convert A Change Request Export](Tasks/Convert-A-Change-Request-Export.md) | Record an export's change requests and make their Features and feature branches | Requirements developer |
| [Write Requirement Files From A Change Request Export](Tasks/Write-Requirement-Files-From-A-Change-Request-Export.md) | Put an export in a repository, have ATC write a requirement file for each change request, and complete the files | Requirements developer |

## Development

A developer does these for each piece of work, once ATC is set up on the workstation. See [Developer Workstation](Administration/Developer-Workstation.md).

| Page | Task | Done by |
| --- | --- | --- |
| [Branch And Open A Pull Request That Traces](Tasks/Branch-And-Open-A-Pull-Request-That-Traces.md) | Do the work for a change so the kit can tie the commits to it | Developer |
| [Write The ATC Files For A Change](Tasks/Write-The-ATC-Files-For-A-Change.md) | Write the files ATC reads for one change, from the requirement to the commit | Developer |
| [Link A Pull Request By Hand](Tasks/Link-A-Pull-Request-By-Hand.md) | Add the work item link where the build did not | Developer |
| [Fix A Refused Commit Or A Failed ATC Run](Tasks/Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md) | Find what ATC objected to, correct it, and commit again | Developer |
| [Review And Approve A Pull Request](Tasks/Review-And-Approve-A-Pull-Request.md) | Read a pull request and give a vote the kit counts | Reviewer, team lead, project lead |
| [Ask For A Database Change](Tasks/Ask-For-A-Database-Change.md) | Ask the DBA group for a change to a database with a Feature | Developer |
| [Make A Database Change](Tasks/Make-A-Database-Change.md) | Script an approved database change and bring it through a pull request a DBA approves | DBA group |

## Reports

The configuration management lead does these on the reporting schedule, after the loads and the collect.

| Page | Task | Done by |
| --- | --- | --- |
| [Run The Unit Test Audit](Tasks/Run-The-Unit-Test-Audit.md) | List each completed pull request with its review and its ATC result | Configuration management lead or analyst |
| [Produce A Status Report](Tasks/Produce-A-Status-Report.md) | Print the change status, approved changes, and peer review reports | Configuration management lead or analyst |

## Builds

The build engineer does these.

| Page | Task | Done by |
| --- | --- | --- |
| [Act On A Stopped Build](Tasks/Act-On-A-Stopped-Build.md) | Learn why the gate stopped a build, and get it fixed | Build engineer |
| [Tag A Release](Tasks/Tag-A-Release.md) | Mark the commit a release is built from with a tag | Build engineer |

## Releases

Do these for a release, in this order, from its tag to its delivery. The model excerpt is produced for each change as its pull requests complete, and checked here for the release. The database designer loads the file to component map before the first excerpt, so the first release's check has a map to read. See [Fix The File To Component Map](Tasks/Fix-The-File-To-Component-Map.md). The database pages apply where the team keeps a design database.

The media build a release tag starts is set up once. See [Media Build](Administration/Media-Build.md).

Several commands together say whether a release is ready. [Governance](Overviews/Governance.md) lists them under Release Readiness, each with the reading that means ready.

| Page | Task | Done by |
| --- | --- | --- |
| [Load And Audit A Release](Tasks/Load-And-Audit-A-Release.md) | Load a release's tag, list what the release installs, and audit it | Configuration management lead |
| [Run The Baseline Audit](Tasks/Run-The-Baseline-Audit.md) | Audit a release, settle its findings, see whether it may ship, and confirm its baseline | Configuration management lead |
| [Close An Audited Release](Tasks/Close-An-Audited-Release.md) | Close a release whose audit is decided, so the gate judges only the commits after it | Configuration management lead |
| [Declare The Problems A Release Ships With](Tasks/Declare-The-Problems-A-Release-Ships-With.md) | Record, once, the problems open on the release's day, and read them beside their states now | Configuration management lead |
| [Produce The Trace Reports Of A Release](Tasks/Produce-The-Trace-Reports-Of-A-Release.md) | Report a release's requirements with their code, tests, design, changes, and parents, from ATC's runs | Configuration management lead |
| [Fix The File To Component Map](Tasks/Fix-The-File-To-Component-Map.md) | Load the map from a file to its component, and add a line for an unmapped file | Database designer |
| [Produce A Model Excerpt](Tasks/Produce-A-Model-Excerpt.md) | List the components and interfaces a change touched | Configuration management lead |
| [Record Scan Results And The Promotion Decision](Tasks/Record-Scan-Results-And-The-Promotion-Decision.md) | Load a release's scan results, and record an exception and the promotion decision | Configuration management lead |
| [Record And Verify Media](Tasks/Record-And-Verify-Media.md) | Record a release's media with a hash of each file, and check a copy against it | Configuration management lead |
| [Record The Software Bill Of Materials](Tasks/Record-The-Software-Bill-Of-Materials.md) | Record the software bill of materials a release's media build kept, and compare it with the media, the earlier release, and the CMDB | Configuration management lead |
| [Write The Software Version Description](Tasks/Write-The-Software-Version-Description.md) | Write a release's Software Version Description from the records, the CMDB's values, and the section files | Configuration management lead |
| [Build The Delivery Bundle](Tasks/Build-The-Delivery-Bundle.md) | Build one file with the source and its history as of a release tag | Configuration management lead |
| [Apply The Scripts Of A Release](Tasks/Apply-The-Scripts-Of-A-Release.md) | Apply a release's database scripts to the delivered database at its tag, in name order, and tell the lead | DBA group |
| [Read And Compare The Database Designs](Tasks/Read-And-Compare-The-Database-Designs.md) | Read a database's design at a release, and compare the design database with the delivered database | Configuration management lead |
| [Audit The Database Design Of A Release](Tasks/Audit-The-Database-Design-Of-A-Release.md) | Credit each change of the delivered database's design to the change whose script asked for it | Configuration management lead |

## Sites

The configuration management lead does these when a release is assigned to a site and when the install reports arrive.

| Page | Task | Done by |
| --- | --- | --- |
| [Record What A Site Should Run](Tasks/Record-What-A-Site-Should-Run.md) | Load the sheet of the release and updates of each site system | Configuration management lead |
| [Load Install Reports And Run The Site Comparison](Tasks/Load-Install-Reports-And-Run-The-Site-Comparison.md) | Load the reported installs and list the site systems that differ | Configuration management lead |

## Documents

The records owner and the data manager do these as revisions are approved and deliverables fall due.

| Page | Task | Done by |
| --- | --- | --- |
| [Register A Document Revision](Tasks/Register-A-Document-Revision.md) | Register an approved revision with a checksum of its file | Records owner |
| [Record A Document Review](Tasks/Record-A-Document-Review.md) | Load the reviews of document revisions and list their state | Records owner |
| [Record A Deliverable Submission](Tasks/Record-A-Deliverable-Submission.md) | Load the deliverables due and submitted, and print their status | Data manager |
| [Assemble The Evidence Behind A Deliverable](Tasks/Assemble-The-Evidence-Behind-A-Deliverable.md) | Gather the facts that show one deliverable is ready, and keep them in an evidence file | Data manager or configuration management lead |

## Transfers

Do these when files cross between networks or arrive from outside.

| Page | Task | Done by |
| --- | --- | --- |
| [Request And Record A Transfer](Tasks/Request-And-Record-A-Transfer.md) | Move files between networks with a record on both | Requester, data transfer agent, and the person who receives the media |
| [Record A Library Receipt](Tasks/Record-A-Library-Receipt.md) | Record software another organization sent, with a hash of each file | The person who receives the software |

## Warehouse

Do these on each network where the dashboards are, to load the warehouse. The warehouse's tables are built once, and rebuilt when they drift. See [CM Database](Administration/CM-Database.md) and [Warehouse Rebuild](Administration/Warehouse-Rebuild.md).

| Page | Task | Done by |
| --- | --- | --- |
| [Export The Records For The Warehouse](Tasks/Export-The-Records-For-The-Warehouse.md) | Write the records the warehouse reads as files a reviewer can read, and send them to the warehouse's network | Configuration management lead, reviewer |
| [Load The Warehouse](Tasks/Load-The-Warehouse.md) | Load the dimensions from the CM tables, then the facts from the record export | Configuration management lead |

## Metrics

The configuration management lead produces these from the warehouse on the reporting schedule, once the warehouse is loaded.

| Page | Task | Done by |
| --- | --- | --- |
| [Produce The Work Metrics](Tasks/Produce-The-Work-Metrics.md) | Print an iteration's work metrics from the warehouse, for a team or the program | Configuration management lead or analyst |
| [Produce The Engineering Metrics](Tasks/Produce-The-Engineering-Metrics.md) | Print an iteration's peer review, build health, and test coverage metrics from the warehouse, for each repository and the program | Configuration management lead or analyst |
| [Produce The Release And Delivery Metrics](Tasks/Produce-The-Release-And-Delivery-Metrics.md) | Print a period's releases, their failures, the lead time to the sites, and the deliverables' timeliness and acceptance, from the warehouse | Configuration management lead or analyst |
| [Produce The Release Quality Metrics](Tasks/Produce-The-Release-Quality-Metrics.md) | Print a period's security and database findings of the releases, their coverage, and the sites at the expected release, from the warehouse | Configuration management lead or analyst |
| [Produce The Increment Commitment](Tasks/Produce-The-Increment-Commitment.md) | Print the Features a program increment committed to, with the points planned and done, from the warehouse | Configuration management lead or analyst |
| [Produce The Problem Reports](Tasks/Produce-The-Problem-Reports.md) | Print the problems with their releases and age, and the Pareto of their causes, from the warehouse | Configuration management lead or analyst |
| [Screen The Problems](Tasks/Screen-The-Problems.md) | Screen the open problems for non-conformance and corrective action, from the warehouse | Software Quality Assurance or configuration management lead |
| [Load The PI Objectives And Read The Predictability](Tasks/Load-The-PI-Objectives-And-Read-The-Predictability.md) | Load the release train's PI objectives and read each team's predictability from the warehouse | Configuration management lead, release train engineer |

## Shared Services

Do these for the services the team runs.

| Page | Task | Done by |
| --- | --- | --- |
| [Register The Shared Services](Tasks/Register-The-Shared-Services.md) | Load the register of shared services and list those near the end of support | Configuration management lead |
| [Ask For A Shared Service](Tasks/Ask-For-A-Shared-Service.md) | Make a service request on the server, and check the requests | Anyone on the team, configuration management lead |
| [Record A Service Change](Tasks/Record-A-Service-Change.md) | Make a change record for a service, see what it reaches, and confirm the board approved it | The person who makes the change, configuration management lead |

## Model Export

Do this when a modeling tool is to read the kit's model. Backups and upgrades are on [Administration](Administration.md) under Upkeep.

| Page | Task | Done by |
| --- | --- | --- |
| [Export The Model To Cameo](Tasks/Export-The-Model-To-Cameo.md) | Write the kit's modules and record types as files a modeling tool imports | Configuration management lead |
