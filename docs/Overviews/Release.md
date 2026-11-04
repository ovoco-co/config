# Release

Release treats each tag in the store as a release. It lists the releases, lists the changes a release installs, audits a release, and records what the release needs before it ships, from its scans to its media. The configuration management lead runs it after the build engineers tag a release. A release is a build you ship, marked in the repository by a tag.

## Behavior

Release reads each tag in the store as a release, and Record's tag load writes the tags, as Tag gives.

### List Command

The list command prints one row for a tag, with its release type and the release before it, as Earlier Release gives. The release type comes from the tag's name, by the types in your settings file, as Types In The Settings File gives.

### Contents Command

The contents command lists the changes a release installs. What a release adds is the commits its tag reaches that the earlier release's tag does not, and the command lists the change behind those commits, with its change request, its state, and its approval.

### Audit Command

The audit command judges those same commits with Change's rule and prints the status of each. It exits 1 when a commit on the branch has a status that does not pass. [Reports](../Reference/Reports.md) lists the statuses under Branch List. It writes an evidence file and a release audit record, so the result stays with the release. It judges a release on its repository's integration branch, as Off Branch Commits gives. It refuses, with exit 2, a tag whose repository the settings file does not name, and a tag whose branch has no commit in the store. A repository taken out of the settings file keeps the tags it had, so `cm release list` still lists them, and the audit of one of them is refused. [Settings File](../Reference/Settings-File.md) says under Code Repositories Section what the audit reads for that branch, and [Reports](../Reference/Reports.md) says under Release Audit how its report names the repository.

### Media Command

The media command records the files of a release's media with a hash of each.

### Verify Command

The verify command checks a copy of the media against that record.

### Scans Command

The scans command loads the count of findings each scan tool reported, from a sheet a person fills in or from the tool's own SARIF file.

### Exception Command

The exception command records a named person's exception to those findings.

### Promote Command

The promote command records the decision to promote the release.

### Status Command

The status command shows the release's state, row by row, from its scans and media to its baseline and promotion, and exits 1 while the scans block the release or the baseline is not confirmed, as [Governance](Governance.md) gives under Release Readiness. With the `evidence_store` line of the `atc` section in the settings file, the status command also shows the result of the ATC run of the commit the release is built from, and exits 1 when that run failed.

### SBOM Command

The SBOM command, `cm release sbom`, records the software bill of materials the release's media build wrote, from the build or from the file, with its packages, its files, and their hashes, and the security advisories it gives. It compares the packages with the earlier release's and with the CMDB's components and supplied products, and the files with the media record. [Record The Software Bill Of Materials](../Tasks/Record-The-Software-Bill-Of-Materials.md) gives the steps.

### Design Command

The design command reads the design of a database at a release from SQL Server's own list of the database's objects, and keeps it in the store. It reads one side at a time, the design database or the delivered database, as the settings file's `designs` section names them.

### Design Check Command

The design check command compares the two readings of a release, keeps each difference as a finding of the release, and exits 1 when they differ, which means the Database Design Description describes another database than the one that ships. [Read And Compare The Database Designs](../Tasks/Read-And-Compare-The-Database-Designs.md) gives the steps.

### Design Audit Command

The design audit command compares the delivered database's readings at a release and at the release before. It reads the database scripts of each commit the release audit judges for the release, and credits each difference to the change of the commit whose script asked for it. It keeps each difference no script asked for, and each request the design does not show, as a finding of the release, and exits 1 for either. [Audit The Database Design Of A Release](../Tasks/Audit-The-Database-Design-Of-A-Release.md) gives the steps.

## Tag

The build engineers tag the commit a release is built from. Record's tag load reads the tags of each repository the settings file names. For a tag it writes the commit the tag marks, with the person who tagged it and the time, and the commits the tag reaches, which are the marked commit and the commits before it in history.

A tag stays on its commit, since a release that changes after its audit is not the release that was audited. The load report lists a tag under `Moved tags` where it marks another commit than the one the store has, and where it moved from one repository the settings file names to another. The kit replaces such a tag's row and its commits. The report lists a tag absent from the server once, under `Absent from the server`, and the kit deletes it from the store. The load exits 1 for a moved tag and for an absent one. [Settings File](../Reference/Settings-File.md) says under Code Repositories Section how the load treats a tag of a repository the settings file does not name.

## Release Kinds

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

### Tag Forms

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

A partner release often has the same source code as the release it is built from, with other data. Its tag then marks the same commit as that release's tag, and the kit judges both on the same commits, as Earlier Release gives. The media of each is recorded apart, so where their files differ, a copy of one does not pass the check of the other.

### Types In The Settings File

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

The kit gives a tag the first type whose pattern fits the tag's whole name. The patterns are regular expressions. [Settings File](../Reference/Settings-File.md) describes the section.

The post and final releases share the `Formal` line, and the version in the tag's name tells a person which of the two a tag marks. The `Maintenance` line is above the `Formal` line, since a maintenance tag fits both patterns and the line nearer the top decides. `cm release list` shows the type of each tag under `Type`, and exits 1 when a tag fits no line, which is how a mistyped tag is caught. A type is the name the settings file gives a form, and the kind it stands for is the one the table under Release Kinds gives.

## Earlier Release

The kit works out the release before a release from history. It looks at the tags whose marked commit this release's tag reaches. Among them it takes the one that reaches the most commits, which is the nearest. It passes over a tag on the same commit as this release's tag, since such a tag reaches the same commits and is no earlier release. You can name another earlier release with `--since`. The kit accepts a tag on the same commit there; the release then adds no commits, and the audit prints `(no rows)` and passes with `commits 0`.

A release with no tag before it in its history is compared with the start of the repository.

The kit takes the nearest tag whatever its type. A formal release tagged after an engineering release is compared with that engineering release. To see what a formal release adds since the formal release before it, name that release with `--since` on the contents, audit, findings, and component list check commands.

## Off Branch Commits

The audit judges the commits on the integration branch of the repository the release's tag is in. A release tagged on another branch can reach commits made on that branch, such as the merge that brought the work there. The audit lists such a commit with the status `off branch`. It counts those commits apart on its `Result` line and leaves them out of its pass or fail result, so read that count when the release was tagged on another branch.

## Order Of Work

The work for a release runs in this order, from its tag to the sites. The table names the person who does each step and the page with the commands.

| Step | Done by | Page |
| --- | --- | --- |
| Tag the commit the release is built from, on the integration branch | Build engineer | [Tag A Release](../Tasks/Tag-A-Release.md) |
| Load the tags, and check that the kit read the tag as a release of the right type | Configuration management lead | [Load And Audit A Release](../Tasks/Load-And-Audit-A-Release.md) |
| List the changes the release installs, for the person who writes the document that describes the release | Configuration management lead | [Load And Audit A Release](../Tasks/Load-And-Audit-A-Release.md) |
| Audit the commits the release adds | Configuration management lead | [Load And Audit A Release](../Tasks/Load-And-Audit-A-Release.md) |
| Give each finding of the audit an owner and a due date, and have it fixed or accepted | Configuration management lead, with the chief engineer, who decides | [Run The Baseline Audit](../Tasks/Run-The-Baseline-Audit.md) |
| Confirm the baseline, once the findings say the release may ship | Configuration management lead | [Run The Baseline Audit](../Tasks/Run-The-Baseline-Audit.md) |
| Declare the problems the release ships with, once | Configuration management lead | [Declare The Problems A Release Ships With](../Tasks/Declare-The-Problems-A-Release-Ships-With.md) |
| Write the Software Version Description from the records, once the problems are declared and the media is recorded | Configuration management lead | [Write The Software Version Description](../Tasks/Write-The-Software-Version-Description.md) |
| Review the Software Version Description against the list of changes, the audit, and the findings list, before the description goes with the release | Chief engineer, on the evidence the configuration management lead gives | [Deliverable Evidence](../Reference/Deliverable-Evidence.md) |
| Check that each change in the release has its component list | Configuration management lead | [Produce A Model Excerpt](../Tasks/Produce-A-Model-Excerpt.md) |
| Scan the release, load the results, and record an exception where the security manager grants one | Product security engineer for the scan, configuration management lead for the record | [Record Scan Results And The Promotion Decision](../Tasks/Record-Scan-Results-And-The-Promotion-Decision.md) |
| Read the ATC result of the release's commit, where you run ATC | Configuration management lead | [Use ATC With The Kit](../Tasks/Use-ATC-With-The-Kit.md) |
| Build the media from the tag, in a build that stops while the release may not ship | Build engineers, with the pipeline engineer who sets the build up | [Add The Release Check To A Media Build](../Tasks/Add-The-Release-Check-To-A-Media-Build.md) |
| Record the media with a hash of each file, in the release's folder in the definitive media library. The media is the files the release installs from, which the build engineer puts in one folder and names. The task page says what goes in it | Configuration management lead | [Record And Verify Media](../Tasks/Record-And-Verify-Media.md) |
| Install the recorded media on the test suite and verify it, before any copy is made | System verification test team | [Record And Verify Media](../Tasks/Record-And-Verify-Media.md) |
| Build the bundle with the source and its history, where the release is delivered with its source. It goes beside the media folder, not in it | Configuration management lead | [Build The Delivery Bundle](../Tasks/Build-The-Delivery-Bundle.md) |
| Make the zip of the media, write the hash file, make the copies, and check each copy before it ships | Configuration management lead | [Record And Verify Media](../Tasks/Record-And-Verify-Media.md) |
| Move the zip of the media with its hash file, the bundle where there is one, and the release's reports and documents to the network they ship from, with a record on both networks. The release's reports are the reports in `output/reports` with the release's tag in their file names, which are the release contents and the trace reports the configuration management lead produced for that tag | Requester, data transfer agent, and the person who receives the media | [Request And Record A Transfer](../Tasks/Request-And-Record-A-Transfer.md) |
| Record the documents submitted with the release | Data manager | [Record A Deliverable Submission](../Tasks/Record-A-Deliverable-Submission.md) |
| Record the customer's decision to promote the release. The kit refuses it until the baseline is confirmed | Configuration management lead | [Record Scan Results And The Promotion Decision](../Tasks/Record-Scan-Results-And-The-Promotion-Decision.md) |
| Record which release and updates each site system should run | Configuration management lead | [Record What A Site Should Run](../Tasks/Record-What-A-Site-Should-Run.md) |
| Load the installs the sites report, and list the site systems that differ | Configuration management lead | [Load Install Reports And Run The Site Comparison](../Tasks/Load-Install-Reports-And-Run-The-Site-Comparison.md) |

[Governance](Governance.md) lists, under Release Readiness, what each check has to read before a release ships.

A kind of release takes the steps its purpose needs. The table gives the usual split, and your plan decides.

| Kind | Steps it takes |
| --- | --- |
| Post, final, maintenance, and partner releases | The whole order above |
| Engineering release | The tag, the load, and the list of changes, then the audit of the commits. Where a Software Version Description goes with the release, the chief engineer reviews it on the audit's evidence. The lead records its media in the baseline library. Then the release is moved to the network it ships from |
| Patch release | The tag, the load, and the list of changes, which goes to the outside testers. The lead records its media in the baseline library |
| Update | The build engineer tags it before its build, and the lead records its media. Then it is moved to the sites, and the site steps follow |

## Work Outside The Kit

A release needs these things as well, and you keep them by other means.

| Need | State in the kit |
| --- | --- |
| The document that describes the release | `cm release svd` writes it from the records, the CMDB's values, and the section files you write. The commercial products with their versions are in the CMDB's records and the text of the section files |
| The list of problems open on the day of delivery | `cm release problems <tag>` records it once, and the Software Version Description lists it. The customer's own copy of the list is the description that went |
| The list of organizations that receive each kind of release | You keep the list. A transfer record names the people who asked for, read, and approved a move, and not the organization that received it |
| The team lead's approval of an engineering release or a patch | The kit records the promotion decision and the scan exception, and no other approval of a release |
| The marking that says which partner may receive a release | Your release authority keeps it |
| A check of the release as built against its documents | Done by hand |
| A check that each database change has a change behind it | A database change is a Feature with no customer change request number, which the product owner approves. Its script is in the repository, and its pull request is judged like other commits. A change made by hand on a database is outside the kit's record |
| The trace from requirements to code and tests for the release | ATC's reports in the evidence store |
| An update of commercial media alone, with no tag | The media commands need a tag, so such an update has no media record |
| The notice of commercial products in a release whose support ends soon | `cm service support` covers the shared services the team runs, and not the products inside a release |

## Commands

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
| `cm release sbom <tag> --compare <earlier-tag>`, `--check`, or `--media` | Compares the bill of materials with the earlier release's, the CMDB, or the media |
| `cm release status <tag>` | Shows the release's scans, media, bill of materials, and promotion |
| `cm release design <tag> --database <database> --side designed\|delivered` | Reads one side of a database's design and keeps it for the release |
| `cm release design-check <tag> --database <database>` | Compares the design database with the delivered database |
| `cm release design-audit <tag> --database <database>` | Credits each change of a release's database design to the change that asked for it |

[Tag A Release](../Tasks/Tag-A-Release.md) and [Load And Audit A Release](../Tasks/Load-And-Audit-A-Release.md) have the steps from the tag to the audit. [Record And Verify Media](../Tasks/Record-And-Verify-Media.md) has the steps for the media. [Record Scan Results And The Promotion Decision](../Tasks/Record-Scan-Results-And-The-Promotion-Decision.md) has the steps for the scans and the decision. [Reports](../Reference/Reports.md) explains the columns. [Release Files](../Reference/Release-Files.md) shows the layout of the scans sheet.

## Records

Release owns the records of its audits, of its media and its software bill of materials, and of its database design readings and findings. It also owns the records of the scan results, and of the scan exception and the promotion decision. It owns the evidence files whose names start with `release-audit-`, `design-check-`, or `design-audit-`, and the report files whose names start with `release-contents-`. Record owns the tag and tag commit records, since its loader writes them. [Records](../Reference/Records.md) lists the fields. [Exchanges](../Reference/Exchanges.md) says who tags a release and who receives the audit.
