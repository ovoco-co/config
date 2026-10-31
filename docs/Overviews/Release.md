# Release

Release treats each tag in the store as a release. It lists them, lists the changes a release installs, and audits a release before it ships. The configuration management lead runs it after the build engineers tag a release. [Releases](../Concepts/Releases.md) explains how the kit reads a tag.

## Behavior

Record's tag load reads the tags from the server. For a tag it writes the commit the tag marks, with the person who tagged it and the time. It also writes the commits the tag reaches, which are the marked commit and the commits before it in history. The load report lists a tag under `Moved tags` where it marks another commit than the one the store has, and where it moved from one repository the settings file names to another. The kit replaces such a tag's row and its commits. [Settings File](../Reference/Settings-File.md) says under Code Repositories Section how the load treats a tag of a repository the settings file does not name. The report lists a tag absent from the server once, under `Absent from the server`, and the kit deletes it from the store. The load exits 1 for a moved tag and for an absent one.

The list command prints one row for a tag, with its release type and the release before it. The release type comes from the tag's name, by the tag forms your settings file states. Where the settings file states forms and a tag fits none of them, the command exits 1, which is how a mistyped tag is caught.

The contents command lists the changes a release installs. It takes the commits the release's tag reaches that the earlier release's tag does not. It lists the change behind those commits, with its change request, its state, and its approval.

The audit command judges those same commits with Change's rule and prints the status of each. It exits 1 when a commit on the branch has a status that does not pass. [Reports](../Reference/Reports.md) lists the statuses under Branch List. It writes an evidence file and a release audit record, so the result stays with the release.

The media command records the files of a release's media with a hash of each, and the verify command checks a copy against that record. The scans command loads the count of findings each scan tool reported, from a sheet a person fills in or from the tool's own SARIF file. The exception and promote commands record a named person's exception to those findings and the decision to promote the release. The status command shows the three together, and exits 1 while the scans block the release. With the `evidence_store` line of the `atc` section in the settings file, the status command also shows the result of the ATC run of the commit the release is built from, and exits 1 when that run failed.

The bill of materials command, `cm release sbom`, records the software bill of materials the release's media build wrote, from the build or from the file, with its packages, its files, and their hashes, and the security advisories it gives. It compares the packages with the earlier release's and with the CMDB's components and supplied products, and the files with the media record. [Record The Software Bill Of Materials](../Tasks/Record-The-Software-Bill-Of-Materials.md) gives the steps.

The design command reads the design of a database at a release from SQL Server's own list of the database's objects, and keeps it in the store. It reads one side at a time, the design database or the delivered database, as the settings file's `designs` section names them. The design check command compares the two readings of a release, keeps each difference as a finding of the release, and exits 1 when they differ, which means the Database Design Description describes another database than the one that ships. [Read And Compare The Database Designs](../Tasks/Read-And-Compare-The-Database-Designs.md) gives the steps.

The design audit command compares the delivered database's readings at a release and at the release before. It reads the database scripts of each commit the release audit judges for the release, and credits each difference to the change of the commit whose script asked for it. It keeps each difference no script asked for, and each request the design does not show, as a finding of the release, and exits 1 for either. [Audit The Database Design Of A Release](../Tasks/Audit-The-Database-Design-Of-A-Release.md) gives the steps.

The release commands read the tags in the store. The tag load writes them from each repository the settings file names. A repository taken out of the settings file keeps the tags it had, so `cm release list` still lists them, and the audit of one of them is refused. The audit judges a release on the integration branch of the repository its tag is in. It refuses, with exit 2, a tag whose repository the settings file does not name, and a tag whose branch has no commit in the store. [Settings File](../Reference/Settings-File.md) says under Code Repositories Section what the audit reads for that branch, and [Reports](../Reference/Reports.md) says under Release Audit how its report names the repository.

## Commands

| Command | Result |
| --- | --- |
| `cm record load tags` | Loads each repository's tags and the commits each reaches |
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
