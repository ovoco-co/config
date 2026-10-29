# Set Up The Project On The Server

Set up the team's project on Azure DevOps Server so the kit can read the team's work from it. The project administrator does this once for a project, before the pipeline engineer makes the pipeline. Do it again when the settings file names a new state, field, group, or policy. Where you are the configuration management lead and the project administrator both, do the lead's parts as you go, as the steps say.

Two kit commands do most of the work. `cm project setup` reads the project's work item types and adds the states, fields, and approval rule the settings file needs. `cm pipeline policies --write` adds the rules the server applies to pull requests. Each command first prints what the server has, without changing it. With `--write` it adds what is missing, and it leaves alone what is there. You make the groups and give the permissions on the server's web pages. [Server Requirements](../Reference/Server-Requirements.md) lists what the kit expects of the project and why.

## Words On This Page

| Word | What it is |
| --- | --- |
| Work item | A record on the server's Boards page, such as a Feature or a Bug |
| Process | The set of work item types, states, and fields a project uses. Several projects can share one process, and a change to it reaches them all |
| System process | A process the server ships, such as Agile or CMMI. The server refuses a change to it |
| Inherited process | A copy of a system process that you can change. A project on an inherited process can take new states and fields |
| Reference name | The name the server uses for a field in its interface for programs, such as `Custom.FormalNumber` for a field named FormalNumber |
| Branch policy | A rule the server applies before a pull request can complete into a branch, such as a reviewer's approval |
| Workspace folder | The folder on your computer with the team's `settings.toml`. You run the kit's commands in it |

## Prerequisites

- Membership of the project's Project Administrators group, and of Project Collection Administrators. The first changes the project's groups, policies, and permissions. The second changes the process. To see your groups, open the collection's home page, select Collection Settings at the bottom left, then Security, and select each group's Members tab.
- The kit installed on your computer, and a terminal open in the workspace folder with the kit's environment turned on. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) covers both, under Later Terminals for a terminal you open later. `cm --version` prints the kit's version when the terminal is ready.
- The team's `settings.toml` in the workspace folder. Where there is none yet, [Set Up The Settings File](Set-Up-The-Settings-File.md) makes one. The lead's choices go in it, such as the approved state and the fields. [Settings File](../Reference/Settings-File.md) gives each line.
- A personal access token of your own account, with the scopes Work Items (Read and write), Project and Team (Read), Code (Read and write), and Build (Read). Put it in the `CM_TOKEN` environment variable, or in the variable the settings file's `token_variable` line names. [Make A Personal Access Token](Make-A-Personal-Access-Token.md) says how. A token you made for loading work items lacks some of these scopes, so make a new one for this page.

## Steps

1. Make the product owners' group, and the other groups the team uses. Open the project on the server, select Project settings at the bottom left, then Permissions, then New group. Type the group's name, select Create, then open the group, select its Members tab, then Add, and add each person the lead names. Where the lead has not named the members yet, make the group empty and add them later.

   | Group | Name to give it | Its members | Why the kit needs it |
   | --- | --- | --- | --- |
   | Product owners | `Product Owners` | The people who approve changes | `cm project setup` adds a rule that only this group can move a change into the approved state. The settings file's `approver_group` line names the group where it has another name |
   | Team lead group | `Team Leads` | The team leads | The kit reads their approval of each pull request. The `team_lead_group` line names it where it has another name |
   | Project lead group | `Project Leads` | The project leads | The same, on the `project_lead_group` line |
   | DBA group | `DBA` | The database administrators, two at least, so one can approve the other's script | Where the team requires their review of the database folders. The settings file names it in the `policies` section the next step adds |
   | Build engineers | `Build Engineers` | The people who tag releases | The permissions step gives the group the right to tag |
   | Configuration management | `Configuration Management` | The lead and the analysts | The same |
   | Decision group | `<decision-group>` | The chief engineer, and anyone the team names to decide with the chief engineer | Its vote approves each pull request that changes the decisions file, as [Bring The Decisions To The Builds](Bring-The-Decisions-To-The-Builds.md) gives. The settings file names it in the `policies` section the next step adds |

   The server shows a group's name two ways, `Team Leads` on the group's page and `[<project>]\Team Leads` in a policy and a vote. The settings file takes the first. A person's own vote on their pull request does not count, so a group that approves pull requests needs a member besides the author. A member of these groups also needs the project's Contributors group, which the permissions step gives, or the server refuses the member's vote with `VS800075`.

2. Add the `policies` section to `settings.toml`, where it has none. Open the file in a text editor and add these lines at the end, with the name the pull request pipeline is to have in place of `<pipeline>`, such as `<project> pull request build`. The pipeline need not exist yet.

   ```toml
   [policies]
   build = "<pipeline>"
   ```

   The section asks the server for the rules the kit relies on, with their defaults: one approval from a reviewer other than the author, votes cleared on a new push, and a work item linked to each pull request. Where the team requires the DBA group's review of the database scripts, add these lines too, with the folder the scripts are in.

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

3. Read what the project's process lacks. This run only reads the server.

   PowerShell:

   ```powershell
   cm project setup
   ```

   Bash:

   ```bash
   cm project setup
   ```

   The first line names the process and the projects on it, such as `Process Agile Enhanced, on the projects <project>, Other`. Then comes a table with a row for each item the settings file needs. The Type column names the work item type, such as Feature or Bug. The Item column names what the type needs, such as `State Approved`, a field, or `Rule on Approved`. The Result column reads `present` where the server has it, `absent` where it lacks it, and `different` where it has it another way. The command exits 0 when each row reads `present`, and 1 otherwise.

   Where the first line names other projects, a state or field you add reaches them too. Where they are not to have it, give this project an inherited process of its own first, as the paragraph below gives, and run the command again.

   Where the command prints `uses the system process <process>, which takes no change`, give the project an inherited process. Select Collection Settings at the bottom left of the collection's home page, then Process. Select the three dots beside the process the message names, then Create inherited process, type a name such as `<project> process`, and select Create process. Then select the process the message names, open its Projects tab, select the three dots beside your project, then Change process, choose the inherited process you made, and select Save. Run the command again.

4. Add what is absent.

   PowerShell:

   ```powershell
   cm project setup --write
   ```

   Bash:

   ```bash
   cm project setup --write
   ```

   Each row that read `absent` now reads `added`, and the command exits 0. A field the kit makes is a text field. A field it adds goes on the work item's page, in a group of boxes named Configuration management. A rich text field the collection has, such as the Proposed Fix and the Workaround the `svd` section asks for, goes in a group of its own named for it, since the server puts a rich text field in no shared group. The rule it adds makes the server refuse a move into the approved state by anyone outside the product owners' group.

   A row can still read `absent` or `different`. The kit leaves those as they are, and the Detail column says why. The Failures table gives what to do with each.

5. Read the branch policies.

   PowerShell:

   ```powershell
   cm pipeline policies
   ```

   Bash:

   ```bash
   cm pipeline policies
   ```

   The first line gives the time the kit read the server. The table has a row for each rule the `policies` section asks for, on the integration branch of each repository the settings file names. A row that reads `not stated` is a rule the branch has that the settings file does not mention, and the kit leaves it alone. The last line gives the path of the file the kit keeps as evidence of the check.

6. Add the missing branch policies.

   PowerShell:

   ```powershell
   cm pipeline policies --write
   ```

   Bash:

   ```bash
   cm pipeline policies --write
   ```

   Each row that read `absent` now reads `added`. The kit adds each rule as required, on the integration branch alone. A rule that read `different` stays as the server has it. Change it on the branch's policies page, under Project settings, then Repositories, then the repository, then Policies, then the branch, or change the settings file's line where the server's value is the team's choice. The `Build` row stays `absent` until the pipeline exists, so the command exits 1 for now. [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) makes the pipeline and runs this command again.

7. Give the permissions on the repository. Open Project settings, then Repositories, then the repository, then Security. Select a group or user in the list, set each permission the table names to Allow, and the page saves the change. Developers and reviewers take their permissions through the Contributors group, which has them by default, so add each person who works in the repository to Contributors. Add the product owners too, since an account outside the project's groups cannot open a Feature to approve it. Open Project settings, then Permissions, then Contributors, then Members, then Add.

   | Group or user | Permissions to Allow on the repository |
   | --- | --- |
   | Contributors | `Read`, `Contribute`, `Create branch`, and `Contribute to pull requests`, which it has by default |
   | Build Engineers | `Read` and `Create tag` |
   | Configuration Management | `Read` and `Create tag` |
   | The user whose name starts with `<project> Build Service` | `Read` and `Contribute to pull requests`, which the pull request build uses to read the branch's policies and to post the outcome of ATC's quality gates on the pull request |

   Then take the tagging right from the groups the server gives it to by default, so a release tag comes from the build engineers or the lead alone. These groups have the right on All Repositories, the level above each repository, and the repository takes it from there. Open Project settings, then Repositories, select All Repositories at the top of the list, then Security. Select each of Contributors, Build Administrators, Project Administrators, and the user whose name starts with `<project> Build Service`, and set `Create tag` to Not set. Set it on All Repositories, since Not set on the repository's own page leaves the right in force. Leave it at Not set rather than Deny. A build engineer is also a member of Contributors, and a Deny for Contributors stops the build engineer too. Then open the repository's Security page again and read the users in the list. Where a person or group has `Force push (rewrite history, delete branches and tags)` set to Allow, such as the person who made the repository, set it to Not set. Give `Bypass policies when completing pull requests` and `Bypass policies when pushing` to as few people as you can, since they let a person skip the rules of the earlier steps. A Project Collection Administrator keeps these rights whatever this page says. [Server Requirements](../Reference/Server-Requirements.md) lists the permissions by role under Permissions, for a role this page does not name.

8. Where another person is the configuration management lead, tell them the project is set up, with the names of the groups you made.

## Check

Run `cm project setup` again. Each row reads `present`, and the command exits 0.

Have a team member outside the product owners' group open a Feature and set its State to `Approved`, or your team's approved state. The server refuses the save with the message the Failures table gives. Set the State back.

Once the pipeline exists, `cm pipeline policies` reads each row `present`, as [Check The Branch Policies](Check-The-Branch-Policies.md) gives.

## Failures

| Problem | Cause | Fix |
| --- | --- | --- |
| `uses the system process <process>, which takes no change` | The project is on a process the server ships, such as Agile | Give the project an inherited process, as the step that reads the process gives, and run the command again |
| A rule row reads `absent` with `make the group [<project>]\<group> first` | The project has no group of the name the `approver_group` line gives, `Product Owners` unless the line names another | Make the group, or set the `approver_group` line to the name of the group the project has, and run `cm project setup --write` again |
| A rule row reads `different` and names another group | A rule of the process already limits the move to another group | Where that group is the team's approvers, set the `approver_group` line to its name. Otherwise open the process under Collection Settings, then the work item type, then Rules, and change the rule's group |
| A field row reads `absent` with `a field of the server's own; the kit adds none` | The settings file names a field whose reference name does not start with `Custom.` | Run `cm record fields Feature`, which lists each field with its reference name, and correct the line |
| `Settings file names no policies section` | The settings file has no `policies` section | Add it as the step that adds the `policies` section gives, and run the command again |
| A policy row reads `absent` with `make the group [<project>]\<group> first` | The project has no group of the name a `policies.required_reviewers` section gives | Make the group, or correct the `group` line, and run `cm pipeline policies --write` again |
| `refused the credential (403)` on a run with `--write` | Your account lacks the right the change needs. A process change needs Project Collection Administrators, and a branch policy needs `Edit policies` on the repository | Have the right added to your account, and run the command again. What the run added before the refusal stays and reads `present` |
| `refused the credential (401)` | The token has expired, or lacks a scope | Make a token with the scopes under Prerequisites, and set the variable again |
| A person cannot vote, push, or tag | The account lacks a permission the repository's Security page gives | Add the person to the group that has it |
| `The field 'State' contains the value 'Approved' that is not in the list of supported values` | The person who saved the change is outside the product owners' group, such as a change board member | Add the person to the group, or have a product owner make the move |
| A new pull request's `Require a merge strategy` row reads rejected | The settings file requires a squash merge, and no merge type is chosen until completion | Choose Squash commit as the merge type when you complete the pull request. The row then clears |
| A vote given before you added the voter to a group does not count for the group | The server reads a voter's groups when the vote is cast | Have the voter reset the vote and approve again |
