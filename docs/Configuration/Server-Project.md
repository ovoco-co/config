# Server Project

Set up the project on Azure DevOps Server, so the kit can read the team's work from it. The project administrator does this with the configuration management lead, once for each network's project. Do it after [Tokens](../Installation/Tokens.md) and before [Pipelines](Pipelines.md).

Two commands do most of the work, from what your settings file says. Each shows what the server has first, and adds only when you give `--write`. You add the people, and take away a few rights, on the server's own pages.

Do the sections in this order.

1. Project Setup makes what the kit reads on the project, such as the approved state and the groups.
2. Permissions takes away the rights the kit leaves with their holders.
3. Policies makes the branch policies.
4. Build Authorization checks what a build's own token can reach.
5. Increment Iterations gives each program increment its days. Do it where the team plans by increments.
6. Wiki shows the manual on the server. Do it where the team reads the manual there.
7. Policy Check keeps the policies' reading as evidence.

After this page, `cm project setup` shows each row `present`. `cm pipeline policies` shows each policy `present` but the build's, which waits for Pipelines. Do the page again when the settings file names another state, field, group, repository, or policy.

[Server Requirements](../Reference/Server-Requirements.md) lists what the kit expects of the project and why. [Glossary](../Reference/Glossary.md) gives the server's words this page uses, such as process and branch policy.

## Before You Begin

- Membership of the project's Project Administrators group, which makes groups and changes members, policies, and permissions. To see your groups, open the collection's home page, select Collection Settings, then Security, and each group's Members tab.
- Membership of Project Collection Administrators, where the project needs a process of its own. See Own Process.
- A token of your own account with the scopes Work Items (Read and write), Project and Team (Read), Code (Read and write), Build (Read), Identity (Read and manage), and Security (Manage), set in the terminal. See [Tokens](../Installation/Tokens.md). A token made for the loads lacks some of them. Keep this one in the terminal, and revoke it when the page is done.
- A terminal in cm-kit's workspace folder, whose settings file has the `work_tracking` section and the `code` section. See [Workspaces](../Installation/Workspaces.md).

## Project Setup

`cm project setup` reads your settings file, and adds to the project what the file names. Choose the lines first. Then run the command. It shows what the project lacks first, and adds only when you tell it to.

### Settings Choices

Each thing the command makes comes from a line of `settings.toml`. Set the lines you want before you run the command. Where you leave a line out, the kit uses the default given here. [Full Settings File](../Reference/Full-Settings-File.md) shows each line in its section.

#### Approved State

The approved state means the product owner approved a change. The line is `approved_state` in the `work_tracking` section, and the default is `Approved`. The command adds the state to each work item type that can be a change. Those types are the ones on the `change_types` line, which is `Feature` by default, and the Bug.

#### Withdrawn States

A withdrawn state ends an approval when a change is moved to it. The line is `withdrawn_states` in the `work_tracking` section, and the default is `["Removed"]`. The command adds each state to the same types.

#### Approval Rule

The rule lets the members of one group alone move a change into the approved state. The line is `approver_group` in the `work_tracking` section, and the default is `Product Owners`. The server then refuses the move by a person outside the group.

#### Groups

The command makes each group the project lacks, and puts each one in the project's Contributors group. The server refuses the vote of a person outside Contributors. Where the team has a group by another name, put that name on the group's line.

- The product owners approve changes. The line is `approver_group` in the `work_tracking` section, and the default is `Product Owners`.
- The team leads approve pull requests, and the kit reads each approval. The line is `team_lead_group` in the `code` section, and the default is `Team Leads`.
- The project leads approve pull requests too. The line is `project_lead_group` in the `code` section, and the default is `Project Leads`.
- The tag groups tag releases. The line is `tag_groups` in the `code` section, a list, and the default is `["Build Engineers", "Configuration Management"]`.
- A reviewer group approves each change to some files, as the DBA group does for the database scripts. The line is `group` in a `policies.required_reviewers` section, and it has no default. Such a group needs two members at least, so one can approve the other's change.
- The decision group approves each change to the decisions file. It is the chief engineer and each person the team names to decide with the chief engineer. Its line is a `group` line too, in a `policies.required_reviewers` section of its own.

The server shows a group's name two ways, `Team Leads` on the group's page and `[<project>]\Team Leads` in a policy and a vote. The settings file takes either.

#### Fields

The command makes each field these lines name, on the work item type that uses it.

- The fields a change request's values go into are on the Feature. Their lines are under `intake.fields`, each with the Feature's field on its right.
- The design document field names a Feature's design document. The line is `design_document_field` in the `work_tracking` section.
- The requirement field names a work item's requirements, as ATC spells them. The line is `requirement_field` in the `atc` section.
- The service field names the service of a service request. The lines are `service_field` and `change_field` in the `service` section.

Add the `intake`, the `atc`, or the `service` section to the settings file before you run the command. The command makes no field for a section the file lacks.

The command makes a field whose reference name starts with `Custom.`, such as `Custom.ChangeRequestNumber`. It makes it as a text field, on the work item's page, in a group named Configuration management. A field with another reference name has to be on the server already, and its row reads `absent` until it is.

#### Repository Rights

The command gives each tag group `Read` and `Create tag` on each repository the settings file names. A group in Contributors has `Read` through Contributors, so the command gives it `Create tag` alone. The command also gives the project's build service `Read` and `Contribute to pull requests`, so a build can link a pull request and post the gate's status on it.

#### Repository's Own Settings

The groups, the states, and the approval rule belong to the project. The repositories in the project share them. If your repositories are in two projects, the command makes the same groups in both.

You can set these for one repository. Put the line in that repository's table in the settings file.

- The people who may approve its changes. Add an `approvers` line with their names. The kit then counts an approval for that repository only from a person on the line. A change that another person approved reads `unapproved` there. If you leave the line out, the kit uses the `approvers` line of the `work_tracking` section.
- Its pipeline. Add a `build` line. See Pipeline Names.

```toml
[code.repositories."<repository>"]
integration_branch = "<integration-branch>"
approvers = ['SITE\pat.lee', "L. Park"]
```

You set these once, for the repositories together.

- The approver group. The server has one approval rule for the project, so the `approver_group` line is in the `work_tracking` section.
- The lead groups and the tag groups. Their lines are in the `code` section. The command gives the tag groups their rights on each repository in the file.
- The reviewers of a pull request. The `policies` section applies to each repository in the file. To have a group review some files alone, name the files' paths. See File Reviewers.

### Setup Run

1. Set the token for this work in the terminal. See Before You Begin.

2. Show what the project lacks. This run only reads the server.

   PowerShell:

   ```powershell
   cm project setup
   ```

   Git Bash:

   ```bash
   cm project setup
   ```

   The first line names the process and the projects on it, such as `Process Agile Enhanced, on the projects <project>, Other`. A table follows for the work item types, with their states, fields, and rule. Then comes one for the groups, and one for the repository permissions. A row reads `present`, `absent`, or `different`, and its Detail column says what differs.

3. Read the first line before you go on to step 4. A state or a field you add reaches each project that line names. Where it names a project that is to stay as it is, do Own Process first.

4. Add what is missing.

   PowerShell:

   ```powershell
   cm project setup --write
   ```

   Git Bash:

   ```bash
   cm project setup --write
   ```

   Each row that read `absent` reads `added`. A row that reads `different` stays as it is, and the command exits 1 while one is left.

5. Add the people to the groups. See Members.

6. Take away the rights the kit left with their holders. See Permissions.

7. Run the command of step 2 again. Each row reads `present`, and the command exits 0.

Do the steps again when the settings file names another state, field, group, or repository.

### One Project (only when the settings file names repositories of more than one project)

The command runs once for each project the repositories are in. Each project's part opens with a line `Project <project>`, and the command exits with the highest code of the parts. Give `--project` before the module to read one project alone.

PowerShell:

```powershell
cm --project <project> project setup
```

Git Bash:

```bash
cm --project <project> project setup
```

The first line names that project's process, and the rows are that project's alone. Add `--write` at the end to add to that project alone.

### Own Process (only when the first line names another project or a system process)

The command adds a state and a field to the process, and a process can serve more than one project. Each project on the process gets them. The process also has one approval rule, which names one project's group. For each other project on it, the rule's row reads `different` and stays so.

A process the server ships, such as Agile, takes no change. The command then shows `uses the system process <process>, which takes no change`.

In both cases, give the project an inherited process of its own. You need membership of Project Collection Administrators.

1. On the collection's home page, select Collection Settings at the bottom left, then Process.

2. Select the three dots beside the system process your project was made from, such as Agile, then Create inherited process.

3. Type a name, such as `<project> process`, and select Create process.

4. Select the process your project is on, and open its Projects tab.

5. Select the three dots beside your project, then Change process.

6. Choose the inherited process you made, and select Save.

7. Run the command of step 2 of Setup Run again. The first line names the process you made, and your project alone.

Where the menu of step 2 has no Create inherited process, the collection keeps its processes as XML files. The command cannot change such a process. Ask the collection's administrator how the project's work item types are changed there.

### Members

The kit makes the groups, and you add their members. Add each person the lead names to each group the kit made. Added Member under Server Groups on [People Sync](../Maintenance/People-Sync.md) gives each click. Add the members the lead names afterward the same way.

A person's own vote on their pull request does not count, so a group that approves pull requests needs a member besides the author. A person in a group the kit made is a member of Contributors through it. Add each other person who works in the repositories, such as a developer or a reviewer, to Contributors itself, by the same steps. A person outside the project's groups cannot open a Feature or vote on a pull request.

## Permissions

Take away the rights the kit reports and leaves with their holders. A release tag comes from the tag groups alone, and the kit takes no right from a holder. The project administrator does this once, after Setup Run.

### Tag Rights

The server gives `Create tag` to the project's Contributors, Build Administrators, Project Administrators, and build service when it makes the project. It gives `Force push` to the person who made a repository. Each such holder has a Repository permissions row that reads `different`.

1. Show the rows.

   PowerShell:

   ```powershell
   cm project setup
   ```

   Git Bash:

   ```bash
   cm project setup
   ```

   Each row that reads `different` names a holder with `Create tag` or `Force push`.

   ```text
   Repository    Holder                 Permission  Result     Detail
   <repository>  Contributors           Create tag  different  set it to Not set on All Repositories, where the project's level gives it
   <repository>  <name>                 Force push  different  set it to Not set on the repository, which gives it
   ```

2. Read the row's Detail column. It names the page the right is set on, All Repositories or the repository.

3. Open that page. Open Project settings at the bottom left, then Repositories. The page that opens has the heading All Repositories. For All Repositories, select its Security tab. For the repository, select the repository in the list, then its Security tab.

4. Select the holder the row names, in the list on the left. Leave the bin icon beside the holder's name alone. It takes away each permission the holder has on that page, `Read` among them.

5. Choose Not set in the list beside the permission, on the right. The page names the second permission `Force push (rewrite history, delete branches and tags)`. The page saves the choice at once, and shows a green check mark beside the list. Choose Not set and not Deny. A build engineer is in Contributors too, and a Deny for Contributors stops the build engineer.

   ![The All Repositories Security page, with Contributors selected on the left and Create tag at Not set on the right](../../src/setup/examples/screenshots/all-repositories-security-create-tag-not-set.png)

6. Do steps 2 to 5 for each row that reads `different`.

7. Show the rows again, with the command of step 1. The `Create tag` row of each tag group reads `absent`. The group had the right through Contributors until you took it from Contributors.

8. Give the right to the tag groups themselves.

   PowerShell:

   ```powershell
   cm project setup --write
   ```

   Git Bash:

   ```bash
   cm project setup --write
   ```

   The `Create tag` row of each tag group reads `added`.

9. Show the rows once more, with the command of step 1. Each row reads `present`, and the command exits 0.

A right set to Not set on the repository's own page stays in force where All Repositories gives it. So set it on the page the Detail column names.

Where you selected the bin icon by mistake, run `cm project setup --write`. It gives back the permissions the kit checks.

### Bypass Rights

`Bypass policies when completing pull requests` and `Bypass policies when pushing` skip the branch policies. Give them to as few people as you can. The command lists each holder of either right in a row that reads `held`, with the page the right is set on.

```text
Repository    Holder                            Permission                    Result  Detail
<repository>  [<project>]\Build Administrators  Bypass policies when pushing  held    set it to Not set on the repository, which gives it
```

1. Read each row that reads `held`, and decide with the lead which holders keep the right.

2. Take the right from each other holder, by steps 2 to 5 of Tag Rights.

A `held` row does not fail the check, since a team can want a person with the right. A Project Collection Administrator keeps these rights whatever the project's pages say. [Server Requirements](../Reference/Server-Requirements.md) lists the permissions by role under Permissions, for a role this page does not name.

## Policies

`cm pipeline policies` compares the branch policies on the server with the `policies` section of your settings file. With `--write` it adds each policy a branch lacks. State the policies first, then run the command. The same policies apply on the integration branch of each repository the settings file names.

### Policy Choices

Add the `policies` section at the end of `settings.toml`. The section with no line under it asks for the policies the kit relies on. [Settings File](../Reference/Settings-File.md) gives each line under Policies Section.

```toml
[policies]
```

#### Reviewer Count

The section asks for one approval, from a reviewer other than the author. It asks for the votes to be cleared on each push, and for a work item linked to each pull request. The lines are `minimum_approver_count`, `creator_vote_counts`, `reset_on_source_push`, and `block_last_pusher_vote`. Leave a line out where the policy is to have its default.

#### Pipeline Names

Name the pull request pipeline each repository is to have, on its `build` line. With a single settings file, the line is in the repository's table under `code.repositories`. With the split layout, the repository's team writes it under `repository` in its `cm-repository.toml`. `<pipeline>` is the pipeline's name, such as `<repository> pull request build`.

```toml
[code.repositories."<repository>"]
integration_branch = "<integration-branch>"
build = "<pipeline>"
```

Give each repository a pipeline of its own, with a name of its own. The pipeline need not exist yet. [Pipelines](Pipelines.md) makes it under this name.

#### Lead Groups

Add a `policies.required_reviewers` section for the team lead group and one for the project lead group, each with its `group` line alone. The server then records which group a lead's vote counts for, and `cm pipeline audit` reads each lead's approval from that. Without the two sections, the audit shows `team lead approval missing` and `project lead approval missing` on a pull request both leads approved.

```toml
[[policies.required_reviewers]]
group = "Team Leads"

[[policies.required_reviewers]]
group = "Project Leads"
```

#### File Reviewers

A `policies.required_reviewers` section with a `filename_patterns` line asks for a group's review of the files it names. On Bravo, where the database scripts and the decisions file are, add one for each. The DBA group reviews the scripts' folder. The decision group approves each change to the decisions file the builds read.

```toml
[[policies.required_reviewers]]
group = "DBA"
filename_patterns = ["/<scripts-folder>/*"]

[[policies.required_reviewers]]
group = "<decision-group>"
filename_patterns = ["/cm-decisions.json"]
```

On Bravo, add one for each pipeline file too. The gate runs from the pull request pipeline's file, so a change to that file can take the gate out of the build. With the section, the configuration management group sees such a change before it completes. `<pipeline-file>` is the name of a pipeline file at the top of the repository.

```toml
[[policies.required_reviewers]]
group = "Configuration Management"
filename_patterns = ["/<pipeline-file>"]
```

#### Merge Types

Add the merge lines where the team requires a merge type. This example allows a squash merge alone. The check passes over a merge type whose line you leave out.

```toml
allow_squash = true
allow_no_fast_forward = false
allow_rebase = false
allow_rebase_merge = false
```

### Policy Run

1. Set a token with the scopes Code (Read and write), Build (Read), and Identity (Read) in the terminal. See Scopes on [Tokens](../Installation/Tokens.md).

2. Show what each branch has. This run only reads the server.

   PowerShell:

   ```powershell
   cm pipeline policies
   ```

   Git Bash:

   ```bash
   cm pipeline policies
   ```

   The first line reads `As of`, then the time the kit read the server. A row follows for each policy the section asks for, on each repository's integration branch. The minimum number of reviewers, the work item linking, and the build always have a row. A `Gate step` row follows for each repository. A policy the branch has and the section leaves out reads `not stated`. The last line gives the evidence file, `output/evidence/policies-` and the time.

   ```text
   Repository    Policy                           Result  Detail
   <repository>  Minimum number of reviewers      absent
   <repository>  Work item linking                absent
   <repository>  Build <pipeline>                 absent
   <repository>  Required reviewers Team Leads    absent
   <repository>  Gate step                        absent  no pipeline <pipeline>
   ```

3. Add what is missing.

   PowerShell:

   ```powershell
   cm pipeline policies --write
   ```

   Git Bash:

   ```bash
   cm pipeline policies --write
   ```

   Each row that read `absent` reads `added`. The `Build` row and the `Gate step` row stay `absent`, and the command exits 1, since the pull request pipeline does not exist yet. [Pipelines](Pipelines.md) makes the pipeline, and has you run the command again.

4. Settle each row that reads `different`. See Different Policy. The command leaves such a policy as the server has it.

5. Show the policies again, with the command of step 2. Each row but `Build` and `Gate step` reads `present`.

### Protected Branches (only when the settings file has a branching scheme)

The table also has rows for each protected branch of the scheme. Each such row ends in `on` and the branch, as in `Minimum number of reviewers on main`. The rows are the minimum number of reviewers and the work item linking, since a branch with either policy takes a push from a pull request alone. With `--write`, the kit adds a protected branch's rows on that branch, or on each branch whose name starts as its item does. A row for a name that ends in `*` reads `present` under one policy of the server that matches by the start of the name. See Branching Scheme on [Repositories](Repositories.md).

### Different Policy (only when a row reads `different`)

The row's Detail column names the value that differs. Change the policy on the server, by these steps. Or change the settings file's line, where the server's value is the one the team wants.

1. Open Project settings, then Repositories, and select the repository.

2. Select Policies, then the branch under Branch Policies.

3. Change the box of the policy the row names. The page saves each value as you leave its box.

4. For a required reviewer, select its row under Automatically included reviewers. The row shows the policy's message in place of the group's name, such as `A team lead approves each pull request`. Change the box in the panel that opens, such as Allow requestors to approve their own changes, and select Save in the panel.

5. Show the policies again, with the command of step 2 of Policy Run. The row you changed reads `present`.

## Build Authorization

A build signs in to the server with a token of its own. Two settings of the project decide what that token can reach. A project made on Azure DevOps Server 2020 or after has both on. A project made before may have them off.

1. Open Project settings at the bottom left, then Settings under Pipelines.

2. Check that Limit job authorization scope to current project for non-release pipelines is on. A build then signs in as the project's own build service, `<project> Build Service (<collection>)`, and reaches this project alone.

3. Check that Protect access to repositories in YAML pipelines is on. A build then reads only the repositories its pipeline file names.

A setting that the collection's own Settings page has on shows here as on, and cannot be changed on the project's page.

With the first setting on, a build of a repository in one project cannot read a repository of another. So a project whose builds read the settings repository of another project gives its build service the right to read it. See Repository In Another Project on [Workspaces](../Installation/Workspaces.md). `cm project setup` gives the project's build service `Read` and `Contribute to pull requests` on each repository the settings file names.

## Increment Iterations

Make an iteration for each program increment, with an iteration for each of its sprints under it, and give each its first and last days. The kit reads the days from the server, and the metrics count an iteration once it has its days. See Increment Reports on [Metrics](../User-Guide/cm-kit/Metrics.md). The project administrator does this before the increment's planning, with the days the release train gives.

### Layout

The increment's iteration is a child of the project's top iteration, and each sprint is a child of the increment's. This example is an increment of six sprints of two weeks each.

- The increment's path is `<project>\<increment>`. Its first day is the first day of the first sprint, and its last day is the last day of the last sprint.
- A sprint's path is `<project>\<increment>\<sprint>`, with the sprint's own first and last days.

`<increment>` is the increment's name, as a Feature's increment field names it. `<sprint>` is a sprint's name, such as `Sprint 1`. Name the increment's iteration as the increment, so the path and the Feature's field read the same.

### Increment

Make the increment's iteration with the server's own interface for programs. The commands read your token from the token variable. See Before You Begin. `<from>` is the increment's first day and `<to>` its last, each as year-month-day.

PowerShell:

```powershell
$pair = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":$env:<token-variable>"))
$auth = @{ Authorization = "Basic $pair" }
$body = '{"name": "<increment>", "attributes": {"startDate": "<from>T00:00:00Z", "finishDate": "<to>T00:00:00Z"}}'
(Invoke-RestMethod -Method Post -Headers $auth -ContentType "application/json" -Body $body "<collection>/<project>/_apis/wit/classificationnodes/iterations?api-version=7.0").path
```

Git Bash:

```bash
curl -s -u ":$<token-variable>" -H "Content-Type: application/json" -d '{"name": "<increment>", "attributes": {"startDate": "<from>T00:00:00Z", "finishDate": "<to>T00:00:00Z"}}' "<collection>/<project>/_apis/wit/classificationnodes/iterations?api-version=7.0"
```

PowerShell shows the iteration's path, `\<project>\Iteration\<increment>`. Bash shows the iteration as one line of JSON, with the same path after `"path"`. The level `Iteration` after the project's name is the server's own, and a work item's Iteration field leaves it out.

### Sprints

Make each sprint under the increment's iteration. Run the commands once for each sprint, with the sprint's name and its own first and last days in place of `<from>` and `<to>`. In PowerShell, use the window of the increment's commands, which has `$auth`. In Bash, the first line keeps the increment's name, and the address writes each space of it as `%20`.

PowerShell:

```powershell
$body = '{"name": "<sprint>", "attributes": {"startDate": "<from>T00:00:00Z", "finishDate": "<to>T00:00:00Z"}}'
(Invoke-RestMethod -Method Post -Headers $auth -ContentType "application/json" -Body $body "<collection>/<project>/_apis/wit/classificationnodes/iterations/<increment>?api-version=7.0").path
```

Git Bash:

```bash
increment='<increment>'
curl -s -u ":$<token-variable>" -H "Content-Type: application/json" -d '{"name": "<sprint>", "attributes": {"startDate": "<from>T00:00:00Z", "finishDate": "<to>T00:00:00Z"}}' "<collection>/<project>/_apis/wit/classificationnodes/iterations/${increment// /%20}?api-version=7.0"
```

PowerShell shows the sprint's path, `\<project>\Iteration\<increment>\<sprint>`, and Bash shows the sprint as one line of JSON.

### Days On The Server

Read the increment's sprints with their days.

PowerShell:

```powershell
(Invoke-RestMethod -Headers $auth '<collection>/<project>/_apis/wit/classificationnodes/iterations/<increment>?$depth=1&api-version=7.0').children | Select-Object name, @{n='start';e={$_.attributes.startDate}}, @{n='finish';e={$_.attributes.finishDate}}
```

Git Bash:

```bash
curl -s -u ":$<token-variable>" "<collection>/<project>/_apis/wit/classificationnodes/iterations/${increment// /%20}?\$depth=1&api-version=7.0"
```

PowerShell shows a row for each sprint with its first and last days. Bash shows the increment's iteration and its sprints as one line of JSON.

```text
name     start                finish
----     -----                ------
Sprint 1 2027-02-01T00:00:00Z 2027-02-12T00:00:00Z
Sprint 2 2027-02-15T00:00:00Z 2027-02-26T00:00:00Z
```

The project's settings show the same iterations, under Boards, then Project configuration, then Iterations.

### Increment In The Kit

The Feature type needs the field that names a Feature's increment, such as Planned Program Increment, `Custom.PlannedProgramIncrement`. `cm project setup` adds the fields the `intake.fields` section names, such as CR Type, and not this one. Where `cm record fields Feature` lacks it, add it to the Feature type of the project's process, under Collection Settings, then Process. See Increment Reports on [Metrics](../User-Guide/cm-kit/Metrics.md).

Tell the configuration management lead the increment's name and its iteration path. The lead adds the increment's line to the settings file's `work_tracking.increments` section. See Increment In The Settings File on [Metrics](../User-Guide/cm-kit/Metrics.md).

Then load the work items, which reads the iterations with their days.

PowerShell:

```powershell
cm record load work-items
```

Git Bash:

```bash
cm record load work-items
```

The report's `New:` line counts the iterations the load added, the increment's and each sprint's.

```text
Read: Feature 38, User Story 44, Bug 9, iteration 36, work_item_field 2
New: work_item 6, work_item_state 2, iteration 7, work_item_field 0
```

## Wiki

Show cm-kit's manual as a wiki in the project, so the team reads it where it works. You need the permission to create a wiki in the project, which a member of Project Administrators has.

1. Put the manual in a repository of the project, since the server reads the pages from one. On Alpha, push the clone of cm-kit to a repository of the project. On Bravo, commit the `docs` folder that came in the first transfer to a repository of the project.

2. On the server, open the project, then Overview, then Wiki, and select Publish code as wiki. In a project that has a wiki already, the choice is in the menu that opens from the wiki's name.

3. Fill in the form.

   - For Repository, choose the repository with the manual.
   - For Branch, choose the branch the team reads the manual from.
   - For Folder, type `/docs`.
   - For Wiki name, type a name for the wiki, such as `Kit Manual`.

4. Select Publish. The server opens the wiki on the page named Manual.

The wiki follows the `docs` folder on that branch, and changes each time the folder changes there. A file named `.order` in each folder lists that folder's pages in the order the wiki shows them, one filename to a line, with `.md` left off. A page missing from the file comes after the listed ones, so add a line to the file when you add a page.

## Notice To The Lead (only when another person is the lead)

Where another person is the configuration management lead, tell them the project is set up, with the names of the groups the kit made.

## Policy Check

Check that the server enforces the branch policies the settings file states, and keep the result as evidence. The configuration management lead does this after Policy Run, and again before an audit. The check reads the policies and leaves them as they are.

The check needs the settings file's `policies` section and each repository's `build` line. See Policy Choices. It needs a token with the scopes Code (Read), Build (Read), and Identity (Read), since it reads the policies, the pipeline's name, and the reviewer groups' names.

PowerShell:

```powershell
cm pipeline policies
```

Git Bash:

```bash
cm pipeline policies
```

Each stated policy and each gate step reads `present`, and the command exits 0. A row that reads `absent`, `different`, or `continues on error` makes it exit 1. [Reports](../Reference/Reports.md) explains the columns under Policy Check.

The folder `output/evidence` has a file named `policies-`, then the time. It names the workspace, the network, and the project, and has the rows, the time the server was read, and the exit code. Keep it with the audit it was run for.

### Gate Step

The `Gate step` row reads the pipeline file of the pipeline the repository's Build policy names, on the integration branch. Where the settings file has a branching scheme, a row `Gate step on`, then a branch, reads the same file on each release branch and protected branch the server has. The row reads `present` where a step runs `cm pipeline gate`. So a change to the pipeline file that removes the gate shows here, and so does one that lets the build go on when the gate fails. The kit keeps the reading, and `cm release status` gives it as its `Gate` row.

### Results

#### Absent

The branch's policies lack one of the type, by the name [Server Requirements](../Reference/Server-Requirements.md) gives it under Branch Policies. For a build, each Build policy on the branch runs another pipeline than the one the `build` line names. For a required reviewer, each Required reviewers policy on the branch names another group. For a gate step, `cm pipeline gate` is missing from each step of the pipeline file.

Add the policy with step 3 of Policy Run. Where the policy is there, check the line's spelling against the server's Pipelines page or the group's name.

#### Different

The policy is there, and the Detail column names a setting whose value on the server differs from the settings file's, or `isEnabled false` or `isBlocking false`. Set the policy as the settings file states it, turn it on, and make it required. See Different Policy. Where the server's value is the one your team wants, change the line in the settings file.

#### Continues On Error

The pipeline's gate step has `continueOnError: true`, so a flagged commit does not stop the build. Have the pipeline engineer remove the line, by a pull request into the integration branch.

#### Not Stated

The branch has a policy that the settings file's lines leave out. The row does not change the exit code. Add a line where the kit is to check the policy.

## Examples

On the development computer, the system's project is `CM-System`, on an inherited process of its own, `CM-System process`, with four repositories. The settings file is the system workspace's, and names the integration branch of each repository, its pull request pipeline, and three reviewer groups. `cm project setup` named the process and its one project, and read each row `present`.

```text
Process CM-System process, on the projects CM-System
Type     Item                                   Result   Detail
Feature  Work item type                         present
Feature  State Approved                         present
Feature  Field Custom.ChangeRequestNumber       present
Feature  Rule on Approved                       present

Groups
Group                     Item                    Result   Detail
Product Owners            Group                   present
Product Owners            Member of Contributors  present

Repository permissions
Repository        Holder                                       Permission                   Result   Detail
CM-System         Build Engineers                              Create tag                   present
CM-System         CM-System Build Service (DefaultCollection)  Contribute to pull requests  present
```

The example has a few of the rows. The command exited 0. `cm project setup --write` then read each row `present` again, left the server as it was, and exited 0. Each row read other than `held`, so the Project Collection Administrators alone had a bypass right. The project `Proto`, on the process `Agile Enhanced`, read the same.

The All Repositories Security page of the project showed Contributors with Create tag at Not set, which the tag groups' rows need.

![The All Repositories Security page of CM-System, with Contributors selected on the left and Create tag at Not set on the right](../../src/setup/examples/screenshots/all-repositories-security-create-tag-not-set.png)

`cm pipeline policies` read each policy of the four integration branches `present`, and exited 0. Its first rows were the system repository's.

```text
As of 2026-11-14T16:02:53Z (server read)
Repository        Policy                                     Result   Detail
CM-System         Minimum number of reviewers                present
CM-System         Work item linking                          present
CM-System         Build CM-System ATC build                  present
CM-System         Required reviewers Team Leads              present
CM-System         Required reviewers Project Leads           present
CM-System         Required reviewers Chief Engineers         present
CM-System         Gate step                                  present  CM-System ATC build, /azure-pipelines-atc-windows.yml
Data-Viewer       Gate step                                  present  Data-Viewer pull request build, /cm-pipeline.yml
Evidence: C:\cm\projects\cm-workspace\output\evidence\policies-20261114-160253.json
```

`cm pipeline policies --write` then read each row `present` again, left the policies as they were, and exited 0. The branch policies page of `DevMaster` showed the two policies of the `policies` section.

![The Branch Policies of DevMaster, with Require a minimum number of reviewers on at 1 and Check for linked work items on and required](../../src/setup/examples/screenshots/integration-branch-policies-added-by-the-kit.png)

The increment `PI 26.4` had three sprints. Sprint 4 and Sprint 6 were added with the PowerShell commands of Sprints, and Sprint 5 with the Bash command in Git Bash. The increment `PI 27.2`, whose first day is 2027-04-26 and last day 2027-07-16, and its Sprint 1 were made with the PowerShell commands of Increment and Sprints.

```text
\CM-System\Iteration\PI 27.2
\CM-System\Iteration\PI 27.2\Sprint 1
\CM-System\Iteration\PI 26.4\Sprint 4
```

Bash showed Sprint 5 as one line of JSON that began `{"id":450,"identifier":`. Days On The Server in PowerShell then read the six sprints.

```text
name     start                finish
----     -----                ------
Sprint 1 2026-11-09T00:00:00Z 2026-11-20T00:00:00Z
Sprint 2 2026-11-23T00:00:00Z 2026-12-04T00:00:00Z
Sprint 3 2026-12-07T00:00:00Z 2026-12-18T00:00:00Z
Sprint 4 2026-12-21T00:00:00Z 2027-01-01T00:00:00Z
Sprint 5 2027-01-04T00:00:00Z 2027-01-15T00:00:00Z
Sprint 6 2027-01-18T00:00:00Z 2027-01-29T00:00:00Z
```

`cm record fields Feature` listed Planned Program Increment, `Custom.PlannedProgramIncrement`. The work item load after the iterations read 41 of them. Another load had run in the workspace in between, so the store had the increment's iterations already, and the `New:` line read `iteration 0`.

```text
Read: Feature 45, User Story 44, Bug 10, iteration 41, work_item_field 2
New: work_item 0, work_item_state 0, iteration 0, work_item_field 0
```

A token with the scopes of Before You Begin alone ran each command of this page. A token of Code (Read) and Build (Read) alone was refused by `cm pipeline policies`, with `refused the credential (401)` and exit code 2. With Identity (Read) added, the same check read each row `present`.

To give the kit items to add, items were taken from `CM-System` on the server first. Each read `absent`, and Contributors' Create tag on `Workflow-Control` read `different`. The command exited 1.

```text
Feature  Field Custom.Workaround                absent
Feature  Rule on Approved                       absent
Product Owners            Member of Contributors  absent
Workflow-Control  CM-System Build Service (DefaultCollection)  Contribute to pull requests  absent
Workflow-Control  Contributors                                 Create tag                   different  set it to Not set on the repository, which gives it
```

`cm pipeline policies` read `Workflow-Control  Work item linking  absent`. The project lead's token, of an account outside Project Administrators, was refused by both commands with `--write`.

```text
PS> cm project setup --write
http://<server>/DefaultCollection refused the credential (403)
PS> cm pipeline policies --write
http://<server>/DefaultCollection refused the credential (403)
```

With the lead's token, `cm project setup --write` read each `absent` row `added`. The `different` row stayed, and the command exited 1. `cm pipeline policies --write` read the policy `added` and exited 0.

```text
Feature  Field Custom.Workaround                added
Feature  Rule on Approved                       added
Product Owners            Member of Contributors  added
Workflow-Control  CM-System Build Service (DefaultCollection)  Contribute to pull requests  added
Workflow-Control  Contributors                                 Create tag                   different  set it to Not set on the repository, which gives it
```

On the repository's Security page, Contributors' Create tag was set to Not set. The page showed a green check mark beside the list. `cm project setup` then read each row `present` and exited 0.

![The Security page of the repository Workflow-Control, with Contributors selected and Create tag at Not set, and a green check mark beside it](../../src/setup/examples/screenshots/repository-security-create-tag-not-set.png)

The project's Security page, under General, listed the groups. The Members tab of Team Leads showed its four members, with Add above the list and Remove beside the member under the pointer.

![The Members tab of Team Leads on the project's Security page, with Add and four members](../../src/setup/examples/screenshots/team-leads-members-tab.png)

The increment `PI 27.3` and its Sprint 1 were made with the PowerShell commands of Increment and Sprints, and Sprint 2 with the Bash command in Git Bash. Each ran with the token of Before You Begin.

```text
\CM-System\Iteration\PI 27.3
\CM-System\Iteration\PI 27.3\Sprint 1
```

Bash showed Sprint 2 as one line of JSON that began `{"id":462,"identifier":`. Days On The Server read the two sprints in PowerShell, and Bash showed the increment as one line of JSON. The project's Iterations page, under Boards, then Project configuration, showed each increment with its sprints and their days.

![The Iterations page under Project configuration, with each increment, its sprints, and their start and end dates](../../src/setup/examples/screenshots/project-configuration-iterations.png)

For Check, the project lead's account, which is outside the Product Owners of `Proto`, moved a Feature of `Proto` to Approved. The server refused the save with `The field 'State' contains the value 'Approved' that is not in the list of supported values`. The Feature stayed Active. The same account, a member of Team Leads, approved another person's pull request on `Workflow-Control`. The server took the vote, and it counted for Team Leads and for Project Leads. The pull request was then abandoned and its branch deleted.

For Wiki, a repository named `cm-kit` was made in `CM-System`, and the clone of cm-kit was pushed to it with the token header of Token For Git on [Server Connection](../Troubleshooting/Server-Connection.md). The project had yet to get a wiki, so the Wiki page offered Publish code as wiki beside Create project wiki.

![The Publish code as wiki form, filled for the folder /docs of the repository cm-kit](../../src/setup/examples/screenshots/publish-code-as-wiki-form.png)

Publish opened the wiki on the page Manual, with the parts in the order of `docs/.order`.

![The wiki Kit Manual open on the page Manual, with the parts listed on the left](../../src/setup/examples/screenshots/wiki-opened-on-manual.png)

The form that adds was run on a trial project, made on an inherited process of its own, with one repository and the kit's default settings. The read form showed the approved state and the approval rule as `absent`. It showed each group the same way, with the build service's right. `cm project setup --write` added each one.

```text
Process Setup Trial process, on the projects Setup-Trial
Type     Item              Result   Detail
Feature  Work item type    present
Bug      Work item type    present
Feature  State Approved    added
Feature  State Removed     present
Bug      State Approved    added
Bug      State Removed     added
Feature  Rule on Approved  added
Bug      Rule on Approved  added

Groups
Group                     Item                    Result  Detail
Product Owners            Group                   added
Product Owners            Member of Contributors  added
Team Leads                Group                   added
Team Leads                Member of Contributors  added
```

The other three groups read the same. Under Repository permissions, the build service's `Contribute to pull requests` read `added`, and the tag groups' `Read` and `Create tag` read `present`, since the kit gives them once the groups are made. These rows read `different`: `Create tag` held by Contributors, Build Administrators, Project Administrators, and the build service at the project's level, and the lead's own `Force push`. The command exited 1 for them. A second read showed no row `absent`, and the same rows `different`. Those are the rights Permissions has the administrator take away on the server's pages.

## Check

1. Run `cm project setup`. Each row reads `present`, and the command exits 0.

2. Have a team member outside the product owners' group open a Feature and set its State to the approved state. The server refuses the save, with the message Troubleshooting gives. Set the State back.

3. Have a member of the team lead group approve another person's pull request. The server takes the vote, and it counts for the group.

4. Run `cm pipeline policies`. Each row but `Build` and `Gate step` reads `present`. Those two read `present` once [Pipelines](Pipelines.md) has made the pipeline. See Results under Policy Check for a row that reads otherwise.

Next, make the computer the builds run on. See [Build Agent](Build-Agent.md), then [Pipelines](Pipelines.md).

## Troubleshooting

Find the message or the row you have, by searching the page for its words. Each one has its cause, then what to do.

### Setup Rows

These are rows and messages of `cm project setup`.

#### System Process

`uses the system process <process>, which takes no change`

The project is on a process the server ships. Give the project a process of its own, and run the command again. See Own Process.

#### Rule Before Its Group

A rule row reads `absent` with `make the group [<project>]\<group> first`.

The group the `approver_group` line names was missing from the project when the run read the process. Run `cm project setup --write` again. The kit made the group in the run before.

#### Rule Of Another Group

A rule row reads `different` and names another group.

A rule of the process already limits the move to another group. Where that group is the team's approvers, set the `approver_group` line to its name. Where it is the group of another project on the same process, give this project a process of its own. See Own Process. Otherwise change the rule's group under Collection Settings, then the process, then the work item type, then Rules.

#### Field Of The Server

A field row reads `absent` with `a field of the server's own; the kit adds none`.

The settings file names a field whose reference name does not start with `Custom.`. Run `cm record fields Feature`, which lists each field with its reference name, and correct the line.

#### Contributors Group Missing

A Groups row reads `absent` with `the project has no Contributors`.

The project's Contributors group was deleted or renamed. Make a group named Contributors with the permissions the Repository permissions rows name, and run the command again.

#### Build Service Of The Collection

A Repository permissions row reads `absent` with `the server has no user <project> Build Service (<collection>)`.

The pipelines run as another build service, such as the collection's. Give that build service `Read` and `Contribute to pull requests` on the repository's Security page. See Build Authorization for the setting that decides which build service a build is.

#### Right Denied

A Repository permissions row reads `different` with `denied on the repository`.

A person set Deny for the holder on the repository. Where the team wants the holder to have the right, set it to Not set, and run the command again.

#### Tag Group After Contributors

A tag group's `Create tag` row reads `absent` after you set Contributors to Not set.

The tag group had the right through Contributors. Run `cm project setup --write`, which gives it to the tag group.

#### Change Refused

`refused the credential (403)`, on a run with `--write`

Your account lacks the right. A process change needs Project Collection Administrators. A group, a member, or a permission needs Project Administrators. Have the right added, and run the command again. What the run added before the refusal stays.

### Policy Rows

These are rows and messages of `cm pipeline policies`.

#### Policies Section Missing

`Settings file names no policies section; state the policies the branch has to have. See Policies Section on Settings File`

The `policies` section is missing from the settings file. Add it. See Policy Choices.

#### Build Line Missing

`Settings file names no code.repositories.<repository>.build; name the pipeline that validates the repository's pull requests, or give it on the build line of <repository>'s cm-repository.toml in the split layout`

The `build` line is missing from the default repository's table. Add the line with the pipeline's name. See Pipeline Names.

#### Policy Line Misspelled

`Settings file has no line policies.`, then a line's name

A line in the section is misspelled. Compare it with the lines [Settings File](../Reference/Settings-File.md) gives.

#### Reviewer Line Misspelled

`Settings file policies.required_reviewers has no line`, then a line's name

A line under `[[policies.required_reviewers]]` is misspelled. Write `group`, and `filename_patterns` where the group reviews some paths alone.

#### Value Of Another Kind

`Settings file policies.`, then a line's name and `has to be true or false`, or `has to be a whole number, 1 or more`

The line's value is of another kind than the line takes, such as `1` for `true`, or text in quotation marks. Write the value bare, outside quotation marks. Policies Section on Settings File gives each line's kind.

#### Reviewer Group Missing

A policy row reads `absent` with `make the group [<project>]\<group> first`.

The group a `required_reviewers` section names is missing from the project. Run `cm project setup --write`, which makes it, and run `cm pipeline policies --write` again.

#### Branch Missing

`Repository <repository> has no branch <integration-branch>; check its integration_branch line`

The `integration_branch` line is misspelled, or the branch is gone from the server. Correct the line to the branch's name on the server's Branches page.

#### Merge Type Rejected

An open pull request's `Require a merge strategy` row reads rejected.

The settings file requires a squash merge, and the merge type is chosen at completion. Choose Squash commit as the merge type when you complete the pull request.

### Server Answers

Either command can show these.

#### Token Missing

`<token-variable> is not set, and Credential Manager has no cm-kit/<token-variable>`

Credential Manager has no token for your account, and the terminal has no variable. Store the token. See Stored Token on [Tokens](../Installation/Tokens.md).

#### Token Refused

`<collection> refused the credential (401)`

The token expired, or lacks a scope the command needs. Make a token with the scopes under Before You Begin, and set the variable again. See [Tokens](../Installation/Tokens.md).

#### Project Missing

`<collection> answered 404 for`, then the address and `TF200016`

The project the `project` line names is missing from the server. Correct the `project` line.

#### Repository Missing

`<collection> answered 404 for`, then the address and `TF401019`

A repository the settings file names is missing from the project. Correct the `repository` line, or the line under `code.repositories`.

#### Server Out Of Reach

`Could not reach <collection>`, then the reason

The server is not reachable from this computer. Check the `collection` line and the network.

### People

#### Permission Missing

A person cannot vote, push, or tag.

Each group the person is in lacks the permission. Add the person to the group that has it. See Members.

#### Approval Refused

`The field 'State' contains the value 'Approved' that is not in the list of supported values`

The person who saved the change is outside the product owners' group. Add the person to the group, or have a product owner make the move.

#### Approved State Not Offered

A Feature's State list leaves out `Approved`.

The person who opened the Feature is outside the product owners' group of that project. Add the person to the group, or have a product owner make the move.

#### Vote Before The Group

A vote given before the voter joined a group does not count for it.

The server reads a voter's groups when the vote is cast. Have the voter reset the vote and approve again.

### Other Sections

#### Wiki Button Missing

The wiki form lacks the Publish button.

Your account lacks permission to create a wiki. Ask a project administrator to publish it.

#### Wiki On Another Page

The wiki opens on a page other than Manual.

The folder in the form was the repository's top folder. Unpublish the wiki from its menu, and publish it again with the folder `/docs`.

#### Facts Load Before The Increment

`The warehouse's last facts load`, a time, then `is before` a day

The increment starts after the last facts load. Run the loads again on or after the increment's first day. See Increment Reports on [Metrics](../User-Guide/cm-kit/Metrics.md).
