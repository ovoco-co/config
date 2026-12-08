# System Map

A change goes through the configuration management system from the customer's change request to the warehouse. For each stage it gives the folder the files are in, the commands that move them on, and the tables those commands fill. The configuration management lead reads it filled with the workspace's values, and traces a change by it. See Your Values. [Records](Records.md) gives the columns of the store's tables, and [Warehouse Tables](Warehouse-Tables.md) the columns of the warehouse's.

## Your Values

[Filled Manuals](../Installation/Filled-Manuals.md) writes this page with your values under each command. The settings file gives most of them. Give the rest on lines of the `manual` section.

| Placeholder | What to give |
| --- | --- |
| `<export-folder>` | The folder the customer's change request exports arrive in |
| `<clone-folder>` | Your clone of a repository |
| `<requirements-folder>` | The clone's folder of high level requirements, where ATC's converted files go |
| `<media-folder>` | The folder of the release's media |
| `<release-values-file>` | The release values sheet the CMDB module's exchange writes |
| `<records-folder>` | The folder of the record export, `output\records` in the workspace folder |

Fill the manual. `<docs-folder>` is the kit's `docs` folder.

PowerShell:

```powershell
cm record manual <docs-folder>
```

Git Bash:

```bash
cm record manual <docs-folder>
```

The command shows the count of pages and blocks it filled. Open the filled page, `output\manual\Reference\System-Map.md` in the workspace folder, and trace a change by it. Fill the manual again after a change to the settings file, and the page follows.

## Change Request

The customer's export arrives in the export folder, one document for each change request. `cm intake convert` records each change request in the store's `change_request` table. `cm intake create` makes a Feature and a branch on the server for each one. `cm intake list` shows each change request beside its Feature. Change Request Export on [Change Requests](../User-Guide/cm-kit/Change-Requests.md) gives the steps.

PowerShell:

```powershell
Get-ChildItem <export-folder>
cm intake convert <export-folder>
cm intake create
cm intake list
```

Git Bash:

```bash
ls <export-folder>
cm intake convert <export-folder>
cm intake create
cm intake list
```

## Requirement Files

The requirements developer copies the export into the clone's `requirements\cr-exports` folder, and ATC's converter writes the requirement file of each change request. The completed files go in the requirements folders that `atc_config.yaml` names, and reach the integration branch by a pull request. The store has them once a build's ATC run is collected. Requirement Files on [Change Requests](../User-Guide/cm-kit/Change-Requests.md) gives the steps.

PowerShell:

```powershell
Get-ChildItem <clone-folder>\requirements\cr-exports
Get-ChildItem <requirements-folder>
```

Git Bash:

```bash
ls <clone-folder>/requirements/cr-exports
ls <requirements-folder>
```

## Pull Request

The developer works on the Feature's branch and opens a pull request into the integration branch. The pipeline builds it, links it to its Feature, and runs ATC and the tests. A build of the integration branch also runs the gate. The loads read the server into the store, and `cm change list` shows each commit of the integration branch with its pull request, its change, and its status.

PowerShell:

```powershell
cm record load work-items
cm record load code
cm record load files
cm change list
```

Git Bash:

```bash
cm record load work-items
cm record load code
cm record load files
cm change list
```

## ATC Run

Each build stores ATC's run in a folder of its own under the evidence store, named for the build. The `run.json` file in that folder is the run's record. `cm pipeline collect` reads the runs the store lacks into its ATC tables, and `cm pipeline runs --verify` checks each stored run's files. ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md) gives the steps.

PowerShell:

```powershell
Get-ChildItem -Recurse -Filter run.json <evidence-store>
cm pipeline collect
cm pipeline runs --verify
```

Git Bash:

```bash
find <evidence-store> -name run.json
cm pipeline collect
cm pipeline runs --verify
```

## Release

The build engineer tags the release on the integration branch, and the tag load reads it. The release commands write their reports to `output\reports` and their evidence to `output\evidence` in the workspace folder. The media folder has the release's files, and the release values sheet has the values of its Software Version Description. `<tag>` is the release's tag. Release Audit on [Releases](../User-Guide/cm-kit/Releases.md), Software Version Description on [Release Delivery](../User-Guide/cm-kit/Release-Delivery.md), and Software Bill Of Materials on [Release Delivery](../User-Guide/cm-kit/Release-Delivery.md) give the steps.

PowerShell:

```powershell
cm record load tags
cm release audit <tag>
cm release problems <tag>
cm release media <tag> <media-folder>
cm release values <release-values-file>
cm release svd <tag>
cm release sbom <tag>
Get-ChildItem <workspace-folder>\output\reports
```

Git Bash:

```bash
cm record load tags
cm release audit <tag>
cm release problems <tag>
cm release media <tag> <media-folder>
cm release values <release-values-file>
cm release svd <tag>
cm release sbom <tag>
ls <workspace-folder>/output/reports
```

## Configuration Items

The CMDB module keeps the configuration items as data files in its `cmdb` folder in the workspace folder, and `cm cmdb records load` writes them into the `cm` tables of the CM database. `cm cmdb exchange write` writes the sheets cm-kit loads, the release values sheet among them. Run these in cm-kit's workspace, in a terminal with the kit's commands on its path.

PowerShell:

```powershell
Get-ChildItem <workspace-folder>\cmdb\model\data
cm cmdb records load
```

Git Bash:

```bash
ls <workspace-folder>/cmdb/model/data
cm cmdb records load
```

## Warehouse

`cm record export` writes the records the warehouse reads into the records folder. `cm warehouse dimensions` brings the dimensions to the `cm` tables, and `cm warehouse facts` loads the facts from the export. Warehouse on [Reports](../User-Guide/cm-kit/Reports.md) gives the steps.

PowerShell:

```powershell
cm record export --type work_item --type work_item_state --type install --type iteration --type work_item_release --type pi_objective --type pull_request --type pull_request_vote --type atc_run --type atc_measure --type tag --type submission --type release_scan --type design_finding --type design_object --type site_expected
cm warehouse dimensions
cm warehouse facts --from <records-folder>
cm warehouse control
```

Git Bash:

```bash
cm record export --type work_item --type work_item_state --type install --type iteration --type work_item_release --type pi_objective --type pull_request --type pull_request_vote --type atc_run --type atc_measure --type tag --type submission --type release_scan --type design_finding --type design_object --type site_expected
cm warehouse dimensions
cm warehouse facts --from <records-folder>
cm warehouse control
```

## One Change

Each stage names a change by its own identifier. This table says which, and where the next stage finds it.

| Where | Names the change by | Leads to |
| --- | --- | --- |
| The export's document | The change request's number, on its `Formal Number` row | The `change_request` row, whose `feature_id` is the Feature's id |
| The server | The Feature's id, which is also its branch's name | The pull requests from that branch |
| The requirement file | The change request's number, as its name and its identifier | The low level requirements that name it after `Trace Parent` |
| `cm change list` | The pull request and the change, on each commit's row | The commit's ATC run |
| The evidence store and `atc_run` | The build and the branch, which reads `refs/pull/<id>/merge` for a pull request's build | The pull request, by its id |
| `fact_pull_request` | The pull request's number | The store's `pull_request_work_item` row, which names the Feature |
| `fact_work_item_release` | The Feature's id and the release's tag | The release's reports, which have the tag in their names |

`<id>` is the pull request's id.

## Store Tables

The store is `record.db` in the workspace folder. Each table fills when the command beside it runs, so a table has rows once the team runs that command. `cm record status` lists each table with its rows.

| Table | Stage | Filled by |
| --- | --- | --- |
| `change_request` | Change Request | `cm intake convert` |
| `work_item` | Pull Request | `cm record load work-items` |
| `work_item_state` | Pull Request | `cm record load work-items` |
| `work_item_field` | Pull Request | `cm record load work-items` |
| `work_item_state_category` | Pull Request | `cm record load work-items` |
| `iteration` | Pull Request | `cm record load work-items` |
| `commit` | Pull Request | `cm record load code` |
| `managed_repository` | Pull Request | `cm record load code` |
| `pull_request` | Pull Request | `cm record load code` |
| `pull_request_work_item` | Pull Request | `cm record load code` |
| `pull_request_vote` | Pull Request | `cm record load code` |
| `pull_request_commit` | Pull Request | `cm record load code` |
| `converted_commit` | Pull Request | `cm record load code`, on a branch with a control commit |
| `commit_file` | Pull Request | `cm record load files` |
| `commit_scan` | Pull Request | `cm record load files` |
| `load_run` | Each stage | Each load |
| `gate_run` | Pull Request | `cm pipeline gate`, in the store of the build or the terminal that runs it |
| `control_change` | Pull Request | `cm governance control` with a day |
| `control_commit` | Pull Request | `cm governance control --commit` |
| `commit_acceptance` | Pull Request | `cm governance settle` |
| `closed_release` | Release | `cm governance close` |
| `closed_commit` | Release | `cm record load code`, from the newest closed release |
| `commit_flag` | Pull Request | `cm change list`, `cm pipeline gate`, `cm release audit`, and an approval with `cm governance settle` |
| `gate_step` | Pull Request | `cm pipeline policies` |
| `acceptance` | Pull Request | `cm governance settle` |
| `finding` | Release | `cm governance assign` and `cm governance accept` |
| `atc_run` | ATC Run | `cm pipeline collect` |
| `atc_evidence` | ATC Run | `cm pipeline collect` |
| `atc_verification` | ATC Run | `cm pipeline collect` |
| `atc_design` | ATC Run | `cm pipeline collect`, where the run traces design elements |
| `atc_test_total` | ATC Run | `cm pipeline collect` |
| `atc_source_trace` | ATC Run | `cm pipeline collect` |
| `atc_implementation` | ATC Run | `cm pipeline collect` |
| `atc_authorship` | ATC Run | `cm pipeline collect` |
| `atc_requirement_parent` | ATC Run | `cm pipeline collect` |
| `atc_measure` | ATC Run | `cm pipeline collect` |
| `tag` | Release | `cm record load tags` |
| `tag_commit` | Release | `cm record load tags` |
| `work_item_release` | Release | `cm record load tags` |
| `release_audit` | Release | `cm release audit` |
| `problem_declaration` | Release | `cm release problems` |
| `declared_problem` | Release | `cm release problems`, where a problem is open on the release's day |
| `release_media` | Release | `cm release media` |
| `release_value` | Release | `cm release values` |
| `release_sbom` | Release | `cm release sbom` |
| `release_package` | Release | `cm release sbom` |
| `release_sbom_file` | Release | `cm release sbom` |
| `release_advisory` | Release | `cm release sbom`, where the file gives an advisory |
| `release_scan` | Release | `cm release scans` |
| `release_decision` | Release | `cm release confirm`, `cm release promote`, and `cm release exception` |
| `design_object` | Release | `cm release design` |
| `design_finding` | Release | `cm release design-check` and `cm release design-audit` |
| `pi_objective` | Release | `cm record load objectives` |
| `account` | Each stage | `cm record load people` |
| `group_member` | Each stage | `cm record load people` |
| `site_expected` | Configuration Items | `cm install expect` |
| `install` | Configuration Items | `cm install report` |
| `service` | Configuration Items | `cm service register` |
| `interface` | Configuration Items | `cm excerpt interfaces` |
| `component_map` | Configuration Items | `cm excerpt map` |
| `excerpt` | Configuration Items | `cm excerpt components` |
| `excerpt_mark` | Configuration Items | `cm excerpt mark` |
| `document_revision` | Configuration Items | `cm document register` |
| `document_review` | Configuration Items | `cm document reviews` |
| `contract_deliverable` | Configuration Items | `cm document cdrls` |
| `submission` | Configuration Items | `cm document submissions` |
| `delivery_bundle` | Release | `cm document bundle` |
| `transfer` | Configuration Items | `cm transfer request` |
| `transfer_item` | Configuration Items | `cm transfer request` |
| `receipt` | Configuration Items | `cm transfer receipt` |
| `receipt_item` | Configuration Items | `cm transfer receipt` |

## CM Database Tables

The CM database has the configuration items in its `cm` tables, one table for each type of the CMDB module's model. A `cm` table has a row for each record of its type in the workspace's `cmdb` folder. The data folder of the CMDB module's model, `cmdb\model\data`, has a file for each type with records, which the Configuration Items stage lists. A `cm` table whose name has two underscores, such as `service__policies`, links the records of one type to others by one attribute. It has a row for each record of its type that names a record in that attribute.

The warehouse's tables are in the `wh` schema, or the schema the settings file's `warehouse` section names. A dimension has the rows of the `cm` table it reads. A fact has the rows its store table had at the export.

| Table | Filled by | From |
| --- | --- | --- |
| `dim_system` | `cm warehouse dimensions` | The `cm` table of System |
| `dim_software` | `cm warehouse dimensions` | The `cm` table of Software |
| `dim_product_version` | `cm warehouse dimensions` | The `cm` table of Version |
| `dim_site` | `cm warehouse dimensions` | The `cm` table of Actual Location |
| `dim_site_system` | `cm warehouse dimensions` | The `cm` table of Fielded Capability |
| `dim_capability_configuration` | `cm warehouse dimensions` | The `cm` table of Capability Configuration |
| `dim_information` | `cm warehouse dimensions` | The `cm` table of Information |
| `dim_service` | `cm warehouse dimensions` | The `cm` table of Service |
| `dim_iteration` | `cm warehouse facts` | `iteration` |
| `dim_area_path` | `cm warehouse facts` | `work_item` |
| `fact_work_item_transition` | `cm warehouse facts` | `work_item_state` |
| `fact_work_item_revision` | `cm warehouse facts` | `work_item` |
| `fact_work_item_release` | `cm warehouse facts` | `work_item_release` |
| `fact_pull_request` | `cm warehouse facts` | `pull_request` and `pull_request_vote` |
| `fact_atc_run` | `cm warehouse facts` | `atc_run` |
| `fact_atc_measure` | `cm warehouse facts` | `atc_measure` |
| `fact_release` | `cm warehouse facts` | `tag` |
| `fact_pi_objective` | `cm warehouse facts` | `pi_objective` |
| `fact_install` | `cm warehouse facts` | `install` |
| `fact_site_expected` | `cm warehouse facts` | `site_expected` |
| `fact_submission` | `cm warehouse facts` | `submission` |
| `fact_release_scan` | `cm warehouse facts` | `release_scan` |
| `fact_design_finding` | `cm warehouse facts` | `design_finding` |
| `fact_design_reading` | `cm warehouse facts` | `design_object` |
| `fact_code_count` | `cm status lines --month` and `--release-end` | The line's clone, read with Git |
| `load_control` | Each warehouse load | The load's own run |

To list the tables of the CM database that have 0 rows, run this in SQL Server Management Studio on `<cm-database>`. It lists each table whose row count is 0, with its schema.

```sql
SELECT s.name AS [schema], t.name AS [table]
FROM sys.tables AS t
JOIN sys.schemas AS s ON s.schema_id = t.schema_id
JOIN sys.partitions AS p ON p.object_id = t.object_id AND p.index_id IN (0, 1)
GROUP BY s.name, t.name
HAVING SUM(p.rows) = 0
ORDER BY s.name, t.name;
```

Each table it lists has 0 rows for the reason the tables above give beside it.
