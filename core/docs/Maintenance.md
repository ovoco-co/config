# Maintenance

This part keeps the system running after its setup. The configuration management lead does most of this work, with the pipeline engineer for the agent and the pipelines, and with the DBA group for the databases. Do each page when its occasion comes. After a page, the system runs as it did before the occasion, or on the later version the page brought in.

| Page | What it covers |
| --- | --- |
| [Upgrades](Maintenance/Upgrades.md) | The kits and ATC brought to a later version |
| [Backups](Maintenance/Backups.md) | The system's records copied to a safe place |
| [Restores](Maintenance/Restores.md) | A backup's copy put back where a record is lost or damaged |
| [Token Renewal](Maintenance/Token-Renewal.md) | A personal access token replaced before it expires |
| [Agent Changes](Maintenance/Agent-Changes.md) | A build agent kept running after a change on its computer |
| [Pipeline Changes](Maintenance/Pipeline-Changes.md) | A pipeline changed after its settings, its pool, or its token change |
| [Warehouse Rebuild](Maintenance/Warehouse-Rebuild.md) | The warehouse's tables dropped, built, and loaded again |
| [Rehearsals](Maintenance/Rehearsals.md) | The workspaces emptied and the rehearsal database rebuilt |
| [Model Migration](Maintenance/Model-Migration.md) | The records moved onto a later model |
| [Server Setting Changes](Maintenance/Server-Setting-Changes.md) | A setting of the server project changed after its setup, and checked with the kit |
| [People Sync](Maintenance/People-Sync.md) | The accounts in the project's groups read, and the groups and the CMDB brought in line |
| [Monitoring](Maintenance/Monitoring.md) | The signs a person watches to know the system is healthy |
| [Gate Runs](Maintenance/Gate-Runs.md) | A kit's gate run on a clone, before a change merges |
