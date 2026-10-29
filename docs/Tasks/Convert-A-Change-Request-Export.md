# Convert A Change Request Export

Record the change requests of an export from the customer's tracker, and make a Feature and a feature branch for each one. The requirements developer does this after an export arrives. ATC writes the requirement file of a change request from the same export, as [Write Requirement Files From A Change Request Export](Write-Requirement-Files-From-A-Change-Request-Export.md) shows, and [ATC](../Concepts/ATC.md) says how the two tools divide the work. [Changes](../Concepts/Changes.md) explains what a change request becomes on the server, and [Export Format](../Reference/Export-Format.md) shows the layout of a document the kit reads.

The create step makes a Feature for a change request that has none on the server. A project can have its change requests on the server already, as work items of a type of its own. Where the configuration management lead names that type in the settings file's `change_types` line, the kit reads those items as changes, and the create step can make the new ones as that type with the `feature_type` line of the `intake` section. Where the line does not name it, the create step makes a Feature beside each one, and the configuration management lead settles whether the older items are closed or parented under the Features. [Settings File](../Reference/Settings-File.md) gives both lines.

## Prerequisites

- The kit installed, with its environment active in your terminal. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) shows both.
- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. The settings file has the `code` section. The configuration management lead made the folder and tells you its place. Where the lead keeps a workspace folder for each project, run this page in the folder of the project the export is for.
- The export folder, with one document for a change request, as the tracker wrote it. You take the export from the customer's tracker, or the customer sends it to you. [Export Format](../Reference/Export-Format.md) shows the layout of a document.
- A field on the Feature work item type for the change request's number, and one for each other export field you want copied. [Server Requirements](../Reference/Server-Requirements.md) says how a field gets its reference name.
- `Edit work items in this node` on the project's area, and `Contribute` and `Create branch` on the repository, which let the create step make a Feature and its branch. [Server Requirements](../Reference/Server-Requirements.md) lists them under Permissions. Where the server refuses the create, the project administrator gives the permission.
- A personal access token with the scopes Work Items (Read and write) and Code (Read and write), in the `CM_TOKEN` environment variable or in the variable the settings file's `token_variable` line names. [Load The Work Items](Load-The-Work-Items.md) shows how to set the variable. The convert command reads no server. The step that lists the fields and the create command need the token.

## Steps

1. Find the reference name of each Feature field the export fills. The project administrator set up the Feature's fields, or the pipeline engineer or the configuration management lead did in their place. That person tells you which field takes the change request's number, and which takes each other export field you want copied, by the names the Feature's form shows. The kit needs each field's reference name, which the form does not show. List the fields, with the token set. `<text>` is a word of the field's name, such as `Number`.

   PowerShell:

   ```powershell
   cm record fields Feature | Select-String <text>
   ```

   Bash:

   ```bash
   cm record fields Feature | grep -i <text>
   ```

   The kit prints the rows that have the word. A row has the field's name as the form shows it, then its reference name. A field your project added has a reference name such as `Custom.ChangeRequestNumber`. Where no row is the field you were told, the Feature type lacks it, and [Server Requirements](../Reference/Server-Requirements.md) says how a field is added.

2. Add the `intake` sections to `settings.toml`. Open the file in a text editor, put this block at the end of the file with your own values in place of the angle brackets, and save the file. Where the file has an `[intake]` line already, change the lines under it in place of adding the block, since TOML refuses a file that declares a section twice.

   PowerShell:

   ```powershell
   notepad settings.toml
   ```

   Bash:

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
   | `<server-number-field>` | The reference name of the Feature field the number is written to, such as `Custom.ChangeRequestNumber`, from the step that lists the fields |
   | `<export-field>` and `<server-field>` | Another export field to copy to the Feature, and the reference name of the Feature field it goes to. Add a line for each field you want copied |

   `number_field` names the export row with the change request's number, and `reference_field` names the row with the requirement the change request is filed against. The block gives them the names `Formal Number` and `Requirement Reference`, because ATC's converter reads the rows of those names when it writes the requirement file of the same change request, as [Write Requirement Files From A Change Request Export](Write-Requirement-Files-From-A-Change-Request-Export.md) shows. With the same names, both tools read the same rows, and `cm intake list` looks for the file ATC names. [Export Format](../Reference/Export-Format.md) shows the rows in a document.

   A line of the `intake.fields` section ties one export field to one field of the Feature. The name on the left is the export field as a document's field table spells it. The value on the right is the reference name of the Feature field that takes it, and not the name the form shows.

   The conversion keeps the value of each export field the section names, and no other, and the create step writes the kept values to the Feature. So write the section before you convert, and convert the export again after you add or change a line. The convert and the list commands run without the section, and the conversion then keeps no value for the Feature's other fields.

3. Record each change request's category, where you want it in the reports. The category is `ER` for an enhancement request or `DR` for a discrepancy report, and the export has it in the field for the change request's type, its CR Type. Add a `category_field` line to the `intake` section, and an `intake.categories` section with a line for each value that field has in the export, with your values in place of the angle brackets. The `intake` section then reads like this, and the `intake.fields` section stays as the step before wrote it.

   ```toml
   [intake]
   export_type = "<export-type>"
   number_field = "Formal Number"
   reference_field = "Requirement Reference"
   category_field = "<category-field>"

   [intake.categories]
   "<cr-type>" = "ER"
   ```

   `<category-field>` is the name of the export field with the CR Type, and `<cr-type>` is one value of that field. Convert the export again after you add or change a line of the categories section. [Settings File](../Reference/Settings-File.md) gives the lines under Intake Section and Intake Categories Section. Without the categories section, give the CR Type field a line in the `intake.fields` section instead, and the traceability matrix shows the CR Type itself.

4. Convert the export as a dry run. `<export-folder>` is the folder the documents are in.

   PowerShell:

   ```powershell
   cm intake convert <export-folder> --dry-run
   ```

   Bash:

   ```bash
   cm intake convert <export-folder> --dry-run
   ```

   The kit prints the conversion report with the line `Dry run: nothing written`. The `Converted` line lists the change requests it would record. The `Skipped` line lists the documents it leaves out, with the reason for each.

5. Convert the export.

   PowerShell:

   ```powershell
   cm intake convert <export-folder>
   ```

   Bash:

   ```bash
   cm intake convert <export-folder>
   ```

   The kit records the change requests in the store and prints the report. It writes no file. The command exits 1 when the report lists a skipped document or an unresolved reference, so read those lines before you go on.

6. Create the Features and branches as a dry run. This command reads the server and creates no work item.

   PowerShell:

   ```powershell
   cm intake create --dry-run
   ```

   Bash:

   ```bash
   cm intake create --dry-run
   ```

   The kit prints one line for a change request. The line reads `to create`, or `found` with a Feature's id where a Feature on the server has the number already.

   The dry run checks each field's name and not its values. A Feature field that takes a fixed list of values, such as the field for the CR Type, refuses a value outside its list on the real run alone, and the Features before that one are made by then. So compare the export's values for such a field with the field's list before you create. `cm record fields Feature` prints the list in its `Allowed values` column, the values divided by semicolons.

   The dry run also checks the `intake.fields` section against the Feature type's fields. Where the value on a line is not the reference name of one of them, the kit prints a message that starts `Settings file intake.fields` in place of the report, one line for each wrong line, and exits 2 with no Feature and no branch made and the store as it was. The real run makes the same check before it makes a Feature. The Failures table has each message with its fix. Correct the settings file and run the dry run again before you go on.

7. Create them.

   PowerShell:

   ```powershell
   cm intake create
   ```

   Bash:

   ```bash
   cm intake create
   ```

   The kit prints one line for a change request. The line reads `created` with the new Feature's id and `branch created`, or it reads `found`. Where the server refuses a Feature, the line reads `refused` with the server's reason, and the command exits 2 after it has handled the other change requests.

8. Hand the Features on. Give the product owner the ids on the `created` lines, for approval, and give the developers the branch names, which are the same ids. The server tells neither of them that a Feature exists. Where the settings file lists approvers, the owner is one of them, and the configuration management lead keeps that list, as [Server Requirements](../Reference/Server-Requirements.md) says under Approved State.

   A Feature the create step makes has a title, which is the change request's number and then the document's title, and the fields the `intake.fields` section maps. Its description is the text of the document's `## Description` section, where the document has one. Where the settings file has the `atc.requirement_field` line, the create step writes into that field the id of the change request's requirement, as ATC's converter names it: the document's `Formal Number`, or the key in `[#...]` on its title line where it has none.

## Report Lines

| Line | Meaning for you |
| --- | --- |
| `Converted` | The change requests the kit recorded or changed in this run |
| `Unchanged` | The change requests that read the same as the last time |
| `Skipped` | The documents left out for a fault, each with the reason. Correct the document and convert again. Where the reason is that no line of `intake.categories` names the document's CR Type, add the line in place of changing the document. The command exits 1 while this line names a document |
| `Other types` | The documents of another type than your change requests, such as an assessment. They are left out on purpose and need no action |
| `Unresolved references` | The change requests that name no requirement. Ask the customer, who files the request, for the reference. The change request stays on the line until an export that names the reference is converted |

[Reports](../Reference/Reports.md) has the same lines, and the columns of `cm intake list`.

## Check

Run `cm intake create` again. The lines read `found`, and the server has no second Feature.

Then list the change requests.

PowerShell:

```powershell
cm intake list
```

Bash:

```bash
cm intake list
```

The kit prints a table with one row for a change request, with the Feature's id in the `Feature` column. The `Approved by` and `Approved at` columns fill in after the product owner approves the Feature on the server and the work item load has run, as [Load The Work Items](Load-The-Work-Items.md) gives it. That part of the check comes after the approval, so run the list again then.

Where the settings file has the `atc.requirements` line, the table has the column `Requirement file`. The column reads `found` where ATC's file for the change request is in the folder the line names. ATC names the file by the document's `Formal Number`, or by the key in `[#...]` on its title line where it has none, followed by `.req.md`. The column reads `missing` where the file is not there. That folder is the requirements folder of the configuration management lead's clone, so the column says what the branch that clone has checked out has. A file that is still on your branch reads `missing` until the lead checks that branch out, or until the branch's pull request completes and the lead's clone has the integration branch. Where the table lacks the column, ask the lead to add the line, as [Use ATC With The Kit](Use-ATC-With-The-Kit.md) shows, and tell the lead the repository's requirements folder, since repositories name it differently.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No export documents in <export-folder>` | The folder is missing, or it has no file ending in `.md` | Correct the folder in the command |
| `Environment variable CM_TOKEN is not set`, or the same for the variable the `token_variable` line names | This terminal has no token in that variable. The list of fields and the create step need one | Set the variable, as [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) gives under Later Terminals |
| `Skipped:` names a document with `cannot name a file` | The change request's number has a slash or another character a filename cannot have | Have the number corrected in the tracker and exported again |
| `Skipped:` names a document with `not UTF-8 text` | The document is saved in another encoding | Save it as UTF-8 |
| `Settings file names no intake.export_type`, or another `intake` line | The `intake` section lacks that line | Add the line, as in the step that adds the `intake` sections |
| `Settings file maps no server field for`, then the name on the `number_field` line | The `intake.fields` section lacks a line for the number field | Add the line, as in the step that adds the `intake` sections |
| `Skipped:` names a document with `is in no line of intake.categories` | The `intake.categories` section has no line for the document's CR Type, the value of the field `category_field` names | Add the line, with `ER` or `DR`, and convert again. A change request the store had from an earlier conversion stays in the store with no category until then |
| `Settings file intake.categories."<cr-type>" has to be ER or DR` | A line of the section has another value | Write `ER` or `DR` |
| `Settings file names no intake.category_field; the intake.categories section maps its values` | The categories section is there and the `category_field` line is not | Add the line to the `intake` section |
| The create step prints `skipped (no category)` and exits 1 | The categories section is there, and the change request has no category. Its CR Type has no line, or the export was not converted since the section was added | Add the line, convert the export again, and run the create step again |
| `Branch <integration-branch> is not in <repository>` | The repository has no branch with the name on the `integration_branch` line | Correct the line in the settings file |
| `<number>: refused`, then the server's reason | The server refused the Feature. A common reason is a Feature field that takes a fixed list of values, where the export's value is missing from the list | Have the list on the server and the values in the tracker brought into line, then run the create command again |
| `Settings file intake.fields`, then a line of the section, then `is the name the Feature form shows; type the reference name` and a reference name | The line has the field's name as the Feature's form shows it, where the reference name goes. The kit stopped before it made a Feature | Type the reference name from the message on that line, in place of the form's name. Then run the create command again |
| `Settings file intake.fields`, then a line of the section, then `the Feature type has no field with the reference name` and the value on the line | The value on the line is the reference name of no field on the Feature type. A mistyped name is the usual cause. The kit stopped before it made a Feature | Run `cm record fields Feature`, find the field, and correct the reference name on that line. Where no row is the field, the Feature type lacks it, and [Server Requirements](../Reference/Server-Requirements.md) says how a field is added. Then run the create command again |
| `Settings file intake.fields`, then a line of the section, then `the server spells the reference name` and a reference name | The value on the line has other capital letters than the field's reference name on the server. The kit stopped before it made a Feature | Type the reference name as the message spells it. Then run the create command again |
| `Project <project> has no work item type`, then a name | The `feature_type` line of the `intake` section names a work item type the project lacks | Correct the line, or remove it to have the kit make a Feature |
| A line of the create report ends `absent fields`, then an export field's name | The document has no field of that name. The name on the left of the `intake.fields` line is spelled another way than the document's field table spells it, or the export was converted before the line was in the section | Correct the name on the line, then convert the export again. Where the document itself lacks the field, the words stay on the report line, and the kit makes the Feature without that value |
| `is not valid TOML: Cannot declare`, then `intake` and `twice` | The file has the `[intake]` line or the `[intake.fields]` line twice | Open the file, move the lines under the second one up under the first, and delete the second |
| `is not valid TOML: Invalid statement`, then a line number at the end of the file | The lines at the end of the file were saved in another encoding than UTF-8, such as by `>>` or `Out-File -Append` in Windows PowerShell | Open the file in a text editor, delete what was added at its end, and save the file as UTF-8. Then add the lines in the editor, as the step that adds the `intake` sections shows |
