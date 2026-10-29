# Service Files

This page shows the layout of the services sheet, which `cm service register` reads. The sheet is a CSV file, which a spreadsheet program saves with Save As. In Excel, choose the type `CSV (Comma delimited)` or `CSV UTF-8`. The columns need commas between them. The first row has the column names, in any order. [Register The Shared Services](../Tasks/Register-The-Shared-Services.md) gives the steps.

## Services Sheet

The sheet has one row for a shared service.

```text
Service,Owner,Host,Version,Support End,Depends On,Criticality
Work Tracking,K. Osei,server-1,2022.1,2027-01-10,Database,High
Database,K. Osei,server-4,2019,2026-12-01,,High
```

| Column | Contents |
| --- | --- |
| `Service` | The service's name. The work items that ask for the service spell it the same way |
| `Owner` | The person who keeps the service |
| `Host` | The computer the service runs on. You can leave it empty |
| `Version` | The version of the service's software. You can leave it empty |
| `Support End` | The day the service's support ends, written as year, month, and day with hyphens. Leave it empty for a service with no end of support |
| `Depends On` | The services this one needs, with a semicolon between them. Leave it empty for none |
| `Criticality` | How much you depend on the service, in your words. You can leave it empty |

The kit skips a row with an empty `Service` or `Owner`, and a row whose date is written another way. Where a later row names a service again, the kit skips the later row. A row already skipped for another fault does not count, so a repeat of its service is reported only once you correct that row. A sheet with a skipped row is not loaded. The kit prints `Nothing written: correct the skipped rows and load the sheet again`, or on a dry run `A real run would write nothing: correct the skipped rows first`, names the row, and leaves the store as it was.

## Dependencies

A name in `Depends On` has to be the name of a service with a row of its own. The load report lists a name with no row on its `Unknown dependencies` line, and the load exits 1. A service that names itself is listed there too.

## Name Matching

The kit matches a service's name without regard to capital letters or to spaces at either end. It matches the rows of the sheet with each other that way, and a work item's service field with the sheet.
