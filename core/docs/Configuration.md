# Configuration

This part sets up, once, what the kits work with on the server and beside it. The configuration management lead does this work, with the pipeline engineer for the build agent, the pipelines, and ATC, and with the DBA group for the databases. After it, the server project has the kits' groups and policies, each repository builds through the compliance stage, and the CM database and the warehouse have their tables.

Follow the pages in the order of the table, after [Installation](Installation.md).

| Page | What it covers |
| --- | --- |
| [Server Project](Configuration/Server-Project.md) | The project on Azure DevOps Server, with the groups, permissions, and policies the kits read |
| [Repositories](Configuration/Repositories.md) | Each of the team's repositories given the same setup |
| [Build Agent](Configuration/Build-Agent.md) | The computer the pipelines run on |
| [Pipelines](Configuration/Pipelines.md) | Each repository's builds, the gate, and the media build |
| [ATC](Configuration/ATC.md) | ATC in a repository, in its build, and on the developers' computers |
| [CM Tables](Configuration/CM-Tables.md) | The CM database's tables, which the CMDB module builds |
| [Warehouse](Configuration/Warehouse.md) | The warehouse's tables, which cm-kit builds |
| [Platform](Configuration/Platform.md) | The platform module's sections of the settings files, on the platform team's computers |
| [Scheduled Checks](Configuration/Scheduled-Checks.md) | The loads and the branch check, run by the computer on a schedule |
