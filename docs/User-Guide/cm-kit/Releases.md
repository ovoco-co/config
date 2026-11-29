# Releases

Release treats each tag in the store as a release. It lists the releases, lists the changes a release installs, audits a release, and records what the release needs before it ships, from its scans to its media. The configuration management lead runs it after the build engineers tag a release. A release is a build you ship, marked in the repository by a tag.

## Before You Begin

- A terminal in the workspace folder, with the kits' environments on. See New Terminal on [Workspaces](../../Installation/Workspaces.md).

## Release Kinds

### Behavior

Release reads each tag in the store as a release, and Record's tag load writes the tags. See Tag.

- The list command shows one row for a tag, with its release type and the release before it. See Release Before. The release type comes from the tag's name, by the types in your settings file. See Types In The Settings File.
- The contents command lists the changes a release installs. What a release adds is the commits its tag reaches that the tag of the release before it does not, and the command lists the change behind those commits, with its change request, its state, and its approval.
- The audit command judges those same commits with Change's rule and shows the status of each. It exits 1 when a commit on the branch has a status that does not pass. [Reports](../../Reference/Reports.md) lists the statuses under Branch List. It writes an evidence file and a release audit record, so the result stays with the release. It judges a release on its repository's integration branch. See Off Branch Commits. It refuses, with exit 2, a tag whose repository the settings file does not name, and a tag whose branch has zero commits in the store, as before the branch's first code load. A repository taken out of the settings file keeps the tags it had, so `cm release list` still lists them, and the audit of one of them is refused. [Settings File](../../Reference/Settings-File.md) says under Code Repositories Section what the audit reads for that branch, and [Reports](../../Reference/Reports.md) says under Release Audit how its report names the repository.
- The media command records the files of a release's media with a hash of each.
- The verify command checks a copy of the media against that record.
- The scans command loads the count of findings each scan tool reported, from a sheet a person fills in or from the tool's own SARIF file.
- The exception command records a named person's exception to those findings.
- The promote command records the decision to promote the release.
- The status command shows the release's state, row by row, from its scans and media to its baseline and promotion, and exits 1 while the scans block the release or the baseline is not confirmed. See Release Readiness under Decisions on [Governance](Governance.md). With the `evidence_store` line of the `atc` section in the settings file, the status command also shows the result of the ATC run of the commit the release is built from, and exits 1 when that run failed.
- The SBOM command, `cm release sbom`, records the software bill of materials the release's media build wrote, from the build or from the file, with its packages, its files, and their hashes, and the security advisories it gives. It compares the packages with those of the release before it and with the CMDB's components and supplied products, and the files with the media record. Software Bill Of Materials on [Release Delivery](Release-Delivery.md) gives the steps.
- The design command reads the design of a database at a release from SQL Server's own list of the database's objects, and keeps it in the store. It reads one side at a time, the design database or the delivered database, as the settings file's `designs` section names them.
- The design check command compares the two readings of a release, keeps each difference as a finding of the release, and exits 1 when they differ, which means the Database Design Description describes another database than the one that ships. Design Comparison on [Database Designs](Database-Designs.md) gives the steps.
- The design audit command compares the delivered database's readings at a release and at the release before. It reads the database scripts of each commit the release audit judges for the release, and credits each difference to the change of the commit whose script asked for it. It keeps each difference that zero scripts asked for, and each script's request missing from the design, as a finding of the release, and exits 1 for either. Design Audit on [Database Designs](Database-Designs.md) gives the steps.

### Tag

The build engineers tag the commit a release is built from. Record's tag load reads the tags of each repository the settings file names. For a tag it writes the commit the tag marks, with the person who tagged it and the time, and the commits the tag reaches, which are the marked commit and the commits before it in history.

A tag stays on its commit, since a release that changes after its audit is not the release that was audited. The load report lists a tag under `Moved tags` where it marks another commit than the one the store has, and where it moved from one repository the settings file names to another. The kit replaces such a tag's row and its commits. The report lists a tag absent from the server once, under `Absent from the server`, and the kit deletes it from the store. The load exits 1 for a moved tag and for an absent one. [Settings File](../../Reference/Settings-File.md) says under Code Repositories Section how the load treats a tag of a repository the settings file does not name.

### Release Kinds

You ship more than one kind of release, and the kind decides who receives it and how much checking it gets. The table gives the usual kinds. Your plan and its contract say which of them it makes.

| Kind | Purpose | Goes to |
| --- | --- | --- |
| Engineering release | A build for integration work, made before the formal tests | The other organizations you exchange software with, and the integration events |
| Post release | The build that passed the formal qualification test, with the planned work of its increment | The customer |
| Final release | The post release with the corrections from the customer's testing that the chief engineer approved | The customer |
| Maintenance release | Fixes for problems reported after a final release | The customer |
| Patch release | A fix on top of a release, for testing outside the team. The version number stays the same | The outside testers |
| Update | Security fixes and other changes installed on a site system on top of its release. The product security engineers build one each month and each quarter, and out of turn when a fix cannot wait | The sites, and the other organizations that run the product |
| Partner release | A post, final, or maintenance release built for one partner country | That partner |

The post, final, and maintenance releases are the formal releases.

#### Tag Forms

The build engineers name a tag in a form that says which kind of release it marks. The forms below are one working set. Your own forms go in the settings file, and the kit reads them from there.

| Kind | Form of the tag's name | Example |
| --- | --- | --- |
| Engineering release | `Release-`, the version, `-ER-B`, and the build number | `Release-1.0.0.06-ER-B4` |
| Post release | `Release-`, a version of four parts, `-FR-B`, and the build number | `Release-1.0.0.05-FR-B5` |
| Final release | `Release-`, a version of three parts that ends in 0, `-FR-B`, and the build number | `Release-1.0.0-FR-B2` |
| Maintenance release | The same form as a final release, with one added to the third part of the version, tagged on the release branch | `Release-1.0.1-FR-B1` |
| Patch release | `Patch-`, the version the patch goes on, `-P`, and the patch's number | `Patch-1.0.0.05-P1` |
| Update | `Update-`, the month or the quarter, letters for the update's kind, `-B`, and the build number | `Update-2026.10-SEC-B1` and `Update-2026.Q4-SEC-B1` |
| Partner release | The formal form, then a hyphen and the partner country's three-letter code | `Release-1.0.0.05-FR-B5-GBR` |

A rebuild of a release gets the next build number and a tag of its own.

A partner release often has the same source code as the release it is built from, with other data. Its tag then marks the same commit as that release's tag, and the kit judges both on the same commits. See Release Before. The media of each is recorded apart, so where their files differ, a copy of one does not pass the check of the other.

#### Types In The Settings File

You state the forms in the `release.types` section of the settings file. A line gives a type's name and a pattern for the tag names of that type. These lines give each form above a type.

```toml
[release.types]
"Maintenance" = "Release-[0-9]+[.][0-9]+[.][1-9][0-9]*-FR-B[0-9]+"
"Engineering" = "Release-.*-ER-B[0-9]+"
"Formal" = "Release-.*-FR-B[0-9]+"
"Partner" = "Release-.*-FR-B[0-9]+-[A-Z]+"
"Patch" = "Patch-.*-P[0-9]+"
"Update" = "Update-.*-B[0-9]+"
```

The kit gives a tag the first type whose pattern fits the tag's whole name. The patterns are regular expressions. [Settings File](../../Reference/Settings-File.md) describes the section.

The post and final releases share the `Formal` line, and the version in the tag's name tells a person which of the two a tag marks. The `Maintenance` line is above the `Formal` line, since a maintenance tag fits both patterns and the line nearer the top decides. `cm release list` shows the type of each tag under `Type`, and exits 1 when a tag's name matches zero lines of the section, which is how a mistyped tag is caught. A type is the name the settings file gives a form, and the kind it stands for is the one the table under Release Kinds gives.

### Release Before

The kit works out the release before a release from history. It looks at the tags whose marked commit this release's tag reaches. Among them it takes the one that reaches the most commits, which is the nearest. It passes over a tag on the same commit as this release's tag, since such a tag reaches the same commits as this release. Name another release before it with `--since`. The kit accepts a tag on the same commit there. The release then adds 0 commits. The audit shows `(no rows)` and passes with `commits 0`.

The first tagged release in a history is compared with the start of the repository.

The kit takes the nearest tag whatever its type. A formal release tagged after an engineering release is compared with that engineering release. To see what a formal release adds since the formal release before it, name that release with `--since` on the contents, audit, findings, and component list check commands.

### Off Branch Commits

The audit judges the commits on the integration branch of the repository the release's tag is in. A release tagged on another branch can reach commits made on that branch, such as the merge that brought the work there. The audit lists such a commit with the status `off branch`. It counts those commits apart on its `Result` line and leaves them out of its pass or fail result, so read that count when the release was tagged on another branch.

### Order Of Work

The work for a release runs in this order, from its tag to the sites. The table names the person who does each step and the page with the commands.

| Step | Done by | Page |
| --- | --- | --- |
| Tag the commit the release is built from, on the integration branch | Build engineer | Release Tag |
| Load the tags, and check that the kit read the tag as a release of the right type | Configuration management lead | Release Audit |
| List the changes the release installs, for the person who writes the document that describes the release | Configuration management lead | Release Audit |
| Audit the commits the release adds | Configuration management lead | Release Audit |
| Give each finding of the audit an owner and a due date, and have it fixed or accepted | Configuration management lead, with the chief engineer, who decides | Baseline Audit |
| Confirm the baseline, once the findings say the release may ship | Configuration management lead | Baseline Audit |
| Declare the problems the release ships with, once | Configuration management lead | Known Problems |
| Write the Software Version Description from the records, once the problems are declared and the media is recorded | Configuration management lead | Software Version Description on [Release Delivery](Release-Delivery.md) |
| Review the Software Version Description against the list of changes, the audit, and the findings list, before the description goes with the release | Chief engineer, on the evidence the configuration management lead gives | [Deliverable Evidence](../../Reference/Deliverable-Evidence.md) |
| Check that each change in the release has its component list | Configuration management lead | Excerpt on [Model Excerpts](Model-Excerpts.md) |
| Scan the release, load the results, and record an exception where the security manager grants one | Product security engineer for the scan, configuration management lead for the record | Scans And Promotion |
| Read the ATC result of the release's commit, where you run ATC | Configuration management lead | ATC Runs on [Change Control](Change-Control.md) |
| Build the media from the tag, in a build that stops while the release may not ship | Build engineers, with the pipeline engineer who sets the build up | [Pipelines](../../Configuration/Pipelines.md) |
| Record the media with a hash of each file, in the release's folder in the definitive media library. The media is the files the release installs from, which the build engineer puts in one folder and names. The task page says what goes in it | Configuration management lead | Media on [Release Delivery](Release-Delivery.md) |
| Install the recorded media on the test suite and verify it, before any copy is made | System verification test team | Media on [Release Delivery](Release-Delivery.md) |
| Build the bundle with the source and its history, where the release is delivered with its source. It goes beside the media folder, not in it | Configuration management lead | Delivery Bundle on [Release Delivery](Release-Delivery.md) |
| Make the zip of the media, write the hash file, make the copies, and check each copy before it ships | Configuration management lead | Media on [Release Delivery](Release-Delivery.md) |
| Move the zip of the media with its hash file, the bundle where there is one, and the release's reports and documents to the network they ship from, with a record on both networks. The release's reports are the reports in `output/reports` with the release's tag in their file names, which are the release contents and the trace reports the configuration management lead produced for that tag | Requester, data transfer agent, and the person who receives the media | Transfer on [Transfers](Transfers.md) |
| Record the documents submitted with the release | Data manager | Deliverables on [Documents](Documents.md) |
| Record the customer's decision to promote the release. The kit refuses it until the baseline is confirmed | Configuration management lead | Scans And Promotion |
| Record which release and updates each site system should run | Configuration management lead | Expected Installs on [Sites](Sites.md) |
| Load the installs the sites report, and list the site systems that differ | Configuration management lead | Site Comparison on [Sites](Sites.md) |

Decisions on [Governance](Governance.md) lists, under Release Readiness, what each check has to read before a release ships.

A kind of release takes the steps its purpose needs. The table gives the usual split, and your plan decides.

| Kind | Steps it takes |
| --- | --- |
| Post, final, maintenance, and partner releases | The whole order above |
| Engineering release | The tag, the load, and the list of changes, then the audit of the commits. Where a Software Version Description goes with the release, the chief engineer reviews it on the audit's evidence. The lead records its media in the baseline library. Then the release is moved to the network it ships from |
| Patch release | The tag, the load, and the list of changes, which goes to the outside testers. The lead records its media in the baseline library |
| Update | The build engineer tags it before its build, and the lead records its media. Then it is moved to the sites, and the site steps follow |

### Work Outside The Kit

A release needs these things as well, and you keep them by other means.

| Need | State in the kit |
| --- | --- |
| The document that describes the release | `cm release svd` writes it from the records, the CMDB's values, and the section files you write. The commercial products with their versions are in the CMDB's records and the text of the section files |
| The list of problems open on the day of delivery | `cm release problems <tag>` records it, and the Software Version Description lists it. The customer's own copy of the list is the description that went |
| The list of organizations that receive each kind of release | You keep the list. A transfer record names the people who asked for, read, and approved a move, and not the organization that received it |
| The team lead's approval of an engineering release or a patch | The kit records two approvals of a release, the promotion decision and the scan exception |
| The marking that says which partner may receive a release | Your release authority keeps it |
| A check of the release as built against its documents | Done by hand |
| A check that each database change has a change behind it | A database change is a Feature whose customer change request number is blank, which the product owner approves. Its script is in the repository, and its pull request is judged like other commits. A change made by hand on a database is outside the kit's record |
| The trace from requirements to code and tests for the release | ATC's reports in the evidence store |
| An update of commercial media alone, which the team leaves untagged | The media commands need a tag, so the media records cover tagged releases alone |
| The notice of commercial products in a release whose support ends soon | `cm service support` covers the shared services the team runs, and not the products inside a release |

### Commands

| Command | Result |
| --- | --- |
| `cm release list` | Lists the tags as releases, with their types |
| `cm release contents <tag>` | Lists the changes a release installs since the release before it |
| `cm release audit <tag>` | Judges the commits a release adds, and exits 1 on a failure |
| `cm release media <tag> <media-folder>` | Records a release's media with a hash of each file |
| `cm release verify <tag> <copy-folder>` | Checks a copy of the media against the record |
| `cm release scans <tag> <scans-file>` | Loads a release's scan results |
| `cm release exception <tag>` | Records an exception to the scan findings |
| `cm release promote <tag>` | Records the promotion decision |
| `cm release sbom <tag> [<sbom-file>]` | Records a release's software bill of materials, from its media build or a file |
| `cm release sbom <tag> --compare <base-tag>`, `--check`, or `--media` | Compares the bill of materials with that of the release `--compare` names, with the CMDB, or with the media |
| `cm release status <tag>` | Shows the release's scans, media, bill of materials, and promotion |
| `cm release design <tag> --database <database> --side designed\|delivered` | Reads one side of a database's design and keeps it for the release |
| `cm release design-check <tag> --database <database>` | Compares the design database with the delivered database |
| `cm release design-audit <tag> --database <database>` | Credits each change of a release's database design to the change that asked for it |

Release Tag and Release Audit have the steps from the tag to the audit. Media on [Release Delivery](Release-Delivery.md) has the steps for the media. Scans And Promotion has the steps for the scans and the decision. [Reports](../../Reference/Reports.md) explains the columns. [Release Files](../../Reference/Release-Files.md) shows the layout of the scans sheet.

### Records

Release owns the records of its audits, of its media and its software bill of materials, and of its database design readings and findings. It also owns the records of the scan results, and of the scan exception and the promotion decision. It owns the evidence files whose names start with `release-audit-`, `design-check-`, or `design-audit-`, and the report files whose names start with `release-contents-`. Record owns the tag and tag commit records, since its loader writes them. [Records](../../Reference/Records.md) lists the fields. [Exchanges](../../Reference/Exchanges.md) says who tags a release and who receives the audit.

The definitive media library, the DML, is the set of folders where the team keeps the controlled copy of each version it delivers and each piece of software it receives. The configuration management lead keeps the DML. Media on [Release Delivery](Release-Delivery.md) puts a release in it, and Receipt on [Transfers](Transfers.md) puts received software in it.

### Tiers

The library has tiers of software configuration management (SCM), and each one has more control than the one below it. CMDB-kit's Library Tier lookup names them.

The Developer Storage Area is a developer's own working area, on the developer's computer and in the feature branches. The developer controls it.

The Software Development Library is the integration branch in version control. The development team controls it, and a change reaches it through a pull request.

The SCM Baseline Library has the work products under configuration control, apart from the people who made them. Only the configuration management analysts write to it, and a copy leaves it on the configuration control board's direction.

The SCM Master Library has the versions the program approved for formal delivery to the customer. Only the configuration management analysts write to it, and a change to it needs an approved change request.

The two lower tiers are in version control. The DML is the two upper tiers, and a document library beside them.

### Releases In The Tiers

A version that leaves the team goes into the DML, so the team can say which version each receiver has and check a copy against the record. The release's kind decides its tier. Release Kinds describes the kinds under Release Kinds.

The releases the customer receives go in the master library. Those are the formal releases, which are the post, final, and maintenance releases. The partner releases built from them and the updates the sites install go there too. An engineering release and a patch release leave the team as informal deliveries, and go in the baseline library. Software another organization sent goes in the baseline library too. The DML takes tagged builds alone.

### Folders

The DML has one folder for each product. `<dml-folder>` is the folder of the DML, and `<product>` is the product's short name, both of which the configuration management lead gives. A release's folder is named for its tag, since the kit names each release by its tag and a rebuild gets a tag of its own. The drawing gives the folders, with one release folder shown in full.

```text
<dml-folder>\<product>\
├── scm-master-library\                the SCM Master Library
│   └── <tag>\                         one formal release
│       ├── build\                     the media, which cm release media records
│       ├── <zip-file>                 the zip of build, as it goes to a receiver
│       ├── SHA256SUMS.txt             the hashes of the files that go out
│       ├── <tag>.bundle               the source and its history, where the source is delivered
│       ├── <tag>-lfs.tar              the large files the bundle leaves out, where there are any
│       ├── sbom\                      the software bill of materials the media build wrote
│       ├── docs\                      the documents the release delivers, as they shipped
│       ├── components\                a folder for each component build, named for its version
│       ├── certifications\            the scans, the exceptions, and the accreditation papers
│       ├── reports\                   the release's reports and the audit's evidence files
│       └── release-notes.md
├── scm-baseline-library\              the SCM Baseline Library
│   ├── releases\
│   │   └── <tag>\                     an engineering or patch release, laid out as above
│   └── received\
│       └── <reference>\               one library receipt, named for its reference
├── docs\                              the document library
│   ├── <category>\                    such as specifications, design, configuration, or operations
│   │   ├── current\                   the approved revision of each document
│   │   └── archive\                   the revisions a later revision superseded
│   └── drafts\                        working drafts and the PDFs for review
└── intake\                            the files that wait for their checks
```

The media is the folder `build`, and the kit records its files. A copy goes to a receiver as one zip of that folder, on a CD or by an electronic transfer, with the hash file, the bundle, and the `reports` and `docs` folders beside it. The record keeps the folder and not the zip, since the bill of materials lists the files inside the media and `cm release sbom <tag> --media` compares them with the record.

The bundle and the zip go beside `build`, not in it. The media record lists the media's files alone, so a file added to `build` after the record reads `not listed` when a copy is checked.

### Document Library

A controlled document's drafts go in `drafts`. The board approves a revision, and its file goes in the `current` folder of its category, where the records owner registers it. See Document Revision on [Documents](Documents.md). A release copies the revisions it delivers into its own `docs` folder.

Each revision of a document moves the revision before it from `current` to `archive`. A revision stays in `archive` until the team moves it to long-term storage. The register keeps each file's path, so after a move the records owner writes the file's path in the revisions sheet and loads it again. See Document Revision on [Documents](Documents.md). The kit checks that the file is the one registered, takes the path, and names the revision on the report's `Moved` line.

### Records Of The DML

CMDB-kit keeps the records that say what each folder has. A Version record's `dmlPath` names the folder of a release. A Library Item record names an artifact accepted into the library, with its place and its checksum. It keeps the result of each intake check, and the person who accepted the item. Its distribution status reads `Held` until the item passes its last check, then `Releasable`, then `Distributed` once a copy has gone, or `Withdrawn`. An Information record's `dmlPath` names the place of a document revision.

A Baseline record names the versions and the documents that make up a baseline, and those files are already in the DML. So the DML keeps a baseline's files in the folders of its releases and documents, and the record names them there. A product baseline's evidence goes in its release's `reports` folder, and the reports of the reviews and audits that approve a baseline go in the document library under `configuration`.

A retired release keeps its folder. Its Version record gets the day it was withdrawn, and its Library Items read `Withdrawn`, so the kits' records of it can still be checked.

## Release Tag

Mark the commit a release is built from with a tag, so the kit can read the release. A tag is a name fixed to one commit, such as `Release-1.0.0-FR-B2`. It says this exact code is that release. The tag stays on its commit while work goes on in the branch, so a developer, a build engineer, or the configuration management lead can check out the release's code by its name. The build engineer tags each release before its build, of the kinds Release Kinds lists under Release Kinds, and the configuration management team may tag as well. The configuration management lead then loads the tag and audits the release, and Release explains how the kit reads a tag.

The easiest way to tag is on the server's web page for the repository, in the browser alone. The steps give that way first, then the same tag made from a clone.

This section needs the following.

- `Create tag` on the repository, which [Server Requirements](../../Reference/Server-Requirements.md) lists under Tags. Your account has it through the build engineers' group or the configuration management group. The server refuses a tag from another account, with `TF401027: You need the Git 'CreateTag' permission to perform this action`.
- The release the tag is for: its version and its kind, such as the fourth engineering build of 1.0.0. The configuration management lead says which when the release is due.
- For the steps from a clone, a clone of the repository and Git on your computer, your own name and email address in the clone's Git settings, and a credential for the push. See Token For Git on [Server Connection](../../Troubleshooting/Server-Connection.md). `git config user.name` and `git config user.email` show the name and address. The tag records them as its tagger.

### Tags Already There

On the server, open the project, then Repos, then Tags, and choose the repository at the top of the page. The page lists the repository's tags. Each row shows the commit the tag is on, and who made the tag and when. Type the start of the release's name in the Search tag name box, such as `Release-1.0.0`, and press Enter. The list then shows that release's tags, and the highest build number among them is the last one made.

The configuration management lead can list them in the workspace instead, with `cm release list`, which shows each tag's type and the release before it.

### Name

Name the tag in one of your team's forms. The forms are in Tag Forms under Release Kinds, and the configuration management lead writes them in the settings file. Write the name as one run of characters joined by hyphens and dots, such as `Release-1.0.0-ER-B4`. The server refuses a name with a space, a tilde, or a colon.

| The release | The tag before it | The new tag |
| --- | --- | --- |
| The next engineering build of a version | `Release-1.0.0-ER-B3` | `Release-1.0.0-ER-B4` |
| The first final release of the version | the engineering builds of 1.0.0 | `Release-1.0.0-FR-B1` |
| A rebuild of a final release | `Release-1.0.0-FR-B1` | `Release-1.0.0-FR-B2` |
| A maintenance release after the final release | `Release-1.0.0-FR-B2` | `Release-1.0.1-FR-B1` |
| The first build of the next version | `Release-1.0.0-FR-B2` | `Release-1.1.0-ER-B1` |

Where the project has several repositories, put the product in the name, as in `Release-Route-Planner-2.4.0-ER-B1`. The tag load refuses a name that two repositories have, so a name with the product is a name of its own. The form `Release-.*-ER-B[0-9]+` fits such a name.

A build number starts at 1 for each version and goes up by one with each tag of that version and kind. Give each tag a name of its own. For a tag made by mistake, make the next one. See Tag Rules.

### Commit

Most releases are built from the newest commit of the integration branch, the branch pull requests complete into. To tag that commit, you name the branch, and the server tags its newest commit. Go on to make the tag on the server.

To tag a commit other than the newest, find it on the server. Open Repos, then Commits, and choose the integration branch in the branch list at the top. The page lists the branch's commits, newest first, each with its message, its author, and its id, a short run of letters and numbers. A commit a pull request brought has the pull request's title in its message. The configuration management lead names the commit when it is not the newest.

A final release on the release branch, and a maintenance release, are tagged on the release branch. See Final Release On The Release Branch and Maintenance Release.

### Tag Made On The Server

On the Tags page, select New tag, at the top right beside the search box. The server opens a form with the title Create a tag. Fill in the form.

| Box | What to enter |
| --- | --- |
| Name | The tag's name, such as `Release-1.0.0-ER-B4` |
| Based on | The integration branch, or the release branch for a final or maintenance release. The box opens on the repository's default branch, which its list marks Default. Select the box to choose another branch |
| Description | The release in words, such as `Engineering build 4 of 1.0.0`. The box has to be filled |

Create stays greyed out until Name and Description are both filled and the server accepts the name. Under the Name box the form shows `A tag name cannot contain '~'.`, or the same for a colon, and `The specified tag name already exists` for a name the repository has. For a name with a space, Create stays greyed out. Take the space out of the name.

Select Create. The form closes, and the tag joins the list on the Tags page, with your name as its tagger. Where the list is long, search for the name to see its row.

To tag a commit other than the newest from the same form, select the Based on box, then the Commits tab of the list that opens. The tab lists commits once you type in its box. Type the commit's id, or its first eight characters, in the Search commits box, and the commit shows under the tab. Select it, and Based on shows the commit's id.

![The Create a tag form with the Based on list open on its Commits tab, and a commit found by its id in the Search commits box](../../../src/setup/examples/screenshots/create-a-tag-from-the-commits-tab.png)

To tag such a commit from the commit list, open Repos, then Commits, and choose the branch at the top of the page. Move the pointer onto the commit's row, select the More options button that shows at the end of the row, and choose `Create tag...`. The same form opens, with the commit's id in Based on. Its Name box has `tag-from-` and the commit's id in it. Type the tag's name in place of that text, fill in Description the same way, and select Create. The server then opens the repository's Files page at the tag, with the tag's name at the top.

The form makes an annotated tag, which records your account as its tagger and its description as its message.

Go on to tell the lead.

### Tag Made From A Clone

From here to the push of the tag, the commands make the same tag from a clone. Skip them where you made the tag on the server.

Fetch from the server, so your clone has the commit. The first line turns the token in `<token-variable>` into the header Git sends. See Token For Git on [Server Connection](../../Troubleshooting/Server-Connection.md). Where Git signs in with your Windows account, leave out the first line and the `-c` option.

PowerShell:

```powershell
$pair = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":$env:<token-variable>"))
git -c http.extraHeader="Authorization: Basic $pair" fetch origin
```

Git Bash:

```bash
pair=$(printf ':%s' "$<token-variable>" | base64 -w0)
git -c http.extraHeader="Authorization: Basic $pair" fetch origin
```

Git shows each branch it brought up to date. For a clone that had them already, the next prompt appears when the command ends.

Make the tag on the commit. `<tag>` is the tag's name, and `<sha>` is the commit's id, which you chose under Commit. For the newest commit of the integration branch, use `origin/<integration-branch>` as the id. The `-a` option makes an annotated tag, which records who made it and when, as the server's form does. The `-m` option gives the tag its message, and this command uses the tag's name as the message.

PowerShell:

```powershell
git tag -a <tag> <sha> -m <tag>
```

Git Bash:

```bash
git tag -a <tag> <sha> -m <tag>
```

The next prompt appears when the command ends.

Push the tag, with the same header as the fetch.

PowerShell:

```powershell
git -c http.extraHeader="Authorization: Basic $pair" push origin <tag>
```

Git Bash:

```bash
git -c http.extraHeader="Authorization: Basic $pair" push origin <tag>
```

Git shows `* [new tag]` with the tag's name. In a repository that keeps large files with Git Large File Storage, Git first shows `Locking support detected on remote "origin"` and a `git config` line that offers to turn the locking on. Those lines are notes, and the push goes on after them.

### Notice To The Lead

Tell the configuration management lead the tag is on the server, with its name.

### Final Release On The Release Branch

Where the settings file's `code` section has a `release_branch` line, the final release is tagged on that branch. The configuration management lead promotes the integration branch into it first: a pull request from the integration branch into the release branch, completed with Merge (no fast forward), so the integration branch's commits reach the release branch as themselves. Each change of the release came by its own pull request into the integration branch, and the audit reads its link there, so the promotion's links leave the changes out. Tag the promotion's merge commit, with the commands from a clone.

### Maintenance Release

A maintenance release fixes a problem found after a final release, and is tagged on the release branch the settings file's `code` section names on its `release_branch` line, such as `main`. Its tag has the final form with one added to the third part of the version, such as `Release-1.0.1-FR-B1` after `Release-1.0.0-FR-B2`. The fix comes to the release branch as a hotfix: a branch made from the release branch, and a pull request into it that links the fix's approved change. Make the Feature and the branch, with the release branch in place of the integration branch where it makes the branch. See Feature Branch on [Pipelines](../../Configuration/Pipelines.md). Complete the hotfix with a squash merge. Tag the release branch's head after the hotfix pull request is completed, with the commands from a clone and that branch's commit.

Merge the release branch back into the integration branch by a pull request that links the same change, completed with Merge (no fast forward), so the integration branch has the fix too. On a release branch that the server sets zero branch policies on, the merge back's review is the hotfix's review. Where the settings file's branching scheme protects the release branch, the hotfix's own pull request needs an approval and a linked work item as well. See Branching Scheme on [Repositories](../../Configuration/Repositories.md). Until that pull request is completed, the release audit reads the hotfix's commit `not merged back`, a finding. The unit test audit lists the merge back with its review, as it lists any pull request into the integration branch.

### Tag Rules

| Rule | Reason |
| --- | --- |
| Tag a commit that is on the integration branch, or a maintenance release on the release branch | The audit judges the commits the code load read, which are on those branches. A commit on another branch reads `off branch` and is left out of the audit's result |
| Leave a tag on its commit | A release that changes after its audit is another release. The tag load names a moved tag, and the release is audited again. For a rebuild, make a tag with the next build number |
| Leave a tag in place when the gate stops the commit's build | The tag marks the commit whether its build passed or not. The commit the gate flagged is a finding of the lead's audit, and Gate on [Change Control](Change-Control.md) says who fixes it. A fix outside the code, such as an approval of the change, keeps the same tag, since the tag marks the commit. A build of a commit after it is another release, with the next build number |
| Leave a mistyped tag in place | `Force push`, the permission that deletes a tag, is unset for every group. See Tags on [Server Requirements](../../Reference/Server-Requirements.md). Make a tag with the right name and the next build number, and tell the configuration management lead which tag was mistyped |
| Name the tag in one of your forms | Where the settings file states forms, `cm release list` exits 1 for a tag outside them, and `cm record resume` lists each such tag as a finding of Release Tag |
| Tag releases alone, and leave sprints and program increments to the iteration paths | A tag marks the commit a release is built from. Sprints and program increments are iteration paths on the server. A tag named for one is outside your forms, and the walk lists it |
| Make an annotated tag | A tag made with `git tag <tag>` alone is a lightweight tag, which records its commit alone. The kit then shows the account that pushed the tag and the time of the commit it marks |
| Leave the tags made before the kit in place | The lead begins the audits with the first release due after the kit. Their commits were made before the rule, and read `before control` once the control day is recorded |

### Result

The repository's Tags page on the server lists the tag. In your clone, `git ls-remote --tags origin` lists it too, with the same header as the fetch. After the lead loads the tags, `cm release list` shows the tag as a row.

| Column | What it shows |
| --- | --- |
| `Tagged by` | Your name: the account you signed in with, for a tag made on the server, or the name from your Git settings, for one made from a clone |
| `Type` | The release type your tag's name fits. The column is blank until the lead writes the forms in the settings file |
| `Tagged at` | The time your computer gave the tag, in UTC with `Z`, where the settings file's `code.clone` line names a clone that has the tag. For any other tag it is the time as the server gives it, followed by `local`. For a tag pushed from a clone that is your local time. For a tag made with the server's form it is the time in UTC, since the server writes the tag's time in UTC |

A lightweight tag records its commit alone, so `Tagged at` shows its commit's time in UTC with `Z`. A time followed by `local` does not order with the others, so read the order of the rows from the `Commits` column.

## Release Audit

Load a release's tag, list what the release installs, and audit it before it ships. The configuration management lead does this after the build engineers tag a release. See Release Tag. Where the audit fails, go on to Baseline Audit, which settles the findings. Release Kinds explains how the kit reads a tag, and [Reports](../../Reference/Reports.md) explains the columns.

This section needs the following.

- A personal access token with the scopes Work Items (Read) and Code (Read), in the `CM_TOKEN` environment variable, or in the variable the settings file's `token_variable` line names. Work Item Load on [Records](Records.md) shows how to set the variable.
- The release's tag on the server. The build engineers make it, in Git or on the repository's Tags page.
- The build engineers' tag forms, to state in the settings file. The forms are their naming convention, and the tags the repository has show them. Release Kinds gives a working set under Tag Forms, and under Release Type the patterns for them, in the order the kit needs.
- The control day recorded before you audit the first release. See Control Change on [Governance](Governance.md). The first release you audit reaches the commits made before the rule that the tags before it leave out. The audit flags each of them until the day is recorded. Each release after it adds commits made under the rule alone, so its audit judges each of them by its change alone. The branch check and the gate judge the whole branch, so they need the day in any case.

### Release Types

Add the `release.types` section to `settings.toml`, where you name releases by a form. The section is optional. The `Type` column fills once the section names the forms. A line names a release type and gives a pattern for the tag names of that type. Replace the example lines with your own. The kit takes the first line a tag fits, so put the maintenance form before the formal one.

```toml
[release.types]
"Engineering" = "Release-.*-ER-B[0-9]+"
"Maintenance" = "Release-[0-9]+[.][0-9]+[.][1-9][0-9]*-FR-B[0-9]+"
"Formal" = "Release-.*-FR-B[0-9]+"
```

In a pattern, `.*` stands for any text, `[0-9]+` stands for a number, and `[.]` stands for a full stop. Where the repository has tags made before the team chose its forms, add a line that fits them, such as `"Earlier" = "Release-1[.].*"`, so `cm release list` reads them as releases of that type and exits 0.

### Loads

Load the work items, then the commits and pull requests, then the files each commit altered, so the audit judges the server as it stands.

PowerShell:

```powershell
cm record load work-items
```

Git Bash:

```bash
cm record load work-items
```

PowerShell:

```powershell
cm record load code
```

Git Bash:

```bash
cm record load code
```

PowerShell:

```powershell
cm record load files
```

Git Bash:

```bash
cm record load files
```

The kit shows a load report after each.

The files load reads the default repository. For a release of another repository, run it again with that repository's name. `<repository>` is the name of the repository's table in the settings file.

PowerShell:

```powershell
cm record load files --repository <repository>
```

Git Bash:

```bash
cm record load files --repository <repository>
```

The kit shows the load report, with the count of commits it read.

Load the tags.

PowerShell:

```powershell
cm record load tags
```

Git Bash:

```bash
cm record load tags
```

The kit shows the load report. Its `Read` line counts the tags on the server, and its `New` line counts the tags and the commits it wrote. Where the settings file has a `code.repositories` section, the load reads each repository's tags, and the `Read` line counts each repository's apart. See Tag Load Report on [Reports](../../Reference/Reports.md). The `Moved tags` and `Absent from the server` lines read `none`. The load also keeps, for each work item a completed pull request links, the earliest release whose tag reaches a commit those pull requests brought, which the problem reports read as its fixed in release.

### Releases

List the releases.

PowerShell:

```powershell
cm release list
```

Git Bash:

```bash
cm release list
```

The kit shows one row for a tag, with its type in the `Type` column and the release before it in the `Previous` column. A blank type means the tag is outside your forms. The command exits 1 for a tag outside the forms your settings file states.

The list has the tags made before the kit too. Begin the audits with the first release due after the kit. The commits of a tag made before the kit were made before the rule, and read `before control` once the control day is recorded. For a tag on another branch, the audit reads the commits of that branch `off branch`.

### Contents

List what the release installs. `<tag>` is the release's tag, as the `Tag` column shows it.

PowerShell:

```powershell
cm release contents <tag>
```

Git Bash:

```bash
cm release contents <tag>
```

The first line names the release and the release before it, which it is compared with. The table has one row for a change the release installs. The last line gives the path of the CSV file the kit wrote. A table that reads `(no rows)` means the release's commits came in some other way than a pull request linked to a change, such as a push to the branch, and the audit under Release Audit says which status each commit has.

To list the files each change altered in the release, add `--files`. The baseline audit reads this list too. See Baseline Audit.

PowerShell:

```powershell
cm release contents <tag> --files
```

Git Bash:

```bash
cm release contents <tag> --files
```

The table has one row for a change and a file, with the kind of the file's latest change and the commit that made it. A line `Files not read for commit` names a commit the files load has not read. Run the files load, then this command again.

### Audit

Audit the release.

PowerShell:

```powershell
cm release audit <tag>
```

Git Bash:

```bash
cm release audit <tag>
```

The table has one row for a commit the release adds, with its status in the last column. Under it, the `Result` line reads `pass` or `fail` with the counts, and the `Evidence` line gives the path of the evidence file. Where the settings file names more than one repository, the first line names the repository the tag is in. See Release Audit on [Reports](../../Reference/Reports.md).

To compare with a release other than the one the kit chose, add `--since` with that release's tag to `cm release contents` or `cm release audit`.

PowerShell:

```powershell
cm release audit <tag> --since <base-tag>
```

Git Bash:

```bash
cm release audit <tag> --since <base-tag>
```

To compare the release with the changes planned for its increment, add `--iteration` with the increment's iteration path, `<iteration-path>`. See [Placeholders](../../Reference/Placeholders.md). The requirements developer gives you the path, which is the iteration the increment's Features are planned in on the server. A team that plans its increments outside the iterations leaves `--iteration` out, and the audit then judges the commits alone. Keep the quotes, since a path has a backslash and often a space.

PowerShell:

```powershell
cm release audit <tag> --iteration '<iteration-path>'
```

Git Bash:

```bash
cm release audit <tag> --iteration '<iteration-path>'
```

The increment's planned changes are the changes whose iteration path is the one given, or one below it. A Feature, and a Bug whose Parent field is blank, each count by their own path. A Feature made by hand on the server, outside `cm intake create`, counts like one `cm intake create` made. See Change Request Export on [Change Requests](Change-Requests.md). The audit names a delivered change `delivered, not planned` in two cases.

| Case | Cause |
| --- | --- |
| A Feature `cm intake create` made, still in the project's own iteration | The command gives the Feature the project's iteration. The person who plans the increment moves it into the increment's iteration on the server |
| A Feature or a Bug in another iteration, or in the project's top iteration | The plan has the changes of the iteration you gave. The person who plans the increment gives the change the increment's iteration on the server |

A `Plan:` line names a planned change that the releases up to this one have yet to deliver, or a change this release delivers for the first time that the increment did not plan. A `Plan:` line leaves the result as the commits make it, and makes the command exit 1. `cm governance findings` does not list the `Plan:` lines, so give them to the chief engineer with the findings. See Baseline Audit. `cm status planned --iteration '<iteration-path>'` lists the planned changes of the whole iteration, in each area. Where the project has several repositories, see Plan Of One Repository.

A release whose commits each pass reads `Result: pass`, and `cm release audit` exits 0. A release with a finding reads `fail`, also after the chief engineer accepts the finding with `cm governance accept`. Whether such a release may ship is what `cm governance findings` says. See Baseline Audit. A commit accepted on the branch with `cm governance settle` reads `accepted`, and the audit passes it. The command exits 1 when a commit has one of the statuses in this table, and with `--iteration` when a `Plan:` line is present.

| Status | Cause | Fix |
| --- | --- | --- |
| `unauthorized` | The commit reached the integration branch by a direct push, outside a completed pull request | Have the chief engineer accept the commit on the branch. See Acceptance on [Governance](Governance.md). That clears the branch check and the gate too. The audit of the next release covers only what that release adds, so it does not list this commit again. To accept it as a finding of this release alone, see Baseline Audit. For a commit of another repository, [Settings File](../../Reference/Settings-File.md) says under Code Repositories Section how the chief engineer accepts it |
| `unlinked` | The commit's pull request has zero links to a work item under a change. A change is a work item of a type the `change_types` line names, a Feature where the settings file leaves that line out, or a Bug whose Parent field is blank | Have the developer link the pull request to work under a change, then run the loads and audit again. See Branch And Pull Request on [Development](Development.md). Where the project keeps its changes as work items of another type, name the type in the `change_types` line. See Work Tracking Section on [Settings File](../../Reference/Settings-File.md). |
| `unapproved` | The commit's change has yet to reach the approved state, or its approval ended when the change moved to one of the `withdrawn_states` | Ask the product owner to approve the change, run the work item load, and audit again |
| `not merged back` | A commit a hotfix brought to the release branch, whose change has yet to be linked by a completed pull request into the integration branch | Merge the release branch back into the integration branch by a pull request that links the change, then load the code and audit again. Release Tag. |
| `bypassed` | The commit's pull request was completed with the branch policies bypassed, and the change it links has yet to be approved, or it links zero changes | For a row that names the pull request alone, have the developer link it to a change first. Have the product owner approve the change and audit again, or have the chief engineer accept the finding |

Release Kinds says under Off Branch Commits which commits the audit judges, and how it counts a commit that reads `off branch`. Release Kinds says under Behavior which records of the tag's branch the audit reads. For another repository, one the settings file names under `code.repositories`, [Settings File](../../Reference/Settings-File.md) says under Code Repositories Section when its branch has these records and how the chief engineer accepts a commit of it that the audit flags.

The first release of a repository is compared with the start of the repository, so its audit includes the commit that started it. In the default repository that commit reads `unauthorized` until the control day is recorded, and `before control` after, as the Prerequisites say. In another repository the chief engineer accepts it. See Baseline Audit.

The folder `output/evidence` has a file named `release-audit-`, then the tag, the time, and the run's number. The folder `output/reports` has the contents file, named `release-contents-`, then the tag and the time. With `--files`, the file is named `release-contents-files-`, then the tag and the time.

### Plan Of One Repository

Where the project has several repositories, give each one its area in the settings file. Add an `area` line to the repository's table, with the area path of its work as a work item's Area field shows it. With the split layout, the line goes under `repository` in the repository's `cm-repository.toml`, and takes effect once a pull request brings the file to its integration branch. See Code Repositories Section on [Settings File](../../Reference/Settings-File.md).

```toml
[code.repositories."<repository>"]
integration_branch = "<integration-branch>"
area = '<area-path>'
```

The audit then names a planned change `planned, not delivered` only where its area path is that area or one under it. A Feature planned for another repository's release is in another area, so this audit leaves it out. A change the release delivers counts as planned where the iteration plans it, whatever its area. So the audit counts a setup Feature in the project's own area that the release delivers as planned, and leaves it off the `Plan:` lines. A line `Plan scope:` names the iteration and the area.

```text
Plan scope: iteration <iteration-path>; planned, not delivered for area <area-path> alone
```

The plan is the whole iteration's until the repository's table has an `area` line, and the line says so. A Feature planned for another repository's release then reads `planned, not delivered` in this audit.

```text
Plan scope: the whole iteration <iteration-path>; <repository> has no area line
```

## Baseline Audit

Audit a release from its tag, give each finding an owner, record the chief engineer's decisions, and see whether the release may ship. The configuration management lead does this on each release tag before delivery. To audit a candidate build before it goes to test, have the build engineer tag the candidate first. Decisions on [Governance](Governance.md) explains the audit, and Decisions on [Governance](Governance.md) describes the commands for findings.

This section needs the following.

- The work items, the code, and the tags loaded since the release was tagged. Release Audit shows the loads, which need a token. The commands on this page read the store alone.
- The release's tag.

### Audit

Audit the release. `<tag>` is the release's tag. Each audit writes another audit record and evidence file. Where you audited this tag on Release Audit and it failed, start at the list of the findings.

PowerShell:

```powershell
cm release audit <tag>
```

Git Bash:

```bash
cm release audit <tag>
```

The kit shows one row for a commit the release adds, then a `Result` line. A result of `pass` means each commit passes. Where you audited or checked the release's database design, list the findings anyway, since a design finding is not in this result.

Where the release delivers an increment, also compare it with the increment's plan and list its files, with `cm release audit <tag> --iteration '<iteration-path>'` and `cm release contents <tag> --files`. See Release Audit. The requirements developer gives you the iteration path. Give the `Plan:` lines and the files list to the chief engineer, since the list of findings does not include them. A team that plans its increments outside the iterations leaves the comparison out, and tells the chief engineer so.

### Findings

List the findings.

PowerShell:

```powershell
cm governance findings <tag>
```

Git Bash:

```bash
cm governance findings <tag>
```

The kit shows one row for a commit the audit flags, with `open` in the `Disposition` column. Where you audited or checked the release's database design, it shows a row for each difference found too, with the difference's id in the `Commit` column. The last line reads `The release may not ship`, with the count of findings that are open or overdue.

### Owners And Due Days

Give each finding an owner and a due date. The chief engineer names both, in the form [Roles](../../Introduction/Roles.md) gives under Decision Form, and the table gives the usual owner for each kind of finding. The due date is the day by which the owner has the cause fixed or has brought the finding to the chief engineer for acceptance. The chief engineer sets it by the size of the fix, before the day the release is to ship. `<commit>` is the value in the row's `Commit` column, which is a commit or a design finding's id. `<owner>` is the owner's name, and `<day>` is the due date, written as year, month, and day with hyphens.

Record the owner before the cause is fixed and before the commit is accepted on the branch. A finding with an owner on record stays on the list as `resolved` once its cause is fixed. One with neither an owner nor an acceptance leaves the list, and the record then does not show it was a finding. A finding the chief engineer accepts as it is, under Baseline Audit, keeps the acceptance in place of an owner.

| Finding | Owner |
| --- | --- |
| A commit that a pull request brought | The developer who opened the pull request |
| A commit pushed straight to the branch, outside a pull request | The person who pushed it, whom the server's Pushes page names. See Branch List on [Change Control](Change-Control.md). Where the Pushes page is not open to you, the commit's author, from the `Author` column of the branch list |
| A design finding | The member of the DBA group who applies the release's scripts. See Release Scripts on [Database Designs](Database-Designs.md). |

PowerShell:

```powershell
cm governance assign <tag> <commit> --owner <owner> --due <day>
```

Git Bash:

```bash
cm governance assign <tag> <commit> --owner <owner> --due <day>
```

The kit shows `Finding` with the commit and the tag. Then it gives the owner and the due date.

### Settlement

The owner settles the finding. The table gives what the owner does for each kind of finding and what you run afterwards. The next list then reads the finding `resolved`.

| Finding | What the owner does | What you run |
| --- | --- | --- |
| A commit with a status the table under Release Audit gives a fix for | Fixes the cause on the server, as that table says | The loads |
| An `unauthorized` commit the chief engineer accepts on the branch | Brings you the decision | `cm governance settle` after the owner is recorded. See Acceptance on [Governance](Governance.md). |
| An `unauthorized` commit made before the rule | The commit stays as it is, since it was made before the rule | `cm governance control`, then the loads. See Control Change on [Governance](Governance.md). The next list leaves the commit off |
| A design finding whose id has `/audit/` | The fix Design Audit on [Database Designs](Database-Designs.md) gives under Check | The reading of the delivered database, then the audit |
| A design finding whose id has `/check/` | The fix Design Comparison on [Database Designs](Database-Designs.md) gives under Check | The reading of the side that changed, then the comparison |

A commit made before the rule is a finding only of the release that adds it, which is the first release you audit. For each release after it, the control day changes the branch check and the gate, and leaves this list as it is.

### Acceptance

Where the chief engineer decides a finding is acceptable as it is, record the acceptance. `<name>` is the chief engineer's name, and `<reason>` is the reason in a few words, in quotation marks. Put quotation marks round a name that has a space in it. The chief engineer gives both in the form [Roles](../../Introduction/Roles.md) gives under Decision Form.

PowerShell:

```powershell
cm governance accept <tag> <commit> --by <name> --reason <reason>
```

Git Bash:

```bash
cm governance accept <tag> <commit> --by <name> --reason <reason>
```

The kit shows `Finding`, the commit, the tag, and `accepted by` with the name.

### Findings After Settlement

List the findings again.

PowerShell:

```powershell
cm governance findings <tag>
```

Git Bash:

```bash
cm governance findings <tag>
```

A fixed finding reads `resolved`, and an accepted one reads `accepted` with the name and the reason. The last line reads `The release may ship` once each finding is settled.

Where you audited the release with `--since`, add the same `--since` to the findings, assign, and accept commands. Each of them works the audit out again, and compares with the release `--since` names, or with the one the kit chooses when the option is left out.

### Baseline Confirmation

Confirm the baseline, once the last line reads `The release may ship`. The configuration management lead confirms it. The confirmation keeps your name and your reason with the time. It also keeps the commit the tag names, so a tag moved later withdraws it. `<name>` is your name, and `<reason>` is the reason in a few words, in quotation marks, such as `"Findings settled for delivery"`. Put quotation marks round a name that has a space in it.

PowerShell:

```powershell
cm release confirm <tag> --by <name> --reason <reason>
```

Git Bash:

```bash
cm release confirm <tag> --by <name> --reason <reason>
```

The kit shows `Baseline of`, the tag, `confirmed, by`, the name, and the commit. While a finding is open or overdue, it shows that the release may not ship with the count and the findings, leaves the store as it was, and exits 1. Where the tag is moved later, the confirmation reads withdrawn, and you confirm the release again. A release whose audit passes reads `The release may ship` at once, and still needs the confirmation, since the media build's release check and the promotion stop until it is given. Then declare the problems the release ships with. See Known Problems.

### Audit Inputs

The baseline audit compares the changes authorized for the release with the changes the release installs. These commands give it what it reads, and the chief engineer receives their findings.

| Command | What it gives the audit |
| --- | --- |
| `cm release audit <tag>` | Each commit the release adds, and whether an approved change is behind it |
| `cm release audit <tag> --iteration '<iteration-path>'` | The planned changes the release does not deliver, and the changes it delivers that were not planned |
| `cm release contents <tag> --files` | The files each change altered in the release |
| `cm governance findings <tag>` | Each finding with its owner and disposition, and whether the release may ship |

### Dispositions

`cm governance findings` exits 0 when the release may ship and 1 while a finding is open or overdue. Put it before the delivery step of a release, in a script that runs in your workspace folder. A build has a store of its own, and the owners and the acceptances of findings are in your workspace's store, so run the command in your folder.

| Disposition | Meaning |
| --- | --- |
| `open` | The audit flags the commit, or the last design audit or comparison found the difference, and it waits for a person's acceptance |
| `overdue` | The same, and its due date is before the day of the audit's `As of` time. The day is that of the earliest of the tag, work items, and code loads, so run all three to bring it up to today |
| `accepted` | A named person accepted the finding, with a reason |
| `resolved` | The audit does not flag the commit, or the last design audit or comparison does not find the difference, and the finding has an owner or an acceptance on record |

### First Release Of A Repository

The first release of a repository reaches the commit that started the repository, which came before any pull request. In the default repository that commit reads `before control` once the control day is recorded. See Control Change on [Governance](Governance.md). In another repository, one the settings file names under `code.repositories`, the chief engineer accepts it with `cm governance accept`, and accepts the repository's other flagged commits the same way, each as a finding of the release that adds it. [Settings File](../../Reference/Settings-File.md) says under Code Repositories Section how the kit judges another repository's commits.

### Readiness

The findings are about the commits of the release and the approvals behind them, and the kit shows `The release may ship` on those alone. A release is ready when several commands agree, and Decisions on [Governance](Governance.md) lists them under Release Readiness, each with the reading that means ready. The `Plan:` lines of the audit with `--iteration` are among them, and the chief engineer reads those in the audit's output or its evidence file.

Where you run ATC, the audit of a release also has the release's trace reports, which say whether each requirement has code and a passing test and how each change traces to its tests. Produce them. See [Trace Reports](Trace-Reports.md). Each writes its tables as CSV files under `output/reports`, with the tag in each file's name. Decisions on [Governance](Governance.md) lists each report with the question it answers, under Trace Reports In An Audit.

### Approvals List

To see who approved and accepted what across the record, list the approvals.

PowerShell:

```powershell
cm governance approvals
```

Git Bash:

```bash
cm governance approvals
```

The kit shows a row for each approved change, each acceptance, and each confirmed baseline, with the person and the time.

### Withdrawn Acceptance

To undo an acceptance recorded by mistake, withdraw it.

PowerShell:

```powershell
cm governance accept <tag> <commit> --withdraw
```

Git Bash:

```bash
cm governance accept <tag> <commit> --withdraw
```

### Closed Release

Close a release whose audit is decided, so the gate judges only the commits after it. The configuration management lead does this on the chief engineer's decision, once each finding of the release's audit is accepted or resolved. A closed release is the team's internal baseline of its development line, tied to the commit its tag marks. It neither sets nor changes a customer baseline, which changes only through the customer's change process. Decisions on [Governance](Governance.md) explains how the two relate.

This section needs the following.

- The release audited, and each of its findings accepted or resolved, so its findings list reads `The release may ship`.
- The chief engineer's decision to close it, in writing, in the form [Roles](../../Introduction/Roles.md) gives under Decision Form. Where findings were accepted at the audit, the classification of the acceptance the close makes of them.
- The release's tag annotated. See Release Tag.
- Each build agent with the kit that reads a closed release. A build whose kit lacks closed releases still stops on the flagged commits beneath one. Put the kit's wheel in the agent's wheel folder before the decisions file that closes a release reaches the integration branch. See [Upgrades](../../Maintenance/Upgrades.md).

### Findings Before A Close

`<tag>` is the release's tag.

PowerShell:

```powershell
cm governance findings <tag>
```

Git Bash:

```bash
cm governance findings <tag>
```

The verdict line under the findings reads `The release may ship`. A table of the corrective actions still open can follow it.

### Close

`<name>` is the chief engineer's name, and `<reason>` the reason in a few words. Add `--classification <class>` where findings were accepted at the audit. The kit records the close on the integration branch of the repository the tag is in, so the command reads the repository from the tag. Where you give one, it has to name the tag's repository.

PowerShell:

```powershell
cm governance close <tag> --by <name> --reason <reason>
```

Git Bash:

```bash
cm governance close <tag> --by <name> --reason <reason>
```

The kit shows `Release`, the tag, the branch, `is closed at commit`, and the first eight characters of the commit its tag marks. Where findings were accepted at the audit, a line names the acceptance the close made of them.

### Code Load After A Close

The code load keeps the commits the closed release's commit reaches, from the server's history.

PowerShell:

```powershell
cm record load code
```

Git Bash:

```bash
cm record load code
```

### Decisions File After A Close

Bring the decisions file to the integration branch. See Decisions File on [Governance](Governance.md). The file gives the close under `closed_releases`. For another repository, write the file with `cm governance decisions --repository <repository>`, and bring it to that repository's integration branch.

### Withdrawn Close

Withdraw a close recorded by mistake. The kit finds the close by the tag's repository.

PowerShell:

```powershell
cm governance close <tag> --withdraw --by <name>
```

Git Bash:

```bash
cm governance close <tag> --withdraw --by <name>
```

The record stays, marked withdrawn, and after the next code load the commits read their own status again. Bring the withdrawal to the builds the same way.

### Result

List the branch.

PowerShell:

```powershell
cm change list
```

Git Bash:

```bash
cm change list
```

A commit the release's commit reaches reads `closed` where its own status does not pass, and `closed` passes. A commit after the release is judged by the rule, the same as any commit. `cm governance control` shows the line `Closed release:` with the tag and its commit.

In each build, the gate checks that the closed release's commit is still on the integration branch and that its tag still marks that commit on the server. Where either fails, the gate stops the build and its log names the release. Each tag load names a closed release whose tag moved, on its line `Closed releases whose tag moved:`, and exits 1.

Each release audit judges the commits since the release before it, so each release audit reads the same after a release is closed.

## Known Problems

Record, once, the problems open on the release's day, which the release's Software Version Description lists as its possible problems and known errors. The configuration management lead does this after confirming the baseline, before the release ships. Later, the same command lists what the customer was told beside each problem's state now. A problem is a work item of the settings file's `defect_types`, `Bug` by default, or a Feature whose CR Type the `intake.categories` section maps to `DR`. A problem is open until its state is in the server's `Completed` or `Removed` category, such as `Closed` or `Removed`. A `Resolved` problem is open, since its fix is not yet verified, and its state shows it. [Reports](../../Reference/Reports.md) explains the lines and columns under Problem Declaration.

This section needs the following.

- The release's baseline confirmed. See Baseline Audit. The declaration is on the day of the confirmation, or on the day the release was tagged until the baseline is confirmed.
- The `intake.categories` section of the settings file, where the program's discrepancy reports are Features. See Intake Categories Section on [Settings File](../../Reference/Settings-File.md).
- Your token set, where the declaration has an area. See [Tokens](../../Installation/Tokens.md). The kit reads the project's areas from the server.

### Work Item Load

Load the work items, so the store has each problem's state on the release's day and now. See Work Item Load on [Records](Records.md).

### Dry Run

Check the declaration as a dry run. `<tag>` is the release's tag. The kit reads the problems, and the store is left as it was.

PowerShell:

```powershell
cm release problems <tag> --dry-run
```

Git Bash:

```bash
cm release problems <tag> --dry-run
```

The first line reads `Problems of`, the tag, `to declare, as open on`, then the release's day and whether it is the day of the baseline's confirmation or of its tag. The second line gives the count. A table follows with one row for each problem. The last line reads `Dry run: nothing written`.

```text
Problems of Release-Route-Planner-2.4.0-ER-B1 to declare, as open on 2026-11-13, the day of the baseline's confirmation
Problems: 3
Work item  Type  Category  Title                               State at delivery
2487       Bug             Export drops the last waypoint      Active
2488       Bug             Summary fails on an empty track     Active
2489       Bug             History shows moves of other tasks  Approved
Duplicates left out: 3489
Dry run: nothing written
```

The day of a confirmation is its day in UTC, which can be the day after the one your clock showed. The `State at delivery` column shows the state each problem had at the end of that day. [Reports](../../Reference/Reports.md) gives the columns under Problem Declaration.

A line `Duplicates left out:` names each work item marked a Duplicate of another, which the declaration leaves out. The line appears when an open problem is a Duplicate.

Where the settings file gives the release's repository an `area` line, the declaration has the problems of that area and the areas under it, and its first line names the area. See Plan Of One Repository under Release Audit. A repository whose table lacks the line has its declaration read the problems of the whole project. Where the project has several repositories, the table then also lists the problems of the other products, so read each row before you declare. Where a problem is missing, or one is listed that the team closed, correct it on the server, load the work items again, and run the dry run again.

For a project with more than one product, add `--area '<area-path>'` to the dry run and to the declaration, unless the repository's table has an `area` line. An area you give takes the place of the settings file's. `<area-path>` is the area path of the release's product as a work item's Area field shows it, the project's name first and a backslash before each level after it, such as `Program\Route-Planner`. The declaration then has the problems of that area and the areas under it, and its first line names the area after the words `to declare,`.

The kit checks the area path against the project's areas on the server before it declares, on a dry run too. Capital letters do not matter. A path outside the project's areas, such as one that leaves out the project's name, makes the command exit 2. It names the path, and leaves the store as it was.

```text
The project <project> has no area <area-path>; give the path as a work item's Area field shows it, the project's name then each level after a backslash
```

### Declaration

Declare the problems.

PowerShell:

```powershell
cm release problems <tag>
```

Git Bash:

```bash
cm release problems <tag>
```

The report is the dry run's, with `declared` in place of `to declare`, and it ends before the `Dry run: nothing written` line. A release with each problem closed on its day reads `Problems: none open on`, then the day, and the report ends there.

The declaration is kept as it was, since it is what the customer was told. A second run of the command leaves the store as it was and reads the declaration back. See Declaration Read Back.

### Declaration Made Again

Declare a release's problems again where the declaration was wrong, such as one made for the wrong area or before a work item load. Give `--again`, with who declares again after `--by` and why after `--reason`. `<name>` is that person's name, and `<reason>` is the reason in a few words. Try it first with `--dry-run`.

PowerShell:

```powershell
cm release problems <tag> --again --by "<name>" --reason "<reason>"
```

Git Bash:

```bash
cm release problems <tag> --again --by "<name>" --reason "<reason>"
```

The first line reads `declared again`, and the report lists the problems open on the release's day as the store has them. A line `Declaration`, with a number, names the declaration it replaces, its day, its count of problems, who withdrew it, and why. The replaced declaration and its problems stay in the store, marked withdrawn, and the Software Version Description lists the one made again.

```text
Problems of Release-Route-Planner-2.4.0-ER-B1 declared again, area CM-System\Route-Planner, as open on 2026-11-11, the day of its tag
Problems: none open on 2026-11-11
Declaration 1 of 2026-11-11, 3 problems, withdrawn by CM Lead: The first declaration listed each product's problems
```

Tell the customer of the change when the customer has the withdrawn list. The program's process says how. `--again` makes a declaration again, so the release needs one already. For a release that lacks one, the command exits 2.

### Declaration Read Back

Read the declaration again at any time, beside each problem's state now. Load the work items first, as under Work Item Load, so the states now are current. The command is `cm release problems <tag>`, the declaration's command with `--dry-run` and `--area` left out, and it reads the records alone. It reads the store for its records. In the app's workspace, it needs a token with Code (Read), to read the repositories' settings. With a single settings file, it reads the store alone, so it runs with the token variable unset.

PowerShell:

```powershell
cm release problems <tag>
```

Git Bash:

```bash
cm release problems <tag>
```

The first line reads the tag, `declared its problems on`, the day, and that the store is left as it was. Where the declaration has an area, the line reads `declared its problems of area`, then the path. The table gains a `State now` column. The `Duplicates left out:` line stays in the declaration's report alone. A line `Declaration`, with a number, follows the table for each declaration that a declaration made again withdrew.

```text
Release-Route-Planner-2.4.0-ER-B1 declared its problems on 2026-11-13, the day of the baseline's confirmation; the store is left as it was
Problems: 3
Work item  Type  Category  Title                               State at delivery  State now
2487       Bug             Export drops the last waypoint      Active             Closed
2488       Bug             Summary fails on an empty track     Active             Resolved
2489       Bug             History shows moves of other tasks  Approved           Approved
```

`cm release status <tag>` reads `declared` on its `Problems` row, with the count and the day, such as `3 on 2026-11-13`. A release that has not declared its problems reads `not declared`. The command exits 0 when it runs to the end, and 2 when it cannot run, with the message in the Troubleshooting table.

## Scans And Promotion

Load the results of a release's security scans, record an exception where one is granted, and record the customer's decision to promote the release. The configuration management lead does this after the product security engineers scan the release. Release Kinds describes the module, and [Release Files](../../Reference/Release-Files.md) shows the sheet's layout.

This section needs the following.

- The release's tag in the store. Release Audit shows the tag load. That load needs a token.
- The count of findings each scan tool reported, by category, or the SARIF file a scan tool wrote.
- The categories of finding that stop a release, which your security manager can tell you. To name them, add a `release` section to `settings.toml` with a line such as `blocking_categories = ["I", "II"]` for the categories of the sheet, and a line such as `blocking_levels = ["error"]` for the levels of a SARIF file's results. Write the section's heading as `[release]`, on a line of its own, also where the file has a `[release.types]` section. Until a line names them, a finding in any category of the sheet, or at any level of a SARIF file, stops a release, so you can leave them out to start with. [Settings File](../../Reference/Settings-File.md) describes the line.

### Scans Sheet

Make a sheet of the scan results, with these column names in its first row and one row for a tool and a category. Save it as a CSV file. Where each scan tool wrote a SARIF file, skip the sheet and go to the load of the SARIF files. Where some tools wrote SARIF files and others gave you counts, put the counts in the sheet, and load the sheet with the SARIF files. See SARIF Files.

```text
Tool,Category,Findings,Scanned On
Static scan,I,0,2026-10-10
Static scan,II,2,2026-10-10
```

Load the sheet. `<tag>` is the release's tag, and `<scans-file>` is the path of the CSV file. To try the sheet first, add `--dry-run`.

PowerShell:

```powershell
cm release scans <tag> <scans-file>
```

Git Bash:

```bash
cm release scans <tag> <scans-file>
```

The first line reads `Scans of`, then the tag, then `loaded`. The `Read` line counts the sheet's rows. The `Kept` line counts the rows in the store for this release after the load, and the `Skipped` line reads `none`.

```text
Scans of Release-Route-Planner-2.4.0-ER-B1 loaded
Read: 2
Kept: 2
Skipped: none
```

On a dry run the first line ends `to load`, and the second line reads `Dry run: nothing written`. The `Kept` line then counts the rows a real run would keep.

For a sheet with a skipped row, the first line ends `to load` in place of `loaded`. In place of a `Kept` line, its second line reads `Nothing written: correct the skipped rows and load the sheet again`. The `Skipped` line names each skipped row by its line in the sheet, with the reason. The command exits 1.

```text
Scans of Release-Route-Planner-2.4.0-ER-B1 to load
Nothing written: correct the skipped rows and load the sheet again
Read: 4
Skipped: line 3 (Findings none is not a whole number), line 5 (Static scan category I is on line 2 already)
```

On a dry run of such a sheet, the line after `Dry run: nothing written` reads `A real run would write nothing: correct the skipped rows first`.

### SARIF Files

Where a scan tool wrote its results as a SARIF file, load that file in place of the sheet. `<scans-file>` is the path of the SARIF file. The kit counts the findings at each level. Where more than one tool wrote a SARIF file, give each file's path after the tag in the one command, since one load replaces the release's scan results. Where you also have a sheet of other tools' counts, give its path in the same command. One load takes one sheet at most, with any number of SARIF files.

PowerShell:

```powershell
cm release scans <tag> <scans-file> --scanned-on <day>
```

Git Bash:

```bash
cm release scans <tag> <scans-file> --scanned-on <day>
```

`<day>` is the day of the scan, written as year, month, and day with hyphens. Leave `--scanned-on` out where each run in the file has an end time, since such a run keeps its own day. The kit shows `names no end time; add --scanned-on <day>` and exits 2 for a run whose `endTimeUtc` is missing when `--scanned-on` is left out.

The report has the same lines as for a sheet. The kit makes a row for each tool at the levels `error`, `warning`, and `note`, with a count of 0 at a level where the file has zero results. So one SARIF file from one tool reads `Read: 3` and `Kept: 3`, whatever its count of findings. Scanner File on [Release Files](../../Reference/Release-Files.md) says how the kit counts.

A scan tool writes each finding's level by its own rule, such as its severity. Before you name the blocking levels, read which level the tool gives the findings your security manager counts as blocking. Open the SARIF file in a text editor and find the `level` of a result, or ask the product security engineer.

### Status

Print the state of the release.

PowerShell:

```powershell
cm release status <tag>
```

Git Bash:

```bash
cm release status <tag>
```

The kit shows a table with a row for each check of the release, and the first row is `Scans`. The `Scans` row reads `clear` when each finding is outside the blocking categories of the sheet and below the blocking levels of a SARIF file. It reads `blocked` when one is, with the count of such findings in the `Detail` column. The table under Promotion Decision lists the rows.

```text
Check              State              Detail
Scans              blocked            2 findings in a blocking category
Media              not recorded
Bill of materials  not recorded
Baseline           confirmed          by CM Lead at 2026-11-13T00:14:27Z: Findings settled for delivery
Problems           declared           3 on 2026-11-13
Promotion          not decided
Gate               present            Route-Planner ATC build, /azure-pipelines-atc-windows.yml, read 2026-11-12T04:18:17Z
Branch             Route-Planner-Dev  integration branch
ATC                not run
```

The command exits 1 while the `Scans` row reads `blocked`. For a SARIF file the count in the `Detail` column is the count of findings at the blocking levels. Compare it with the scan tool's own count of the findings it rates at those levels. Where they differ, read the `blocking_levels` line again.

### Exception

Where the scans block the release and the security manager grants an exception, record it. `<name>` is the manager's name, and `<reference>` says where the exception is written down, in quotation marks. Put quotation marks round a name that has a space in it.

PowerShell:

```powershell
cm release exception <tag> --by <name> --reference <reference>
```

Git Bash:

```bash
cm release exception <tag> --by <name> --reference <reference>
```

The kit shows `Scan exception for`, the tag, `recorded, by`, and the name. The `Scans` row of the status then reads `exception`, and its `Detail` cell has the count of findings, the name, and the reference.

```text
Scans              exception          5 findings; exception by Security Manager: Exception memo 12
```

The kit records an exception while the release's findings block it, which is while the `Scans` row reads `blocked`. For a release whose row reads `clear` or `not loaded`, the command exits 2, says what the row reads, and leaves the store as it was. So an exception covers the findings already loaded when you record it.

```text
The Scans row of <tag> reads not loaded; an exception is for a release whose scans read blocked; load the scans with cm release scans
```

Where the row reads `exception`, the same command records an exception in place of the recorded one. Use it when the next sheet adds a blocking finding and the security manager gives another reference.

### Findings

When the customer decides to promote the release, read the findings first. The kit records a promotion decision only for a release whose baseline is confirmed, which needs findings that let it ship.

PowerShell:

```powershell
cm governance findings <tag>
```

Git Bash:

```bash
cm governance findings <tag>
```

The last line reads `The release may ship` or `The release may not ship`. Baseline Audit explains the findings.

### Promotion Decision

Record the decision as the customer gave it. `<name>` is the name of the person who decided, and `<decision>` is the decision in a few words, in quotation marks. Put quotation marks round a name that has a space in it.

PowerShell:

```powershell
cm release promote <tag> --by <name> --decision <decision>
```

Git Bash:

```bash
cm release promote <tag> --by <name> --decision <decision>
```

The kit shows `Promotion decision for`, the tag, `recorded, by`, and the name. Where the baseline is not confirmed, it shows `The baseline of`, the tag, `is not confirmed; confirm it with cm release confirm first`, leaves the store as it was, and exits 1. Confirm it, then record the decision. See Baseline Audit. Decisions on [Governance](Governance.md) lists under Release Readiness the readings a release needs together.

Print the state again.

PowerShell:

```powershell
cm release status <tag>
```

Git Bash:

```bash
cm release status <tag>
```

| Check | State | Meaning |
| --- | --- | --- |
| `Scans` | `not loaded` | The scans load has yet to read a sheet or a SARIF file for the release |
| `Scans` | `clear` | Each finding is outside the blocking categories and levels |
| `Scans` | `blocked` | A finding is in a blocking category, and the release waits for an exception |
| `Scans` | `exception` | A finding is in a blocking category, and a named person's exception is recorded |
| `Media` | `recorded` or `not recorded` | Whether the media's files are recorded. See Media on [Release Delivery](Release-Delivery.md). |
| `Bill of materials` | `recorded` or `not recorded` | Whether the release's software bill of materials is recorded. See Software Bill Of Materials on [Release Delivery](Release-Delivery.md). |
| `Baseline` | `confirmed`, `not confirmed`, or `withdrawn` | Whether the configuration management lead confirmed the baseline. See Baseline Audit. `withdrawn` where the tag was moved after the confirmation |
| `Problems` | `declared` or `not declared` | Whether the release declared the problems it ships with. See Known Problems. |
| `Promotion` | `decided` or `not decided` | Whether the promotion decision is recorded |
| `Gate` | `present`, `absent`, `continues on error`, or `not read` | Whether the repository's pipeline has the gate step, as the newest policy check read it |
| `Branch` | The branch's name, or `not known` | The branch the tag's commit is on. The `Detail` cell reads `integration branch`, `release branch`, or `off branch` |
| `ATC` | `passed`, `passed with issues`, `failed`, `not run`, or `not used` | The ATC run of the commit the release is built from. Shown where the settings file's `atc` section has the `evidence_store` line. `not used` for a repository that does not run ATC |

Release Status on [Reports](../../Reference/Reports.md) gives each row's `Detail` cell.

`cm release status` exits 1 while the `Scans` row reads `blocked`, the `ATC` row reads `failed`, or the `Baseline` row reads other than `confirmed`, and 0 otherwise. The `Bill of materials`, `Gate`, and `Branch` rows do not change the exit code. The kit records a promotion with the scans `not loaded`. Decisions on [Governance](Governance.md) lists under Release Readiness what each row reads before a release ships.

Each sheet loaded for a release replaces its scan results. Each exception or promotion decision replaces the one before it. A sheet with a skipped row is not loaded at all. The kit names the row, exits 1, and leaves the release's loaded scan results as they were. So a finding with a typing fault in its row cannot drop out and let the release read `clear`. A recorded exception stays with the release when the next sheet loads. So a sheet that adds a blocking finding reads `exception` at once. Have the security manager look at the added finding. Record the exception again with another reference when it still stands.

## Examples

On the development computer, a release of the repository `Route-Planner` was tagged, audited, confirmed, and closed. `Route-Planner` is one of four repositories in the settings file, and it is not the default.

A developer pushed the tag first, and the server refused it. The build engineer then pushed the same tag.

```text
 ! [remote rejected] Release-Route-Planner-2.4.0-ER-B1 -> Release-Route-Planner-2.4.0-ER-B1 (TF401027: You need the Git 'CreateTag' permission to perform this action. Details: identity 'EXAMPLE\dev1-rp', scope 'repository'.)
 * [new tag]         Release-Route-Planner-2.4.0-ER-B1 -> Release-Route-Planner-2.4.0-ER-B1
```

After the loads, `cm release list` showed the tag with its type, its tagger, and the release before it.

```text
Tag                                Type         Commit    Tagged by  Tagged at             Commits  Previous
Release-Route-Planner-2.4.0-ER-B1  Engineering  e53e2ee9  cm-build   2026-11-11T15:58:54Z  47       Release-2.3.0-FR-B1
```

`cm release audit Release-Route-Planner-2.4.0-ER-B1 --iteration 'CM-System\PI 26.4'` showed a row for each of the release's ten commits, each `authorized`. Its Features were made by hand on the server, and the audit counted each as planned. The table of `Route-Planner` lacked the `area` line then. Eleven other Features of the increment were outside every release of `Route-Planner`, so the audit showed a `Plan:` line for each and exited 1.

```text
Release Release-Route-Planner-2.4.0-ER-B1 in Route-Planner since Release-2.3.0-FR-B1, as of 2026-11-11T15:59:25Z
Plan: planned, not delivered: 2929
Result: pass; commits 10, flagged 0, off branch 0
```

The same audit was run again afterward in the lead's workspace, after a load of the work items, with the line `area = 'CM-System\Route-Planner'` added to the table of `Route-Planner` for the run. The Features of the other repositories were gone from the plan. Two Features of the area that the releases had yet to deliver read `planned, not delivered`. Four Features the release delivered were in the project's own area and in the iteration, so each counted as planned.

```text
Plan scope: iteration CM-System\PI 26.4; planned, not delivered for area CM-System\Route-Planner alone
Plan: planned, not delivered: 2944
Plan: planned, not delivered: 2950
Result: pass; commits 10, flagged 0, off branch 0
```

`cm governance findings` showed `(no rows)`, and the lead confirmed the baseline.

```text
(no rows)
The release may ship
Baseline of Release-Route-Planner-2.4.0-ER-B1 confirmed, by cm-lead, at commit e53e2ee9
```

The lead closed the release on the chief engineer's decision. The kit recorded the close on `Route-Planner-Dev`, the branch of the tag's repository.

```text
Release Release-Route-Planner-2.4.0-ER-B1 on Route-Planner-Dev is closed at commit e53e2ee9, by cm-chief
```

The decisions file went to `Route-Planner-Dev` by a pull request the chief engineer approved. The gate of the next build of the branch then showed the close.

```text
Decisions: cm-decisions.json
  Control: from 2026-03-08, decided by ProjectLead; plan CM plan, branch control
  Report period: none
  Closed release: Release-Route-Planner-2.4.0-ER-B1 at commit e53e2ee9
  Acceptances: A-1, A-2, A-3
```

Two tags of the repository `Data-Viewer` were then made on the server's pages. `Release-Data-Viewer-2.1.0-ER-B2` was made with New tag on the Tags page, on the newest commit of the integration branch. `Release-Data-Viewer-2.1.0-ER-B1` was made from the menu of another commit of the branch on the Commits page. After the tag load, `cm release list` showed the first with the signed-in account as its tagger. The time was 18:24 on the computer's clock, six hours behind UTC.

```text
Tag                              Type         Commit    Tagged by  Tagged at                  Commits  Previous
Release-Data-Viewer-2.1.0-ER-B2  Engineering  f81dac1f  cm-lead    2026-11-13T00:24:48 local  44       Release-Data-Viewer-2.0.1-FR-B2
```

The project lead's account, which lacks `Create tag` on the repository, opened the same Tags page. The page showed the tag list and the search box, and the New tag button was missing.

A third tag, `Release-Data-Viewer-2.1.0-ER-B3`, was made with New tag on the commit `52abaa9d`, chosen on the Commits tab of the Based on list. After the tag load, `cm release list` showed it with the release before it.

```text
Tag                              Type         Commit    Tagged by  Tagged at                  Commits  Previous
Release-Data-Viewer-2.1.0-ER-B3  Engineering  52abaa9d  cm-lead    2026-11-13T14:16:21 local  47       Release-Data-Viewer-2.1.0-ER-B2
```

![The Create a tag form filled in, with the tag's name, the commit 52abaa9d in Based on, and a description](../../../src/setup/examples/screenshots/create-a-tag-form-filled-from-a-commit.png)

A fourth tag, `Release-Data-Viewer-2.1.0-ER-B4`, was made in Chrome on Windows, signed in with the build engineer's Windows account alone. The Tags page opened with that account signed in. New tag opened the form with `Data-Viewer-Dev` in Based on, the repository's default branch. The tag joined the list after Create. The tag load added it to the store, and `cm release list` showed it with the release before it.

```text
Load tags, 2026-11-14T20:59:04Z to 2026-11-14T20:59:05Z
Read: tag in CM-System 1, tag in Route-Planner 19, tag in Data-Viewer 23, tag in Workflow-Control 17
New: tag 1, tag_commit 52
Moved tags: none
Absent from the server: none

Tag                              Type         Commit    Tagged by  Tagged at                  Commits  Previous
Release-Data-Viewer-2.1.0-ER-B4  Engineering  0f29415e  cm-lead    2026-11-14T20:58:51 local  52       Release-Data-Viewer-2.1.0-ER-B3
```

The tag was made at 20:58 UTC, so `Tagged at` showed the time in UTC, followed by `local`.

The release `Release-Data-Viewer-2.1.0-ER-B2` was then scanned with Bandit 1.9.4, a free scanner of Python code, with its SARIF formatter. Bandit read the tag's code, checked out in the clone `C:\cm\projects\Data-Viewer`, and wrote its file to the workspace's `inputs\scans` folder. Bandit rated each finding it found low, and the SARIF file gave each the level `note`. For the run, the lead's settings file had `blocking_levels = ["error"]` under `[release]`.

The tag was not in the store yet, and `cm release status` exited 2 with `Tag Release-Data-Viewer-2.1.0-ER-B2 is not in the store; run cm record load tags`. After `cm record load tags`, the status read `off branch` on its `Branch` row until `cm record load code` ran.

```text
PS C:\cm\projects\cm-workspace> cm release scans Release-Data-Viewer-2.1.0-ER-B2 C:\cm\projects\cm-workspace\inputs\scans\bandit-Release-Data-Viewer-2.1.0-ER-B2.sarif
Scans of Release-Data-Viewer-2.1.0-ER-B2 loaded
Read: 3
Kept: 3
Skipped: none
```

`cm release status` read `clear` on its `Scans` row. A file that calls the shell with text from the user was committed on a branch of the clone that stayed on the computer, and the code scanned again. Bandit counted one high finding, and the SARIF file gave it the level `error`.

```text
	Total issues (by severity):
		Undefined: 0
		Low: 14
		Medium: 0
		High: 1
```

The load of that file, in Bash with the kit installed in WSL, read `Read: 3` again, one row for each level. The status read the one high finding.

```text
$ cm release status Release-Data-Viewer-2.1.0-ER-B2
Check              State            Detail
Scans              blocked          1 findings in a blocking category
```

With the `blocking_levels` line taken out, the same load read `15 findings in a blocking category`, since a finding at any level then blocks. With the line back, the security manager's exception was recorded, and the row read `exception`.

```text
$ cm release exception Release-Data-Viewer-2.1.0-ER-B2 --by "Security Manager" --reference "Exception memo SM-14"
Scan exception for Release-Data-Viewer-2.1.0-ER-B2 recorded, by Security Manager
$ cm release status Release-Data-Viewer-2.1.0-ER-B2
Check              State            Detail
Scans              exception        1 findings; exception by Security Manager: Exception memo SM-14
```

The tag's own SARIF file was then loaded again, and the row read `clear`. The branch was deleted, and the `release` section taken out of the settings file.

The kit repository's `src/setup/examples` folder has these releases with pictures of the server's pages and of the form.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `fatal: tag '<tag>' already exists` | Your clone has a tag of that name | Use the next build number in the name |
| `fatal: Failed to resolve '<sha>' as a valid ref` | The clone lacks the commit, or the id is mistyped | Fetch, and check the id |
| The server refuses the push | Your account lacks permission to create a tag | Ask a project administrator for it |
| The Tags page shows the tag list and the search box, and the New tag button is missing | Your account lacks permission to create a tag | Ask a project administrator for it |
| `A tag name cannot contain '~'.`, or the same for a colon, under the Name box | The name has a tilde or a colon | Name it in your form |
| `The specified tag name already exists`, under the Name box | The repository has a tag of that name | Name it with the next build number |
| Create stays greyed out, and the space under the Name box stays blank | The Description box is blank, or the name has a space | Describe the release, such as `Engineering build 4 of 1.0.0`, and take the space out of the name |
| `No tags load has run; run cm record load tags` | The tag load has not run | Run the tag load |
| `Settings file names the repository <repository> twice` | The settings file lists one repository twice, such as under a second name that differs only in capital letters | Take out the line under `code.repositories` that names the repository again |
| `The tag <tag> is in <repository> and in <other-repository>; give the tag a name no other repository has` | Two repositories have a tag of the same name. The load stops before it writes, so the store keeps the tags it had, from each repository | Have the build engineer make a tag of another name on the same commit in one repository, and a project administrator delete the shared name there. Run the load again. Where the store had the tag under that repository, this load names it under `Moved tags` and exits 1, and the next load exits 0. Otherwise this load exits 0 |
| `No commits of <repository> on <integration-branch> in the store; run cm record load code` | The code load has not read the branch of the repository the tag is in, such as when the repository was named after the last code load | Run the code load, then audit again |
| `The tag <tag> is in <unnamed-repository>, which the settings file does not name; name it under code.repositories, or under repositories in the split layout` | The tag's repository is missing from the settings file, which is where the audit reads the repository's integration branch | Name the repository under `code.repositories`, and audit again. See [Settings File](../../Reference/Settings-File.md). |
| `No work item is in the iteration <iteration-path>; give the path as the server shows it, the project's name then each level after a backslash` | The path after `--iteration` is misspelled, or it lacks the project's name | Copy the path from a work item's Iteration field on the server, and put it in single quotes |
| `Tag <tag> is not in the store; run cm record load tags` | The tag is misspelled, or it was made after the last tag load | Check the name against `cm release list`, or run the tag load |
| `<base-tag> is not a release <tag> builds on` | The tag after `--since` is the release itself, or one this release does not reach | Give a tag the release was built on top of |
| `<base-tag> marks the commit <tag> marks, so the release adds no commit to it` | The tag after `--since` is on the release's own commit, such as a second name for it | Give the tag of a release this one was built on top of |
| `Settings file release.types.<type> is not a valid pattern`, then the reason | The pattern on that line is malformed | Correct the pattern. An unmatched bracket or parenthesis is the usual cause |
| `Moved tags:` names a tag, and the tag load exits 1 | The tag marks another commit than when it was loaded, or the load read it from another repository the settings file names | Find who moved it. Audit the release again, since its last audit judged other commits |
| `Absent from the server:` names a tag, and the tag load exits 1 | The tag was deleted on the server. The kit deletes it from the store, and the next load is quiet | Find who deleted it, and have it restored if the release shipped. A restored tag is loaded again |
| `Commit <commit> is not a finding of the audit of <tag>` | The commit or the design finding's id is misspelled, or it is missing from the release's findings | Copy the commit from the `Commit` column of `cm governance findings` |
| `date <day> is not year-month-day` | The due date is written another way | Write it as `2026-10-20` |
| `Give --by and --reason, or --withdraw` | The accept command lacks the name or the reason | Add both |
| `has no acceptance to withdraw` | The finding was not accepted | Leave it as it is |
| `is not an earlier release of` | The tag after `--since` is the release itself, or one it does not reach | Give a tag the release was built on top of |
| `so the release adds no commit to it` | The tag after `--since` is on the release's own commit | Give the tag of a release this one was built on top of |
| `Tag <tag> is not in the store; run cm record load tags` | The tag load has not read the tag | Run the tag load |
| `No tags load has run; run cm record load tags` | The tag load has not run | Run the loads of work items, code, and tags |
| `The tag <tag> is in <unnamed-repository>, which the settings file does not name; name it under code.repositories, or under repositories in the split layout` | The tag's repository is missing from the settings file, which is where the audit reads the repository's integration branch. `cm release audit` exits 2. The findings, assign, and accept commands exit 2 too | Name the repository under `code.repositories`, and run the command again. See [Settings File](../../Reference/Settings-File.md). |
| `No commits of <repository> on <integration-branch> in the store; run cm record load code` | The code load has not read the branch of the repository the tag is in. `cm release audit` exits 2. The findings, assign, and accept commands exit 2 too | Run the code load, then run the command again |
| `Release <tag> may not ship: <count> findings open or overdue` | A finding is still open | Have each finding accepted or resolved. See Baseline Audit. |
| `Give --classification for the <count> findings accepted at the audit` | Findings were accepted at the audit, and the close makes them an acceptance | Add the classification the chief engineer gives |
| `No tag <tag> in the store; run cm record load tags` | The tag load has not read the tag | Run `cm record load tags` |
| `Closed release <tag>: its commit <commit> is not on <integration-branch>` | The release's commit is missing from the branch's history, so the branch was rewritten | Ask the chief engineer. Withdraw the close, and investigate how the branch was rewritten |
| `Closed release <tag>: its tag marks <commit> on the server, not <commit>` | The tag was moved after the close | Ask the build engineers why the tag moved. Withdraw the close, or put the tag back |
| `Closed release <tag>: its tag is not on the server` | The tag was deleted on the server after the close | Ask the build engineers why the tag is gone. Withdraw the close, or put the tag back |
| `Release <tag> is not closed on <integration-branch>` | `--withdraw` named a release that is not closed | Check the tag against `cm governance control` |
| `Tag <tag> is not in the store; run cm record load tags` | The tag load has not read the release's tag | Load the tags. See Release Audit. |
| A problem the team knows was open is missing | The work items were loaded before it was made, or its type or CR Type is not one the declaration reads | Before the declaration, load the work items again and run the dry run. After it, load the work items and declare again. See Declaration Made Again under Known Problems. |
| `The project <project> has no area <area-path>; give the path as a work item's Area field shows it, the project's name then each level after a backslash` | The path after `--area`, or on the repository's `area` line of the settings file, is missing from the project's areas | Copy the path from a work item's Area field on the server, and put it in single quotes |
| `Environment variable CM_TOKEN is not set`, from `cm release problems` | The declaration has an area, and the kit reads the project's areas from the server | Set the token. See [Tokens](../../Installation/Tokens.md). |
| `<tag> has no declaration to make again; leave --again out` | `--again` was given for a release whose problems have yet to be declared | Run the command again with `--again`, `--by`, and `--reason` left out |
| `Give --by and --reason with --again: who declares again, and why` | `--again` was given with one of the two left out | Add both |
| `--by and --reason go with --again` | One of the two was given, and `--again` was left out | Add `--again`, or leave both out |
| `No record store: <path>; run cm record create` | The workspace folder lacks `record.db`, the store | Run `cm record create`, then the loads |
| `The Scans row of <tag> reads not loaded; an exception is for a release whose scans read blocked; load the scans with cm release scans` | The release's scans are yet to be loaded, so the release has zero findings for an exception to cover | Load the scans, and read the `Scans` row of `cm release status <tag>` |
| `The Scans row of <tag> reads clear; an exception is for a release whose scans read blocked; no finding of <tag> blocks it` | Each finding of the release is outside the blocking categories and levels | Leave the release as it is. Its scans let it ship |
| `<scans-file> has no Category column`, or another column | The first row of the sheet lacks that column name | Add the column name |
| `Skipped: line 3 (Findings none is not a whole number)` | A count is written in words | Write the count as a number, such as 0 |
| `Skipped: line 5 (Static scan category I is on line 2 already)` | A second row names the same tool and category | Delete one of the rows |
| `No file:`, then a path | The path of the sheet or of a SARIF file is mistyped | Correct the path |
| `has no run`, `names no tool`, `has the end time`, or `has a result with the level`, then a word | The SARIF file is not one a scan tool wrote whole | Load the file the scan tool wrote for a finished scan |
| `names no end time; add --scanned-on <day>` | The SARIF file does not say when the scan ended | Add `--scanned-on` with the day of the scan |
| `is not a SARIF file`, or `has no results; the scan did not finish` | The file is another JSON file, or the scan tool stopped before it wrote its results | Load the file the scan tool wrote for a finished scan |
| `Give one sheet, with SARIF files or without them` | The command names two sheets | Put every tool's counts in one sheet |
| `--scanned-on goes with a SARIF file; the sheet has its own column` | The option was given with a sheet | Remove the option |
| `Tag <tag> is not in the store; run cm record load tags` | The tag load has not read the release's tag | Run the tag load |
