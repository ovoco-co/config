# Document

Document keeps the register of controlled document revisions, their reviews, and the deliverable submissions. The records owner runs the register and the reviews, and the data manager runs the submissions. Document reads files you give it and sends no request to the server.

## Behavior

A controlled document has an identifier, and an approved revision of it is registered once. The records owner keeps a sheet with one row for an approved revision. The row names the file of that revision in the library. The register command loads the sheet and writes a revision with a SHA-256 checksum of its file. A checksum is a short value worked out from a file's contents, so a changed file gives another value.

A registered revision stays as it was registered. Where a later sheet gives a registered revision another file or another approval, the report names it and the stored row stays. The verify command works out the checksum of each registered file again and says whether the file is intact, altered, or missing.

The reviews command loads a sheet with one row for a review. The row names the reviewer and the day. It gives the count of comments the reviewer made and the count still open. The list command shows the registered revisions with their reviews. It flags a revision with no review, and one where a reviewer's latest review has a comment still open.

The data manager keeps a sheet with one row for a deliverable due, with the government's decision once it comes. The submissions command makes the store equal to that sheet. The CDRL list comes from CMDB-kit's exchange, which writes the CDRLs of every contract into it. A CDRL is told apart from another by its contract, delivery order, and number, so two contracts can each have an `A001`. Once the list is loaded, the submissions command matches each deliverable to its CDRL, and skips a deliverable not on the list or on more than one contract where the row does not say which. The deliveries command gives a deliverable a status, and exits 1 when one is overdue or its latest submission was disapproved. It lists the contract the settings file names, or every contract.

The bundle command builds one file with the source and its history as of a release tag, for delivery with the release. It has Git write and verify the file, and it records the file's checksum.

## Commands

| Command | Result |
| --- | --- |
| `cm document register <revisions-file>` | Registers the approved revisions in a sheet, with a checksum of each file |
| `cm document verify` | Checks each registered file against its checksum |
| `cm document reviews <reviews-file>` | Loads the reviews in a sheet |
| `cm document list` | Lists the registered revisions with the state of their reviews |
| `cm document cdrls <cdrls-file>` | Loads the CDRL list CMDB-kit's exchange writes |
| `cm document submissions <submissions-file>` | Loads the sheet of deliverables due and submitted |
| `cm document deliveries` | Prints the status of each deliverable of a contract, or of every contract |
| `cm document bundle <tag>` | Builds a Git bundle of a release tag for delivery |
| `cm document bundles` | Lists the bundles and checks each file |

The steps are on [Register A Document Revision](../Tasks/Register-A-Document-Revision.md), [Record A Document Review](../Tasks/Record-A-Document-Review.md), [Record A Deliverable Submission](../Tasks/Record-A-Deliverable-Submission.md), and [Build The Delivery Bundle](../Tasks/Build-The-Delivery-Bundle.md). [Document Files](../Reference/Document-Files.md) shows the layout of the sheets.

## Records

Document owns the document revision, document review, submission, and delivery bundle records, and the report files under `output/reports` whose names start with `document-deliveries-`. [Records](../Reference/Records.md) lists the fields. [Exchanges](../Reference/Exchanges.md) says who approves a revision and who takes the delivery status.
