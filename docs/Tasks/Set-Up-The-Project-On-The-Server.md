# Set Up The Project On The Server

Set up the team's project on Azure DevOps Server so the kit can read the team's work from it. The project administrator does this once for a project, before the pipeline engineer makes the pipeline. Do it again when the settings file names a new state, field, group, repository, or policy. Where you are the configuration management lead and the project administrator both, do the lead's parts as you go, as the steps say.

Two kit commands do most of the work. `cm project setup` reads the project's work item types, its groups, and the permissions on its repositories, and adds the states, fields, approval rule, groups, and permissions the settings file needs. `cm pipeline policies --write` adds the rules the server applies to pull requests. Each command first prints what the server has, without changing it. With `--write` it adds what is missing, and it leaves alone what is there. You add the people to the groups, and take away the rights the team keeps from them, on the server's web pages. [Server Requirements](../Reference/Server-Requirements.md) lists what the kit expects of the project and why.

## Words On This Page

| Word | What it is |
| --- | --- |
| Work item | A record on the server's Boards page, such as a Feature or a Bug |
| Process | The set of work item types, states, and fields a project uses. Several projects can share one process, and a change to it reaches them all |
| System process | A process the server ships, such as Agile or CMMI. The server refuses a change to it |
| Inherited process | A copy of a system process that you can change. A project on an inherited process can take new states and fields |
| Reference name | The name the server uses for a field in its interface for programs, such as `Custom.FormalNumber` for a field named FormalNumber |
| Group | A security group of the project, such as Contributors. A group's members take the group's permissions |
| Build service | The account the project's pipelines run as. The server names it `<project> Build Service (<collection>)`, with the project's name and the collection's |
| Branch policy | A rule the server applies before a pull request can complete into a branch, such as a reviewer's approval |
| Workspace folder | The folder on your computer with the team's `settings.toml`. You run the kit's commands in it |

## Prerequisites

- Membership of the project's Project Administrators group, and of Project Collection Administrators. The first makes the project's groups and changes their members, its policies, and its permissions. The second changes the process. To see your groups, open the collection's home page, select Collection Settings at the bottom left, then Security, and select each group's Members tab.
- The kit installed on your computer, and a terminal open in the workspace folder with the kit's environment turned on. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) covers both, under Later Terminals for a terminal you open later. `cm --version` prints the kit's version when the terminal is ready.
- The team's `settings.toml` in the workspace folder. Where there is none yet, [Set Up The Settings File](Set-Up-The-Settings-File.md) makes one. The lead's choices go in it, such as the approved state, the fields, and the names of the groups. [Settings File](../Reference/Settings-File.md) gives each line.
- A personal access token of your own account, with the scopes Work Items (Read and write), Project and Team (Read), Code (Read and write), Build (Read), Identity (Read and manage), and Security (Manage). Put it in the `CM_TOKEN` environment variable, or in the variable the settings file's `token_variable` line names. [Make A Personal Access Token](Make-A-Personal-Access-Token.md) says how. A token you made for loading work items lacks some of these scopes, so make a new one for this page.

## Steps

### Name The Groups In The Settings File

The kit makes each group the settings file names that the project lacks. The table gives each group, the line that names it, and its name where the line is absent. Where the team has a group by another name, put its name on the line. Ask the lead which names to use.

| Group | Line | Name where the line is absent | Its members |
| --- | --- | --- | --- |
| Product owners | `approver_group` in the `work_tracking` section | `Product Owners` | The people who approve changes. `cm project setup` adds a rule that only this group can move a change into the approved state |
| Team lead group | `team_lead_group` in the `code` section | `Team Leads` | The team leads. The kit reads their approval of each pull request |
| Project lead group | `project_lead_group` in the `code` section | `Project Leads` | The project leads |
| Tag groups | `tag_groups` in the `code` section, a list | `["Build Engineers", "Configuration Management"]` | The build engineers, the lead, and the analysts, who tag releases. The kit gives each group `Read` and `Create tag` on each repository |
| DBA group | The `group` line of a `policies.required_reviewers` section, which Add The Policies Section adds | None | The database administrators, two at least, so one can approve the other's script |
| Decision group | The same, as `<decision-group>` | None | The chief engineer, and anyone the team names to decide with the chief engineer. Its vote approves each pull request that changes the decisions file, as [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives |

The server shows a group's name two ways, `Team Leads` on the group's page and `[<project>]\Team Leads` in a policy and a vote. The settings file takes either. Where the lead keeps the names in the third column, leave the lines out and go on to Add The Policies Section.

### Add The Policies Section

Add the `policies` section to `settings.toml`, where it has none. Open the file in a text editor and add these lines at the end, with the name the pull request pipeline is to have in place of `<pipeline>`, such as `<project> pull request build`. The pipeline need not exist yet.

```toml
[policies]
build = "<pipeline>"
```

The section asks the server for the rules the kit relies on, with their defaults: one approval from a reviewer other than the author, with the votes cleared on a new push, and a work item linked to each pull request. Where the team requires the DBA group's review of the database scripts, add these lines too, with the folder the scripts are in.

```toml
[[policies.required_reviewers]]
group = "DBA"
filename_patterns = ["/<scripts-folder>/*"]
```

Add these lines too, so the chief engineer's group approves each change to the decisions file a build reads:

```toml
[[policies.required_reviewers]]
group = "<decision-group>"
filename_patterns = ["/cm-decisions.json"]
```

[Settings File](../Reference/Settings-File.md) gives the other lines under Policies Section, such as a merge type the team requires.

### Read What The Project Lacks

This run only reads the server.

PowerShell:

```powershell
cm project setup
```

Bash:

```bash
cm project setup
```

The first line names the process and the projects on it, such as `Process Agile Enhanced, on the projects <project>, Other`. The tables below it each have a Result column that reads `present` where the server has the item, `absent` where it lacks it, and `different` where it has it another way. The Detail column says what differs.

| Table | Its rows |
| --- | --- |
| The first, with a Type column | Each work item type the settings file needs, and on each type the states, fields, and approval rule, such as `State Approved` or `Rule on Approved` |
| Groups | Each group the settings file names, and its membership of the project's Contributors group. The server refuses the vote of a person outside Contributors, so the kit puts each group in Contributors |
| Repository permissions | For each repository the settings file names, the permissions the tag groups, the build service, and Contributors need. A row also names a group or person with a right the team keeps from them, which reads `different` |

The command exits 0 when each row reads `present`, and 1 otherwise.

Where the first line names other projects, a state or field you add reaches them too. Where they are not to have it, give this project an inherited process of its own first, as the paragraph below gives, and run the command again.

Where the command prints `uses the system process <process>, which takes no change`, give the project an inherited process. Select Collection Settings at the bottom left of the collection's home page, then Process. Select the three dots beside the process the message names, then Create inherited process, type a name such as `<project> process`, and select Create process. Then select the process the message names, open its Projects tab, select the three dots beside your project, then Change process, choose the inherited process you made, and select Save. Run the command again.

### Add What Is Absent

PowerShell:

```powershell
cm project setup --write
```

Bash:

```bash
cm project setup --write
```

Each row that read `absent` now reads `added`. The kit makes the groups first, so the approval rule can name the product owners' group in the same run. A group it makes has a description that names the settings line it serves. A field the kit makes is a text field. A field it adds goes on the work item's page, in a group of boxes named Configuration management. A rich text field the collection has, such as the Proposed Fix and the Workaround the `svd` section asks for, goes in a group of its own named for it, since the server puts a rich text field in no shared group. The rule it adds makes the server refuse a move into the approved state by anyone outside the product owners' group.

A permission a group takes through another group reads `present`, and the kit leaves it there. A group in Contributors has `Read` that way, so the kit gives a tag group `Create tag` alone.

Rows that read `different` stay as they are, and the command exits 1 while one is left. The next two steps settle the people and the rights the kit leaves, and the Failures table gives what to do with the other rows.

### Add The People To The Groups

The kit makes the groups empty. Open the project on the server, select Project settings at the bottom left, then Permissions. Open each group the kit made, select its Members tab, then Add, and add each person the lead names. Where the lead has not named the members yet, add them later.

A person's own vote on their pull request does not count, so a group that approves pull requests needs a member besides the author.

A person in a group the kit made is a member of Contributors through that group. Add each other person who works in the repositories to the Contributors group itself, such as a developer or a reviewer in none of those groups. A person outside the project's groups cannot open a Feature or vote on a pull request. Open Project settings, then Permissions, then Contributors, then Members, then Add.

### Take Away The Rights The Kit Leaves

A release tag comes from the tag groups alone, and the kit takes no right away. A Repository permissions row that reads `different` for `Create tag` or `Force push` names a holder with a right the team keeps from it. Its Detail column says where to take the right away: on the repository, which gives it, or on All Repositories, where the project's level gives it. Where no row reads `different`, no other holder has either right, so go on to the bypass rights below.

To take the right away on All Repositories, open Project settings, then Repositories, select All Repositories at the top of the list, then Security. On the repository, select the repository in the list instead, then Security. Select the holder the row names, and set the permission the row names to Not set. A right set to Not set on the repository's own page stays in force where All Repositories gives it, so set it where the Detail column says. Leave it at Not set rather than Deny. A build engineer is also a member of Contributors, and a Deny for Contributors stops the build engineer too.

Give `Bypass policies when completing pull requests` and `Bypass policies when pushing` to as few people as you can, since they let a person skip the rules of the branch policies. The kit reads neither. A Project Collection Administrator keeps these rights whatever this page says. [Server Requirements](../Reference/Server-Requirements.md) lists the permissions by role under Permissions, for a role this page does not name.

Run `cm project setup` again. Each row reads `present`.

### Read The Branch Policies

PowerShell:

```powershell
cm pipeline policies
```

Bash:

```bash
cm pipeline policies
```

The first line gives the time the kit read the server. The table has a row for each rule the `policies` section asks for, on the integration branch of each repository the settings file names. A row that reads `not stated` is a rule the branch has that the settings file does not mention, and the kit leaves it alone. The last line gives the path of the file the kit keeps as evidence of the check.

### Add The Missing Branch Policies

PowerShell:

```powershell
cm pipeline policies --write
```

Bash:

```bash
cm pipeline policies --write
```

Each row that read `absent` now reads `added`. The kit adds each rule as required, on the integration branch alone. A rule that read `different` stays as the server has it. Change it on the branch's policies page, under Project settings, then Repositories, then the repository, then Policies, then the branch, or change the settings file's line where the server's value is the team's choice. Before the pipeline exists, the `Build` row stays `absent` and the command exits 1. [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) makes the pipeline and runs this command again.

### Tell The Lead

Where another person is the configuration management lead, tell them the project is set up, with the names of the groups the kit made.

## Check

Run `cm project setup` again. Each row reads `present`, and the command exits 0.

Have a team member outside the product owners' group open a Feature and set its State to `Approved`, or your team's approved state. The server refuses the save with the message the Failures table gives. Set the State back.

Have a member of the team lead group approve another person's pull request. The vote counts for the group, and the server gives no `VS800075`.

Once the pipeline exists, `cm pipeline policies` reads each row `present`, as [Check The Branch Policies](Check-The-Branch-Policies.md) gives.

## Untested

The runs that proved `cm project setup --write` used a token with full access. A token with the scopes under Prerequisites alone is still to be run, and the run that proves it makes a group and gives a permission with such a token.

## Failures

| Problem | Cause | Fix |
| --- | --- | --- |
| `uses the system process <process>, which takes no change` | The project is on a process the server ships, such as Agile | Give the project an inherited process, as Read What The Project Lacks gives, and run the command again |
| A rule row reads `absent` with `make the group [<project>]\<group> first` | The project had no group of the name the `approver_group` line gives when the run read the process | Run `cm project setup --write` again. The kit made the group in the run before |
| A rule row reads `different` and names another group | A rule of the process already limits the move to another group | Where that group is the team's approvers, set the `approver_group` line to its name. Otherwise open the process under Collection Settings, then the work item type, then Rules, and change the rule's group |
| A field row reads `absent` with `a field of the server's own; the kit adds none` | The settings file names a field whose reference name does not start with `Custom.` | Run `cm record fields Feature`, which lists each field with its reference name, and correct the line |
| A Groups row reads `absent` with `the project has no Contributors` | The project's Contributors group was deleted or renamed | Make a group named Contributors with the permissions the Repository permissions rows name, and run the command again |
| A Repository permissions row reads `absent` with `the server has no user <project> Build Service (<collection>)` | The project's build service has another name, such as the collection's build service where the project's pipelines run at the collection's scope | Give the build service the pipelines run as `Read` and `Contribute to pull requests` on the repository's Security page |
| A Repository permissions row reads `different` with `denied on the repository` | A person set Deny for the holder on the repository | Where the team wants the holder to have it, set it to Not set on the repository's Security page, and run the command again |
| `Settings file names no policies section` | The settings file has no `policies` section | Add it as Add The Policies Section gives, and run the command again |
| A policy row reads `absent` with `make the group [<project>]\<group> first` | The project has no group of the name a `policies.required_reviewers` section gives | Run `cm project setup --write`, which makes it, and run `cm pipeline policies --write` again |
| `refused the credential (403)` on a run with `--write` | Your account lacks the right the change needs. A process change needs Project Collection Administrators, and a group, a member, or a permission needs Project Administrators | Have the right added to your account, and run the command again. What the run added before the refusal stays and reads `present` |
| `refused the credential (401)` | The token has expired, or lacks a scope | Make a token with the scopes under Prerequisites, and set the variable again |
| A person cannot vote, push, or tag | The person is in no group with the permission | Add the person to the group, as Add The People To The Groups gives |
| `The field 'State' contains the value 'Approved' that is not in the list of supported values` | The person who saved the change is outside the product owners' group, such as a change board member | Add the person to the group, or have a product owner make the move |
| A new pull request's `Require a merge strategy` row reads rejected | The settings file requires a squash merge, and no merge type is chosen until completion | Choose Squash commit as the merge type when you complete the pull request. The row then clears |
| A vote given before you added the voter to a group does not count for the group | The server reads a voter's groups when the vote is cast | Have the voter reset the vote and approve again |
