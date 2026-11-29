# Record Export Files

`cm record export` writes one CSV file for a record type, and a manifest. The kit's fact load, `cm warehouse facts`, reads them on the warehouse's network. Warehouse on [Reports](../User-Guide/cm-kit/Reports.md) gives the steps.

## Folder

The command writes into `output/records` under the workspace folder, and creates it where it is absent. The folder is for the export alone. The command refuses a folder with any other file or folder, or with a `manifest.json` another program wrote, and leaves it as it was. A record type's file counts as the export's only where the folder's `manifest.json` lists it. The command removes each file that the last export's `manifest.json` lists and this export does not write.

## Record Files

The export writes a file for each record type but `account` and `group_member`, which the people load fills with the accounts in the project's groups. It writes those two only where `--type account` and `--type group_member` name them. The fact load reads neither.

A record type's file is named for the type, such as `install.csv`. Its first line is the type's fields, in the order [Records](Records.md) lists them. Each record after it starts on a new line, in the order of the type's key. A value with a line break in it is quoted, so its record goes on over the next line.

```text
id,rev,type,title,state,parent_id,created,changed,iteration_path,area_path,story_points,severity,state_category
7,1,User Story,First,New,3,2026-10-01T09:00:00.117Z,2026-10-01T09:00:00.117Z,P\Iteration 1,P\Team A,3.0,,Proposed
7,2,User Story,"Second, with a comma",Active,,2026-10-01T09:00:00.117Z,2026-10-02T14:30:00.34Z,P\Iteration 1,P\Team A,5.0,,InProgress
```

| In the file | Reading |
| --- | --- |
| Header | The type's fields. A file for a type with zero records has the header alone |
| Blank cell | A field the record leaves unfilled, or a value of zero characters |
| A number with a fraction | Written as the store has it, such as `3.0` for story points |
| A time | As the server gives it, in UTC, with the fraction of a second the server writes, such as `.117Z` or `.34Z` |
| Quotation marks | Round a value with a comma, a quotation mark, or a line break in it, with a quotation mark inside the value written twice |
| Encoding | UTF-8, and the file's first bytes are the header row's. Each record ends with a carriage return and a line feed, and a line break inside a value is written as the store has it |

An export of a store that has not changed writes the same bytes in each record file, so their hashes match those of the last export. `manifest.json` differs, since its `exported_at` changes.

## Manifest

`manifest.json` is beside the record files.

```json
{
  "format": 1,
  "kit": "0.9.3",
  "workspace": "Trial",
  "network": "office",
  "exported_at": "2026-10-15T08:00:00Z",
  "files": [
    {
      "type": "install",
      "file": "install.csv",
      "fields": ["id", "site_key", "system_key", "site", "system", "release", "updates", "media", "date", "installed_by", "case_name", "loaded_at"],
      "rows": 12,
      "size": 1480,
      "sha256": "98ea6e4f216f2fb4b69fff9b3a44842c38686ca685f3f55dc48c5d3fb1107be4"
    }
  ]
}
```

| In the file | Meaning |
| --- | --- |
| `format` | The manifest's format number. A kit reads its own format and each lower one. It refuses a higher format, names it, and leaves the folder as it was |
| `kit` | The cm-kit version that wrote the export |
| `workspace`, `network` | The names on the `workspace` section of the settings file |
| `exported_at` | When the export ran |
| `files` | One entry for a record file, in the order [Records](Records.md) lists the types. `type` and `fields` are the record type and its fields. `rows` is the count of records, `size` the file's size in bytes, and `sha256` its SHA-256 hash |

Leave the manifest as the kit wrote it. The warehouse load compares each file it loads, of work items, their state changes, installs, and iterations, with its entry, and refuses the export when one's size, hash, or count of records differs.
