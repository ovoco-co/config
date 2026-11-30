# Media Log

Read the platform team's media log into the CM database. The configuration management lead does the work, and the platform team answers the questions it raises. The media log is a workbook with a sheet for each year. Each row is a piece of media the team took under control: a disc or a drive, with its number, its title, and what became of it.

## Before You Begin

- cm-kit and cm-kit-platform installed. See Platform Module on [Kits](../../Installation/Kits.md).
- The CMDB module set up in the workspace. See Commands, in the CMDB module's Reference.
- The media log's workbook, as the platform team keeps it.

## Log Reading

Read the log into an empty folder. `<workbook>` is the log's file, and `<folder>` is a folder with no file in it.

PowerShell:

```powershell
cm platform read media-log <workbook> --out <folder>
```

Git Bash:

```bash
cm platform read media-log <workbook> --out <folder>
```

The kit shows how many records it read, then each question, then the line `Wrote <n> decision files and <n> questions to <folder>`.

The kit reads each sheet whose heading row has `Assigned Media Number`, and finds each column by its heading's first words. Each row with a media number is a Transfer Media record, named by the number and the date it came under control. A disc gets the media type `Optical Disc`, and a drive gets `Removable Drive`. Media marked destroyed gets the disposition `Destroyed`, with the date it went to security. A master copy, or a copy kept in house, gets `Retained`. The record's description keeps what the log says of the media in its own words, its final disposition among them.

## Decision Entry

Check what the add would do, then enter the records.

PowerShell:

```powershell
cm cmdb records add --from <folder> --dry-run
cm cmdb records add --from <folder>
```

Git Bash:

```bash
cm cmdb records add --from <folder> --dry-run
cm cmdb records add --from <folder>
```

The dry run shows a line for each file, `added`, `unchanged`, or `refused` with the reason, then the totals. Before the cutover the add writes the data files. After it, the add writes the CM database, and checks for a backup first.

## Questions

Send `questions.csv` from the folder to the platform team. It has the columns of a team workbook's Questions sheet. The kit asks a question for each of these.

- A final disposition that names a place the media went, such as a contractor or the contract sites, once for each wording with its count of rows.
- A media type the kit cannot place.
- The marking that a media number's first letter stands for.

The kit still writes each record. Enter an answer by a working set, or by the next reading of the log.
