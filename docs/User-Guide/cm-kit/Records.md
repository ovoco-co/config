# Records

Record keeps the store and loads it from the server. The configuration management lead or an analyst runs it. The other modules read what Record loads, so its loads run first. The store is the database where the kit keeps what it has read from the server. [Records](../../Reference/Records.md) lists the record types and their fields.

## Before You Begin

- A terminal in the workspace folder, with the kits' environments on. See New Terminal on [Workspaces](../../Installation/Workspaces.md).

## Work Item Load

Load the project's work items into the store, with the history of their states. Each revision keeps its iteration path, area path, story points, severity, and its state's category, and the store keeps each work item type's states with their categories and the project's iterations with their days, which the warehouse's metrics read. The configuration management lead or an analyst runs this after work items change on the server, and before a branch check. The work tracking server is Azure DevOps Server. Branch List on [Change Control](Change-Control.md) covers the load of commits and pull requests.

This section needs the following.

- A personal access token for the server with the scope Work Items (Read). [Tokens](../../Installation/Tokens.md) gives the steps.

### Token

Put the token kept in Credential Manager as `cm-kit/CM_TOKEN`, or as `cm-kit/` and the name the settings file's `token_variable` line gives. `<token>` is the token's text, which the server shows once when you make the token. The kit reads the token from the variable each time a command runs.

PowerShell:

```powershell
$env:<token-variable> = "<token>"
```

Git Bash:

```bash
export <token-variable>=<token>
```

The next prompt appears when the command ends. The variable lasts until you close the terminal, so set it again in each terminal you open.

### Dry Run

Run the load as a dry run, which reads the server and leaves the store unchanged.

PowerShell:

```powershell
cm record load work-items --dry-run
```

Git Bash:

```bash
cm record load work-items --dry-run
```

The kit shows the load report. Its second line reads `Dry run: nothing written`. The `Read` line counts the work items the server returned, by type, and the project's iterations as `iteration`.

### Load

Run the load.

PowerShell:

```powershell
cm record load work-items
```

Git Bash:

```bash
cm record load work-items
```

The kit shows the load report again, minus its dry run line, and writes a copy under `output/reports`. [Reports](../../Reference/Reports.md) explains the report's lines. One load serves the branch check, the unit test audit, and the status reports you run in the same session.

### Status

Read the status.

PowerShell:

```powershell
cm record status
```

Git Bash:

```bash
cm record status
```

After another load, each count has grown by the count the report's `New` line gave it. After a first load, the `work_item` and `work_item_state` rows show the counts on the report's `New` line. Those counts are larger than the count of work items on the `Read` line, and that is right. The kit keeps a `work_item` row for each revision of a work item, and a `work_item_state` row for each change of its state, so a work item that was edited often has a row for each edit.

### Values A Store Lacks

A store loaded before the kit kept a revision's area path, story points, severity, state category, increment, change request type, Cause, Board Priority, found in release, and Duplicate Of link has those values blank, and so does a store loaded before the settings file named the `planned_increment_field` line or the change request type's field. A load reads the revisions the store lacks, and leaves the ones it has. Read every revision again once, and the load fills each value that differs on a revision the store has.

PowerShell:

```powershell
cm record load work-items --reload
```

Git Bash:

```bash
cm record load work-items --reload
```

The report's `New` line has `filled` with the count of revisions it filled. Run it again, and `filled` reads 0. A reload reads each work item's revisions, so it takes longer than a load.

### Result

Run the load again. The report's `New` line reads `work_item 0, work_item_state 0, iteration 0`, since the kit writes a fact once. The status shows the same counts as the first time, apart from the `load_run` row, which counts the loads.

The load exits 0 when the `Parents absent from the store` line and the `Absent from the server` line both read `none`. It exits 1 when one of them names a work item, which [Reports](../../Reference/Reports.md) explains, and when a line `States the server no longer lists:` names a state.

## Model Export

Write the kit's own model as files a modeling tool such as Cameo imports. The configuration management lead does this for the modeler, after the kit gains a module or a record type. The files name the capabilities, the modules that serve them, and the record types each module owns. [Overview](../../Introduction/Overview.md) describes the modules.

This section needs the following.

- The workspace folder with its settings file, and the terminal in that folder. [Workspaces](../../Installation/Workspaces.md) says what another terminal needs. This command reads the settings file, so it runs in a workspace folder before its first load. With a single settings file, it runs whether the token variable is set or unset. In the app's workspace, it needs a token with Code (Read), to read the repositories' settings. See Scopes on [Tokens](../../Installation/Tokens.md).

### Files

Write the files.

PowerShell:

```powershell
cm record model
```

Git Bash:

```bash
cm record model
```

The kit shows the paths of the files it wrote under `output/cameo` in the workspace folder. They are `elements.csv`, `relations.csv`, and `model.xmi`.

### Delivery To The Modeler

Give the files to the modeler. `model.xmi` is the whole model as one UML file in the XMI format, which the modeler opens with the modeling tool's UML XMI import. The CSV files have the same elements and relations as tables, for a tool's CSV import, where the modeler maps the columns in the tool.

`elements.csv` has the columns `Kind`, `Name`, and `View`. A row is a capability, a module, or a record type. For a module, the `View` column names the framework view the module creates. For a record type it reads `Rs-If Resources Information Model`, and for a capability it is blank.

`relations.csv` has the columns `From`, `Relation`, and `To`. A row says which capability a module serves, or which record type a module owns.

`model.xmi` has a package named `Capabilities` and one named `Modules`. A capability is a class, and a module is a component with a note that names the framework view it creates. The package `Record Types` has a class for each record type, with its fields as attributes and a note on each. The package `Relations` has a dependency named `serves` or `owns` from a module to the capability or the record type. The file is plain UML, with the elements of UML alone, so the modeler applies the framework's stereotypes in the tool. The identifiers in the file stay the same from run to run.

Run the command again after an upgrade of the kit. It writes the files again from the kit's own definitions, in place of the files it wrote before.

## Examples

On the development computer, `cm record model` wrote its files under `output\cameo` of the lead's workspace, `C:\cm\projects\cm-workspace`. It ran in PowerShell with the kit installed in `C:\cm\env\kit-env`, then in Bash with the same wheel installed in WSL. The two `model.xmi` files were the same, byte for byte.

```text
PS C:\cm\projects\cm-workspace> cm record model
C:\cm\projects\cm-workspace\output\cameo\elements.csv
C:\cm\projects\cm-workspace\output\cameo\relations.csv
C:\cm\projects\cm-workspace\output\cameo\model.xmi
```

The file's first lines name the UML 2.5 namespace, `http://www.omg.org/spec/UML/20131001`. Eclipse UML2 5.0, the open implementation of UML 2.5 that the Papyrus modeling tool is built on, loaded the file with its UML XMI reader, and reported zero errors and zero warnings. It found the model and its four packages.

```text
Model: Configuration Management Kit
Package Capabilities: classes 12, components 0, dependencies 0, attributes 0
Package Modules: classes 0, components 13, dependencies 0, attributes 0
Package Record Types: classes 70, components 0, dependencies 0, attributes 507
Package Relations: classes 0, components 0, dependencies 83, attributes 0
```

Its check of the model gave one warning: the members of the package `Relations` are not distinguishable within it. The dependencies there share the names `serves` and `owns`. A tool can show the same warning on import. The dependencies stay as they are, each from its module to its capability or record type.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `CM_TOKEN is not set, and Credential Manager has no cm-kit/CM_TOKEN`, or the same for the variable the `token_variable` line names | Credential Manager has no token for your account, and the terminal has no variable | Store the token. See Stored Token on [Tokens](../../Installation/Tokens.md). |
| `<collection> refused the credential (401)` | The token is wrong, expired, or lacks the scope | Make a token with Work Items (Read) and store it again. See Stored Token on Tokens. |
| `Could not reach <collection>` | The server is down, or the address in the settings file is wrong | Open the address in a browser, and correct the `collection` line |
| `Settings file names no work_tracking.collection` | The settings file lacks the `work_tracking` section | Add the section |
| `No record store` | The store is missing from the workspace folder | Run `cm record create` |
| `record.db is in use by another run` | Another kit command is writing to the store | Wait for it to finish, then run the load again |
| `States the server no longer lists:` and a type and state, such as `Bug: Triaged` | The project's process dropped or renamed a state the store has a category for. The store keeps the category it had, so the revisions already in that state keep counting the same way | Ask the project administrator whether the state was renamed. Where the state is gone, leave it as it is |
| `Settings file <workspace-folder>/settings.toml is not valid TOML` | The settings file has a fault | Correct the line the message names. See Troubleshooting on [Workspaces](../../Installation/Workspaces.md). |
| `is not a record store`, or `is a folder` | The file named `record.db` is not a store the kit made | Move it away, then run `cm record create` |
| `Run: cm record create` on cm-kit Workspace | The folder lacks `record.db`, or the store has a lower format number than the kit and lacks a table or a column | Run `cm record create`. See [Upgrades](../../Maintenance/Upgrades.md). |
| `No settings file` | The terminal is in another folder than the workspace folder | Go to the workspace folder |
