# Export Format

`cm intake convert` reads a change request document in the layout below. The requirements developer checks an export against it before converting it. Change Request Export on [Change Requests](../User-Guide/cm-kit/Change-Requests.md) gives the steps. ATC's converter reads the same document, and Rows ATC Reads says which rows it takes.

## Folder

An export is a folder of Markdown files, one file for a document. The kit reads the files whose names end in `.md`, in small letters, and leaves the other files alone.

## Document

A document has a title line, then a table of fields. A `## Description` section with the customer's words can follow the table. In this example the settings file names `Change Request` as the export type, `Formal Number` as the number field, and `Requirement Reference` as the reference field, and it maps `CR Type` to a field on the Feature. ATC's converter reads the number and the reference from rows of those two names, which is why Change Request Export on [Change Requests](../User-Guide/cm-kit/Change-Requests.md) gives the `number_field` and `reference_field` lines those names. See Rows ATC Reads.

```markdown
# [#KEY-1] Add a column for the planning window

| Field | Value |
|---|---|
| Type | Change Request |
| Formal Number | TST-0001 |
| CR Type | Enhancement |
| Requirement Reference | REQ-120 |

## Description

The mission list shall show the planning window of each mission in a column.
```

| Part | Reading |
| --- | --- |
| Title line | The text in `[#...]` is the document's key in the tracker. The text after it is the change request's title |
| `Type` row | The kit converts a document whose type equals the `export_type` line of the settings file, and skips the others |
| Number row | The row the `number_field` line names. Its value is the change request's number, which is the key of its record in the store |
| Reference row | The row the `reference_field` line names. Its value is the requirement the change request is filed against. A row whose value cell is left blank puts the change request on the report's `Unresolved references` line |
| Mapped rows | A row that the `intake.fields` section maps is written to the Feature |
| `Formal Number` row | The id of the change request's requirement, as ATC's converter names its file. A document that lacks the row takes the key in its title line as that id. `cm intake create` writes it to the field the `atc.requirement_field` line names, and the intake list finds ATC's file by it |
| `## Description` section | The text under the heading, up to the next heading, is the Feature's description |
| Other rows | The kit reads the rows and the section this table names alone. The other rows stay in the export, and ATC's converter reads the ones the next table names |

A document can have more tables after the first. Where a field name appears twice, the kit reads the first. The filename, up to the `.md`, is the title of a document whose title line lacks the `[#...]` key.

## Rows ATC Reads

ATC's converter reads the same export in the repository. See Requirement Files on [Change Requests](../User-Guide/cm-kit/Change-Requests.md). It reads the rows and the `## Description` section in this table, and leaves the other rows in the export. The kit reads the rows the table under Document names.

| Part | What the converter does with it |
| --- | --- |
| `Formal Number` row | Its value is the change request's number. The converter names the requirement file by it and writes it on the file's `Formal Number` line |
| `Requirement Reference` row | Its value is the requirement the change request is filed against. The converter writes it on the file's `Trace Parent` line |
| `Classification`, `CR Type`, `Board Priority`, `System`, `Phase`, `Found in Build`, and `Site Found` rows | The converter writes each one the document has into the requirement file, as a line of the same name |
| `Safety Relevant`, `Security Relevant`, `Verification Method`, `Verification Method Rationale`, and `Software Level` rows | The converter writes each one the document has into the field of the same name. Where the document lacks the row, the field reads `UNSPECIFIED` or is left out, and the requirements developer completes it |
| `## Description` section | The text under the heading fills the file's `Body` field |
