# Conventions

This page states each name and form the kit and the server expect, once. The configuration management lead reads it to set each repository up the same way. The build engineers, the pipeline engineer, and the project administrator read the rows for their own work. A row gives the form, the line of the settings file or the server's setting that states it, and the page with the steps.

A settings line is written with its section, as in `code.tag_groups`, the `tag_groups` line of the `code` section. A line of one repository's table is written `code.repositories.<repository>.build`, where `<repository>` is the repository's name. [Settings File](Settings-File.md) gives each line's values.

That name is the single settings file's. With the split layout, each line of a repository's table is in the file of the person who owns it.

| Line, as this manual names it | With the split layout |
| --- | --- |
| `code.repositories.<repository>.integration_branch` | `integration_branch` of the repository's table under `repositories`, in the app's `settings.toml` |
| `code.repositories.<repository>.clone` | The repository's line under `clones`, in `cm-local.toml` |
| `code.repositories.<repository>.build`, `.release_branch`, `.approvers`, and `.area`, and `work_tracking.approvers` | The same line under `repository`, in the repository's `cm-repository.toml` |
| `code.repositories.<repository>.atc` | `runs` under `atc`, in the repository's `cm-repository.toml` |
| `branching` and `atc.requirements` | The same lines, in the repository's `cm-repository.toml` |
| `warehouse.certificate` and the `manual` section | The same lines, in `cm-local.toml` |

A line in `cm-repository.toml` takes effect once a pull request brings the file to the repository's integration branch. Settings File Tables on [Repositories](../Configuration/Repositories.md) shows the files.

The settings file states each branch, tag form, and pipeline name the kit reads. Where a row gives a name such as `Release-1.0.0-ER-B4`, the name is an example, and the settings file states the team's.

## Release Tags

A release is a tag. The build engineers make the tag, and the tag load reads it.

| Convention | Form | Stated in | Steps |
| --- | --- | --- | --- |
| Tag name | One of the team's forms, with no spaces, tildes, or colons | `release.types`, a pattern for each release type. The pattern has to fit the tag's whole name | Name under Release Tag on [Releases](../User-Guide/cm-kit/Releases.md) |
| Order of the forms | The kit takes the first pattern a tag fits, so the maintenance form goes above the formal one | The order of the lines of `release.types` | Release Types under Release Audit on [Releases](../User-Guide/cm-kit/Releases.md) |
| Tag name across repositories | A name of its own across the project's repositories. The tag load refuses a name two repositories have | The tag's name, with the product in it | Settings File Tables on [Repositories](../Configuration/Repositories.md) |
| Tagged commit | A commit on the integration branch, or on a release branch. A commit on another branch reads `off branch` | The branch lines under Branches | Tag Rules on [Releases](../User-Guide/cm-kit/Releases.md) |
| Kind of tag | An annotated tag, which has its tagger's name and its own time | Git, with `-a`, or the server's tag form | Tag Rules on [Releases](../User-Guide/cm-kit/Releases.md) |
| Taggers | The members of the tag groups alone have `Create tag` | `code.tag_groups` | Tags on [Server Requirements](Server-Requirements.md) |

The example forms have these parts. A team with other forms writes its own patterns.

| Part | Example | Rule |
| --- | --- | --- |
| Word | `Release` | The same in each tag |
| Product | `Route-Planner`, in `Release-Route-Planner-2.4.0-ER-B1` | Present where the project has several repositories |
| Version | `1.0.0` | A maintenance release adds one to the third number, as in `1.0.1` |
| Release type | `ER` or `FR` | `ER` is an engineering release, and `FR` is a final release or a maintenance release |
| Build number | `B4` | It starts at 1 for a version and release type, and goes up by one with each tag |

## Branches

Capital letters matter in a branch's name, as they do in Git.

| Convention | Form | Stated in | Steps |
| --- | --- | --- | --- |
| Integration branch | The branch a repository's pull requests complete into. The store keeps a branch's decisions under the repository and the branch's name | `code.repositories.<repository>.integration_branch`. With one repository and its lines straight under `code`, `code.integration_branch` | Settings File Tables on [Repositories](../Configuration/Repositories.md) |
| One release branch | A branch's name, such as `main` | `code.repositories.<repository>.release_branch`. With one repository and its lines straight under `code`, `code.release_branch` | Branching Scheme on [Repositories](../Configuration/Repositories.md) |
| Several release branches | A list. An item is a branch's name, or a name that ends in `*`, which fits each branch whose name starts with the text before it | `branching.release_branches`, or `code.repositories.<repository>.release_branches` for one repository. A table with this line and `release_branch` is refused | Branching Scheme on [Repositories](../Configuration/Repositories.md) |
| Release branch of a version | A branch in one folder, as in `release/<version>`, which the item `release/*` fits | The same lines | Branching Scheme on [Repositories](../Configuration/Repositories.md) |
| Protected branch | A list of the same two kinds of item. A protected branch takes a change by pull request alone. A release branch is protected as a release branch, so the list leaves it out | `branching.protected_branches`, or `code.repositories.<repository>.protected_branches` | Policy Check on [Server Project](../Configuration/Server-Project.md) |
| Feature branch | The Feature's id alone, such as `8103` | The branch's name. `cm intake create` makes a branch of this name | Feature Branch on [Pipelines](../Configuration/Pipelines.md) |
| Feature branch with a longer name | A name with the work item's number inside it, such as `2.4-fix-8103-jdoe` | `branching.work_item_in_branch`, a pattern with one pair of round brackets around the number | Branching Section on [Settings File](Settings-File.md) |
| Branch of a pull request's build | `refs/pull/<id>/merge`, where `<id>` is the pull request's id | The server | Run Identity on [ATC](../Configuration/ATC.md) |

## Pull Requests

| Convention | Form | Stated in | Steps |
| --- | --- | --- | --- |
| Work item link | A pull request links a work item that is a change, or one with a change above it. The build's link step writes the link from the branch's name | The server's policy Check for linked work items, which the `policies` section asks for | Pull Request on [Development](../User-Guide/cm-kit/Development.md) |
| Definition of done | The pull request's description, filled from a template file. A checked item names the unit test with the words `unit test` | `code.unit_test_evidence` for the words. The template files under Repository Files | Pull Request Templates on [Pipelines](../Configuration/Pipelines.md) |
| Reviewer count | One approval at least, from an account other than the author's | `policies.minimum_approver_count` | Policies on [Server Project](../Configuration/Server-Project.md) |
| Merge into the integration branch | A squash merge, so a change is one commit | The server's policy Limit merge types. `policies.allow_squash` has the kit check it | Review Policies on [Server Requirements](Server-Requirements.md) |
| Merge into a release branch | Merge (no fast forward), which the policy page names Basic merge | The server's policy Limit merge types | Branch Policies on [Server Requirements](Server-Requirements.md) |

## Work Items

| Convention | Form | Stated in | Steps |
| --- | --- | --- | --- |
| Change | A Feature. A Bug whose Parent field is blank is a change too | `work_tracking.change_types`, for a project whose changes are another type | Work Items on [Server Requirements](Server-Requirements.md) |
| Approved state | `Approved`, on the Feature and Bug types | `work_tracking.approved_state` | Approved State on [Server Requirements](Server-Requirements.md) |
| States that end an approval | The state a change started in, and each state the line names | `work_tracking.withdrawn_states` | Approved State on [Server Requirements](Server-Requirements.md) |
| Approver | A person's account, such as `SITE\pat.lee`, or the name the server shows | `work_tracking.approvers`, or `code.repositories.<repository>.approvers` for one repository | Approved State on [Server Requirements](Server-Requirements.md) |
| Defect | A Bug | `work_tracking.defect_types` | Work Tracking Section on [Settings File](Settings-File.md) |
| Type a change request becomes | A Feature | `intake.feature_type` | Change Request Export on [Change Requests](../User-Guide/cm-kit/Change-Requests.md) |
| Field added to a type | The reference name `Custom.`, then the field's name with its words run together, such as `Custom.FoundInRelease` | The project's process on the server | Work Items on [Server Requirements](Server-Requirements.md) |

## Iteration Paths

The kit reads an iteration's first and last days from the server. The metrics count an iteration once its days are set on the server.

| Convention | Form | Stated in | Steps |
| --- | --- | --- | --- |
| Program increment | `<project>\<increment>`, a child of the project's top iteration. `<increment>` is the increment's name, as a Feature's increment field gives it | The server's iterations. `work_tracking.increments` gives each increment's name its path, and `work_tracking.planned_increment_field` names the Feature's field | Increment Iterations on [Server Project](../Configuration/Server-Project.md) |
| Sprint | `<project>\<increment>\<sprint>`, a child of the increment's iteration. `<sprint>` is the sprint's name, such as `Sprint 1` | The server's iterations | Increment Iterations on [Server Project](../Configuration/Server-Project.md) |

A tag marks a release alone. A sprint or an increment is an iteration path, and the iteration paths on the server record it.

## Area Paths

| Convention | Form | Stated in | Steps |
| --- | --- | --- | --- |
| Team | An area path, as a work item's Area field shows it. A report for a team counts the work items at that path or under it | The server's areas. A report takes the path with `--area`, and the objectives sheet has it in its `Area path` column | Work Metrics on [Metrics](../User-Guide/cm-kit/Metrics.md) |
| Work of a repository | An area path of the same form. The planned changes the release audit names as not delivered, and a release's declared problems, are the work items at that path or under it | `code.repositories.<repository>.area` | Plan Of One Repository under Release Audit on [Releases](../User-Guide/cm-kit/Releases.md) |

## Pipelines

| Convention | Form | Stated in | Steps |
| --- | --- | --- | --- |
| Pull request pipeline's name | A name of its own for each repository, such as `<repository> pull request build` | `code.repositories.<repository>.build` | Pipeline Names under Policies on [Server Project](../Configuration/Server-Project.md) |
| Pull request pipeline's file | `cm-pipeline.yml`, at the top of the repository | The `--file` option of `cm pipeline create`, which takes this name where it is absent | Pipeline File on [Pipelines](../Configuration/Pipelines.md) |
| ATC pipeline's file | `azure-pipelines-atc-windows.yml`, at the top of the repository, in place of `cm-pipeline.yml` | The `--file` option of `cm pipeline create` | ATC Pipeline on [ATC](../Configuration/ATC.md) |
| Media build's file | `cm-media.yml`, at the top of the repository | The `--file` option of `cm pipeline create` | Media Build on [Pipelines](../Configuration/Pipelines.md) |
| Build's token | A secret variable named `cm-token` on the pipeline. A step reads it as `CM_TOKEN` | The pipeline's Variables on the server. `work_tracking.token_variable` names another variable for the kit to read | Build Token on [Pipelines](../Configuration/Pipelines.md) |
| Status on a pull request | `atc/quality-gates`, which ATC posts with the state `succeeded` or `failed` | ATC's configuration file, in its custom plugin entry named `ADO gate status` | [ATC Configuration](ATC-Configuration.md) |

The kit's gate, `cm pipeline gate`, acts through the build. It stops the build with exit 1, and the branch's Build Validation policy reads the build.

## Groups

`cm project setup` makes each group the settings file names. The server shows a group's name two ways, `Team Leads` on the group's page and `[<project>]\Team Leads` in a policy and a vote. The settings file takes either.

| Convention | Name where the line is absent | Stated in | Steps |
| --- | --- | --- | --- |
| Group that approves changes | `Product Owners` | `work_tracking.approver_group` | Groups on [Server Project](../Configuration/Server-Project.md) |
| Team lead group | `Team Leads` | `code.team_lead_group` | Groups on [Server Project](../Configuration/Server-Project.md) |
| Project lead group | `Project Leads` | `code.project_lead_group` | Groups on [Server Project](../Configuration/Server-Project.md) |
| Tag groups | `Build Engineers` and `Configuration Management` | `code.tag_groups` | Groups on [Server Project](../Configuration/Server-Project.md) |
| Group that reviews a folder or a file | Required for the policy | `policies.required_reviewers.group`, with the paths on `policies.required_reviewers.filename_patterns` | Policies on [Server Project](../Configuration/Server-Project.md) |
| Group that reviews pull requests into a branch | Required for the policy | `policies.required_reviewers.branches`, a list of the two kinds of item a release branch list has | Policies Section on [Settings File](Settings-File.md) |

A group the kit makes is a member of Contributors. [People Sync](../Maintenance/People-Sync.md) reads each group's members.

## Repository Files

The kit, the server, or ATC reads each of these files from a repository by its name.

| File | Place | Read by | Steps |
| --- | --- | --- | --- |
| `cm-pipeline.yml`, or `azure-pipelines-atc-windows.yml` | The top of the repository | The server, as the pull request pipeline | Pipeline File on [Pipelines](../Configuration/Pipelines.md) |
| `cm-repository.toml` | The top of the repository's integration branch | The kit, on the lead's computer and in a build, read from the server | Repository File on [Repositories](../Configuration/Repositories.md) |
| `settings.toml` | The top of a repository not yet moved to the settings repository, a copy of the workspace's file | The kit's steps in a build | Compliance Stage under Pipeline File on [Pipelines](../Configuration/Pipelines.md) |
| `cm-decisions.json` | The top of the repository, on the integration branch, and on a release branch or a protected branch by the promotion that brings it | The gate in a build, which reads the governance decisions from it | Decisions File on [Governance](../User-Guide/cm-kit/Governance.md) |
| `pull_request_template.md` | The folder `.azuredevops`, on the repository's default branch | The server, for a pull request into a feature branch | Pull Request Templates on [Pipelines](../Configuration/Pipelines.md) |
| `<integration-branch>.md` | The folder `.azuredevops/pull_request_template/branches` | The server, for a pull request into the integration branch | Pull Request Templates on [Pipelines](../Configuration/Pipelines.md) |
| `atc_config.yaml` | The top of the repository | ATC | ATC Configuration on [ATC](../Configuration/ATC.md) |
| A requirement file, with a name that ends in `.req.md` | The requirements folders `atc_config.yaml` names. A change request's file is `<number>.req.md`, where `<number>` is the change request's number | ATC. `cm intake list` looks for the file in the folder `atc.requirements` names | Requirement Files on [Change Requests](../User-Guide/cm-kit/Change-Requests.md) |
| A test case file, with a name that ends in `.tc.md` | The test cases folder `atc_config.yaml` names | ATC | ATC Folders on [ATC](../Configuration/ATC.md) |
| A test procedure file, with a name that ends in `.tpw.json` | The test procedures folder `atc_config.yaml` names | ATC | ATC Folders on [ATC](../Configuration/ATC.md) |
| A pair of trace comments in a code file | Inside the function the requirement traces to, or round it | ATC | [Trace Comments](Trace-Comments.md) |

The kit ties a commit to its change through the pull request that brought it, and leaves the commit's message unread.

## Workspace Folder

The kit writes under the workspace folder alone.

| Name | Contents | Stated in |
| --- | --- | --- |
| `settings.toml` | The settings file | The kit |
| `record.db` | The record store | The kit |
| `cm.lock` | The workspace lock. Each command locks it while it runs | The kit |
| `backups/<time>` | A copy of the store and the settings files, made before the kit changes the store's tables | The kit |
| `output` | The files the kit writes | `output.folder` |
| `output/reports` | A load's report, as `<loader>-<time>.json`, and a report's CSV file | The kit |
| `output/evidence` | The evidence files, such as the gate's and the policy check's | The kit |
| `output/records` | The record export | The kit |
| `output/manual` | The manual with your values | The kit |
| `output/cameo` | The model files for a modeling tool | The kit |

`<loader>` is the load's name, such as `tags`, and `<time>` is when the load ran or the copy was made. [Workspaces](../Installation/Workspaces.md) makes the folder.

## System Folders

The manual takes one folder layout as the default, with each folder under `C:\cm`. [Folder Layout](Folder-Layout.md) lists the folders. A folder kept elsewhere gets a line in the `manual` section of the settings file. See Folders on [Values](../Installation/Values.md).

| Convention | Form | Stated in | Steps |
| --- | --- | --- | --- |
| Clone of a repository | A folder under the projects folder, named for the repository, written with forward slashes | `code.repositories.<repository>.clone` | Settings File Tables on [Repositories](../Configuration/Repositories.md) |
| Evidence store | A root folder. ATC writes a run in a folder for its repository, then its project, then the pipeline's id, then the build's id | `atc.evidence_store`, which the compliance stage takes, or with a single settings file the `evidenceRoot` variable of ATC's pipeline | Evidence Store on [ATC](../Configuration/ATC.md) |
| Release's folder in the definitive media library | A folder named for the release's tag, under the product's folder | The CMDB module's settings file, which names the library | Folders under Release Kinds on [Concepts](../User-Guide/cm-kit/Concepts.md) |
