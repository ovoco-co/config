# Settings File

`settings.toml` is the file in the workspace folder that gives the kit your own values. [Workspaces](../Installation/Workspaces.md) gives the steps for writing it. The configuration management lead keeps the file, and a repository's team keeps its own lines.

The settings are in one file, or split among the app's file, the lead's local file, and a file for each repository. In one file, `settings.toml` has each line this page lists. Split, each line is in the file of the person who owns it. See Settings Files.

The file is in TOML. A section starts with its name in square brackets, and a line under it is a name, an equals sign, and a value. A text value is in quotation marks. A list is in square brackets, with each value in quotation marks and commas between them. A count is a plain number. The kit refuses a value of the wrong kind and names the line.

The kit refuses a section or a line it does not know, and names it, so a mistyped name cannot be passed over. The `name` and `network` values go into filenames, so they cannot have a slash, a colon, a line break, or another character a filename cannot have.

The kit removes the spaces from either end of a value, and a value of spaces alone counts as absent. It refuses a value with a placeholder in angle brackets. Write a Windows path with forward slashes, as in `"C:/agent/evidence"`, or in single quotation marks, as in `'C:\agent\evidence'`. A single backslash inside double quotation marks starts a special character and is not read as part of a path, and the kit refuses such a value. A backslash written twice inside double quotation marks is read as one, so `"C:\\agent\\evidence"` works too.

## Settings Files

The kit reads a single settings file or the split layout. Settings Layouts on [Concepts](../User-Guide/cm-kit/Concepts.md) says what each is and when each fits. With the split layout, the settings of the app and of each repository are kept in these files. The kit reads them and joins them, so each command reads the same lines a single file gives.

| File | Where it is | Owner | What it has |
| --- | --- | --- | --- |
| `settings.toml` | The top of the settings repository, which the lead's workspace folder is a clone of | The configuration management group | The app's settings, which each repository shares, and the list of repositories |
| `cm-repository.toml` | The top of each repository's integration branch | The repository's team | The repository's own lines and a policy for each kind of branch |
| `cm-local.toml` | The lead's workspace folder, left out of the settings repository | The lead | The values true on the lead's computer alone, such as the clones and the wheel folder. Local File, below, lists them |
| `workspace.toml` | The top of the settings repository, beside `settings.toml` | The kit, by `cm record start` and `cm workspace upgrade` | The cm-kit version the workspace and the builds run. See Workspace Pin on [Workspaces](../Installation/Workspaces.md) |

A `settings.toml` with a `repositories` section is the app's file. The kit then reads each listed repository's `cm-repository.toml` from that repository's integration branch on the server. It reads it the same way on the lead's computer and in a build. So a command needs the server, and the token the `work_tracking` section's `token_variable` line names. A build of any branch reads the file from the integration branch, whichever branch it builds. Where the server cannot be reached, a command on the lead's computer reads the file from the repository's clone that `cm-local.toml` lists under `clones`. It reads it as the integration branch stood at the clone's last fetch, and shows a line that says so.

A `settings.toml` that leaves out the `repositories` section is a single file. A build that reads a single file shows `Settings: this build reads a full copy of the settings file. Split it by hand: see Settings Split on Workspaces.` and goes on. See Settings Split on [Workspaces](../Installation/Workspaces.md).

### Format Line

A settings file opens with a format line, such as `format = 2`, above its first section. The number says which layout the file follows, so each kit version reads it the way the kit that wrote it meant.

| File | Format |
| --- | --- |
| A single `settings.toml` | 1 |
| The app's `settings.toml` | 2 |
| `cm-local.toml` | 1 |
| `cm-repository.toml` | 1 |
| `workspace.toml` | 1 |

The kit writes the format line in the file `cm record start` makes. The kit reads a file that lacks the format line as the format its sections show, so a file written before the line existed still works. Leave the line as the kit wrote it. Settings Split on [Workspaces](../Installation/Workspaces.md) is the one step that changes it, from 1 to 2, when it makes a single settings file the app's file.

| Message | Cause | Fix |
| --- | --- | --- |
| `<file> format has to be a whole number, 1 or more` | The format line has text, a fraction, or a number below 1 | Set the line to the format in the table above, or delete it |
| `<file> is format <n>; cm-kit <version> reads formats 1 to 2 of it. Install the cm-kit release that wrote it` | A higher cm-kit version wrote the settings file | Install the kit release that wrote it. See [Upgrades](../Maintenance/Upgrades.md) |
| `<file> is format <n>; cm-kit <version> reads format 1 of it. Install the cm-kit release that wrote it` | A higher cm-kit version wrote the local file or a repository's file | Install the kit release that wrote it |
| `<file> says format <n>, but it has a repositories section` | A settings file with a repositories section says format 1 | Set the format to 2 |
| `<file> says format <n>, but it has no repositories section` | A single settings file says format 2 | Set the format to 1 |

### Repositories Section

The section name is `repositories`. It lists each repository the app manages in a table of its own. The table's name is the repository's name, in quotation marks.

```toml
[repositories."<repository>"]
project = "<project>"
integration_branch = "<integration-branch>"
```

| Line | Value | Default |
| --- | --- | --- |
| `project` | The repository's project on the server | Required |
| `integration_branch` | The branch the kit reads the repository's `cm-repository.toml` from, and the branch pull requests complete into | Required |
| `release_branch`, `release_branches`, `protected_branches`, `build`, `approvers`, `atc`, `area` | The repository's own lines. See Code Repositories Section. A repository keeps them here until its `cm-repository.toml` is on its integration branch. Where the server has the file, the kit reads the file's lines | Each line's own default. See Code Repositories Section |

A command reads a repository in the project its table names. A repository of any project on the server may be listed. The first repository listed is the default, unless the `code` section's `default` line names another.

### Settings Section

The section name is `settings`. It names the settings repository.

```toml
[settings]
repository = "<settings-repository>"
known_differences = [
  { repository = "<repository>", line = "ref", reason = "Moves with its next release", approval = "<id>", ends = "2026-11-30" },
]
```

| Line | Value | Default |
| --- | --- | --- |
| `repository` | The settings repository's name on the server | Required |
| `branch` | The settings repository's integration branch, such as `release/1`. Each build reads the settings on it, and `cm pipeline policies` checks its required reviewer and the required template there | `main` |
| `project` | The settings repository's project on the server. `cm pipeline policies` checks the settings repository in that project's run | The default repository's project |
| `refuse_full_copy` | `true` to refuse a repository that keeps its lines in the `repositories` section. The kit then names the repository and the file to bring to its integration branch | `false` |
| `comment_limit` | The most comments one run of `cm pipeline link` posts on a pull request. One more comment gives the count it left out | `20` |
| `known_differences` | A list of tables, one for each fault of `cm settings check` the team agreed to keep for a time. Each table has `repository`, `line`, `reason`, `approval`, and `ends`, a day written `YYYY-MM-DD`. The audit shows the fault as `expected` up to and including that day. The kit refuses a table with a part missing | The audit shows each fault of `cm settings check` as a fault |

### Projects Section

The section name is `projects`. It has a table for a project whose process or rules differ from the app's, under the project's name. A project table takes any line of the app's sections that this page lists, such as the project's reviewer groups, its increments, and its change request intake.

```toml
[[projects."<other-project>".policies.required_reviewers]]
group = "[<other-project>]\\<group>"

[projects."<other-project>".work_tracking.increments]
"<increment>" = "<increment-iteration-path>"

[projects."<other-project>".intake]
export_type = "<export-type>"

[projects."<other-project>".atc]
requirement_field = "<requirement-field>"
```

A command that reads a repository of the project takes the table's lines over the app's. A line replaces the app's line whole, so a list such as `required_reviewers`, or a section's line such as `release.types`, gives each item the project needs. `cm pipeline policies` checks each project's repositories against that project's lines.

The lines of the `workspace`, `settings`, `repositories`, `warehouse`, and `output` sections, `work_tracking.collection`, and `work_tracking.token_variable` stay in the app's file, out of a project table. The app's server, store, and warehouse serve each project. The kit refuses such a line, a repository's or the local file's line, and a table for a project outside the listed repositories' projects, and names each. The section is in the app's file alone.

### Repository File

`cm-repository.toml` has the repository's own lines, in these sections.

| Section | Lines | Goes where a single file has it |
| --- | --- | --- |
| `repository` | `release_branch`, `build`, `approvers`, `area` | The repository's table under `code.repositories` |
| `branching` | `release_branches`, `protected_branches`, `work_item_in_branch` | The repository's table for the first two, and the `branching` section for the third |
| `atc` | `runs`, which is the `atc` line of the repository's table, and `requirements` | The repository's table, and the `atc` section's `requirements` line |
| `svd` | Each line of the SVD Section | Each line replaces the app's line of the same name |
| `branch_policies` | A table for each kind of branch | Kept with the repository |

### Branch Policies

A branch policy says how the team works on one kind of branch. Its table's name is a branch's name or a pattern, such as `release/*`. A pattern uses `*` for any text and `[0-9]` for one digit.

```toml
[branch_policies."<integration-branch>"]
work = "Integration of the finished changes."
changes = "By pull request, linked to an approved change."
owner = "The team lead."
takes_from = ["[0-9]*-*"]
sends_to = ["release/*"]
retires = "When the product retires."
```

| Line | Value |
| --- | --- |
| `work` | The kind of work done on the branch |
| `changes` | How and when a change reaches the branch |
| `owner` | The person or role who owns the branch |
| `takes_from` | The branches the branch takes changes from, as a list of names or patterns |
| `sends_to` | The branches the branch sends changes to, as a list of names or patterns |
| `retires` | When the branch retires |

Each policy needs each line. The file needs a policy for the integration branch, one for each release branch it names, and one for the feature branches. The kit refuses a policy that still reads `<to be written by the team>`.

### Local File

`cm-local.toml` has the lines true on the lead's computer alone.

```toml
[clones]
"<repository>" = "<clone-folder>"

[manual]
atc-build = "<atc-build>"

[warehouse]
certificate = "<database-certificate>"

[kit]
wheels = "<wheel-folder>"

[workspaces]
<other-workspace> = "<other-workspace-folder>"
```

The `clones` section gives each repository's clone, as the `clone` line of its table does. The `manual` section is the Manual Section. The `certificate` line is the Certificate Line of the Warehouse Section.

The `wheels` line of the `kit` section is the wheel folder. The kit builds a workspace's environment from it, and `cm settings check` checks the installed wheels against it. The `workspaces` section names each other workspace folder of the lead's, under a short name. `cm settings check` reports the pin of each one. See Workspace Pin on [Workspaces](../Installation/Workspaces.md).

### Package Sections

A package installed beside cm-kit can add a section of its own to the app's file or to a repository's file. Its own manual names the section and its lines. With the package installed, the kit reads the section and checks it with the package's own rules, and names a fault as `Settings file:` or `cm-repository.toml of` the repository, then the fault. On a computer that lacks the package, the kit refuses the section as one it does not know. See Package Beside cm-kit on [Kits](../Installation/Kits.md).

### Line Placement

The kit refuses a line in the wrong file. The message names the line, such as `atc.requirements`, and the file it belongs in. Where a file has several such lines, the one refusal names each, one to a line. A format line that disagrees with the file's sections comes first, and the lines in the wrong file follow it. So one run of `cm settings check` shows each line to move.

| Message | Cause | Fix |
| --- | --- | --- |
| A line's name, then `belongs in cm-repository.toml, not settings.toml` | A repository's line is in the app's file | Move it to the repository's `cm-repository.toml`, and bring that file to the integration branch by a pull request. The kit reads it from there, not from your clone |
| A line's name, then `belongs in cm-local.toml, not settings.toml` | A line of the lead's computer is in the app's file | Move it to `cm-local.toml` |
| A line's name, such as `work_tracking.project`, then `belongs in the repositories section of settings.toml, one table per repository` | The app's file names one project or one repository for the whole file, as a single settings file does. In the app's file each repository's table gives its own project and integration branch | Take the line out. Give `project` and `integration_branch` in each repository's table under `repositories` |
| `Settings file names no settings.repository` | The app's file has a `repositories` section and no `settings` section, or the section leaves out its `repository` line | Add the `settings` section with the line `repository`, the settings repository's name. See Settings Section |
| A line's name, then `belongs in settings.toml, not cm-repository.toml of` and the repository | An app line, such as a reviewer group, is in a repository's file | Ask the lead to change the app's file |
| A line's name, then `belongs in settings.toml, not cm-local.toml` | An app line is in the local file | Move it to the app's file |
| `projects.<project> belongs in settings.toml, not cm-repository.toml of` and the repository | A project table is in a repository's file | Ask the lead to move it to the app's file |
| `cm-repository.toml of <repository> not read:`, then a reason | The server refused the token or did not answer | Check the token and the server |

## Workspace Section

The section name is `workspace`. Both lines are required.

| Line | Value |
| --- | --- |
| `name` | The workspace's name |
| `network` | The name of the network this workspace folder is on. The gate writes both names in its evidence file, and a transfer's reference starts with the network's name. |

## Work Tracking Section

The section name is `work_tracking`. The commands that read or write the server need it.

| Line | Value | Default |
| --- | --- | --- |
| `collection` | The address of the collection on Azure DevOps Server. It starts with `http://` or `https://` and runs as one unbroken string of characters. Where the collection's name has a space, write `%20` in its place | Required |
| `project` | The name of the project, with a single settings file. The split layout refuses the line, and gives each repository's project in its table under `repositories` | Required with a single settings file |
| `token_variable` | The name of the secret: Credential Manager keeps it as `cm-kit/` and this name, and a build passes it as a variable of this name | `CM_TOKEN` |
| `approved_state` | The work item state that means the product owner approved a change. An approval stands from the move into this state. Capital letters do not matter in the name | `Approved` |
| `withdrawn_states` | The states that end an approval when a change is moved to one. A move back to the state the change started in ends it too, by the kit's own rule | `["Removed"]` |
| `approvers` | The people who may approve a change, each by account, such as `SITE\pat.lee`, or by the name the server shows. With the line, a move into the approved state by another person does not count | Each person who can move the change into the approved state |
| `approver_group` | The group whose members may move a change into the approved state. `cm project setup` checks for a rule on each type a change can be that refuses the move by a person outside the group, and with `--write` adds the rule where the project has the group | `Product Owners` |
| `change_types` | The work item types that are changes. The rule walks up a pull request's linked work item and its parents to the first work item of one of these types, and a Bug with its Parent link blank is a change as well. A project whose changes are Change Request work items names `["Feature", "Change Request"]`, or `["Change Request"]` for a project that makes Change Requests alone | `["Feature"]` |
| `design_document_field` | The reference name of the Feature's field that names its design document, such as `Custom.DesignDocument`. With the line, the work item load reads the field, and `cm status design-documents` lists the Features whose field is blank. The collection has to have the field, or the work item load stops | The load skips the design document field |
| `story_points_field` | The reference name of the field that records a work item's story points. The work item load keeps its value for each revision of a type that has it, such as the User Story and the Bug, and the warehouse's metrics count it | `Microsoft.VSTS.Scheduling.StoryPoints` |
| `severity_field` | The reference name of the field that records a Bug's severity. The work item load keeps its value for each revision of a type that has it, so the warehouse can count Bugs by severity | `Microsoft.VSTS.Common.Severity` |
| `defect_types` | The work item types `cm status metrics` counts as defects in its defect rate, and the problem reports count as problems, beside the Features of category DR. A process that records its defects as another type names it, such as `["Bug", "Defect"]` | `["Bug"]` |
| `planned_increment_field` | The reference name of the Feature's field that names the program increment the Feature is planned for, The work item load keeps its value for each revision, and `cm status commitment` counts a Feature in the increment it names. A process whose Feature names the field another way gives its reference name | `Custom.PlannedProgramIncrement` |
| `cause_field` | The reference name of the field that records a problem's cause. The work item load keeps its value for each revision, and `cm status pareto` counts the problems by it | `Custom.Cause` |
| `board_priority_field` | The reference name of the field that records the priority the board gave a problem. The work item load keeps its value for each revision, and `cm status problems` lists it | `Custom.BoardPriority` |
| `found_in_release_field` | The reference name of the field that names the release a problem was found in. The work item load keeps its value for each revision, and the problem reports read it | `Custom.FoundInRelease` |
| `proposed_fix_field` | The reference name of the field that records the steps being taken to correct a problem. With the `svd` section, the work item load keeps its latest value, and the Software Version Description lists it beside each declared problem | `Microsoft.VSTS.CMMI.ProposedFix` |
| `workaround_field` | The reference name of the field that records how to recognize, avoid, or correct a problem until it is corrected. With the `svd` section, the work item load keeps its latest value, and the Software Version Description lists it beside each declared problem | `Custom.Workaround` |

Give each person on the `approvers` line by account, as the server names it, or by the name the work item's History tab shows. Capital letters do not matter. An account keeps counting a person's moves after the account is renamed. A name counts the moves the server recorded under that name. Write an account in single quotation marks, so TOML reads its backslash as it is.

```toml
[work_tracking]
approved_state = "Approved"
approvers = ['SITE\k.osei', "L. Park"]
```

## Work Tracking Increments Section

The section name is `work_tracking.increments`. It names each program increment, as a Feature's increment field names it, with the iteration path of the increment, as the server shows it. `cm status commitment` reads the increment's days and its iteration from it. The section is optional. For an increment the section leaves out, the report lists the Features committed to it, and reads each one as in the plan, since it lacks the iteration to compare with.

A line has the increment's name in quotation marks on the left, and its iteration path on the right. Write each backslash of the path twice, since a single backslash in quotation marks starts an escape in the file.

```toml
[work_tracking.increments]
"<increment>" = "<increment-iteration-path>"
```

## Code Section

The section name is `code`. The table says which commands need it.

| Commands | With the section left out |
| --- | --- |
| `cm record load code`, `cm record load tags`, `cm record load files` | Refused, with the absent line named |
| `cm change list` | Refused |
| `cm pipeline gate` | Refused |
| `cm pipeline link` | Refused |
| `cm pipeline audit` | Refused |
| `cm status reviews` | Refused |
| `cm status lines` | Refused |
| `cm release contents` | Refused |
| `cm release audit` | Refused |
| `cm excerpt check` | Refused |
| The `cm governance` commands, apart from `cm governance approvals` | Refused |
| `cm status changes`, `cm status approved`, `cm status planned` | They run, and the change status report shows 0 under `Commits` |
| `cm intake create` | It makes the Features alone |

| Line | Value | Default |
| --- | --- | --- |
| `repositories` | The section of the repositories' tables. See Code Repositories Section | Required for the commands above |
| `default` | The repository a command reads when `--repository` is left out, as a table under `code.repositories` names it | The one repository, where the section lists one. Required where it lists two or more |
| `team_lead_group` | The reviewer group whose member's approval `cm pipeline audit` names as the team lead's | `Team Leads` |
| `project_lead_group` | The reviewer group whose member's approval `cm pipeline audit` names as a project lead's | `Project Leads` |
| `report_period_days` | The longest report period the team allows, in days, as a whole number. `cm governance settle --report` refuses an end day further ahead | `90` |
| `tag_groups` | The groups whose members tag a release, as a list. `cm project setup` makes each group the project lacks and gives it `Read` and `Create tag` on each repository the settings file names | `["Build Engineers", "Configuration Management"]` |
| `unit_test_evidence` | The words a checked item of a pull request's definition of done names the unit test with, ignoring capitals | `unit test` |

The server names a group of a project in the form `[<project>]\Team Leads`. A `team_lead_group` or `project_lead_group` line matches that whole name, or the part after the backslash, ignoring capitals. So `Team Leads` matches `[<project>]\Team Leads`.

### One-Repository Form

A settings file written before the `code.repositories` tables names its one repository on lines of the `code` section itself. The kit still reads that form. A file that has a table under `code.repositories` refuses these lines, and says to give each in its repository's table. Write a new file with the tables. See Code Repositories Section.

| Line | Value | Default |
| --- | --- | --- |
| `repository` | The repository's name, as Repos on the server shows it | Required in this form |
| `integration_branch` | The branch pull requests complete into | Required in this form |
| `release_branch` | The repository's release branch | The integration branch alone |
| `clone` | The folder of the repository's clone | No clone |

In this form, the `policies` section names the repository's pipeline on its `build` line. See Policies Section.

## Code Repositories Section

The section name is `code.repositories`, in a settings file that leaves out the `repositories` section. With the split layout, the app's file refuses it, and each line goes where Settings File Tables on [Repositories](../Configuration/Repositories.md) puts it: the clone in `cm-local.toml`, and the pipeline, release branch, approvers, and area in the repository's `cm-repository.toml`. The section lists each of the team's repositories in a table of its own, with the same lines for each. The table's name is the repository's name, in quotation marks, as Repos on the server shows it. The section is required for the commands the Code Section table names.

```toml
[code]
default = "<default-repository>"

[code.repositories."<default-repository>"]
integration_branch = "<integration-branch>"
clone = "<clone-folder>"
build = "<pipeline>"

[code.repositories."<repository>"]
integration_branch = "<integration-branch>"
release_branch = "<release-branch>"
clone = "<clone-folder>"
build = "<pipeline>"
```

| Line | Value | Default |
| --- | --- | --- |
| `integration_branch` | The name of the branch pull requests complete into, as its short name, such as `DevMaster` | Required |
| `project` | The repository's project on the server, where it is another than the one on the `project` line of the `work_tracking` section. The loads and the reports read the repository there. `cm record start` writes the line for a clone of a repository in another project than the first clone's | The `work_tracking` section's project |
| `release_branch` | The branch final and maintenance releases are tagged on, as its short name, such as `main`. The code load reads its own commits and the pull requests into it, and the release audit judges a hotfix on it | The integration branch alone |
| `release_branches` | The repository's release branches, as a list, where it has more than one. Each item is a branch's name, or a name that ends in `*`, which fits each branch that starts with the text before it. A table has this line or `release_branch`, and not both | The `branching` section's `release_branches` line |
| `protected_branches` | The branches of the repository that take a change by pull request alone, as a list of the same two kinds of item. The release branches are protected whether listed or not | The `branching` section's `protected_branches` line |
| `clone` | The folder of a clone of the repository on this computer, such as `clone = "C:/work/<repository>"`, with forward slashes on Windows. A folder that does not start at a drive or at `/` is read from the workspace folder. With it, `cm record load files` reads the lines each commit added and removed in each file, which `cm status lines` counts. `cm release design-audit` reads the database scripts each commit of a release changed from it. The load fetches into the clone a commit it lacks, and leaves its branches and files as they were | The files load skips the repository's line counts |
| `build` | The name of the pipeline that validates the repository's pull requests, which the policy check looks for on its integration branch and `cm pipeline create` makes | Unset, and the policy check of the default repository stops with a message that names the line |
| `approvers` | The people who may approve a change for this repository, each by account or by the name the server shows, as a list in quotation marks. A change's approval counts on this repository's integration branch where one of them moved it into the approved state. The approval group stays the `work_tracking` section's `approver_group` line, since the server's rule is one for the project | The `work_tracking` section's `approvers` line |
| `atc` | `false` for a repository whose builds leave ATC out. Its pull requests then read `none` in the unit test audit's `ATC` column, and the audit passes that column, and its release status reads `not used` | `true` |
| `area` | The area path of the repository's work, as a work item's Area field shows it, the project's name then each level after a backslash. Write it in single quotation marks, as in `area = '<area-path>'`. With `--iteration`, `cm release audit` names a planned change that the repository's releases leave undelivered only where it is of that area or an area under it. `cm release problems` declares the problems of that area where `--area` is left out | The audit names such a change of each area, and the declaration has the whole project's problems |
| `release` | The release the integration branch's work is toward, such as `2.4.0`. `cm status lines --month` records it with the month | A month needs `--release` |
| `parent_branch` | The branch the repository's release branches are cut from. `cm status lines --release-end` counts a release's work from where its branch left this one | `master` |

Name each repository once. Two repositories may have integration branches of the same name, since the store keeps a branch's decisions under its repository. The kit treats two names that differ only in capital letters as one repository, where the letters that differ are A to Z. So `History` and `history` are one repository, and `ärger` and `Ärger` are two. The kit refuses a settings file that names a repository twice, and the message names it.

### Line Form

A settings file written before the tables names one repository on the `code` section's `repository`, `integration_branch`, `release_branch`, and `clone` lines, and each other one on a line of its name and its integration branch under `code.repositories`. Its pipelines are on the `policies` section's `build` line and in its `builds` section, `policies.builds`. The kit reads such a file as the same repositories, with the default repository the default. A file uses one form or the other, and the kit refuses a table beside the lines of that form.

### Removed Repository

When you delete a repository's table from the section, the store keeps the commits, pull requests, and tags the loads wrote for it, and the loads do not read it. The release audit refuses a tag of that repository. See Release Audit on [Releases](../User-Guide/cm-kit/Releases.md). A tag of a repository the settings file does not name, read on the same commit from a repository it names, is written under that repository's name. The load lists it neither under `Moved tags` nor under `New`. A repository whose name you retype with other capital letters keeps its rows, and the next load writes its name as the settings file spells it.

The table lists the commands that read commits, pull requests, or tags, with the repositories each reads.

| Command | Repositories it reads |
| --- | --- |
| `cm record load code`, `cm record load tags` | Each repository. A tag name two repositories have is refused, and the store stays as it was. A tag that moves from one repository to another is named under `Moved tags` |
| `cm change list` | Each repository, each under a line with its name and its integration branch. With `--repository <repository>`, the one named. Each list judges its commits by that repository's own pull requests, and the command exits 1 where any repository has a flagged commit |
| `cm change show` | The pull requests of each repository |
| `cm release list` | The tags in the store, those of a repository taken out of the section among them |
| `cm release contents` | The tags in the store, and the pull requests of each repository |
| `cm release audit` | The repository the release's tag is in. It judges the release on that repository's integration branch, by that repository's pull requests, with the branch's control day and accepted commits |
| `cm governance findings`, `cm governance assign`, and `cm governance accept` | The findings of the release audit, which judges the repository the release's tag is in |
| `cm record load files`, `cm status reviews`, `cm status lines` | The default repository, or with `--repository <repository>` the one named |
| `cm status changes` | The pull requests of each repository, counted for each change. The commits of each repository's integration branch, counted for each change and tied through that repository's own pull requests |
| `cm status requirements-trace`, `cm status matrix` | The tags of each repository, and the pull requests of each repository |
| `cm status unimplemented`, `cm status test-trace` | The commit the tag marks, from whichever repository the tag load read the tag, and the ATC runs of that commit |
| `cm status parents` | The latest ATC run of a branch of the default repository, or with `--repository`, of that repository. With a tag, the run of the tag's commit |
| `cm excerpt components` | The pull requests of each repository, and the files the files load read from the default repository's branch, or with `--repository` the one named |
| `cm excerpt check` | The tags and pull requests of each repository, and the files the files load read from the default repository's branch, or with `--repository` the one named |
| `cm pipeline link` | One repository: the one `--repository` names, else in a build the one the build checked out, else the default repository's |
| `cm pipeline audit` | The default repository. With `--repository <repository>`, the one named |
| `cm pipeline create` | The default repository. With `--repository <repository>`, the one named, whose pipeline its table's `build` line names |
| `cm pipeline policies` | Each repository, each on its own integration branch, with its own pipeline. The gate step is also read on each release branch and protected branch of its branching scheme |
| `cm pipeline template` | The default repository's branching scheme, for the branches under `trigger`. With `--repository <repository>`, the one named |
| `cm pipeline gate` | One repository, chosen as `cm pipeline link` chooses it. Its code load reads that repository's commits and pull requests alone, on its integration branch, its release branches, and its protected branches. With `--no-load`, it judges the one commit from that repository's rows in the store |
| `cm governance settled`, and `cm governance control` with the day left out | Each repository, each under a line with its name and its integration branch. With `--repository <repository>`, the one named |
| `cm governance control` with a day, `cm governance settle`, `cm governance decisions` | The default repository. With `--repository <repository>`, the one named, and its integration branch. A command that records a control change, an acceptance, or a decisions file reads one repository, so give `--repository` for each repository after the default |
| `cm release status` | The ATC result of the release's commit on the integration branch of the repository the release's tag is in |
| `cm release media` and `cm release scans` | The tag in the store, from whichever repository the tag load read it. They refuse a tag the store lacks |
| `cm release exception` and `cm release promote` | The tag in the store, as `cm release media` reads it |
| `cm release problems` | The tag in the store, and the `area` line of the tag's repository where `--area` is left out |
| `cm release verify` | It compares the copy with the media recorded under the tag's name, and leaves the store's tags unread |
| `cm document bundle` | The tag in the clone you give it, and the commit the tag marks in the store. It refuses a tag that marks another commit in the clone |

`cm intake create` makes its feature branch in the default repository.

### Decisions For Each Repository

The store keeps the governance decisions of a branch under its repository and the branch's name. The closed commits the code load keeps are kept the same way. So two repositories whose integration branches have one name keep their decisions apart.

The governance commands write the decisions for the default repository's integration branch, or with `--repository <repository>` for that repository's. `cm governance decisions` writes the repository's `cm-decisions.json` at the top of its clone, where `cm-local.toml` lists one. A pull request then brings it to the integration branch, and the repository's builds read it from there. See Decisions File on [Governance](../User-Guide/cm-kit/Governance.md). Until the decisions are written, the branch list and the release audit judge each commit of that repository by the rule alone. A commit brought outside an approved change reads a status that does not pass. See Branch List on [Reports](Reports.md).

## Branching Section

The section name is `branching`. With the split layout, it is in each repository's `cm-repository.toml`, and the app's file refuses it. It states the branching scheme: which branches are release branches, which are protected, and how a branch's name gives its work item. The section is optional. With the section left out, a repository's release branch is the one its `release_branch` line names, and a repository that leaves that line out has its integration branch alone.

```toml
[branching]
release_branches = ["test", "main", "release/*"]
protected_branches = ["main"]
work_item_in_branch = "-(?:fix|change)-([0-9]+)-"
```

| Line | Value | Default |
| --- | --- | --- |
| `release_branches` | The release branches of each repository, as a list. Each item is a branch's name, or a name that ends in `*`, which fits each branch that starts with the text before it. Capital letters matter, as they do in Git. An item that names or fits a repository's integration branch does not make that branch a release branch | The `release_branch` line of each repository |
| `protected_branches` | The branches that take a change by pull request alone, as a list of the same two kinds of item. The release branches are protected whether listed or not. The gate covers a protected branch as it covers the integration branch | The release branches |
| `work_item_in_branch` | A pattern that finds a work item's number inside a branch's name, with one pair of round brackets around the number. The example finds `8103` in a branch named `2.4-fix-8103-jdoe` | A branch names a work item when its whole name is the number |

A repository's own table can state `release_branches` and `protected_branches` of its own, and those take the place of this section's lines for that repository. The pattern is one for the project.

The kit reads the scheme in these places.

| Command | What the scheme changes |
| --- | --- |
| `cm record load code` | It reads the commits and the pull requests of each release branch. For an item that ends in `*` it reads each branch of the server the item fits, and its report has the line `release branch fitting`, the item, and `0` for an item whose pattern matches 0 of the server's branches. A branch named outright that a repository lacks gets the same line, and the load goes on |
| `cm release audit` | It judges a release on the integration branch and on each release branch. A commit on another branch reads `off branch` |
| `cm release status` | The `Branch` row names the branch the tag's commit is on, and whether the scheme has it as a release branch |
| `cm pipeline policies` | It checks each protected branch for the reviewer count and the work item link, and `--write` adds them |
| `cm pipeline link` | It links a pull request to the work item its branch's name gives |

A pull request into a release branch from the integration branch, or from another release branch, is a promotion. It brings changes made elsewhere, so its links are left out of a release's contents. A pull request into a release branch from any other branch is a hotfix.

## Tracked Files Section

The section name is `tracked_files`. It says which files are the product's source, so `cm status lines` counts their lines alone: the lines a release changed, and with `--current` the lines there now. The section is optional, and that report alone reads it and needs it. The report reads it each time it runs, so a change to the section changes the next report straight away, before a load.

```toml
[tracked_files]
folders = ["<source-folder>"]
generated = ["<generated-pattern>"]

[tracked_files.languages]
"<language>" = ["<extension>"]
```

| Line | Value |
| --- | --- |
| `folders` | The folders with the product's source in them, from the top of the repository, such as `src` |
| `generated` | The name patterns of files a tool generates, which the report counts apart. A pattern names a file whose name ends with it, where a `*` stands for any text, so `.com.co*.1.ada` names `orders.com.co7.1.ada`, and `*.*.cs` names each C# file with more than one dot in its name, such as `Form1.Designer.cs` and `Orders.g.cs`, and not `Orders.cs` |
| A line under `tracked_files.languages` | A language's name on the left, and its file extensions on the right, each with its dot, such as `"Python" = [".py"]`. An extension can have more than one dot, and the longest one a name ends with decides its language, so `"Ada spec" = [".1.ada"]` and `"Ada body" = [".2.ada"]` count apart from a language that lists `.ada` |

The report puts each file a commit changed in one of these classes.

| Class | The file |
| --- | --- |
| `outside` | Lies outside the folders |
| `generated` | Is under a folder, and a generated pattern names it |
| `untracked` | Is under a folder, and no language lists an extension its name ends with |
| `source` | Is under a folder, and a language lists an extension its name ends with. The report counts its lines under that language |

A pattern reads the file's name alone, so a dot in a folder's name, as in `My.App/Program.cs`, does not make it generated. `*.*.cs` also leaves out a file a person wrote with a dot in its name, such as `Orders.Service.cs`. Where the repository has such files, name the generated ones by their endings in place of it, such as `["*.Designer.cs", "*.g.cs"]`.

The kit compares paths, names, and extensions ignoring capitals. It reads a folder written as `./src` or `/src` as `src`, and refuses a blank folder, and an extension that lacks its leading dot. A file kept in Git Large File Storage is counted by the lines of its pointer file, which is the file Git keeps.

## Policies Section

The section name is `policies`. It states the branch policies the server has to apply to the integration branch of each repository the settings file names. The policy check compares them with the policies on the server, and with `--write` adds the ones the branch lacks. The section is optional, and only the policy check reads it.

The kit relies on a minimum number of reviewers, on linked work items, on the build that validates pull requests, and on votes reset on a push. A line of them that the section leaves out takes the value in the `Default` column. Each repository's pipeline is on the `build` line of its table under `code.repositories`. See Code Repositories Section. The merge types and the required reviewers are the team's own, and the check reads them only where a line states them. [Server Requirements](Server-Requirements.md) says what each policy does.

```toml
[policies]
```

| Line | Value | Default |
| --- | --- | --- |
| `minimum_approver_count` | The least count of reviewers who approve, a whole number | `1` |
| `creator_vote_counts` | Whether the vote of the person who opened the pull request counts, `true` or `false`, for the minimum number of reviewers and for each required reviewer group | `false` |
| `reset_on_source_push` | Whether a push to the pull request clears the votes, `true` or `false` | `true` |
| `block_last_pusher_vote` | Whether the person who pushed last is kept from approving, `true` or `false` | `true` |
| `allow_squash` | Whether a squash merge is allowed, `true` or `false` | Not checked |
| `allow_no_fast_forward` | Whether a merge that keeps the branch's commits is allowed, `true` or `false` | Not checked |
| `allow_rebase` | Whether a rebase with a fast forward is allowed, `true` or `false` | Not checked |
| `allow_rebase_merge` | Whether a rebase with a merge commit is allowed, `true` or `false` | Not checked |
| `build` | In the One-Repository Form of the Code Section alone, the name of the pipeline that validates the repository's pull requests. A file with tables under `code.repositories` refuses it | Not checked |

The check reads the policy Work items linked to each pull request whenever the section is there, from the section alone.

The section states one set of policies, and the check compares each repository the settings file lists with it, each with the pipeline its own `build` line names.

The check's `Detail` column names a setting as the server names it. The server runs the words of the line together, each word after the first with a capital, such as `creatorVoteCounts` for `creator_vote_counts` and `filenamePatterns` for `filename_patterns`.

Each required reviewer group goes in a `[[policies.required_reviewers]]` section of its own, below the `policies` section's lines. `group` names the group, matched as the `code` section's `team_lead_group` line is matched. `filename_patterns` lists the paths the group reviews, where it reviews some paths alone, as the server's Required reviewers policy gives them.

```toml
[[policies.required_reviewers]]
group = "<group>"

[[policies.required_reviewers]]
group = "<group>"
filename_patterns = ["<reviewed-path>"]
```

A required reviewer can have a `branches` line, a list of protected branches as the branching scheme names them. The group is then a required reviewer on those branches alone. To keep the group on the integration branch too, name that branch on the line and on the `protected_branches` line. This is how the build engineers are made the ones who approve a pull request into a release branch.

```toml
[[policies.required_reviewers]]
group = "<group>"
branches = ["main", "release/*"]
```

The chief engineer's group is a required reviewer of the decisions file a build reads, so a pull request that changes it completes only with that group's vote:

```toml
[[policies.required_reviewers]]
group = "<decision-group>"
filename_patterns = ["/cm-decisions.json"]
```

## Intake Section

The section name is `intake`. The intake commands read it.

| Line | Value | Default |
| --- | --- | --- |
| `export_type` | The value of a document's `Type` field that marks it as a change request | Required |
| `number_field` | The name of the export field with the change request's number | Required |
| `reference_field` | The name of the export field with the requirement the change request is filed against | Required |
| `category_field` | The name of the export field with the change request's type, its CR Type. With the `intake.categories` section, the conversion maps the value to `ER` or `DR`. With that section left out, map the field in the `intake.fields` section, which is where the conversion keeps its value, and the traceability matrix shows the value in its `Category` column | The `Category` column is blank |
| `feature_type` | The work item type `cm intake create` makes. The rule reads a change request made as another type as a change only where the `work_tracking` section's `change_types` line names that type | `Feature` |

## Intake Fields Section

The section name is `intake.fields`. A line maps one export field to one field on the Feature. The name on the left is the export field's name in quotation marks, and the value is the reference name of the server field.

```toml
[intake.fields]
"Number" = "Custom.ChangeRequestNumber"
"Category" = "Custom.ChangeRequestCategory"
```

`cm intake create` needs a line for the export field that `number_field` names. It uses that server field to find a Feature that has the number.

`cm intake convert` keeps, with each change request, the value of each export field the section names. `cm intake create` then writes each kept value to the server field on the line, when it makes the Feature. So write the section before you convert, and convert again after a change to it.

The person who set up the Feature's fields on the server decides which server field receives an export field. `cm record fields Feature` lists the Feature's fields, each with the name the form shows and its reference name, and the reference name is the value for the line. Field Reference Names on [Change Requests](../User-Guide/cm-kit/Change-Requests.md) shows the lookup.

`cm intake create` reads the Feature type's fields from the server before it makes a Feature, on a dry run and on a real run. It stops, with exit code 2, where the value on a line is not the reference name of a field on that type. It stops before making a Feature, and the store is as it was before the command. Its message starts `Settings file intake.fields` and names the line and the value.

| A wrong name on a line | What the kit shows |
| --- | --- |
| The value is a field's name as the Feature's form shows it | The line, then `is the name the Feature form shows; type the reference name` and the reference name to type |
| The value is a reference name the Feature type lacks | The line, then `the Feature type has no field with the reference name` and the value |
| The value has other capital letters than the reference name on the server | The line, then `the server spells the reference name` and the name as the server spells it |
| The name on the left is not a field of the document | The line of the create report ends `absent fields`, then the name. The kit makes the Feature, with that field left blank |

## Intake Categories Section

The section name is `intake.categories`. It maps each CR Type to the change request's category, `ER` for an enhancement request and `DR` for a discrepancy report. The CR Type is the value of the export field the `intake` section's `category_field` line names, so that line is needed too. The section is optional. With the section left out, the conversion leaves the category blank, and the traceability matrix shows the CR Type itself.

```toml
[intake.categories]
"ER Perfective" = "ER"
"ER Adaptive" = "ER"
"New Requirement" = "ER"
"DR Preventative" = "DR"
```

A line has a CR Type in quotation marks on the left, and `"ER"` or `"DR"` on the right. The kit matches a CR Type ignoring capitals, and takes `er` or `dr` on the right as `ER` or `DR`. The kit treats the section's heading with 0 lines under it as a section left out. With lines in the section, the conversion skips a change request whose CR Type the lines leave out, and names it, and `cm intake create` skips a change request whose category is blank. A change request converted before its CR Type had a line stays in the store with its category blank until the line is added and the export is converted again. After you add the section, convert the export again before `cm intake create`.

## Document Section

The section name is `document`. It names the contract the work is under, so that the reports of deliverables list that contract's unless you ask for another. `cm document deliveries` and `cm status evidence` read it. With the section left out, those reports list every contract. A submission gets its contract from the CDRL list, or from the submissions sheet's `Contract` column, so load the CDRL list before you name a contract here. A submission whose contract is blank is listed only with `--contract all`.

| Line | Value |
| --- | --- |
| `contract` | The contract number, as the `Contract` column of the CDRL sheet gives it. The reports match it ignoring capitals and outer spaces |

```toml
[document]
contract = "<contract>"
```

## Service Section

The section name is `service`. `cm service requests` needs the `request_type`, `change_type`, and `service_field` lines, and the work item load reads the fields that `service_field` and `change_field` name.

| Line | Value |
| --- | --- |
| `request_type` | The work item type you use for a service request. Capital letters do not matter in a type's name |
| `change_type` | The work item type you use for a change to a service. The kit reads its approval from the state the `approved_state` line names, so the type needs that state. The kit reads a work item of the type as a service change where its service field is filled |
| `service_field` | The reference name of the work item field that names the service, such as `Custom.Service` |
| `change_field` | The reference name of the field that names the service on a service change, where that type uses another field than the request type does. This line is optional. With it left out, the kit reads `service_field` on both types |
| `board` | The change board's members, each by account or by the name the server shows. This line is optional. With it, the kit flags a service change that a person off the line moved into the approved state. Where a process rule limits that move to the product owners' group, put the board's members in that group too, so they make the move themselves. See Approved State on [Server Requirements](Server-Requirements.md). |

For a project that keeps its requests and changes in types it already has, choose among those types, and tell the project administrator which you chose. The table gives the choice for each line.

| Line | Choose |
| --- | --- |
| `request_type` | A type the team keeps for requests alone, such as `Issue` |
| `change_type` | A type with the approved state, which is `Feature` or `Bug` on a project whose other types lack it. A work item of that type is a service change where its service field is filled, and other work of that type is not listed |
| `service_field` | A field on the form of both types, such as `System.Tags`. A person can fill a field in the browser only where it is on the type's form |

A service change made as a Bug needs a parent, such as an Epic the team keeps for its shared services. The rule reads a Bug with its Parent link blank as a change to the product, and the change status report lists it. See Change Rule on [Concepts](../User-Guide/cm-kit/Concepts.md).

```toml
[service]
request_type = "Service Request"
change_type = "Service Change"
service_field = "Custom.Service"
board = ["K. Osei", "L. Park"]
```

## Release Section

The section name is `release`. `cm release status` reads it.

| Line | Value |
| --- | --- |
| `blocking_categories` | The categories of the scans sheet that stop a release, as the sheet names them. With the line left out, a finding in each category of the sheet stops a release |
| `blocking_levels` | The levels of a SARIF file's results that stop a release: `error`, `warning`, `note`, or `none`. With the line left out, a result of each level stops a release |

```toml
[release]
blocking_categories = ["I", "II"]
blocking_levels = ["error"]
```

## Release Types Section

The section name is `release.types`. A line gives a release type's name in quotation marks and a pattern for the tag names of that type. The pattern is a regular expression, and it has to fit a tag's whole name. Where two patterns fit, the line nearer the top decides.

```toml
[release.types]
"Engineering" = "Release-.*-ER-B[0-9]+"
"Maintenance" = "Release-[0-9]+[.][0-9]+[.][1-9][0-9]*-FR-B[0-9]+"
"Formal" = "Release-.*-FR-B[0-9]+"
```

With the section left out, `cm release list` shows a blank type for the tags.

## SVD Section

The section name is `svd`. `cm release svd` reads it to write a release's Software Version Description. See Software Version Description on [Release Delivery](../User-Guide/cm-kit/Release-Delivery.md). With the section, the work item load reads the fields that the `work_tracking` section's `proposed_fix_field` and `workaround_field` lines name, and `cm project setup` adds both to the Bug and to each type a change can be. The `proposed_fix_field` and `workaround_field` lines stay in the `work_tracking` section.

| Line | Value | Default |
| --- | --- | --- |
| `sections_folder` | The folder of the section files, under the workspace folder or as a full path. [Release Files](Release-Files.md) gives each file's name under Section Files | Required |
| `title` | The document's title, on its first line | `Software Version Description` |
| `system` | The system's name, on the title page and in the first sentence of section 1.1 | Required |
| `markings` | The markings the program's documents have on their title page, such as a distribution or handling notice | The title page leaves out the markings row |
| `prepared_for` | The organization the document is prepared for, on the title page | Required |
| `prepared_by` | The organization that prepared the document, on the title page | Required |
| `distribution` | The distribution statement, on the title page | Required |
| `fields` | The values the document needs beyond those every description needs, as the release values sheet names them, such as `["LUM_Version"]`. The command names each one the sheet lacks for the release and stops before writing the document. Every value of the sheet is listed in section 1.1, whether this line names it or not. Every description needs `DocNumber`, `DocDate`, `Version`, `DeliveryOrder`, `CDRL`, `Contract`, `DiskDate`, and `SVD Rev`, the revision on the title page | The values every description needs, alone |
| `tailored_out` | The numbers of the sections the program's contract tailors out, such as `["3.4"]`. Each reads `This paragraph has been tailored out.`, which the kit writes in place of a file | Each section of the description is written |

```toml
[svd]
sections_folder = "svd"
system = "Mission Planning"
prepared_for = "The program office"
prepared_by = "The software team"
distribution = "Distribution A. Approved for public release."
fields = ["LUM_Version"]
tailored_out = ["3.4"]
```

## ATC Section

The section name is `atc`. A workspace that runs ATC needs it, and ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md) gives the steps.

| Line | Value |
| --- | --- |
| `evidence_store` | The folder ATC's store step keeps each run in. `cm pipeline collect` and `cm pipeline runs --verify` read it. With the line, the unit test audit and the release status show ATC's results. A relative path, such as `atc-evidence`, is read from the workspace folder. The collect reads the runs of the `project` line's project under it. ATC Runs on [Change Control](../User-Guide/cm-kit/Change-Control.md) says how to choose the folder, under Choose The Evidence Store |
| `requirements` | The folder ATC writes its requirement files to. With the line, `cm intake list` has the `Requirement file` column and looks for the files in this folder. With the split layout, the line is in the repository's `cm-repository.toml`, and the app's file refuses it |
| `requirement_field` | The reference name of the work item field that names a work item's requirements, as ATC spells them, divided by commas or semicolons. The work item load reads the field, and the requirements trace and the matrix read a change's requirements from it. `cm record fields` lists a work item type's fields |
| `sources_folders` | The folders the build agents check the repository out to, as a list. ATC writes a source file's path as it was on the build agent. The collect keeps the part below the first of these folders the path starts with, so the same file reads the same from one build to the next. Windows Agent Folders below says how to write a Windows folder |
| `specifications` | A section of its own, `atc.specifications`. A line names a specification and gives the prefixes a parent of that specification starts with in ATC's requirement files. The kit puts a parent under the specification with the longest prefix it starts with, and ignores capitals. `cm status parents` has a table for each specification named here, and lists the parents whose prefixes the section leaves out in a table of their own |
| `minimum_gates` | The ATC gate types each repository that runs ATC has in the `quality_gates` section of its `atc_config.yaml`, as a list, such as `["TESTS_PASSING_PERCENT"]`. `cm settings check` reads each repository's file from its integration branch, and names a repository that lacks one. A repository may add gates |

```toml
[atc]
evidence_store = "atc-evidence"
requirements = "requirements"
requirement_field = "Custom.Requirements"
sources_folders = ["/project", "/agent/_work/4/s"]

[atc.specifications]
"SPEC-110" = ["spec110"]
"SPEC-205" = ["spec205"]
```

After a prefix, a parent has a dash, a space, or a full stop and then the paragraph, as in `spec110-3-2-1`. [Trace Reports](../User-Guide/cm-kit/Trace-Reports.md) uses these lines.

A section's name is in the file once. To add a line to a section the file has, open the file in a text editor and put the line under the section's other lines. The kit refuses a file that names a section twice.

The collect reads `sources_folders` and the specifications when it loads a run's evidence, and it loads a run once. After a change to either, `cm pipeline collect --reload` reads the stored runs again. The work item load reads `requirement_field`, so after a change to that line run `cm record load work-items` again.

### Windows Agent Folders

A build agent on Windows checks the repository out to a folder such as `C:\agent\_work\1\s`, and ATC writes each source file's path with that folder in front. Write the folder on the `sources_folders` line with forward slashes, or with its backslashes in single quotation marks.

```toml
sources_folders = ["C:/agent/_work/1/s", 'D:\agent\_work\2\s']
```

The kit reads a backslash and a forward slash as the same divider, in the folder and in the path ATC wrote. So a folder written with forward slashes fits a path ATC wrote with backslashes. The kit reads a folder with a slash at its end as the same folder.

Capitals count. A folder written `c:/agent` does not fit a path ATC wrote as `C:\agent`, so write the drive letter and each folder name with ATC's capitals.

A path fits a folder when the path starts with the folder and a divider. The kit uses the first folder on the line that fits. The collect's report counts the paths outside each folder on its `Source paths not made relative` line, and gives the count alone. [Trace Reports](../User-Guide/cm-kit/Trace-Reports.md) shows how to list the paths as ATC wrote them.

A relative path, one that starts with a folder's name, stays as it is.

## Warehouse Section

The section name is `warehouse`. The `cm warehouse` commands need it, and they alone read it. It names the SQL Server, the CM database whose CM tables the dimensions read, and how the kit signs in. Warehouse Settings on [Warehouse](../Configuration/Warehouse.md) adds it, and the later steps of that page use it.

| Line | Value | Default |
| --- | --- | --- |
| `server` | The SQL Server's name, as the network finds it | Required |
| `port` | The port SQL Server listens on, a number from 1 to 65535 | `1433` |
| `cm_database` | The name of the CM database, where the CMDB module keeps the CM tables | Required |
| `database` | The name of the database the warehouse's tables go in, on the same server | The CM database |
| `schema` | The schema the warehouse's tables go in | `wh` |
| `rebuildable` | `true` where `cm warehouse tables drop` may drop the warehouse's tables, because every row of them comes from the loads | `false` |
| `rebuild_user` | The login `cm warehouse tables drop` signs in as for its drop, with `sql`. It is a login set up for rebuilds, with the right to drop the warehouse's tables | The `user` line |
| `rebuild_password_variable` | The name of the secret: Credential Manager keeps it as `cm-kit/` and this name, and a build passes it as a variable of this name | `CM_WAREHOUSE_REBUILD_PASSWORD` |
| `authentication` | How the kit signs in to SQL Server. The value is `sql` or `windows` | `sql` |
| `user` | The SQL login the kit signs in as, with `sql` | Required for `sql` |
| `password_variable` | The name of the secret: Credential Manager keeps it as `cm-kit/` and this name, and a build passes it as a variable of this name | `CM_WAREHOUSE_PASSWORD` |
| `certificate` | The file of the certificate of the authority that signed the SQL Server's certificate, such as your company's root certificate, in Base-64 form. With the line, the kit encrypts the connection and checks the server's certificate. A path that does not start at a drive or at `/` is read from the workspace folder | The kit opens the connection unencrypted |

The two ways of signing in suit two kinds of computer.

| `authentication` | Signs in as | Use it on |
| --- | --- | --- |
| `sql` | A SQL login that SQL Server itself keeps, with the password from the variable | A server that accepts SQL logins, such as a test server |
| `windows` | The Windows account the kit runs as, signed in by Windows alone | A Windows computer whose account has a login on the server, including a build agent that runs as that account |

Where the warehouse and the CM tables are in one database, leave out `database`. With `authentication = "windows"`, the kit signs in as the Windows account it runs as.

```toml
[warehouse]
server = "<sql-server>"
cm_database = "<cm-database>"
authentication = "windows"
```

With `authentication = "sql"`, the kit signs in with a SQL login. `<sql-user>` is the SQL login's name. The `password_variable` line is needed only where the password is in a variable other than `CM_WAREHOUSE_PASSWORD`.

```toml
[warehouse]
server = "<sql-server>"
cm_database = "<cm-database>"
authentication = "sql"
user = "<sql-user>"
password_variable = "<password-variable>"
```

### Certificate Line

Add the `certificate` line where the SQL Server asks for an encrypted connection, as a company's server often does. The line works with either way of signing in. `<database-certificate>` is the file of your company's root certificate. See Server Certificate on [CM Tables](../Configuration/CM-Tables.md).

```toml
[warehouse]
server = "<sql-server>"
cm_database = "<cm-database>"
authentication = "windows"
certificate = "<database-certificate>"
```

With the line, the kit checks that the `server` line is the name on the server's certificate. Write the server's full name, such as `sql01.example.com`, as the certificate names it. An address or a short name is refused, even when the network finds the server by it.

## Designs Section

The section name is `designs`, then a dot and the name you give the database, as `designs.<database>`. Each database whose design the kit reads has a section of its own. The `cm release design`, `design-check`, and `design-audit` commands read it. It names the SQL Server the database's design database and delivered database are on, the two databases, and how the kit signs in. The DBA group gives the lead the server, its port, and the two database names. See DBA Group on [Roles](../Introduction/Roles.md). Both databases are on the one server. The section names the server by its host and port alone, so a named instance such as `SQLEXPRESS` has to listen on a fixed port, which goes on the `port` line. Design Comparison on [Database Designs](../User-Guide/cm-kit/Database-Designs.md) gives the steps that use it.

| Line | Value | Default |
| --- | --- | --- |
| `server` | The SQL Server's name, as the network finds it | Required |
| `port` | The port SQL Server listens on, a number from 1 to 65535 | `1433` |
| `designed` | The name of the design database, the one the Database Design Description is built from | Required |
| `delivered` | The name of the delivered database, the one the release's scripts build | Required |
| `folders` | The folders of the repository the database's scripts are in, from the top of the repository, as a list such as `["<scripts-folder>"]`. They are the folders the DBA group's `filename_patterns` cover, written as the pattern with its leading slash and its `/*` taken off. The lead chooses each folder and gives it to the project administrator for the policy. See Database Change on [Development](../User-Guide/cm-kit/Development.md). A leading slash or `./` and a backslash are read as the same folder, and a blank folder is refused. `cm release design-audit` reads the files under them whose names end `.sql` | Required for `cm release design-audit` |
| `authentication` | How the kit signs in to SQL Server. The value is `sql` or `windows`, as in the Warehouse Section | `sql` |
| `user` | The SQL login the kit signs in as, with `sql` | Required for `sql` |
| `password_variable` | The name of the secret: Credential Manager keeps it as `cm-kit/` and this name, and a build passes it as a variable of this name | `CM_DESIGN_PASSWORD` |
| `certificate` | The file of the certificate of the authority that signed the SQL Server's certificate, as in the Warehouse Section | The kit opens the connection unencrypted |

```toml
[designs.<database>]
server = "<design-server>"
designed = "<design-database>"
delivered = "<delivered-database>"
user = "<sql-user>"
password_variable = "<password-variable>"
folders = ["<scripts-folder>"]
```

The `password_variable` line may name the warehouse's variable where the login is the same.

## Manual Section

The section name is `manual`. `cm record manual` reads it. A line gives a placeholder's name, with its angle brackets taken off, and the value to show in its place. With the settings split among files, the section is in `cm-local.toml`, and the kit refuses it in the app's `settings.toml`. With a single settings file, it is in `settings.toml`.

A line is for a folder kept outside the default folder layout, or a value that this section alone states. A line wins over the value the kit reads, so a line that repeats such a value keeps the line's value in the filled manual after the setting changes. See Missing Values on [Filled Manuals](../Installation/Filled-Manuals.md).

The kit writes a Windows path the Git Bash way in a Bash block. A `manual.bash` section gives a value for Bash commands where that converted path is not right. A `manual.powershell` section gives one for PowerShell commands, for a Linux computer whose paths a PowerShell block cannot take.

```toml
[manual]
atc-build = "<atc-build>"
atc-wheel-folder = "C:\\work\\atc-wheels"
```

## Output Section

The section name is `output`. The folder is a name or a path under the workspace folder. The showed pipeline definition publishes `output/evidence`, so a settings file used in a build keeps the default, or the path in the definition's publish step is changed with it.

| Line | Value | Default |
| --- | --- | --- |
| `folder` | The name of the output folder under the workspace folder | `output` |

The kit writes each kind of file into a folder of its own under the output folder. `cm warehouse tables script` writes the warehouse's script into `output/scripts`, as `<warehouse-database>-<schema>.sql`, where `<schema>` is the warehouse's schema.
