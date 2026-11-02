# Declare The Problems A Release Ships With

Record, once, the problems open on the release's day, which the release's Software Version Description lists as its possible problems and known errors. The configuration management lead does this after confirming the baseline, before the release ships. Later, the same command lists what the customer was told beside each problem's state now. A problem is a work item of the settings file's `defect_types`, `Bug` where it has no line, or a Feature whose CR Type the `intake.categories` section maps to `DR`. A problem is open until its state is in the server's `Completed` or `Removed` category, such as `Closed` or `Removed`. A `Resolved` problem is open, since its fix is not yet verified, and its state shows it. [Reports](../Reference/Reports.md) explains the lines and columns under Problem Declaration.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. The command needs no token.
- The release's baseline confirmed, as [Run The Baseline Audit](Run-The-Baseline-Audit.md) gives under Confirm The Baseline. Without a confirmation, the declaration is on the day the release was tagged.
- The `intake.categories` section of the settings file, where the program's discrepancy reports are Features, as [Settings File](../Reference/Settings-File.md) gives under Intake Categories Section.

## Steps

### Load The Work Items

Load the work items, as [Load The Work Items](Load-The-Work-Items.md) gives, so the store has each problem's state on the release's day and now.

### Try The Declaration

Check the declaration as a dry run. `<tag>` is the release's tag. The kit reads the problems, and the store is left as it was.

PowerShell:

```powershell
cm release problems <tag> --dry-run
```

Bash:

```bash
cm release problems <tag> --dry-run
```

The first line reads `Problems of`, the tag, `to declare, as open on`, then the release's day and whether it is the day of the baseline's confirmation or of its tag. The second line gives the count. A table follows with one row for each problem. [Reports](../Reference/Reports.md) gives its columns under Problem Declaration. A line `Duplicates left out:` names each work item marked a Duplicate of another, which the declaration leaves out. Where a problem is missing, or one is listed that the team closed, correct it on the server, load the work items again, and run the dry run again.

### Declare The Problems

Declare the problems.

PowerShell:

```powershell
cm release problems <tag>
```

Bash:

```bash
cm release problems <tag>
```

The report is the dry run's, with `declared` in place of `to declare`. A release with no open problem on its day reads `Problems: none open on`, then the day. The declaration is recorded once and kept as it was, since it is what the customer was told.

### Read The Declaration

Read the declaration later, beside each problem's state now. Load the work items first, as under Load The Work Items, so the states now are current.

PowerShell:

```powershell
cm release problems <tag>
```

Bash:

```bash
cm release problems <tag>
```

The first line reads the tag, `declared its problems on`, the day, and that the store is left as it was. The table gains a `State now` column.

## Check

`cm release status <tag>` reads `declared` on its `Problems` row, with the count and the day. A release that has not declared its problems reads `not declared`. The command exits 0 when it runs to the end, and 2 when it cannot run, with the message in the Failures table.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Tag <tag> is not in the store; run cm record load tags` | The tag load has not read the release's tag | Load the tags, as [Load And Audit A Release](Load-And-Audit-A-Release.md) gives |
| A problem the team knows was open is missing | The work items were loaded before it was made, or its type or CR Type is not one the declaration reads | Before the declaration, load the work items again and run the dry run. After it, the declaration stands; record the problem with the customer as the program's process gives |
| `No record store: <path>; run cm record create` | The workspace folder has no store | Run `cm record create`, then the loads |
