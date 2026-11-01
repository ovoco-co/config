# Tasks

A task page walks one task. It says who does the task, lists what you need before you start, gives the steps with what you see after each, and ends with a check and the failures you can meet.

A task's commands run in a terminal that has the kit's environment active and, for a task that reads the server, the token set. Both last as long as the terminal window. [Install The Kit From A Folder](Tasks/Install-The-Kit-From-A-Folder.md) says under Later Terminals how to set them again in a terminal you open later.

## Run A Step Again

The workspace folder, the settings file, and the store stay as they were between runs. Each page after Set Up The Settings File runs again on its own, in the same folder, once the pages its Prerequisites name have run. Run only the page you want to do again. [Find The Next Step](Tasks/Find-The-Next-Step.md) names the first page the folder does not show done, and [Begin Again In The Same Folder](Tasks/Begin-Again-In-The-Same-Folder.md) empties the folder so the pages start again from the top. A load or a collect changes only what differs from the server or the evidence. A check only reads. A report writes one more file beside the earlier ones.

These steps replace, add, or refuse when run again.

| Step | A second run |
| --- | --- |
| [Set Up The Settings File](Tasks/Set-Up-The-Settings-File.md) | `cm record start` with the same values prints that the folder is already started, and keeps the file with each section added since. Where a value differs, it names the line and leaves the folder as it was. It makes a store that is absent, and keeps every row of one that is there |
| A step that adds a section to the settings file, such as `[intake]`, `[atc]`, `[atc.specifications]`, `[release.types]`, or `[warehouse]` | A second copy of the section makes the file invalid, and each command then refuses with `Settings file <path> is not valid TOML`. Where the file has the section already, leave the step out |
| [Install The Kit From A Folder](Tasks/Install-The-Kit-From-A-Folder.md) | Installing again keeps the kit installed already, since each wheel has the same version number. To install a later wheel, follow [Apply A Model Change](Tasks/Apply-A-Model-Change.md) |
| [Set Up The Pull Request Build](Tasks/Set-Up-The-Pull-Request-Build.md) | Writing the template again puts its placeholders back. Keep the definition you edited, and leave the pipeline on the server as it is |
| [Run ATC In The Pull Request Build](Tasks/Run-ATC-In-The-Pull-Request-Build.md) | Copying the definition again drops the edits of the later steps. Store By Hand refuses a build identifier it has stored already, so give a new one |
| [Write Requirement Files From A Change Request Export](Tasks/Write-Requirement-Files-From-A-Change-Request-Export.md) | The converter writes its files again. Copy into the requirements folder only the files it does not have, or the copy replaces the files you completed |
| [Set Up ATC On Your Workstation](Tasks/Set-Up-ATC-On-Your-Workstation.md) and [Add ATC To A Repository](Tasks/Add-ATC-To-A-Repository.md) | Run the step that installs ATC as released and the step that installs your build together, since the first alone puts ATC as released back in place of your build. Each line added to `.gitignore` or to the path is added again, so leave out a line the file has |
| [Fill The Manual With Your Values](Tasks/Fill-The-Manual-With-Your-Values.md) | Writes `output/manual` again, and removes a file you added to it by hand |
| [Load And Audit A Release](Tasks/Load-And-Audit-A-Release.md), [Run The Baseline Audit](Tasks/Run-The-Baseline-Audit.md), and [Produce A Model Excerpt](Tasks/Produce-A-Model-Excerpt.md) | Each audit and each excerpt adds a record and a file. The earlier ones stay |
| [Run The Gate From Your Terminal](Tasks/Run-The-Gate-From-Your-Terminal.md) and [Add The Deployment Gate To A Pipeline](Tasks/Add-The-Deployment-Gate-To-A-Pipeline.md) | Each run adds a gate record and an evidence file. The gate takes the control day and the acceptances from a `cm-decisions.json` in the folder, in place of those in the store, so write that file again after each decision, as Accept A Commit On The Branch gives |
| [Add The Release Check To A Media Build](Tasks/Add-The-Release-Check-To-A-Media-Build.md) | A second run of the check changes no record but its own run record and evidence file |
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
| [Set Up A Build Agent](Tasks/Set-Up-A-Build-Agent.md) and [Run The Checks On A Schedule](Tasks/Run-The-Checks-On-A-Schedule.md) | Configure the agent once. To configure it again, remove it first, as its page gives under Failures. Make the schedule once too: a second schedule runs the checks twice on one store, and one run is refused with `record.db is in use by another run` |
| A step done on the server's web pages, such as a new token, a pipeline, a wiki, or a service request | Each time makes another. Do it again only to replace the one you have |
| [Back Up The Store](Tasks/Back-Up-The-Store.md) | A copy to the same backup folder replaces the earlier copy. Use a folder for each day you keep |
| [Begin Again In The Same Folder](Tasks/Begin-Again-In-The-Same-Folder.md) | Prints `Nothing to empty` and leaves the folder as it was |

## First Use

Do these once, in this order, on a computer that is to run the kit. First Run is a trial on one page. The pages after it do the same work for real, in the folder First Run made where you gave it the team's values, or in a new folder otherwise.

Where you were handed a wheel and this manual and have no copy of the kit's repository, skip First Run and Build The Kit Wheel Folder. On a Windows computer, start at Set Up A Windows Computer, then follow Set Up The System, which takes you through the pages after it to both filled manuals in one place. On a Linux computer, install Python 3.12 or later, Git, and Git Large File Storage from the distribution's packages, and make the folders Set Up The System gives under Folder Layout. The pages after it apply as written, with their Bash blocks. Then follow Install The Kit From A Folder, Set Up The Settings File, Make A Personal Access Token, and Fill The Manual With Your Values, and read the filled copy from there on. After those, do Load The Work Items, Check A Branch Before Integration Testing, and Record The Control Change, the first pages of Branch Checks.

| Page | Task | Done by |
| --- | --- | --- |
| [First Run](Tasks/First-Run.md) | Go from the kit's repository to a checked branch on one page | A person trying the kit |
| [Set Up A Windows Computer](Tasks/Set-Up-A-Windows-Computer.md) | Install the programs the kit relies on, make the folder your work goes in, and clone the repository | A person who is to run the kit on Windows, and a developer who works in a clone there |
| [Set Up The System](Tasks/Set-Up-The-System.md) | Go from a new Windows account to both kits installed, both workspaces started, and both manuals filled, in the default folder layout | Configuration management lead |
| [Build The Kit Wheel Folder](Tasks/Build-The-Kit-Wheel-Folder.md) | Make the file the kit installs from | Configuration management lead |
| [Install The Kit From A Folder](Tasks/Install-The-Kit-From-A-Folder.md) | Install the kit from the wheel folder, with no package index | Configuration management lead or pipeline engineer |
| [Set Up The Test Area](Tasks/Set-Up-The-Test-Area.md) | Set up a test area beside the system, with its own folders, database, and project | Configuration management lead |
| [Try A Change In The Test Area](Tasks/Try-A-Change-In-The-Test-Area.md) | Give a new kit wheel or a new build of ATC to the test project's builds first, and to the system's after they pass | Configuration management lead or pipeline engineer |
| [Set Up The Settings File](Tasks/Set-Up-The-Settings-File.md) | Make the workspace folder, write the settings file, and create the store | Configuration management lead, or the person who receives the media on a network that only receives transfers |
| [Make A Personal Access Token](Tasks/Make-A-Personal-Access-Token.md) | Make a token on the server, give it to the kit, and renew it when it expires | A person who runs a command that reaches the server, pipeline engineer |
| [Fill The Manual With Your Values](Tasks/Fill-The-Manual-With-Your-Values.md) | Write a copy of the manual with your values beside each command | Configuration management lead |
| [Find The Next Step](Tasks/Find-The-Next-Step.md) | See which pages the workspace folder shows done, and which page to open next | Configuration management lead |

## Branch Checks

The configuration management lead or an analyst does these before an integration test build, and on the reporting schedule, which the lead sets. Record the control change once, after the first loads.

To update the record before a report, run the loads and the collect one after another. [Record Store](Concepts/Record-Store.md) gives the whole sequence under Record Update, with what each command reads. Load The Work Items and Check A Branch Before Integration Testing give the load commands. Run The Unit Test Audit and Produce A Status Report send you to those steps, so one run of the loads serves every page you follow in the same session.

| Page | Task | Done by |
| --- | --- | --- |
| [Load The Work Items](Tasks/Load-The-Work-Items.md) | Bring the work items and their state history into the store | Configuration management lead or analyst |
| [Check A Branch Before Integration Testing](Tasks/Check-A-Branch-Before-Integration-Testing.md) | List the integration branch's commits with the change behind each | Configuration management lead or analyst |
| [Record The Control Change](Tasks/Record-The-Control-Change.md) | Record the day, the audited release, or the converted commit from which the rule governs the integration branch | Configuration management lead |
| [Accept A Commit On The Branch](Tasks/Accept-A-Commit-On-The-Branch.md) | Correct a flagged commit, or record an acceptance of it or of a run that the chief engineer approves | Configuration management lead |
| [Run The Gate From Your Terminal](Tasks/Run-The-Gate-From-Your-Terminal.md) | See what a build of a commit would do, before a release or when a build has stopped | Configuration management lead |

## Pipeline Setup

The project administrator sets up the project first, and the pipeline engineer does the rest before the developers rely on the build. The build agent is set up once for a computer, and the other pages are done once for a repository. The ATC pages are for a team that runs ATC, the traceability tool. Use ATC With The Kit adds the `atc` section to the settings file once ATC runs in the pull request build, and collects its runs. Each developer and the requirements developer then set up ATC on their own computer, once for a clone.

| Page | Task | Done by |
| --- | --- | --- |
| [Set Up The Project On The Server](Tasks/Set-Up-The-Project-On-The-Server.md) | Set up the project on the server for the kit, from the approved state to the permissions | Project administrator |
| [Set Up A Build Agent](Tasks/Set-Up-A-Build-Agent.md) | Give the pipeline a Windows or Linux computer to run on | Pipeline engineer |
| [Make A Feature And A Branch For A Setup Change](Tasks/Make-A-Feature-And-A-Branch-For-A-Setup-Change.md) | Make the Feature and the branch for a change that sets the repository up, such as a pipeline file | Pipeline engineer |
| [Set Up The Pull Request Build](Tasks/Set-Up-The-Pull-Request-Build.md) | Make the pipeline that links a pull request to its change, for a repository that does not run ATC | Pipeline engineer |
| [Require The Pipeline On Pull Requests](Tasks/Require-The-Pipeline-On-Pull-Requests.md) | Bring a pipeline file in by a pull request, make the pipeline, and require it on pull requests | Pipeline engineer |
| [Add The Pull Request Templates](Tasks/Add-The-Pull-Request-Templates.md) | Put the definition of done, with its unit test evidence item, in each new pull request | Pipeline engineer |
| [Check The Branch Policies](Tasks/Check-The-Branch-Policies.md) | Check that the server enforces the branch policies the settings file states, and keep the result as evidence | Configuration management lead |
| [Install ATC With The Additions](Tasks/Install-ATC-With-The-Additions.md) | Make the wheel folder from ATC's release and your additions, install from it on a computer, and check the install, from start to end | Pipeline engineer |
| [Add ATC To A Repository](Tasks/Add-ATC-To-A-Repository.md) | Write the repository's ATC configuration file, make its folders, and run ATC on it by hand | Pipeline engineer |
| [Run ATC In The Pull Request Build](Tasks/Run-ATC-In-The-Pull-Request-Build.md) | Put ATC's commands and the kit's steps in one pipeline, and require it on pull requests | Pipeline engineer |
| [Use ATC With The Kit](Tasks/Use-ATC-With-The-Kit.md) | Read ATC's run records and each run's evidence, and see each pull request's and release's ATC result | Configuration management lead |
| [Add The Deployment Gate To A Pipeline](Tasks/Add-The-Deployment-Gate-To-A-Pipeline.md) | Stop a build of a commit with no approved change behind it | Pipeline engineer |
| [Add The Pull Request Build Of A Further Repository](Tasks/Add-The-Pull-Request-Build-Of-A-Further-Repository.md) | Give a repository beside the code repository its own pull request build, policies, and gate | Pipeline engineer |
| [Set Up ATC On Your Workstation](Tasks/Set-Up-ATC-On-Your-Workstation.md) | Install ATC from a folder, and the check that runs before each commit | Developer |
| [Bring The Decisions To The Builds](Tasks/Bring-The-Decisions-To-The-Builds.md) | Write the decisions file and bring it to the integration branch with the chief engineer's approval | Configuration management lead |
| [Report For A Set Period](Tasks/Report-For-A-Set-Period.md) | Let the gate report a flagged commit and not stop the build, for a period that ends by itself | Configuration management lead |

## Change Requests

The requirements developer does these when an export arrives from the customer's tracker.

The responsible engineers decide whether a requirement bears on safety and on security, and the product owner reads their answer before approving the change. [ATC](Concepts/ATC.md) says under Requirement Files where the answer is recorded, and [Approvals](Concepts/Approvals.md) lists it with the other decisions.

| Page | Task | Done by |
| --- | --- | --- |
| [Convert A Change Request Export](Tasks/Convert-A-Change-Request-Export.md) | Record an export's change requests and make their Features and feature branches | Requirements developer |
| [Write Requirement Files From A Change Request Export](Tasks/Write-Requirement-Files-From-A-Change-Request-Export.md) | Put an export in a repository, have ATC write a requirement file for each change request, and complete the files | Requirements developer |

## Development

A developer does these for each piece of work, once ATC is set up on the workstation, as Pipeline Setup gives it. The ATC pages are where you run ATC.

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
| [Run The Checks On A Schedule](Tasks/Run-The-Checks-On-A-Schedule.md) | Have the computer load the record and run the branch check at a set time | Configuration management lead |

## Builds

The build engineer does these.

| Page | Task | Done by |
| --- | --- | --- |
| [Act On A Stopped Build](Tasks/Act-On-A-Stopped-Build.md) | Find out why the gate stopped a build, and get it fixed | Build engineer |
| [Tag A Release](Tasks/Tag-A-Release.md) | Mark the commit a release is built from with a tag | Build engineer |

## Releases

Do these for a release, in this order, from its tag to its delivery. The model excerpt is produced for each change as its pull requests complete, and checked here for the release. The database designer loads the file to component map before the first excerpt, as [Fix The File To Component Map](Tasks/Fix-The-File-To-Component-Map.md) gives it, so the first release's check has a map to read. The database pages apply where the team keeps a design database.

Several commands together say whether a release is ready. [Baselines And Audits](Concepts/Baselines-And-Audits.md) lists them under Release Readiness, each with the reading that means ready.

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
| [Add The Release Check To A Media Build](Tasks/Add-The-Release-Check-To-A-Media-Build.md) | Set up the build a release tag starts so it stops before writing media while the release may not ship | Pipeline engineer, configuration management lead |
| [Record And Verify Media](Tasks/Record-And-Verify-Media.md) | Record a release's media with a hash of each file, and check a copy against it | Configuration management lead |
| [Record The Software Bill Of Materials](Tasks/Record-The-Software-Bill-Of-Materials.md) | Have the media build write a release's software bill of materials, record it, and compare it with the earlier release, the CMDB, and the media | Pipeline engineer and configuration management lead |
| [Write The Software Version Description](Tasks/Write-The-Software-Version-Description.md) | Write a release's Software Version Description from the records, the CMDB's values, and the section files | Configuration management lead |
| [Build The Delivery Bundle](Tasks/Build-The-Delivery-Bundle.md) | Build one file with the source and its history as of a release tag | Configuration management lead |
| [Give The Lead Access To The Database Designs](Tasks/Give-The-Lead-Access-To-The-Database-Designs.md) | Give the lead's SQL login the right to read the design and delivered databases | DBA group |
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

Do these on each network where the dashboards are, to build the warehouse and load it.

| Page | Task | Done by |
| --- | --- | --- |
| [Build The Warehouse Tables](Tasks/Build-The-Warehouse-Tables.md) | Create the warehouse's tables in SQL Server, or write the script to run by hand | Database designer, configuration management lead |
| [Export The Records For The Warehouse](Tasks/Export-The-Records-For-The-Warehouse.md) | Write the records the warehouse reads as files a reviewer can read, and send them to the warehouse's network | Configuration management lead, reviewer |
| [Load The Warehouse](Tasks/Load-The-Warehouse.md) | Load the dimensions from the CM tables, then the facts from the record export | Configuration management lead |
| [Rebuild The Warehouse](Tasks/Rebuild-The-Warehouse.md) | Drop the warehouse's tables, build them again, and load them | Configuration management lead |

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

## Upkeep

Do these on a schedule, or when the kit or the product changes.

| Page | Task | Done by |
| --- | --- | --- |
| [Back Up The Store](Tasks/Back-Up-The-Store.md) | Copy the kit's record to a safe place, and put a copy back | Configuration management lead |
| [Begin Again In The Same Folder](Tasks/Begin-Again-In-The-Same-Folder.md) | Empty the store's records and the output folder in place, keeping the settings file | Configuration management lead |
| [Apply A Model Change](Tasks/Apply-A-Model-Change.md) | Add the tables a later version of the kit needs to a store | Configuration management lead |
| [Export The Model To Cameo](Tasks/Export-The-Model-To-Cameo.md) | Write the kit's modules and record types as files a modeling tool imports | Configuration management lead |
| [Publish The Manual As The Project Wiki](Tasks/Publish-The-Manual-As-The-Project-Wiki.md) | Show this manual as a wiki in the project | Configuration management lead |
