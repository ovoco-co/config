# Capabilities

cm-kit's model names the same capabilities. A capability is the
team's ability to achieve an effect, realized through ways and means. The ways are the team's
processes. The means are the systems and cm-kit's modules.

| Capability | The team's ability to | The CMDB module's part | The part of the rest of cm-kit |
| --- | --- | --- | --- |
| Record keeping | Keep one current, correct record of every item in each security domain | The configuration items and the CM database | The record store of changes and facts |
| Change intake | Turn a change request into an approved change | None | All |
| Change control in code | Tie a commit that reaches the integration branch to an approved, reviewed, tested change | None | All |
| Pipeline checks | Check a pull request and stop a deployment whose change is not approved | None | All |
| Status accounting | Produce the status reports on their schedule from the record | The CM tables the warehouse reads | The reports, and the warehouse the dashboards read |
| Document control | Control a document by identity and revision | The document and its revisions as items | The reviews, the checksums, and the submissions |
| Model excerpts | Give a delivered change request the excerpt of the model it touched | The components with their parents and interfaces, and the files of each | The component list of a change |
| Releases | Build, audit, scan, and ship a release from its tag with its contents known | The product versions and their components | The tags, the audit, and the release status |
| Field installs | Know what a site system should run and what it runs | The site systems, with what each should run and runs | The install reports and the comparison |
| Service management | Have a shared service asked for and changed through a recorded request | The register of shared services | The requests and changes, checked against the register |
| Hosting | Know each server, virtual machine, and database the kits run on, with its owner | The servers, virtual machines, and databases as items | None |
| Classification | Place a tool or a record in the right security domain with the right marking | The marking of each item | The security domain each settings file states |
| Transfer | Move material between security domains, with an owner, a reviewer, and a record | None | All |
| Governance | Have an approval made by its named approver and an audit finding owned | None | All |

## Dependencies

Record keeping is under every other capability, and the CMDB module's part of it is under each of
the module's commands. Model excerpts, Releases, Field installs, Document control, and Service management each
read the items the CMDB module keeps. Status accounting reads both parts.
