# Capabilities

A capability is the team's ability to achieve an effect. The framework defines it as an ability
realized through ways and means, with specified measures. The ways are the team's processes. The
means are the systems and the kit's modules.

| Capability | The team's ability to |
| --- | --- |
| Record keeping | Keep one current, correct record on each network |
| Classification | Place a tool or a record on the right network with the right marking |
| Transfer | Move material between networks and out, with an owner, a reviewer, and a record |
| Change intake | Turn a customer change request into an approved change |
| Change control in code | Tie a commit that reaches the integration branch to an approved, reviewed, tested change |
| Status accounting | Produce the status reports on their schedule from the record, with the evidence behind them |
| Document control | Control a document by identity and revision, and deliver a contract deliverable |
| Governance | Have an approval made by its named approver and an audit finding owned |
| Service management | Have a shared service asked for and changed through a recorded request |
| Pipeline checks | Check a pull request and stop a deployment whose change is not approved |
| Model excerpts | Give a delivered change request the excerpt of the model it touched |
| Releases | Build, audit, scan, and ship a release from its tag with its contents known |
| Field installs | Know what a site system should run and what it runs |
| Hosting | Have the servers the work needs hosted, patched, and sized on each network |

Classification and Hosting are decisions the other capabilities depend on. The settings file
records them, and the other twelve each get a module.

## Dependencies

A capability depends on another when it cannot give its effect without it. Record keeping is
under all of them. Change control in code depends on Change intake. Pipeline checks and Status
accounting depend on Change control in code. Model excerpts and Releases depend on Status
accounting. Field installs depend on Releases. Governance depends on the rest.
