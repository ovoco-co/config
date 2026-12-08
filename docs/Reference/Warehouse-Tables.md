# Warehouse Tables

The warehouse's tables are in the schema `wh`, or in the schema the settings file's `warehouse` section names. The dashboard authors and the database designer read it. Warehouse on [Reports](../User-Guide/cm-kit/Reports.md) explains how a dimension keeps its rows. Each table and column also has its description in the database, which SQL Server Management Studio shows.

## Dimensions

A dimension is a table of the configuration items of one type, read from that type's CM table in the CM database.

| Table | CM table it reads | Configuration items of the type |
| --- | --- | --- |
| `dim_system` | `system` | System, which is a product |
| `dim_software` | `software` | Software, which is a product component |
| `dim_product_version` | `version` | Version, which is a release |
| `dim_site` | `actual_location` | Actual Location, which is a site |
| `dim_site_system` | `fielded_capability` | Fielded Capability, which is a site system |
| `dim_capability_configuration` | `capability_configuration` | Capability Configuration, which is a deployment |
| `dim_information` | `information` | Information, which is a document |
| `dim_service` | `service` | Service, which is a shared service |

Each dimension has the columns of the next table. Between `name` and `effective_from` it has a column for each reference, number, flag, date, and text column of its CM table, apart from `id`, `name`, `created_at`, and `updated_at`. A column of another type is left out.

| Column | Value |
| --- | --- |
| `<dimension>_key` | The row's key, such as `dim_site_key`. -1 is the unknown row |
| `natural_key` | The Name in lower case with the spaces at either end taken off. A fact joins by it |
| `name` | The Name as the record spells it |
| `effective_from` | When the row came into effect |
| `effective_to` | When the item's next row, or its retirement, took its place. NULL while the row is in effect |
| `is_current` | 1 for the row in effect today |
| `row_status` | `retired` on the last row of an item that is gone, `unknown` on the unknown row, and `current` on the others |

A column from the CM table keeps that column's name and kind.

| The CM table's column | The dimension's column |
| --- | --- |
| Text | Text of any length, with the same name |
| A whole number | A whole number, with the same name |
| A flag of 0 or 1 | A flag, with the same name |
| A date | A date, with the same name |
| A reference to another configuration item, such as `location_id` | The Name of the item it refers to, in a column named with the `_id` dropped, such as `location` |
| A reference to an item of one of several types, a column for each type, such as `version`'s `of_system_id` and `of_software_id` | The Name of the item the filled column refers to, in one column named for the reference, such as `of` |
| A link table that lists several items for one record, such as `system__companion_products` | The Names of the items, joined by `;` in the order the link table gives, in a column named for the list, such as `companion_products` |

Two dimensions are read from the record export, not from a CM table, and `cm warehouse facts` loads them with the facts. Their `natural_key` and `name` take a path of up to 512 characters, as the facts' path columns do.

| Table | What it keeps | Its own columns |
| --- | --- | --- |
| `dim_iteration` | Each iteration of the project, from the export's `iteration` file, its path as `name`, written as a work item names it. An export that lacks the file leaves the dimension as it was | `start` and `finish`, its first and last day, NULL where the iteration's dates are blank on the server. `increment`, the program increment of the settings file's `work_tracking.increments` section whose iteration path is the iteration's, or one above it |
| `dim_area_path` | Each area path the work items' revisions name, which names a team | The columns each dimension has, and those alone |

`dim_information`'s `delivered_under` is the Name of the CDRL the document is delivered under. The CMDB module's Name for a CDRL starts with the contract number and the delivery order's number, then gives the CDRL's number and title. So two contracts' `A001` read as two values. A dashboard counts a contract's documents by the contract number at the start of `delivered_under`.

## Work Item Transitions

`fact_work_item_transition` has a row for each state change of a work item. A network, a work item number, and a revision together name one row, so each network's work item 7 has its own rows. A work item's last move gives its type and parent as they stand, so a work item put under a parent after its last state change is counted under that parent. Each move before it gives those of its own revision. When the work item moves again, the facts load gives the row that was last its own revision's type and parent, and counts it as changed.

| Column | Value |
| --- | --- |
| `fact_work_item_transition_key` | The row's key |
| `work_item_number` | The work item that moved |
| `revision` | The work item's revision this move is |
| `work_item_type` | The work item's type at that revision, or at its latest revision where the export lacks a row for that one. On the work item's latest move, its type at its latest revision |
| `from_state` | The state it left. NULL for the move that created it |
| `to_state` | The state it moved to |
| `changed_at` | When it moved, in UTC |
| `changed_by` | Who moved it, as Azure DevOps Server names them |
| `parent_number` | The work item's parent at that revision, or at its latest revision where the export lacks a row for that one. On the work item's latest move, its parent at its latest revision. NULL for a work item whose Parent link is blank |
| `iteration_path`, `area_path`, `story_points`, `severity`, `state_category`, `title`, `planned_increment`, `change_type`, `cause`, `board_priority`, `found_in_release`, `duplicate_of` | The work item's values at that revision, or at the latest revision before it where the export lacks a row for that one, as `fact_work_item_revision` gives them. The latest move keeps its own revision's values |

## Work Item Revisions

`fact_work_item_revision` has a row for each revision of a work item, so a metric reads a work item's points, iteration, and state on any day, including a change that left the state as it was. A network, a work item number, and a revision together name one row.

| Column | Value |
| --- | --- |
| `fact_work_item_revision_key` | The row's key |
| `work_item_number` | The work item |
| `revision` | The revision |
| `changed_at` | When the revision was made, in UTC |
| `work_item_type` | The work item's type at that revision |
| `state` | Its state at that revision |
| `parent_number` | Its parent at that revision. NULL for a work item whose Parent link is blank |
| `iteration_path` | The iteration it was in, as the work item names it |
| `area_path` | Its area path, which names the team |
| `story_points` | Its story points, from the field the settings file's `story_points_field` line names. NULL for a type that lacks the field, and for a revision with the field blank |
| `severity` | Its severity, from the field `severity_field` names. NULL for a type that lacks the field, and for a revision with the field blank |
| `state_category` | The category the server gives its state: `Proposed`, `InProgress`, `Resolved`, `Completed`, or `Removed`. The categories differ by type, so a Bug's `Resolved` is `Resolved` and a User Story's is `InProgress` |
| `title` | Its title at that revision |
| `planned_increment` | The program increment it names, from the field the settings file's `planned_increment_field` line names. NULL for a revision with the field blank |
| `change_type` | Its change request type, from the Feature field the `intake.fields` section maps the `category_field` export field to. The settings file's `intake.categories` section maps it to `ER` or `DR`. NULL until the settings file has those lines, and for a revision with the field blank |
| `cause` | Its Cause, from the field the settings file's `cause_field` line names. NULL for a revision with the field blank |
| `board_priority` | The priority the board gave it, from the field `board_priority_field` names. NULL for a revision with the field blank |
| `found_in_release` | The release it was found in, from the field `found_in_release_field` names. NULL for a revision with the field blank |
| `duplicate_of` | The work item its Duplicate Of link names. NULL for a work item whose Duplicate Of link is missing |

## Delivering Releases

`fact_work_item_release` has a row for each work item a completed pull request links, with the earliest release that delivers it. That release is the tag that reaches a commit the work item's completed pull requests brought, or their merge commits, and reaches the fewest commits. The tag load writes it in the store, and the facts load reads it from the export's `work_item_release` file. A network, a workspace, and a work item number together name one row. An export that lacks the file leaves the table as it was.

| Column | Value |
| --- | --- |
| `fact_work_item_release_key` | The row's key |
| `work_item_number` | The work item |
| `tag` | The release's tag |
| `repository` | The repository the tag is in |
| `tagged_at` | When the tag was made, in UTC |

## PI Objectives

`fact_pi_objective` has a row for each PI objective and load of the release train's sheet, from the export's `pi_objective` file, which `cm record load objectives` writes. A network, a workspace, an increment, an area path, an objective, and the load's time together name one row, so each load keeps its rows. An export that lacks the file leaves the table as it was. The area path joins `dim_area_path` by its natural key.

| Column | Value |
| --- | --- |
| `fact_pi_objective_key` | The row's key |
| `increment` | The program increment |
| `area_path` | The team's area path |
| `objective` | The objective |
| `committed` | 1 for a committed objective, 0 for an uncommitted one |
| `planned` | The business value planned, from 1 to 10 |
| `achieved` | The business value achieved, from 1 to 10. NULL for a row whose `Achieved value` cell was blank in the sheet |
| `loaded_at` | When the load read the sheet, in UTC |

## ATC Measures

`fact_atc_measure` has a row for each measure of each ATC run, from the export's `atc_measure` file, with the run's build and commit from its `atc_run` file. `cm pipeline collect` writes both. A measure is a number in one of the run's summary exports, named by the export's kind and the number's path in the export. See ATC Collection Report on [Reports](Reports.md). A network, a workspace, a repository, a build, an attempt, a kind, a part, and a measure together name one row. An export that lacks the `atc_measure` file leaves the table as it was. A measure reads by build, and by release through the commit its tag names.

| Column | Value |
| --- | --- |
| `fact_atc_measure_key` | The row's key |
| `project` | The project the run built |
| `repository` | The repository the run built |
| `build_id` | The build |
| `job_attempt` | The build's attempt |
| `branch` | The branch the build ran on |
| `commit_hash` | The commit the build ran on |
| `kind` | The export's kind, such as `code-coverage-summary` or `traceability-summary` |
| `part` | The test type or the part of the project the export's record names, or the empty string `''` for the project as a whole |
| `measure` | The number's path in the export, such as `code_coverage_details.covered_statements` |
| `value` | The number. A field the export writes as `true` or `false` reads 1 or 0 |

## Pull Requests

`fact_pull_request` has a row for each pull request, from the export's `pull_request` and `pull_request_vote` files, which the code load writes. A network, a workspace, a repository, and a pull request number together name one row. An export that lacks the `pull_request` file leaves the table as it was. The table keeps each pull request's review result and its counts of votes, and leaves out each person's name.

| Column | Value |
| --- | --- |
| `fact_pull_request_key` | The row's key |
| `repository` | The repository the pull request is in |
| `pull_request_number` | The pull request's number |
| `target_branch` | The branch it merges into |
| `status` | `active`, `completed`, or `abandoned` |
| `opened_at` | When it was opened, in UTC |
| `completed_at` | When it was closed, in UTC. NULL while it is active |
| `review` | `reviewed` where a person other than its author approved it, `self-approved` where only its author did, and `no approval` otherwise |
| `approvals` | The count of approving votes from people other than its author |
| `rejections` | The count of rejecting votes |
| `policy_bypassed` | 1 where its completion bypassed the branch's policies, 0 otherwise |

## ATC Runs

`fact_atc_run` has a row for each ATC run, from the export's `atc_run` file, which `cm pipeline collect` writes. A network, a workspace, a repository, a build, and an attempt together name one row. An export that lacks the file leaves the table as it was. A run joins its measures in `fact_atc_measure` by the same repository, build, and attempt.

| Column | Value |
| --- | --- |
| `fact_atc_run_key` | The row's key |
| `project` | The project the run built |
| `repository` | The repository the run built |
| `build_id` | The build |
| `job_attempt` | The build's attempt |
| `branch` | The branch the build ran on, or the merge of a pull request's build |
| `commit_hash` | The commit the build ran on |
| `job_status` | The job's status when ATC stored the run, such as `Succeeded`, `SucceededWithIssues`, or `Failed` |
| `stored_at` | When ATC stored the run's evidence, in UTC |

## Releases

`fact_release` has a row for each tag, from the export's `tag` file, which the tag load writes. A network, a workspace, and a tag together name one row. An export that lacks the file leaves the table as it was. A status report reads a tag as a release where its name matches a form in the settings file's `release.types`. The table leaves out each person's name.

| Column | Value |
| --- | --- |
| `fact_release_key` | The row's key |
| `tag` | The tag's name |
| `repository` | The repository the tag is in |
| `commit_hash` | The commit the tag names |
| `tagged_at` | When the tag was made, in UTC |

## Submissions

`fact_submission` has a row for each submission of a deliverable, from the export's `submission` file, which `cm document submissions` writes. A network, a workspace, a contract, a delivery order, a deliverable, and a due day together name one row. An export that lacks the file leaves the table as it was.

| Column | Value |
| --- | --- |
| `fact_submission_key` | The row's key |
| `contract` | The contract the deliverable is on, or the empty string `''` |
| `delivery_order` | The delivery order the deliverable is on, or the empty string `''` |
| `deliverable` | The deliverable's number |
| `document` | The document it delivers |
| `revision` | The revision it delivers |
| `due` | The day it was due |
| `submitted` | The day it was submitted. NULL until the submission |
| `decision` | The customer's decision, `approved`, `approved with comments`, or `disapproved`. NULL until the decision |
| `decided` | The day of the decision |

## Scan Results

`fact_release_scan` has a row for each release, scan tool, and category, from the export's `release_scan` file, which the scans load writes. A network, a workspace, a tag, a tool, and a category together name one row. An export that lacks the file leaves the table as it was.

| Column | Value |
| --- | --- |
| `fact_release_scan_key` | The row's key |
| `tag` | The release's tag |
| `tool` | The scan tool |
| `category` | The category of the findings, or a SARIF result's level |
| `findings` | The count of findings |
| `scanned_on` | The day of the scan |
| `source` | `sheet` or `sarif` |

## Design Findings

`fact_design_finding` has a row for each database design finding of a release, from the export's `design_finding` file, which the database design audit writes. A network, a workspace, a tag, and a finding together name one row. An export that lacks the file leaves the table as it was.

| Column | Value |
| --- | --- |
| `fact_design_finding_key` | The row's key |
| `tag` | The release's tag |
| `database` | The database |
| `source` | The check that found it |
| `finding` | The finding's id |
| `change` | The change that answers it, or NULL |
| `found_at` | When it was last found, in UTC |

## Design Readings

`fact_design_reading` has a row for each release, database, and side whose design was read, from the export's `design_object` file, which the design load writes. The facts load counts the objects of each reading, and keeps the latest time read. A network, a workspace, a release, a database, and a side together name one row. An export that lacks the file leaves the table as it was.

| Column | Value |
| --- | --- |
| `fact_design_reading_key` | The row's key |
| `release` | The release whose design was read |
| `database` | The database |
| `side` | `designed` or `delivered` |
| `objects` | The count of objects read |
| `read_at` | When it was last read, in UTC |

## Lines Of Code

`fact_code_count` has a row for each line, entry, class, and language: the files and the lines at the entry's commit, and the change since the commit it is counted from. `cm status lines --month` and `--release-end` write it, and no export or facts load does. A network, a workspace, a repository, a branch, the kind of entry, its name, a class, and a language together name one row. Counting an entry again deletes its rows and writes the new ones.

| Column | Value |
| --- | --- |
| `fact_code_count_key` | The row's key |
| `repository` | The line's repository |
| `branch` | The line's branch |
| `entry_kind` | `month` or `release` |
| `entry_name` | The month, `YYYY-MM`, or the release's tag |
| `release_name` | The release the month's work is toward, or the release the tag is |
| `commit_id` | The commit counted |
| `from_commit` | The commit the change is counted from, empty for a line's first month |
| `class` | `source` or `generated` |
| `language` | The language, or `Total` on the source total |
| `files` | The files of the class and language at the commit |
| `lines` | Their physical lines |
| `lines_added`, `lines_removed` | The lines added and removed since `from_commit` |
| `churn_added`, `churn_removed` | With `--churn`, the lines each merge between the two commits added and removed |
| `lines_modified` | With `--modified`, the estimate of the lines changed |
| `counted_by` | The account that ran the count |
| `counted_at` | When it ran, in UTC |

## Expected Site Systems

`fact_site_expected` has a row for each site system the expected sheet names, from the export's `site_expected` file, which `cm install expect` writes. A network, a workspace, a site, and a system together name one row. An export that lacks the file leaves the table as it was.

| Column | Value |
| --- | --- |
| `fact_site_expected_key` | The row's key |
| `site` | The site's name as the sheet spells it |
| `system` | The system's name as the sheet spells it |
| `release` | The release expected |
| `updates` | The updates expected, separated by `;` |

## Installs

`fact_install` has a row for each install at a site system. A network, a workspace, and an install number together name one row. Each store numbers its installs from 1, so the workspace keeps the installs of two workspace folders on one network apart.

| Column | Value |
| --- | --- |
| `fact_install_key` | The row's key |
| `install_number` | The install's number in the kit's record |
| `dim_site_key` | The site, as it was on the install's day |
| `dim_site_system_key` | The site system, as it was on the install's day |
| `dim_product_version_key` | The release installed, as it was on the install's day |
| `site` | The site's name as the install report spells it |
| `site_system` | The site system's name as the install report spells it |
| `release` | The release as the install report spells it |
| `updates` | The updates installed, separated by `;` |
| `media` | The media the install used |
| `installed_on` | The day of the install |
| `installed_by` | Who installed it |
| `case_name` | The case the install was made under |

Each fact table also says where each row came from, in four more columns. `evidence_origin` reads `observed`, which means a record of this workspace. `observed_in_run` gives the workspace and the time of the export that added the row or last changed it. `network` and `workspace` are the network and the workspace whose export the row came from, as the export's manifest states them. A dashboard reads the rows of every network together, a count for one network filters on `network`, and a count for one project's folder on `workspace` as well. Each network numbers its own work items, so a work item's last move is the row with the highest revision among the rows of that work item and its network.

A row loaded before the warehouse had the `network` or the `workspace` column has NULL in those columns. The first facts load whose export has the row's work item and revision, or its install, gives the row that export's network and workspace and counts it as changed. The load after that leaves the row as it is.

## Load Control

`load_control` has a row for each load, `dimensions` or `facts`, in each workspace on each network. A load writes its row when it runs to its end, in the same transaction as its changes. A load that fails leaves the row as it was. The dimension load writes the row of the settings file's workspace and network, and the facts load the row of the export's.

| Column | Value |
| --- | --- |
| `load_control_key` | The row's key |
| `loader` | `dimensions` or `facts` |
| `network` | The network the load ran for |
| `workspace` | The workspace the load ran for |
| `last_run` | When the load last ran to its end, in UTC |
| `watermark` | For the facts load, the time of the export it loaded. NULL for the dimension load |
| `message` | The counts the load showed |

A facts load that exits 1, for a Name missing from each dimension, runs to its end and writes its row. Loading an export written before the last one moves the watermark of its row back to that export's time.

Read the table from the workspace folder. The command reads the warehouse the settings file's `warehouse` section names, with the same sign-in as the loads.

PowerShell:

```powershell
cm warehouse control
```

Git Bash:

```bash
cm warehouse control
```

The kit shows a row for each load that has run. A row names the workspace and the network the load ran for, and gives the time it ran and the counts it showed.
