# Record A Service Change

Make a change record for a shared service, see what the change reaches, and confirm the change board approved it. The person who makes the change records it on the work tracking server, the change board approves it there, and the configuration management lead checks the record with the kit. [Service](../Overviews/Service.md) describes the module.

## Prerequisites

- An account on the work tracking server with permission to create a work item in the project.
- The workspace folder, with the register loaded and the `service` section in the settings file. [Register The Shared Services](Register-The-Shared-Services.md) and [Settings File](../Reference/Settings-File.md) cover them.
- A personal access token with the scope Work Items (Read) in the `CM_TOKEN` environment variable, or in the variable the settings file's `token_variable` line names, for the work item load.

The person who makes the change does the steps on the server. The configuration management lead runs the kit commands, the impact list under List The Affected Services among them, and gives the person the result.

## Steps

### List The Affected Services

Before making the change record, list the services it reaches. `<service>` is the name of the service you mean to change. Put quotation marks round a name with a space in it.

PowerShell:

```powershell
cm service impact <service>
```

Bash:

```bash
cm service impact <service>
```

The kit prints one row for a service that depends on yours, with its criticality and the path from it to your service. It prints `(no rows)` when no service depends on yours.

### Create The Change Record

On the server, open Boards, then Work items, and select New Work Item. Choose the work item type you use for a service change, which the `change_type` line of the settings file names. The lead tells you which type it is, and [Settings File](../Reference/Settings-File.md) says under Service Section how the lead chooses it. Where that type is Bug, give the work item a parent, such as an Epic the team keeps for its shared services. The rule reads a Bug with no parent as a change to the product, as [Change](../Overviews/Change.md) says, and the change status report would list it.

### Name The Service

In the field that names the service, choose or type the service's name. On a service change that field can be another one than on a request. It is the field the `change_field` line of the settings file names, or the `service_field` line where the file has no `change_field`.

### Describe The Change

In the type's long text field, which the form calls `Description` on most types and `Repro Steps` on a Bug, say what changes and when. Say how long the service is down, how the change is backed out, and the risk. Name the services the change reaches, from List The Affected Services. Save the work item.

### Approve The Change

The change board decides. A member of the board moves the work item to the approved state on the server, which records the member and the time. The server can refuse the move until the fields required for approval are filled in, and its message names the field. Where the server refuses the move with `The field 'State' contains the value 'Approved' that is not in the list of supported values`, a process rule limits the move to a group the member is outside, and the Failures table gives what to do.

### List The Changes

The configuration management lead loads the work items and lists the requests and changes.

PowerShell:

```powershell
cm record load work-items
```

Bash:

```bash
cm record load work-items
```

PowerShell:

```powershell
cm service requests
```

Bash:

```bash
cm service requests
```

The row of the change has `change` in the `Kind` column. Once it is approved, the `Decided by` and `Decided at` columns give the board member and the time. The kit prints the table in the terminal alone, so copy it where you keep the day's reports.

## Check

The change's row has an empty `Finding` column. `cm service requests` exits 1 when a row has a finding.

A finding of `approved outside the board` means the person in the `Decided by` column is absent from the `board` line of the settings file. Either that person is a board member the line lacks, and the lead adds the name, or the change skipped the board, and the lead takes it to the board for review. Where the product owner made the move for the board, the board's decision is in the work item's comments. The kit reads the person who made the latest move into the approved state, so that change keeps its finding while its approval stands. Adding the board's members to the group later changes no move already made. Once they are in the group, they make the move themselves, and their changes read no finding.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Service <service> is not in the register` | The name is misspelled, or the service has no row in the register | Check the name with `cm service list` |
| `Settings file names no service.change_type`, or another `service` line | The settings file lacks that line | Add the `service` section |
| The change's row shows no `Decided by` after approval | The work items were loaded before the approval | Run the work item load again |
| The server refuses the board member's move with `The field 'State' contains the value 'Approved' that is not in the list of supported values` | A process rule limits the move into the approved state to a group the member is outside, such as the product owners', as [Server Requirements](../Reference/Server-Requirements.md) describes under Approved State | Have the project administrator add the board's members to the group, or give service changes a work item type of their own with no such rule, as [Set Up The Project On The Server](Set-Up-The-Project-On-The-Server.md) gives under Failures. Until then, the board member writes the decision as a comment, and the product owner makes the move. The change then reads `approved outside the board`, as the Check says |
| The server answers 400 for the work item load, naming a field | The `change_field` or `service_field` line names a field the server lacks | Correct the reference name of the field |
