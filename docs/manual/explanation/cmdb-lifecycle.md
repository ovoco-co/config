# The CMDB's lifecycle

The CMDB keeps the program's **configuration items**: its systems, software, versions,
hardware, baselines, documents, people and the relationships between them, each a record of a
type the **model** defines. The model the kit ships follows the Unified Architecture Framework
(UAF); a program can extend it. Each type is a table in the `cm` schema of the CM database,
beside the kit's own tables.

A CMDB's records go through two stages, divided by the **cutover**:

```mermaid
stateDiagram-v2
    [*] --> Files: cm cmdb start
    Files --> Files: edit the files, review by pull request,<br/>cm cmdb records load
    Files --> Database: cm cmdb cutover record
    Database --> Database: export a working set, edit it,<br/>cm cmdb sets amend
```

## Before the cutover: the files are the record

At first, the records are JSON files in the workspace's `cmdb` folder, one file for each type.
A team edits them, and reviews each change by pull request, as it reviews code.
`cm cmdb records check` finds the faults in the files, such as a reference to a record that
isn't there, and `cm cmdb records load` makes the tables match the files. The database is a
copy, loaded as often as the files change.

## The cutover: the database becomes the record

Once the team agrees, a person records the **cutover** with `cm cmdb cutover record`, typing the
database's name back to say they mean it. From then on the database is the master record. A
load from the files is refused, so the files can't undo a change made in the database.

## After the cutover: working sets

A change is made by a **working set**: `cm cmdb sets export` writes the records to a folder of
files, a person edits them, and `cm cmdb sets amend` brings the changes back, checked against
the database as it is now. An amend is refused where the database changed since the working
set was taken, so two people's edits can't overwrite each other, and where the newest backup is
older than the last write, so a change is never made that a restore couldn't recover.

## Keeping the records true

- **Workbooks.** Each team keeps a share of the records. `cm cmdb workbooks write` gives a team
  a spreadsheet of its records, to fill in or correct, and `cm cmdb workbooks read` brings the
  changes back.
- **Attestation.** Each record is confirmed by its owner, or its team, within its cycle.
  `cm cmdb attest list` lists the records whose attestation is due, and a workbook written with
  `--attest` has the columns to confirm them.
- **Sample checks.** `cm cmdb batch sample` draws a sample of a batch of records for a person to
  check against the real thing, and `cm cmdb batch check` records what they found.

## What the rest of the kit reads

The kit reads the CMDB's records straight from the database: the expected installs, the
services, the interfaces, the documents' revisions, the contract deliverables and the release
values. The warehouse reads them too, for the reports. See
[Start the CMDB and cut over](../how-to/start-the-cmdb.md) to begin.
