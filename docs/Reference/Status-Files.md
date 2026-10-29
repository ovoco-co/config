# Status Files

This page shows the layout of the objectives sheet, which `cm record load objectives` reads. [Load The PI Objectives And Read The Predictability](../Tasks/Load-The-PI-Objectives-And-Read-The-Predictability.md) gives the steps.

## Objectives Sheet

The release train keeps each team's PI objectives for an increment in a sheet, with the business value the business owners gave each objective at planning, and at the increment's end the value it achieved. The sheet is a CSV file, which a spreadsheet program saves with Save As. In Excel, choose the type `CSV (Comma delimited)` or `CSV UTF-8`. The columns need commas between them. The first row has the column names, in any order, and capital letters in a name do not matter.

```text
Increment,Area path,Objective,Committed,Planned value,Achieved value
PI-63,Example\Team A,Plan the route by day,yes,8,8
PI-63,Example\Team A,Label the planning window,yes,5,3
PI-63,Example\Team A,Share the plan with the next shift,no,3,2
```

| Column | Contents |
| --- | --- |
| `Increment` | The program increment, as a Feature's increment field names it |
| `Area path` | The team's area path, as the server shows it in a work item's Area field |
| `Objective` | The objective, as the team wrote it at planning |
| `Committed` | `yes` for a committed objective, `no` for an uncommitted one |
| `Planned value` | The business value planned, a whole number from 1 to 10 |
| `Achieved value` | The business value achieved, a whole number from 1 to 10. Leave it empty until the increment's end. The column can be left out of a sheet loaded at planning |

The kit skips a row with an empty cell other than `Achieved value`, a `Committed` other than yes or no, a value that is not a whole number from 1 to 10, and a row that repeats an increment, team, and objective from a row above it. A sheet with a skipped row is not loaded. The kit names each skipped row with its line number in the report.
