# Full Settings File

Build your whole `settings.toml` from this page. Copy the block, fill in your values, and set the sections you need. This is the configuration management lead's work.

Each section of the block opens with a comment. To learn what a line does, look up that comment's name on [Settings File](Settings-File.md). To choose between a single settings file and the split layout, see Settings Layouts on [Concepts](../User-Guide/cm-kit/Concepts.md).

## Single Settings File

1. Copy the block under these steps into `settings.toml` in your workspace folder.

2. Replace each name in angle brackets with your own value. Your filled manual has your values there already.

3. Leave a line that starts with `#` as it is, unless you want to change it. The kit skips that line and uses its default.

4. To set such a line, delete the `#` and the space after it. Then change the value.

5. To set an optional section, delete the `#` before its name in square brackets. Do the same for each line you set under it.

6. Keep the form of each value. Text stays in quotation marks. Write a Windows path with forward slashes.

7. Check the file. See Check.

The kit refuses a section or a line it does not know, and names it. So a slip of the hand in a name stops the next command.

```toml
format = 1

# ---------------------------------------------------------------------------
# Workspace Section. Both lines are required.
# ---------------------------------------------------------------------------
[workspace]
# The workspace's name. The kit writes it in each evidence file.
name = "<workspace-name>"
# A short name for the network this folder is on, such as alpha or bravo.
network = "<network>"

# ---------------------------------------------------------------------------
# Work Tracking Section. Each command that reads or writes the server needs it.
# ---------------------------------------------------------------------------
[work_tracking]
# Required. The collection's address. Write %20 for a space in its name.
collection = "<collection>"
# Required. The project's name on the server, with its space where it has one.
project = "<project>"
# The name the token is kept under in Credential Manager, after cm-kit/.
# token_variable = "CM_TOKEN"
# The work item state that means the product owner approved a change.
# approved_state = "Approved"
# The states that end an approval when a change is moved to one.
# withdrawn_states = ["Removed"]
# The people who may approve a change, by account or by the name the server shows.
# Left out, each person who can move a change into the approved state counts.
# approvers = ['SITE\pat.lee', "L. Park"]
# The group whose members may move a change into the approved state.
# approver_group = "Product Owners"
# The work item types that are changes.
# change_types = ["Feature"]
# The work item types counted as defects and as problems.
# defect_types = ["Bug"]
# The Feature's field that names its design document. Left out, the load skips it.
# design_document_field = "Custom.DesignDocument"
# The field with a work item's story points.
# story_points_field = "Microsoft.VSTS.Scheduling.StoryPoints"
# The field with a Bug's severity.
# severity_field = "Microsoft.VSTS.Common.Severity"
# The Feature's field that names the program increment it is planned for.
# planned_increment_field = "Custom.PlannedProgramIncrement"
# The field with a problem's cause.
# cause_field = "Custom.Cause"
# The field with the priority the board gave a problem.
# board_priority_field = "Custom.BoardPriority"
# The field that names the release a problem was found in.
# found_in_release_field = "Custom.FoundInRelease"
# The field with the steps being taken to correct a problem.
# proposed_fix_field = "Microsoft.VSTS.CMMI.ProposedFix"
# The field that says how to live with a problem until it is corrected.
# workaround_field = "Custom.Workaround"

# Work Tracking Increments Section. A program increment's name on the left, as the
# Feature's field has it, and the increment's iteration path on the right.
# [work_tracking.increments]
# "<increment>" = '<increment-iteration-path>'

# ---------------------------------------------------------------------------
# Code Section. The loads, the branch list, the gate, and the audits need it.
# ---------------------------------------------------------------------------
[code]
# The repository a command reads when --repository is left out.
# Required where the file has two or more repository tables.
default = "<default-repository>"
# The reviewer group whose member's approval counts as the team lead's.
# team_lead_group = "Team Leads"
# The reviewer group whose member's approval counts as a project lead's.
# project_lead_group = "Project Leads"
# The groups whose members tag a release.
# tag_groups = ["Build Engineers", "Configuration Management"]
# The longest report period the team allows, in days.
# report_period_days = 90
# The words a pull request's checklist names the unit test with.
# unit_test_evidence = "unit test"

# Code Repositories Section. A table for each repository, named for the repository.
[code.repositories."<default-repository>"]
# Required. The branch pull requests complete into.
integration_branch = "<integration-branch>"
# The folder of the repository's clone on this computer.
# clone = "<clone-folder>"
# The pipeline that validates the repository's pull requests.
# build = "<pipeline>"
# The branch final and maintenance releases are tagged on.
# release_branch = "<release-branch>"
# The release branches as a list, where the repository has more than one.
# release_branches = ["main", "release/*"]  # in place of release_branch
# The branches that take a change by pull request alone.
# protected_branches = ["main"]
# The people who may approve a change for this repository alone.
# approvers = ['SITE\pat.lee']
# Set it to false for a repository whose builds leave ATC out.
# atc = true
# The area path of the repository's work, in single quotation marks.
# area = '<area-path>'
# The release the integration branch's work is toward.
# release = "2.4.0"
# The branch the repository's release branches are cut from.
# parent_branch = "master"

# A second repository. Copy this table for each other repository.
[code.repositories."<repository>"]
# The repository's project, where it is another project than the one above.
# project = "<other-project>"
integration_branch = "<integration-branch>"
# clone = "<clone-folder>"

# ---------------------------------------------------------------------------
# Branching Section. The branching scheme of each repository.
# ---------------------------------------------------------------------------
# [branching]
# The release branches, each a name, or a name that ends in * for each branch that starts so.
# release_branches = ["test", "main", "release/*"]
# The branches that take a change by pull request alone, beside the release branches.
# protected_branches = ["main"]
# A pattern that finds a work item's number inside a branch's name.
# work_item_in_branch = "-(?:fix|change)-([0-9]+)-"

# ---------------------------------------------------------------------------
# Tracked Files Section. The files that are the product's source, for cm status lines.
# ---------------------------------------------------------------------------
# [tracked_files]
# The folders with the product's source, from the top of the repository.
# folders = ["<source-folder>"]
# The name patterns of files a tool generates, which the report counts apart.
# generated = ["<generated-pattern>"]

# A language on the left, and its file extensions on the right, each with its dot, such as ".py".
# [tracked_files.languages]
# "<language>" = ["<extension>"]

# ---------------------------------------------------------------------------
# Policies Section. The branch policies each integration branch has to have.
# cm pipeline policies checks them, and with --write adds the ones the branch lacks.
# ---------------------------------------------------------------------------
# [policies]
# The least count of reviewers who approve.
# minimum_approver_count = 1
# Whether the vote of the person who opened the pull request counts.
# creator_vote_counts = false
# Whether a push to the pull request clears the votes.
# reset_on_source_push = true
# Whether the person who pushed last is kept from approving.
# block_last_pusher_vote = true
# Whether each kind of merge is allowed. Left out, that kind is not checked.
# allow_squash = true
# allow_no_fast_forward = false
# allow_rebase = false
# allow_rebase_merge = false

# A group whose member has to approve. Copy the two lines for each group.
# [[policies.required_reviewers]]
# group = "<group>"

# ---------------------------------------------------------------------------
# Intake Section. The intake commands read it. Its first three lines are required.
# ---------------------------------------------------------------------------
# [intake]
# The value of a document's Type field that marks it as a change request.
# export_type = "Change Request"
# The export field with the change request's number.
# number_field = "Formal Number"
# The export field with the requirement the change request is filed against.
# reference_field = "Requirement"
# The export field with the change request's type.
# category_field = "CR Type"
# The work item type cm intake create makes.
# feature_type = "Feature"

# Intake Fields Section. An export field on the left, and the Feature's field on the right.
# [intake.fields]
# "Number" = "Custom.ChangeRequestNumber"

# Intake Categories Section. A change request's type on the left, and ER or DR on the right.
# [intake.categories]
# "ER Perfective" = "ER"
# "DR Preventative" = "DR"

# ---------------------------------------------------------------------------
# Document Section. The contract whose deliverables the reports list.
# ---------------------------------------------------------------------------
# [document]
# The contract number, as the Contract column of the CDRL sheet gives it.
# contract = "<contract>"

# ---------------------------------------------------------------------------
# Service Section. cm service requests needs its first three lines.
# ---------------------------------------------------------------------------
# [service]
# The work item type you use for a service request.
# request_type = "Service Request"
# The work item type you use for a change to a service.
# change_type = "Service Change"
# The work item field that names the service.
# service_field = "Custom.Service"
# The field that names the service on a service change, where it is another field.
# change_field = "Custom.Service"
# The change board's members, by account or by the name the server shows.
# board = ["K. Osei", "L. Park"]

# ---------------------------------------------------------------------------
# Release Section. cm release status reads it.
# ---------------------------------------------------------------------------
# [release]
# The categories of the scans sheet that stop a release. Left out, each category stops one.
# blocking_categories = ["I", "II"]
# The levels of a scan file's results that stop a release: error, warning, note, or none.
# blocking_levels = ["error"]

# Release Types Section. A release type on the left, and the pattern of its tags on the right.
# [release.types]
# "Engineering" = "Release-.*-ER-B[0-9]+"
# "Formal" = "Release-.*-FR-B[0-9]+"

# ---------------------------------------------------------------------------
# SVD Section. cm release svd reads it to write a Software Version Description.
# Its first five lines are required.
# ---------------------------------------------------------------------------
# [svd]
# The folder of the section files, under the workspace folder or as a full path.
# sections_folder = "svd"
# The system's name, on the title page.
# system = "Mission Planning"
# The organization the document is prepared for.
# prepared_for = "The program office"
# The organization that prepared the document.
# prepared_by = "The software team"
# The distribution statement.
# distribution = "Distribution A. Approved for public release."
# The document's title.
# title = "Software Version Description"
# The markings the program's documents have on their title page.
# markings = "Handling notice"
# The values the document needs beyond those each description needs.
# fields = ["LUM_Version"]
# The numbers of the sections the program's contract tailors out.
# tailored_out = ["3.4"]

# ---------------------------------------------------------------------------
# ATC Section. A workspace that runs ATC needs it.
# ---------------------------------------------------------------------------
# [atc]
# The folder ATC's store step keeps each run in.
# evidence_store = "atc-evidence"
# The folder ATC writes its requirement files to.
# requirements = "requirements"
# The work item field that names a work item's requirements, as ATC spells them.
# requirement_field = "Custom.Requirements"
# The folders the build agents check the repository out to.
# sources_folders = ["C:/agent/_work/1/s"]
# The ATC gate types each repository that runs ATC has to have.
# minimum_gates = ["TESTS_PASSING_PERCENT"]

# A specification on the left, and the prefixes its parents start with on the right.
# [atc.specifications]
# "SPEC-110" = ["spec110"]

# ---------------------------------------------------------------------------
# Warehouse Section. The cm warehouse commands need it. The server and the CM
# database are required, and the user where the sign-in is a SQL login.
# ---------------------------------------------------------------------------
# [warehouse]
# The SQL Server's name, as the network finds it.
# server = "<sql-server>"
# The CM database, where the CMDB module keeps the CM tables.
# cm_database = "<cm-database>"
# The port SQL Server listens on.
# port = 1433
# The database the warehouse's tables go in. Left out, the CM database.
# database = "<cm-database>"
# The schema the warehouse's tables go in.
# schema = "wh"
# How the kit signs in to SQL Server: sql or windows.
# authentication = "sql"
# The SQL login the kit signs in as, with sql.
# user = "<sql-user>"
# The name the password is kept under in Credential Manager, after cm-kit/.
# password_variable = "CM_WAREHOUSE_PASSWORD"
# The certificate file of the authority that signed the SQL Server's certificate.
# certificate = "<database-certificate>"
# Set it to true where cm warehouse tables drop may drop the warehouse's tables.
# rebuildable = false
# The login cm warehouse tables drop signs in as. Left out, the user line.
# rebuild_user = "<sql-user>"
# The name that login's password is kept under.
# rebuild_password_variable = "CM_WAREHOUSE_REBUILD_PASSWORD"

# ---------------------------------------------------------------------------
# Designs Section. A section for each database whose design the kit reads, named
# designs, a dot, and a name you give the database. The server and the two
# databases are required, and the user where the sign-in is a SQL login.
# ---------------------------------------------------------------------------
# [designs.<database>]
# The SQL Server's name, as the network finds it.
# server = "<design-server>"
# The design database, the one the Database Design Description is built from.
# designed = "<design-database>"
# The delivered database, the one the release's scripts build.
# delivered = "<delivered-database>"
# The folders of the repository the database's scripts are in.
# folders = ["<scripts-folder>"]
# The port SQL Server listens on.
# port = 1433
# How the kit signs in to SQL Server: sql or windows.
# authentication = "sql"
# The SQL login the kit signs in as, with sql.
# user = "<sql-user>"
# The name the password is kept under in Credential Manager, after cm-kit/.
# password_variable = "CM_DESIGN_PASSWORD"
# The certificate file of the authority that signed the SQL Server's certificate.
# certificate = "<database-certificate>"

# ---------------------------------------------------------------------------
# Output Section. The folder the kit writes its files under, in the workspace folder.
# ---------------------------------------------------------------------------
# [output]
# folder = "output"

# ---------------------------------------------------------------------------
# Manual Section. A placeholder's name on the left, without its angle brackets,
# and the value cm record manual shows in its place on the right.
# ---------------------------------------------------------------------------
# [manual]
# atc-build = "<atc-build>"
```

The block gives each repository a table. A file with one repository and no table has other lines for it. See One-Repository Form on Settings File.

## Section Files

Each section goes in one file, and the file depends on your layout. The CMDB module and the platform module read the same files as the kit. A workspace has one `manual` section, and the modules' pages fill from it.

### With A Single Settings File

These go in `settings.toml`.

- `workspace`, `work_tracking`, `code`, and each repository's table.
- `policies`, `intake`, `atc`, and `warehouse`, with the warehouse's `certificate` line.
- `platform`, where the platform module is installed.
- `manual`, with the values of your filled manual.
- A repository's clone, as the `clone` line of its table.

These go in `cm-local.toml`.

- `kit`, with the wheel folder, and `workspaces`, with your other workspace folders.
- `cmdb`, where the folder has a `cm-local.toml`. In a folder with no such file, it goes in `settings.toml`. `cm cmdb start` writes it in the right file.

The kit passes over a `manual` section and a `clones` section in `cm-local.toml`, with no message. So the kit leaves the placeholders in your filled manual, where its values are in a `manual` section there.

### With The Split Layout

These go in the app's `settings.toml`, by a pull request into the settings repository.

- `settings`, `workspace`, `work_tracking`, `code`, and each repository's table under `repositories`.
- `policies`, `intake`, `atc`, and `warehouse`.
- `platform`, where the platform module is installed.

A repository's own lines go in its `cm-repository.toml`, on its integration branch.

These go in `cm-local.toml`.

- `clones`, with the folder of each repository's clone.
- `manual`, with the values of your filled manual.
- `cmdb`, where this computer keeps the CM database.
- `kit` and `workspaces`.
- The warehouse's `certificate` line, in a `warehouse` section.

The kit refuses each other section in `cm-local.toml`, and names the file it belongs in. It refuses a `manual` section in the app's file.

## Other Files

Your workspace folder has these files beside `settings.toml`.

### Local File

`cm-local.toml` has what is true on your computer alone, such as the folder of your wheels. You write it. Make it in the workspace folder where it is absent.

```toml
format = 1

# The wheel folder. The kit builds the workspace's environment from it.
[kit]
wheels = "<wheel-folder>"

# Each other workspace folder of yours, under a short name. Leave the section out where you have one.
# [workspaces]
# <other-workspace> = "<other-workspace-folder>"

# The three sections below are for the split layout alone. With a single settings file,
# a clone, the certificate, and the manual's values are lines of settings.toml.
# [clones]
# "<default-repository>" = "<clone-folder>"

# [warehouse]
# certificate = "<database-certificate>"

# [manual]
# atc-build = "<atc-build>"
```

### CMDB Section

The `cmdb` section is how the CMDB module signs in to the CM database. Leave it out on a computer that does not keep the CM database. `cm cmdb start` writes it for you. It goes in `cm-local.toml` where the folder has that file, and in `settings.toml` where it does not. The kit refuses the section in both.

```toml
[cmdb]
# Required. The SQL Server's host name.
server = "<sql-server>"
# Required. The CM database.
database = "<cm-database>"
# The port the server listens on.
# port = 1433
# How the module signs in: sql for a SQL login, or windows for your Windows account.
# authentication = "sql"
# The SQL login, with sql.
# user = "<sql-user>"
# The name the password is kept under in Credential Manager, after cm-kit/.
# password_variable = "CMDB_PASSWORD"
# The certificate file of the authority that signed the SQL Server's certificate.
# certificate = "<database-certificate>"
# Set it to true where cm cmdb rebuild may drop and build the cm tables.
# rebuildable = false
# The login cm cmdb backup and cm cmdb rebuild sign in as. Left out, the user line.
# rebuild_user = "<sql-user>"
# The name that login's password is kept under.
# rebuild_password_variable = "CMDB_REBUILD_PASSWORD"
# The server's folder for backup files. Left out, the server's own default.
# backup_folder = "<backup-folder>"
# The model folder, in the workspace's cmdb folder.
# model = "model"
# The data files' folder, under the model folder.
# data = "data"
# The folder of the definitive media library, as this computer reaches it.
# library = "<dml-folder>"
```

See Settings File in the CMDB module's Reference for each line.

### Platform Section

Add the `platform` section to `settings.toml` only where the platform module is installed. The kit refuses the section without the module. Each line is required.

```toml
[platform]
fielded_system = "<fielded-system>"
lab_system = "<lab-system>"
ccb = "<program-ccb>"
chief_engineer = "<chief-engineer>"
issm = "<issm>"
isso = "<isso>"
```

See Platform Section on Platform, in the Configuration part.

### Pin File

`workspace.toml` names the cm-kit version the workspace runs. The kit writes it when it makes the store, and `cm workspace upgrade` writes it again. Leave it as the kit wrote it.

```toml
format = 1

[kit]
name = "cm-kit"
version = "<current-version>"
```

A `modules` section follows where a module package is installed beside the kit. See Workspace Pin on [Workspaces](../Installation/Workspaces.md).

## Split Layout Files

With the split layout, the lines of the single settings file are in files of these kinds.

### App's File

`settings.toml` at the top of the settings repository. It is the long file. Make it from the block under Single Settings File.

1. Change the first line to `format = 2`.

2. Delete the `project` line of the `work_tracking` section.

3. Replace each table under `code.repositories` with a table under `repositories`. The block under these steps has two.

4. Add the `settings` section from the block under these steps.

5. Take out the `branching` section, the `approvers` line of `work_tracking`, and the `requirements` line of `atc`. They go in the repository's file.

6. Take out the `manual` section and the `certificate` line of `warehouse`. They go in the local file.

7. Leave each other section as it is.

```toml
format = 2

# Repositories Section. A table for each repository. Both lines are required.
[repositories."<default-repository>"]
project = "<project>"
integration_branch = "<integration-branch>"

[repositories."<repository>"]
project = "<other-project>"
integration_branch = "<integration-branch>"

# Settings Section. The repository line is required.
[settings]
repository = "<settings-repository>"
# branch = "main"
# project = "<project>"
# refuse_full_copy = false
# comment_limit = 20

# Projects Section. A table for a project whose process or rules differ from the app's.
# It takes the lines of the app's own sections, under the project's name.
# [projects."<other-project>".work_tracking]
# approved_state = "Approved"

# [projects."<other-project>".intake]
# export_type = "Change Request"
```

The `settings` section also takes a `known_differences` list. See Settings Section on Settings File. Line Placement on Settings File names a line you put in the wrong file.

### Repository's File

`cm-repository.toml` at the top of a repository's integration branch. The repository's team keeps it, and brings each change to it by a pull request.

```toml
format = 1

# The repository's own lines. Each means what it means in a repository's table
# of the single settings file.
# [repository]
# release_branch = "<release-branch>"
# build = "<pipeline>"
# approvers = ['SITE\pat.lee']
# area = '<area-path>'
# release = "2.4.0"
# parent_branch = "master"

# [branching]
# release_branches = ["test", "main", "release/*"]
# protected_branches = ["main"]
# work_item_in_branch = "-(?:fix|change)-([0-9]+)-"

# [atc]
# Set it to false for a repository whose builds leave ATC out.
# runs = true
# The folder ATC writes its requirement files to.
# requirements = "requirements"

# The lines of the SVD Section. Each one replaces the app's line of the same name.
# [svd]
# system = "Mission Planning"

# A policy for each kind of branch. Each policy needs each line.
[branch_policies."<integration-branch>"]
work = "Integration of the finished changes."
changes = "By pull request, linked to an approved change."
owner = "The team lead."
takes_from = ["[0-9]*-*"]
sends_to = ["release/*"]
retires = "When the product retires."
```

The file needs a policy for the integration branch, one for each release branch it names, and one for the feature branches. See Repository File and Branch Policies on Settings File.

## Check

Show the settings the kit reads for a repository. `<repository>` is the repository's name.

PowerShell:

```powershell
cm --workspace <workspace-folder> settings show --repository <repository>
```

Git Bash:

```bash
cm --workspace <workspace-folder> settings show --repository <repository>
```

The kit shows `Layout:` with `single file` or `joined`, then a row for each line with its value and the file it came from. A line the kit refuses stops the command with the line's name.
