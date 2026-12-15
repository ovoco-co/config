# Install Files

This page gives the layout of the files about the sites that run your product. For the files of the kit's own install, see [Kits](../Installation/Kits.md).

- The expected sheet says which release a site system should run. The configuration management lead loads it when a release is assigned to a site.
- The install table says which release it runs. The field service representatives report the installs, and the lead keeps them in the table.

The lead loads both files, and the kit lists the site systems that differ. See Expected Installs and Site Comparison on [Sites](../User-Guide/cm-kit/Sites.md), which give the steps.

Both are CSV files, which a spreadsheet program saves with Save As. In Excel, choose the type `CSV (Comma delimited)` or `CSV UTF-8`. The columns need commas between them. The first row has the column names. The columns can be in any order, and a name's capital letters do not matter.

## Expected Sheet

`cm install expect` reads this sheet. It has one row for a site system.

```text
Site,System,Release,Updates
North,Planner 1,Release-1.0.0-FR-B2,Update-A;Update-B
North,Planner 2,Release-1.0.0-FR-B2,
```

| Column | Contents |
| --- | --- |
| `Site` | The site's name |
| `System` | The system's name at that site |
| `Release` | The release the system should run |
| `Updates` | The updates the system should have, with a semicolon between them. Leave it blank for a system that runs its release alone |

The kit skips a row whose `Site`, `System`, or `Release` cell is blank, and a row that repeats a site system from a row above it. A sheet with a skipped row is not loaded. The kit names the row, shows `Nothing written: correct the skipped rows and load the sheet again`, and leaves the store as it was. A dry run shows `A real run would write nothing: correct the skipped rows first` in its place.

## Install Table

`cm install report` reads this table. It has one row for an install.

```text
Date,Site,System,Release,Updates,Media,Installed By,Case
2026-10-01,North,Planner 1,Release-1.0.0-FR-B2,Update-A;Update-B,Disc-14,R. Diaz,
```

| Column | Contents |
| --- | --- |
| `Date` | The day of the install, written as year, month, and day with hyphens, as in `2026-10-01` |
| `Site` | The site's name |
| `System` | The system's name at that site |
| `Release` | The release installed |
| `Updates` | The updates the system has after the install, with a semicolon between them |
| `Media` | The media the install used |
| `Installed By` | The person who installed it |
| `Case` | The number of the service case or work order the install was done under, where you have one. This column is optional. A table that leaves the column out keeps the case of an install the store has as it was |

The kit skips a row whose `Date`, `Site`, `System`, or `Release` cell is blank, a row whose date is written another way, and a row that repeats an install from a row above it in the same table. A sheet with a skipped row still has its other rows written, and the load exits 1. The kit knows an install by its site, system, date, and release. A row for an install it has replaces that install's other cells where they differ.

## Name Matching

The kit matches a site system across the sheet and the table by its site and its system. It ignores capital letters and spaces at either end, so `North` and `north ` are one site. The comparison shows the spelling of the expected sheet.
