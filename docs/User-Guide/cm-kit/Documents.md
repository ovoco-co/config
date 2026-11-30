# Documents

Document keeps the register of controlled document revisions, their reviews, and the deliverable submissions. The records owner runs the register and the reviews, and the data manager runs the submissions. Document reads the files you give it, and works on this computer alone.

## Before You Begin

- A terminal in the workspace folder, where the kits' commands run. See New Terminal on [Workspaces](../../Installation/Workspaces.md).
- The kit installed on your computer, with its commands in your terminal. [Kits](../../Installation/Kits.md) shows both, and the configuration management lead can do the install with you. Your profile gives each terminal you open the kit's commands. See Kit Commands on [Kits](../../Installation/Kits.md).
- The one workspace folder, which the configuration management lead tells you the place of. Go to it with `cd` and the folder's path before you run a command. One Store For A Network under Record Store on [Concepts](Concepts.md) says why each person works in the same folder. Shared Folder under Record Store says how far such a folder on a shared drive was tried.
- These commands run with the settings file alone where it is a single file. In the app's workspace, they need a token with Code (Read), to read the repositories' settings. See Scopes on [Tokens](../../Installation/Tokens.md).

## Document Control

### Behavior

A controlled document has an identifier, and an approved revision of it is registered once. The records owner keeps a sheet with one row for an approved revision. The row names the file of that revision in the library. A checksum is a short value worked out from a file's contents, so a changed file gives another value.

- The register command loads the sheet and writes a revision with a SHA-256 checksum of its file. A registered revision stays as it was registered. A sheet loaded after that can give a registered revision another file or another approval. The report names it, and the stored row stays.
- The verify command works out the checksum of each registered file again and says whether the file is intact, altered, or missing.
- The reviews command loads a sheet with one row for a review. The row names the reviewer and the day. It gives the count of comments the reviewer made and the count still open.
- The list command shows the registered revisions with their reviews. It flags a revision still to be reviewed, and one where a reviewer's latest review has a comment still open.
- The CDRLs command loads the CDRL list, which the CMDB module's exchange writes with the CDRLs of every contract. A CDRL is told apart from another by its contract, delivery order, and number, so two contracts can each have an `A001`.
- The data manager keeps a sheet with one row for a deliverable due, with the government's decision once it comes. The submissions command makes the store equal to that sheet. Once the CDRL list is loaded, it matches each deliverable to its CDRL, and skips a deliverable not on the list or on more than one contract where the row does not say which.
- The deliveries command gives a deliverable a status, and exits 1 when one is overdue or its latest submission was disapproved. It lists the contract the settings file names, or every contract.
- The bundle command builds one file with the source and its history as of a release tag, for delivery with the release. It has Git write and verify the file, and it records the file's checksum.
- The bundles command lists the bundles and checks each file against its recorded checksum.

### Commands

| Command | Result |
| --- | --- |
| `cm document register <revisions-file>` | Registers the approved revisions in a sheet, with a checksum of each file |
| `cm document verify` | Checks each registered file against its checksum |
| `cm document reviews <reviews-file>` | Loads the reviews in a sheet |
| `cm document list` | Lists the registered revisions with the state of their reviews |
| `cm document cdrls <cdrls-file>` | Loads the CDRL list the CMDB module's exchange writes |
| `cm document submissions <submissions-file>` | Loads the sheet of deliverables due and submitted |
| `cm document deliveries` | Shows the status of each deliverable of a contract, or of every contract |
| `cm document bundle <tag> --repository <clone-folder>` | Builds a Git bundle of a release tag for delivery |
| `cm document bundles` | Lists the bundles and checks each file |

The steps are under Document Revision, Deliverables, and Delivery Bundle on [Release Delivery](Release-Delivery.md). [Document Files](../../Reference/Document-Files.md) shows the layout of the sheets.

### Records

Document owns the document revision, document review, submission, and delivery bundle records, and the report files under `output/reports` whose names start with `document-deliveries-`. [Records](../../Reference/Records.md) lists the fields. [Exchanges](../../Reference/Exchanges.md) says who approves a revision and who takes the delivery status.

## Document Revision

Register an approved revision of a controlled document, so the kit keeps a checksum of its file. The records owner does this when a revision is approved and its file is in the library. Document Control describes the module, and [Document Files](../../Reference/Document-Files.md) shows the sheet's layout.

This section needs the following.

- The approved revision's file in the library, in a folder this computer can read.
- The revisions sheet, `document-revisions.csv`, from the configuration management lead, who writes it with the CMDB module's `cm cmdb exchange write` from the configuration items. The sheet has a revision once the CMDB records the revision, its publish date, and where its file is in the library. For a revision the sheet lacks, give the lead those three. Where the team keeps its records outside the CMDB module, you need a spreadsheet program to keep a sheet of your own in.

### Revisions Sheet

Take the sheet from the folder the exchange wrote it in. Where the team keeps its records outside the CMDB module, add a row for the revision to a sheet of your own, and save the sheet as a CSV file. The first row of the sheet has the column names below. To start the sheet, make a spreadsheet with that first row.

```text
Document,Title,Revision,Approved On,Approved By,File
SRS-1,Software Requirements Specification,B,2026-10-01,L. Corvin,library/SRS-1-B.pdf
```

Write the date as year, month, and day with hyphens. Format the date column as text in the spreadsheet, since a spreadsheet program rewrites a date in its own way when it saves. In the `File` column, give the path of the revision's file. A path that starts at a folder name, in place of a drive or a root, is read from the folder the CSV file is in.

### Dry Run

Load the sheet as a dry run. `<revisions-file>` is the path of the CSV file.

PowerShell:

```powershell
cm document register <revisions-file> --dry-run
```

Git Bash:

```bash
cm document register <revisions-file> --dry-run
```

The kit shows a report with the line `Dry run: nothing written`. The `New` line counts the revisions the store lacks. The `Skipped` line reads `none`, or names a row by its line number with the reason.

### Load

Load the sheet.

PowerShell:

```powershell
cm document register <revisions-file>
```

Git Bash:

```bash
cm document register <revisions-file>
```

The kit shows the report again, with the line `Dry run: nothing written` left out. It has read each added revision's file and kept its checksum.

### Library Copies

Check the library copies.

PowerShell:

```powershell
cm document verify
```

Git Bash:

```bash
cm document verify
```

The kit shows one row for a registered revision, with `intact` in the `Result` column.

Load the sheet again. The `New` line reads 0, the `Already registered` line counts the revisions, and the `Changed` line reads `none`.

The register keeps the full path of each file. Run `cm document verify` on a computer that reaches the library by that same path. Where the library moves to another folder or drive, each file reads `missing`. Write the files' paths in the sheet and load it again. The kit checks that each file is the one registered, takes the path, and names the revision on the report's `Moved` line.

`cm document verify` exits 0 when each file reads `intact`. Run it before a delivery and before an audit. It exits 1 when a file reads `altered` or `missing`.

A revision stays registered once loaded. So a revision you registered from a sheet of your own stays registered when the exchange's sheet is loaded and lacks it. Where the exchange's sheet gives another approval day or approver for that revision, the load keeps the row you registered and names the revision on its `Changed` line with `(approval)`. Give the configuration management lead the approval day and approver you registered, so the CMDB matches the register.

### Reviews

Load the reviews of document revisions, and list the revisions with the state of their reviews. The records owner does this after a review closes in your review tool. Document Control describes the module, and [Document Files](../../Reference/Document-Files.md) shows the sheet's layout.

This section needs the following.

- The review's figures from the review tool. You need the reviewer and the day, the count of comments the reviewer made, and the count still waiting for a disposition.

### Reviews Sheet

Add a row for the review to the reviews sheet, and save the sheet as a CSV file. The first row of the sheet has these column names.

```text
Document,Revision,Reviewer,Reviewed On,Comments,Open
SRS-1,B,R. Diaz,2026-09-25,3,0
```

Add a row for the day a reviewer's open comments close, with the count open on that day. Leave the row before it as it is. To correct a count that was typed wrong, change it in the row and load the sheet again. The report names the review on its `Corrected` line.

### Reviews Load

Load the sheet. `<reviews-file>` is the path of the CSV file. A review of a revision that is not registered yet is kept, and shows in the list once the revision is registered.

PowerShell:

```powershell
cm document reviews <reviews-file>
```

Git Bash:

```bash
cm document reviews <reviews-file>
```

The kit shows a report. The `New` line counts the reviews it wrote, and the `Already loaded` line counts the ones it had.

### Revisions And Their Reviews

List the revisions.

PowerShell:

```powershell
cm document list
```

Git Bash:

```bash
cm document list
```

The kit shows one row for a registered revision, with the count of its reviewers, the comments still open, and the review state. The `Reviewers` column counts the people who reviewed the revision. A reviewer with several rows counts once, so a revision with two reviewers reads `2`. The `Open comments` and `Review state` columns give the state of the review.

A revision whose reviews are complete reads `reviewed` in the `Review state` column. `cm document list` exits 0 when each row reads `reviewed`, and 1 when a row has one of the states in this table.

| Review state | Meaning | Next action |
| --- | --- | --- |
| `no review` | The store lacks a review of the revision | Load its reviews |
| `open comments` | A reviewer's latest review has a comment still waiting for a disposition | Have the author and the reviewer close the comment, then add a row for that day |

To list the latest revision of each document alone, add `--latest`.

PowerShell:

```powershell
cm document list --latest
```

Git Bash:

```bash
cm document list --latest
```

## Deliverables

Load the sheet of deliverables due and submitted, with the government's decision on each, and show the status of each. The data manager does this when a deliverable is submitted, when the government's decision on one arrives, and before the monthly status report. Document Control describes the module, and [Document Files](../../Reference/Document-Files.md) shows the sheet's layout.

This section needs the following.

- The submissions sheet, with a row for each deliverable due.
- The CDRL sheet, `cdrls.csv`, from the configuration management lead, who writes it with the CMDB module's `cm cmdb exchange write`. The steps work before the sheet arrives, and the kit checks the deliverables against the CDRL list once it is loaded. Until then a deliverable has the contract its row's `Contract` cell gives, and a deliverable whose `Contract` cell is blank is listed only with `--contract all` when the settings file names a contract under `[document]`.

### CDRL List

Load the CDRL list, the first time and each time the configuration management lead gives you an updated `cdrls.csv`. `<cdrls-file>` is its path.

PowerShell:

```powershell
cm document cdrls <cdrls-file>
```

Git Bash:

```bash
cm document cdrls <cdrls-file>
```

The `Kept` line counts the CDRLs of every contract, and the `Skipped` line reads `none`.

### Submissions Sheet

In the submissions sheet, fill in the `Submitted`, `Letter`, and `Tracking` cells of the deliverable you submitted. `Letter` is your letter that sent the deliverable. When the government's letter on it arrives, fill in `Decision` with `approved`, `approved with comments`, or `disapproved`, `Decided` with the day of that letter, and `Decision Letter` with the number of the government's letter. Save the sheet as a CSV file. The first row of the sheet has these column names.

```text
Deliverable,Document,Revision,Due,Submitted,Letter,Tracking,Decision,Decided,Decision Letter,Contract,Delivery Order
A001,SRS-1,B,2026-10-05,2026-10-04,L-10,T-4471,approved with comments,2026-10-12,G-221,<contract>,
```

`<contract>` is the contract number the CDRL sheet's `Contract` column gives. You can fill `Contract` and `Delivery Order` on every row, and the kit checks each against the CDRL list. The kit needs `Contract` where the deliverable's number is on more than one contract in the list, and `Delivery Order` where it is on more than one order of that contract. Where the number is on one CDRL, you can leave both blank, and the kit takes the contract and order from the list.

For a disapproved deliverable, keep its row, and add a row for the same deliverable with its next due day. The reports read that added row.

### Submissions Load

Load the sheet. `<submissions-file>` is the path of the CSV file.

PowerShell:

```powershell
cm document submissions <submissions-file>
```

Git Bash:

```bash
cm document submissions <submissions-file>
```

The kit shows a report. The `CDRL list` line gives the count of CDRLs each deliverable was checked against. The `Kept` line counts the rows now in the store, and the `Skipped` line reads `none`.

### Delivery Status

Print the delivery status of the contract the settings file names under `[document]`, or of every contract when the section leaves the contract out.

PowerShell:

```powershell
cm document deliveries
```

Git Bash:

```bash
cm document deliveries
```

The first line gives the time of the load, and the second line, `Contract:`, the contract the report lists or `all`. The table has one row for a deliverable, in order of due day, with its contract and delivery order beside it, and with the government's decision and its status in the last columns. The last line gives the path of the CSV file the kit wrote.

To list one contract's deliverables, add `--contract <contract>`, and to list every contract's, add `--contract all`.

PowerShell:

```powershell
cm document deliveries --contract all
```

Git Bash:

```bash
cm document deliveries --contract all
```

The row of the deliverable you submitted reads `submitted`, or `late` where the submission came after the due day. `cm document deliveries` exits 1 when a row reads `overdue`, or when a deliverable's latest row reads `disapproved` in the `Decision` column. A submitted row whose `Decision` cell is blank reads `awaiting`.

| Status | Meaning |
| --- | --- |
| `submitted` | Submitted on or before its due day |
| `late` | Submitted after its due day |
| `due` | Awaiting submission, and due on the day of the load or later |
| `overdue` | Awaiting submission, and its due day is past |

The `Registered` column reads `yes` where the revision delivered is in the register, and `no` otherwise. For a `no` on a submitted row, register the revision. See Document Revision.

The sheet is the whole record of the deliverables. A row you delete from the sheet leaves the store at the next load. A sheet with a skipped row, or with its header row alone, is not loaded. The kit shows `Nothing written` and leaves the store as it was.

The kit works out `due` and `overdue` against the day the sheet was last loaded, by this computer's own clock, so load the sheet on the day you read the status. The `As of` line shows the load's time in UTC, then the day on this computer's clock that the statuses go by. After an evening load the UTC time can show the next day's date while that day is still today, so a deliverable due today reads `due`.

### Evidence Behind A Deliverable

Gather the facts that show one deliverable is ready. The kit checks whether it was submitted, whether the revision it delivers is registered and its library copy intact, and whether that revision was reviewed. It also checks that the deliverable is a CDRL on the list of its contract. The data manager or the configuration management lead does this before a deliverable is submitted and when a reader asks what stands behind one. Status Reports on [Reports](Reports.md) describes the reports, and Document Control describes the records this one reads.

This section needs the following.

- The revisions sheet, the reviews sheet, and the submissions sheet, loaded. Document Revision and Deliverables cover them.
- The deliverable's identifier, as the submissions sheet spells it, and its contract where the identifier is on more than one contract. The CDRL sheet's `Contract` column gives the contract number.
- The CDRL list, loaded. Until it is, the `CDRL` row reads `not checked`.

### Evidence

Assemble the evidence. `<deliverable>` is the deliverable's identifier.

PowerShell:

```powershell
cm status evidence <deliverable>
```

Git Bash:

```bash
cm status evidence <deliverable>
```

The kit reads the deliverable on the contract the settings file names under `[document]`, or on any contract when the section leaves the contract out. The first line reads `Deliverable` and the identifier, with its contract and delivery order where the submission has them. It ends with the time of the submissions load, in UTC. The `Submission` row judges a due day against the day of that load on this computer's clock. Where the computer is not on UTC, the date in the first line can be a day off from that day. The table has one row for each piece of the evidence, with its state and a detail. The table under Evidence File lists the rows. The last line reads `Evidence:`, then the path of the file the kit wrote.

For a deliverable on another contract, add `--contract <contract>`, where `<contract>` is that contract's number.

PowerShell:

```powershell
cm status evidence <deliverable> --contract <contract>
```

Git Bash:

```bash
cm status evidence <deliverable> --contract <contract>
```

### Gaps

Where a row shows a gap, close it with the task the table under Evidence File names, and assemble the evidence again.

### Evidence File

Keep the evidence file with the deliverable's records. It has the same rows, the checksum of the revision's file, and the time it was assembled.

`cm status evidence` exits 0 when each row reads a state outside the gaps the table lists, and 1 otherwise.

| Row | State that is a gap | Task that closes it |
| --- | --- | --- |
| `Submission` | `overdue` | Deliverables, once the deliverable is submitted |
| `Decision` | `disapproved` | Submit the deliverable again, and add a row for its next due day. |
| `Revision` | `not registered` | Document Revision |
| `Library copy` | `altered` or `missing` | Restore the registered file. Document Revision. |
| `Reviews` | `no review` or `open comments` | Document Revision |
| `CDRL` | `not listed` | Where the CDRL list was loaded after the submissions sheet, load the submissions sheet again, so each deliverable takes its contract from the list. Otherwise correct the deliverable's contract in the submissions sheet and load it again, or ask the configuration management lead to add the CDRL to the CMDB and give you an updated `cdrls.csv` |

A `Submission` row that reads `due` is on course. It means the deliverable awaits submission and its due day has not passed. A `Decision` row that reads `awaiting` is on course too. The government has the deliverable and has not decided. A `CDRL` row that reads `not checked` waits for the CDRL list, since the store lacks a list to check against.

A row's state is blank until the kit has a thing to check, and a blank row is on course. The `Decision` row is blank until the deliverable is submitted, and the `Library copy` row is blank until the revision is registered. Where there is a gap, it is in a row that has a state, such as the `Revision` row's `not registered`.

Where a deliverable has more than one due day on the sheet, the kit reports the row with the latest.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `cm: command not found`, or `cm is not recognized` in PowerShell | This terminal lacks the kit's commands | Load your profile. See Kit Commands on [Kits](../../Installation/Kits.md). |
| `No settings file` | The terminal is in another folder than the workspace folder | Go to the workspace folder |
| `Skipped: line 3 (no file <path>)` | The `File` cell names a file that is absent | Put the file in the library, or correct the path |
| `Skipped: line 3 (date 10/01/2026 is not year-month-day)` | The date is written another way | Write it as `2026-10-01` |
| `Changed:` names a revision with `(file)` | The file's contents differ from when the revision was registered | Restore the registered file. Where the document was revised, register it as the next revision |
| `Changed:` names a revision with `(approval)` | The sheet gives another approval day or approver than the registered row | The registered row stays. Correct a sheet of your own. For the exchange's sheet, give the configuration management lead the registered approval day and approver, for the CMDB |
| `altered` or `missing` from `cm document verify` | The library copy was edited, moved, or deleted | Restore the registered file from a backup, and find who changed it |
| `Skipped: line 2 (Comments four is not a whole number)` | A count is written in words or left with a sign | Write the count as a number |
| `Skipped: line 3 (more open than comments)` | The `Open` cell is larger than the `Comments` cell | Correct the counts |
| `<reviews-file> has no Reviewer column`, or another column | The first row of the sheet lacks that column name | Add the column name |
| `No submissions load has run; run cm document submissions <file>` | The sheet has not been loaded | Load the sheet |
| `Skipped: line 4 (date 5 Oct is not year-month-day)` | A date is written another way | Write it as `2026-10-05` |
| `Skipped: line 6 (A001 due 2026-10-05 is on line 2 already)`, or `A001 of <contract> <order> due ...` where the deliverable has a contract | A second row names the same deliverable and due day, on the same contract and delivery order | Delete one of the rows |
| `Skipped: line 2 (A001 is on the CDRL list under <contract> <order> and <contract> <order>; give its Contract and Delivery Order)` | The deliverable's number is on more than one contract or delivery order, and the row does not say which | Fill the row's `Contract`, and its `Delivery Order` where the number is on two orders of one contract |
| `Skipped: line 2 (A001 of <contract> is not on the CDRL list)` | The CDRL list lacks a CDRL of that number on the row's contract | Correct the contract or the number |
| `Skipped: line 3 (A0O3 is not on the CDRL list)` | The deliverable is mistyped, or the CDRL is not yet in the CMDB | Correct the number. For a CDRL the CMDB lacks, ask the configuration management lead to add it and give you an updated `cdrls.csv` |
| `Skipped: line 2 (a decision with no Submitted day)` | A decision is filled in before the submission | Fill in `Submitted`, or clear `Decision` |
| `Skipped: line 2 (a Decision Letter with no Decision)` | The row's Decision Letter is filled in, and its `Decision` is blank | Fill in `Decision` and `Decided` from the letter |
| `CDRL list: not loaded; deliverables not checked` | The CDRL list has not been loaded | Load it with `cm document cdrls <cdrls-file>` |
| `Deliverable <deliverable> is not in the submissions` | The identifier is misspelled, the sheet lacks the deliverable, or the deliverable is on another contract than the one the settings file or `--contract` names | Copy the identifier and its contract from `cm document deliveries --contract all` |
| `Deliverable <deliverable> is on <contract> <order> and <contract> <order>; give --contract` | The identifier is on more than one contract in the submissions, and the settings file's `[document]` section leaves the contract out, or `--contract all` was given | Add `--contract <contract>` |
| `Deliverable <deliverable> is on <contract> <order> and <contract> <order>; give --order` | The identifier is on two delivery orders of the contract | Add `--order <order>`, where `<order>` is the delivery order's number |
