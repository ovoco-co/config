# Excerpt Files

The Excerpt module reads the sheets below and writes the file after them. A sheet is a CSV file, which a spreadsheet program saves with Save As. In Excel, choose the type `CSV (Comma delimited)` or `CSV UTF-8`. The columns need commas between them. Its first row has the column names.

## Map Sheet

`cm excerpt map` reads this sheet. A row gives a path pattern and the component its files belong to.

```text
Pattern,Component
src/planner/route/*,Route Engine
src/planner/*,Planner
docs/*,Documentation
```

| Column | Contents |
| --- | --- |
| `Pattern` | The path of a file in the repository, with forward slashes, starting at the repository's top folder, such as `src/app/main.py`. A `*` stands for any run of characters, slashes among them |
| `Component` | The component's name, as the architecture model spells it. Files outside the product, such as the pipeline definitions, take a name the team chooses, such as `Pipeline And Kit Files`. See Map Rows under File To Component Map on [Model Excerpts](../User-Guide/cm-kit/Model-Excerpts.md) |
| `Repository` | The repository whose files the row is for, as the settings file spells it. The column is optional. A row with a repository fits that repository's files alone. A row with a blank cell, and each row of a sheet that leaves the column out, fits the files of each repository |

The kit reads the rows from the top and takes the first whose pattern fits a file. Put a narrow pattern above a wide one, as the example does for `src/planner/route/*` and `src/planner/*`. Capital letters matter in a pattern. A `?` stands for one character, and square brackets round characters stand for one of them.

Where two repositories have a folder of the same name, give each one's row its repository, as in this sheet.

```text
Pattern,Component,Repository
tests/*,Planner Tests,<repository>
tests/*,Viewer Tests,<other-repository>
docs/*,Documentation,
```

The kit skips a row of the map sheet with a blank `Pattern` or `Component` cell. A sheet with a skipped row is not loaded. The kit shows `Nothing written: correct the skipped rows and load the sheet again`, or on a dry run `A real run would write nothing: correct the skipped rows first`, names the row, and leaves the store as it was. The interfaces sheet is treated the same way.

## Interfaces Sheet

`cm excerpt interfaces` reads this sheet. A row names an interface and the component on each side.

```text
Interface,Side A,Side B
Route data,Route Engine,Planner
```

| Column | Contents |
| --- | --- |
| `Interface` | The interface's name |
| `Side A` | The component on one side |
| `Side B` | The component on the other side |

Write a component's name in `Side A` and `Side B` exactly as the map sheet spells it, capital letters included. The kit skips a row with a blank cell and a row that repeats an interface. It does not check that a side is a component of the map.

## Names File

`cm excerpt components` writes a CSV file under `output/reports`, named `excerpt-`, then the change's id, then the time. A second file made in the same second gets `-2` at the end of its name.

```text
Kind,Name
component,Route Engine
interface,Route data
```

The file has the names of the components and interfaces alone, and leaves the repository's filenames out. A component the team lead marked as not affected is left out. An `interface` row gives the interface's name alone, and the interfaces sheet gives the component on each side.
