# Apply A Model Change

Bring a store up to a later version of the kit, which can keep record types the store has no table for. The configuration management lead does this after installing a later wheel. A record type is a kind of record the kit keeps, with a table of its own in the store. [Record Store](../Concepts/Record-Store.md) explains the store.

## Prerequisites

- The later wheel in a folder on the computer. [Build The Kit Wheel Folder](Build-The-Kit-Wheel-Folder.md) says how to make it.
- The workspace folder with its store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs.

## Steps

1. Install the later wheel over the one you have. The `--force-reinstall` option replaces the installed kit even where the wheel has the same version number. `<kit-env>` is the folder of the kit's virtual environment, and `<wheel-folder>` is the folder the later wheel is in.

   PowerShell:

   ```powershell
   <kit-env>\Scripts\pip install --force-reinstall --no-index --find-links <wheel-folder> cm-kit
   ```

   Bash:

   ```bash
   <kit-env>/bin/pip install --force-reinstall --no-index --find-links <wheel-folder> cm-kit
   ```

   The output has the line `Successfully installed cm-kit-<version>` at or near its end.

2. Add the tables the store lacks.

   PowerShell:

   ```powershell
   cm record create
   ```

   Bash:

   ```bash
   cm record create
   ```

   The kit prints `record.db exists; added`, then the count of record types it added, and of columns where it added any. It prints `record.db exists; nothing changed` when the store already has each table and column. Most commands add a missing table as they start, so the store may have the tables already when you reach this step.

3. Read the status.

   PowerShell:

   ```powershell
   cm record status
   ```

   Bash:

   ```bash
   cm record status
   ```

   The kit prints one row for a record type. A record type that was added has `0` in its `Rows` column.

## Check

The rows the store had before are still there, with the counts they had. The kit adds tables and changes no row.

To see the record types and their fields, list them.

PowerShell:

```powershell
cm record types
```

Bash:

```bash
cm record types
```

[Records](../Reference/Records.md) is the same list as a page.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No settings file` | The terminal is in another folder than the workspace folder | Go to the workspace folder |
| `No record store`, from the status | The workspace folder has no store yet | Run `cm record create`, which makes one |
| `Could not find a version that satisfies the requirement cm-kit` | The later wheel is missing from `<wheel-folder>` | Copy the wheel there |
