# Modules

A module has three views behind it. Its capability is in the strategic view. Its process is the
operational view, read from the team's written workflow. The records it keeps are information: the
facts of how each change moved. The configuration items are in Actual Resources, the layer
the CMDB module owns, and a module reads them from the CMDB module. Beyond those, one view is the module's own,
and that is the view its specification names.

| Module | Capability | Own view | Reason |
| --- | --- | --- | --- |
| Record | Record keeping | Rs-If Resources Information Model | The record types are the facts of how each change moved, which the other modules read. The configuration items are the CMDB module's |
| Intake | Change intake | Op-If Operational Information Model | The approved change is the information element the other modules name |
| Change | Change control in code | Rs-Cn Resources Connectivity | The module is the link between the version control system and the work tracking system |
| Pipeline | Pipeline checks | Rs-Pr Resources Processes | The build's functions run as the pipeline's steps, and the gate is one of them |
| Status | Status accounting | Pm-Me Measurements | The reports are the actual measurements of the capabilities' effects |
| Document | Document control | Op-If Operational Information Model | A controlled document is an information element with an identity and a revision |
| Transfer | Transfer | Sc-Cn Security Connectivity | The move between networks is a connection across the security boundary between them |
| Excerpt | Model excerpts | Rs-Sr Resources Structure | The component list is the structure of the product, read from the architecture model |
| Release | Releases | Pj-Rm Projects Roadmap | A release is a milestone where a resource comes into service |
| Install | Field installs | Pm-Me Measurements | The comparison measures what a site runs against what the CMDB module records it should run |
| Warehouse | Status accounting | Rs-If Resources Information Model | The dimensions and the facts are the information the dashboards read. The dimensions are the configuration items as they were on each day, read from the CM tables, and the facts are the record of how each change moved, read from the record export |
| Service | Service management | Sv-Tx Services Taxonomy | A shared service is a service with a provider and a level |
| Governance | Governance | Op-Ct Operational Constraints | An approval is a rule on who may change a state, and an audit checks the rules held |
