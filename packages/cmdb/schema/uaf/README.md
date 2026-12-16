# Model

The model: every record type, its attributes, and the sample records.

## Files

| File | Contents |
| --- | --- |
| `schema-structure.json` | Each type, with the branch it is filed under |
| `schema-attributes.json` | The attributes of each type that has any. A type with none is a branch |
| `collection-owners.json` | The team that keeps each type, which the workbooks read |
| `data/` | The sample records, and every vocabulary those records reference |

## Settings File

The settings file's `model` section names this folder as the model folder. Its `data` folder is the
data folder unless the settings file names another.

## Edited By Hand

The files are edited by hand. `cmdb records check` checks the records against the types and their
attributes, and Load The Records in the manual gives the steps.

## Sample Records

The sample records name made-up people, organizations, and systems.
