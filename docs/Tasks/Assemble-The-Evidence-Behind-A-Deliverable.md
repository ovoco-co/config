# Assemble The Evidence Behind A Deliverable

Gather the facts that show one deliverable is ready. The kit checks whether it was submitted, whether the revision it delivers is registered and its library copy intact, and whether that revision was reviewed. It also checks that the deliverable is a CDRL on the list of its contract. The data manager or the configuration management lead does this before a deliverable is submitted and when a reader asks what stands behind one. [Status](../Overviews/Status.md) describes the reports, and [Document](../Overviews/Document.md) describes the records this one reads.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. This command needs no token.
- The revisions sheet, the reviews sheet, and the submissions sheet, loaded. [Register A Document Revision](Register-A-Document-Revision.md), [Record A Document Review](Record-A-Document-Review.md), and [Record A Deliverable Submission](Record-A-Deliverable-Submission.md) cover them.
- The deliverable's identifier, as the submissions sheet spells it, and its contract where the identifier is on more than one contract. The CDRL sheet's `Contract` column gives the contract number.
- The CDRL list, loaded as [Record A Deliverable Submission](Record-A-Deliverable-Submission.md) gives. Without it the `CDRL` row reads `not checked`.

## Steps

### Assemble The Evidence

Assemble the evidence. `<deliverable>` is the deliverable's identifier.

PowerShell:

```powershell
cm status evidence <deliverable>
```

Bash:

```bash
cm status evidence <deliverable>
```

The kit reads the deliverable on the contract the settings file names under `[document]`, or on any contract where it names none. The first line reads `Deliverable`, the identifier, its contract and delivery order where the submission has them, and the time of the submissions load, in UTC. The `Submission` row judges a due day against the day of that load on this computer's clock. Where the computer is not on UTC, the date in the first line can be a day off from that day. The table has one row for each piece of the evidence, with its state and a detail. The Check section lists the rows. The last line reads `Evidence:`, then the path of the file the kit wrote.

For a deliverable on another contract, add `--contract <contract>`, where `<contract>` is that contract's number.

PowerShell:

```powershell
cm status evidence <deliverable> --contract <contract>
```

Bash:

```bash
cm status evidence <deliverable> --contract <contract>
```

### Close The Gaps

Where a row shows a gap, close it with the task the table in the Check section names, and assemble the evidence again.

### Keep The Evidence File

Keep the evidence file with the deliverable's records. It has the same rows, the checksum of the revision's file, and the time it was assembled.

## Check

`cm status evidence` exits 0 when no row shows a gap, and 1 otherwise.

| Row | State that is a gap | Task that closes it |
| --- | --- | --- |
| `Submission` | `overdue` | [Record A Deliverable Submission](Record-A-Deliverable-Submission.md), once the deliverable is submitted |
| `Decision` | `disapproved` | Submit the deliverable again, and add a row for the new due day, as [Record A Deliverable Submission](Record-A-Deliverable-Submission.md) gives |
| `Revision` | `not registered` | [Register A Document Revision](Register-A-Document-Revision.md) |
| `Library copy` | `altered` or `missing` | Restore the registered file, as [Register A Document Revision](Register-A-Document-Revision.md) says under Failures |
| `Reviews` | `no review` or `open comments` | [Record A Document Review](Record-A-Document-Review.md) |
| `CDRL` | `not listed` | Where the CDRL list was loaded after the submissions sheet, load the submissions sheet again, so each deliverable takes its contract from the list. Otherwise correct the deliverable's contract in the submissions sheet and load it again, or ask the configuration management lead to add the CDRL to the CMDB and give you a new `cdrls.csv` |

A `Submission` row that reads `due` is no gap. It means the deliverable awaits submission and its due day has not passed. A `Decision` row that reads `awaiting` is no gap either. The government has the deliverable and has not decided. A `CDRL` row that reads `not checked` is no gap, since no CDRL list is loaded to check against.

A row's state is blank until the kit has a thing to check, and a blank is no gap. The `Decision` row is blank until the deliverable is submitted, and the `Library copy` row is blank until the revision is registered. Where there is a gap, it is in a row that has a state, such as the `Revision` row's `not registered`.

Where a deliverable has more than one due day on the sheet, the kit reports the row with the latest.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Deliverable <deliverable> is not in the submissions` | The identifier is misspelled, the sheet lacks the deliverable, or the deliverable is on another contract than the one the settings file or `--contract` names | Copy the identifier and its contract from `cm document deliveries --contract all` |
| `No submissions load has run; run cm document submissions <file>` | The submissions sheet has not been loaded | Load the sheet |
| `Deliverable <deliverable> is on <contract> <order> and <contract> <order>; give --contract` | The identifier is on more than one contract in the submissions, and the settings file names no contract, or `--contract all` was given | Add `--contract <contract>` |
| `Deliverable <deliverable> is on <contract> <order> and <contract> <order>; give --order` | The identifier is on two delivery orders of the contract | Add `--order <order>`, where `<order>` is the delivery order's number |
