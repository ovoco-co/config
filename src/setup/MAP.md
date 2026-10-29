# System Map

This page follows a change through the configuration management system, from the customer's change request to the warehouse. For each stage it gives the folder the files are in, the commands that move them on, and the tables those commands fill. The configuration management lead keeps a copy with the workspace's values in it, `MAP.md` at the top of the workspace folder, and traces a change by it. [Records](Records.md) gives the columns of the store's tables, and [Warehouse Tables](Warehouse-Tables.md) the columns of the warehouse's.

## Your Copy

[Fill The Manual With Your Values](../Tasks/Fill-The-Manual-With-Your-Values.md) writes this page with your values under each command. The settings file gives most of them. Give the rest on lines of the `manual` section.

| Placeholder | What to give |
| --- | --- |
| `<export-folder>` | The folder the customer's change request exports arrive in |
| `<clone-folder>` | Your clone of the code repository |
| `<requirements-folder>` | The clone's folder of high level requirements, where ATC's converted files go |
| `<media-folder>` | The folder of the release's media |
| `<release-values-file>` | The release values sheet CMDB-kit's exchange writes |
| `<records-folder>` | The folder of the record export, `output\records` in the workspace folder |
| `<cmdb-workspace-folder>` | CMDB-kit's workspace folder |

Fill the manual, then copy this page to the top of the workspace folder. `<docs-folder>` is the kit's `docs` folder.

PowerShell:

```powershell
cm record manual <docs-folder>
Copy-Item <workspace-folder>\output\manual\Reference\System-Map.md <workspace-folder>\MAP.md
```

PowerShell, with your values:

```powershell
cm record manual C:\Users\Artist\projects\cm-kit\docs
Copy-Item C:\cm\projects\cm-workspace\output\manual\Reference\System-Map.md C:\cm\projects\cm-workspace\MAP.md
```

Bash:

```bash
cm record manual <docs-folder>
cp <workspace-folder>/output/manual/Reference/System-Map.md <workspace-folder>/MAP.md
```

Bash, with your values:

```bash
cm record manual /c/Users/Artist/projects/cm-kit/docs
cp /c/cm/projects/cm-workspace/output/manual/Reference/System-Map.md /c/cm/projects/cm-workspace/MAP.md
```

The first command prints the count of pages and blocks it filled. The copy prints no line.

## Change Request

The customer's export arrives in the export folder, one document for each change request. `cm intake convert` records each change request in the store's `change_request` table. `cm intake create` makes a Feature and a branch on the server for each one. `cm intake list` shows each change request beside its Feature. [Convert A Change Request Export](../Tasks/Convert-A-Change-Request-Export.md) gives the steps.

PowerShell:

```powershell
Get-ChildItem <export-folder>
cm intake convert <export-folder>
cm intake create
cm intake list
```

PowerShell, with your values:

```powershell
Get-ChildItem C:\cm\projects\cm-workspace\inputs\cr-exports
cm intake convert C:\cm\projects\cm-workspace\inputs\cr-exports
cm intake create
cm intake list
```

Bash:

```bash
ls <export-folder>
cm intake convert <export-folder>
cm intake create
cm intake list
```

Bash, with your values:

```bash
ls /c/cm/projects/cm-workspace/inputs/cr-exports
cm intake convert /c/cm/projects/cm-workspace/inputs/cr-exports
cm intake create
cm intake list
```

## Requirement Files

The requirements developer copies the export into the clone's `requirements\cr-exports` folder, and ATC's converter writes the requirement file of each change request. The completed files go in the requirements folders that `atc_config.yaml` names, and reach the integration branch by a pull request. The store has them once a build's ATC run is collected. [Write Requirement Files From A Change Request Export](../Tasks/Write-Requirement-Files-From-A-Change-Request-Export.md) gives the steps.

PowerShell:

```powershell
Get-ChildItem <clone-folder>\requirements\cr-exports
Get-ChildItem <requirements-folder>
```

PowerShell, with your values:

```powershell
Get-ChildItem C:\cm\projects\CM-System\requirements\cr-exports
Get-ChildItem C:\cm\projects\CM-System\high_level_requirements
```

Bash:

```bash
ls <clone-folder>/requirements/cr-exports
ls <requirements-folder>
```

Bash, with your values:

```bash
ls /c/cm/projects/CM-System/requirements/cr-exports
ls /c/cm/projects/CM-System/high_level_requirements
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

Bash:

```bash
cm record load work-items
cm record load code
cm record load files
cm change list
```

## ATC Run

Each build stores ATC's run in a folder of its own under the evidence store, named for the build. The `run.json` file in that folder is the run's record. `cm pipeline collect` reads the runs the store lacks into its ATC tables, and `cm pipeline runs --verify` checks each stored run's files. [Use ATC With The Kit](../Tasks/Use-ATC-With-The-Kit.md) gives the steps.

PowerShell:

```powershell
Get-ChildItem -Recurse -Filter run.json <evidence-store>
cm pipeline collect
cm pipeline runs --verify
```

PowerShell, with your values:

```powershell
Get-ChildItem -Recurse -Filter run.json C:/cm/evidence
cm pipeline collect
cm pipeline runs --verify
```

Bash:

```bash
find <evidence-store> -name run.json
cm pipeline collect
cm pipeline runs --verify
```

Bash, with your values:

```bash
find C:/cm/evidence -name run.json
cm pipeline collect
cm pipeline runs --verify
```

## Release

The build engineer tags the release on the integration branch, and the tag load reads it. The release commands write their reports to `output\reports` and their evidence to `output\evidence` in the workspace folder. The media folder has the release's files, and the release values sheet has the values of its Software Version Description. `<tag>` is the release's tag. [Load And Audit A Release](../Tasks/Load-And-Audit-A-Release.md) and [Write The Software Version Description](../Tasks/Write-The-Software-Version-Description.md) give the steps.

PowerShell:

```powershell
cm record load tags
cm release audit <tag>
cm release problems <tag>
cm release media <tag> <media-folder>
cm release values <release-values-file>
cm release svd <tag>
Get-ChildItem <workspace-folder>\output\reports
```

PowerShell, with your values:

```powershell
cm record load tags
cm release audit <tag>
cm release problems <tag>
cm release media <tag> C:\cm\projects\cm-workspace\inputs\media\Release-6.0.0-FR-B1
cm release values C:\cm\projects\cm-workspace\inputs\exchange\release-values.csv
cm release svd <tag>
Get-ChildItem C:\cm\projects\cm-workspace\output\reports
```

Bash:

```bash
cm record load tags
cm release audit <tag>
cm release problems <tag>
cm release media <tag> <media-folder>
cm release values <release-values-file>
cm release svd <tag>
ls <workspace-folder>/output/reports
```

Bash, with your values:

```bash
cm record load tags
cm release audit <tag>
cm release problems <tag>
cm release media <tag> /c/cm/projects/cm-workspace/inputs/media/Release-6.0.0-FR-B1
cm release values /c/cm/projects/cm-workspace/inputs/exchange/release-values.csv
cm release svd <tag>
ls /c/cm/projects/cm-workspace/output/reports
```

## Configuration Items

CMDB-kit keeps the configuration items as data files in its workspace folder, and `cmdb records load` writes them into the `cm` tables of the CM database. `cmdb exchange write` writes the sheets cm-kit loads, the release values sheet among them. Run these in a terminal with CMDB-kit's environment active, as CMDB-kit's manual gives.

PowerShell:

```powershell
Get-ChildItem <cmdb-workspace-folder>\model\data
cmdb records load
```

PowerShell, with your values:

```powershell
Get-ChildItem C:\cm\projects\cmdb-workspace\model\data
cmdb records load
```

Bash:

```bash
ls <cmdb-workspace-folder>/model/data
cmdb records load
```

Bash, with your values:

```bash
ls /c/cm/projects/cmdb-workspace/model/data
cmdb records load
```

## Warehouse

`cm record export` writes the records the warehouse reads into the records folder. `cm warehouse dimensions` brings the dimensions to the `cm` tables, and `cm warehouse facts` loads the facts from the export. [Export The Records For The Warehouse](../Tasks/Export-The-Records-For-The-Warehouse.md) and [Load The Warehouse](../Tasks/Load-The-Warehouse.md) give the steps.

PowerShell:

```powershell
cm record export --type work_item --type work_item_state --type install --type iteration --type work_item_release --type pi_objective --type pull_request --type pull_request_vote --type atc_run --type atc_measure --type tag --type submission --type release_scan --type design_finding --type design_object --type site_expected
cm warehouse dimensions
cm warehouse facts --from <records-folder>
cm warehouse control
```

PowerShell, with your values:

```powershell
cm record export --type work_item --type work_item_state --type install --type iteration --type work_item_release --type pi_objective --type pull_request --type pull_request_vote --type atc_run --type atc_measure --type tag --type submission --type release_scan --type design_finding --type design_object --type site_expected
cm warehouse dimensions
cm warehouse facts --from C:\cm\projects\cm-workspace\output\records
cm warehouse control
```

Bash:

```bash
cm record export --type work_item --type work_item_state --type install --type iteration --type work_item_release --type pi_objective --type pull_request --type pull_request_vote --type atc_run --type atc_measure --type tag --type submission --type release_scan --type design_finding --type design_object --type site_expected
cm warehouse dimensions
cm warehouse facts --from <records-folder>
cm warehouse control
```

Bash, with your values:

```bash
cm record export --type work_item --type work_item_state --type install --type iteration --type work_item_release --type pi_objective --type pull_request --type pull_request_vote --type atc_run --type atc_measure --type tag --type submission --type release_scan --type design_finding --type design_object --type site_expected
cm warehouse dimensions
cm warehouse facts --from /c/cm/projects/cm-workspace/output/records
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

The store is `record.db` in the workspace folder. Each table fills when the command beside it runs, and stays empty where the team does not run it. `cm record status` lists each table with its rows.

| Table | Stage | Filled by |
| --- | --- | --- |
| `change_request` | Change Request | `cm intake convert` |
| `work_item` | Pull Request | `cm record load work-items` |
| `work_item_state` | Pull Request | `cm record load work-items` |
| `work_item_field` | Pull Request | `cm record load work-items` |
| `work_item_state_category` | Pull Request | `cm record load work-items` |
| `iteration` | Pull Request | `cm record load work-items` |
| `commit` | Pull Request | `cm record load code` |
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
| `release_scan` | Release | `cm release scans` |
| `release_decision` | Release | `cm release confirm`, `cm release promote`, and `cm release exception` |
| `design_object` | Release | `cm release design` |
| `design_finding` | Release | `cm release design-check` and `cm release design-audit` |
| `pi_objective` | Release | `cm record load objectives` |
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
| `transfer` | Warehouse | `cm transfer request` |
| `transfer_item` | Warehouse | `cm transfer request` |
| `receipt` | Configuration Items | `cm transfer receipt` |
| `receipt_item` | Configuration Items | `cm transfer receipt` |

## CM Database Tables

The CM database has the configuration items in its `cm` tables, one table for each type of CMDB-kit's model. A `cm` table is empty where CMDB-kit's workspace has no record of its type. The data folder of CMDB-kit's workspace has a file for each type with records, which the Configuration Items stage lists. A `cm` table whose name has two underscores, such as `service__policies`, links the records of one type to others by one attribute. It is empty where no record of its type names a record in that attribute.

The warehouse's tables are in the `wh` schema, or the schema the settings file's `warehouse` section names. A dimension is empty where the `cm` table it reads is empty. A fact is empty where the store table it loads from was empty at the export.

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
| `load_control` | Each warehouse load | The load's own run |

To list the empty tables of the CM database, run this in SQL Server Management Studio on `<cm-database>`. It lists each table with no row, with its schema.

```sql
SELECT s.name AS [schema], t.name AS [table]
FROM sys.tables AS t
JOIN sys.schemas AS s ON s.schema_id = t.schema_id
JOIN sys.partitions AS p ON p.object_id = t.object_id AND p.index_id IN (0, 1)
GROUP BY s.name, t.name
HAVING SUM(p.rows) = 0
ORDER BY s.name, t.name;
```

Each table it lists is empty for the reason the tables above give beside it.
