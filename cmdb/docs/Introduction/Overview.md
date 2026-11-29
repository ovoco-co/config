# Overview

The kit is the CMDB module of the command-line program `cm`, typed as `cm cmdb`. It keeps one CM database on SQL Server, with the configuration items in the schema `cm`. cm-kit builds the reporting warehouse from those tables. The model folder states the record types and their attributes, and the command plans every table from it.

## Workspace

The kit works in cm-kit's workspace, and keeps its own files in the folder `cmdb` in it. Its settings are the `cmdb` section of cm-kit's settings, in `cm-local.toml` in the app's workspace, or in `settings.toml` in a workspace with a single settings file. cm-kit's `workspace` section names the workspace and the security domain it is in. The `cmdb` section names the SQL Server, the CM database, and how to sign in. It also names the model folder. [Settings File](../Reference/Settings-File.md) lists every line. The command finds the workspace by `cm --workspace`, then by the variable `CM_WORKSPACE`, then by the folder the terminal is in.

The command writes the scripts it makes under `cmdb/output/scripts` in the workspace. Every other result goes to the database, to the data folder, or to a file or folder you name.

## Modules

| Module | What it does |
| --- | --- |
| CM Tables on [Records](../User-Guide/Records.md) | Plans the CM tables from the model, writes the script that builds them, and creates what a database lacks |
| Data Files on [Records](../User-Guide/Records.md) | Checks the data files against the model and loads them into the CM tables |
| Working Sets on [Round Trip](../User-Guide/Round-Trip.md) | Takes the database to a folder of files and back, records the cutover, backs up, and rebuilds |
| Team Workbooks on [Workbooks](../User-Guide/Workbooks.md) | Writes each team's workbook of the records it keeps, and takes the returned workbook in |
| Exchange Files on [Exchange](../User-Guide/Exchange.md) | Writes the sheets cm-kit loads, from the records |

## Results

Every command prints its result for a person. With `--json` before the module name, it prints the result as JSON for a script. Each command ends with an exit code: 0 when its output is for reading alone, 1 when it lists an item for a person to decide, and 2 when it could not run. Exit Codes on [Commands](../Reference/Commands.md) gives the detail.

## Sign-In

The command signs in to SQL Server with a SQL login or with the Windows account you are signed in as. The `cmdb` section names which. It reads a password from a variable you set in the terminal.
