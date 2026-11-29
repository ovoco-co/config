# Server Requirements

The kit expects the project on Azure DevOps Server to be set up as the sections below give. The project administrator sets up the work items, the groups, and the branch policies once, before the team relies on the kit's results. See [Server Project](../Configuration/Server-Project.md). The pipeline engineer adds the build validation policy after making the kit's pipeline, and needs `Edit policies` on the repository for that. The token and the build agent are the pipeline engineer's. The Permissions section lists what each role's account needs. The kit checks the work item types, the groups, and the repository permissions with `cm project setup`, and the integration branch's policies with `cm pipeline policies`, and each adds what is missing with `--write`. Neither check reads a person's membership of a group, so a person left out of a group shows up later as a refused vote or a wrong status. `cm record load people` lists each group's members. See [People Sync](../Maintenance/People-Sync.md).

## Work Items

| Requirement | Used by | When it is missing |
| --- | --- | --- |
| The changes are Feature work items, and each Bug at the top of its tree of work items. A project whose changes are work items of another type, such as Change Request, names that type in the settings file's `change_types` line | The rule, the gate, and the audits | A pull request whose linked work item, and each parent above it, is of a type the line leaves out reads `unlinked` |
| The Feature and Bug work item types have the state that the `approved_state` line of the settings file names. Its default name is `Approved` | The rule, the gate, and the reports that show an approval | A commit linked to a change reads `unapproved` |
| The Feature type has a field for the change request's number, and a field for each export field the `intake.fields` section maps | `cm intake create` | The command stops before it makes a Feature, and its message names the line of the section |
| The project has the work item types that the `request_type` and `change_type` lines name, each with the field that `service_field` names, or for the change type the field that `change_field` names. The lead can give the request or the change a type the project has already, such as Issue. See Service Section on [Settings File](Settings-File.md). | `cm service requests` | The work item load fails, and the message names the field |
| The Feature type has the field the `design_document_field` line names, a text field for the design document's number or title | The work item load and `cm status design-documents` | Where the Feature type lacks the field, every Feature is listed. Where the collection lacks it, the work item load stops, and the server's message names `TF51535` |
| The work item type that `change_type` names has the approved state too. The kit reads a work item of that type as a service change where its service field is filled, so `cm service requests` lists other work of that type, such as a Bug, only once its service field is filled | `cm service requests`, which reads a service change's approval from it | The `Decided by` and `Decided at` columns of a service change are blank |

`cm project setup --write` adds a state, a field, a work item type, or the approval rule the settings file needs. By hand, you add them in the project's process, under the collection's settings. The reference name of a field you add there is `Custom.`, then the field's name run together, such as `Custom.FoundInRelease` for Found In Release. That process page exists for a collection whose projects use an inherited process. A collection on the On-premises XML process model is changed with the server's own tools for that model, and a field there has the reference name its definition gives it. A state you add to a work item type is open to the work items of that type that exist already.

## Approved State

The kit reads an approval from the move into the approved state. The approval stands while the change moves on to later states, and ends when the change is sent back to the state it started in or moved to a state the `withdrawn_states` line names. So the process needs the approved state on the Feature and Bug types. The kit reads who made the move and when, and reports that person in the `Approved by` column.

The product owner is the person who makes the move. Two things limit the move to that person. The settings file's `approvers` line has the kit count only the people it lists, and a rule of the project's process has the server refuse the move by an account outside a group.

The `approvers` line lists the people who may approve. With the line, the kit counts a move into the approved state as an approval only when a listed person made it. A settings file that leaves the line out has the kit count a move by any account.

The rule limits the move to the product owners' group. Its condition is that the current user is not a member of the group, and its action restricts the transition to the approved state. The server's interface for programs names that condition `whenCurrentUserIsNotMemberOfGroup`. [Server Project](../Configuration/Server-Project.md) sets the rule under Project Setup on Server Project. The server then refuses a move by a person outside the group, with the message `The field 'State' contains the value 'Approved' that is not in the list of supported values`.

The rule limits a service change too, where the `change_type` line names Feature or Bug. A change board member outside the group cannot move the change into the approved state. Where another person moves it for the board, `cm service requests` names that person in the `Decided by` column. Service Change on [Shared Services](../User-Guide/cm-kit/Shared-Services.md) says what the board does then.

## Branch Policies

Set these on the integration branch, and the row that names a release branch on each release branch, under Project settings, then Repositories, then the repository, then Policies.

### Policies The Kit Relies On

The kit reads a pull request's votes, its link to a work item, and its build. These policies make the server enforce what the kit's reports otherwise only flag.

| Policy | Setting | Reason |
| --- | --- | --- |
| Require a minimum number of reviewers | At least 1, with `Allow requestors to approve their own changes` left clear. The policies then need a vote from an account other than the author's, so a team needs two accounts to complete a pull request | The peer review report flags a pull request completed with the author's approval alone |
| Require a minimum number of reviewers, its options for a new push | `Prohibit the most recent pusher from approving their own changes` selected, and under `When new changes are pushed`, `Reset all approval votes` | An approval then covers the code that was completed, and the person who pushed last cannot approve their own push |
| Check for linked work items | On, and Required | The server then completes a pull request only once it links a work item. The kit follows that link to the change |
| Build Validation | The kit's pipeline, Required | The build's link step checks that the linked work item leads to a change. [Pipelines](../Configuration/Pipelines.md) gives the steps |
| Limit merge types, on each release branch the integration branch is merged into | Basic merge | The release audit reads the integration branch's commits on the release branch, and a squash would make them one commit |

`cm pipeline policies` checks the minimum number of reviewers with its options, the linked work items, and the build validation on the integration branch of each repository the settings file names, against the settings file's `policies` section. See Policy Check on [Server Project](../Configuration/Server-Project.md). Where the settings file states a branching scheme, it also checks each protected branch, the release branches among them, for the minimum number of reviewers and the linked work items. It does not check the merge type of a release branch. See Branching Scheme on [Repositories](../Configuration/Repositories.md). The server's Policies page and the check name the policies in other words.

| On the Policies page | In the check |
| --- | --- |
| Require a minimum number of reviewers | `Minimum number of reviewers` |
| Check for linked work items | `Work item linking` |
| Build Validation | `Build` |
| Limit merge types | `Require a merge strategy` |
| Automatically included reviewers | `Required reviewers` |

The setting that keeps the person who pushed last from approving stops a late approval only on pull requests completed after it is set. `cm pipeline audit` names an approval given before the last push on each completed pull request, those completed before the setting too.

### Review Policies

Set these for your own reviews. The kit ties the commits a completed pull request adds to the integration branch to that pull request whatever the merge type, and reads the votes of any reviewer group. `cm pipeline policies` checks a merge type or a required reviewer group where the settings file's `policies` section states it.

| Policy | Setting | Reason |
| --- | --- | --- |
| Automatically included reviewers | The team lead group and the project lead group, each Required, with `Allow requestors to approve their own changes` left clear. The server writes a group as `[<project>]\Team Leads`. The settings file's `team_lead_group` and `project_lead_group` lines name each group by the part after that prefix, `Team Leads` and `Project Leads` unless the lines name others, and the unit test audit counts a vote for a group only under the name those lines give | Their approval is the unit test audit |
| Automatically included reviewers, for the database folders | The DBA group, Required, with each database's folder as a path filter, such as `/<scripts-folder>/*`, and `Allow requestors to approve their own changes` left clear, so the group's approval comes from a DBA other than the author. The folder need not exist yet. The first script's pull request makes it, and the filter covers it from then. The group's name goes on the `group` line of a `policies.required_reviewers` section of the settings file, with the folders on its `filename_patterns` line, so that `cm pipeline policies` reads the policy | A DBA reviews a change to a database's scripts before it reaches the integration branch, and the database design audit reads those scripts |
| Automatically included reviewers, for the decisions file | The chief engineer's group, Required, with `/cm-decisions.json` as its path filter and `Allow requestors to approve their own changes` left clear. The settings file states it, and `cm pipeline policies` checks it | So each pull request that changes the decisions file a build reads completes only with that group's vote |
| Limit merge types | Squash merge | The developer who created a pull request completes it with a squash commit, so each change reaches the integration branch as one commit, which the kit ties to its pull request |

With a policy on the branch, the server refuses a push made straight to it. A commit that reaches the branch another way reads `unauthorized`.

## Permissions

A person's account needs these permissions on the server for their part in the work. A personal access token acts within the permissions of the account that made it, so a kit command needs its token's scopes and its account's permissions both. Give a permission to a group of the project, such as Contributors, and add the person to the group.

| Role | Action | Permission on the server | Set under |
| --- | --- | --- | --- |
| Project administrator | Add a group, a member, a branch policy, or a permission, with `cm project setup --write`, `cm pipeline policies --write`, or by hand | Membership of the project's Project Administrators group | Project settings, then Permissions |
| Configuration management lead, analyst | Read the work items, for the work item load | `View work items in this node` | Project settings, then Project configuration, then Areas, then Security on the area |
| Configuration management lead, analyst | Read the commits, pull requests, tags, and files, for the code loads | `Read` on the repository | Project settings, then Repositories, then the repository, then Security |
| Requirements developer | Create a Feature and its branch, for `cm intake create` | `Edit work items in this node`, and `Contribute` and `Create branch` on the repository | The same two places |
| Product owner | Approve a change, by moving its Feature or Bug into the approved state | `View work items in this node` and `Edit work items in this node`, through the product owners' group, and membership of that group where the process rule the Approved State section describes limits the move to it | The area's Security |
| Change board | Approve a service change, by moving its work item into the approved state | `Edit work items in this node`, and membership of the group the process rule names where the change type is Feature or Bug | The area's Security. The group under Project settings, then Permissions |
| Developer | Push a branch and open a pull request | `Contribute`, `Create branch`, and `Contribute to pull requests` on the repository | The repository's Security |
| Developer | Create a Feature for a database change | `Edit work items in this node` | The area's Security |
| Reviewer | Vote on a pull request | `Read` and `Contribute to pull requests` on the repository | The repository's Security |
| Team lead | Approve a pull request with a vote the unit test audit counts for the team lead group | Membership of the group the settings file's `team_lead_group` line names, `Team Leads` unless it names another, with `Read` and `Contribute to pull requests` on the repository | The group under Project settings, then Permissions. The repository's Security |
| Project lead | Approve a pull request with a vote the unit test audit counts for the project lead group | Membership of the group the `project_lead_group` line names, `Project Leads` unless it names another, with `Read` and `Contribute to pull requests` on the repository | The same two places |
| Team lead | Merge the integration branch into a release branch, with a pull request completed as a Basic merge | `Contribute` on the release branch | The repository's Security, with the branch selected |
| Developer | Complete their own approved pull request into the integration branch | `Contribute to pull requests`, and `Contribute` on the integration branch | The repository's Security, with the branch selected |
| Build engineer | Tag a release, and read and queue the integration branch's builds | `Read` and `Create tag` on the repository, through the build engineers' group, and `View builds` and `Queue builds` on the pipeline | The repository's Security, and the pipeline's Manage security |
| Pipeline engineer | Create the kit's pipeline and set its variable | `Edit build pipeline` and `Queue builds` | Pipelines, then the menu beside New pipeline, then Manage security |
| Pipeline engineer | Add the build validation policy to the integration branch | `Edit policies` on the repository | The repository's Security |
| Pipeline engineer | Grant the kit's pipeline the agent pool, with `cm pipeline create --write` | The Administrator role on the project's agent pool | Project settings, then Agent pools, then the pool, then Security |
| Project administrator | Change the project's process, with `cm project setup --write` or by hand | Membership of Project Collection Administrators | Collection settings, then Security |
| Pipeline engineer | Add a build agent to a pool | The Administrator role on the pool | Collection settings, then Agent pools, then the pool, then Security |
| Pipeline engineer | Push the pipeline definition, the pull request templates, and `atc_config.yaml`, and open their pull requests | `Contribute`, `Create branch`, and `Contribute to pull requests` on the repository | The repository's Security |
| DBA group | Push a database script's branch, open its pull request, and approve another member's | Membership of the DBA group, with `Read`, `Contribute`, `Create branch`, and `Contribute to pull requests` on the repository | The group under Project settings, then Permissions. The repository's Security |
| DBA group | Give the configuration management lead's login the right to read a database's design | The right to create a user in the database and to grant `VIEW DEFINITION` in it, such as the database's owner | SQL Server, in each database |
| The account whose token the pipeline uses | Write the link on the work item, for `cm pipeline link` | `Edit work items in this node`, and `Read` on the repository | The area's Security, and the repository's Security |

The link step needs its account to edit work items, and that permission also lets the account change a work item's state. Keep that account off the `approvers` line of the settings file, which the Approved State section describes, so that a move into the approved state by it does not count as an approval. The line cannot keep that account out where the product owner's own account also owns the pipeline's token. Such a team leaves the `approvers` line out, and the kit counts a move by any account.

The permission names are the server's own, as a collection on Azure DevOps Server 2022 lists them. On that server, `Edit build pipeline` governs creating a pipeline. Which permission each action needs is still to be proved with an account that lacks it.

## Tags

Give `Create tag` on the repository to the groups the settings file's `tag_groups` line names alone, the build engineers' group and the configuration management group unless it names others. `cm project setup --write` makes the groups and gives them `Read` and `Create tag`, and reads Contributors, Build Administrators, Project Administrators, and the build service as `different` where they have `Create tag`. See [Server Project](../Configuration/Server-Project.md). The server refuses the push of a tag from an account that lacks `Create tag`. See Release Tag on [Releases](../User-Guide/cm-kit/Releases.md). Leave `Force push (rewrite history, delete branches and tags)` unset for every group and person, so a tag stays on the commit it was made on. `cm project setup` reads a holder of it as `different`, apart from the collection's own Project Collection Administrators and Project Collection Service Accounts.

## Bypass

A person with the permission `Bypass policies when completing pull requests` can complete a pull request that fails a policy, and a person with `Bypass policies when pushing` can push straight to the branch. Give them to as few people as you can. A pull request completed by bypass, whose linked change is unapproved or missing, reads `bypassed`, and a direct push reads `unauthorized`. The gate stops on both.

## Token

A command that reaches the server sends a personal access token. [Commands](Commands.md) lists the scopes each command needs. A token belongs to one account and expires on the day its owner chose. For the pipeline, use the token of an account the team keeps, not a person's own, and note the day it expires, since each build fails with `refused the credential (401)` from that day on.

## Build Agent

| Requirement | Used by |
| --- | --- |
| Python 3.12 or later, on the path of the account the agent runs as | The pipeline's install step |
| The kit's wheel and the wheels of the packages it needs, in a folder that account can read | The same step |
| A route to the collection's address from the agent | The link step and the gate |
