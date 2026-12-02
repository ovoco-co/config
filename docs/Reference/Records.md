# Records

A record type has a table of its own, and one module owns it, which means that module writes it and the others read it. The page is generated from the kit's definitions by `cm record types --markdown`.

## Work Item

Table `work_item`. One revision of a work item on the work tracking server, as the server records it. Owned by the `record` module and written by the work-items loader. It is a fact, read from a system or made by the kit's own runs. Its key is `id` with `rev`.

| Field | Type | Description |
| --- | --- | --- |
| `id` | integer | The work item's id on the server. |
| `rev` | integer | The revision number. With `id`, the key. |
| `type` | text | The work item type, such as Feature, Bug, or User Story. |
| `title` | text | The title as of this revision. |
| `state` | text | The state as of this revision. |
| `parent_id` | integer | The parent's id at this revision, if any. |
| `created` | text | When the work item was created. |
| `changed` | text | When this revision was made. |
| `iteration_path` | text | The iteration path as of this revision. |
| `area_path` | text | The area path as of this revision, which names the team. |
| `story_points` | real | The story points as of this revision, where the type has the field. |
| `severity` | text | The severity as of this revision, where the type has the field. |
| `state_category` | text | The category of the revision's state, such as Proposed or Completed. |
| `planned_increment` | text | The increment the field `planned_increment_field` names, at this revision. |
| `change_type` | text | The change request type, from the field `intake.fields` maps `category_field` to, as of this revision. |
| `cause` | text | The cause, from the field `cause_field` names, at this revision. |
| `board_priority` | text | The board's priority, from the field `board_priority_field` names. |
| `found_in_release` | text | The release it was found in, from the field `found_in_release_field` names. |
| `duplicate_of` | integer | The work item its Duplicate Of link names at this revision, if any. |

## Work Item State

Table `work_item_state`. One change of a work item's state, with who made it and when. The approval of a change is one of these. Owned by the `record` module and written by the work-items loader. It is a fact, read from a system or made by the kit's own runs. Its key is `work_item_id` with `rev`.

| Field | Type | Description |
| --- | --- | --- |
| `work_item_id` | integer | The work item's id. |
| `rev` | integer | The revision in which the state changed. It and `work_item_id` are the key. |
| `state` | text | The state the item moved to. |
| `changed_by` | text | The display name of the person who moved it, as the server gave it at the time. |
| `changed_at` | text | When they moved it. |
| `changed_account` | text | The account of the person who moved it, as the server names it, such as `DOMAIN\user`. A rename of the account leaves it unchanged. Blank on a row an earlier kit loaded. |

## Change Request

Table `change_request`. One customer change request, keyed by its number. Owned by the `intake` module and written by the intake loader. It is a fact, read from a system or made by the kit's own runs. Its key is `number`.

| Field | Type | Description |
| --- | --- | --- |
| `number` | text | The change request's number, from the export. The key. |
| `title` | text | The title from the export's title line. |
| `type` | text | The change request type from the export. |
| `reference` | text | The requirement the change request names as its parent. |
| `source_key` | text | The tracker's key for the document. |
| `feature_id` | integer | The Feature's id on the server, once created or found. |
| `converted` | text | When the conversion last recorded it. |
| `fields` | text | The mapped export fields and their values, as JSON. |
| `category` | text | ER or DR, from the CR Type and the settings file's intake.categories section. NULL where the settings file leaves the section out. |
| `description` | text | The text of the export's Description section. |
| `requirement_id` | text | The id ATC's converter gives the change request's requirement: its Formal Number, or the tracker's key where the change request's Formal Number is blank. |
| `repository` | text | The repository the change request is work on, from the conversion. NULL where the conversion leaves it out. |

## Commit

Table `commit`. One commit on a repository's integration branch, as the version control system records it. Owned by the `record` module and written by the code loader. It is a fact, read from a system or made by the kit's own runs. Its key is `repository` with `id`.

| Field | Type | Description |
| --- | --- | --- |
| `id` | text | The commit's SHA-1. With the repository, the key. |
| `repository` | text | The repository's name. With the id, the key. |
| `branch` | text | The branch the commit was listed on. |
| `author` | text | The author's name. |
| `author_date` | text | When it was authored. |
| `committer` | text | The committer's name. |
| `committer_date` | text | When it was committed. |
| `parents` | text | The parent commit ids, comma separated. |
| `message` | text | The commit's message, for a person. The rule does not read it. |

## Managed Repository

Table `managed_repository`. A repository the app's settings list, with its project and integration branch, as the newest code load read them. A report reads a record's project through it. Owned by the `record` module and written by the code loader. It is a fact, read from a system or made by the kit's own runs. Its key is `name`.

| Field | Type | Description |
| --- | --- | --- |
| `name` | text | The repository's name, as the settings spell it. The key. |
| `project` | text | The project the repository is in on the server. |
| `integration_branch` | text | The repository's integration branch. |
| `loaded_at` | text | When the code load read it. |

## Pull Request

Table `pull_request`. One pull request into a repository's integration branch, one of its release branches, or, with the protected load, one of its protected branches, with its status and completion. Owned by the `record` module and written by the code loader. It is a fact, read from a system or made by the kit's own runs. Its key is `id`.

| Field | Type | Description |
| --- | --- | --- |
| `id` | integer | The pull request's id. The key. |
| `repository` | text | The repository's name. |
| `status` | text | active, completed, or abandoned. |
| `title` | text | The title, for a person. The rule does not read it. |
| `source_branch` | text | The source branch name. |
| `target_branch` | text | The target branch name. |
| `created_by` | text | Who made it. |
| `created_at` | text | When it was made. |
| `closed_by` | text | Who completed or abandoned it. |
| `closed_at` | text | When it was closed. |
| `merge_commit` | text | The commit the completion made on the target branch. |
| `source_commit` | text | The source branch's commit at completion. |
| `bypass_policy` | integer | 1 when the completion bypassed policy. |
| `merge_strategy` | text | The completion's merge strategy. |
| `last_push_at` | text | When the source branch was last pushed. |
| `dod_checked` | integer | The checked task items of the description's definition of done. NULL where the description lists zero task items. |
| `dod_open` | integer | The open task items of the description's definition of done. NULL where the description lists zero task items. |
| `dod_unit_test` | integer | 1 when a checked item names the unit test evidence, 0 when the checked items leave it out. NULL where the description lists zero task items. |

## Pull Request Work Item

Table `pull_request_work_item`. One link from a pull request to a work item. Owned by the `record` module and written by the code loader. It is a fact, read from a system or made by the kit's own runs. Its key is `pull_request_id` with `work_item_id`.

| Field | Type | Description |
| --- | --- | --- |
| `pull_request_id` | integer | The pull request. With `work_item_id`, the key. |
| `work_item_id` | integer | The linked work item. |

## Pull Request Vote

Table `pull_request_vote`. One reviewer's vote on a pull request. Owned by the `record` module and written by the code loader. It is a fact, read from a system or made by the kit's own runs. Its key is `pull_request_id` with `reviewer`.

| Field | Type | Description |
| --- | --- | --- |
| `pull_request_id` | integer | The pull request. With `reviewer`, the key. |
| `reviewer` | text | The reviewer's display name. |
| `vote` | integer | 10 approved, 5 approved with suggestions, 0 no vote, -5 waiting, -10 rejected. |
| `required` | integer | 1 when the reviewer was required. |
| `voted_at` | text | When the reviewer last voted. NULL where the server leaves the time out. |
| `voted_for` | text | The groups the vote counted for, separated by `;`. |

## Pull Request Commit

Table `pull_request_commit`. One commit a pull request brought. Owned by the `record` module and written by the code loader. It is a fact, read from a system or made by the kit's own runs. Its key is `pull_request_id` with `commit_id`.

| Field | Type | Description |
| --- | --- | --- |
| `pull_request_id` | integer | The pull request. With `commit_id`, the key. |
| `commit_id` | text | A commit the pull request brought. |

## Gate Run

Table `gate_run`. One run of the gate on the commit a build is made from, and when. Owned by the `pipeline` module and written by the pipeline loader. It is a fact, read from a system or made by the kit's own runs. Its key is `id`.

| Field | Type | Description |
| --- | --- | --- |
| `id` | integer | The run's number, assigned by the store. The key. |
| `commit_id` | text | The commit judged. |
| `status` | text | The rule's status for it, then the count of flagged commits beneath it, when any. |
| `pull_request_id` | integer | The pull request the rule chose, when any. |
| `change_id` | integer | The change the rule found, when any. |
| `ran_at` | text | When the gate ran. |
| `evidence` | text | The evidence file, relative to the workspace folder. |
| `repository` | text | The repository the commit was judged in. |

## Tag

Table `tag`. One tag the tag load read from a repository, with the commit it marks. A release is a tag. Owned by the `record` module and written by the tags loader. It is a fact, read from a system or made by the kit's own runs. Its key is `name`.

| Field | Type | Description |
| --- | --- | --- |
| `name` | text | The tag's name after `refs/tags/`. The key. |
| `repository` | text | The repository's name. |
| `commit_id` | text | The commit the tag marks. |
| `annotated` | integer | 1 for an annotated tag, 0 for a lightweight one. |
| `tagged_by` | text | Who made the tag. |
| `tagged_at` | text | When an annotated tag was made, or when a lightweight tag's commit was committed. |
| `message` | text | An annotated tag's message. |
| `first_loaded_at` | text | When the tag load first read the tag, in UTC. Empty for a tag read in its repository's first tag load. |

## Tag Commit

Table `tag_commit`. One commit a tag reaches. It is the tagged commit, or a commit before it in history. Owned by the `record` module and written by the tags loader. It is a fact, read from a system or made by the kit's own runs. Its key is `tag` with `commit_id`.

| Field | Type | Description |
| --- | --- | --- |
| `tag` | text | The tag's name. With `commit_id`, the key. |
| `commit_id` | text | A commit the tag reaches. |

## Release Audit

Table `release_audit`. One audit of a release from its tag, with its result and when it ran. Owned by the `release` module and written by the release loader. It is a fact, read from a system or made by the kit's own runs. Its key is `id`.

| Field | Type | Description |
| --- | --- | --- |
| `id` | integer | The run's number, assigned by the store. The key. |
| `tag` | text | The release's tag. |
| `since_tag` | text | The tag of the release it was compared with. NULL for the repository's first release. |
| `ran_at` | text | When the audit ran. |
| `commits` | integer | The count of commits the release adds. |
| `flagged` | integer | The count of added commits whose status does not pass. |
| `off_branch` | integer | The count of added commits not on the integration branch of the tag's repository. |
| `result` | text | pass or fail. |
| `evidence` | text | The evidence file, relative to the workspace folder. |
| `repository` | text | The repository the tag is in. |

## Site Expected

Table `site_expected`. What one site system should run. It names the release and the updates. Owned by the `install` module and written by the install loader. It is a copy of a record the CMDB keeps, from the CMDB module's exchange sheets. Its key is `site_key` with `system_key`.

| Field | Type | Description |
| --- | --- | --- |
| `site_key` | text | The site's name in lower case. With `system_key`, the key. |
| `system_key` | text | The system's name in lower case. |
| `site` | text | The site's name as the sheet spells it. |
| `system` | text | The system's name as the sheet spells it. |
| `release` | text | The release the system should run. |
| `updates` | text | The updates the system should have, separated by semicolons. |
| `loaded_at` | text | When the row was last written. |

## Install

Table `install`. One install at a site system, as the install report states it. Owned by the `install` module and written by the install loader. It is a fact, read from a system or made by the kit's own runs. Its key is `id`.

| Field | Type | Description |
| --- | --- | --- |
| `id` | integer | The row's number, assigned by the store. The key. |
| `site_key` | text | The site's name in lower case. |
| `system_key` | text | The system's name in lower case. |
| `site` | text | The site's name as the report spells it. |
| `system` | text | The system's name as the report spells it. |
| `release` | text | The release installed. |
| `updates` | text | The updates installed, separated by semicolons. |
| `media` | text | The media the install used. |
| `date` | text | The day of the install, as year, month, day. |
| `installed_by` | text | Who installed it. |
| `case_name` | text | The case the install was made under, when the report names one. |
| `loaded_at` | text | When the row was written. |

## Document Revision

Table `document_revision`. One approved revision of a controlled document, with a checksum of its file. Owned by the `document` module and written by the document loader. It is a copy of a record the CMDB keeps, from the CMDB module's exchange sheets. Its key is `document_key` with `revision`.

| Field | Type | Description |
| --- | --- | --- |
| `document_key` | text | The document's identifier in lower case. |
| `document` | text | The document's identifier as the sheet spells it. |
| `title` | text | The document's title. |
| `revision` | text | The revision. With `document_key`, the key. |
| `approved_on` | text | The day the revision was approved. |
| `approved_by` | text | Who approved it. |
| `file` | text | The path of the revision's file in the library. |
| `sha256` | text | The SHA-256 checksum of the file when it was registered. |
| `registered_at` | text | When the row was written. |

## Document Review

Table `document_review`. One review of a document revision by one reviewer, with its comment counts. Owned by the `document` module and written by the document loader. It is a fact, read from a system or made by the kit's own runs. Its key is `id`.

| Field | Type | Description |
| --- | --- | --- |
| `id` | integer | The row's number, assigned by the store. The key. |
| `document_key` | text | The document's identifier in lower case. |
| `document` | text | The document's identifier as the sheet spells it. |
| `revision` | text | The revision reviewed. |
| `reviewer` | text | The reviewer. |
| `reviewed_on` | text | The day of the review. |
| `comments` | integer | The count of comments the reviewer made. |
| `open` | integer | The count of those comments still waiting for a disposition. |
| `loaded_at` | text | When the row was written. |

## Submission

Table `submission`. One deliverable due, with the document revision delivered and its submission. Owned by the `document` module and written by the document loader. It is a fact, read from a system or made by the kit's own runs. Its key is `contract_key` with `delivery_order_key` with `deliverable_key` with `due`.

| Field | Type | Description |
| --- | --- | --- |
| `deliverable_key` | text | The deliverable's identifier in lower case. |
| `deliverable` | text | The deliverable's identifier as the sheet spells it. |
| `document_key` | text | The document's identifier in lower case. |
| `document` | text | The document delivered. |
| `revision` | text | The revision delivered. |
| `due` | text | The day the deliverable is due. With `contract_key`, `delivery_order_key`, and `deliverable_key`, the key. |
| `submitted` | text | The day it was submitted, blank until then. |
| `letter` | text | The letter it was submitted under. |
| `tracking` | text | The tracking number of the submission. |
| `decision_letter` | text | The customer's letter that gives the decision, blank until it comes. |
| `loaded_at` | text | When the row was written. |
| `decision` | text | The government's decision. It is approved, approved with comments, or disapproved. |
| `decided` | text | The day of the decision, blank until then. |
| `contract_key` | text | The contract number in lower case. |
| `contract` | text | The contract it is delivered under, as the CDRL list spells it where one is loaded, else as the sheet does. |
| `delivery_order_key` | text | The delivery order's number in lower case. |
| `delivery_order` | text | The delivery order, spelled as `contract` is. |

## Contract Deliverable

Table `contract_deliverable`. One item of the contract data requirements list, from the CMDB module's exchange. Owned by the `document` module and written by the document loader. It is a copy of a record the CMDB keeps, from the CMDB module's exchange sheets. Its key is `contract_key` with `delivery_order_key` with `cdrl_key`.

| Field | Type | Description |
| --- | --- | --- |
| `contract_key` | text | The contract number in lower case. With `delivery_order_key` and `cdrl_key`, the key. |
| `delivery_order_key` | text | The delivery order's number in lower case. |
| `cdrl_key` | text | The CDRL's number in lower case. |
| `cdrl` | text | The CDRL's number as the sheet spells it, such as A001. |
| `title` | text | The deliverable's title. |
| `did` | text | The data item description it is prepared to. |
| `contract` | text | The contract number. |
| `delivery_order` | text | The delivery order under the contract. |
| `direction` | text | Whether the deliverable is owed or received. |
| `loaded_at` | text | When the row was written. |
| `clin` | text | The contract line item the deliverable is priced under. |
| `charge_code` | text | The charge code its work is charged to. |
| `did_revision` | text | The revision of the data item description. |

## Transfer

Table `transfer`. One transfer of a batch of items between networks, from request to arrival. Owned by the `transfer` module and written by the transfer loader. It is a decision, a record a person makes. Its key is `reference`.

| Field | Type | Description |
| --- | --- | --- |
| `reference` | text | The sending network's name, a dash, and a number. The key. |
| `network` | text | The network the transfer was requested on. |
| `direction` | text | The direction, as the requester stated it. |
| `requester` | text | Who asked for the transfer. |
| `reviewer` | text | Who read the material before it crossed. |
| `media` | text | The media the items moved on. |
| `classification` | text | The classification of the batch. |
| `requested_at` | text | When the transfer was requested. |
| `agent` | text | The data transfer agent who approved the batch. |
| `approved_at` | text | When the batch was approved. |
| `received_at` | text | When the items were checked on arrival. |
| `state` | text | requested, approved, or received. |
| `result` | text | intact or differs, once the items are checked on arrival. |
| `manifest` | text | The path of the manifest file this store read or wrote. |
| `received_by` | text | Who checked the items on arrival. |
| `requested_account` | text | The signed-in account that requested the transfer. |
| `approved_account` | text | The signed-in account that approved the batch. |
| `received_account` | text | The signed-in account that checked the items on arrival. |

## Transfer Item

Table `transfer_item`. One item of a transfer, with its hash before and after it crossed. Owned by the `transfer` module and written by the transfer loader. It is a decision, a record a person makes. Its key is `reference` with `path`.

| Field | Type | Description |
| --- | --- | --- |
| `reference` | text | The transfer. With `path`, the key. |
| `path` | text | The item's path under the transfer's folder. |
| `size` | integer | The item's size in bytes when it was listed. |
| `sha256` | text | The item's SHA-256 before it crossed. |
| `arrived_sha256` | text | The item's SHA-256 on arrival. |
| `result` | text | intact, altered, missing, or not listed. |

## Commit File

Table `commit_file`. One file a commit changed, as the server lists the commit's changes. Owned by the `record` module and written by the files loader. It is a fact, read from a system or made by the kit's own runs. Its key is `commit_id` with `path`.

| Field | Type | Description |
| --- | --- | --- |
| `commit_id` | text | The commit. With `path`, the key. |
| `path` | text | The file's path from the repository's top folder, such as `src/app.py`. |
| `change` | text | The kind of change, such as add, edit, or delete. |
| `lines_added` | integer | The lines the commit added to the file, from the clone. NULL for a binary file and for a commit not counted. |
| `lines_removed` | integer | The lines the commit removed from the file, the same way. |

## Commit Scan

Table `commit_scan`. One commit whose changed files have been read from the server. Owned by the `record` module and written by the files loader. It is a fact, read from a system or made by the kit's own runs. Its key is `commit_id`.

| Field | Type | Description |
| --- | --- | --- |
| `commit_id` | text | The commit. The key. |
| `files` | integer | The count of files the commit changed. |
| `scanned_at` | text | When its files were read. |
| `counted` | integer | 1 where the load read the commit's line counts from the clone. |

## Component Map

Table `component_map`. One line of the file to component map. It names a path pattern and its component. Owned by the `excerpt` module and written by the excerpt loader. It is a fact, read from a system or made by the kit's own runs. Its key is `position`.

| Field | Type | Description |
| --- | --- | --- |
| `position` | integer | The line's place in the sheet. The key. |
| `pattern` | text | The path pattern, with * for any run of characters. |
| `component` | text | The component the files that fit belong to. |
| `repository` | text | The repository whose files the line fits. Blank for a line that fits each one. |

## Interface

Table `interface`. One interface of the product, with the component on each side. Owned by the `excerpt` module and written by the excerpt loader. It is a copy of a record the CMDB keeps, from the CMDB module's exchange sheets. Its key is `name`.

| Field | Type | Description |
| --- | --- | --- |
| `name` | text | The interface's name. The key. |
| `side_a` | text | The component on one side. |
| `side_b` | text | The component on the other side. |

## Excerpt Mark

Table `excerpt_mark`. One component marked as not affected by a change, with the reason. Owned by the `excerpt` module and written by the excerpt loader. It is a decision, a record a person makes. Its key is `change_id` with `component`.

| Field | Type | Description |
| --- | --- | --- |
| `change_id` | integer | The change. With `component`, the key. |
| `component` | text | The component marked. |
| `reason` | text | Why the change does not affect it. |
| `marked_by` | text | Who marked it. |
| `marked_at` | text | When it was marked. |
| `marked_account` | text | The signed-in account that marked it. |

## Excerpt

Table `excerpt`. One component list produced for a change, with its counts and its file. Owned by the `excerpt` module and written by the excerpt loader. It is a fact, read from a system or made by the kit's own runs. Its key is `id`.

| Field | Type | Description |
| --- | --- | --- |
| `id` | integer | The row's number, assigned by the store. The key. |
| `change_id` | integer | The change the list is for. |
| `produced_at` | text | When the list was produced. |
| `components` | integer | The count of components written to the file. |
| `interfaces` | integer | The count of interfaces written to the file. |
| `unmapped` | integer | The count of files outside every pattern. |
| `file` | text | The file of names, relative to the workspace folder. |

## Work Item Field

Table `work_item_field`. The current value of a field the settings file has the work item load read. Owned by the `record` module and written by the work-items loader. It is a fact, read from a system or made by the kit's own runs. Its key is `work_item_id` with `field`.

| Field | Type | Description |
| --- | --- | --- |
| `work_item_id` | integer | The work item. With `field`, the key. |
| `field` | text | The field's reference name on the server. |
| `value` | text | The field's value at the last load. |
| `rev` | integer | The work item's revision at the last load. |

## Service

Table `service`. One shared service, with its owner, its support end, and what it depends on. Owned by the `service` module and written by the service loader. It is a copy of a record the CMDB keeps, from the CMDB module's exchange sheets. Its key is `service_key`.

| Field | Type | Description |
| --- | --- | --- |
| `service_key` | text | The service's name in lower case. The key. |
| `name` | text | The service's name as the sheet spells it. |
| `owner` | text | Who keeps the service. |
| `host` | text | Where it runs. |
| `version` | text | Its version. |
| `support_end` | text | The day its support ends, when the sheet gives one. |
| `depends_on` | text | The services it depends on, separated by semicolons. |
| `criticality` | text | Its criticality, in your own words. |
| `loaded_at` | text | When the row was last written. |

## Finding

Table `finding`. What a person decided about one commit a release audit flags. Owned by the `governance` module and written by the governance loader. It is a decision, a record a person makes. Its key is `tag` with `commit_id`.

| Field | Type | Description |
| --- | --- | --- |
| `tag` | text | The release's tag. With `commit_id`, the key. |
| `commit_id` | text | The commit the audit flags, or a design finding's id, such as `Planner/audit/added/column/Orders.Region`. |
| `owner` | text | Who owns the finding. |
| `due` | text | The day the finding is due to be settled. |
| `accepted_by` | text | Who accepted the finding, when it is accepted. |
| `accepted_at` | text | When it was accepted. |
| `reason` | text | Why it was accepted. |
| `updated_at` | text | When the row was last written. |
| `assigned_account` | text | The signed-in account that gave the finding its owner. |
| `accepted_account` | text | The signed-in account that accepted the finding. |

## Receipt

Table `receipt`. One receipt of software from another organization into the library. Owned by the `transfer` module and written by the transfer loader. It is a decision, a record a person makes. Its key is `reference`.

| Field | Type | Description |
| --- | --- | --- |
| `reference` | text | The network's name, a dash, R, and a number. The key. |
| `sender` | text | Who sent the software. |
| `received_by` | text | Who received it. |
| `accepted_against` | text | What it was accepted against, such as an agreement. |
| `checks` | text | The intake checks made, separated by semicolons. |
| `exception` | text | An exception to the checks, when one was made. |
| `authorized_by` | text | Who authorized the exception. |
| `received_at` | text | When the receipt was recorded. |
| `received_account` | text | The signed-in account that recorded the receipt. |

## Receipt Item

Table `receipt_item`. One file of a receipt, with its hash when it was received. Owned by the `transfer` module and written by the transfer loader. It is a decision, a record a person makes. Its key is `reference` with `path`.

| Field | Type | Description |
| --- | --- | --- |
| `reference` | text | The receipt. With `path`, the key. |
| `path` | text | The file's path under the received folder. |
| `size` | integer | The file's size in bytes. |
| `sha256` | text | The file's SHA-256 when it was received. |

## Release Media

Table `release_media`. One file of a release's media, with its hash when the media was recorded. Owned by the `release` module and written by the release loader. It is a fact, read from a system or made by the kit's own runs. Its key is `tag` with `path`.

| Field | Type | Description |
| --- | --- | --- |
| `tag` | text | The release's tag. With `path`, the key. |
| `path` | text | The file's path under the media folder. |
| `size` | integer | The file's size in bytes. |
| `sha256` | text | The file's SHA-256. |
| `recorded_at` | text | When the media was recorded. |

## Release Scan

Table `release_scan`. The count of findings one scan tool reported in one category for a release. Owned by the `release` module and written by the release loader. It is a fact, read from a system or made by the kit's own runs. Its key is `tag` with `tool` with `category`.

| Field | Type | Description |
| --- | --- | --- |
| `tag` | text | The release's tag. |
| `tool` | text | The scan tool. |
| `category` | text | The category of the findings, in your own words. |
| `findings` | integer | The count of findings. |
| `scanned_on` | text | The day of the scan. |
| `source` | text | `sarif` for a row counted from a SARIF file, where the category is a level. `sheet` for a row of the scans sheet. A NULL reads as `sheet`. |

## Release Decision

Table `release_decision`. One decision a named person made about a release. Owned by the `release` module and written by the release loader. It is a decision, a record a person makes. Its key is `tag` with `kind`.

| Field | Type | Description |
| --- | --- | --- |
| `tag` | text | The release's tag. With `kind`, the key. |
| `kind` | text | promotion, scan exception, or baseline confirmed. |
| `decided_by` | text | Who decided. |
| `text` | text | The decision, or where the exception is written down. |
| `decided_at` | text | When it was recorded. |
| `commit_id` | text | For a baseline confirmed, the commit the tag named when it was confirmed. |
| `decided_account` | text | The signed-in account that recorded the decision. |

## Design Object

Table `design_object`. One object of a database's design, as a reading of the catalog found it. Owned by the `release` module and written by the release loader. It is a fact, read from a system or made by the kit's own runs. Its key is `database` with `side` with `release` with `object_type` with `parent_object` with `object_name`.

| Field | Type | Description |
| --- | --- | --- |
| `database` | text | The name the settings file's designs section gives the database. |
| `side` | text | designed or delivered. |
| `release` | text | The release's tag the reading is for. |
| `object_type` | text | table, column, key, function, or stored procedure. |
| `parent_object` | text | The table a column or a key is in. NULL for the other objects. |
| `object_name` | text | The name, with its schema where it is not `dbo`. |
| `data_type` | text | A column's declared type. NULL for the other objects. |
| `read_at` | text | When the reading was taken. |

## Design Finding

Table `design_finding`. One finding of a release's database design audit or design check. Owned by the `release` module and written by the release loader. It is a fact, read from a system or made by the kit's own runs. Its key is `tag` with `finding`.

| Field | Type | Description |
| --- | --- | --- |
| `tag` | text | The release's tag. With `finding`, the key. |
| `database` | text | The name the settings file's designs section gives it. |
| `source` | text | audit or check, the command that found it. |
| `finding` | text | The finding's id, which the findings list prints. |
| `detail` | text | What was found, such as `not requested` or `the two types differ`. |
| `change` | text | Each change whose request is not shown, with commas. NULL when each change shows its request. |
| `found_at` | text | When the command found it. |

## Control Change

Table `control_change`. The day from which the rule governs a branch, and who decided it. Owned by the `governance` module and written by the governance loader. It is a decision, a record a person makes. Its key is `repository` with `branch`.

| Field | Type | Description |
| --- | --- | --- |
| `repository` | text | The repository whose integration branch it is. The key starts with it. |
| `branch` | text | The integration branch. The key. |
| `controlled_from` | text | The first day the rule governs commits on the branch. |
| `decided_by` | text | Who decided the day. |
| `reason` | text | Why the day was chosen. |
| `recorded_at` | text | When the row was written. |
| `plan` | text | The part of the program's CM plan that names the milestone. |
| `decided_account` | text | The signed-in account that recorded the day. |

## Control Commit

Table `control_commit`. The commit from which the rule governs the branch, and who decided it: a converted branch's, or the commit of a release audited before the kit. The commits it reaches are kept as the branch's converted commits. A branch has one that stands, and a withdrawn one stays as a row of its own. Owned by the `governance` module and written by the governance loader. It is a decision, a record a person makes. Its key is `repository` with `branch` with `recorded_at`.

| Field | Type | Description |
| --- | --- | --- |
| `repository` | text | The repository whose integration branch it is. The key starts with it. |
| `branch` | text | The integration branch. With `recorded_at`, the key. |
| `commit_id` | text | The control commit's whole id. |
| `decided_by` | text | Who decided the commit. |
| `reason` | text | Why the commit was chosen. |
| `recorded_at` | text | When the row was written. |
| `kind` | text | `converted`, where its commits read converted, or `audited release`, where they read before control. |
| `tag` | text | The audited release's tag, for that kind. |
| `audit` | text | Where the record of the release's audit made before the kit is kept. |
| `plan` | text | The part of the program's CM plan that names the milestone. |
| `withdrawn_by` | text | Who withdrew the control commit. |
| `withdrawn_at` | text | When it was withdrawn. |
| `withdrawn_reason` | text | Why it was withdrawn. |
| `decided_account` | text | The signed-in account that recorded the commit. |
| `withdrawn_account` | text | The signed-in account that withdrew it. |

## Converted Commit

Table `converted_commit`. A commit the branch's control commit reaches, from the server's history of that commit. It reads converted in the branch list. Owned by the `record` module and written by the code loader. It is the kit's own bookkeeping, or rows worked out from other rows. Its key is `repository` with `branch` with `commit_id`.

| Field | Type | Description |
| --- | --- | --- |
| `repository` | text | The repository whose integration branch it is. The key starts with it. |
| `branch` | text | The integration branch. It and `commit_id` are the key. |
| `commit_id` | text | The converted commit's whole id. |

## Commit Acceptance

Table `commit_acceptance`. A flagged commit on the integration branch that an acceptance covers, or that cm-kit 0.1.0 accepted on its own. Owned by the `governance` module and written by the governance loader. It is a decision, a record a person makes. Its key is `repository` with `branch` with `commit_id` with `acceptance_id`.

| Field | Type | Description |
| --- | --- | --- |
| `repository` | text | The repository whose integration branch it is. The key starts with it. |
| `branch` | text | The integration branch. With `commit_id` and `acceptance_id`, the key. |
| `commit_id` | text | The commit's id. |
| `accepted_by` | text | Who approved the acceptance, or who accepted the commit. |
| `reason` | text | Why it was accepted: the acceptance's justification. |
| `accepted_at` | text | When it was approved or accepted. |
| `acceptance_id` | text | The acceptance that covers the commit, `A-` and a number, or blank for a commit cm-kit 0.1.0 accepted on its own. |
| `status` | text | The commit's status in the branch list when it was proposed. |
| `withdrawn_by` | text | Who withdrew the acceptance cm-kit 0.1.0 made of the commit. |
| `withdrawn_at` | text | When it was withdrawn. |
| `accepted_account` | text | The signed-in account that approved or accepted it. |
| `withdrawn_account` | text | The signed-in account that withdrew it. |

## Closed Release

Table `closed_release`. A release of the integration branch whose audit is decided, closed as the team's internal baseline, so the gate judges only the commits after it. Owned by the `governance` module and written by the governance loader. It is a decision, a record a person makes. Its key is `repository` with `branch` with `tag`.

| Field | Type | Description |
| --- | --- | --- |
| `repository` | text | The repository whose integration branch it is. The key starts with it. |
| `branch` | text | The integration branch. With `tag`, the key. |
| `tag` | text | The release's tag. |
| `commit_id` | text | The commit the tag marked when the release was closed. |
| `decided_by` | text | Who decided the close. |
| `reason` | text | Why. |
| `acceptance_id` | text | The acceptance made of the findings accepted at the audit, if any. |
| `recorded_at` | text | When the close was recorded. |
| `withdrawn_by` | text | Who withdrew the close. |
| `withdrawn_at` | text | When it was withdrawn. |
| `decided_account` | text | The signed-in account that recorded the close. |
| `withdrawn_account` | text | The signed-in account that withdrew it. |

## Closed Commit

Table `closed_commit`. A commit the newest closed release's commit reaches, from the server's history of that commit. Where its own status does not pass, it reads closed in the branch list. Owned by the `record` module and written by the code loader. It is the kit's own bookkeeping, or rows worked out from other rows. Its key is `repository` with `branch` with `commit_id`.

| Field | Type | Description |
| --- | --- | --- |
| `repository` | text | The repository whose integration branch it is. The key starts with it. |
| `branch` | text | The integration branch. With `commit_id`, the key. |
| `commit_id` | text | The commit's whole id. |

## Commit Flag

Table `commit_flag`. The first time the kit judged a commit of the integration branch flagged, and the first time after that it read the commit as passing. Owned by the `governance` module and written by the governance loader. It is the kit's own bookkeeping, or rows worked out from other rows. Its key is `repository` with `branch` with `commit_id`.

| Field | Type | Description |
| --- | --- | --- |
| `repository` | text | The repository whose integration branch it is. The key starts with it. |
| `branch` | text | The integration branch. With `commit_id`, the key. |
| `commit_id` | text | The commit, as the branch list prints it. |
| `first_flagged_at` | text | When it was first judged flagged. |
| `first_status` | text | Its status then. |
| `settled_at` | text | When it first read as passing after that. |
| `settled_as` | text | Its status then, such as authorized or accepted. |

## Gate Step

Table `gate_step`. The newest reading of the gate step in the pipeline a repository's Build policy names, on its integration branch. Owned by the `pipeline` module and written by the pipeline loader. It is a fact, read from a system or made by the kit's own runs. Its key is `repository`.

| Field | Type | Description |
| --- | --- | --- |
| `repository` | text | The repository. The key. |
| `reading` | text | `present`, `absent`, or `continues on error`, as `cm pipeline policies` read it. |
| `detail` | text | The pipeline and its file, or why the step is absent. |
| `read_at` | text | When the server was read. |

## Acceptance

Table `acceptance`. A person's acceptance of a departure from the rule on the integration branch: flagged commits, or a period in which the gate reports and does not stop. Owned by the `governance` module and written by the governance loader. It is a decision, a record a person makes. Its key is `repository` with `branch` with `acceptance_id`.

| Field | Type | Description |
| --- | --- | --- |
| `repository` | text | The repository whose integration branch it is. The key starts with it. |
| `branch` | text | The integration branch. With `acceptance_id`, the key. |
| `acceptance_id` | text | `A-` and a number, unique in the workspace. |
| `classification` | text | `minor` or `major`. |
| `description` | text | The departure and its effect. |
| `justification` | text | Why it is accepted, and what refusing it would cost. |
| `effectivity` | text | `commits` or `period`. |
| `until` | text | The last day of a period, for a period. |
| `limitations` | text | What the acceptance limits. |
| `cause` | text | The condition that led to the departure. |
| `action` | text | The corrective action that keeps it from recurring. |
| `owner` | text | Who owns the corrective action. |
| `due` | text | The day the corrective action is due. |
| `closure` | text | How and when the acceptance closes. |
| `proposed_by` | text | Who proposed it. |
| `proposed_at` | text | When it was proposed. |
| `evidence` | text | The evidence file of the proposed list. |
| `disposition` | text | `proposed`, `approved`, `deferred`, `disapproved`, or `closed`. |
| `decided_by` | text | Who approved, deferred, or disapproved it, the latest of those. |
| `decided_at` | text | When. |
| `decision_reason` | text | The reason given with that disposition. |
| `withdrawn_by` | text | Who withdrew it. |
| `withdrawn_at` | text | When it was withdrawn. |
| `closed_by` | text | Who closed it, once its corrective action was done. |
| `closed_at` | text | When it was closed. |
| `closed_reason` | text | The reason given with the close. |
| `due_note` | text | Who set the corrective action's latest due day, with the account and when. |
| `proposed_account` | text | The signed-in account that proposed it. |
| `decided_account` | text | The signed-in account that approved, deferred, or disapproved it. |
| `withdrawn_account` | text | The signed-in account that withdrew it. |
| `closed_account` | text | The signed-in account that closed it. |

## ATC Run

Table `atc_run`. One run of ATC, as its store step recorded it in the evidence store. Owned by the `pipeline` module and written by the collect loader. It is a fact, read from a system or made by the kit's own runs. Its key is `folder`.

| Field | Type | Description |
| --- | --- | --- |
| `folder` | text | The run's folder under the evidence store. The key. |
| `repository` | text | The repository the run examined. |
| `project` | text | The project the pipeline is in. |
| `definition_id` | text | The pipeline's id. |
| `build_id` | text | The build's id. |
| `job_attempt` | integer | The attempt of the job that produced the run. |
| `branch` | text | The branch or the pull request merge ref the run examined. |
| `commit_hash` | text | The commit the run examined. |
| `job_status` | text | The job's status when the run was stored. |
| `atc_version` | text | The ATC version that produced the run. |
| `stored_at` | text | When the run was stored. |
| `files` | integer | The count of evidence files the run record lists. |
| `collected_at` | text | When the row was written. |

## ATC Evidence

Table `atc_evidence`. One ATC run whose evidence the collect loaded into the store. Owned by the `pipeline` module and written by the collect loader. It is a fact, read from a system or made by the kit's own runs. Its key is `folder`.

| Field | Type | Description |
| --- | --- | --- |
| `folder` | text | The run's folder under the evidence store. The key. |
| `loaded_at` | text | When the run's evidence was loaded. |

## ATC Verification

Table `atc_verification`. One record of a run's verification export. It ties a requirement to a test, with the result ATC read for it. Owned by the `pipeline` module and written by the collect loader. It is a fact, read from a system or made by the kit's own runs. Its key is `folder` with `position`.

| Field | Type | Description |
| --- | --- | --- |
| `folder` | text | The run the row came from. |
| `position` | integer | The record's place in the export. With `folder`, the key. |
| `requirement` | text | The requirement. Blank for a test that traces to zero requirements, or to one ATC's requirement files lack. |
| `test_case` | text | The test case. Blank for a requirement zero tests verify. |
| `procedure` | text | The test procedure, or the result's class and name for a test ATC names zero procedures for. |
| `sub_case` | text | The sub-case of the test case. |
| `by_hand` | integer | 1 when a person verified the requirement by hand. |
| `result` | text | The test's result in ATC's words, such as PASS or FAIL. |
| `status` | text | Whether the test ran, in ATC's words. |
| `test_type` | text | The test type, in ATC's words. |
| `environment` | text | The test environment the result came from. |
| `result_time` | text | When the test ran. |
| `requirement_type` | text | The requirement's level, in ATC's words. |

## ATC Design

Table `atc_design`. One record of a run's design trace. It ties a requirement to a design element. Owned by the `pipeline` module and written by the collect loader. It is a fact, read from a system or made by the kit's own runs. Its key is `folder` with `position`.

| Field | Type | Description |
| --- | --- | --- |
| `folder` | text | The run the row came from. |
| `position` | integer | The record's place in the export. With `folder`, the key. |
| `requirement` | text | The requirement. Blank for a design element that traces to zero requirements. |
| `design_element` | text | The design element. |
| `relation` | text | traced, orphan, unpopulated, or derived. |

## ATC Test Total

Table `atc_test_total`. The test counts of one test type in one run, from a test result summary. Owned by the `pipeline` module and written by the collect loader. It is a fact, read from a system or made by the kit's own runs. Its key is `folder` with `test_type` with `name`.

| Field | Type | Description |
| --- | --- | --- |
| `folder` | text | The run the row came from. |
| `test_type` | text | The test type, in ATC's words. ALL is the whole run. |
| `name` | text | The summary's name. With `folder` and `test_type`, the key. |
| `tests` | integer | The count of tests. |
| `passes` | integer | The count that passed. |
| `failures` | integer | The count that failed. |
| `disabled` | integer | The count that were switched off. |
| `seconds` | text | The seconds the tests took. |

## ATC Source Trace

Table `atc_source_trace`. One trace comment ATC found in a source file in one run. Owned by the `pipeline` module and written by the collect loader. It is a fact, read from a system or made by the kit's own runs. Its key is `folder` with `position`.

| Field | Type | Description |
| --- | --- | --- |
| `folder` | text | The run the row came from. |
| `position` | integer | The record's place in the export. With `folder`, the key. |
| `requirement` | text | The requirement the comment names. |
| `design_element` | text | The design element the comment names. |
| `file` | text | The source file, from the top of the repository where the settings file names the sources folder. |
| `function` | text | The function the comment is on. |
| `start_line` | integer | The first line of the function. |
| `stop_line` | integer | The last line of the function. |
| `status` | text | ATC's status for the trace, such as POPULATED or ORPHAN. |
| `commit_hash` | text | The commit the run examined. |

## ATC Implementation

Table `atc_implementation`. Whether one requirement has code behind it in one run. Owned by the `pipeline` module and written by the collect loader. It is a fact, read from a system or made by the kit's own runs. Its key is `folder` with `requirement`.

| Field | Type | Description |
| --- | --- | --- |
| `folder` | text | The run the row came from. |
| `requirement` | text | The requirement. With `folder`, the key. |
| `state` | text | implemented, for a source file of its own or of a requirement beneath it, or unimplemented. |
| `reason` | text | The reason ATC's files give for a requirement that zero source files implement. |

## ATC Authorship

Table `atc_authorship`. One author of one artifact, as a run's authorship export states it. Owned by the `pipeline` module and written by the collect loader. It is a fact, read from a system or made by the kit's own runs. Its key is `folder` with `position`.

| Field | Type | Description |
| --- | --- | --- |
| `folder` | text | The run the row came from. |
| `position` | integer | The record's place in the export. With `folder`, the key. |
| `artifact` | text | The artifact, such as a requirement or a test case. |
| `kind` | text | The kind of artifact, in ATC's words. |
| `author` | text | The author's name. |
| `authored_at` | text | When the author committed the artifact. |
| `commit_hash` | text | The commit the run examined. |

## ATC Requirement Parent

Table `atc_requirement_parent`. One parent of one requirement in one run, with the parent's specification. Owned by the `pipeline` module and written by the collect loader. It is a fact, read from a system or made by the kit's own runs. Its key is `folder` with `requirement` with `parent`.

| Field | Type | Description |
| --- | --- | --- |
| `folder` | text | The run the row came from. |
| `requirement` | text | The requirement. |
| `parent` | text | The parent as ATC traced it. Blank for a top requirement, which traces to zero parents. |
| `level` | text | The requirement's level, in ATC's words. |
| `verification_method` | text | How the requirement is verified. |
| `specification` | text | The specification of the settings file the parent belongs to, blank when ATC leaves it out. |

## Delivery Bundle

Table `delivery_bundle`. One Git bundle built from a release tag for delivery, with its checksum. Owned by the `document` module and written by the document loader. It is a fact, read from a system or made by the kit's own runs. Its key is `tag`.

| Field | Type | Description |
| --- | --- | --- |
| `tag` | text | The release's tag. The key. |
| `commit_id` | text | The commit the tag marks in the repository bundled. |
| `file` | text | The path of the bundle file. |
| `sha256` | text | The SHA-256 of the bundle file when it was built. |
| `built_at` | text | When the bundle was built. |

## Work Item State Category

Table `work_item_state_category`. A state of a work item type, with the category the server gives it. Owned by the `record` module and written by the work-items loader. It is a fact, read from a system or made by the kit's own runs. Its key is `type` with `state`.

| Field | Type | Description |
| --- | --- | --- |
| `type` | text | The work item type. With `state`, the key. |
| `state` | text | The state's name. |
| `category` | text | Proposed, InProgress, Resolved, Completed, or Removed, as the server gave it. |

## Iteration

Table `iteration`. An iteration of the project, as the server lists it, with its days. Owned by the `record` module and written by the work-items loader. It is a fact, read from a system or made by the kit's own runs. Its key is `path`.

| Field | Type | Description |
| --- | --- | --- |
| `path` | text | The iteration's path, written as a work item names it. The key. |
| `start` | text | Its first day, YYYY-MM-DD, where the server gives one. |
| `finish` | text | Its last day, YYYY-MM-DD, where the server gives one. |

## Load Run

Table `load_run`. One run of a loader, with when it ran and what it counted. Owned by the `record` module and written by every loader. It is the kit's own bookkeeping, or rows worked out from other rows. Its key is `id`.

| Field | Type | Description |
| --- | --- | --- |
| `id` | integer | The run's number, assigned by the store. |
| `loader` | text | The loader's name, such as work-items. |
| `started` | text | When the run started. |
| `finished` | text | When the run finished. |
| `counts` | text | The run's counts as JSON. |
| `dry_run` | integer | 0. A dry run rolls back, and its row goes with the rest of its writes. |

## Work Item Release

Table `work_item_release`. The earliest release that delivers a work item: the tag that reaches one of the commits the work item's completed pull requests brought, and the fewest commits. Owned by the `record` module and written by the tags loader. It is a fact, read from a system or made by the kit's own runs. Its key is `work_item_id`.

| Field | Type | Description |
| --- | --- | --- |
| `work_item_id` | integer | The work item. The key. |
| `tag` | text | The release's tag. |
| `repository` | text | The repository the tag is in. |
| `tagged_at` | text | When the tag was made, as the tag record gives it. |

## Pi Objective

Table `pi_objective`. One PI objective from the release train's sheet, as one load read it. Each load keeps its rows. Owned by the `record` module and written by the objectives loader. It is a fact, read from a system or made by the kit's own runs. Its key is `id`.

| Field | Type | Description |
| --- | --- | --- |
| `id` | integer | The row's number, assigned by the store. The key. |
| `increment` | text | The program increment. |
| `area_path` | text | The team's area path. |
| `objective` | text | The objective. |
| `committed` | integer | 1 for a committed objective, 0 for an uncommitted one. |
| `planned` | integer | The business value planned, from 1 to 10. |
| `achieved` | integer | The business value achieved, from 1 to 10, if assessed. |
| `loaded_at` | text | When the load ran. |

## ATC Measure

Table `atc_measure`. One measure of one ATC run: a numeric field of a summary export, such as the code coverage summary or the traceability summary, named by the export's kind and the field's path. Owned by the `pipeline` module and written by the collect loader. It is a fact, read from a system or made by the kit's own runs. Its key is `folder` with `kind` with `part` with `measure`.

| Field | Type | Description |
| --- | --- | --- |
| `folder` | text | The run's folder under the evidence store. |
| `kind` | text | The export's kind, such as traceability-summary. |
| `part` | text | The test type or the name the record gives. The empty string `''` for the export's `ALL` record and for the record named for the project. |
| `measure` | text | The field's path in the record, such as the orphan count, `orphan_count`. |
| `value` | real | The field's value. A flag is 1 or 0. |

## Problem Declaration

Table `problem_declaration`. The problems a release declared it ships with: its day and the count. A declaration made again is a row of its own, and the row it replaces stays, marked withdrawn. Owned by the `release` module and written by the release loader. It is a decision, a record a person makes. Its key is `tag` with `number`.

| Field | Type | Description |
| --- | --- | --- |
| `tag` | text | The release's tag. With `number`, the key. |
| `declared_on` | text | The release's day, in UTC. |
| `source` | text | baseline confirmed or tagged: where the day came from. |
| `recorded_at` | text | When the declaration was recorded. |
| `problems` | integer | The count of problems declared. |
| `number` | integer | The declaration's number for the release, from 1. |
| `area` | text | The area path the declaration was made for. NULL where the command's `--area` and the settings file's area line for the tag's repository are both left out. |
| `withdrawn_by` | text | Who declared the release's problems again. |
| `withdrawn_at` | text | When the declaration made again took its place. |
| `withdrawn_reason` | text | Why the problems were declared again. |
| `withdrawn_account` | text | The signed-in account that declared the problems again. |

## Declared Problem

Table `declared_problem`. One problem a release declared, with its state on the release's day. Owned by the `release` module and written by the release loader. It is the kit's own bookkeeping, or rows worked out from other rows. Its key is `tag` with `declaration` with `work_item_id`.

| Field | Type | Description |
| --- | --- | --- |
| `tag` | text | The release's tag. With `declaration` and `work_item_id`, the key. |
| `work_item_id` | integer | The problem's work item. |
| `type` | text | The work item's type. |
| `title` | text | Its title on the release's day. |
| `state` | text | Its state on the release's day. |
| `category` | text | DR for a discrepancy report, NULL for a defect. |
| `declaration` | integer | The number of the declaration that lists it. |

## Release Value

Table `release_value`. One value of a release's Software Version Description, from the CMDB. Owned by the `release` module and written by the release loader. It is a copy of a record the CMDB keeps, from the CMDB module's exchange sheets. Its key is `tag` with `part` with `name`.

| Field | Type | Description |
| --- | --- | --- |
| `tag` | text | The release's tag. With `part` and `name`, the key. |
| `part` | text | field, component, document, or supplied. |
| `name` | text | A field's name, a component's or supplied product's name, or a document's number. |
| `value` | text | A field's value, a supplied product's version, or a document's revision. |
| `detail` | text | A document's type and title, or a supplied product's origin. |
| `record` | text | The CMDB type and attribute the value came from. |
| `loaded_at` | text | When the sheet was loaded. |

## Release SBOM

Table `release_sbom`. A release's software bill of materials, as the pipeline wrote it. Owned by the `release` module and written by the release loader. It is a fact, read from a system or made by the kit's own runs. Its key is `tag`.

| Field | Type | Description |
| --- | --- | --- |
| `tag` | text | The release's tag, the key. |
| `source` | text | The file, or the build and artifact, it was read from. |
| `sha256` | text | The file's SHA-256. |
| `form` | text | The file's format, SPDX. |
| `version` | text | The format's version, 2.2 or 2.3. |
| `created` | text | When the tool wrote it, as the file states. |
| `creators` | text | The organization and the tool that wrote it. |
| `recorded_at` | text | When it was recorded. |

## Release Package

Table `release_package`. One package a release's bill of materials lists. Owned by the `release` module and written by the release loader. It is a fact, read from a system or made by the kit's own runs. Its key is `tag` with `name` with `version`.

| Field | Type | Description |
| --- | --- | --- |
| `tag` | text | The release's tag. With `name` and `version`, the key. |
| `name` | text | The package's name. |
| `version` | text | The package's version. |
| `supplier` | text | Who supplied it, where the file states it. |
| `license` | text | Its license, where the file states it. |
| `purl` | text | Its package URL, where the file states it. |
| `described` | integer | 1 for the package the document describes, the release. |

## Release SBOM File

Table `release_sbom_file`. One file a release's bill of materials lists, with its hash. Owned by the `release` module and written by the release loader. It is a fact, read from a system or made by the kit's own runs. Its key is `tag` with `path`.

| Field | Type | Description |
| --- | --- | --- |
| `tag` | text | The release's tag. With `path`, the key. |
| `path` | text | The file's path under the build's output. |
| `sha256` | text | The file's SHA-256, as the bill of materials states it. |

## Release Advisory

Table `release_advisory`. One security advisory a release's bill of materials gives for a package. Owned by the `release` module and written by the release loader. It is a fact, read from a system or made by the kit's own runs. Its key is `tag` with `package` with `version` with `identifier`.

| Field | Type | Description |
| --- | --- | --- |
| `tag` | text | The release's tag. With the package and identifier, the key. |
| `package` | text | The package's name. |
| `version` | text | The package's version. |
| `identifier` | text | The advisory's identifier, such as a GHSA identifier. |
| `severity` | text | Its severity, or unknown when the file leaves it out. |
| `summary` | text | Its summary. |

## Account

Table `account`. One account that is a direct member of a group of the project on the work tracking server, as the latest people load read it. A build service's account is one too. Owned by the `record` module and written by the people loader. `cm record export` writes it only where `--type account` names it. It is a fact, read from a system or made by the kit's own runs. Its key is `unique_name`.

| Field | Type | Description |
| --- | --- | --- |
| `unique_name` | text | The account's domain and sign-in name, joined by a backslash. The key. |
| `display_name` | text | The name the server shows for the account, the person's own where they set one. |

## Group Member

Table `group_member`. One account's direct membership of one group of the project, as the latest people load read it. A team's group is one of the project's groups. Owned by the `record` module and written by the people loader. `cm record export` writes it only where `--type group_member` names it. It is a fact, read from a system or made by the kit's own runs. Its key is `group_name` with `unique_name`.

| Field | Type | Description |
| --- | --- | --- |
| `group_name` | text | The group's name. With `unique_name`, the key. |
| `unique_name` | text | The account's unique name. |

