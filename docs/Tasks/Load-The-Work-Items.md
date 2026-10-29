# Load The Work Items

Load the project's work items into the store, with the history of their states. Each revision keeps its iteration path, area path, story points, severity, and its state's category, and the store keeps each work item type's states with their categories and the project's iterations with their days, which the warehouse's metrics read. The configuration management lead or an analyst runs this after work items change on the server, and before a branch check. The work tracking server is Azure DevOps Server. [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) covers the load of commits and pull requests.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. [Set Up The Settings File](Set-Up-The-Settings-File.md) covers them.
- A personal access token for the server with the scope Work Items (Read). [Make A Personal Access Token](Make-A-Personal-Access-Token.md) gives the steps.

## Steps

1. Put the token in the `CM_TOKEN` environment variable, or in the variable the settings file's `token_variable` line names. `<token>` is the token's text, which the server shows once when you make the token. The kit reads the token from the variable and writes it to no file.

   PowerShell:

   ```powershell
   $env:<token-variable> = "<token>"
   ```

   Bash:

   ```bash
   export <token-variable>=<token>
   ```

   The command prints no line. The variable lasts until you close the terminal, so set it again in each terminal you open.

2. Run the load as a dry run, which reads the server and leaves the store unchanged.

   PowerShell:

   ```powershell
   cm record load work-items --dry-run
   ```

   Bash:

   ```bash
   cm record load work-items --dry-run
   ```

   The kit prints the load report. Its second line reads `Dry run: nothing written`. The `Read` line counts the work items the server returned, by type, and the project's iterations as `iteration`.

3. Run the load.

   PowerShell:

   ```powershell
   cm record load work-items
   ```

   Bash:

   ```bash
   cm record load work-items
   ```

   The kit prints the load report again, without the dry run line, and writes a copy under `output/reports`. [Reports](../Reference/Reports.md) explains the report's lines. One load serves the branch check, the unit test audit, and the status reports you run in the same session.

4. Read the status.

   PowerShell:

   ```powershell
   cm record status
   ```

   Bash:

   ```bash
   cm record status
   ```

   After a later load, each count has grown by the count the report's `New` line gave it. After a first load, the `work_item` and `work_item_state` rows show the counts on the report's `New` line. Those counts are larger than the count of work items on the `Read` line, and that is right. The kit keeps a `work_item` row for each revision of a work item, and a `work_item_state` row for each change of its state, so a work item that was edited often has a row for each edit.

## Check

Run the load again. The report's `New` line reads `work_item 0, work_item_state 0, iteration 0`, since the kit writes a fact once. The status is the same as before, apart from the `load_run` row, which counts the loads.

The load exits 0 when the `Parents absent from the store` line and the `Absent from the server` line both read `none`. It exits 1 when one of them names a work item, which [Reports](../Reference/Reports.md) explains, and when a line `States the server no longer lists:` names a state.

## Fill The Values Of An Earlier Store

A store loaded before the kit kept a revision's area path, story points, severity, state category, increment, change request type, Cause, Board Priority, found in release, and Duplicate Of link has those values empty, and so does a store loaded before the settings file named the `planned_increment_field` line or the change request type's field, and a load reads only the revisions the store lacks. Read every revision again once, and the load fills each value that differs on a revision the store has.

PowerShell:

```powershell
cm record load work-items --reload
```

Bash:

```bash
cm record load work-items --reload
```

The report's `New` line has `filled` with the count of revisions it filled. Run it again, and `filled` reads 0. A reload reads each work item's revisions, so it takes longer than a load.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Environment variable CM_TOKEN is not set`, or the same for the variable the `token_variable` line names | This terminal has no token in that variable | Set the variable, as in the steps |
| `<collection> refused the credential (401)` | The token is wrong, has expired, or lacks the scope | Make a token with Work Items (Read) and set the variable again |
| `Could not reach <collection>` | The server is down, or the address in the settings file is wrong | Open the address in a browser, and correct the `collection` line |
| `Settings file names no work_tracking.collection` | The settings file lacks the `work_tracking` section | Add the section |
| `No record store` | The store is missing from the workspace folder | Run `cm record create` |
| `record.db is in use by another run` | Another kit command is writing to the store | Wait for it to finish, then run the load again |
| `States the server no longer lists:` and a type and state, such as `Bug: Triaged` | The project's process dropped or renamed a state the store has a category for. The store keeps the category it had, so earlier revisions in that state keep counting the same way | Ask the project administrator whether the state was renamed. Where the state is gone, leave it as it is |
