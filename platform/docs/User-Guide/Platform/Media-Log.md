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

The kit shows how many records it read, then a `Left out:` line for each row and each sheet it left out, then each question, then the line `Wrote <n> decision files and <n> questions to <folder>`.

The kit reads each sheet whose heading row has `Assigned Media Number`, and finds each column by its heading's first words. Each row with a media number is a Transfer Media record, named by the number and the date it came under control, or by the number alone where the row gives no date. A disc gets the media type `Optical Disc`, and a drive gets `Removable Drive`. A master copy, a copy kept in house, or media kept in a room or a building gets `Retained`. The record's description gives the sheet, then what the log says of the media in its own words, its final disposition among them.

Media gets the disposition `Destroyed`, with the date it went to security, where the final disposition has the word `destroyed`. Where `to be`, `will be`, `not`, `never`, `pending`, or `awaiting` comes before the word, the team still has the media, and the kit reads the wording without the word.

The kit reads a date written year first, such as `2025-01-09`, or month first, such as `01/09/2025`. `NA`, `N/A`, and an empty cell are no date. The kit keeps each other date in the description as the log lists it, and asks for the date.

A `Left out:` line names a row with a filled cell and no media number that has a digit, such as the form's example row, or a sheet with no heading row. Check each line against the log.

## Decision Entry

Enter the records from the folder by the steps of Decision Entry on [Software List](Software-List.md). Back up the data folder, check what the add would do, enter the records, and load them into the CM tables. After the cutover you skip the backup and the load.

## Questions

Send `questions.csv` from the folder to the platform team. It has the columns of a team workbook's Questions sheet. The kit asks a question for each of these.

- A final disposition that names a place the media went, such as a contractor or the contract sites, once for each wording with its count of rows.
- A media type the kit cannot place.
- The marking that a media number's first letter stands for.
- A date entered into control that the kit cannot read, and a date turned in to security that it cannot read on destroyed media, once for each record.

The kit still writes each record. Enter an answer by a team workbook or a working set.

## Later Reading

Read the log again when the team adds rows to it, and enter the folder by the same steps. The add enters the rows the log gained. It shows `unchanged` for a record already entered whose row reads the same. Where the team changed a row already entered, the add refuses that record and names the values that differ. Enter that change by a team workbook or a working set.
