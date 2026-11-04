# Ask For A Shared Service

Ask the team that runs a shared service to do work for you, in a way the configuration management lead can track. Anyone on the team does the asking, on the work tracking server. The lead then checks the requests with the kit. [Service](../Overviews/Service.md) describes the module.

## Prerequisites

- An account on the work tracking server with permission to create a work item in the project.
- The name of the service, as the register spells it. The lead can give you the list from `cm service list`.
- For the lead's check: the workspace folder, the register loaded, and the `service` section in the settings file. [Register The Shared Services](Register-The-Shared-Services.md) and [Settings File](../Reference/Settings-File.md) cover them.
- For the lead's load of the work items: a personal access token with the scope Work Items (Read) in the `CM_TOKEN` environment variable, or in the variable the settings file's `token_variable` line names.

The person who asks does the steps on the server. The configuration management lead does the kit steps after them, in the workspace folder, and tells the person what the list shows.

## Steps

### Create The Request

On the server, open Boards, then Work items, and select New Work Item. Choose the work item type you use for a service request. That type is the one the `request_type` line of the settings file names, and the field that names the service is the one its `service_field` line names. The lead tells you both. On a project with no work item type of its own for a request, the type is one the project already has, such as `Issue`, and the field is one on its form, such as `Tags`, as [Settings File](../Reference/Settings-File.md) gives under Service Section.

### Title The Request

Give the request a title that says what you need.

### Name The Service

In the field that names the service, choose or type the service's name.

### Describe The Need

In the type's long text field, say what you need and why. The form calls that field `Description` on most types and `Repro Steps` on a Bug. Fill in each other field the form marks as required, then save the work item.

The service's owner picks the request up from there.

### Load The Work Items

The configuration management lead loads the work items. The load needs the token.

PowerShell:

```powershell
cm record load work-items
```

Bash:

```bash
cm record load work-items
```

The kit prints the load report.

### List The Requests

The lead lists the requests and changes.

PowerShell:

```powershell
cm service requests
```

Bash:

```bash
cm service requests
```

The kit prints one row for a service request or a service change, with the service it names, its state, and a finding. The last line, `File:`, gives the CSV file the kit wrote under `output/reports`, which you keep with the day's reports.

## Check

Your request has a row with `request` in the `Kind` column, the service's name in the `Service` column, and an empty `Finding` column.

`cm service requests` exits 0 when no row has a finding, and 1 otherwise.

| Finding | Meaning | Next action |
| --- | --- | --- |
| `no service named` | A service request's service field is empty. A work item of the change type with an empty field is not listed, since the kit reads it as other work | Open the request and fill in the field, then run the work item load again. For a change that is missing from the list, fill in its service field, or add the `change_field` line to the settings file where the type names its service in another field |
| `unknown service` | The field names a service the register lacks | Correct the name on the work item, or add the service to the register |
| `approved outside the board` | A service change was approved by a person who is not on the change board | [Record A Service Change](Record-A-Service-Change.md) covers it |

## Untested

The two long text fields have not been typed into in the browser from this page. To prove the form, fill them in the browser and save the request.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file names no service.request_type`, or another `service` line | The settings file lacks that line | Add the `service` section, as [Settings File](../Reference/Settings-File.md) shows |
| `No services load has run; run cm service register <file>` | The register has not been loaded | Load it |
| `No work-items load has run; run cm record load work-items` | The work item load has not run | Run the load |
| The server answers 400 for the work item load, naming the service field | The `service_field` line names a field the server lacks | Correct the reference name of the field |
