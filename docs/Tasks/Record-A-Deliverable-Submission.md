# Record A Deliverable Submission

Load the sheet of deliverables due and submitted, with the government's decision on each, and print the status of each. The data manager does this when a deliverable is submitted, when the government's decision on one arrives, and before the monthly status report. [Document](../Overviews/Document.md) describes the module, and [Document Files](../Reference/Document-Files.md) shows the sheet's layout.

## Prerequisites

- The kit installed on your computer, with its environment active in your terminal. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) shows both, and the configuration management lead can do the install with you. Activate the environment again in each terminal you open.
- The one workspace folder, which the configuration management lead tells you the place of. Go to it with `cd` and the folder's path before you run a command. [Record Store](../Concepts/Record-Store.md) says under One Store why each person works in the same folder, and how far such a folder on a shared drive has been tried.
- These commands need no token.
- The submissions sheet, with a row for each deliverable due.
- The CDRL sheet, `cdrls.csv`, from the configuration management lead, who writes it with CMDB-kit's `cmdb exchange write`. Without it the steps work, and the kit does not check the deliverables against the CDRL list. A deliverable then has the contract its row's `Contract` cell gives, or none. Where the settings file names a contract under `[document]`, a deliverable with none is listed only with `--contract all`.

## Steps

1. Load the CDRL list, the first time and each time the configuration management lead gives you a new `cdrls.csv`. `<cdrls-file>` is its path.

   PowerShell:

   ```powershell
   cm document cdrls <cdrls-file>
   ```

   Bash:

   ```bash
   cm document cdrls <cdrls-file>
   ```

   The `Kept` line counts the CDRLs of every contract, and the `Skipped` line reads `none`.

2. In the submissions sheet, fill in the `Submitted`, `Letter`, and `Tracking` cells of the deliverable you submitted. `Letter` is your letter that sent the deliverable. When the government's letter on it arrives, fill in `Decision` with `approved`, `approved with comments`, or `disapproved`, `Decided` with the day of that letter, and `Decision Letter` with the number of the government's letter. Save the sheet as a CSV file. The first row of the sheet has these column names.

   ```text
   Deliverable,Document,Revision,Due,Submitted,Letter,Tracking,Decision,Decided,Decision Letter,Contract,Delivery Order
   A001,SRS-1,B,2026-10-05,2026-10-04,L-10,T-4471,approved with comments,2026-10-12,<contract>,
   ```

   `<contract>` is the contract number the CDRL sheet's `Contract` column gives. You can fill `Contract` and `Delivery Order` on every row, and the kit checks each against the CDRL list. The kit needs `Contract` where the deliverable's number is on more than one contract in the list, and `Delivery Order` where it is on more than one order of that contract. Where the number is on one CDRL, you can leave both empty, and the kit takes the contract and order from the list.

   For a disapproved deliverable, keep its row, and add a row for the same deliverable with the new due day. The new row is the one the reports read.

3. Load the sheet. `<submissions-file>` is the path of the CSV file.

   PowerShell:

   ```powershell
   cm document submissions <submissions-file>
   ```

   Bash:

   ```bash
   cm document submissions <submissions-file>
   ```

   The kit prints a report. The `CDRL list` line gives the count of CDRLs each deliverable was checked against. The `Kept` line counts the rows now in the store, and the `Skipped` line reads `none`.

4. Print the delivery status of the contract the settings file names under `[document]`, or of every contract where it names none.

   PowerShell:

   ```powershell
   cm document deliveries
   ```

   Bash:

   ```bash
   cm document deliveries
   ```

   The first line gives the time of the load, and the second line, `Contract:`, the contract the report lists or `all`. The table has one row for a deliverable, in order of due day, with its contract and delivery order beside it, and with the government's decision and its status in the last columns. The last line gives the path of the CSV file the kit wrote.

   To list one contract's deliverables, add `--contract <contract>`, and to list every contract's, add `--contract all`.

   PowerShell:

   ```powershell
   cm document deliveries --contract all
   ```

   Bash:

   ```bash
   cm document deliveries --contract all
   ```

## Check

The row of the deliverable you submitted reads `submitted`, or `late` where the submission came after the due day. `cm document deliveries` exits 1 when a row reads `overdue`, or when a deliverable's latest row reads `disapproved` in the `Decision` column. A submitted row with no decision reads `awaiting`.

| Status | Meaning |
| --- | --- |
| `submitted` | Submitted on or before its due day |
| `late` | Submitted after its due day |
| `due` | Awaiting submission, and due on the day of the load or later |
| `overdue` | Awaiting submission, and its due day is past |

The `Registered` column reads `yes` where the revision delivered is in the register, and `no` otherwise. For a `no` on a submitted row, register the revision as [Register A Document Revision](Register-A-Document-Revision.md) shows.

The sheet is the whole record of the deliverables. A row you delete from the sheet leaves the store at the next load. A sheet with a skipped row, or with no rows, is not loaded. The kit prints `Nothing written` and leaves the store as it was.

The kit works out `due` and `overdue` against the day the sheet was last loaded, by this computer's own clock, so load the sheet on the day you read the status. The `As of` line shows the load's time in UTC, then the day on this computer's clock that the statuses go by. After an evening load the UTC time can show the next day's date while that day is still today, so a deliverable due today reads `due`.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `cm: command not found`, or `cm is not recognized` in PowerShell | The kit's environment is not active in this terminal | Activate it, as [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) shows |
| `No settings file` | The terminal is in another folder than the workspace folder | Go to the workspace folder |
| `No submissions load has run; run cm document submissions <file>` | The sheet has not been loaded | Load the sheet |
| `Skipped: line 4 (date 5 Oct is not year-month-day)` | A date is written another way | Write it as `2026-10-05` |
| `Skipped: line 6 (A001 due 2026-10-05 is on line 2 already)`, or `A001 of <contract> <order> due ...` where the deliverable has a contract | A second row names the same deliverable and due day, on the same contract and delivery order | Delete one of the rows |
| `Skipped: line 2 (A001 is on the CDRL list under <contract> <order> and <contract> <order>; give its Contract and Delivery Order)` | The deliverable's number is on more than one contract or delivery order, and the row does not say which | Fill the row's `Contract`, and its `Delivery Order` where the number is on two orders of one contract |
| `Skipped: line 2 (A001 of <contract> is not on the CDRL list)` | The row's contract has no CDRL of that number | Correct the contract or the number |
| `Skipped: line 3 (A0O3 is not on the CDRL list)` | The deliverable is mistyped, or the CDRL is not yet in the CMDB | Correct the number. For a CDRL the CMDB lacks, ask the configuration management lead to add it and give you a new `cdrls.csv` |
| `Skipped: line 2 (a decision with no Submitted day)` | A decision is filled in before the submission | Fill in `Submitted`, or clear `Decision` |
| `Skipped: line 2 (a Decision Letter with no Decision)` | The government's letter is filled in with no decision | Fill in `Decision` and `Decided` from the letter |
| `CDRL list: not loaded; deliverables not checked` | The CDRL list has not been loaded | Load it with `cm document cdrls <cdrls-file>` |
