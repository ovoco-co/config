# Shared Services

Service keeps the register of the shared services the team runs, such as the work tracking server and the build agents. It shows which services a change to one of them reaches, and it checks the service requests and service changes on the server against the register. The configuration management lead runs it.

## Before You Begin

- A terminal in the workspace folder, with the kits' environments on. See New Terminal on [Workspaces](../../Installation/Workspaces.md).
- An account on the work tracking server with permission to create a work item in the project.

## Service Register

### Behavior

The register of shared services is a sheet the configuration management lead keeps, and the commands read it from the store.

- The lead keeps a sheet with one row for a shared service. The row names the service and its owner, and says where it runs and at which version. It gives the day the service's support ends, the services it depends on, and its criticality. The register command loads the sheet and makes the store equal to it. The report names a dependency on a service the sheet lacks.
- The list command lists the services in the register.
- The support command lists the services whose support ended, and those whose support ends within a number of days. It exits 1 when it lists one, so a scheduled job can report it.
- The impact command takes a service. It lists each service that depends on that service, directly or through another service, with the path between them. Read it before a service changes.
- People ask for a service and change a service on the work tracking server, in work items. The settings file names the work item type of a request, the type of a change, and the field that names the service. Record's work item load reads that field. The requests command shows those work items in the terminal, with a finding for each that needs a person. It flags a work item whose service field is blank, and one that names a service missing from the register. Where the settings file lists the members of the change board, it also flags a service change that a person outside the board moved to the approved state.

### Commands

| Command | Result |
| --- | --- |
| `cm service register <services-file>` | Loads the register of shared services |
| `cm service list` | Lists the services |
| `cm service support` | Lists the services whose support ended or ends soon |
| `cm service impact <service>` | Lists the services a change to one service reaches |
| `cm service requests` | Lists the service requests and changes on the server, with a finding for each that needs a person |

The steps are under Service Register, Service Request, and Service Change. [Service Files](../../Reference/Service-Files.md) shows the layout of the sheet.

### Records

Service owns the service record. Record owns the work item field record, since its work item load writes it. [Records](../../Reference/Records.md) lists the fields, and [Settings File](../../Reference/Settings-File.md) describes the `service` section. [Exchanges](../../Reference/Exchanges.md) says who asks for a service and who approves a change.

### Sheet

Load the sheet of the shared services the team runs, and see which are near the end of their support. The configuration management lead does this when a service is added, moved, or upgraded, and before the monthly status report. Service Register describes the module, and [Service Files](../../Reference/Service-Files.md) shows the sheet's layout.

This section needs the following.

- The services sheet, `services.csv`. Where the team runs the CMDB module, its `cm cmdb exchange write` writes the sheet from the configuration items into the folder you give it. See Exchange Write on Exchange, in the User Guide of the CMDB module's pages. The write leaves out a service whose owner is missing from the CMDB, and names it. A team that keeps its services outside the CMDB module makes the sheet in a spreadsheet program.
- The facts of each service. You need its owner, its host, and its version. You also need the day its support ends and the names of the services it depends on.

Take the sheet from the folder the exchange wrote it in. Keep each row as the exchange wrote it. The exchange writes the sheet again at each write, so a row you added is missing from the next sheet it writes, and leaves the store when you load that sheet. Record a missing service in the CMDB instead, with its owner, and write the exchange again.

Make the sheet in a spreadsheet when the team keeps its services outside the CMDB module. Make it the same way when the exchange left the sheet out because each service in the CMDB lacks an owner. The sheet has these column names in its first row and one row for a service. For an exchange that left the sheet out, also give the rows to the person who keeps the CMDB, so the exchange writes the sheet at its next write.

```text
Service,Owner,Host,Version,Support End,Depends On,Criticality
Work Tracking,K. Osei,server-1,2022.1,2027-01-10,Database,High
Database,K. Osei,server-4,2019,2026-12-01,,High
Build Agents,L. Park,server-2,4.2,,Work Tracking,High
```

Write a date as year, month, and day with hyphens, and fill in `Support End` for a service whose support ends on a known day, with the cell left blank for the rest. In `Depends On`, name the services this one needs, with a semicolon between them, spelled as their own rows spell them.

### Dry Run

Load the sheet as a dry run. `<services-file>` is the path of the sheet. For a sheet made in a spreadsheet, save it as a CSV file first.

PowerShell:

```powershell
cm service register <services-file> --dry-run
```

Git Bash:

```bash
cm service register <services-file> --dry-run
```

The kit shows a report with the line `Dry run: nothing written`. The `Added`, `Changed`, and `Removed` lines name the services that differ from the last sheet you loaded. The `Skipped` line and the `Unknown dependencies` line read `none`.

### Whole Register

The sheet is the whole register. A service you leave off the sheet is removed from the store by the next load, and the report names it on its `Removed` line. The kit loads a sheet once each of its rows passes, and the sheet has at least one row. The kit shows `Nothing written` and leaves the store as it was. A sheet whose one fault is an unknown dependency is loaded, and the load exits 1.

### Load

Load the sheet.

PowerShell:

```powershell
cm service register <services-file>
```

Git Bash:

```bash
cm service register <services-file>
```

The kit shows the report again, with the dry run line gone.

### Services With Support Ending

List the services whose support ended or ends soon.

PowerShell:

```powershell
cm service support
```

Git Bash:

```bash
cm service support
```

The first line gives the time of the load. The table has one row for a service whose support ended, or ends within 90 days of that load, with the days left. To look further ahead, add `--days` with a number. Use the number of days the team needs to plan and finish an upgrade, counted from the notice that a service's support ends, so the report names a service while there is still time to upgrade it.

PowerShell:

```powershell
cm service support --days 365
```

Git Bash:

```bash
cm service support --days 365
```

`cm service support` exits 0 and shows `(no rows)` when each service's support end is more than the days of `--days` away, 90 unless you give it. It exits 1 when it lists a service. A row reads `ended` or `ends soon` in its `Support` column.

### Register List

List the register.

PowerShell:

```powershell
cm service list
```

Git Bash:

```bash
cm service list
```

The kit shows one row for a service, in order of name.

## Service Request

Ask the team that runs a shared service to do work for you, in a way the configuration management lead can track. A member of your team asks, on the work tracking server. The lead then checks the requests with the kit. Service Register describes the module.

This section needs the following.

- The name of the service, as the register spells it. The lead can give you the list from `cm service list`.
- For the lead's check: the workspace folder, the register loaded, and the `service` section in the settings file. Service Register and [Settings File](../../Reference/Settings-File.md) cover them.
- For the lead's load of the work items: a personal access token with the scope Work Items (Read) kept in Credential Manager as `cm-kit/CM_TOKEN`, or as `cm-kit/` and the name the settings file's `token_variable` line gives.

### Request

On the server, open Boards, then Work items, and select New Work Item. Choose the work item type you use for a service request. That type is the one the `request_type` line of the settings file names, and the field that names the service is the one its `service_field` line names. The lead tells you both. On a project that uses one of its existing types for a request, the type is one the project already has, such as `Issue`, and the field is one on its form, such as `Tags`. See Service Section on [Settings File](../../Reference/Settings-File.md).

Give the request a title that says what you need.

In the field that names the service, choose or type the service's name. Where that field is `Tags`, select Add tag under the title, type the name, and press Enter.

In the type's long text field, say what you need and why. The form calls that field `Description` on most types and `Repro Steps` on a Bug. Select the field's `Click to add` line to type in it. Fill in each other field the form marks as required, then select Save. The form then shows the work item's number before its title.

The service's owner picks the request up from there.

### Requests Check

The configuration management lead loads the work items. The load needs the token.

PowerShell:

```powershell
cm record load work-items
```

Git Bash:

```bash
cm record load work-items
```

The kit shows the load report.

The lead lists the requests and changes.

PowerShell:

```powershell
cm service requests
```

Git Bash:

```bash
cm service requests
```

The kit shows one row for a service request or a service change, with the service it names, its state, and a finding. The last line, `File:`, gives the CSV file the kit wrote under `output/reports`, which you keep with the day's reports.

Your request has a row with `request` in the `Kind` column, the service's name in the `Service` column, and a blank `Finding` column.

`cm service requests` exits 0 when each row's `Finding` column is blank, and 1 when a row has a finding.

| Finding | Meaning | Next action |
| --- | --- | --- |
| `no service named` | A service request's service field is blank. A work item of the change type with that field blank is left off the list, since the kit reads it as other work | Open the request and fill in the field, then run the work item load again. For a change that is missing from the list, fill in its service field, or add the `change_field` line to the settings file where the type names its service in another field |
| `unknown service` | The field names a service the register lacks | Correct the name on the work item, or add the service to the register |
| `approved outside the board` | A service change was approved by a person who is not on the change board | Service Change covers it |

## Service Change

Make a change record for a shared service, see what the change reaches, and confirm the change board approved it. The person who makes the change records it on the work tracking server, the change board approves it there, and the configuration management lead checks the record with the kit. Service Register describes the module.

This section needs the following.

- The workspace folder, with the register loaded and the `service` section in the settings file. Service Register and [Settings File](../../Reference/Settings-File.md) cover them.
- A personal access token with the scope Work Items (Read) kept in Credential Manager as `cm-kit/CM_TOKEN`, or as `cm-kit/` and the name the settings file's `token_variable` line gives, for the work item load.

### Affected Services

Before making the change record, list the services it reaches. `<service>` is the name of the service you mean to change. Put quotation marks round a name with a space in it.

PowerShell:

```powershell
cm service impact <service>
```

Git Bash:

```bash
cm service impact <service>
```

The kit shows one row for a service that depends on yours, with its criticality and the path from it to your service. It shows `(no rows)` when your service is missing from each row's `Depends On` column, directly and through other services.

### Change Record

On the server, open Boards, then Work items, and select New Work Item. Choose the work item type you use for a service change, which the `change_type` line of the settings file names. The lead tells you which type it is, and [Settings File](../../Reference/Settings-File.md) says under Service Section how the lead chooses it. Where that type is Bug, give the work item a parent, such as an Epic the team keeps for its shared services. The rule reads a Bug with its Parent link left blank as a change to the product, and the change status report would list it. Where that type is Feature, the change status report lists the service change among the product's changes, and a parent does not take it off. A work item type of its own for service changes keeps them off that report. See Change Rule on [Concepts](Concepts.md).

To give the work item its parent, select `Add an existing work item` under Related Work. The Add link form opens with `Parent` as the link type. Type the parent's number in the `Enter ID or search for work items` box, press Enter, and select OK. Related Work then shows the parent under `Parent`.

In the field that names the service, choose or type the service's name. On a service change that field can be another one than on a request. It is the field the `change_field` line of the settings file names, or the `service_field` line for a file that leaves `change_field` out.

In the type's long text field, which the form calls `Description` on most types and `Repro Steps` on a Bug, say what changes and when. Say how long the service is down, how the change is backed out, and the risk. Name the services the change reaches, from the list of the affected services. Save the work item.

### Approval

The change board decides. A member of the board moves the work item to the approved state on the server, which records the member and the time. The server can refuse the move until the fields required for approval are filled in, and its message names the field. Where the server refuses the move with `The field 'State' contains the value 'Approved' that is not in the list of supported values`, a process rule limits the move to a group the member is outside, and the Troubleshooting table gives what to do.

### Changes Check

The configuration management lead loads the work items and lists the requests and changes.

PowerShell:

```powershell
cm record load work-items
```

Git Bash:

```bash
cm record load work-items
```

PowerShell:

```powershell
cm service requests
```

Git Bash:

```bash
cm service requests
```

The row of the change has `change` in the `Kind` column. Once it is approved, the `Decided by` and `Decided at` columns give the board member and the time. The last line, `File:`, gives the CSV file the kit wrote under `output/reports`, named `service-requests-`, then the time of the run. Keep it with the day's reports.

The change's row has a blank `Finding` column. `cm service requests` exits 1 when a row has a finding.

A finding of `approved outside the board` means the person in the `Decided by` column is absent from the `board` line of the settings file. Either that person is a board member the line lacks, and the lead adds the name, or the change skipped the board, and the lead takes it to the board for review. Where the product owner made the move for the board, the board's decision is in the work item's comments. The kit reads the person who made the latest move into the approved state, so that change keeps its finding while its approval stands. A move already made keeps its finding after the board's members join the group. Once they are in the group, they make the move themselves, and their changes read with a blank `Finding` column.

## Examples

On the development computer, the register came from the CMDB module's exchange, written in the CMDB module's workspace `C:\cm\projects\cmdb-workspace`. The lead's workspace `C:\cm\projects\cm-workspace` had these lines added for the run, with `Issue` for a request and `Bug` for a change, and the work item tags as the field that names the service.

```toml
[service]
request_type = "Issue"
change_type = "Bug"
service_field = "System.Tags"
board = ["ProjectLead"]
```

The dry run of the register read the sheet's services, each as added.

```text
PS C:\cm\projects\cm-workspace> cm service register C:\cm\projects\cmdb-workspace\output\exchange\services.csv --dry-run
Load services, 2026-11-14T16:36:03Z to 2026-11-14T16:36:03Z
Dry run: nothing written
Read: 8
Added: Change and work item record, Configuration Status Accounting Service, Configuration record store, ...
Changed: none
Removed: none
Unchanged: 0
Skipped: none
Unknown dependencies: none
```

The sheet's row for the change and work item record names `Configuration record store` under `Depends On`, and the record store's row names the change and work item record. The reporting service depends on the record store. So the impact of a change to the record store read both services, and `cm service support` read `(no rows)`, since each row's `Support End` was blank.

```text
PS C:\cm\projects\cm-workspace> cm service impact 'Configuration record store'
Service                      Criticality  Through
Change and work item record  High         Change and work item record > Configuration record store
Unclassified reporting       Medium       Unclassified reporting > Configuration record store
```

A request was made as an `Issue` in the project `CM-System`, on the work item form in Chrome on Windows, signed in with the Windows account. The form opened at New Work Item. The title, the tag `Configuration record store`, and the `Description` were filled in, and Save gave the request the number 3851.

![The saved service request 3851, with the tag Configuration record store and its Description](../../../src/setup/examples/screenshots/service-request-saved-with-its-service-tag.png)

A change was made the same way as a `Bug` with the same tag, with what changes in `Repro Steps`. `Add an existing work item` under Related Work gave it the parent 3756, an Epic named `Shared services`. Save gave it the number 3852.

![The saved service change 3852, a Bug with its Repro Steps and the parent Epic 3756 under Related Work](../../../src/setup/examples/screenshots/service-change-bug-saved-under-its-epic.png)

A board member moved the change to `Approved`. After the work item load, the lead listed the requests and the changes.

```text
Load work-items, 2026-11-14T21:05:51Z to 2026-11-14T21:05:52Z
Read: Feature 48, User Story 44, Bug 12, Issue 2, Epic 1, iteration 41, work_item_field 63
New: work_item 2, work_item_state 2, iteration 0, work_item_field 2
Parents absent from the store: none
Absent from the server: none
```

```text
Id    Kind     Title                                     Service                     State     Decided by   Decided at                Finding
2489  change   History shows moves of other tasks        demo                        Approved  Grace Holt   2026-10-29T14:00:00Z      unknown service
3851  request  A read-only copy of the record store ...  Configuration record store  Active
3852  change   Give the record store a nightly read-...  Configuration record store  Approved  ProjectLead  2026-11-14T21:05:41.667Z
```

The list also had each of the project's own Bugs with a tag, such as `demo`, as a change with `unknown service`, and the command exited 1. The list above shows one row of that kind. The Troubleshooting table has the row. The `service` section was taken out of the settings file after the run.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `<services-file> has no Owner column`, or another column | The first row of the sheet lacks that column name | Add the column name |
| `Skipped: line 4 (date next year is not year-month-day)` | A support end is written another way | Write it as `2027-01-10`, or leave the cell blank |
| `Skipped: line 6 (Database is on line 3 already)` | A row further down names a service again, and the kit skips that row, whether or not the first row was skipped for another fault | Delete one of the rows |
| `Unknown dependencies: Wiki needs Mail` | A row depends on a service that is missing from the sheet's rows | Add a row for that service, or correct the spelling |
| Rows of work items that are other work than service work, each `unknown service` | The settings file names a request or change type the team also uses for other work, such as `Bug`, and those work items have a value in the service field, such as a tag | Name a type the team keeps for service work alone, or a field that service work alone fills |
| `No services load has run; run cm service register <file>` | The register has not been loaded | Load the sheet |
| `Settings file names no service.request_type`, or another `service` line | The settings file lacks that line | Add the `service` section. See [Settings File](../../Reference/Settings-File.md). |
| `No work-items load has run; run cm record load work-items` | The work item load has not run | Run the load |
| `Service <service> is not in the register` | The name is misspelled, or the service's row is missing from the register | Check the name with `cm service list` |
| The change's `Decided by` is blank after approval | The work items were loaded before the approval | Run the work item load again |
| The server refuses the board member's move with `The field 'State' contains the value 'Approved' that is not in the list of supported values` | A process rule limits the move into the approved state to a group the member is outside, such as the product owners'. See Approved State on [Server Requirements](../../Reference/Server-Requirements.md). | Have the project administrator add the board's members to the group, or give service changes a work item type of their own, outside that rule. See Troubleshooting on [Server Project](../../Configuration/Server-Project.md). Until then, the board member writes the decision as a comment, and the product owner makes the move. The change then reads `approved outside the board`. See Changes Check. |
| The server answers 400 for the work item load, naming a field | The `change_field` or `service_field` line names a field the server lacks | Correct the reference name of the field |
