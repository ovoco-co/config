# Produce The Release And Delivery Metrics

Print a period's release and delivery metrics from the warehouse and get them as a file. Release frequency and delivery lead time are each read beside the change failure rate, and on-time delivery beside acceptance. The release metrics have a row for each release type, and the deliverable metrics a row for each contract. The configuration management lead or an analyst does this each month, and at the end of each program increment. The lead gives the release figures to the chief engineer and the field service lead, and the deliverable figures to the document owners, and the file to the customer. [Work Metrics](../Reference/Work-Metrics.md) says what each metric counts and how to read it under Release And Delivery Metrics, and [Reports](../Reference/Reports.md) explains the lines and columns under Release And Delivery Metrics Report.

## Prerequisites

- The warehouse's tables built, and the terminal set up as [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) gives, including the password, where the settings file's `authentication` is `sql`, as it is where the file has no `authentication` line. The command needs the right to read the warehouse's tables.
- The settings file's `release.types` section, which names each release type and the form of its tags, as [Tag A Release](Tag-A-Release.md) gives.
- At least one iteration of the project with days that overlap the period, as [Produce The Work Metrics](Produce-The-Work-Metrics.md) gives under Prerequisites. Where the project's iterations have no days, ask the project administrator to set the team's days.
- The rights and the token the loads need, which [Load And Audit A Release](Load-And-Audit-A-Release.md), [Load The Work Items](Load-The-Work-Items.md), [Export The Records For The Warehouse](Export-The-Records-For-The-Warehouse.md), and [Load The Warehouse](Load-The-Warehouse.md) give.

## Steps

1. Check the warehouse's tables, as the step of [Produce The Increment Commitment](Produce-The-Increment-Commitment.md) that checks them gives. A warehouse built by an earlier kit lacks `fact_release` and `fact_submission`, and the check lists them on lines that start `lacks:`.

2. Load the records the metrics read, export them, and load the facts into the warehouse, so the metrics read them as they stand.

   - The tag load reads the releases. [Load And Audit A Release](Load-And-Audit-A-Release.md) gives it in its step that loads the tags.
   - The install load reads the install reports. [Load Install Reports And Run The Site Comparison](Load-Install-Reports-And-Run-The-Site-Comparison.md) gives it in its steps that load the table.
   - The submissions load reads the submissions sheet with the customer's decisions. [Record A Deliverable Submission](Record-A-Deliverable-Submission.md) gives it in its step that loads the sheet.
   - The work items load reads the defects and the release each was found in, and the iterations' days. [Load The Work Items](Load-The-Work-Items.md) gives it.
   - The export writes the records, with the `iteration`, `tag`, and `submission` types that [Export The Records For The Warehouse](Export-The-Records-For-The-Warehouse.md) names among the rest.
   - The facts load reads the export. [Load The Warehouse](Load-The-Warehouse.md) gives it in its steps that see what the facts load would change and then load the facts.

   Run them each time, since a decision, an install, or a defect can be added at any time. The metrics read only the facts, so the dimension load is not needed for them. A facts load line that names a site, a system, or a release the CMDB lacks makes the facts load exit 1, and leaves these metrics as they are, since the lead time reads the release's name as the install report gives it.

3. Print the metrics of a period. In place of `<from>` and `<to>`, type the first and last day of the period, each as `YYYY-MM-DD`, such as the first and last day of a month.

   PowerShell:

   ```powershell
   cm status delivery --period <from>:<to>
   ```

   Bash:

   ```bash
   cm status delivery --period <from>:<to>
   ```

   The first line reads `Release and delivery metrics for`, then the period and the iterations whose days overlap it, and the time of the warehouse's last facts load. Where the period runs past the day of that load, the days end on that day, and the first line says `counted to`, then that day. A table follows with one row for each metric and group, with the figure and the rule it was counted by. Lines after it name the releases, the installs, and the deliverables a data check found. The last line reads `File:`, then the path of the CSV file the kit wrote.

4. Print the metrics of an iteration, where the figures go with the team's iterations. In place of `<iteration-path>`, type the iteration's path as the server shows it, in single quotes.

   PowerShell:

   ```powershell
   cm status delivery --iteration '<iteration-path>'
   ```

   Bash:

   ```bash
   cm status delivery --iteration '<iteration-path>'
   ```

5. Take the lines the data checks print to their owners.

   - A line `Late:` or `Overdue:` names a deliverable submitted after its due day, or not yet submitted. Give it to the document's owner, and correct the submissions sheet where it is wrong, as [Record A Deliverable Submission](Record-A-Deliverable-Submission.md) gives.
   - A line `Not accepted:` names a decision that sent a deliverable back. Give it to the document's owner for the next revision.
   - A line `Installed with no release tag:` names an install whose release is no release tag. Correct the install report where the release is misspelled, as [Load Install Reports And Run The Site Comparison](Load-Install-Reports-And-Run-The-Site-Comparison.md) gives. Where the release is right, load the tags, since the tag load has not read its tag.
   - A line `Failed:` names a release a defect was found in, with the defects. Give it to the chief engineer.

   After a correction, run the loads again, as in the step that loads them, then the metrics.

## Check

The folder `output/reports` in the workspace folder has a file whose name starts with `status-delivery-`, then the time of the run. Open it in a spreadsheet or a reporting tool. Its last column, `As of`, gives the time of the warehouse's facts load the figures read.

The command exits 0 when each submission due within the days was made on time and each deliverable's latest decision accepted it. It exits 1 when a submission is late or overdue, or a deliverable's latest decision within the days did not accept it, so a scheduled job can report it. It exits 2 when it cannot count, with the message in the Failures table.

A figure reads `none` where the days have no record of the kind it counts. For the release frequency, that is no release of the type, and for the acceptance, no decision.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file names no warehouse.server` | The settings file has no `warehouse` section | Add it, as [Build The Warehouse Tables](Build-The-Warehouse-Tables.md) gives |
| `Settings file names no release.types; add them as the manual gives` | The settings file has no `release.types` section | Add it, as [Tag A Release](Tag-A-Release.md) gives |
| `No facts load has run in <warehouse-database> for workspace <workspace-name>; run cm warehouse facts` | The warehouse has no facts from this workspace | Load the facts, as the step that loads them gives |
| `<warehouse-database> lacks part of the wh plan; run cm warehouse tables check`, from the facts load | The warehouse lacks the tables the metrics read | Check and build the tables, as the step that checks them gives |
| `Give --iteration or --period, one of them` | Neither option was given, or both | Give one |
| `--period has to be two days, YYYY-MM-DD:YYYY-MM-DD`, or `--period has to start on or before the day it ends` | The period is written another way, or its days are the wrong way round | Write the first day, a colon, and the last day |
| `No iteration with days overlaps <from> to <to>` | No iteration in the warehouse has days that fall in the period | Set the iterations' days on the server, then run the loads again |
| `The warehouse's last facts load, <time>, is before <from>`, where `<from>` is the first day of the iteration or the period | The iteration or the period starts after the last facts load | Load the facts again on or after the first day |
| `Iteration <iteration-path> is not in the warehouse's dim_iteration` | The path is misspelled, or the export the facts load read had no `iteration` file | Copy the path from a work item's Iteration field on the server. Where it is right, export with the `iteration` type, and load the facts again |
| `Iteration <iteration-path> has no start or finish day; set its days on the server, then load the work items, export them, and load the warehouse again` | The iteration has no days on the server | Have a project administrator set them, then run the loads again |
| Every release row reads `none` though releases were tagged | The export had no `tag` file, or no tag matches a form in `release.types` | Export with the types the step that loads the facts names, and load the facts again. Check the forms against the tags `cm release list` lists |
| Every deliverable row reads `none` though deliverables were due | The export had no `submission` file | Export with the types the step that loads the facts names, and load the facts again |
