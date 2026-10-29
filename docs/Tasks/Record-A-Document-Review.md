# Record A Document Review

Load the reviews of document revisions, and list the revisions with the state of their reviews. The records owner does this after a review closes in your review tool. [Document](../Overviews/Document.md) describes the module, and [Document Files](../Reference/Document-Files.md) shows the sheet's layout.

## Prerequisites

- The kit installed on your computer, with its environment active in your terminal. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) shows both, and the configuration management lead can do the install with you. Activate the environment again in each terminal you open.
- The one workspace folder, which the configuration management lead tells you the place of. Go to it with `cd` and the folder's path before you run a command. [Record Store](../Concepts/Record-Store.md) says under One Store why each person works in the same folder, and how far such a folder on a shared drive has been tried.
- These commands need no token.
- The review's figures from the review tool. You need the reviewer and the day, the count of comments the reviewer made, and the count with no disposition yet.

## Steps

1. Add a row for the review to the reviews sheet, and save the sheet as a CSV file. The first row of the sheet has these column names.

   ```text
   Document,Revision,Reviewer,Reviewed On,Comments,Open
   SRS-1,B,R. Diaz,2026-09-25,3,0
   ```

   When a reviewer's open comments are closed later, add a row for that later day with the count then open. Leave the earlier row as it is. To correct a count that was typed wrong, change it in the row and load the sheet again. The report names the review on its `Corrected` line.

2. Load the sheet. `<reviews-file>` is the path of the CSV file. A review of a revision that is not registered yet is kept, and shows in the list once the revision is registered.

   PowerShell:

   ```powershell
   cm document reviews <reviews-file>
   ```

   Bash:

   ```bash
   cm document reviews <reviews-file>
   ```

   The kit prints a report. The `New` line counts the reviews it wrote, and the `Already loaded` line counts the ones it had.

3. List the revisions.

   PowerShell:

   ```powershell
   cm document list
   ```

   Bash:

   ```bash
   cm document list
   ```

   The kit prints one row for a registered revision, with the count of its reviews, the comments still open, and the review state. The `Reviews` column counts each row loaded for the revision, a reviewer's later row included. So a revision with two reviewers reads `3` once one of them has a later row. The `Open comments` and `Review state` columns give the state of the review.

## Check

A revision whose reviews are complete reads `reviewed` in the `Review state` column. `cm document list` exits 0 when each row reads `reviewed`, and 1 when a row has one of the states in this table.

| Review state | Meaning | Next action |
| --- | --- | --- |
| `no review` | The store has no review of the revision | Load its reviews |
| `open comments` | A reviewer's latest review has a comment with no disposition | Have the author and the reviewer close the comment, then add the later row |

To list the latest revision of each document alone, add `--latest`.

PowerShell:

```powershell
cm document list --latest
```

Bash:

```bash
cm document list --latest
```

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `cm: command not found`, or `cm is not recognized` in PowerShell | The kit's environment is not active in this terminal | Activate it, as [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) shows |
| `No settings file` | The terminal is in another folder than the workspace folder | Go to the workspace folder |
| `Skipped: line 2 (Comments four is not a whole number)` | A count is written in words or left with a sign | Write the count as a number |
| `Skipped: line 3 (more open than comments)` | The `Open` cell is larger than the `Comments` cell | Correct the counts |
| `<reviews-file> has no Reviewer column`, or another column | The first row of the sheet lacks that column name | Add the column name |
