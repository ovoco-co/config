# Releases

A release is a build you ship, marked in the repository by a tag. This page says how the kit reads a tag as a release, how it finds the release before it, and what a release adds. It also lists the kinds of release you can ship and the order of work for one. It assumes you know tags in Git. The commands are on [Release](../Overviews/Release.md).

## Tag

The build engineers tag the commit a release is built from. The kit loads the tag with the commit it marks and the commits it reaches. A commit is reached by a tag when it is the marked commit or comes before it in history.

A tag stays on its commit. The tag load names a tag that moved to another commit, since a release that changes after its audit is not the release that was audited.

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

## Tag Forms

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

A rebuild of a release gets the next build number and a tag of its own. The first tag stays on its commit.

A partner release keeps the version of the release it is built from, and names the partner after it, in the partner's three-letter country code. Rolling a digit of the version for a partner would leave a version with no change of its own, and a gap in the numbers that makes upgrades hard to follow. A partner release often has the same code as the release it is built from, with other data. Its tag then marks the same commit as that release's tag, and the kit judges both on the same commits, as Earlier Release gives. The media of each is recorded apart, so a copy of one cannot pass the check of the other.

## Release Type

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

The post and final releases share the `Formal` line, and the version in the tag's name tells a person which of the two a tag marks. The `Maintenance` line is above the `Formal` line, since a maintenance tag fits both patterns and the line nearer the top decides. `cm release list` shows the type of each tag under `Type`, and exits 1 when a tag fits no line, which is how a mistyped tag is caught.

## Earlier Release

The kit works out the release before a release from history. It looks at the tags whose marked commit this release's tag reaches. Among them it takes the one that reaches the most commits, which is the nearest. It passes over a tag on the same commit as this release's tag, since such a tag reaches the same commits and is no earlier release. You can name another earlier release with `--since`. The kit accepts a tag on the same commit there; the release then adds no commits, and the audit prints `(no rows)` and passes with `commits 0`.

A release with no tag before it in its history is compared with the start of the repository.

The kit takes the nearest tag whatever its type. A formal release tagged after an engineering release is compared with that engineering release. To see what a formal release adds since the formal release before it, name that release with `--since` on the contents, audit, findings, and component list check commands.

## Added Commits

What a release adds is the commits its tag reaches that the earlier release's tag does not. The contents command lists the changes those commits were made for. The audit command gives each of those commits a status.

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
| Make the zip of the media, write the hash file, make the copies, and check each copy before it ships | Configuration management lead | [Record And Verify Media](../Tasks/Record-And-Verify-Media.md) |
| Build the bundle with the source and its history, where the release is delivered with its source. It goes beside the media folder, not in it | Configuration management lead | [Build The Delivery Bundle](../Tasks/Build-The-Delivery-Bundle.md) |
| Move the zip of the media with its hash file, the bundle where there is one, and the release's reports to the network they ship from, with a record on both networks. The release's reports are the reports in `output/reports` with the release's tag in their file names, which are the release contents and the trace reports the configuration management lead produced for that tag | Requester, data transfer agent, and the person who receives the media | [Request And Record A Transfer](../Tasks/Request-And-Record-A-Transfer.md) |
| Record the documents submitted with the release | Data manager | [Record A Deliverable Submission](../Tasks/Record-A-Deliverable-Submission.md) |
| Record the customer's decision to promote the release. The kit refuses it until the baseline is confirmed | Configuration management lead | [Record Scan Results And The Promotion Decision](../Tasks/Record-Scan-Results-And-The-Promotion-Decision.md) |
| Record which release and updates each site system should run | Configuration management lead | [Record What A Site Should Run](../Tasks/Record-What-A-Site-Should-Run.md) |
| Load the installs the sites report, and list the site systems that differ | Configuration management lead | [Load Install Reports And Run The Site Comparison](../Tasks/Load-Install-Reports-And-Run-The-Site-Comparison.md) |

[Baselines And Audits](Baselines-And-Audits.md) lists, under Release Readiness, what each check has to read before a release ships.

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
