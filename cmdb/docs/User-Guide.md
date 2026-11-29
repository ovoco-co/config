# User Guide

Each chapter of this part is one module of the work on the records. A chapter says what the module does and who does the work, then has a section for each task. The CM Lead does most of this work, and each keeping team fills in its workbook.

| Page | Subject |
| --- | --- |
| [Records](User-Guide/Records.md) | The data files, their check, and their load into the CM tables. |
| [Workbooks](User-Guide/Workbooks.md) | Each team's workbook of the records it keeps. |
| [Record Collection](User-Guide/Record-Collection.md) | The plan, the sources, and the waves that bring the program's records in. |
| [Round Trip](User-Guide/Round-Trip.md) | The database to files and back, and the day the database became the master record. |
| [Exchange](User-Guide/Exchange.md) | The files cm-kit reads, written from the records, and the person records proposed from cm-kit's accounts. |

## First Use

Do these once the workspace is started, in this order. `cm cmdb resume` checks them in the same order and names the next one.

| Section | Task | Done by |
| --- | --- | --- |
| Schema Fit on [Record Collection](User-Guide/Record-Collection.md) | Find where the site records differ from the site's paperwork, and change the schema to match. | CM Lead |
| Tables From Documents on [Records](User-Guide/Records.md) | Have the kit make draft records from the tables in your files, and check each value against its line. | CM Lead |
| Codex Drafts on [Record Collection](User-Guide/Record-Collection.md), under Component Outline | Have Codex outline the products, components, and programs the developer documentation describes, and find where each program installs. | CM Lead |
| Codex Drafts on [Record Collection](User-Guide/Record-Collection.md), under Record Drafts | Have Codex draft records from your files for the workbook. | CM Lead |
| Workbook Round on [Workbooks](User-Guide/Workbooks.md), under First Workbook | Fill the records in a workbook, and load them into a rehearsal database. | CM Lead |

After these, the CM Lead loads the records until the cutover. See Load on [Records](User-Guide/Records.md). After the cutover each change goes through a working set. See Amendment on [Round Trip](User-Guide/Round-Trip.md).

## Second Runs

`cm cmdb start` is done once for each workspace. Each section after it runs again by itself, in the same workspace, with the trial, the data files, and the database left as they are. Run only the section you want to do again. Its commands write the files that section makes again, and leave the other files as they are.

| Section | Result of a second run |
| --- | --- |
| CMDB-kit Workspace on Workspaces, in cm-kit's manual | With the same values, `cm cmdb start` prints that the folder is already started. With other values, it names each differing line. Either way it leaves the folder as it was. Where a part is missing, it makes that part alone. |
| Schema Fit on [Record Collection](User-Guide/Record-Collection.md) | Writes `trial\types.md` again. Taking the trial workbook into `trial\data` again adds and fills only what differs. The checks only read. |
| Tables From Documents on [Records](User-Guide/Records.md) | Writes the text of the files again. The tables workbook refuses to write over your map, so keep it or rename it. Making the records again adds the records the database lacks and fills blanks, and prints each value that differs, leaving the database's value as it is. |
| Record Drafts on [Record Collection](User-Guide/Record-Collection.md) | Codex writes `trial\mapping.md`, `trial\findings.md`, and the files in `trial\data` again, over the files of the last draft. A type's file the second draft leaves unwritten stays in `trial\data`, so delete that folder first to draft again from the start. |
| Component Outline on [Record Collection](User-Guide/Record-Collection.md) | Codex writes `trial\outline.md` and `trial\install-places.md` again, over the files of the last outline. |
| First Workbook on [Workbooks](User-Guide/Workbooks.md) | Writing a workbook refuses a file that exists, so give the workbook another name. Taking a workbook in again fills the blank values and adds the rows the records lack. A value that differs from the recorded one replaces it where its grade is higher, and is otherwise left out or printed as a mark. The same workbook taken in twice leaves the files as the first run left them. |
| CMDB-kit Manual on Filled Manuals, in cm-kit's manual | Writes the filled copy again, in place of the last filled copy. |
| CM Tables on CM Tables, in cm-kit's manual | Creates only what the database lacks. The plan and the check only read. |
| Load on [Records](User-Guide/Records.md) | Adds and changes only the rows that differ from the data files. It names each row the database has and the files lack, and leaves that row in place. |

To do the sections again from the first, delete the workspace folder's contents. To clear the database too, rebuild it. Both are on Rehearsals, in the Maintenance part of cm-kit's manual.
