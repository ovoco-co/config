# Manual Outline

The plan of the system's manual, which covers cm-kit, CMDB-kit, the ATC additions, and the platform module. The tree shows the manual's parts, its pages, and each page's sections in order, with what each page covers and the folder that keeps it. A section is named here before it is written, and a page has the sections named here and no others.

## Rules

- The system has one manual, in seven parts, in this order: Introduction, Installation, Configuration, User Guide, Reference, Maintenance, Troubleshooting.
- A page is kept beside the code it describes. `kit-core`'s folder keeps the system pages. A module's folder keeps its chapter and its catalogs. A publishing step assembles the manual from the installed packages in the tree's order.
- The User Guide and the Reference have a folder for each kit's plugins: cm-kit, CMDB-kit, the ATC additions, and the platform module.
- A page has one kind of content: a procedure, an explanation, a catalog, or troubleshooting. Explanation stays out of a procedure's steps.
- A page or a section has one subject. Its name joins no two subjects with "and" or "or".
- A heading names its subject, such as Release Tag. No heading starts with a verb.
- A User Guide chapter covers one module's work. A task is a section of its chapter, not a page.
- A page opens with what it covers, who does the work, and what the reader can do after reading it.
- A chapter says once, under Before You Begin, what its sections need.
- Before You Begin, Values, Examples, Check, and Troubleshooting are the sections any page may add. The trees leave them out.
- A procedure runs in the order the work is done. A case that applies only sometimes is a section of its own, and the main path names it once.
- A page describes the system as it is: no history, no version notes, and no setup only the writers use.
- The system runs on Windows, on virtual machines. Each command is shown in PowerShell, then in Git Bash.
- A Reference page is a catalog that changes in the same commit as the code it describes.
- Every page follows `WRITING.md`.

## Modules

Each kit is one command with a small core and a set of modules. The three kits share one core package, `kit-core`. A module depends only on modules in a lower layer.

| Layer | cm-kit modules |
| --- | --- |
| 1, facts | `record`, `settings` |
| 2, ties | `change` |
| 3, releases | `release`, `intake`, `project` |
| 4, work | `pipeline`, `governance`, `install`, `document`, `excerpt`, `transfer`, `service`, `platform` |
| 5, reports | `status`, `warehouse` |

Every site runs `record`, `settings`, `change`, and `release`. The app's settings file names a site's optional modules in its `[modules]` section. The `platform` module is a package of its own, `cm-kit-platform`, installed beside cm-kit on Alpha.

| Layer | CMDB-kit modules |
| --- | --- |
| 1, model | `model`, `tables` |
| 2, records | `records`, `sets`, `exchange` |
| 3, teams | `workbooks`, `attest`, `wave`, `trial`, `library`, `cutover`, `manual` |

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
│   └── First-Run.md                                         repository to checked branch              cm-kit
│       ├── Kit Install
│       ├── Workspace
│       ├── Loads
│       ├── Branch List
│       └── Next Tasks
├── Installation.md                                          the part's opening page                   kit-core
├── Installation\                                            new computer to working kits
│   ├── Values.md                                            values set once                           kit-core
│   │   ├── Values From Other People
│   │   ├── Folders
│   │   ├── Settings File Lines
│   │   ├── Values For Each Run
│   │   └── Command Path
│   ├── Computer.md                                          programs, folders, clones                 kit-core
│   │   ├── Programs
│   │   ├── Folder Layout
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
│   │   ├── CMDB-kit Wheel Folder
│   │   ├── ATC Wheel Folder
│   │   ├── Wheel Folders On Bravo
│   │   ├── cm-kit
│   │   ├── CMDB-kit
│   │   ├── ATC
│   │   ├── Platform Module (to write)
│   │   ├── Service Account Environments
│   │   ├── Command Path
│   │   └── Release Alone
│   ├── Workspaces.md                                        workspace folders, settings, terminal     kit-core
│   │   ├── cm-kit Workspace
│   │   ├── Site Modules (to write)
│   │   ├── CMDB-kit Workspace
│   │   ├── New Terminal
│   │   ├── Next Step
│   │   ├── Settings Repository
│   │   ├── Workspace Folder Choice
│   │   └── Several Projects
│   ├── Filled-Manuals.md                                    manual copies with your values            kit-core
│   │   ├── Missing Values
│   │   ├── cm-kit Manual
│   │   ├── CMDB-kit Manual
│   │   ├── Filled Copies
│   │   ├── Values The Settings File States
│   │   └── Values For Each Shell
│   ├── Accounts.md                                          service account, login, groups            kit-core
│   │   ├── Service Account
│   │   ├── Database Login
│   │   └── Groups
│   ├── Tokens.md                                            credentials                               kit-core
│   │   ├── Scopes
│   │   ├── Token
│   │   ├── Token Check
│   │   ├── CMDB-kit Password
│   │   └── Token For Your Account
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
│   │   ├── Words On This Page
│   │   ├── Groups
│   │   ├── Project Setup
│   │   ├── Permissions
│   │   ├── Policies
│   │   ├── Build Authorization
│   │   ├── Increment Iterations
│   │   ├── Wiki
│   │   ├── Notice To The Lead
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
│   │   ├── Pipeline Variables
│   │   ├── Run Identity
│   │   ├── Store By Hand
│   │   ├── Log Of A Good Build
│   │   ├── Hook Configuration
│   │   └── After A Restart
│   ├── CM-Tables.md                                         CM tables in the CM database              CMDB-kit: tables
│   │   ├── CM Tables
│   │   ├── Server Certificate
│   │   └── Design Databases
│   ├── Warehouse.md                                         warehouse tables                          cm-kit: warehouse
│   │   ├── Warehouse Settings
│   │   ├── Warehouse Tables
│   │   └── CM Table Changes
│   ├── Platform.md                                          platform module settings                  platform
│   │   └── Platform Section
│   ├── Scheduled-Checks.md                                  loads, checks on a schedule               kit-core
│   │   ├── Reporting Schedule
│   │   ├── Control Day
│   │   ├── Check Script
│   │   ├── Schedule
│   │   └── Failed Run
│   └── CM-Page.md                                           to write: CM page extension               cm-kit
│       ├── Extension Package
│       ├── Local Gallery
│       └── Collection Install
├── User-Guide.md                                            the part's opening page                   kit-core
├── User-Guide\                                              one chapter for each plugin's work
│   ├── cm-kit\                                              cm-kit modules
│   │   ├── Records.md                                       store, loads, next step                   cm-kit: record
│   │   │   ├── Record Store
│   │   │   ├── Work Item Load
│   │   │   ├── Next Step
│   │   │   └── Model Export
│   │   ├── Change-Requests.md                               change request to Feature                 cm-kit: intake
│   │   │   ├── Change Intake
│   │   │   ├── Change Request Export
│   │   │   └── Requirement Files
│   │   ├── Development.md                                   branch to integration branch              cm-kit: change
│   │   │   ├── Developer Work
│   │   │   ├── Pull Request
│   │   │   ├── Review
│   │   │   └── Database Change
│   │   ├── ATC-Files.md                                     a change's ATC files                      cm-kit: change
│   │   │   ├── ATC Files For A Change
│   │   │   ├── Refused Commit
│   │   │   └── Failed Run
│   │   ├── Change-Control.md                                commit to approved change, gate           cm-kit: change, pipeline
│   │   │   ├── Rule
│   │   │   ├── Build Steps
│   │   │   ├── Branch List
│   │   │   ├── Unit Test Audit
│   │   │   ├── Gate
│   │   │   ├── Stopped Builds
│   │   │   └── ATC Runs
│   │   ├── Governance.md                                    control change, acceptances               cm-kit: governance
│   │   │   ├── Decisions
│   │   │   ├── Control Change
│   │   │   ├── Acceptance
│   │   │   ├── Report Period
│   │   │   └── Decisions File
│   │   ├── Releases.md                                      tag, audit, promotion                     cm-kit: release
│   │   │   ├── Release Kinds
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
│   ├── CMDB-kit\                                            CMDB-kit modules
│   │   ├── Overview.md                                      what CMDB-kit does                        CMDB-kit
│   │   │   ├── Workspace
│   │   │   ├── Modules
│   │   │   ├── Results
│   │   │   └── Sign-In
│   │   ├── Everyday-Records.md                              everyday job records                      CMDB-kit
│   │   │   ├── Records For Each Job
│   │   │   └── one section for each record
│   │   ├── Records.md                                       data files, check, load                   CMDB-kit: records, library
│   │   │   ├── Record Files
│   │   │   ├── Load
│   │   │   ├── Decision Files
│   │   │   ├── Contract
│   │   │   ├── Library
│   │   │   ├── Software Approvals
│   │   │   └── Tables From Documents
│   │   ├── Workbooks.md                                     team workbooks, attestation               CMDB-kit: workbooks, attest
│   │   │   ├── Team Workbooks
│   │   │   ├── Workbook Round
│   │   │   └── Attestation
│   │   ├── Record-Collection.md                             plan, sources, waves                      CMDB-kit: wave, trial
│   │   │   ├── Plan
│   │   │   ├── Sources
│   │   │   ├── Schema Fit
│   │   │   ├── Codex Drafts
│   │   │   ├── Waves
│   │   │   └── Team Records
│   │   ├── Round-Trip.md                                    working sets, cutover                     CMDB-kit: sets, cutover
│   │   │   ├── Working Sets
│   │   │   ├── Backup
│   │   │   ├── Round Trip
│   │   │   ├── Amendment
│   │   │   └── Cutover
│   │   └── Exchange.md                                      files cm-kit reads                        CMDB-kit: exchange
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
│   │   ├── Change-Request-Input.md                          change requests ATC reads                 atcv1
│   │   │   ├── Document Layout
│   │   │   ├── Fields
│   │   │   ├── Requirement References
│   │   │   ├── Conversion
│   │   │   ├── Number Check
│   │   │   └── Change Request Numbers
│   │   ├── Gate-Status.md                                   the gate's status on a pull request       atcv1
│   │   │   ├── Behavior
│   │   │   ├── Configuration
│   │   │   ├── Pipeline Step
│   │   │   ├── Hand Run
│   │   │   ├── Permissions
│   │   │   ├── Pull Request Link
│   │   │   └── Hand Run On A Workstation
│   │   └── Defects.md                                       ATC's known defects                       atcv1
│   │       ├── Handled Beside ATC
│   │       ├── Fixed In The Local Build
│   │       └── Accepted Defects
│   └── Platform\                                            platform module
│       └── Platform-Baselines.md                            baseline list, baseline contents          platform
│           ├── Baseline List
│           └── Baseline Contents
├── Reference.md                                             the part's opening page                   kit-core
├── Reference\                                               catalogs
│   ├── Conventions.md                                       names, dates, identifiers                 kit-core
│   ├── Placeholders.md                                      angle-bracket values of every kit         kit-core
│   ├── Glossary.md                                          the words of every kit, the roles         kit-core
│   ├── cm-kit\                                              cm-kit catalogs
│   │   ├── Commands.md                                      commands, options, exit codes             cm-kit
│   │   ├── Exit-Codes.md                                    exit code meanings                        cm-kit
│   │   ├── Settings-File.md                                 settings lines                            cm-kit: settings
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
│   ├── CMDB-kit\                                            CMDB-kit catalogs
│   │   ├── Commands.md                                      commands, exit codes                      CMDB-kit
│   │   ├── Settings-File.md                                 settings lines                            CMDB-kit
│   │   ├── Reports.md                                       command output                            CMDB-kit
│   │   ├── Record-Types.md                                  record types, check rules                 CMDB-kit
│   │   └── File-Layouts.md                                  workbook, working set, exchange files     CMDB-kit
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
│   │       └── ATC Wheel Build
│   └── Platform\                                            platform catalogs
│       └── Commands.md                                      cm platform list, cm platform show        platform
├── Maintenance.md                                           the part's opening page                   kit-core
├── Maintenance\                                             upkeep
│   ├── Upgrades.md                                          cm-kit and ATC upgrades                   kit-core
│   │   ├── Kits To Upgrade
│   │   ├── Wheels
│   │   ├── Wheel Folders
│   │   ├── Kit Install
│   │   ├── Workspace Upgrade
│   │   ├── CMDB-kit Model (only when CMDB-kit changed)
│   │   ├── CM Tables (only when CMDB-kit changed)
│   │   ├── Version Line
│   │   ├── Bravo
│   │   ├── Kit Rollback (only to go back)
│   │   └── ATC (only when ATC changed)
│   ├── ATC-Release.md                                       a later ATC release                       atcv1
│   │   ├── Mirror Refresh
│   │   ├── Local Build
│   │   ├── Version Files
│   │   ├── Additions Tests
│   │   ├── Defect Review
│   │   ├── Wheel Folder Rebuild
│   │   ├── Evidence Checks
│   │   └── Prior Evidence Readability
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
│   │   ├── Agent Version
│   │   └── Kit Wheel On The Agent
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
│   ├── Rehearsals.md                                        workspaces emptied, database rebuilt      kit-core
│   │   ├── Backup
│   │   ├── Workspaces
│   │   └── Database
│   ├── Model-Migration.md                                   records onto a later model                CMDB-kit: model
│   │   ├── Backup
│   │   ├── Move
│   │   └── Database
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
    └── Server-Connection.md                                 server connection messages                kit-core
        ├── Kit
        ├── Git
        ├── Pipeline
        ├── Token Check
        ├── Token For Git
        ├── Plain HTTP Warning
        ├── Trusted Certificate
        ├── Proxy
        └── Large Files
```

## Pages To Change

The tree differs from the pages in these places. Each page changes as its work is done.

| Page | Change |
| --- | --- |
| The four manuals | Joined into one manual. Each kit's Installation, Configuration, Maintenance, and Troubleshooting part pages that only name cm-kit's manual are taken out |
| cm-kit, Manual, and each part's opening page | Move to `kit-core`, and cover the whole system |
| cm-kit, Introduction, Overview | Covers the whole system, its kits, and its modules |
| CMDB-kit, Introduction, Overview and Everyday Records | Move to User Guide, CMDB-kit |
| atcv1, Introduction, Overview | Moves to User Guide, ATC |
| atcv1, Introduction, Repository Layout and Interfaces | Move to Reference, ATC |
| atcv1, Maintenance, Wheel Scripts | Moves to Reference, ATC |
| cm-kit, Reference, ATC Configuration, ATC Artifacts, and Trace Comments | Move to Reference, ATC |
| CMDB-kit, atcv1, and platform Placeholders and Glossary | Join the shared Placeholders and Glossary |
| cm-kit, Installation, Kits | Platform Module added, from the platform module's Installation page |
| cm-kit, Installation, Workspaces | Site Modules added, once the `[modules]` section is built |
| cm-kit, Configuration, CM Database | Split into CM Tables, with CMDB-kit, and Warehouse, with cm-kit. Its Filled Manuals section is taken out: Filled Manuals is a page of its own |
| platform, Configuration | Becomes Configuration, Platform |
| cm-kit, Introduction, Limits | People And Names renamed Names |
| cm-kit, Configuration, Pipelines | Feature And Branch renamed Feature Branch. Load And Report Pipelines split into Load Pipeline, Report Pipelines |
| cm-kit, Configuration, ATC | Feature And Branch renamed Feature Branch |
| cm-kit, User Guide, Development | Branch And Pull Request renamed Pull Request |
| cm-kit, User Guide, ATC Files | Refused Commit Or Failed Run split into Refused Commit, Failed Run |
| cm-kit, User Guide, Releases | Scans And Promotion split into Scans, Promotion |
| cm-kit, Maintenance, Backups And Restores | Split into Backups, Restores |
| cm-kit, Maintenance, Agent And Pipeline Changes | Split into Agent Changes, Pipeline Changes |
| cm-kit, Maintenance, Token Renewal | The second Old Token section taken out |
| cm-kit, Maintenance, Warehouse Rebuild | Build And Load split into Build, Load. Check Of The Rebuild renamed Rebuild Check |
| cm-kit, Maintenance, Monitoring | Server And Token split into Server, Token |
| CMDB-kit, User Guide, Record Collection | Plan And Sources split into Plan, Sources |
| atcv1, User Guide, Defects | Fixed in the Local Build written in title case |
| atcv1, Reference, Command Sequence | Artifacts on Disk, Commands Outside the Sequence written in title case |
| atcv1, Reference, Pipeline Definitions | Install And Store split into Install Step, Store Step |
| Pages that mix explanation into procedures | Each explanation section moves to a page of its own kind. Decided page by page as each page is rewritten |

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
