# Glossary

The manual uses the words below in its own sense.

| Word | Meaning |
| --- | --- |
| Alias | A record of an identifier, such as a CI number, a part number, or a serial number, naming the thing it identifies |
| Attestation | A team's statement that a record it keeps is true as it stands, or its rejection of a record of a thing that is gone. The kit keeps each one as a Record Edit |
| Batch | One step of record collection: a group of record types the teams fill in together, from their workbooks, and the configuration management lead checks together by a sample against the sources. Each batch's records name only records of the same batch or of an earlier one. Plan on Record Collection lists the types of each batch |
| CDRL | An item on a contract's data requirements list: a deliverable the contract names, with the DID it is prepared to |
| Charge code | The code the company timekeeping system charges hours to, for one contract, order, and line item |
| CI number | The identifier the kit issues to a configuration item when a workbook is taken in, `CI-` and five digits, kept as an Alias |
| CLIN | A contract line item: one priced part of a contract or of an order under it |
| CM database | The SQL Server database that keeps the configuration items, in the schema `cm` |
| Codex | The coding assistant the configuration management lead runs in the workspace to draft records from documents. It reads the rules in `AGENTS.md` there, and writes only in the trial folder |
| Configuration item | A thing the program controls by its version, which gets a record. Where the kit checks or issues a CI number, it is a product, a System whose `configurationItem` is true and that is not retired, or a part the program manages on its own, a Software whose `breakdownLevel` is `CSCI` |
| Contract | An agreement the work is done under, prime or subcontract, with its number, customer, and period of performance |
| Cutover | The day the CM database becomes the master record in place of the data files |
| Cycle | The count of days within which a team attests a record again. The model's `attestation-cycles.json` gives the days for a type, else for its team, else the default |
| Data files | The JSON files, one per type, that are the record before the cutover |
| Delivery order | An order issued under a contract for part of its work. A task order is one too |
| DID | A data item description: the document that says what a deliverable must contain, at one revision |
| Duty | An Actual Responsibility record: who has a responsibility, such as an owner or a point of contact, for what, and from when |
| Exchange | The CSV sheets `cm cmdb exchange write` writes from the records, which cm-kit loads |
| Grade | How far a record's or a value's source can be trusted, from A, a source of record, through B, an approved plan, register, or report, and C, a person's word, to D, a draft that waits for a person to confirm it |
| Identity | The attributes that tell one record of a type from another. They are the attributes the model marks, and the Name by default |
| Keeping team | The team that answers for a type's records. The model's `collection-owners.json` names it, and `cm cmdb workbooks teams` lists each team with its types |
| Kind | A record of a type of thing, such as a System or a Post, as against one real thing of that type |
| Layout | The tables in a trial's files that have the same headings, or the forms that have mostly the same fields. You map a layout once, and the kit makes records from all its tables |
| Link table | A table that keeps an attribute naming several records, one row per record named |
| List | A lookup type, such as Deployment Status, whose records are the values an attribute of another record chooses from |
| Mark | A value a team changed or cleared in its workbook where the grades do not decide, or a note, which the configuration management lead decides |
| Master record | The copy you trust when two copies differ |
| Model | The record types and their attributes, in the model folder |
| Name | The record's name, which a reference to it uses |
| NSP | Not separately priced: a line item, often for data, whose cost is in the others |
| Provenance | The folder `provenance` beside the data files. It has a file per type, which keeps each record's Source and grade, and the source a value has of its own |
| Real thing | A record of one thing that exists, such as an Actual Person or a Fielded Capability, with a start date and an end date |
| Source | Where a record's values came from, such as a file in the trial with its line numbers, a document's section, or a person and a day |
| Trial | The folder `trial` in the workspace, with the source files, their text, and the draft records made from them. A draft record reaches the data files only through a workbook |
| UAF | The Unified Architecture Framework 1.3, whose domain metamodel gives the model its record types |
| Warehouse | The tables the dashboards read, in the schema `wh`, which cm-kit builds from the CM tables |
| Working set | A folder of data files exported from the CM database, with a manifest |
| Workspace | The folder with the settings file, where the command runs |
