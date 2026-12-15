# Manual Outline

The plan of the system's manual, which covers cm-kit with its CMDB module, the ATC additions, and the platform module. The tree shows the manual's parts, its pages, and each page's sections in order, with what each page covers and the folder that keeps it. The page entries give each page's kind, its readers, and what a reader can do after reading it. A section is named here before it is written, and a page has the sections named here and no others.

The outline check, `internal/outline_check.py`, compares the pages with this tree and lists each difference. Pages To Change lists the changes the tree plans and the pages do not yet have. A rule marked proposed waits for the configuration management lead's decision.

## Rules

### Parts

- The system has one manual, in seven parts, in this order: Introduction, Installation, Configuration, User Guide, Reference, Maintenance, Troubleshooting.
- A page is kept beside the code it describes. `kit-core`'s folder keeps the system pages. A module's folder keeps its chapter and its catalogs. A publishing step assembles the manual from the installed packages in the tree's order.
- The User Guide and the Reference have a folder for each plugin: cm-kit, cm-kit's CMDB module, the ATC additions, and the platform module.
- A User Guide chapter is one page, in its kit's folder, for one module's work. A task is a section of that page.

### Kinds

A page has one kind of content. Its part and its opening show the kind, since its title has no verb.

| Kind | What the reader is doing | What the page gives | What the page leaves out |
| --- | --- | --- | --- |
| Tutorial | Learning the system by a first run | One guided run on a test project, with a known result | Choices and options |
| How-to | Doing a job they already have | Steps in the order of the work, with a check at the end | Explanation beyond a sentence |
| Explanation | Learning why the system works as it does | The ideas, the rules, and the reasons | Steps |
| Reference | Looking up a fact while working | Complete facts in one pattern, under headings | Steps and opinion |
| Troubleshooting | Stuck on a message or a failure | Each message, its cause, and its fix | Background beyond the fix |

- Explanation stays out of a how-to page. A chapter's ideas go on its kit's Concepts page, and the chapter names that page once.
- A how-to page names its failures once, and the Troubleshooting part gives each one's cause and fix.

### Page Entries

- Each page's entry names its kind, its readers by role, and its objective.
- An objective says what the reader can do after reading the page, such as "tie a commit to an approved change". "Understand change control" is not an objective.
- A page's sections each serve its objective. A section that serves another objective belongs on another page.

### Page Openings

- A page opens with what it covers and who does the work.
- The opening says what the reader must already know, and what the page leaves to other pages.
- The opening states the objective from the page's entry.

### Sections

- A page or a section has one subject. Its name joins no two subjects with "and" or "or".
- A heading names its subject, such as Release Tag. No heading starts with a verb.
- Before You Begin, Values, Examples, Check, and Troubleshooting are the sections any page may add. The trees leave them out.
- A chapter says once, under Before You Begin, what its sections need.
- A how-to page and a tutorial always add Check, at the end of each task. The check shows the reader that the task worked.

### Procedures

- A procedure runs in the order the work is done.
- A procedure gives one method for its task. Where two methods must stay, each has a section of its own.
- A case that applies only sometimes is a section of its own, and the main path names it once. Its name says when it applies, such as "(only when the CMDB module changed)".
- A step gives the condition before the action, and an optional step opens with "Optional:".
- A procedure on another page is named, not repeated.

### Reference Entries

- A Reference page is a catalog that changes in the same commit as the code it describes.
- An entry for a command, a script parameter, or a settings key follows one pattern. It gives the purpose, the parameters, an example with its output, the exit codes, and the errors with their fixes.

### Content

- A page describes the system as it is: no history, no version notes, and no setup only the writers use. Release notes, kept apart from the manual, give each release's changes, deprecations, and migration steps.
- The system runs on Windows, on virtual machines. Each command is shown in PowerShell, then in Git Bash.
- Each image has alt text, and two similar images say how they differ. Each table column has a header. Heading levels run in order.
- A link names the page or heading it opens.
- Every page follows `WRITING.md`.

### Review

- A page merges after a reader other than its writer approves it, and a code owners file names the reviewer for each folder of pages. This rule is proposed.
- `cm record manual` builds the changed pages for the reviewer, so the review reads the page as the reader sees it. This rule is proposed.

## Modules

Each kit is one command with a small core and a set of modules. cm-kit and its CMDB module share one core package, `kit-core`. A module depends only on modules in a lower layer.

The layers are those of `cmkit/layers.py`, the list the import check reads. The table gives the modules and leaves out the shared units of layer 0, such as `settings`, `store`, and `api`.

| Layer | cm-kit modules |
| --- | --- |
| 1, facts | `record`, `atc`, `branching`, `gates` |
| 2, ties | `change` |
| 3, releases | `release`, `intake`, `project`, `transfer` |
| 4, work | `pipeline`, `governance`, `install`, `document`, `excerpt`, `service` |
| 5, records | `warehouse` |
| 6, reports | `status`, `decision` |

Every site runs `record`, `settings`, `change`, and `release`. A site's choice of optional modules is to build. The workspace's pin has a `[modules]` section, which records the version of each installed module. The `platform` module is a package of its own, `cm-kit-platform`, installed beside cm-kit on Alpha.

| Layer | CMDB module parts |
| --- | --- |
| 1, model | `model`, `tables` |
| 2, records | `records`, `sets`, `exchange` |
| 3, teams | `workbooks`, `attest`, `batch`, `trial`, `library`, `cutover`, `manual` |

## Manual

One manual for the whole system, assembled from pages kept with their code. The third column names each page's home: `kit-core` for the system pages, or the kit and module whose code the page describes. A page is kept in its home's repository and changes in the same commit as that code. A publishing step assembles the manual in this order, and the outline check fails the build where a page or a section differs from this tree.

```text
Manual\
├── Manual.md                                                home page                                 kit-core
│   ├── Parts
│   ├── First Page For Each Reader
│   └── Your Values
├── Introduction.md                                          the part's opening page                   kit-core
├── Introduction\                                            the system, its people, the first run
│   ├── Overview.md                                          the system, its kits, its modules         kit-core
│   │   ├── Users
│   │   ├── Modules
│   │   ├── Workspace Folder
│   │   ├── Commands
│   │   └── Kit Summary
│   ├── Roles.md                                             role inputs, role work, kit reads         kit-core
│   │   └── one section for each role
│   ├── Traceability.md                                      customer request to build path            kit-core
│   │   ├── Path
│   │   ├── Identifiers
│   │   └── Commands
│   ├── Limits.md                                            check coverage, claim limits              cm-kit
│   │   ├── Coverage Of Each Check
│   │   ├── Rule
│   │   ├── Names
│   │   ├── Records
│   │   ├── Settings In The Repository
│   │   └── Still To Be Proved
│   ├── First-Run.md                                         repository to checked branch              cm-kit
│   │   ├── Kit Install
│   │   ├── Workspace
│   │   ├── Loads
│   │   ├── Branch List
│   │   └── Next Tasks
│   └── First-Change.md                                      installed kit to a first change           cm-kit
│       └── Path
├── Installation.md                                          the part's opening page                   kit-core
├── Installation\                                            new computer to working kits
│   ├── Values.md                                            values set once                           kit-core
│   │   ├── Repository List
│   │   ├── Values From Other People
│   │   ├── Folders
│   │   ├── Settings File Lines
│   │   ├── Values For Each Run
│   │   └── Kit Commands
│   ├── Computer.md                                          programs, folders, clones                 kit-core
│   │   ├── Programs
│   │   ├── Program Install
│   │   ├── Sign-In
│   │   ├── Git Identity
│   │   ├── Execution Policy
│   │   ├── Folders
│   │   ├── Clones
│   │   └── Execution Policy By Window
│   ├── Package-Source.md                                    where packages come from                  kit-core
│   │   ├── Wheel Folders
│   │   ├── Package Index
│   │   ├── Dependencies
│   │   └── Folder Check
│   ├── Kits.md                                              wheel folders, kit installs               kit-core
│   │   ├── cm-kit Wheel Folder
│   │   ├── ATC Wheel Folder
│   │   ├── Wheel Folders On Bravo
│   │   ├── cm-kit
│   │   ├── ATC
│   │   ├── Platform Module
│   │   ├── Service Account Environments
│   │   ├── Kit Commands
│   │   └── Release Alone
│   ├── Workspaces.md                                        workspace folder, settings, terminal      kit-core
│   │   ├── cm-kit Workspace
│   │   ├── Site Modules (to write)
│   │   ├── CMDB Section
│   │   ├── New Terminal
│   │   ├── Settings Repository
│   │   ├── Configuration Change
│   │   ├── Workspace Folder Choice
│   │   └── Several Projects
│   ├── Filled-Manuals.md                                    manual copies with your values            kit-core
│   │   ├── Missing Values
│   │   ├── cm-kit Manual
│   │   ├── Filled Copies
│   │   ├── Values The Settings File States
│   │   └── Values For Each Shell
│   ├── Accounts.md                                          service account, login, groups            kit-core
│   │   ├── Service Account
│   │   ├── Database Login
│   │   └── Groups
│   ├── Tokens.md                                            credentials                               kit-core
│   │   ├── Token Choice
│   │   ├── Scopes
│   │   ├── Token
│   │   ├── Token Check
│   │   └── CMDB Password (only where the CMDB module signs in with a SQL login)
│   └── Closed-Network.md                                    Bravo's files by transfer                 cm-kit: transfer
│       ├── Files Folder
│       ├── Downloads
│       ├── Transfer Request
│       ├── Media
│       ├── Bravo Setup
│       └── Transfer Record
├── Configuration.md                                         the part's opening page                   kit-core
├── Configuration\                                           server, builds, databases, set up once
│   ├── Server-Project.md                                    project, groups, policies                 cm-kit: project
│   │   ├── Project Setup
│   │   ├── Permissions
│   │   ├── Policies
│   │   ├── Build Authorization
│   │   ├── Increment Iterations
│   │   ├── Wiki
│   │   ├── Notice To The Lead (only when another person is the lead)
│   │   └── Policy Check
│   ├── Repositories.md                                      several repositories                      cm-kit: settings
│   │   ├── Settings File Tables
│   │   ├── Repository File
│   │   ├── Branching Scheme
│   │   ├── Server Setup
│   │   ├── Filled Manual
│   │   └── Work For Each Repository
│   ├── Build-Agent.md                                       build computer                            kit-core
│   │   ├── Programs On The Agent
│   │   ├── Pool
│   │   ├── Agent Package
│   │   ├── Agent Service
│   │   ├── SBOM Tool
│   │   ├── Retired Agent
│   │   ├── Agent Run By Hand
│   │   ├── Pool Permission For A Pipeline
│   │   └── Changes And Actions
│   ├── Pipelines.md                                         builds, gate, media build                 cm-kit: pipeline
│   │   ├── Each Repository
│   │   ├── Two Tokens
│   │   ├── Feature Branch
│   │   ├── Pipeline File
│   │   ├── Pull Request Pipeline
│   │   ├── Pull Request Templates
│   │   ├── Decisions File
│   │   ├── Deployment Gate
│   │   ├── Media Build
│   │   ├── Load Pipeline
│   │   ├── Report Pipelines
│   │   ├── Changes And Actions
│   │   └── First Release
│   ├── ATC.md                                               ATC in a repository, its build            atcv1
│   │   ├── Each Repository
│   │   ├── Commit Check Tools
│   │   ├── Feature Branch
│   │   ├── ATC Folders
│   │   ├── ATC Configuration
│   │   ├── First Run
│   │   ├── Evidence Store
│   │   ├── ATC Pipeline
│   │   ├── Quality Gate Thresholds
│   │   ├── Settings File
│   │   ├── ATC Runs
│   │   ├── Developer Computers
│   │   ├── Store By Hand
│   │   ├── Hook Configuration
│   │   └── After A Restart
│   ├── CM-Tables.md                                         CM tables in the CM database              cmdb: tables
│   │   ├── CM Tables
│   │   ├── Server Certificate
│   │   └── Design Databases
│   ├── Warehouse.md                                         warehouse tables                          cm-kit: warehouse
│   │   ├── Warehouse Settings
│   │   ├── Warehouse Tables
│   │   └── CM Table Changes
│   ├── Platform.md                                          platform module settings                  platform
│   │   └── Platform Section
│   └── Scheduled-Checks.md                                  loads, checks on a schedule               kit-core
│       ├── Reporting Schedule
│       ├── Control Day
│       ├── Check Script
│       └── Schedule
├── User-Guide.md                                            the part's opening page                   kit-core
├── User-Guide\                                              one chapter for each plugin's work
│   ├── cm-kit\                                              cm-kit modules
│   │   ├── Concepts.md                                      store, change rule, decisions, releases   cm-kit
│   │   │   ├── Record Store
│   │   │   ├── Change Rule
│   │   │   ├── Decisions
│   │   │   └── Release Kinds
│   │   ├── Records.md                                       loads, model export                       cm-kit: record
│   │   │   ├── Work Item Load
│   │   │   └── Model Export
│   │   ├── Change-Requests.md                               change request to Feature                 cm-kit: intake
│   │   │   ├── Change Intake
│   │   │   ├── Change Request Export
│   │   │   └── Requirement Files
│   │   ├── Development.md                                   branch to integration branch              cm-kit: change
│   │   │   ├── Developer Work
│   │   │   ├── ATC Files
│   │   │   ├── Pull Request
│   │   │   ├── Review
│   │   │   └── Database Change
│   │   ├── Change-Control.md                                commit to approved change, gate           cm-kit: change, pipeline
│   │   │   ├── Build Steps
│   │   │   ├── Branch List
│   │   │   ├── Unit Test Audit
│   │   │   ├── Gate
│   │   │   └── ATC Runs
│   │   ├── Governance.md                                    control change, acceptances               cm-kit: governance
│   │   │   ├── Control Change
│   │   │   ├── Acceptance
│   │   │   ├── Report Period
│   │   │   └── Decisions File
│   │   ├── Releases.md                                      tag, audit, promotion                     cm-kit: release
│   │   │   ├── Release Tag
│   │   │   ├── Release Audit
│   │   │   ├── Baseline Audit
│   │   │   ├── Known Problems
│   │   │   ├── Scans
│   │   │   └── Promotion
│   │   ├── Release-Delivery.md                              media, SBOM, SVD, bundle                  cm-kit: release, document
│   │   │   ├── Media
│   │   │   ├── Software Bill Of Materials
│   │   │   ├── Software Version Description
│   │   │   └── Delivery Bundle
│   │   ├── Trace-Reports.md                                 requirements to code, tests               cm-kit: status
│   │   │   ├── Report Settings
│   │   │   ├── Reports
│   │   │   └── Report Findings
│   │   ├── Database-Designs.md                              release scripts, design audit             cm-kit: release
│   │   │   ├── Release Scripts
│   │   │   ├── Design Comparison
│   │   │   └── Design Audit
│   │   ├── Model-Excerpts.md                                components a change touched               cm-kit: excerpt
│   │   │   ├── Component Lists
│   │   │   ├── File To Component Map
│   │   │   └── Excerpt
│   │   ├── Sites.md                                         site expectations, installs               cm-kit: install
│   │   │   ├── Site Records
│   │   │   ├── Expected Installs
│   │   │   └── Site Comparison
│   │   ├── Documents.md                                     documents, deliverables                   cm-kit: document
│   │   │   ├── Document Control
│   │   │   ├── Document Revision
│   │   │   └── Deliverables
│   │   ├── Transfers.md                                     transfers, receipts                       cm-kit: transfer
│   │   │   ├── Transfer Record
│   │   │   ├── Transfer
│   │   │   └── Receipt
│   │   ├── Shared-Services.md                               service register, requests                cm-kit: service
│   │   │   ├── Service Register
│   │   │   ├── Service Request
│   │   │   └── Service Change
│   │   ├── Reports.md                                       status reports, warehouse                 cm-kit: status, warehouse
│   │   │   ├── Status Reports
│   │   │   └── Warehouse
│   │   └── Metrics.md                                       metrics from the warehouse                cm-kit: status, warehouse
│   │       ├── Work Metrics
│   │       ├── Engineering Metrics
│   │       ├── Release Metrics
│   │       ├── Release Quality Metrics
│   │       ├── Increment Reports
│   │       └── Problem Reports
│   ├── CMDB\                                                cm-kit's CMDB module
│   │   ├── Overview.md                                      what the CMDB module does                 cmdb
│   │   │   ├── Workspace
│   │   │   ├── Modules
│   │   │   ├── Results
│   │   │   └── Sign-In
│   │   ├── Everyday-Records.md                              everyday job records                      cmdb
│   │   │   ├── Records For Each Job
│   │   │   └── one section for each record
│   │   ├── Records.md                                       data files, check, load                   cmdb: records, library
│   │   │   ├── Record Files
│   │   │   ├── Load
│   │   │   ├── Decision Files
│   │   │   ├── Contract
│   │   │   ├── Library
│   │   │   ├── Software Approvals
│   │   │   └── Tables From Documents
│   │   ├── Workbooks.md                                     team workbooks, attestation               cmdb: workbooks, attest
│   │   │   ├── Team Workbooks
│   │   │   ├── Workbook Round
│   │   │   └── Attestation
│   │   ├── Record-Collection.md                             plan, sources, batches                      cmdb: batch, trial
│   │   │   ├── Plan
│   │   │   ├── Sources
│   │   │   ├── Schema Fit
│   │   │   ├── Codex Drafts
│   │   │   ├── Batches
│   │   │   └── Team Records
│   │   ├── Round-Trip.md                                    working sets, rebuild, cutover            cmdb: sets, cutover
│   │   │   ├── Working Sets
│   │   │   ├── Backup
│   │   │   ├── Round Trip
│   │   │   ├── Amendment
│   │   │   ├── Rebuild
│   │   │   └── Cutover
│   │   └── Exchange.md                                      files cm-kit reads                        cmdb: exchange
│   │       ├── Exchange Files
│   │       ├── Exchange Write
│   │       ├── cm-kit Accounts
│   │       └── cm-kit Reviews
│   ├── ATC\                                                 ATC additions
│   │   ├── Overview.md                                      the additions, their command              atcv1
│   │   │   ├── Package
│   │   │   ├── ATC
│   │   │   ├── Command
│   │   │   └── Other Kits
│   │   └── Gate-Status.md                                   the gate's status on a pull request       atcv1
│   │       ├── Behavior
│   │       ├── Configuration
│   │       ├── Pipeline Step
│   │       ├── Hand Run
│   │       ├── Permissions
│   │       ├── Pull Request Link
│   │       └── Hand Run On A Workstation
│   └── Platform\                                            platform module
│       ├── Media-Log.md                                     log reading, decision entry, questions    platform
│       │   ├── Log Reading
│       │   ├── Decision Entry
│       │   └── Questions
│       ├── Platform-Baselines.md                            baseline list, baseline contents          platform
│       │   ├── Baseline List
│       │   └── Baseline Contents
│       └── Software-List.md                                 list reading, decision entry, questions   platform
│           ├── List Reading
│           ├── Decision Entry
│           └── Questions
├── Reference.md                                             the part's opening page                   kit-core
├── Reference\                                               catalogs
│   ├── Conventions.md                                       names, dates, identifiers                 kit-core
│   ├── Placeholders.md                                      angle-bracket values of every kit         kit-core
│   ├── Glossary.md                                          the words of every kit, the roles         kit-core
│   ├── Folder-Layout.md                                     folders of the kits and workspaces        kit-core
│   ├── cm-kit\                                              cm-kit catalogs
│   │   ├── Commands.md                                      commands, options, exit codes             cm-kit
│   │   ├── Exit-Codes.md                                    exit code meanings                        cm-kit
│   │   ├── Settings-File.md                                 settings lines                            cm-kit: settings
│   │   ├── Full-Settings-File.md                            the whole settings file to copy           cm-kit: settings
│   │   ├── Reports.md                                       command output                            cm-kit
│   │   ├── Records.md                                       record types, fields                      cm-kit: record
│   │   ├── Work-Metrics.md                                  work metric rules                         cm-kit: status
│   │   ├── Deliverable-Evidence.md                          deliverable evidence                      cm-kit: document
│   │   ├── Warehouse-Tables.md                              warehouse columns                         cm-kit: warehouse
│   │   ├── Server-Requirements.md                           states, fields, policies, token           cm-kit: project
│   │   ├── Questions.md                                     role questions, answering commands        cm-kit
│   │   ├── Exchanges.md                                     handoffs between roles                    cm-kit
│   │   ├── Export-Format.md                                 change request export layout              cm-kit: intake
│   │   ├── Release-Files.md                                 scans sheet, media folder                 cm-kit: release
│   │   ├── Excerpt-Files.md                                 map sheet, interfaces sheet, names file   cm-kit: excerpt
│   │   ├── Install-Files.md                                 expected sheet, install table             cm-kit: install
│   │   ├── Document-Files.md                                revisions, reviews, submissions sheets    cm-kit: document
│   │   ├── Transfer-Files.md                                transfer manifest                         cm-kit: transfer
│   │   ├── Record-Export-Files.md                           record export files, manifest             cm-kit: record
│   │   ├── Status-Files.md                                  objectives sheet                          cm-kit: status
│   │   ├── Service-Files.md                                 services sheet                            cm-kit: service
│   │   └── System-Map.md                                    change stages, folders, commands          cm-kit
│   ├── CMDB\                                                CMDB module catalogs
│   │   ├── Commands.md                                      commands, exit codes                      cmdb
│   │   ├── Settings-File.md                                 settings lines                            cmdb
│   │   ├── Reports.md                                       command output                            cmdb
│   │   ├── Record-Types.md                                  record types, check rules                 cmdb
│   │   └── File-Layouts.md                                  workbook, working set, exchange files     cmdb
│   ├── ATC\                                                 ATC catalogs
│   │   ├── Repository-Layout.md                             the additions' folders                    atcv1
│   │   │   ├── Repository Root
│   │   │   ├── Additions Package
│   │   │   ├── Local Files
│   │   │   └── Tests
│   │   ├── Interfaces.md                                    what cm-kit reads from the additions      atcv1
│   │   │   ├── Run Record Job Status
│   │   │   ├── Evidence Set Address
│   │   │   ├── Export Bundle Version
│   │   │   ├── Export Bundle Name
│   │   │   ├── Source Path Format
│   │   │   ├── Identifying Fields
│   │   │   ├── Interface Check
│   │   │   └── Interface Changes
│   │   ├── Change-Request-Input.md                          change request input layout               atcv1
│   │   │   ├── Document Layout
│   │   │   ├── Fields
│   │   │   ├── Requirement References
│   │   │   ├── Conversion
│   │   │   ├── Number Check
│   │   │   └── Change Request Numbers
│   │   ├── ATC-Configuration.md                             atc_config.yaml lines                     atcv1
│   │   ├── ATC-Artifacts.md                                 ATC file forms, examples                  atcv1
│   │   ├── Trace-Comments.md                                trace comments in code                    atcv1
│   │   ├── Command-Sequence.md                              ATC commands for one evidence set         atcv1
│   │   │   ├── Sequence
│   │   │   ├── Git
│   │   │   ├── Working Folder
│   │   │   ├── Artifacts On Disk
│   │   │   ├── Git LFS
│   │   │   ├── Procedure Name Check
│   │   │   ├── Skipped Publish
│   │   │   ├── Exit Codes
│   │   │   ├── Output Files
│   │   │   ├── Services
│   │   │   ├── Commands Outside The Sequence
│   │   │   ├── Volatility Metric
│   │   │   └── Development Features
│   │   ├── Evidence-Contract.md                             what a consumer can rely on               atcv1
│   │   │   ├── Schema Guarantees
│   │   │   ├── Identifying Fields
│   │   │   ├── Contract Check
│   │   │   ├── Schema Gaps
│   │   │   └── Contract Standing
│   │   ├── Evidence-Store.md                                what the evidence store keeps             atcv1
│   │   │   ├── Evidence Root
│   │   │   ├── Storage
│   │   │   ├── Retention
│   │   │   ├── Protection
│   │   │   ├── Run Address
│   │   │   ├── Run Record
│   │   │   ├── Export Bundle
│   │   │   ├── Default Identity Refusal
│   │   │   ├── Store Outcomes
│   │   │   └── Stored Set Check
│   │   ├── Pipeline-Definitions.md                          the pipeline definition                   atcv1
│   │   │   ├── Definition
│   │   │   ├── Pipeline Variables
│   │   │   ├── Install Step
│   │   │   ├── Store Step
│   │   │   ├── Pipeline Steps
│   │   │   ├── Permissions
│   │   │   ├── Retention
│   │   │   ├── Pipeline Differences
│   │   │   └── Proving Builds
│   │   ├── Report-Provenance.md                             each report's commit                      atcv1
│   │   │   ├── Report Rows
│   │   │   ├── Format Mechanisms
│   │   │   ├── Repository Configuration
│   │   │   ├── ATC Behavior
│   │   │   └── Provenance Check
│   │   ├── Run-Identity.md                                  a run's identity                          atcv1
│   │   │   ├── Variable Mapping
│   │   │   ├── Branch Name
│   │   │   ├── Branch Protection
│   │   │   ├── Commit
│   │   │   ├── Checkout Depth
│   │   │   └── ATC Defaults
│   │   └── Wheel-Scripts.md                                 the wheel folder scripts                  atcv1
│   │       ├── Folder Contents
│   │       ├── Additions Wheel Build
│   │       ├── Delivery Set
│   │       └── ATC Wheel Build
│   └── Platform\                                            platform catalogs
│       └── Commands.md                                      cm platform list, show, read              platform
├── Maintenance.md                                           the part's opening page                   kit-core
├── Maintenance\                                             upkeep
│   ├── Upgrades.md                                          cm-kit and ATC upgrades                   kit-core
│   │   ├── Order
│   │   ├── Terminal
│   │   ├── Wheels
│   │   ├── Wheel Folders
│   │   ├── Kit Install
│   │   ├── Workspace Upgrade
│   │   ├── CMDB Model (only when the CMDB module changed)
│   │   ├── CM Tables (only when the CMDB module changed)
│   │   ├── Settings Branch
│   │   ├── Bravo
│   │   ├── Kit Rollback (only to go back)
│   │   └── ATC (only when ATC changed)
│   ├── ATC-Release.md                                       an ATC release taken in                   atcv1
│   │   ├── Release Source
│   │   ├── Version Files
│   │   ├── Patches
│   │   ├── Report Templates
│   │   ├── ATC Modules
│   │   ├── Additions Tests
│   │   ├── Defect Review
│   │   ├── Wheel Folder Rebuild
│   │   ├── Evidence Checks
│   │   └── Evidence Readability
│   ├── Backups.md                                           copies of the records                     kit-core
│   │   ├── Database Backup
│   │   ├── File Copies
│   │   └── Backup Check
│   ├── Restores.md                                          copies put back                           kit-core
│   │   ├── Database Restore
│   │   ├── Store Restore
│   │   ├── Evidence Store Restore
│   │   ├── Restore To Another Folder
│   │   └── Restore Check
│   ├── Token-Renewal.md                                     token replaced                            kit-core
│   │   ├── Replacement Token
│   │   └── Expiring Token
│   ├── Agent-Changes.md                                     build agent after a change                kit-core
│   │   ├── Restart After An Install
│   │   ├── Another Pool
│   │   ├── Another Server Address
│   │   ├── Agent Version
│   │   └── Kit Wheel On The Agent
│   ├── Gate-Runs.md                                         a kit's gate run on a clone               kit-core
│   │   ├── Run
│   │   └── One Step
│   ├── Pipeline-Changes.md                                  pipeline after a change                   cm-kit: pipeline
│   │   ├── Settings Copy
│   │   ├── Another Pool
│   │   ├── Build Token
│   │   └── Build Queued Again
│   ├── Warehouse-Rebuild.md                                 warehouse rebuilt                         cm-kit: warehouse
│   │   ├── Backup
│   │   ├── Drop
│   │   ├── Build
│   │   ├── Load
│   │   └── Rebuild Check
│   ├── Gate-Thresholds.md                                   to write: quality gates each increment    atcv1
│   │   ├── Gate Figures
│   │   ├── Threshold Change
│   │   └── Chief Engineer Approval
│   ├── Server-Setting-Changes.md                            settings, server changes                  cm-kit: settings
│   │   ├── Settings File
│   │   ├── Project Settings
│   │   ├── Branch Policies
│   │   ├── Pipelines
│   │   ├── Shared Settings
│   │   ├── Pull Request Audit
│   │   └── Record Of The Change
│   ├── People-Sync.md                                       groups kept with the CMDB                 cm-kit
│   │   ├── Load
│   │   ├── Differences
│   │   ├── Server Groups
│   │   ├── Role Change
│   │   └── CMDB Workbook
│   └── Monitoring.md                                        signs read on a schedule                  kit-core
│       ├── Signs
│       ├── Scheduled Check
│       ├── Record Store
│       ├── Server
│       ├── Token
│       ├── Token Day
│       ├── Build Agent
│       ├── Server Job Agent
│       ├── Evidence Store
│       └── Settings Audit
├── Troubleshooting.md                                       the part's opening page                   kit-core
└── Troubleshooting\                                         messages of the whole system
    ├── Server-Connection.md                                 server connection messages                kit-core
    │   ├── Kit
    │   ├── Git
    │   ├── Pipeline
    │   ├── Token Check
    │   ├── Token For Git
    │   ├── Plain HTTP Warning
    │   ├── Trusted Certificate
    │   ├── Proxy
    │   └── Large Files
    ├── Scheduled-Checks.md                                  failed scheduled runs                     kit-core
    │   └── Failed Run
    ├── Change-Control.md                                refused commits, failed runs, stops       cm-kit: change, pipeline
    │   ├── Refused Commit
    │   ├── Failed Run
    │   └── Stopped Builds
    └── ATC.md                                               ATC's known defects                       atcv1
        ├── Handled Beside ATC
        ├── Fixed In The Local Build
        ├── Rules ATC Adds
        └── Accepted Defects
```

## Reader Paths

The home page's First Page For Each Reader section gives each role its first page and its path through the manual.

| Role | First page | Path |
| --- | --- | --- |
| Configuration management lead | Introduction, Overview | Roles, First Run, Installation, Configuration, User Guide cm-kit, Maintenance |
| Pipeline engineer | Introduction, Roles | Computer, Build Agent, Pipelines, ATC, Agent Changes, Pipeline Changes |
| Developer | Introduction, Roles | cm-kit Concepts, Development, Gate Runs, Change Control, Troubleshooting Change Control |
| Requirements developer | Introduction, Roles | cm-kit Concepts, Change Requests, Trace Reports, ATC Change Request Input |
| Analyst | Introduction, Roles | CMDB Overview, Everyday Records, Records, Workbooks, Record Collection |

## Page Entries

Each table gives a part's pages, with the kind, the readers, and the objective. The Glossary defines each role, and the lead is the configuration management lead. The roles shown are a first assignment for the lead to check.

### Home And Introduction

| Page | Kind | Readers | Objective |
| --- | --- | --- | --- |
| Manual | Explanation | Every role | Find the part for a job and the first page for their role |
| Overview | Explanation | Every role | Name each kit and module, and say what each does |
| Roles | Explanation | Every role | Find their role's inputs, its work, and what the kits read from it |
| Traceability | Explanation | Lead, analyst | Follow a customer request to the build that delivered it |
| Limits | Explanation | Lead | Say what each check proves and what it does not |
| First Run | Tutorial | Lead, pipeline engineer | Take one repository from a kit install to a checked branch |
| First Change | How-to | Lead, project administrator | Take a project from an installed kit to one change that reads authorized, by the pages in order |

### Installation

| Page | Kind | Readers | Objective |
| --- | --- | --- | --- |
| Values | Reference | Lead | Collect each value the installation needs before it starts |
| Computer | How-to | Lead, pipeline engineer | Set up a computer with the programs, folders, and clones the kits need |
| Package Source | How-to | Pipeline engineer | Choose and check where the kits' packages install from |
| Kits | How-to | Lead | Install each kit from its wheel folder |
| Workspaces | How-to | Lead | Make a workspace with its settings file, and open a terminal in it |
| Filled Manuals | How-to | Lead | Write a copy of the manual with the site's values filled in |
| Accounts | How-to | Lead | Set up the service account, the database login, and the groups |
| Tokens | How-to | Lead | Create and check each token and password the kits use |
| Closed Network | How-to | Lead | Move the kits and their files to Bravo by transfer |

### Configuration

| Page | Kind | Readers | Objective |
| --- | --- | --- | --- |
| Server Project | How-to | Lead | Set up the project, groups, and policies the kits check |
| Repositories | How-to | Lead | Set up the kits for several repositories |
| Build Agent | How-to | Pipeline engineer | Install and register a build agent |
| Pipelines | How-to | Pipeline engineer | Add the gate, load, report, and media pipelines to a repository |
| ATC | How-to | Pipeline engineer | Add ATC to a repository and its build |
| CM Tables | How-to | Lead | Create the CM tables in the CM database |
| Warehouse | How-to | Lead | Create the warehouse tables |
| Platform | How-to | Lead | Set the platform module's settings |
| Scheduled Checks | How-to | Lead | Run the loads and checks on a schedule |

### User Guide

| Page | Kind | Readers | Objective |
| --- | --- | --- | --- |
| cm-kit Concepts | Explanation | Every cm-kit role | Decide whether a commit needs an approved change, and which kind of release a release is |
| Records | How-to | Lead | Load work items into the record store, and export the kit's model |
| Change Requests | How-to | Requirements developer | Turn a change request into a Feature with its requirement files |
| Development | How-to | Developer | Take a change from its branch to the integration branch, with its ATC files |
| Change Control | How-to | Lead | Tie each commit to an approved change, and read the gate's result |
| Governance | How-to | Lead | Record a control change and an acceptance |
| Releases | How-to | Lead | Tag, audit, and promote a release |
| Release Delivery | How-to | Lead | Build a release's media, SBOM, SVD, and delivery bundle |
| Trace Reports | How-to | Requirements developer, lead | Report the trace from requirements to code and tests |
| Database Designs | How-to | Developer | Audit a release's database scripts against the design |
| Model Excerpts | How-to | Analyst | List the components a change touched |
| Sites | How-to | Lead | Compare a site's expected installs with its records |
| Documents | How-to | Lead | Control a document, its revisions, and its deliverables |
| Transfers | How-to | Lead | Record a transfer and its receipt |
| Shared Services | How-to | Lead | Keep the service register and its requests |
| Reports | How-to | Lead, analyst | Run the status reports and load the warehouse |
| Metrics | How-to | Lead, analyst | Produce the metrics from the warehouse |
| CMDB Overview | Explanation | Analyst, lead | Find the part of the CMDB module that keeps each kind of record |
| Everyday Records | Reference | Analyst | Find the record each everyday job uses |
| CMDB Records | How-to | Analyst | Check and load record files and decision files |
| Workbooks | How-to | Analyst | Run a workbook round and record its attestations |
| Record Collection | How-to | Analyst | Plan a collection and run its batches |
| Round Trip | How-to | Analyst | Take working sets through a round trip to cutover |
| Exchange | How-to | Lead | Write the exchange files cm-kit reads |
| ATC Overview | Explanation | Developer, pipeline engineer | Choose the additions command for each ATC job |
| Gate Status | How-to | Pipeline engineer | Show the gate's status on a pull request |
| Platform Baselines | How-to | Lead | List the baselines and show a baseline's contents |
| Software List | How-to | Lead | Read the platform team's software list into the CM database |
| Media Log | How-to | Lead | Read the platform team's media log into the CM database |

### Reference

Each Reference page is a catalog the reader looks up while working. Its readers are the roles that use its kit.

| Page | Readers | Fact the reader looks up |
| --- | --- | --- |
| Conventions | Every role | A name, date, or identifier form |
| Placeholders | Every role | What to type for an angle-bracket value |
| Glossary | Every role | A kit's word or a role |
| Folder Layout | Lead, pipeline engineer | The folder that keeps a kit's or a workspace's files |
| cm-kit catalogs | Lead, developer, pipeline engineer | A command, exit code, settings line, report, record type, or file layout |
| CMDB module catalogs | Analyst, lead | A command, settings line, report, record type, or file layout |
| ATC catalogs | Developer, pipeline engineer, requirements developer | An ATC folder, interface, configuration line, file form, or input layout |
| Platform Commands | Lead | A platform command and its output |

### Maintenance

| Page | Kind | Readers | Objective |
| --- | --- | --- | --- |
| Upgrades | How-to | Lead | Upgrade each kit to the release the settings branch names |
| ATC Release | How-to | Pipeline engineer | Build and check the wheel folder for an ATC release |
| Backups | How-to | Lead | Copy the records and check the copies |
| Restores | How-to | Lead | Put copies back and check them |
| Token Renewal | How-to | Lead | Replace a token before it expires |
| Agent Changes | How-to | Pipeline engineer | Keep the build agent working after a change |
| Gate Runs | How-to | Developer | Run a kit's gate on a clone, and record a passing run for the merge |
| Pipeline Changes | How-to | Pipeline engineer | Update a pipeline after a change |
| Warehouse Rebuild | How-to | Lead | Rebuild the warehouse from the records |
| Gate Thresholds | How-to | Pipeline engineer | Change the quality gate thresholds with the chief engineer's approval |
| Server Setting Changes | How-to | Lead | Change a server setting and record the change |
| People Sync | How-to | Lead | Keep the server groups matched with the CMDB |
| Monitoring | How-to | Lead | Read the system's signs on a schedule |

### Troubleshooting

Each Troubleshooting page gives each message a heading, with its cause and its fix under it.

| Page | Readers | Objective |
| --- | --- | --- |
| Server Connection | Every role | Fix a message about the connection to the server |
| Scheduled Checks | Lead | Fix a failed scheduled run |
| Change Control | Developer, lead | Fix a refused commit, a failed run, or a stopped build |
| ATC | Developer, pipeline engineer | Work around or fix a known ATC defect |

## Pages To Change

The tree differs from the pages in these places. Each page changes as its work is done.

| Page | Change |
| --- | --- |
| The four manuals | Joined into one manual. Each kit's Installation, Configuration, Maintenance, and Troubleshooting part pages that only name cm-kit's manual are taken out |
| cm-kit, Manual, and each part's opening page | Move to `kit-core`, and cover the whole system |
| cm-kit, Introduction, Overview | Covers the whole system, its kits, and its modules |
| CMDB module, Introduction, Overview and Everyday Records | Move to User Guide, CMDB |
| atcv1, Introduction, Overview | Moves to User Guide, ATC |
| atcv1, Introduction, Repository Layout and Interfaces | Move to Reference, ATC |
| atcv1, Maintenance, Wheel Scripts | Moves to Reference, ATC |
| cm-kit, Reference, ATC Configuration, ATC Artifacts, and Trace Comments | Move to Reference, ATC |
| The CMDB module's, atcv1's, and the platform module's Placeholders and Glossary | Join the shared Placeholders and Glossary |
| cm-kit, Installation, Workspaces | Site Modules added, once the `[modules]` section is built |
| Pages that mix explanation into procedures | Each explanation section moves to a page of its own kind. Decided page by page as each page is rewritten |
| The CMDB module's pages | Move from `cmdb/docs` to User Guide, CMDB and Reference, CMDB |
| cm-kit, Configuration, ATC | Moves to atcv1. Pipeline Variables and Run Identity are taken out, since Reference, ATC covers them. Log Of A Good Build becomes the page's Examples section |
| cm-kit, User Guide, Concepts | Each section's Behavior, Commands, and Records lists move to Reference, cm-kit, Commands and Records, where those pages lack them, since a list of commands is reference |
| cm-kit, Troubleshooting, Change Control | Refused Commit, Failed Run, and Stopped Builds give each message a heading, with its cause and its fix under it. The ATC checks' messages, now in Development's Troubleshooting section, join them |
| kit-core, Troubleshooting, Scheduled Checks | Failed Run gives each result a heading, with its cause and its fix under it. Reading the last run's result goes back to Configuration, Scheduled Checks as the page's Check |
| atcv1, User Guide, Change Request Input | Moves to Reference, ATC |
| atcv1, User Guide, Defects | Moves to Troubleshooting, ATC |
| Each page | Its opening states its objective, what the reader must know first, and what it leaves to other pages. Each task ends with a Check section |
| Each command and settings catalog | Its entries follow the Reference Entries pattern |

## Files Beside The Manual

These files govern the manual and are not part of it.

| File | What it does |
| --- | --- |
| `WRITING.md` | The writing rules, in each kit |
| `core/docs/Outline.md` | This plan. The outline check reads its tree |
| Style sheet | Proposed. Records each style decision made while writing, beside `WRITING.md` |
| Release notes | Each kit release's changes, deprecations, and migration steps |
| Code owners file | Proposed. Names the reviewer for each folder of pages |

## Outside The Manuals

Work no kit covers. The manuals name it and give no steps for it.

- Network access.
- Access changes.
- Password rotation.
- Certificate renewal.
- Restore tests.
- Disk space.
- Server upgrades.
- Compliance assessments.
- Containers, kept in a separate set of files.
