# Command reference

Every `cm` command with its arguments and options. This page is generated from the command
line parser by `tools/command_reference.py`; don't edit it by hand. Regenerate it after a change
to any command's arguments.

Every command also takes the global options before the module name:

| Option | Meaning |
| --- | --- |
| `--workspace <folder>` | The workspace folder. Default: `CM_WORKSPACE`, else the current folder. |
| `--json` | Print results as JSON. |
| `--project <name>` | Report on one project's repositories and work items only. |
| `--version` | Print the kit's version. |

## Modules

- [`record`](#record): the record store and its loaders
- [`intake`](#intake): change requests from the export to approved Features
- [`change`](#change): what each commit on the integration branch is tied to
- [`settings`](#settings): the settings files
- [`workspace`](#workspace): the workspace folder and its upgrade
- [`pipeline`](#pipeline): the steps a pipeline runs
- [`release`](#release): the releases, read from the tags in the store
- [`install`](#install): what the sites should run and what they run
- [`document`](#document): controlled documents and their deliveries
- [`transfer`](#transfer): transfers between the networks
- [`excerpt`](#excerpt): the components a change touched
- [`service`](#service): the shared services and their requests
- [`governance`](#governance): findings, acceptances, and approvals
- [`status`](#status): the status reports, read from the store
- [`project`](#project): the project's process on the server
- [`warehouse`](#warehouse): the warehouse's tables, dimensions, and facts
- [`cmdb`](#cmdb): the CM database and its records (cmdb-kit 0.25.21)
- [`platform`](#platform): the platform team's baselines, fielded and lab (cm-kit-platform 0.25.21)

## record

The record store and its loaders.

### `cm record start`

Write the settings file from its values and create the store.

```text
cm record start [-h] [--name NAME] [--network NETWORK] [--clone CLONE] [--collection COLLECTION] [--project PROJECT] [--token-variable TOKEN_VARIABLE] [--repository REPOSITORY] [--integration-branch INTEGRATION_BRANCH] [--dry-run]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--name` `<name>` | option | the workspace's name, by default the folder's |
| `--network` `<network>` | option | the network this folder is on, by default local |
| `--clone` `<clone>` | option | a clone of a repository to read the server from; once for each repository |
| `--collection` `<collection>` | option | the collection's address on the server |
| `--project` `<project>` | option | the project the work items are in |
| `--token-variable` `<token-variable>` | option | the variable the token is in |
| `--repository` `<repository>` | option | a repository with no clone, as <name>=<integration-branch>, once for each; or one repository's name, with --integration-branch |
| `--integration-branch` `<integration-branch>` | option | the branch pull requests complete into |
| `--dry-run` | option | print what it would make |

### `cm record create`

Create the record store in the workspace folder.

```text
cm record create [-h]
```

### `cm record status`

Count the rows of each record type.

```text
cm record status [-h]
```

### `cm record join`

Copy a project workspace's records into the store.

```text
cm record join [-h] [--dry-run] project-workspace
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<project-workspace>` | required | the project workspace's folder |
| `--dry-run` | option | name the counts, write nothing |

### `cm record types`

List the record types and their fields.

```text
cm record types [-h] [--markdown]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--markdown` | option | print the records reference page |

### `cm record find`

Name the records a file or its checksum is.

```text
cm record find [-h] <file-or-sha256>
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<<file-or-sha256>>` | required | a file, or its SHA-256 |

### `cm record fields`

List a work item type's fields on the server.

```text
cm record fields [-h] <work-item-type>
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<<work-item-type>>` | required | the type, such as Feature |

### `cm record model`

Write the kit's modules and record types for a modeling tool.

```text
cm record model [-h]
```

### `cm record manual`

Write the manual with your values beside each command.

```text
cm record manual [-h] [--with <docs-folder>] <docs-folder>
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<<docs-folder>>` | required | the kit's docs folder |
| `--with` `<<docs-folder>>` | option | another kit's docs folder to add to the manual, such as atcv1's |

### `cm record export`

Write the records as CSV files for the warehouse, in the output folder.

```text
cm record export [-h] [--type TYPE]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--type` `<type>` | option | a record type to write; default every one |

### `cm record load`

Load records from a system the team uses.

```text
cm record load [-h] [--repository REPOSITORY] [--dry-run] [--reload] {work-items,code,tags,files,objectives,people} [sheet]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<loader>` | required | which loader to run One of: `work-items`, `code`, `tags`, `files`, `objectives`, `people`. |
| `<sheet>` | optional | objectives only: the release train's sheet |
| `--repository` `<repository>` | option | files only: a repository the settings file lists; default its default |
| `--dry-run` | option | print what would be written and write nothing |
| `--reload` | option | work-items only: read each revision again and fill the values the store lacks |

## intake

Change requests from the export to approved features.

### `cm intake convert`

Record the change requests of an export.

```text
cm intake convert [-h] [--dry-run] [--repository REPOSITORY] export
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<export>` | required | the export folder, one document per change request |
| `--dry-run` | option | print the report and write nothing |
| `--repository` `<repository>` | option | the repository the change requests are work on; default the one whose clone the export folder is in |

### `cm intake create`

Create a Feature and its branch for each change request.

```text
cm intake create [-h] [--dry-run] [--repository REPOSITORY]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--dry-run` | option | print the plan and send no create |
| `--repository` `<repository>` | option | the repository to branch in; default the settings file's default |

### `cm intake list`

List the change requests with their approval.

```text
cm intake list [-h]
```

## change

What each commit on the integration branch is tied to.

### `cm change list`

List the integration branch's commits with their status.

```text
cm change list [-h] [--repository REPOSITORY]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--repository` `<repository>` | option | list this repository's integration branch in place of the code section's |

### `cm change show`

Show a change's pull requests, votes, and commits.

```text
cm change show [-h] id
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<id>` | required | the change's work item id |

## settings

The settings files.

### `cm settings check`

Audit each repository's settings against the app's.

```text
cm settings check [-h]
```

### `cm settings show`

Show a repository's settings and their files.

```text
cm settings show [-h] --repository REPOSITORY
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--repository` `<repository>` | required | the repository to show |

## workspace

The workspace folder and its upgrade.

### `cm workspace upgrade`

Back up, move the store to the latest format, and pin the kit.

```text
cm workspace upgrade [-h] [--dry-run] [--kit KIT] [--wheels WHEELS]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--dry-run` | option | list each change and leave the workspace as it is |
| `--kit` `<kit>` | option | the cm-kit version to upgrade to, from the wheel folder |
| `--wheels` `<wheels>` | option | the wheel folder; default the local file's kit.wheels |

### `cm workspace environment`

Build the environment of the kit the workspace pins.

```text
cm workspace environment [-h] [--wheels WHEELS]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--wheels` `<wheels>` | option | the wheel folder; default the local file's kit.wheels |

### `cm workspace wheels`

List the wheels that no pin uses, and delete them with --delete.

```text
cm workspace wheels [-h] [--delete] [--wheels WHEELS] [--folder FOLDER]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--delete` | option | delete the unused wheels |
| `--wheels` `<wheels>` | option | the wheel folder; default the local file's kit.wheels |
| `--folder` `<folder>` | option | another wheel folder, of which the newest of each package is kept |

## pipeline

The steps a pipeline runs.

### `cm pipeline gate`

Stop a build whose commit is not tied to an approved change.

```text
cm pipeline gate [-h] [--commit COMMIT] [--no-load] [--stop] [--repository REPOSITORY]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--commit` `<commit>` | option | the commit; default BUILD_SOURCEVERSION |
| `--no-load` | option | judge from the store as it is |
| `--stop` | option | stop on a flagged commit inside a report period too |
| `--repository` `<repository>` | option | the repository to judge; default BUILD_REPOSITORY_NAME in a build |

### `cm pipeline release-check`

Stop a media build of a release that may not ship or is not confirmed.

```text
cm pipeline release-check [-h] [--tag TAG] [--no-load]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--tag` `<tag>` | option | the release's tag; default from BUILD_SOURCEBRANCH |
| `--no-load` | option | judge from the store as it is |

### `cm pipeline link`

Link a pull request to the change its branch names.

```text
cm pipeline link [-h] --pull-request PULL_REQUEST [--dry-run] [--repository REPOSITORY]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--pull-request` `<pull-request>` | required | the pull request id |
| `--dry-run` | option | print what would be linked |
| `--repository` `<repository>` | option | the pull request's repository; default BUILD_REPOSITORY_NAME in a build |

### `cm pipeline decisions`

Take the decisions file from the integration branch.

```text
cm pipeline decisions [-h] [--repository REPOSITORY]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--repository` `<repository>` | option | the build's repository; default BUILD_REPOSITORY_NAME in a build |

### `cm pipeline audit`

Report the review and the finding of each completed pull request.

```text
cm pipeline audit [-h] [--repository REPOSITORY]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--repository` `<repository>` | option | a repository a code section names; default the code section's |

### `cm pipeline create`

Make the pull request pipeline on its file and grant it its pool.

```text
cm pipeline create [-h] --branch BRANCH [--write] [--file FILE] [--name NAME] [--repository REPOSITORY]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--branch` `<branch>` | required | the branch with cm-pipeline.yml |
| `--write` | option | make what is absent |
| `--file` `<file>` | option | the pipeline file Default: `cm-pipeline.yml`. |
| `--name` `<name>` | option | the pipeline's name; default the policies section's |
| `--repository` `<repository>` | option | the repository whose pipeline to make; default the code section's |

### `cm pipeline ready`

Whether a repository's integration branch is ready for new work.

```text
cm pipeline ready [-h] --repository REPOSITORY [--feature FEATURE]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--repository` `<repository>` | required | the repository to check |
| `--feature` `<feature>` | option | a Feature whose approval to check too |

### `cm pipeline definitions`

List every pipeline that runs ATC.

```text
cm pipeline definitions [-h]
```

### `cm pipeline policies`

Check the integration branch's policies against the settings file.

```text
cm pipeline policies [-h] [--write]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--write` | option | add the absent policies |

### `cm pipeline collect`

Load ATC's run records from the evidence store.

```text
cm pipeline collect [-h] [--dry-run] [--reload]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--dry-run` | option | report and write nothing |
| `--reload` | option | read the evidence of each stored run again |

### `cm pipeline runs`

List the ATC runs and check their evidence.

```text
cm pipeline runs [-h] [--verify]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--verify` | option | check each run's evidence files |

### `cm pipeline template`

Print the pipeline definition that runs the link and the gate, or the release check.

```text
cm pipeline template [-h] [--compliance] [--agent {linux,windows}] [--media] [--repository REPOSITORY]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--compliance` | option | print the compliance stage for the settings repository |
| `--agent` `<agent>` | option | the operating system of the build agent One of: `linux`, `windows`. Default: `linux`. |
| `--media` | option | the media build a release tag starts |
| `--repository` `<repository>` | option | the repository whose release and protected branches start the build too |

## release

The releases, read from the tags in the store.

### `cm release list`

List the tags as releases with their types.

```text
cm release list [-h]
```

### `cm release contents`

List the changes a release installs.

```text
cm release contents [-h] [--since SINCE] [--files] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `--since` `<since>` | option | the base release's tag |
| `--files` | option | one row per change and file it altered |

### `cm release audit`

Judge each commit a release adds.

```text
cm release audit [-h] [--since SINCE] [--iteration ITERATION] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `--since` `<since>` | option | the base release's tag |
| `--iteration` `<iteration>` | option | compare with the changes planned for the iteration path |

### `cm release media`

Record a release's media.

```text
cm release media [-h] [--dry-run] tag path
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `<path>` | required | the folder with the media's files |
| `--dry-run` | option | print, write nothing |

### `cm release verify`

Compare a copy of the media with the record.

```text
cm release verify [-h] tag path
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `<path>` | required | the folder with the copy |

### `cm release scans`

Load a release's scan results.

```text
cm release scans [-h] [--dry-run] [--scanned-on SCANNED_ON] tag path [path ...]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `<path>` | required | the scans sheet, or a scanner's SARIF file |
| `--dry-run` | option | print, write nothing |
| `--scanned-on` `<scanned-on>` | option | the day of the scan, for a SARIF file |

### `cm release exception`

Record an exception to a release's scan findings.

```text
cm release exception [-h] --by BY --reference REFERENCE [--dry-run] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `--by` `<by>` | required | who granted the exception |
| `--reference` `<reference>` | required | where the exception is written down |
| `--dry-run` | option | check, write nothing |

### `cm release confirm`

Confirm a release's baseline, once its findings let it ship.

```text
cm release confirm [-h] --by BY --reason REASON [--dry-run] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `--by` `<by>` | required | who confirms it |
| `--reason` `<reason>` | required | the reason, in a few words |
| `--dry-run` | option | check, write nothing |

### `cm release values`

Load the CMDB's values of each release's SVD.

```text
cm release values [-h] [--dry-run] path
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<path>` | required | the release values sheet, release-values.csv |
| `--dry-run` | option | check, write nothing |

### `cm release sbom`

Record a release's bill of materials.

```text
cm release sbom [-h] [--dry-run] [--compare EARLIER_TAG] [--check] [--media] tag [path]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `<path>` | optional | the SPDX file; default the release build's |
| `--dry-run` | option | print, write nothing |
| `--compare` `<earlier-tag>` | option | list the packages that changed |
| `--check` | option | compare the packages with the CMDB |
| `--media` | option | compare the files with the media |

### `cm release svd`

Write a release's Software Version Description from the records.

```text
cm release svd [-h] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |

### `cm release problems`

Declare the problems a release ships with, once, and read them.

```text
cm release problems [-h] [--area AREA] [--again] [--by BY] [--reason REASON] [--dry-run] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `--area` `<area>` | option | the area path of the release's product |
| `--again` | option | declare anew, keeping the declaration it replaces |
| `--by` `<by>` | option | who declares again |
| `--reason` `<reason>` | option | why the problems are declared again |
| `--dry-run` | option | check, write nothing |

### `cm release promote`

Record the promotion decision for a release.

```text
cm release promote [-h] --by BY --decision DECISION [--dry-run] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `--by` `<by>` | required | who decided |
| `--decision` `<decision>` | required | the decision, in a few words |
| `--dry-run` | option | check, write nothing |

### `cm release status`

Print the state of a release's scans, media, and promotion.

```text
cm release status [-h] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |

### `cm release design`

Read one side of a database's design and keep it for the release.

```text
cm release design [-h] --database DATABASE --side {designed,delivered} [--dry-run] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `--database` `<database>` | required | the designs section's name |
| `--side` `<side>` | required | which database to read One of: `designed`, `delivered`. |
| `--dry-run` | option | read, keep nothing |

### `cm release design-check`

Compare the design and delivered databases of a release.

```text
cm release design-check [-h] --database DATABASE tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `--database` `<database>` | required | the designs section's name |

### `cm release design-audit`

Credit each change of a release's database design to the change that asked for it.

```text
cm release design-audit [-h] --database DATABASE [--since SINCE] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `--database` `<database>` | required | the designs section's name |
| `--since` `<since>` | option | the base release's tag |

## install

What the sites should run and what they run.

### `cm install expect`

Load the sheet of what each site system should run.

```text
cm install expect [-h] [--dry-run] file
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<file>` | required | the CSV file |
| `--dry-run` | option | print the report, write nothing |

### `cm install report`

Load a table of install reports.

```text
cm install report [-h] [--dry-run] file
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<file>` | required | the CSV file |
| `--dry-run` | option | print the report, write nothing |

### `cm install list`

List the installs, newest first.

```text
cm install list [-h] [--site SITE]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--site` `<site>` | option | list the installs at this site |

### `cm install compare`

Compare what each site system should run with what it runs.

```text
cm install compare [-h] [--all]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--all` | option | list the matching site systems too |

## document

Controlled documents and their deliveries.

### `cm document register`

Register approved revisions from a sheet.

```text
cm document register [-h] [--dry-run] file
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<file>` | required | the CSV file |
| `--dry-run` | option | print the report, write nothing |

### `cm document reviews`

Load reviews from a sheet.

```text
cm document reviews [-h] [--dry-run] file
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<file>` | required | the CSV file |
| `--dry-run` | option | print the report, write nothing |

### `cm document cdrls`

Load the CDRL list.

```text
cm document cdrls [-h] [--dry-run] file
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<file>` | required | the CSV file |
| `--dry-run` | option | print the report, write nothing |

### `cm document submissions`

Load the submissions sheet.

```text
cm document submissions [-h] [--dry-run] file
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<file>` | required | the CSV file |
| `--dry-run` | option | print the report, write nothing |

### `cm document verify`

Check each registered file against its checksum.

```text
cm document verify [-h]
```

### `cm document list`

List the revisions with the state of their reviews.

```text
cm document list [-h] [--latest]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--latest` | option | list each document's latest revision |

### `cm document deliveries`

Report the status of each deliverable.

```text
cm document deliveries [-h] [--contract CONTRACT]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--contract` `<contract>` | option | list this contract's deliverables, or all; default the settings file's |

### `cm document bundle`

Build a Git bundle of a release tag for delivery.

```text
cm document bundle [-h] --repository REPOSITORY [--dry-run] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `--repository` `<repository>` | required | the folder of a clone with the tag |
| `--dry-run` | option | check, write nothing |

### `cm document bundles`

List the bundles and check each file.

```text
cm document bundles [-h]
```

## transfer

Transfers between the networks.

### `cm transfer request`

List a folder's files with their hashes and ask to move them.

```text
cm transfer request [-h] --direction DIRECTION --requester REQUESTER --reviewer REVIEWER --media MEDIA --classification CLASSIFICATION [--dry-run] folder
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<folder>` | required | the folder with the items to move |
| `--direction` `<direction>` | required | the direction of the move, in your own words |
| `--requester` `<requester>` | required | who asks for the transfer |
| `--reviewer` `<reviewer>` | required | who read the material; never the requester |
| `--media` `<media>` | required | the media the items move on |
| `--classification` `<classification>` | required | the classification of the batch |
| `--dry-run` | option | print the items, write nothing |

### `cm transfer approve`

Approve a requested transfer's batch.

```text
cm transfer approve [-h] --agent AGENT [--dry-run] reference
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<reference>` | required | the transfer's reference |
| `--agent` `<agent>` | required | the data transfer agent |
| `--dry-run` | option | check, write nothing |

### `cm transfer receive`

Check the arrived items against the manifest.

```text
cm transfer receive [-h] --received-by RECEIVED_BY [--dry-run] manifest folder
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<manifest>` | required | the manifest file that came with the items |
| `<folder>` | required | the folder the items arrived in |
| `--received-by` `<received-by>` | required | who checked the items |
| `--dry-run` | option | print the check, write nothing |

### `cm transfer list`

List the transfers.

```text
cm transfer list [-h]
```

### `cm transfer receipt`

Record software received from another organization.

```text
cm transfer receipt [-h] --sender SENDER --received-by RECEIVED_BY --accepted-against ACCEPTED_AGAINST [--check CHECK] [--exception EXCEPTION] [--authorized-by AUTHORIZED_BY] [--dry-run] folder
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<folder>` | required | the folder with the received files |
| `--sender` `<sender>` | required | who sent the software |
| `--received-by` `<received-by>` | required | who received it |
| `--accepted-against` `<accepted-against>` | required | what it was accepted against |
| `--check` `<check>` | option | an intake check made |
| `--exception` `<exception>` | option | an exception to the checks Default: ``. |
| `--authorized-by` `<authorized-by>` | option | who authorized the exception Default: ``. |
| `--dry-run` | option | print the items, write nothing |

### `cm transfer receipts`

List the receipts.

```text
cm transfer receipts [-h] [--reference REFERENCE]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--reference` `<reference>` | option | list one receipt's files |

### `cm transfer show`

Show a transfer's items with their hashes.

```text
cm transfer show [-h] reference
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<reference>` | required | the transfer's reference |

## excerpt

The components a change touched.

### `cm excerpt map`

Load the file to component map.

```text
cm excerpt map [-h] [--dry-run] file
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<file>` | required | the CSV file |
| `--dry-run` | option | print the report, write nothing |

### `cm excerpt interfaces`

Load the interfaces.

```text
cm excerpt interfaces [-h] [--dry-run] file
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<file>` | required | the CSV file |
| `--dry-run` | option | print the report, write nothing |

### `cm excerpt components`

List the components and interfaces a change touched.

```text
cm excerpt components [-h] id
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<id>` | required | the change's work item id |

### `cm excerpt mark`

Mark a component or an interface as not affected.

```text
cm excerpt mark [-h] [--reason REASON] [--by BY] [--clear] id component
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<id>` | required | the change's work item id |
| `<component>` | required | the component's or the interface's name |
| `--reason` `<reason>` | option | why the change does not affect it |
| `--by` `<by>` | option | who marks it |
| `--clear` | option | remove the mark |

### `cm excerpt check`

Check each change of a release for its component list.

```text
cm excerpt check [-h] [--since SINCE] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `--since` `<since>` | option | the base release's tag |

## service

The shared services and their requests.

### `cm service register`

Load the register of shared services.

```text
cm service register [-h] [--dry-run] file
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<file>` | required | the CSV file |
| `--dry-run` | option | print the report, write nothing |

### `cm service list`

List the shared services.

```text
cm service list [-h]
```

### `cm service support`

List the services whose support ended or ends soon.

```text
cm service support [-h] [--days DAYS]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--days` `<days>` | option | how many days ahead to look Default: `90`. |

### `cm service impact`

List the services a change to one service reaches.

```text
cm service impact [-h] service
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<service>` | required | the service's name |

### `cm service requests`

Check the service requests and changes the work item load stored.

```text
cm service requests [-h]
```

## governance

Findings, acceptances, and approvals.

### `cm governance findings`

List a release's findings and whether it may ship.

```text
cm governance findings [-h] [--since SINCE] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `--since` `<since>` | option | the base release's tag |

### `cm governance assign`

Give a finding an owner and a due date.

```text
cm governance assign [-h] [--since SINCE] [--dry-run] --owner OWNER --due DUE tag commit
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `<commit>` | required | the commit, as the audit prints it |
| `--since` `<since>` | option | the base release's tag |
| `--dry-run` | option | check, write nothing |
| `--owner` `<owner>` | required | who owns the finding |
| `--due` `<due>` | required | the day it is due, as year-month-day |

### `cm governance accept`

Record a person's acceptance of a finding.

```text
cm governance accept [-h] [--since SINCE] [--dry-run] [--by BY] [--reason REASON] [--withdraw] tag commit
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `<commit>` | required | the commit, as the audit prints it |
| `--since` `<since>` | option | the base release's tag |
| `--dry-run` | option | check, write nothing |
| `--by` `<by>` | option | who accepts the finding |
| `--reason` `<reason>` | option | why it is accepted |
| `--withdraw` | option | remove the acceptance |

### `cm governance control`

Record or print the day the rule governs a repository's integration branch from.

```text
cm governance control [-h] [--plan PLAN] [--by BY] [--reason REASON] [--dry-run] [--repository REPOSITORY] [day]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<day>` | optional | the first day the rule governs, as year-month-day |
| `--plan` `<plan>` | option | the part of the CM plan that names the control milestone |
| `--by` `<by>` | option | who decided the day |
| `--reason` `<reason>` | option | why the day was chosen |
| `--dry-run` | option | check, write nothing |
| `--repository` `<repository>` | option | a repository a code section names; default the code section's |

### `cm governance settle`

Accept a commit the gate judges in a repository.

```text
cm governance settle [-h] [--from START] [--report] [--until UNTIL] [--through THROUGH] [--by BY] [--reason REASON] [--classification CLASSIFICATION] [--cause CAUSE] [--action ACTION] [--owner OWNER] [--due DUE] [--description DESCRIPTION] [--limitations LIMITATIONS] [--closure CLOSURE] [--approve | --defer | --disapprove | --close | --reschedule | --withdraw] [--dry-run] [--repository REPOSITORY] [commit]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<commit>` | optional | the commit, or an acceptance such as A-1 |
| `--from` `<start>` | option | the first commit of a run |
| `--report` | option | propose a period in which the gate reports |
| `--until` `<until>` | option | the last day of the report period |
| `--through` `<through>` | option | the last commit of a run |
| `--by` `<by>` | option | who proposes, decides, or withdraws |
| `--reason` `<reason>` | option | the justification, or the reason for a disposition |
| `--classification` `<classification>` | option | minor or major |
| `--cause` `<cause>` | option | the condition that led to the departure |
| `--action` `<action>` | option | the corrective action that keeps it from recurring |
| `--owner` `<owner>` | option | who owns the corrective action |
| `--due` `<due>` | option | the day the corrective action is due |
| `--description` `<description>` | option | the departure and its effect |
| `--limitations` `<limitations>` | option | what the acceptance limits |
| `--closure` `<closure>` | option | how and when the acceptance closes |
| `--approve` | option | approve the acceptance |
| `--defer` | option | defer the decision |
| `--disapprove` | option | disapprove the acceptance |
| `--close` | option | close the acceptance once its corrective action is done |
| `--reschedule` | option | set a new due day for the corrective action, with --due |
| `--withdraw` | option | withdraw the acceptance, keeping its record |
| `--dry-run` | option | check, write nothing |
| `--repository` `<repository>` | option | a repository a code section names; default the code section's |

### `cm governance settled`

List the accepted commits on a repository's integration branch.

```text
cm governance settled [-h] [--repository REPOSITORY]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--repository` `<repository>` | option | a repository a code section names; default the code section's |

### `cm governance measures`

Print a release's governance measures, or each release's flagged commits and findings.

```text
cm governance measures [-h] [--trend] [--repository REPOSITORY] [tag]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | optional | the release's tag |
| `--trend` | option | each release's flagged commits and findings |
| `--repository` `<repository>` | option | a repository a code section names; default the code section's |

### `cm governance close`

Close an audited release, so the gate judges only the commits after it.

```text
cm governance close [-h] [--by BY] [--reason REASON] [--classification CLASSIFICATION] [--withdraw] [--dry-run] [--repository REPOSITORY] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |
| `--by` `<by>` | option | who decides the close |
| `--reason` `<reason>` | option | why |
| `--classification` `<classification>` | option | minor or major, for the acceptance the close makes of the accepted findings |
| `--withdraw` | option | withdraw the close, keeping it |
| `--dry-run` | option | check, write nothing |
| `--repository` `<repository>` | option | a repository a code section names; default the code section's |

### `cm governance decisions`

Write the decisions of a repository's integration branch to the file a build reads.

```text
cm governance decisions [-h] [--replace] [--repository REPOSITORY]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--replace` | option | write over the clone's file where it has a decision withdrawn in this workspace |
| `--repository` `<repository>` | option | a repository a code section names; default the code section's |

### `cm governance approvals`

List the approvals the record has.

```text
cm governance approvals [-h] [--kind {change,service change,transfer,document revision,finding accepted,commit accepted,acceptance,baseline confirmed}]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--kind` `<kind>` | option | list the approvals of this kind One of: `change`, `service change`, `transfer`, `document revision`, `finding accepted`, `commit accepted`, `acceptance`, `baseline confirmed`. |

## status

The status reports, read from the store.

### `cm status changes`

Report the state, approval, and work of each change.

```text
cm status changes [-h] [--type TYPE] [--state STATE]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--type` `<type>` | option | list the changes of this work item type |
| `--state` `<state>` | option | list the changes in this state |

### `cm status approved`

List the approved changes, oldest approval first.

```text
cm status approved [-h] [--iteration ITERATION]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--iteration` `<iteration>` | option | list those under this iteration path |

### `cm status planned`

List the changes planned for an iteration.

```text
cm status planned [-h] --iteration ITERATION
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--iteration` `<iteration>` | required | the iteration path |

### `cm status design-documents`

List the Features that name no design document.

```text
cm status design-documents [-h]
```

### `cm status lines`

Count the source lines a release or a period changed, or record a line's month.

```text
cm status lines [-h] [--release RELEASE] [--period PERIOD] [--month MONTH] [--commit COMMIT] [--release-end RELEASE_END] [--from START] [--report] [--months MONTHS] [--churn] [--modified] [--branch BRANCH] [--repository REPOSITORY]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--release` `<release>` | option | the release's tag; with --month, the release the month is toward |
| `--period` `<period>` | option | the first and last day, YYYY-MM-DD:YYYY-MM-DD |
| `--month` `<month>` | option | record the line's month, YYYY-MM, in the warehouse |
| `--commit` `<commit>` | option | the commit the month counts; the line's last month's when not given |
| `--release-end` `<release-end>` | option | record a release's tag on its branch in the warehouse |
| `--from` `<start>` | option | the commit a release's change is counted from; its fork point when not given |
| `--report` | option | print the monthly and release pages |
| `--months` `<months>` | option | with --report, the last months of each line Default: `12`. |
| `--churn` | option | add the merges' own lines added and removed |
| `--modified` | option | add the estimate of lines modified |
| `--branch` `<branch>` | option | the line's branch; the integration branch |
| `--repository` `<repository>` | option | a repository the settings file lists |

### `cm status metrics`

Count an iteration's or a period's work metrics from the warehouse.

```text
cm status metrics [-h] [--iteration ITERATION] [--period PERIOD] [--area AREA]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--iteration` `<iteration>` | option | the iteration path |
| `--period` `<period>` | option | the first and last day, YYYY-MM-DD:YYYY-MM-DD |
| `--area` `<area>` | option | the area path, which names a team |

### `cm status engineering`

Count the peer review, build health, and test coverage metrics from the warehouse.

```text
cm status engineering [-h] [--iteration ITERATION] [--period PERIOD] [--repository REPOSITORY]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--iteration` `<iteration>` | option | the iteration path |
| `--period` `<period>` | option | the first and last day, YYYY-MM-DD:YYYY-MM-DD |
| `--repository` `<repository>` | option | one repository the settings file names |

### `cm status delivery`

Count the releases, their failures, the lead time to the sites, and the deliverables.

```text
cm status delivery [-h] [--iteration ITERATION] [--period PERIOD]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--iteration` `<iteration>` | option | the iteration path |
| `--period` `<period>` | option | the first and last day, YYYY-MM-DD:YYYY-MM-DD |

### `cm status release-quality`

Count the releases' security and database findings and the sites' releases.

```text
cm status release-quality [-h] [--iteration ITERATION] [--period PERIOD]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--iteration` `<iteration>` | option | the iteration path |
| `--period` `<period>` | option | the first and last day, YYYY-MM-DD:YYYY-MM-DD |

### `cm status commitment`

List the Features a program increment committed to, from the warehouse.

```text
cm status commitment [-h] --pi PI [--area AREA]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--pi` `<pi>` | required | the program increment's name |
| `--area` `<area>` | option | the area path, which names a team |

### `cm status predictability`

Count each team's PI predictability from the objectives in the warehouse.

```text
cm status predictability [-h] --pi PI [--area AREA]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--pi` `<pi>` | required | the program increment's name |
| `--area` `<area>` | option | the area path, which names a team |

### `cm status problems`

List the problems with their state, priority, and releases, from the warehouse.

```text
cm status problems [-h] [--area AREA]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--area` `<area>` | option | the area path, which names a team |

### `cm status pareto`

Count the problems by cause, largest first, from the warehouse.

```text
cm status pareto [-h] [--release RELEASE] [--area AREA]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--release` `<release>` | option | count the problems found in this release |
| `--area` `<area>` | option | the area path, which names a team |

### `cm status screening`

Screen the open problems for non-conformance and corrective action, from the warehouse.

```text
cm status screening [-h] [--since SINCE] [--area AREA]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--since` `<since>` | option | count the shared causes of problems found since this day |
| `--area` `<area>` | option | the area path, which names a team |

### `cm status reviews`

Report the votes on each completed pull request.

```text
cm status reviews [-h] [--repository REPOSITORY]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--repository` `<repository>` | option | a repository the settings file lists |

### `cm status file-status`

Report each file of the integration branch with its last change and audit.

```text
cm status file-status [-h] [--release RELEASE] [--since SINCE] [--iteration ITERATION] [--repository REPOSITORY]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--release` `<release>` | option | cover the commits this release's tag adds |
| `--since` `<since>` | option | with --release, the base release's tag |
| `--iteration` `<iteration>` | option | the iteration path whose planned changes are the build list |
| `--repository` `<repository>` | option | a repository the settings file lists |

### `cm status evidence`

Assemble the evidence behind a deliverable.

```text
cm status evidence [-h] [--contract CONTRACT] [--order ORDER] deliverable
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<deliverable>` | required | the deliverable's identifier |
| `--contract` `<contract>` | option | the contract the deliverable is on, or all; default the settings file's |
| `--order` `<order>` | option | the delivery order, where the number is on two orders of the contract |

### `cm status unimplemented`

List the requirements with no code in a release.

```text
cm status unimplemented [-h] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |

### `cm status test-trace`

List a release's requirements with their tests.

```text
cm status test-trace [-h] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |

### `cm status requirements-trace`

Trace a release's changes to their requirements.

```text
cm status requirements-trace [-h] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |

### `cm status matrix`

Write the traceability matrix of a release.

```text
cm status matrix [-h] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |

### `cm status requirement-changes`

List a release's requirement changes and their change requests.

```text
cm status requirement-changes [-h] tag
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | required | the release's tag |

### `cm status parents`

List each requirement's parent paragraph in a specification.

```text
cm status parents [-h] [--repository REPOSITORY] [tag]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<tag>` | optional | the release's tag |
| `--repository` `<repository>` | option | a repository a code section names; default the code section's |

## project

The project's process on the server.

### `cm project setup`

Add the states, fields, types, and rule the settings file needs.

```text
cm project setup [-h] [--write]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--write` | option | add the absent items |

## warehouse

The warehouse's tables, dimensions, and facts.

### `cm warehouse tables`

Plan, script, check, or apply the tables.

```text
cm warehouse tables [-h] <action> ...
```

### `cm warehouse tables plan`

Print the tables the warehouse needs.

```text
cm warehouse tables plan [-h]
```

### `cm warehouse tables script`

Write the script the warehouse database lacks.

```text
cm warehouse tables script [-h] [--empty]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--empty` | option | for an empty warehouse database, left unread |

### `cm warehouse tables check`

Report what the warehouse lacks or states otherwise.

```text
cm warehouse tables check [-h]
```

### `cm warehouse tables apply`

Create what the warehouse lacks.

```text
cm warehouse tables apply [-h] [--dry-run]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--dry-run` | option | print the script, run none |

### `cm warehouse tables drop`

Drop the warehouse's tables, to build them again.

```text
cm warehouse tables drop [-h] --confirm CONFIRM [--dry-run]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--confirm` `<confirm>` | required | the warehouse database's name, typed back |
| `--dry-run` | option | print the script, run none |

### `cm warehouse dimensions`

Bring the dimensions to the CM tables, keeping their history.

```text
cm warehouse dimensions [-h] [--dry-run]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--dry-run` | option | print the changes, make none |

### `cm warehouse facts`

Load the changes and the installs from the record export.

```text
cm warehouse facts [-h] --from SOURCE [--dry-run]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--from` `<source>` | required | the export's folder |
| `--dry-run` | option | print the changes, make none |

### `cm warehouse control`

Print each loader's last run in the warehouse.

```text
cm warehouse control [-h]
```

### `cm warehouse settings`

Add the warehouse section to the settings file.

```text
cm warehouse settings [-h] --server SERVER --cm-database CM_DATABASE [--port PORT] [--authentication {sql,windows}] [--user USER] [--password-variable PASSWORD_VARIABLE] [--database DATABASE] [--schema SCHEMA] [--certificate CERTIFICATE]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--server` `<server>` | required | the SQL Server's name or address |
| `--cm-database` `<cm-database>` | required | the database of the CM tables |
| `--port` `<port>` | option | the SQL Server's port, 1433 when left out |
| `--authentication` `<authentication>` | option | the way to sign in One of: `sql`, `windows`. |
| `--user` `<user>` | option | the SQL login, for a sql sign-in |
| `--password-variable` `<password-variable>` | option | the variable that holds the password |
| `--database` `<database>` | option | the warehouse database, the CM database when left out |
| `--schema` `<schema>` | option | the warehouse's schema, wh when left out |
| `--certificate` `<certificate>` | option | the file of the authority's certificate that signed the server's |

## cmdb

The cm database and its records (cmdb-kit 0.25.21).

### `cm cmdb start`

Add the cmdb section and the kit's model to the workspace.

```text
cm cmdb start [-h] [--model MODEL] [--server SERVER] [--database DATABASE] [--port PORT] [--user USER] [--authentication {sql,windows}]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--model` `<model>` | option | the kit's model folder |
| `--server` `<server>` | option | the SQL Server |
| `--database` `<database>` | option | the CM database's name |
| `--port` `<port>` | option | the server's port, where it is not 1433 |
| `--user` `<user>` | option | the SQL login Default: ``. |
| `--authentication` `<authentication>` | option | sql, a SQL login, or windows, the account One of: `sql`, `windows`. |

### `cm cmdb adopt`

Move an old CMDB workspace into this workspace.

```text
cm cmdb adopt [-h] [--dry-run] old
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<old>` | required | the old CMDB workspace's folder, with its settings.toml |
| `--dry-run` | option | print what it would move, move none |

### `cm cmdb tables`

The tables the model needs.

```text
cm cmdb tables [-h] {plan,script,check,apply} ...
```

### `cm cmdb tables plan`

Print the tables the model needs.

```text
cm cmdb tables plan [-h]
```

### `cm cmdb tables script`

Write the script the database lacks.

```text
cm cmdb tables script [-h] [--empty]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--empty` | option | for an empty database, read none |

### `cm cmdb tables check`

Report what the database lacks or states otherwise.

```text
cm cmdb tables check [-h]
```

### `cm cmdb tables apply`

Create what the database lacks.

```text
cm cmdb tables apply [-h] [--dry-run] [--no-backup-check]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--dry-run` | option | print the statements, run none |
| `--no-backup-check` | option | skip the backup check |

### `cm cmdb records`

The records in the data files.

```text
cm cmdb records [-h] {check,measures,approvals,load,add} ...
```

### `cm cmdb records check`

Check the records against the model.

```text
cm cmdb records check [-h] [--from SOURCE] [--grades]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--from` `<source>` | option | a working set's folder; default the data |
| `--grades` | option | also print each type's records by grade |

### `cm cmdb records measures`

Print each team's measures of the collection.

```text
cm cmdb records measures [-h] [--from SOURCE]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--from` `<source>` | option | a working set's folder; default the data |

### `cm cmdb records approvals`

List the software approvals that lapse soon.

```text
cm cmdb records approvals [-h] --expiring EXPIRING [--missing] [--today TODAY] [--from SOURCE]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--expiring` `<expiring>` | required | the window, in days from today |
| `--missing` | option | also list baseline versions with no approval |
| `--today` `<today>` | option | the day to count from, written 2026-11-15 |
| `--from` `<source>` | option | a working set's folder; default the data |

### `cm cmdb records load`

Make the tables match the records.

```text
cm cmdb records load [-h] [--dry-run]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--dry-run` | option | print the changes, make none |

### `cm cmdb records add`

Enter decision files by adding records only.

```text
cm cmdb records add [-h] --from SOURCE [--dry-run] [--no-backup-check]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--from` `<source>` | required | the folder of decision files |
| `--dry-run` | option | show what it would add, add none |
| `--no-backup-check` | option | skip the backup check |

### `cm cmdb sets`

Working sets: the database to files and back.

```text
cm cmdb sets [-h] {export,amend,reconcile,round-trip} ...
```

### `cm cmdb sets export`

Write the database's records into a working set.

```text
cm cmdb sets export [-h] --out OUT
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--out` `<out>` | required | a new or empty folder |

### `cm cmdb sets amend`

Bring the database to a working set.

```text
cm cmdb sets amend [-h] [--from SOURCE] [--dry-run] [--no-backup-check]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--from` `<source>` | option | the working set; default the data files |
| `--dry-run` | option | print the changes, make none |
| `--no-backup-check` | option | skip the backup check |

### `cm cmdb sets reconcile`

Compare each type's count with the database.

```text
cm cmdb sets reconcile [-h] --from SOURCE
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--from` `<source>` | required | the working set |

### `cm cmdb sets round-trip`

Export, check, amend, and reconcile.

```text
cm cmdb sets round-trip [-h] --out OUT [--no-backup-check]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--out` `<out>` | required | a new or empty folder |
| `--no-backup-check` | option | skip the backup check |

### `cm cmdb cutover`

The day the database became the master record.

```text
cm cmdb cutover [-h] {record,clear} ...
```

### `cm cmdb cutover record`

Record the cutover.

```text
cm cmdb cutover record [-h] --by BY [--note NOTE] --confirm CONFIRM
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--by` `<by>` | required | who records it |
| `--note` `<note>` | option | a note kept with it |
| `--confirm` `<confirm>` | required | the database's name, typed back |

### `cm cmdb cutover clear`

Clear the cutover.

```text
cm cmdb cutover clear [-h] --confirm CONFIRM
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--confirm` `<confirm>` | required | the database's name, typed back |

### `cm cmdb attest`

Each team's confirmation of its records.

```text
cm cmdb attest [-h] {list} ...
```

### `cm cmdb attest list`

List the records whose attestation is due.

```text
cm cmdb attest list [-h] (--team TEAM | --types TYPES [TYPES ...]) [--from SOURCE]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--team` `<team>` | option | the team, as cm cmdb workbooks teams names it |
| `--types` `<types>` | option | the types to list |
| `--from` `<source>` | option | a working set's folder; default the data |

### `cm cmdb batch`

A batch's sample check.

```text
cm cmdb batch [-h] {sample,check} ...
```

### `cm cmdb batch sample`

Write a batch's sample for checking against sources.

```text
cm cmdb batch sample [-h] (--team TEAM | --types TYPES [TYPES ...]) [--name NAME] --out OUT [--from SOURCE] [--limit LIMIT] [--confidence CONFIDENCE] [--seed SEED]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--team` `<team>` | option | the team, as cm cmdb workbooks teams names it |
| `--types` `<types>` | option | the types of the batch |
| `--name` `<name>` | option | the batch's name; default the team, or the types named |
| `--out` `<out>` | required | the new sample workbook's file |
| `--from` `<source>` | option | a working set's folder; default the data |
| `--limit` `<limit>` | option | the percent wrong to find Default: `5.0`. |
| `--confidence` `<confidence>` | option | the percent confidence Default: `90.0`. |
| `--seed` `<seed>` | option | the seed of an earlier draw, to draw it again |

### `cm cmdb batch check`

Record a checked sample, and say if the batch passes.

```text
cm cmdb batch check [-h] [--into INTO] workbook
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<workbook>` | required | the checked sample workbook |
| `--into` `<into>` | option | a working set's folder; default the data |

### `cm cmdb workbooks`

Each team's workbook of the records it keeps.

```text
cm cmdb workbooks [-h] {teams,write,read} ...
```

### `cm cmdb workbooks teams`

List each team with the types it keeps.

```text
cm cmdb workbooks teams [-h]
```

### `cm cmdb workbooks write`

Write a team's workbook, or one of the types named.

```text
cm cmdb workbooks write [-h] (--team TEAM | --types TYPES [TYPES ...]) --out OUT [--from SOURCE] [--attest]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--team` `<team>` | option | the team, as cm cmdb workbooks teams names it |
| `--types` `<types>` | option | the types to fill, in any order |
| `--out` `<out>` | required | the new workbook's file |
| `--from` `<source>` | option | a working set's folder; default the data |
| `--attest` | option | add the columns a team attests its records in |

### `cm cmdb workbooks read`

Take a returned workbook in.

```text
cm cmdb workbooks read [-h] [--into INTO] [--dry-run] workbook
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<workbook>` | required | the returned workbook |
| `--into` `<into>` | option | a working set's folder; default the data |
| `--dry-run` | option | print what it would take, write none |

### `cm cmdb exchange`

The files cm-kit reads, and its accounts read.

```text
cm cmdb exchange [-h] {write,reviews,people} ...
```

### `cm cmdb exchange write`

Write the sheets cm-kit loads from the records.

```text
cm cmdb exchange write [-h] --out OUT [--from SOURCE]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--out` `<out>` | required | the exchange folder |
| `--from` `<source>` | option | a working set's folder; default the data |

### `cm cmdb exchange reviews`

Write cm-kit's reviews sheet as review reports.

```text
cm cmdb exchange reviews [-h] [--into INTO] [--dry-run] sheet
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<sheet>` | required | the reviews sheet, a CSV file |
| `--into` `<into>` | option | a working set's folder; default the data |
| `--dry-run` | option | show what it would write, write none |

### `cm cmdb exchange people`

Propose person records from cm-kit's accounts.

```text
cm cmdb exchange people [-h] --out OUT [--from SOURCE] folder
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<folder>` | required | the folder with cm-kit's account.csv and group_member.csv |
| `--out` `<out>` | required | the new workbook's file |
| `--from` `<source>` | option | a working set's folder; default the data |

### `cm cmdb library`

The library records from cm-kit's output.

```text
cm cmdb library [-h] {media,receipt} ...
```

### `cm cmdb library media`

Write a release's media item from cm-kit's listing.

```text
cm cmdb library media [-h] --zip ZIP --version VERSION --location LOCATION [--dry-run] item listing sums
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<item>` | required | the item's Name |
| `<listing>` | required | the file cm-kit's release verify wrote as JSON |
| `<sums>` | required | the release's SHA256SUMS.txt |
| `--zip` `<zip>` | required | the zip's name, as the sums file gives it |
| `--version` `<version>` | required | the release's Version record |
| `--location` `<location>` | required | the media's place in the library |
| `--dry-run` | option | print what would be written |

### `cm cmdb library receipt`

Write a received item and its receipt.

```text
cm cmdb library receipt [-h] --item ITEM [--type TYPE] --version VERSION --location LOCATION [--dry-run] reference receipts items
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<reference>` | required | the receipt's reference, as cm-kit gave it |
| `<receipts>` | required | the file cm-kit's transfer receipts wrote as JSON |
| `<items>` | required | the file of the receipt's files cm-kit wrote as JSON |
| `--item` `<item>` | required | the item's Name |
| `--type` `<type>` | option | the item's Library Item Type Default: `Product Media`. |
| `--version` `<version>` | required | the item's Version record |
| `--location` `<location>` | required | the item's place in the library |
| `--dry-run` | option | print what would be written |

### `cm cmdb model`

The schema files.

```text
cm cmdb model [-h] {describe,check,mapping,upgrade} ...
```

### `cm cmdb model describe`

Write a page of the named types.

```text
cm cmdb model describe [-h] --types TYPES [TYPES ...] --out OUT
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--types` `<types>` | required | the types to describe |
| `--out` `<out>` | required | the page's file |

### `cm cmdb model check`

Report the faults in the schema files.

```text
cm cmdb model check [-h]
```

### `cm cmdb model mapping`

Print the UAF Mapping section of Record Types.

```text
cm cmdb model mapping [-h]
```

### `cm cmdb model upgrade`

Take the workspace's model to the installed kit's.

```text
cm cmdb model upgrade [-h] [--dry-run]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--dry-run` | option | show what it would add, change none |

### `cm cmdb trial`

A trial of the schema against a set of source files.

```text
cm cmdb trial [-h] {gaps,text,tables,rows,check,prompt,alike,take} ...
```

### `cm cmdb trial gaps`

List the attributes the trial's records leave unstated.

```text
cm cmdb trial gaps [-h] --from SOURCE --types TYPES [TYPES ...]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--from` `<source>` | required | the trial's data folder |
| `--types` `<types>` | required | the types the trial covers |

### `cm cmdb trial text`

Write each file in trial\files as numbered text.

```text
cm cmdb trial text [-h]
```

### `cm cmdb trial tables`

Write trial\tables.xlsx: each table's layout, and a map.

```text
cm cmdb trial tables [-h] (--team TEAM | --types TYPES [TYPES ...])
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--team` `<team>` | option | the team, as cm cmdb workbooks teams names it |
| `--types` `<types>` | option | the types the map may name |

### `cm cmdb trial rows`

Make the records the map gives into trial\data.

```text
cm cmdb trial rows [-h]
```

### `cm cmdb trial check`

List each value of trial\data not on the lines it cites.

```text
cm cmdb trial check [-h]
```

### `cm cmdb trial prompt`

Write the prompt Codex reads for one document.

```text
cm cmdb trial prompt [-h] (--team TEAM | --types TYPES [TYPES ...]) [--second] [--lines LINES] [--no-examples] file
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<file>` | required | the document, as it is under trial\files |
| `--team` `<team>` | option | the team, as cm cmdb workbooks teams names it |
| `--types` `<types>` | option | the types to draft |
| `--second` | option | write the prompt for a second reading |
| `--lines` `<lines>` | option | the most document lines a prompt's part has Default: `250`. |
| `--no-examples` | option | leave the worked examples out of the prompt |

### `cm cmdb trial alike`

List the Names of a type that are likely one thing.

```text
cm cmdb trial alike [-h] [--types TYPES [TYPES ...]]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--types` `<types>` | option | the types to compare; default every type |

### `cm cmdb trial take`

Take Codex's answer for one document into trial\data.

```text
cm cmdb trial take [-h] file
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<file>` | required | the document, as it is under trial\files |

### `cm cmdb backup`

Back up the database and verify the backup.

```text
cm cmdb backup [-h]
```

### `cm cmdb rebuild`

Drop the cm tables, build them, and load the records.

```text
cm cmdb rebuild [-h] --confirm CONFIRM
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--confirm` `<confirm>` | required | the database's name, typed back |

## platform

The platform team's baselines, fielded and lab (cm-kit-platform 0.25.21).

### `cm platform list`

List the platform baselines with their kind and state.

```text
cm platform list [-h] [--kind {fielded,lab}]
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `--kind` `<kind>` | option | one kind alone One of: `fielded`, `lab`. |

### `cm platform show`

Show one platform baseline.

```text
cm platform show [-h] baseline
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<baseline>` | required | the baseline's Name |

### `cm platform read`

Read the platform team's software list or media log into decision files.

```text
cm platform read [-h] [--dated DATED] --out OUT {software-list,media-log} workbook
```

| Argument | Kind | Meaning |
| --- | --- | --- |
| `<source>` | required | what to read One of: `software-list`, `media-log`. |
| `<workbook>` | required | the workbook to read |
| `--dated` `<dated>` | option | the software list's date, as YYYY-MM-DD |
| `--out` `<out>` | required | an empty folder for the decision files |
