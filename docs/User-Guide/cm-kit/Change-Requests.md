# Change Requests

Intake brings a change request into the work. The requirements developer runs it after an export from the customer's tracker. Change Rule on [Concepts](Concepts.md) explains what a change request becomes on the server.

## Before You Begin

- A terminal in the workspace folder, where the kits' commands run. See New Terminal on [Workspaces](../../Installation/Workspaces.md).
- A terminal whose `CM_WORKSPACE` names this workspace, or is unset. A variable that names another workspace stops each command, which names both folders. Give `--workspace <workspace-folder>`, or clear the variable. See Workspace Folder Choice on [Workspaces](../../Installation/Workspaces.md).
- A product owner who approves each Feature from an account other than yours.

## Change Intake

### Behavior

The export is a folder with one document for a change request, in the layout the kit reads. How you get that layout out of another tracker is your own step. [Export Format](../../Reference/Export-Format.md) shows the layout Intake reads.

- The convert command reads the documents and writes a change request record in the store for a change request. It writes to the store alone. It lists a document it left out, with the reason. It also lists a change request whose requirement reference is blank in the export, so you can have it corrected in the tracker and exported again.
- The create command makes a Feature on the server for a change request, with the fields the settings file maps from the export. It makes the feature branch off the integration branch and names the branch by the Feature's id. It links the branch to the Feature. It makes the branch in the repository the conversion recorded for the change request alone. See Features. Where a Feature with the change request's number is on the server already, the command records that Feature and keeps it as the one Feature.

#### List Command

The product owner then approves the change by moving the Feature to the approved state on the server. Record's work item load brings that approval into the store. The list command shows the change requests with their Features, and it shows the approver and the time once the approval is loaded.

ATC writes the requirement file of a change request from the same export, since ATC traces those files. With the `atc.requirements` line in the settings file, the list command says whether ATC's file is there for a change request. The requirement file ATC keeps for a change request has the safety and security lines, which say whether the requirement bears on safety and on security. ATC Runs on [Change Control](Change-Control.md) says how the kit and ATC divide the work.

### Commands

| Command | Result |
| --- | --- |
| `cm intake convert <export-folder>` | Records the change requests of an export in the store |
| `cm intake create` | Makes the Features and the feature branches on the server |
| `cm intake list` | Lists the change requests with their Feature and approval |

The steps are under Change Request Export.

### Records

Intake owns the change request record. It reads Record's work item states for the approval. [Records](../../Reference/Records.md) lists the fields. [Exchanges](../../Reference/Exchanges.md) says who hands Intake the export and who takes the Feature from it.

## Change Request Export

Record the change requests of an export from the customer's tracker, and make a Feature and a feature branch for each one. The requirements developer does this after an export arrives. ATC writes the requirement file of a change request from the same export, and ATC Runs on [Change Control](Change-Control.md) says how the two tools divide the work. See Requirement Files. Change Rule on [Concepts](Concepts.md) explains what a change request becomes on the server, and [Export Format](../../Reference/Export-Format.md) shows the layout of a document the kit reads.

`cm intake create` makes a Feature for each change request the server is yet to have a Feature for. A project can have its change requests on the server already, as work items of a type of its own. Where the configuration management lead names that type in the settings file's `change_types` line, the kit reads those items as changes, and `cm intake create` can make the ones the server lacks as that type with the `feature_type` line of the `intake` section. For a type the line leaves out, `cm intake create` makes a Feature beside each one, and the configuration management lead settles whether the items of the project's own type are closed or parented under the Features. [Settings File](../../Reference/Settings-File.md) gives both lines.

This section needs the following.

- The kit installed, with its commands in your terminal. [Kits](../../Installation/Kits.md) shows both.
- The export folder, with one document for a change request, as the tracker wrote it. You take the export from the customer's tracker, or the customer sends it to you. [Export Format](../../Reference/Export-Format.md) shows the layout of a document.
- A field on the Feature work item type for the change request's number, and one for each other export field you want copied. [Server Requirements](../../Reference/Server-Requirements.md) says how a field gets its reference name.
- `Edit work items in this node` on the project's area, and `Contribute` and `Create branch` on the repository, which let `cm intake create` make a Feature and its branch. [Server Requirements](../../Reference/Server-Requirements.md) lists them under Permissions. Where the server refuses the create, the project administrator gives the permission.
- A personal access token with the scopes Work Items (Read and write) and Code (Read and write), kept in Credential Manager as `cm-kit/CM_TOKEN`, or as `cm-kit/` and the name the settings file's `token_variable` line gives. Work Item Load on [Records](Records.md) shows how to set the variable. The convert command reads the export folder alone. `cm record fields` and `cm intake create` need the token.

### Field Reference Names

Find the reference name of each Feature field the export fills. The project administrator set up the Feature's fields, or the pipeline engineer or the configuration management lead did in their place. That person tells you which field takes the change request's number, and which takes each other export field you want copied, by the names the Feature's form shows. The kit needs each field's reference name, which the form does not show. List the fields, with the token set. `<text>` is a word of the field's name, such as `Number`.

PowerShell:

```powershell
cm record fields Feature | Select-String <text>
```

Git Bash:

```bash
cm record fields Feature | grep -i <text>
```

The kit shows the rows that have the word. A row has the field's name as the form shows it, then its reference name. A field your project added has a reference name such as `Custom.ChangeRequestNumber`. A field you were told that is missing from the rows is missing from the Feature type, and [Server Requirements](../../Reference/Server-Requirements.md) says how a field is added.

### Intake Sections

Add the `intake` sections to `settings.toml`. Open the file in a text editor, put this block at the end of the file with your own values in place of the angle brackets, and save the file. Where the file has an `[intake]` line already, change the lines under it in place of adding the block, since TOML refuses a file that declares a section twice.

PowerShell:

```powershell
notepad settings.toml
```

Git Bash:

```bash
nano settings.toml
```

The editor opens the file. Any text editor does.

```toml
[intake]
export_type = "<export-type>"
number_field = "Formal Number"
reference_field = "Requirement Reference"

[intake.fields]
"Formal Number" = "<server-number-field>"
"<export-field>" = "<server-field>"
```

| Placeholder | Value to type |
| --- | --- |
| `<export-type>` | The value of the `Type` field in a document that is a change request |
| `<server-number-field>` | The reference name of the Feature field the number is written to, such as `Custom.ChangeRequestNumber`, from Field Reference Names |
| `<export-field>` and `<server-field>` | Another export field to copy to the Feature, and the reference name of the Feature field it goes to. Add a line for each field you want copied |

`number_field` names the export row with the change request's number, and `reference_field` names the row with the requirement the change request is filed against. The block gives them the names `Formal Number` and `Requirement Reference`, because ATC's converter reads the rows of those names when it writes the requirement file of the same change request. See Requirement Files. With the same names, both tools read the same rows, and `cm intake list` looks for the file ATC names. [Export Format](../../Reference/Export-Format.md) shows the rows in a document.

A line of the `intake.fields` section ties one export field to one field of the Feature. The name on the left is the export field as a document's field table spells it. The value on the right is the reference name of the Feature field that takes it, and not the name the form shows.

The conversion keeps the value of each export field the section names alone, and `cm intake create` writes the kept values to the Feature. So write the section before you convert, and convert the export again after you add or change a line. The convert and the list commands run before the section is written too, and the Feature's other fields then stay blank.

### Categories

Record each change request's category, where you want it in the reports. The category is `ER` for an enhancement request or `DR` for a discrepancy report, and the export has it in the field for the change request's type, its CR Type. Add a `category_field` line to the `intake` section, and an `intake.categories` section with a line for each value that field has in the export, with your values in place of the angle brackets. The `intake` section then reads like this, and the `intake.fields` section stays as you wrote it when you added the intake sections.

```toml
[intake]
export_type = "<export-type>"
number_field = "Formal Number"
reference_field = "Requirement Reference"
category_field = "<category-field>"

[intake.categories]
"<cr-type>" = "ER"
```

`<category-field>` is the name of the export field with the CR Type, and `<cr-type>` is one value of that field. Convert the export again after you add or change a line of the categories section. [Settings File](../../Reference/Settings-File.md) gives the lines under Intake Section and Intake Categories Section. A settings file that leaves the categories section out keeps the `category_field` line and gives the CR Type field a line in the `intake.fields` section. The traceability matrix then shows the CR Type itself.

### Conversion Dry Run

Convert the export as a dry run. `<export-folder>` is the folder the documents are in.

PowerShell:

```powershell
cm intake convert <export-folder> --dry-run
```

Git Bash:

```bash
cm intake convert <export-folder> --dry-run
```

The kit shows the conversion report with the line `Dry run: nothing written`. The `Converted` line lists the change requests it would record. The `Skipped` line lists the documents it leaves out, with the reason for each. See Report Lines.

### Conversion

Convert the export.

PowerShell:

```powershell
cm intake convert <export-folder>
```

Git Bash:

```bash
cm intake convert <export-folder>
```

The kit records the change requests in the store and shows the report. It writes to the store alone.

The kit also records the repository each change request is work on. It takes the repository whose clone the export folder is in, by the `clone` line of that repository's table in the settings file. For an export kept in another place, add `--repository <repository>` to the command. `<repository>` is the name of the repository's table in the settings file. A change request converted again with neither keeps the repository it has. `cm intake create` then makes each change request's branch in its own repository alone. See Features.

`cm intake convert` exits 1 when the report lists a skipped document or an unresolved reference, so read those lines before you go on. See Report Lines.

### Features Dry Run

Create the Features and branches as a dry run. This command reads the server and leaves the work items as they were.

PowerShell:

```powershell
cm intake create --dry-run
```

Git Bash:

```bash
cm intake create --dry-run
```

The kit shows one line for a change request. The line reads `to create`, or `found` with a Feature's id where a Feature on the server has the number already. It ends `branch to create` where the real run makes the branch in this repository. A line that ends at the Feature comes from a settings file that is yet to list a repository, so the real run makes the Feature alone. See Features.

The dry run checks each field's name and not its values. A Feature field that takes a fixed list of values, such as the field for the CR Type, refuses a value outside its list on the real run alone, and the Features before that one are made by then. So compare the export's values for such a field with the field's list before you create. `cm record fields Feature` shows the list in its `Allowed values` column, the values divided by semicolons.

The dry run also checks the `intake.fields` section against the Feature type's fields. For a line whose value differs from each of their reference names, the kit shows a message that starts `Settings file intake.fields` in place of the report, one line for each wrong line, and exits 2 before it makes a Feature or a branch, with the store as it was. The real run makes the same check before it makes a Feature. The Troubleshooting table has each message with its fix. Correct the settings file and run the dry run again before you go on.

### Features

Create the Features and the branches.

PowerShell:

```powershell
cm intake create
```

Git Bash:

```bash
cm intake create
```

The command makes a change request's feature branch in the repository the conversion recorded for it alone. Run with `--repository` left out, the command works on the default repository. It makes the branch of each change request recorded as work on that repository, and of each one whose repository is unrecorded.

A change request recorded as work on another repository gets its Feature, and its branch waits for a run with that repository. Its line ends with the reason `its work is on` and that repository's name, then `run with --repository` and the name. Run the command again for that repository.

PowerShell:

```powershell
cm intake create --repository <repository>
```

Git Bash:

```bash
cm intake create --repository <repository>
```

This run finds the Features the first run made, and makes the branches of the change requests recorded as work on the repository you name. Such a line reads `found` with the Feature's id and `branch created`. A change request of another repository keeps its branch for that repository's run, and its line has the same reason.

The kit shows the line `Create Features`, then one line for a change request. The line reads `created` with the id of the Feature it made and `branch created`, or it reads `found` with the Feature's id. Where the server refuses a Feature, the line reads `refused` with the server's reason, and the command exits 2 after it handled the other change requests.

### Features For The Product Owner

Hand the Features on. Give the product owner the ids on the `created` lines, for approval, and give the developers the branch names, which are the same ids. The server tells neither of them that a Feature exists. Where the settings file lists approvers, the owner is one of them, and the configuration management lead keeps that list. See Approved State on [Server Requirements](../../Reference/Server-Requirements.md).

A Feature that `cm intake create` makes has a title, which is the change request's number and then the document's title, and the fields the `intake.fields` section maps. Its description is the text of the document's `## Description` section, where the document has one. Where the settings file has the `atc.requirement_field` line, the command writes into that field the id of the change request's requirement, as ATC's converter names it: the document's `Formal Number`, or the key in `[#...]` on its title line for a document whose Formal Number is blank.

### Product Owner Approval

The product owner approves each Feature, from an account other than the one that made it.

1. Open the project in your browser. Select Boards in the left bar, then Work items.

2. Clear the Filter by keyword box above the list, and type the Feature's id. The box keeps the text of your last visit. The list has the Feature's row alone.

3. Select the Feature's title in the row. The Feature opens.

4. Read the Description.

5. Read the requirement file's safety and security lines, once the file is on the branch. Open the Development group's branch link, select Files, and choose the requirements developer's branch.

6. Select the State box at the top left, and choose the approved state, such as `Approved`.

7. Select Save at the top right.

8. Select the History tab, the clock beside Details. It shows your name and `changed state from New to Approved`.

#### State List With No Approved State

The State box of step 6 lists the states your account may move the Feature to. A list with no approved state means your account is outside the group the project's approval rule names. Ask the project administrator to add your account to that group. See Server Groups on [People Sync](../../Maintenance/People-Sync.md).

### Requirement Field

Add the id of each low level requirement the requirement file adds to the Feature's requirement field. That is the field the settings file's `atc.requirement_field` line names.

Open the Feature. Find the field, such as Requirement IDs. Type each id, separated by a semicolon and a space, such as `DLN-1044; DLN-1044-LLR-1`. Select Save. The field shows the ids.

### Report Lines

| Line | Meaning for you |
| --- | --- |
| `Converted` | The change requests the kit recorded or changed in this run |
| `Unchanged` | The change requests that read the same as the last time |
| `Skipped` | The documents left out for a fault, each with the reason. Correct the document and convert again. For a reason that names a CR Type missing from `intake.categories`, add the line in place of changing the document. The command exits 1 while this line names a document |
| `Other types` | The documents of another type than your change requests, such as an assessment. They are left out on purpose. Leave them |
| `Unresolved references` | The change requests whose requirement reference is blank. Ask the customer, who files the request, for the reference. The change request stays on the line until an export that names the reference is converted |

[Reports](../../Reference/Reports.md) has the same lines, and the columns of `cm intake list`.

### Result

Run `cm intake create` again. The lines read `found`, and the server keeps one Feature for each change request.

Then list the change requests.

PowerShell:

```powershell
cm intake list
```

Git Bash:

```bash
cm intake list
```

The kit shows a table with one row for a change request, with the Feature's id in the `Feature` column. The `Approved by` and `Approved at` columns fill in after the product owner approves the Feature on the server and the work item load has run. See Work Item Load on [Records](Records.md). That part of the check comes after the approval, so run the list again then.

Where the settings file has the `atc.requirements` line, the table has the column `Requirement file`. The column reads `found` where ATC's file for the change request is in the folder the line names. ATC names the file by the document's `Formal Number`, followed by `.req.md`. A document whose Formal Number is blank gives the key in `[#...]` on its title line in its place. The column reads `missing` where the folder lacks the file. That folder is the requirements folder of the configuration management lead's clone, so the column says what the branch that clone checked out has. A file that is still on your branch reads `missing` until the lead checks that branch out, or until the branch's pull request completes and the lead's clone has the integration branch. Where the table lacks the column, ask the lead to add the line, and tell the lead the repository's requirements folder, since repositories name it differently. See ATC Runs on [Change Control](Change-Control.md).

## Requirement Files

Put a change request export into a repository, have ATC turn each change request into a requirement file, and complete the files so ATC accepts them. The requirements developer does this in a clone of the repository, after an export arrives and after the pipeline engineer added ATC to the repository. Change Request Export records the same export in the kit and makes the Features, and ATC Files on [Development](Development.md) writes the test cases and the trace comments that follow.

The export documents go in the repository, in the folder `requirements/cr-exports`. ATC's converter writes one requirement file for each change request into the run's output folder. You copy each file the requirements folder lacks into it, fill in the fields the export lacks, and commit it. The requirements folder is the one `atc_config.yaml` names on the `directory_paths` line under `adaption`, then `requirements`. A repository that keeps high level and low level requirements apart names two folders there, on that line or in an entry for each level, and your files go in the high level one, such as `high_level_requirements`. The commands write the folder as `<requirements-folder>`. The converter writes its files again on each run, so you complete the copy in the requirements folder and leave the file it wrote as it is.

The branch you make here has a name of your own, so the build's link step leaves its pull request to you. You link the pull request by hand to one Feature the export made, under Pull Request. The product owner reads the files on your branch before approving that Feature, so complete the pull request after the approval.

This section needs the following.

- A clone of the repository, with `atc_config.yaml` at its top. `<clone-folder>` is the clone's folder. [ATC](../../Configuration/ATC.md) makes the file.
- ATC and the team's additions installed in an environment, with `atc` and `atc-lab` in your terminal. See Kit Commands on [Kits](../../Installation/Kits.md). Developer Computers on [ATC](../../Configuration/ATC.md) makes the environment, and in PowerShell sets `PYTHONUTF8` under After A Restart. That page also installs the commit hook and adds a line to the clone's `.gitignore`, so where `git status --short` lists that file, name it in the first command under Commit.
- The export folder, with one document for each change request, as the customer's tracker wrote it. `<export-folder>` is that folder. [Export Format](../../Reference/Export-Format.md) shows a document's layout.
- The identifiers of the requirements in the repository that the change requests trace to, such as the specification paragraphs in the requirements folder, and the pattern those identifiers follow, which Converter needs.
- The responsible engineers' answer on whether each change request bears on safety and on security, as `Yes` or `No` with the reason for a `Yes`. [Roles](../../Introduction/Roles.md) says under Responsible Engineer what they decide, and the configuration management lead gives you their names. Ask them before you start, and name them in the pull request's description. The product owner reads their answer in the file before approving the change.
- The ids of the Features the export made, from the create report of Change Request Export. The pull request links one of them.

### Branch

Open a terminal at the top of your clone, and make a branch for this work from the integration branch. `<branch>` is a name you choose, and `<integration-branch>` is the branch pull requests complete into, which the configuration management lead names from the settings file.

PowerShell:

```powershell
cd <clone-folder>
git fetch origin
git switch -c <branch> origin/<integration-branch>
```

Git Bash:

```bash
cd <clone-folder>
git fetch origin
git switch -c <branch> origin/<integration-branch>
```

Git shows the branches it fetched, or goes straight on when your clone has them. Then it shows that the branch is set up to track `origin/<integration-branch>`, and `Switched to a new branch` with the branch's name.

A clone that lacks `atc_config.yaml` after the switch means the pipeline engineer's pull request that adds ATC has yet to complete, and this task comes after it. A branch made from the integration branch before then lacks the pipeline definition too, and fails its pull request build. Wait for that pull request. Work that cannot wait goes on a branch made from the pipeline engineer's branch, with its name in place of `<integration-branch>`. Your pull request then has the pipeline engineer's commits too until theirs completes, and the team lead completes theirs first.

### Export Documents

Copy the export documents into the folder `requirements/cr-exports`. The command makes the folder where it is missing. Where the export folder has the change requests of several repositories, copy this repository's documents alone, each by its name in place of `*.md`.

PowerShell:

```powershell
New-Item -ItemType Directory -Force requirements\cr-exports
Copy-Item <export-folder>\*.md requirements\cr-exports\
```

Git Bash:

```bash
mkdir -p requirements/cr-exports
cp <export-folder>/*.md requirements/cr-exports/
```

PowerShell lists the folder. Bash ends at the next prompt. ATC reads a requirement from a file whose name ends in `.req.md`, so it leaves the export documents out of the requirements.

### Converter

Add the converter to `atc_config.yaml`. Open the file in a text editor and add this block at the end. Where the file has a `generic:` line and a `custom:` line under it already, add the lines from `- name` on under that `custom:` line instead.

```yaml
generic:
  custom:
    - name: Change requests to requirements
      plugin_id: lab.plugins.change_request_conversion.change_requests_to_requirements
      settings:
        required:
          input_path: $ATC_CHANGE_REQUEST_EXPORT
          output_path: "./atc_output/change-requests"
          separate_md_files: true
        optional:
          default_requirement_type: HLR
          origin_system: "Change request export"
          requirement_id_regex: "<requirement-id-pattern>"
          unallocated_id_regex: "<unallocated-id-pattern>"
```

| Line | What it does |
| --- | --- |
| `input_path` | Names the export folder. The converter reads the folder from the `ATC_CHANGE_REQUEST_EXPORT` environment variable, which Converter Run sets |
| `output_path` | Names the folder the requirement files go to. The folder is under `atc_output`, which `.gitignore` keeps out of a commit |
| `default_requirement_type` | Makes each converted change request a high level requirement |
| `origin_system` | Fills the `Origin System` field of each file |
| `requirement_id_regex` | Matches a requirement reference in the export. `<requirement-id-pattern>` is a regular expression that matches the identifiers of the requirement files in the repository, such as `SRS-\\d{4}` for identifiers like `SRS-0101`. The converter traces each reference the pattern matches, and passes over the other references |
| `unallocated_id_regex` | Matches a reference to a requirement whose number the customer's tracker is yet to give. `<unallocated-id-pattern>` is a regular expression for that form, such as `SRS-NEW\\b` |

Tell the pipeline engineer that the export folder is in the repository, at `requirements/cr-exports`. With a single settings file, ATC's pipeline definition has a step named `Convert the change request export`, which runs this same plugin once its `changeRequestExport` variable names that folder, and the build then shows the conversion's report in that step's log on each run. A pipeline that extends the compliance stage takes the folder from the `changeRequestExport` parameter of the repository's `cm-pipeline.yml` in its place, and runs the same step. Until the pipeline engineer has set it, run the converter by hand. See Converter Run. [ATC](../../Configuration/ATC.md) lists the variable.

### Converter Run

Run the converter. `<branch>` is the branch you are on.

PowerShell:

```powershell
$env:ATC_CHANGE_REQUEST_EXPORT = "./requirements/cr-exports"
atc-lab --configuration_file atc_config.yaml --branch <branch> --build_id hand-1 --pipeline_id 1 generic_plugins -t custom -n "Change requests to requirements"
```

Git Bash:

```bash
export ATC_CHANGE_REQUEST_EXPORT=./requirements/cr-exports
atc-lab --configuration_file atc_config.yaml --branch <branch> --build_id hand-1 --pipeline_id 1 generic_plugins -t custom -n "Change requests to requirements"
```

ATC shows its banner, then a `Writing output file` line for each change request, then its report. The report's lines are in the table.

| Line | Meaning |
| --- | --- |
| `Converted 2 change request records into requirement artifacts.` | The number of requirement files written |
| `Skipped 1 records that are not of type change request`, then the files | Documents whose `Type` field names another kind of record, such as a problem report. They stay in the folder, and the converter writes files for the change requests alone |
| `change requests yield no trace link and need a decision`, then the numbers | Change requests whose `Requirement Reference` field is blank. Each needs a parent, or a `Derived Rationale`, before ATC accepts it |
| `requirements carry no safety or security assessment` | Change requests whose safety and security answers you write under Requirement Files Completed |

### Requirement File Copies

Copy each requirement file the requirements folder lacks into it. `<number>` is the change request's number, as the file's name shows it. A file of that name in the folder has your completed fields, so leave it.

PowerShell:

```powershell
Copy-Item atc_output\change-requests\<number>.req.md <requirements-folder>\
```

Git Bash:

```bash
cp atc_output/change-requests/<number>.req.md <requirements-folder>/
```

The command ends at the next prompt.

### Requirement Files Completed

Complete each file you copied. Open it in a text editor and change the lines in the table. Keep the other lines as the converter wrote them, since they come from the export. Among them are the lines the converter writes from the export's rows, such as `Formal Number` and `CR Type`, which [Export Format](../../Reference/Export-Format.md) lists under Rows ATC Reads. [ATC Artifacts](../../Reference/ATC-Artifacts.md) gives the rule for each line under Requirements, and the lines a repository's own requirements add.

| Line as the converter writes it | Change it to |
| --- | --- |
| `Note`, then text that says the file is overwritten on every conversion | Delete the line. The copy in the requirements folder is yours, and the converter writes over the file in `atc_output` alone |
| `Safety Relevant` UNSPECIFIED | `Yes` or `No`, as the responsible engineers answered. Add a `Safety Relevant Rationale` line where it is `Yes` |
| `Security Relevant` UNSPECIFIED | `Yes` or `No`, as the responsible engineers answered. Add a `Security Relevant Rationale` line where it is `Yes` |
| `Verification Method` UNSPECIFIED | `Test`, `Demonstration`, `Inspection`, or `Analysis` |
| `Verification Method Rationale`, with its text blank | Text where the method is other than `Test`. Delete the line where the method is `Test` |
| `Body`, with its text blank or with the text of the document's `## Description` section | The requirement's text, as one sentence with "shall" in it. Where the description says more, shorten it to that sentence |
| The `Software Level` line is missing | Add a `Software Level` line with the level, such as `D`, at the parent's level or above |
| `Trace Parent`, then the export's reference | The identifier of the requirement in the requirements folder that the reference names. Keep the line where the reference is that identifier already. Where the folder's other files write a parent as a link, write it in their form. See Parent Links on [ATC Artifacts](../../Reference/ATC-Artifacts.md). |
| A field the folder's other requirements have, such as `Data Rights` or `Export Control`, is missing | Add the line, with the words those files use. A field `atc_config.yaml` lists under `allowed_custom_fields` is required. See Requirements on [ATC Artifacts](../../Reference/ATC-Artifacts.md). |
| The `Relations` lines are missing, and a second `Note` line that starts `No trace link was established` and ends with the export's reference or `empty` | The converter could not read a parent from the reference. Where the reference names a requirement in the requirements folder, add a `Relations` line with a `Trace Parent` line under it, as the folder's other files write them, and delete the `Note` line. For a derived requirement, put `Derived` at the front of the heading, add a `Derived Rationale` line that says why, and delete the `Note` line |

### Requirements Check

Check the requirements. ATC reads each file in the requirements folder and refuses a run where one breaks a rule. Where `atc_config.yaml` names a plugin of the repository's own, whose `plugin_id` starts with `plugins.`, set `PYTHONPATH` to the top of the clone first, with the command under Build Checks on [Change Control](../../Troubleshooting/Change-Control.md), or `validate` refuses the plugin's id.

PowerShell:

```powershell
atc-lab --configuration_file atc_config.yaml --branch <branch> --build_id hand-1 --pipeline_id 1 validate
atc-lab --configuration_file atc_config.yaml --branch <branch> --build_id hand-1 --pipeline_id 1 pre_build
```

Git Bash:

```bash
atc-lab --configuration_file atc_config.yaml --branch <branch> --build_id hand-1 --pipeline_id 1 validate
atc-lab --configuration_file atc_config.yaml --branch <branch> --build_id hand-1 --pipeline_id 1 pre_build
```

`validate` ends with `Issues to address: 0`. `pre_build` exits 0, and its log has a line that the Markdown Requirements plugin discovered your requirement files. It can also show `WARNING: GitCommandError: Unable to extract author information from`, then a file's name, for a file still to be committed. The warning is information alone. The commit comes after this check, under Commit, and the pull request's build reads committed files and leaves the warning out. Where `pre_build` exits 1, each line that starts `ERROR` names a file and a requirement in it, with the rule it breaks. The table under Troubleshooting gives the fix.

### Commit

Commit the export documents and the completed requirement files, then push the branch.

PowerShell:

```powershell
git add requirements/cr-exports <requirements-folder> atc_config.yaml
git commit -m "Add the change requests of the export and their requirements"
git push -u origin <branch>
```

Git Bash:

```bash
git add requirements/cr-exports <requirements-folder> atc_config.yaml
git commit -m "Add the change requests of the export and their requirements"
git push -u origin <branch>
```

Git shows the commit's line and the push's lines. The run's output in `atc_output` stays out of the commit.

### Pull Request

Open a pull request into the integration branch on the server. See Pull Request on [Development](Development.md). In the `Work items to link` box, type the id of one Feature the export made. In the description, name the responsible engineers, and fill the definition of done. See Definition Of Done under Pull Request on [Development](Development.md). A requirement file is text, outside the unit tests, so the `pre_build` run under Requirements Check is its evidence. Write the item with the requirements folder as the plan's file, yourself as the person who ran it, the day, and `exit 0` as the outcome, and check it. An item left out reads `unit test evidence missing` in the unit test audit. The build's link step then shows that the pull request is linked by hand, and its change is that Feature.

### Shared Branch

Give the product owner the branch's name and the path of each requirement file, so the owner reads the safety and security lines on the server's Files page with the branch selected. Give the developers the branch's name, so they bring the files into their work once the pull request completes.

### Pull Request Completed

Complete the pull request after the owner approved the Feature it links. A pull request completed before that puts a commit on the integration branch that reads `unapproved` until the approval, and the gate stops each build on it.

### Result Of The Requirement Files

`git status --short` leaves the requirements folder out of its list. `pre_build` exits 0 on the branch. The pull request's build runs ATC with your requirement files. Its `Adapt artifacts` step shows the requirements plugin's `discovered` line with the count of requirement files in the folder, and names the count alone. Compare the count with the same line in the last build of the integration branch. It is higher by the files you added.

## Examples

On the development computer, two change requests were converted as work on the repository `Route-Planner`, which is not the default.

`cm intake create` found each change request's Feature and left the default repository's branches as they were.

```text
Create Features
RPC-0001: found 2937 (its work is on Route-Planner; run with --repository Route-Planner)
TST-0001: found 1460 (its work is on Route-Planner; run with --repository Route-Planner)
```

`cm intake create --repository Route-Planner` then found one branch in `Route-Planner` and made the other there.

```text
Create Features
RPC-0001: found 2937, branch found
TST-0001: found 1460, branch created
```

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `No export documents in <export-folder>` | The folder is missing, or it lacks a file ending in `.md` | Correct the folder in the command |
| `CM_TOKEN is not set, and Credential Manager has no cm-kit/CM_TOKEN`, or the same for the variable the `token_variable` line names | Credential Manager has no token for your account, and the terminal has no variable | Store the token. See Stored Token on [Tokens](../../Installation/Tokens.md). |
| `Skipped:` names a document with `cannot name a file` | The change request's number has a slash or another character a filename cannot have | Have the number corrected in the tracker and exported again |
| `Skipped:` names a document with `not UTF-8 text` | The document is saved in another encoding | Save it as UTF-8 |
| `Settings file names no intake.export_type`, or another `intake` line | The `intake` section lacks that line | Add the line. See Intake Sections. |
| `Settings file maps no server field for`, then the name on the `number_field` line | The `intake.fields` section lacks a line for the number field | Add the line. See Intake Sections. |
| `Skipped:` names a document with `is in no line of intake.categories` | The `intake.categories` section lacks a line for the document's CR Type, the value of the field `category_field` names | Add the line, with `ER` or `DR`, and convert again. A change request converted before the line was added stays in the store with its category blank until then |
| `Settings file intake.categories."<cr-type>" has to be ER or DR` | A line of the section has another value | Write `ER` or `DR` |
| `Settings file names no intake.category_field; the intake.categories section maps its values` | The categories section is there and the `category_field` line is not | Add the line to the `intake` section |
| `cm intake create` shows `skipped (no category)` and exits 1 | The categories section is there, and the change request's category is blank. Its CR Type lacks a line, or the export is yet to be converted again since the section was added | Add the line, convert the export again, and run `cm intake create` again |
| `Branch <integration-branch> is not in <repository>` | The repository lacks a branch with the name on the `integration_branch` line | Correct the line in the settings file |
| A line of the create report ends `its work is on` and a repository's name, then `run with --repository` and the name | The conversion recorded the change request as work on that repository. The kit made or found its Feature, and left the branch for that repository's run | Run `cm intake create --repository <repository>` with that name. See Features. |
| `Settings file names no repository <unnamed-repository>; list it under code.repositories, or under repositories in the split layout's settings.toml` | The name given to `--repository` differs from the name of each repository's table in the settings file | Correct the name, or ask the configuration management lead to add the repository's table |
| `No change request in the store; run cm intake convert` | `cm intake create` ran before a conversion recorded a change request | Convert the export, then run the create command again. See Conversion. |
| A line of the create report ends `branch refused`, and its reason starts `Branch`, then the Feature's id and `refused` | The server refused the feature branch, and the reason ends with the server's status. The Feature is made, and the command exits 2 | Where the status is a permission, ask the project administrator for `Create branch` on the repository. Then run the create command again, which finds the Feature and makes its branch |
| `<number>: refused`, then the server's reason | The server refused the Feature. A common reason is a Feature field that takes a fixed list of values, where the export's value is missing from the list | Have the list on the server and the values in the tracker brought into line, then run the create command again |
| `Settings file intake.fields`, then a line of the section, then `is the name the Feature form shows; type the reference name` and a reference name | The line has the field's name as the Feature's form shows it, where the reference name goes. The kit stopped before it made a Feature | Type the reference name from the message on that line, in place of the form's name. Then run the create command again |
| `Settings file intake.fields`, then a line of the section, then `the Feature type has no field with the reference name` and the value on the line | The value on the line differs from the reference name of each field on the Feature type. A mistyped name is the usual cause. The kit stopped before it made a Feature | Run `cm record fields Feature`, find the field, and correct the reference name on that line. A field missing from the rows is missing from the Feature type, and [Server Requirements](../../Reference/Server-Requirements.md) says how a field is added. Then run the create command again |
| `Settings file intake.fields`, then a line of the section, then `the server spells the reference name` and a reference name | The value on the line has other capital letters than the field's reference name on the server. The kit stopped before it made a Feature | Type the reference name as the message spells it. Then run the create command again |
| `Project <project> has no work item type`, then a name | The `feature_type` line of the `intake` section names a work item type the project lacks | Correct the line, or remove it to have the kit make a Feature |
| A line of the create report ends `absent fields`, then an export field's name | The document lacks a field of that name. The name on the left of the `intake.fields` line is spelled another way than the document's field table spells it, or the export was converted before the line was in the section | Correct the name on the line, then convert the export again. Where the document itself lacks the field, the words stay on the report line, and the kit makes the Feature with that field blank |
| `is not valid TOML: Cannot declare`, then `intake` and `twice` | The file has the `[intake]` line or the `[intake.fields]` line twice | Open the file, move the lines under the second one up under the first, and delete the second |
| `is not valid TOML: Invalid statement`, then a line number at the end of the file | The lines at the end of the file were saved in another encoding than UTF-8, such as by `>>` or `Out-File -Append` in Windows PowerShell | Open the file in a text editor, delete what was added at its end, and save the file as UTF-8. Then add the lines in the editor. See Intake Sections. |
| `ATCVR-REQ-0006: Missing or Invalid Safety Relevant Value.` | The file still has `UNSPECIFIED` from the converter | Write `Yes` or `No` |
| `ATCVR-REQ-0007: Missing or Invalid Security Relevant Value.` | The file still has `UNSPECIFIED` from the converter | Write `Yes` or `No` |
| `ATCVR-REQ-0010: Missing Body.` | The `Body` line's text is blank | Write the requirement's text |
| `ATCVR-REQ-0011: Missing or Invalid Verification Method.` | The file still has `UNSPECIFIED` from the converter | Write `Test`, `Demonstration`, `Inspection`, or `Analysis` |
| `ATCVR-REQ-0012: Missing Verification Method Rationale.` | The method is other than `Test`, and the rationale line's text is blank | Write the rationale |
| `ATCVR-REQ-0016: Missing or Invalid Software Level and/or Level of Rigor.` | The file lacks a `Software Level` line | Add the line with the level |
| `ATCVR-REQ-0023: Non Existent Trace Parents:`, then an identifier | The parent is the export's reference, or a requirement that is not in the repository | Write the identifier of a requirement in the requirements folder |
| `unrecognized plugin_id`, then an id that starts with `plugins.`, from `validate` | `atc_config.yaml` names a plugin of the repository's own, and `PYTHONPATH` is not the top of the clone | Set `PYTHONPATH`, and run the command again. See Requirements Check. |
| `ATCVR-REQ-0029: Missing Parent Trace, Derived Rationale, or specified as Child Trace.` | The change request's requirement reference was blank in the export | Write a parent, or make the requirement derived with a `Derived Rationale` line |
| `Converted 0 change request records` | `ATC_CHANGE_REQUEST_EXPORT` names a folder that lacks export documents, or the terminal is in another folder than the top of the clone | Set the variable again in this terminal, from the top of the clone |
| A requirement file in the requirements folder lost your completed lines | The converter's `output_path` names the requirements folder, so the converter wrote over your copy | Set `output_path` to `./atc_output/change-requests`, take the file back with `git restore`, and run the converter again |
