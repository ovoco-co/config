# Document Files

The Document module reads the sheets below. Each is a CSV file, which a spreadsheet program saves with Save As. In Excel, choose the type `CSV (Comma delimited)` or `CSV UTF-8`. The columns need commas between them. The first row has the column names, in any order. A date is written as year, month, and day with hyphens, as in `2026-10-01`.

## Revisions Sheet

`cm document register` reads this sheet. It has one row for an approved revision.

```text
Document,Title,Revision,Approved On,Approved By,File
SRS-1,Software Requirements Specification,B,2026-10-01,L. Corvin,library/SRS-1-B.pdf
```

| Column | Contents |
| --- | --- |
| `Document` | The document's identifier |
| `Title` | The document's title |
| `Revision` | The revision, as the document names it |
| `Approved On` | The day the revision was approved |
| `Approved By` | The person who approved it |
| `File` | The path of the revision's file in the library. A path that starts at a folder name, in place of a drive or a root, is read from the folder the sheet is in |

The kit skips a row with a blank cell, a date written another way, or a file that is missing. A sheet with a skipped row still has its other rows written, and the load exits 1. A registered revision keeps the title it was registered with.

## Reviews Sheet

`cm document reviews` reads this sheet. It has one row for a review of a revision by one reviewer.

```text
Document,Revision,Reviewer,Reviewed On,Comments,Open
SRS-1,B,R. Diaz,2026-09-25,3,0
```

| Column | Contents |
| --- | --- |
| `Document` | The document's identifier |
| `Revision` | The revision reviewed |
| `Reviewer` | The reviewer |
| `Reviewed On` | The day of the review |
| `Comments` | The count of comments the reviewer made |
| `Open` | The count of those comments still waiting for a disposition |

The kit skips a row with a blank cell, a date written another way, a count other than a whole number, or more open comments than comments. A sheet with a skipped row still has its other rows written, and the load exits 1. The kit knows a review by its document, revision, reviewer, and day. A row for a review the store has, with other counts, replaces the stored counts. A row with a later day is a review of its own, such as the row you add when a reviewer's open comments close. The `Reviewers` column of `cm document list` counts that reviewer once. The kit matches a reviewer's name exactly, so spell it the same way in each row.

## Submissions Sheet

`cm document submissions` reads this sheet. It has one row for a deliverable due.

```text
Deliverable,Document,Revision,Due,Submitted,Letter,Tracking,Decision,Decided,Contract,Delivery Order
A001,SRS-1,B,2026-10-05,2026-10-04,L-10,T-4471,approved with comments,2026-10-12,FAKE-21G0001,
A001,MIN-7,A,2026-11-05,,,,,,FAKE-26D2047,
A003,STP-3,A,2026-10-20,,,,,,,
```

| Column | Contents |
| --- | --- |
| `Deliverable` | The deliverable's identifier in the contract, the CDRL's number such as `A001` |
| `Document` | The identifier of the document delivered |
| `Revision` | The revision delivered |
| `Due` | The day the deliverable is due |
| `Submitted` | The day it was submitted. Leave it blank until then |
| `Letter` | The letter it was submitted under |
| `Tracking` | The tracking number of the submission |
| `Decision` | The government's decision, which is `approved`, `approved with comments`, or `disapproved`. Leave it blank until the decision comes. The column is optional |
| `Decided` | The day of the decision. The column is optional |
| `Decision Letter` | The number of the government's letter that gives the decision. Leave it blank until the decision comes. The column is optional |
| `Contract` | The contract the deliverable is on. Fill it where the deliverable's number is on more than one contract. Where you fill it, the kit checks it against the CDRL list. The column is optional |
| `Delivery Order` | The delivery order the deliverable is on. Fill it where the number is on more than one order of the contract. Where you fill it, the kit checks it against the CDRL list. The column is optional |

The kit skips a row with a blank `Deliverable`, `Document`, `Revision`, or `Due`. It skips a row that repeats a row above it in its deliverable and due day, on the same contract and delivery order. It also skips a row whose `Due`, `Submitted`, or `Decided` day is written another way. It skips a decision on a row whose `Submitted` day is blank, a `Decided` day on a row whose `Decision` is blank, a `Decided` day before the `Submitted` day, and a decision other than the three.

Once the CDRL list is loaded, the kit finds each row's CDRL by its number, and by the contract and delivery order where the row gives them. A row whose number is on one CDRL of the list takes that CDRL's contract and delivery order, so you can leave `Contract` and `Delivery Order` blank for it. The kit skips a row whose number differs from each CDRL number on the list. It also skips a row whose number is on more than one contract or delivery order, where the row does not say which, and names each contract and order the number is on.

A sheet with a skipped row is not loaded. The kit names the row, shows `Nothing written: correct the skipped rows and load the sheet again`, and leaves the store as it was. A dry run shows `A real run would write nothing: correct the skipped rows first` in its place.

## CDRL Sheet

`cm document cdrls` reads this sheet. The CMDB module's exchange writes it from the CDRL records, as `cdrls.csv`. The data manager loads it. See Deliverables on [Documents](../User-Guide/cm-kit/Documents.md). It has one row for a CDRL. It lists the CDRLs of each contract, whether the contract is open or closed.

```text
CDRL,Title,DID,Contract,Delivery Order,Direction,CLIN,Charge Code,DID Revision
A001,Report Record of Meeting Minutes,DI-ADMN-81505,FAKE-21G0001,FAKE-25F0001,Owed,0002,FAKE.21G0001.FAKE-25F0001.0002.CM,
A003,Software Requirements Specification,DI-IPSC-81433A,FAKE-21G0001,FAKE-25F0001,Owed,0002,FAKE.21G0001.FAKE-25F0001.0002.CM,A
A001,Report Record of Meeting Minutes,DI-ADMN-81505,FAKE-26D2047,FAKE-26F0001,Owed,0002,FAKE.26D2047.26F0001.0002.CM,
```

| Column | Contents |
| --- | --- |
| `CDRL` | The CDRL's number, such as `A001`. The submissions sheet's `Deliverable` names it |
| `Title` | The deliverable's title |
| `DID` | The data item description it is prepared to. The column is optional |
| `Contract` | The contract number. The column is optional |
| `Delivery Order` | The delivery order under the contract. The column is optional |
| `Direction` | Whether the deliverable is owed or received. The column is optional |
| `CLIN` | The contract line item the deliverable is priced under. The column is optional |
| `Charge Code` | The charge code the deliverable's work is charged to. The column is optional |
| `DID Revision` | The revision of the data item description. The column is optional |

The kit tells one CDRL from another by its contract, delivery order, and number together, so two contracts can each have an `A001`. It matches each of the three with capitals and outer spaces set aside. It skips a row whose `CDRL` is blank, and a row that repeats the contract, delivery order, and number of a row above it. A sheet with a skipped row is not loaded, and the kit shows the lines the Submissions Sheet section gives for one.
