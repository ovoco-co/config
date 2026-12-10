# Modules

A module has three views behind it. Its capability is in the strategic view. Its process is the
operational view, read from the committee's written workflow. The records it keeps are in Actual
Resources, the layer the CMDB owns. Beyond those, one view is the module's own, and that is the view
its specification names.

| Module | Capability | Own view | Reason | Works with in cm-kit |
| --- | --- | --- | --- | --- |
| Tables | Record keeping | Resources Information | The tables are the physical data model of the record types, and the data dictionary describes them | None |
| Records | Record keeping | Actual Resources | The records are the actual resource configurations, each with its identity and its CI number | Record |
| Round Trip | Record keeping | Information | A working set is the record of one database at one moment, with the manifest that says which and when, and it goes from the database to files and back | Record |
| Workbooks | Record keeping | Personnel | Each record type is kept by a team, and its workbook is that team's part of the record | None |
| Exchange | Record keeping | Resources Connectivity | The module is the link to the rest of cm-kit: it writes the items into the files cm-kit reads | Install, Excerpt, Document, Service, Record |
| Structure | Model excerpts | Resources Structure | The components with their parents and interfaces, and the files of each, are the structure of the product | Excerpt |
| Sites | Field installs | Actual Resources | What a site should run and runs is a fielded configuration at an actual location | Install |
| Library | Document control | Information | A controlled document is an information element with an identity and a revision | Document |
| Services | Service management | Services | A shared service is a Service with its owner, its levels, the actual resources that deliver it, and a Service Contract naming everyone who uses it | Service |
| Hosting | Hosting | Actual Resources | A server, a virtual machine, and a database are each an Actual Resource, with an Actual Resource Role for what runs on it and an Actual Responsibility for its owner | None |

## Build Order

Tables, then Records, then Round Trip, so the database goes to files and back before cutover makes
it the master record. Then Workbooks, so each team keeps its own records. Then Exchange, so cm-kit
reads the items from the CMDB before any further module moves an item there. Then Structure, Sites, Library, and Services, each in the order cm-kit's
own module needs it, each with the amendment of cm-kit's module that reads the item from the
exchange in place of its own sheet. Then Hosting.
