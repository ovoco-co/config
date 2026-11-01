# Service

Service keeps the register of the shared services the team runs, such as the work tracking server and the build agents. It shows which services a change to one of them reaches, and it checks the service requests and service changes on the server against the register. The configuration management lead runs it.

## Behavior

The register of shared services is a sheet the configuration management lead keeps, and the commands read it from the store.

### Register Command

The lead keeps a sheet with one row for a shared service. The row names the service and its owner, and says where it runs and at which version. It gives the day the service's support ends, the services it depends on, and its criticality. The register command loads the sheet and makes the store equal to it. The report names a dependency on a service the sheet lacks.

### List Command

The list command lists the services in the register.

### Support Command

The support command lists the services whose support has ended, and those whose support ends within a number of days. It exits 1 when it lists one, so a scheduled job can report it.

### Impact Command

The impact command takes a service. It lists each service that depends on that service, directly or through another service, with the path between them. Read it before a service changes.

### Requests Command

People ask for a service and change a service on the work tracking server, in work items. The settings file names the work item type of a request, the type of a change, and the field that names the service. Record's work item load reads that field. The requests command prints those work items in the terminal, with a finding for each that needs a person. It flags a work item that names no service or a service the register lacks. Where the settings file lists the members of the change board, it also flags a service change that a person outside the board moved to the approved state.

## Commands

| Command | Result |
| --- | --- |
| `cm service register <services-file>` | Loads the register of shared services |
| `cm service list` | Lists the services |
| `cm service support` | Lists the services whose support ended or ends soon |
| `cm service impact <service>` | Lists the services a change to one service reaches |
| `cm service requests` | Lists the service requests and changes on the server, with a finding for each that needs a person |

The steps are on [Register The Shared Services](../Tasks/Register-The-Shared-Services.md), [Ask For A Shared Service](../Tasks/Ask-For-A-Shared-Service.md), and [Record A Service Change](../Tasks/Record-A-Service-Change.md). [Service Files](../Reference/Service-Files.md) shows the layout of the sheet.

## Records

Service owns the service record. Record owns the work item field record, since its work item load writes it. [Records](../Reference/Records.md) lists the fields, and [Settings File](../Reference/Settings-File.md) describes the `service` section. [Exchanges](../Reference/Exchanges.md) says who asks for a service and who approves a change.
