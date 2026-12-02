# Service Files

`cm service register` reads the services sheet. The sheet is a CSV file, which a spreadsheet program saves with Save As. In Excel, choose the type `CSV (Comma delimited)` or `CSV UTF-8`. The columns need commas between them. The first row has the column names, in any order. Service Register on [Shared Services](../User-Guide/cm-kit/Shared-Services.md) gives the steps.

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
| `Host` | The computer the service runs on. You can leave it blank |
| `Version` | The version of the service's software. You can leave it blank |
| `Support End` | The day the service's support ends, written as year, month, and day with hyphens. Leave it blank for a service whose support has an open end |
| `Depends On` | The services this one needs, with a semicolon between them. Leave it blank for a service that stands alone. The CMDB module's exchange fills it from the Service's `dependsOn`, and from the services that provide a resource the service's own resources depend on |
| `Criticality` | How much you depend on the service, in your words. You can leave it blank |

The kit skips a row with a blank `Service` or `Owner`, and a row whose date is written another way. The kit skips a row that names a service a row above it named, also where that first row was skipped for another fault. A sheet with a skipped row is not loaded. The kit shows `Nothing written: correct the skipped rows and load the sheet again`, or on a dry run `A real run would write nothing: correct the skipped rows first`, names the row, and leaves the store as it was.

## Dependencies

A name in `Depends On` has to be the name of a service with a row of its own. The load report lists a name that lacks a row of its own on its `Unknown dependencies` line, and the load exits 1. A service that names itself is listed there too.

## Name Matching

The kit matches a service's name with capital letters and the spaces at either end set aside. It matches the rows of the sheet with each other that way, and a work item's service field with the sheet.
