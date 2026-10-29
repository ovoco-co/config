# Register A Document Revision

Register an approved revision of a controlled document, so the kit keeps a checksum of its file. The records owner does this when a revision is approved and its file is in the library. [Document](../Overviews/Document.md) describes the module, and [Document Files](../Reference/Document-Files.md) shows the sheet's layout.

## Prerequisites

- The kit installed on your computer, with its environment active in your terminal. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) shows both, and the configuration management lead can do the install with you. Activate the environment again in each terminal you open.
- The one workspace folder, which the configuration management lead tells you the place of. Go to it with `cd` and the folder's path before you run a command. [Record Store](../Concepts/Record-Store.md) says under One Store why each person works in the same folder, and how far such a folder on a shared drive has been tried.
- These commands need no token.
- The approved revision's file in the library, in a folder this computer can read.
- The revisions sheet, `document-revisions.csv`, from the configuration management lead, who writes it with CMDB-kit's `cmdb exchange write` from the configuration items. The sheet has a revision once the CMDB records the revision, its publish date, and where its file is in the library. For a revision the sheet lacks, give the lead those three. Where the team runs no CMDB-kit, you need a spreadsheet program to keep a sheet of your own in.

## Steps

1. Take the sheet from the folder the exchange wrote it in. Where the team runs no CMDB-kit, add a row for the revision to a sheet of your own, and save the sheet as a CSV file. The first row of the sheet has the column names below. To start the sheet, make a spreadsheet with that first row.

   ```text
   Document,Title,Revision,Approved On,Approved By,File
   SRS-1,Software Requirements Specification,B,2026-10-01,L. Corvin,library/SRS-1-B.pdf
   ```

   Write the date as year, month, and day with hyphens. Format the date column as text in the spreadsheet, since a spreadsheet program rewrites a date in its own way when it saves. In the `File` column, give the path of the revision's file. A path that starts at no drive or root is read from the folder the CSV file is in.

2. Load the sheet as a dry run. `<revisions-file>` is the path of the CSV file.

   PowerShell:

   ```powershell
   cm document register <revisions-file> --dry-run
   ```

   Bash:

   ```bash
   cm document register <revisions-file> --dry-run
   ```

   The kit prints a report with the line `Dry run: nothing written`. The `New` line counts the revisions the store lacks. The `Skipped` line reads `none`, or names a row by its line number with the reason.

3. Load the sheet.

   PowerShell:

   ```powershell
   cm document register <revisions-file>
   ```

   Bash:

   ```bash
   cm document register <revisions-file>
   ```

   The kit prints the report again, without the dry run line. It has read each new revision's file and kept its checksum.

4. Check the library copies.

   PowerShell:

   ```powershell
   cm document verify
   ```

   Bash:

   ```bash
   cm document verify
   ```

   The kit prints one row for a registered revision, with `intact` in the `Result` column.

## Check

Load the sheet again. The `New` line reads 0, the `Already registered` line counts the revisions, and the `Changed` line reads `none`.

The register keeps the full path of each file. Run `cm document verify` on a computer that reaches the library by that same path. Where the library moves to another folder or drive, each file reads `missing`. Write the new paths in the sheet and load it again. The kit checks that each file is the one registered, takes the new path, and names the revision on the report's `Moved` line.

`cm document verify` exits 0 when each file reads `intact`. Run it before a delivery and before an audit. It exits 1 when a file reads `altered` or `missing`.

A revision stays registered once loaded. So a revision you registered from a sheet of your own stays registered when the exchange's sheet is loaded without it. Where the exchange's sheet gives another approval day or approver for that revision, the load keeps the row you registered and names the revision on its `Changed` line with `(approval)`. Give the configuration management lead the approval day and approver you registered, so the CMDB matches the register.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `cm: command not found`, or `cm is not recognized` in PowerShell | The kit's environment is not active in this terminal | Activate it, as [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) shows |
| `No settings file` | The terminal is in another folder than the workspace folder | Go to the workspace folder |
| `Skipped: line 3 (no file <path>)` | The `File` cell names a file that is absent | Put the file in the library, or correct the path |
| `Skipped: line 3 (date 10/01/2026 is not year-month-day)` | The date is written another way | Write it as `2026-10-01` |
| `Changed:` names a revision with `(file)` | The file's contents differ from when the revision was registered | Restore the registered file. Where the document was revised, register it as the next revision |
| `Changed:` names a revision with `(approval)` | The sheet gives another approval day or approver than the registered row | The registered row stays. Correct a sheet of your own. For the exchange's sheet, give the configuration management lead the registered approval day and approver, for the CMDB |
| `altered` or `missing` from `cm document verify` | The library copy was edited, moved, or deleted | Restore the registered file from a backup, and find who changed it |
