# Settings reference

This page is written from the table of settings lines, `cmkit/settings/lines.py`, by
`tools/settings_reference.py`; don't edit it by hand. Regenerate it after a change to the
table, as the gate checks.

A name with `<placeholder>` stands for one table for each of its kind, such as one for each
repository. A line marked "per project" may be set for one project in a `[projects.<project>]`
table of the app's file. The JSON Schemas beside this page, in `schemas/`, give the same lines
to an editor that reads them, such as VS Code with Even Better TOML.

## settings.toml

| Line | Type | Default | Per project | Meaning |
| --- | --- | --- | --- | --- |
| `workspace.name` | text |  |  | The workspace's name, which its facts and reports carry |
| `workspace.network` | text |  |  | The network the workspace is on, such as low or high |
| `work_tracking.collection` | address |  |  | The Azure DevOps collection the work items are in |
| `work_tracking.project` | text |  | yes | The Azure DevOps project of the app |
| `work_tracking.token_variable` | text | `"CM_TOKEN"` |  | The variable, or Credential Manager entry, that holds the personal access token |
| `work_tracking.approved_state` | text | `"Approved"` | yes | The state a change is in once it's approved |
| `work_tracking.withdrawn_states` | list of text | `["Removed"]` | yes | The states that withdraw a change's approval |
| `work_tracking.approvers` | list of text |  | yes | The people who may approve a change, by display name or account |
| `work_tracking.approver_group` | text | `"Product Owners"` | yes | The group whose members may approve a change |
| `work_tracking.design_document_field` | text |  | yes | The work item field that links a change's design document |
| `work_tracking.story_points_field` | text | `"Microsoft.VSTS.Scheduling.StoryPoints"` | yes | The field of a work item's story points |
| `work_tracking.severity_field` | text | `"Microsoft.VSTS.Common.Severity"` | yes | The field of a defect's severity |
| `work_tracking.defect_types` | list of text | `["Bug"]` | yes | The work item types that are defects |
| `work_tracking.change_types` | list of text |  | yes | The work item types that are changes |
| `work_tracking.planned_increment_field` | text | `"Custom.PlannedProgramIncrement"` | yes | The field of the program increment a work item is planned for |
| `work_tracking.increments` | table of text |  | yes | Each program increment with the iteration path it covers |
| `work_tracking.cause_field` | text | `"Custom.Cause"` | yes | The field of a defect's cause |
| `work_tracking.board_priority_field` | text | `"Custom.BoardPriority"` | yes | The field of a work item's board priority |
| `work_tracking.found_in_release_field` | text | `"Custom.FoundInRelease"` | yes | The field of the release a defect was found in |
| `work_tracking.proposed_fix_field` | text | `"Microsoft.VSTS.CMMI.ProposedFix"` | yes | The field of a defect's proposed fix |
| `work_tracking.workaround_field` | text | `"Custom.Workaround"` | yes | The field of a defect's workaround |
| `code.repository` | text |  | yes | The repository, where the file lists one |
| `code.integration_branch` | text |  | yes | The branch pull requests complete into |
| `code.release_branch` | text |  | yes | The branch a release is cut from, where it isn't the tag's |
| `code.repositories` | table of text |  | yes | The other repositories, each with its integration branch |
| `code.repositories.<repository>.integration_branch` | text |  | yes | The branch the repository's pull requests complete into |
| `code.repositories.<repository>.release_branch` | text |  | yes | The repository's release branch |
| `code.repositories.<repository>.release_branches` | list of text |  | yes | The repository's release branches, as names or patterns |
| `code.repositories.<repository>.protected_branches` | list of text |  | yes | The repository's branches no one pushes to but through a pull request |
| `code.repositories.<repository>.clone` | path |  | yes | Where the repository is cloned |
| `code.repositories.<repository>.build` | text |  | yes | The build that gates the repository |
| `code.repositories.<repository>.approvers` | list of text |  | yes | The people who may approve the repository's changes |
| `code.repositories.<repository>.atc` | true or false |  | yes | Whether the repository's builds run ATC |
| `code.repositories.<repository>.area` | text |  | yes | The area path of the repository's work |
| `code.repositories.<repository>.release` | text |  | yes | The release the repository is part of |
| `code.repositories.<repository>.parent_branch` | text |  | yes | The branch the repository's integration branch was made from |
| `code.repositories.<repository>.project` | text |  | yes | The project the repository is in |
| `code.team_lead_group` | text | `"Team Leads"` | yes | The group of team leads |
| `code.project_lead_group` | text | `"Project Leads"` | yes | The group of project leads |
| `code.tag_groups` | list of text | `["Build Engineers", "Configuration Management"]` | yes | The groups whose members may make a release tag |
| `code.report_period_days` | integer | `90` | yes | The days a report looks back over |
| `code.unit_test_evidence` | text | `"unit test"` | yes | The name of the unit test evidence a pull request carries |
| `code.clone` | path |  | yes | Where the repository is cloned on this computer |
| `code.default` | text |  | yes | The default repository among the tables of code.repositories |
| `intake.export_type` | text |  | yes | The work item type the tracker's export holds |
| `intake.number_field` | text |  | yes | The export's field of a change request's number |
| `intake.reference_field` | text |  | yes | The export's field of a change request's reference |
| `intake.category_field` | text |  | yes | The export's field a change request's category is read from |
| `intake.feature_type` | text | `"Feature"` | yes | The work item type a change request becomes |
| `intake.fields` | table of text |  | yes | Each export field with the work item field it fills |
| `intake.categories` | table of text |  | yes | Each change request type with the category it is |
| `release.blocking_categories` | list of text |  | yes | The scan categories whose findings block a release |
| `release.blocking_levels` | list of text |  | yes | The finding levels that block a release |
| `release.types` | table of text |  | yes | Each release type with what it means |
| `service.request_type` | text |  | yes | The work item type of a service request |
| `service.change_type` | text |  | yes | The work item type of a service change |
| `service.service_field` | text |  | yes | The field of the service a request is for |
| `service.change_field` | text |  | yes | The field that links a request to its change |
| `service.board` | list of text |  | yes | The board columns of the service desk |
| `svd.sections_folder` | path |  | yes | The folder of the version description's sections |
| `svd.title` | text | `"Software Version Description"` | yes | The version description's title |
| `svd.system` | text |  | yes | The system the version description is of |
| `svd.markings` | text |  | yes | The markings on each page |
| `svd.prepared_for` | text |  | yes | Who the version description is for |
| `svd.prepared_by` | text |  | yes | Who prepares the version description |
| `svd.distribution` | text |  | yes | The distribution statement |
| `svd.fields` | list of text |  | yes | The work item fields the description lists |
| `svd.tailored_out` | list of text |  | yes | The sections tailored out of the description |
| `output.folder` | path | `"output"` |  | The folder reports are written into; checked: under the workspace folder |
| `branching.release_branches` | list of text |  | yes | The release branches, as names or patterns |
| `branching.protected_branches` | list of text |  | yes | The branches no one pushes to but through a pull request |
| `branching.work_item_in_branch` | pattern |  | yes | The pattern of a branch name, with the work item's number in its one pair of brackets; checked: one group, around the number |
| `atc.evidence_store` | path |  | yes | The folder ATC stores each run's evidence in |
| `atc.requirements` | path |  | yes | The folder of ATC's requirement files |
| `atc.requirement_field` | text |  | yes | The work item field that names a change's requirement |
| `atc.sources_folders` | list of text |  | yes | The folders ATC traces source files under |
| `atc.specifications` | table of lists of text |  | yes | Each specification with the paragraphs it has |
| `atc.minimum_gates` | integer |  | yes | The fewest gates an ATC run has to pass |
| `warehouse.server` | text |  |  | The SQL Server of the CM database and the warehouse |
| `warehouse.port` | integer | `1433` |  | The SQL Server's port |
| `warehouse.authentication` | sql or windows | `"sql"` |  | How to sign in to the SQL Server |
| `warehouse.user` | text |  |  | The SQL login, for a sql sign-in |
| `warehouse.password_variable` | text | `"CM_WAREHOUSE_PASSWORD"` |  | The variable that holds the SQL login's password |
| `warehouse.cm_database` | text |  |  | The CM database: the CMDB, the records and the facts |
| `warehouse.database` | text |  |  | The warehouse's database, where it isn't the CM database |
| `warehouse.schema` | text | `"wh"` |  | The warehouse's schema |
| `warehouse.rebuildable` | true or false | `false` |  | Whether the warehouse's tables may be dropped and made again |
| `warehouse.rebuild_user` | text |  |  | The SQL login that may drop the warehouse's tables |
| `warehouse.rebuild_password_variable` | text | `"CM_WAREHOUSE_REBUILD_PASSWORD"` |  | The variable that holds the rebuild login's password |
| `warehouse.certificate` | path |  |  | The certificate of the authority that signed the server's; "none" accepts an unencrypted connection |
| `document.contract` | text |  | yes | The contract the deliverables are under |
| `tracked_files.folders` | list of text |  | yes | The folders whose files are counted, from the repository's top |
| `tracked_files.generated` | list of text |  | yes | The generated files left out of the counts |
| `tracked_files.languages` | table of lists of text |  | yes | Each language with its file extensions |
| `policies.build` | text |  | yes | The build a pull request has to pass |
| `policies.minimum_approver_count` | integer | `1` | yes | The fewest approvals a pull request needs |
| `policies.creator_vote_counts` | true or false |  | yes | Whether the creator's own vote counts |
| `policies.reset_on_source_push` | true or false |  | yes | Whether a push resets the votes |
| `policies.block_last_pusher_vote` | true or false |  | yes | Whether the last pusher's vote is refused |
| `policies.allow_squash` | true or false |  | yes | Whether a squash merge is allowed |
| `policies.allow_no_fast_forward` | true or false |  | yes | Whether a merge commit is allowed |
| `policies.allow_rebase` | true or false |  | yes | Whether a rebase and fast-forward is allowed |
| `policies.allow_rebase_merge` | true or false |  | yes | Whether a rebase with a merge commit is allowed |
| `policies.required_reviewers` | list of tables |  | yes | The reviewers each pull request needs |
| `policies.builds` | table of text |  | yes | Each repository's build, where it isn't policies.build |
| `designs.<database>.server` | text |  |  | The SQL Server of the design databases |
| `designs.<database>.port` | integer | `1433` |  | The SQL Server's port |
| `designs.<database>.authentication` | sql or windows | `"sql"` |  | How to sign in |
| `designs.<database>.user` | text |  |  | The SQL login, for a sql sign-in |
| `designs.<database>.password_variable` | text | `"CM_DESIGN_PASSWORD"` |  | The variable that holds the SQL login's password |
| `designs.<database>.certificate` | path |  |  | The certificate of the server's authority |
| `designs.<database>.designed` | text |  |  | The database the design is kept in |
| `designs.<database>.delivered` | text |  |  | The database the release delivered |
| `designs.<database>.folders` | list of text |  |  | The folders of the design's scripts |
| `settings.repository` | text |  |  | The repository that holds the settings |
| `settings.branch` | text |  |  | The settings repository's branch |
| `settings.project` | text |  |  | The settings repository's project |
| `settings.refuse_full_copy` | true or false |  |  | Whether a repository's file may not copy the app's whole |
| `settings.known_differences` | list of text |  |  | The differences between files the team accepts |
| `settings.comment_limit` | integer |  |  | The longest comment a settings file may carry |
| `repositories.<repository>.project` | text |  |  | The project the repository is in |
| `repositories.<repository>.integration_branch` | text |  |  | The branch the repository's pull requests complete into |
| `repositories.<repository>.release_branch` | text |  |  | The repository's release branch |
| `repositories.<repository>.release_branches` | list of text |  |  | The repository's release branches |
| `repositories.<repository>.protected_branches` | list of text |  |  | The repository's protected branches |
| `repositories.<repository>.build` | text |  |  | The build that gates the repository |
| `repositories.<repository>.approvers` | list of text |  |  | Who may approve the repository's changes |
| `repositories.<repository>.atc` | true or false |  |  | Whether the repository's builds run ATC |
| `repositories.<repository>.area` | text |  |  | The area path of the repository's work |
| `repositories.<repository>.release` | text |  |  | The release the repository is part of |
| `repositories.<repository>.parent_branch` | text |  |  | The branch it was made from |
| `projects.<project>` | table |  |  | The lines of the app's sections set for one project |

## cm-repository.toml

| Line | Type | Default | Per project | Meaning |
| --- | --- | --- | --- | --- |
| `work_tracking.approvers` | list of text |  |  | The people who may approve a change, by display name or account |
| `svd.sections_folder` | path |  |  | The folder of the version description's sections |
| `svd.title` | text | `"Software Version Description"` |  | The version description's title |
| `svd.system` | text |  |  | The system the version description is of |
| `svd.markings` | text |  |  | The markings on each page |
| `svd.prepared_for` | text |  |  | Who the version description is for |
| `svd.prepared_by` | text |  |  | Who prepares the version description |
| `svd.distribution` | text |  |  | The distribution statement |
| `svd.fields` | list of text |  |  | The work item fields the description lists |
| `svd.tailored_out` | list of text |  |  | The sections tailored out of the description |
| `branching.release_branches` | list of text |  |  | The release branches, as names or patterns |
| `branching.protected_branches` | list of text |  |  | The branches no one pushes to but through a pull request |
| `branching.work_item_in_branch` | pattern |  |  | The pattern of a branch name, with the work item's number in its one pair of brackets; checked: one group, around the number |
| `atc.requirements` | path |  |  | The folder of ATC's requirement files |
| `atc.runs` | true or false |  |  | Whether the repository's builds run ATC |
| `repository.release_branch` | text |  |  | The repository's release branch |
| `repository.build` | text |  |  | The build that gates the repository |
| `repository.approvers` | list of text |  |  | Who may approve the repository's changes |
| `repository.area` | text |  |  | The area path of the repository's work |
| `repository.release` | text |  |  | The release the repository is part of |
| `repository.parent_branch` | text |  |  | The branch it was made from |
| `branch_policies.<branch>` | table |  |  | The policies of one of the repository's branches |

## cm-local.toml

| Line | Type | Default | Per project | Meaning |
| --- | --- | --- | --- | --- |
| `code.clone` | path |  |  | Where the repository is cloned on this computer |
| `warehouse.certificate` | path |  |  | The certificate of the authority that signed the server's; "none" accepts an unencrypted connection |
| `clones.<repository>` | path |  |  | Where a repository is cloned on this computer |
| `workspaces.<workspace>` | path |  |  | Another workspace's folder on this computer |
| `kit.wheels` | path |  |  | The folder of the kit's wheels on this computer |
| `cmdb.<line>` | table |  |  | The CMDB module's lines on this computer |
