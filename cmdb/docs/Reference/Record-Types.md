# Record Types

Every record type of the kit's model, by area. An area is a viewpoint of the UAF 1.3 domain metamodel, or, for a type outside UAF's elements, the subject the type is about. Each type gives the UAF element it is, the element it is a kind of, or that it extends UAF. [Everyday Records](../Introduction/Everyday-Records.md) shows which records an everyday job makes.

## Strategic

The capabilities the team provides.

| Type | One record is | UAF basis |
| --- | --- | --- |
| Capability | An ability the team provides, such as configuration management or planning | Capability |

## Services

The services the team runs and shares, the levels each must meet, and the contracts that govern their use.

| Type | One record is | UAF basis |
| --- | --- | --- |
| Service | A service the team runs, shared by the team and by every contract, client, partner, and commander it serves, such as source control or the CM database | Service |
| Service Policy | A rule a service is governed by | ServicePolicy |
| Resource Service | A service a resource provides in support of a higher service, such as backup, storage or account provisioning | ResourceService |
| Service Contract | A contract that governs the use of services. It names the services it covers and the organization that provides them. Its consumers are the people, posts, and organizations that use them, and its billing is what they cost | ServiceContract with BillingItem measures |
| Required Service Level | A level a service must meet, such as monthly availability | RequiredServiceLevel |
| Actual Service | The service as actually delivered by actual resources over a period | ActualService |
| Provided Service Level | A level an actual service delivered over a period | ProvidedServiceLevel |

## Resources

Kinds of systems, software, and hardware, the products among them, with their parts, versions, and baselines. A product is a kind of system. A site's system is a real one.

| Type | One record is | UAF basis |
| --- | --- | --- |
| Software | A kind of software, a product's component or software the team runs, such as Workflow Control or IIS | Software |
| Hardware Model | A kind of hardware, such as a server or workstation model, a switch, or a storage array | ResourceArtifact |
| System | A kind of system: a product such as Example Planner, or a system the team runs, such as the Azure DevOps host | System |
| Technology | A technology domain, such as virtualization or containers | Technology |
| Resource Role | One part a kind of system is made of: the software, hardware or system that fills the part, and the kind of part it is | ResourceRole |
| Resource Exchange | A flow that can exist between two parts of a system, such as data from the build agent to the evidence store | ResourceExchange with ExchangeProperties |
| Version | One version of a kind of system, software, or hardware: a product version, a build of a component, or an operating system release | VersionOfConfiguration and VersionSuccession |
| Resource Constraint | A rule a real resource meets, such as a branch policy, the deployment gate, or who may push a tag to a repository | ResourceConstraint |
| Function | What a kind of system or software does, such as report generation | Function |
| Resource Interface | An interface between two kinds of software, so a change to either side names it | ResourceInterface |
| Whole Life Configuration | A line of versions, such as Example Planner 7.x | WholeLifeConfiguration |
| Capability Configuration | What a kind of system at a site is assembled from: the version and components it should run | CapabilityConfiguration |
| Baseline Member | One member of a baseline: a component build, a requirement version, or a document | extends UAF |
| Baseline | Approved configuration at a point in time: one version of a product line | a kind of VersionOfConfiguration |
| Management Baseline | A baseline the team places under control, covering configuration, organization, cost, schedule, or technical performance, as one version of what it covers at a point in time | a kind of VersionOfConfiguration |
| Dependency Mirror Package | One package in one mirror snapshot, with its version, and its hash | a kind of VersionOfConfiguration |
| Baseline Manifest Row | One file of a baseline as the build states it: the path, the checksum, and the component the file to component map resolved, read from the release tag. The manifest is the as-coded side of the physical configuration audit and the source of the version description contents section | extends UAF |
| Partner Configuration | One partner's configuration, which is the record partner work names. It names the common build the partner's product ships on and the partner's country tag, release marking, and build option. It lists the components left out of the build for that partner and names the decision that records its disclosure answer | a kind of CapabilityConfiguration |

## Actual Resources

The real things: servers, installed software, site systems, libraries, repositories, and the material that moves between them. Each has dates.

| Type | One record is | UAF basis |
| --- | --- | --- |
| Actual Resource | One real thing of a kind: a server, a virtual machine, a database, a workstation, an installed copy of software, or a lab | ActualResource |
| Actual Resource Role | One thing installed in or built into another for a period, such as IIS on a server or a server in a lab | ActualResourceRole, from UAF's Modeling Language, Part 2 |
| Actual Resource Relationship | A real flow between two real things, realizing a resource exchange | ActualResourceRelationship |
| Fielded Capability | One real system at one site, such as North Site T4 | FieldedCapability, a kind of ActualResource |
| Software Library | One tier of the software configuration management library system, from the developer's own area through to the delivered product library | a kind of ActualResource |
| Library Transaction | A check in, a check out, or a promotion between library tiers | a kind of ActualResourceRelationship |
| Dependency Mirror | A dated snapshot of an external package source, with the packages present when it was taken | a kind of ActualResource |
| Transfer | One movement of material from one security domain to another. It records who asked for the transfer and who performed it, what authorized it, and how it went. An authorized transfer the transfer agent has not yet performed is a Transfer too | a kind of ActualResourceRelationship |
| Transfer Item | One thing a transfer moved. It resolves to a configuration item when a record exists, and otherwise keeps the item's name, because a transfer moving an unrecorded item is a fact about the transfer rather than a reason to drop it | a kind of ActualResourceRelationship |
| Transfer Media | One piece of physical media, with its identifier, type, and marking. It links to every transfer it moved, and retains where it went | a kind of ActualResource |
| Distribution Request | A request for a product version to reach a recipient. Approving a request and validating it are separate acts, and both are recorded against this | a kind of ActualResourceRelationship |
| Distribution | One outbound or inbound movement of a product to a recipient, from the request through dispatch to confirmed receipt | a kind of ActualResourceRelationship |
| Distribution Incident | Tampering, damage, or a recipient who did not open or use a package. Kept, because a distribution that arrived and went unused did not work | a kind of ActualResourceRelationship |
| Distribution Protection | The protection applied to a distribution and who applied it, and the channel and date a key traveled by. Record the key itself elsewhere: this record names how it traveled | a kind of ActualResourceRelationship |
| Library Item | An artifact as accepted into the controlled library | a kind of ActualResource |
| Library Receipt | Material received into the library, with what it was accepted against and by whom | a kind of ActualResourceRelationship |
| Library Receipt Document | Documentation or an assertion supplied with received material | a kind of ActualResourceRelationship |
| Repository | One Git repository under Azure DevOps that source code is in, with the classification it is approved for. A commit recorded with the repository left blank names a place that the split removes | a kind of ActualResource |
| Repository Split | The dated mapping from a repository that existed before a split to the repositories that replace it. Rows written before the split keep the repository they named, so a commit recorded against the split repository resolves by following the mapping forward | a kind of ActualResourceRelationship |
| Split Destination | One repository a split produced. A split into several repositories has several of these and is recorded once | a kind of ActualResourceRelationship |
| Controlled Branch | A branch the team names as controlled for a product line, with the policies in force on it. A branch is controlled because this record names it, whatever the branch is called | a kind of ActualResource |
| DevOps Project | A project on the change front, stating the work items, the repositories, and the pipelines for one part of the work | a kind of ActualResource |
| Pipeline | A pipeline in a project, which builds or deploys and runs the gate the configuration management team owns | a kind of ActualResource |

## Security

Enclaves, security controls and access rules, and the assessments and authorizations of each enclave and system.

| Type | One record is | UAF basis |
| --- | --- | --- |
| Security Enclave | A kind of enclave: information systems under one authority and security policy, such as the development network or the test network | SecurityEnclave |
| Actual Enclave | One real enclave, such as the development network | ActualResource of a SecurityEnclave |
| Security Control Family | A family of security controls, such as Access Control | SecurityControlFamily |
| Security Control | One security control, such as AC-2 | SecurityControl with SecurityControlProperties |
| Security Constraint | An access rule: the clearance, credential or training a person needs to get an account or to enter a place | SecurityConstraint |
| Security Control Assessment | One assessment of security controls on a real thing or enclave | SecurityControlAssessmentProperties |
| Authorization | An authorization to operate a real thing or enclave, such as an ATO or an IATT, with its impact levels | extends UAF |
| Actual Risk | One risk to a real thing, such as a finding from a security scan or a risk to the program. Its kind is a Risk, and a SecurityRisk where it is a security risk | ActualRisk with RiskProperties |
| Security Waiver | A recorded exception to a security control, with who authorized it and the condition that would close it | a kind of SecurityConstraint |

## Personnel

The people and organizations the team works with, the team itself, client contacts, commanders, and service members, with their positions, duties, qualifications, and access.

| Type | One record is | UAF basis |
| --- | --- | --- |
| Post | A kind of job, such as Software Engineer Level 2 or ISSO Level 3 | Post |
| Responsibility | A kind of duty, such as CM Lead for a product line or ISSO for an enclave | Responsibility |
| Competence | A set of abilities: a certification, a course, or a skill | Competence |
| Actual Organization | One real organization: the company, a team, a vendor, a customer, a command, a partner, an agency, or a board | ActualOrganization |
| Actual Person | One real person: a team member, a client contact, a commander, or a service member | ActualPerson |
| Actual Post | One specific position, which is filled or open. An open one is a requisition | ActualPost |
| Fills Post | A person filling a position over a period | FillsPost |
| Actual Responsibility | A duty assigned to a person, a position or a team for a period | ActualResponsibility |
| Requires Competence | A competence a position requires, such as Security+ for an ISSO position | RequiresCompetence |
| Provides Competence | A certification a person earned, a course they finished, or a skill an assessor rated | ProvidesCompetence |
| Clearance | A security clearance granted to a person, with its dates | extends UAF |
| Credential | An identity credential issued to a person, such as a CAC or a hardware token | extends UAF |
| Account Access | A person's account on a real enclave or system, such as an account on the development network | ActualResourceRole, from UAF's Modeling Language, Part 2 |
| Facility Access | A person's access to a place over a period | extends UAF |

## Projects

Planned work and its milestones: changes, releases, board decisions, and the work breakdown.

| Type | One record is | UAF basis |
| --- | --- | --- |
| Project | A kind of planned work, such as a server refresh, a software upgrade, or a training course | Project |
| Actual Project | One planned endeavor, with dates and an owner. A change to a resource is one | ActualProject |
| Actual Project Milestone | One milestone of a project, and what it does to which real things | ActualProjectMilestone |
| Project Activity | One element of the work breakdown structure | ProjectActivity |
| Board Decision | One decision of a board. It names which board met and on what date, what the board decided, and who attended | a kind of ActualProjectMilestone |
| Acceptance | One acceptance of a nonconformance on a controlled branch: what is accepted, why, for how long, and the board's disposition of it. Each disposition and a withdrawal is a record of its own that supersedes the one before, so each stays readable | a kind of ActualProjectMilestone |
| Control Change | The dated decision that put a product line under control in Git under Azure DevOps. Keyed on the line because the decision applies to Example Planner 8.x as a whole rather than to one release of it. A correction is a record of its own, and the record it corrects stays readable | a kind of ActualProjectMilestone |
| Release | What is delivered, against the baseline it delivers. A release is not a product version: a version is what a site runs | a kind of ActualProjectMilestone |
| Release State History | One recorded transition of a release between states. Append only | a kind of ActualProjectMilestone |

## Standards

The standards and policies the team works to, and its controlled documents.

| Type | One record is | UAF basis |
| --- | --- | --- |
| Standard | A standard, policy or procedure the team works to | Standard |
| Protocol | A protocol a flow or connection uses | Protocol |
| Information | A controlled document, such as a CDRL deliverable, a plan, or a configuration identification document, with its markings | Information, with ClassificationAttributes measures |

## Parameters

Places, measures, and the values measured.

| Type | One record is | UAF basis |
| --- | --- | --- |
| Actual Location | One real place: a site named for its command, a building, a room, a SCIF, or a data center | ActualLocation |
| Measure | A quantity that is measured, with its unit, such as RAM in GB or availability in percent | Measurement |
| Actual Measurement | One value measured, required or estimated for one subject on one date | ActualMeasurement |

## Lookup Types

Lookup and picklist values

| List | What its values are |
| --- | --- |
| Readiness Kind | Where a real thing stands in its life |
| Role Kind | The kind of part one thing is in another |
| Criticality | How much the team depends on a service or a resource |
| Software Kind | What a piece of software is to the team |
| Relationship Kind | A kind of relationship between real things |
| Document State | Where a document stands |
| Measurement Kind | Whether a value is actual, required or an estimate |
| Project Kind | A kind of project |
| Rule Kind | A kind of rule |
| Responsible Role Kind | Manager or owner |
| Pricing Type | How a cost is charged |
| Periodicity | How often |
| Location Kind | A kind of place |
| Security Level | A classification level |
| Service Family | A grouping of services |
| Contract Kind | A kind of service contract |
| Organization Type | A kind of organization |
| Competence Kind | A kind of competence |
| Competence Status | Where a held competence stands |
| Actual Post Status | Where a position stands |
| Employee Type | Government, contractor or military |
| Employment Status | Where a person stands in a position |
| Support Type | How a person is placed |
| Rank | A military rank |
| Clearance Level | A clearance level |
| Clearance Status | Where a clearance stands |
| Investigation Type | A background investigation |
| Credential Type | A kind of credential |
| Credential Status | Where a credential stands |
| Account Type | A kind of account |
| Account Status | Where an account stands |
| Facility Access Type | A kind of physical access |
| Facility Access Status | Where a physical access stands |
| Authorization Type | A kind of authorization |
| Authorization Status | Where an authorization stands |
| Document Type | A kind of document |
| Skill Level | The level a person reached in a discipline, from entry to subject matter expert |
| Store Kind | The kind of store a copy of a report is kept in |
| Product Status | Lifecycle status for products |
| Version Status | Lifecycle status for product versions |
| Deployment Status | Status of a deployment |
| Environment Type | Deployment environment classification |
| Document Status | Document lifecycle state |
| Priority | Priority levels |
| Baseline Type | Types of configuration baselines |
| Baseline Status | Status of baselines |
| Component Origin | Where a component instance came from, and whether it was built here |
| Service Branch | A branch of the armed services |
| Pay Grade | A pay grade, either military, or civilian |
| Board Decision Outcome | What a board decided |
| Change Class | The class of a change a board decides: Class I, a major change the program office approves, or Class II, a minor change its chief engineer concurs with |
| Baseline Milestone | The review a baseline corresponds to |
| Delivery Method | How a delivery reached a site |
| Management Baseline Type | Configuration, organization, cost, schedule, or technical performance |
| Library Tier | Tier of the software library, and the level of control that tier applies |
| Library Transaction Type | Check in, check out, promote, or release |
| Serialization Type | Date, lot, or sequence |
| Interchangeability | Whether a part change preserved interchangeability |
| Assessment Type | Types of assessments |
| Assessment Status | Status of assessments |
| Scan Finding Category | A severity category a scan reports, and whether an open finding in it blocks clearance |
| Transfer Direction | Which way material moved. Up means toward the more restricted security domain and down means away from it |
| Transfer Mechanism | How material crossed. Media or a network, and where it was a network, which one |
| Transfer Outcome | How a transfer ended, including the ways it did not happen |
| Seal Condition | The state of a tamper seal when a distribution was opened. Recorded so a recipient compares a serial rather than judging appearance |
| Media Type | What kind of physical media moved a transfer |
| Media Disposition | Where a piece of media went after it was used |
| Record Origin | Whether a record was ingested from a tool or entered by a person |
| Distribution Stage | Where a distribution stands, from requested through dispatched to received |
| Incident Kind | What went wrong with a distribution |
| Network Type | Classification of network segments |
| Requirement Type | Level of the requirement, system through unit |
| Requirement Status | Lifecycle state of a requirement version |
| Verification Method | How a requirement is to be verified |
| CDRL Frequency | How often a CDRL is delivered |
| Library Item Type | Kind of artifact held in the library |
| Distribution Status | Whether a library item may be distributed |
| Review Status | State of a document review |
| ERB Status | A status the engineering review board uses, and whether it counts as open or closed |
| Peer Review Type | The kind of peer review, with the roles each requires at the table and the roles announced to. From the peer review invitation guidelines |
| Peer Review Role | A role at a peer review, from the defect and issue report form |
| Defect Category | Whether a peer review defect is operational or non-operational, and who audits it, from the defect and issue report form |
| Defect Type | The type of a peer review defect, with the two-letter code the form uses |
| Problem Cause | A preventable cause of a problem, from the list the plan defines |
| Lifecycle Phase | A phase of the software lifecycle, used to record where a defect was introduced and where it was found |
| Release Designation | Whether a release is a major, a planned minor, or an unplanned correction |
| Authorization Path | Whether a release was authorized through the standard path or another one |
| Baseline Finding Type | What a baseline check can find |
| Comment Disposition | What a review comment was dispositioned as |
| Deliverable Direction | Whether a deliverable is owed by the team or owed to it |
| Contract Status | Whether a contract or a line item is active or closed |
| Charge Code Status | Whether hours may still be charged to a charge code |
| CLIN Contract Type | How a contract line item is priced |
| Receipt Outcome | Whether received material was accepted, accepted with an exception, or rejected |
| Audit Kind | What kind of audit raised a finding |
| Action Item Status | Where an action item stands |
| Install Tool | The tool that produced an install kit. Both CM plans name InstallShield, WISE, and Wix Toolset |
| Test Status | Whether a test is current or withdrawn from the test set. A withdrawn test keeps its declaration and its runs |
| Process Board | The body that dispositions a process change request. A process group or a review board, and another one is added here rather than in the schema |
| Process Change Form | Which printed form a process change request was raised on. The forms ask for different fields, so a field one form lacks reads as absent rather than as an unanswered question |
| Process Change Disposition | What a board decided about a process change request. Separate from the nine change record statuses, which govern software change records |
| Software Level | The software level the trace tool states on a requirement. A through E and TQL-1 through TQL-5, plus N/A and TBD, which are answers rather than absences |
| Development Assurance Level | The development assurance level the trace tool states on a requirement. Its values match Software Level's today, and the two are separate fields, so they are separate lookups |
| Level Of Rigor | The level of rigor the trace tool states on a requirement. 1 through 5, plus N/A and TBD |
| Requirement Parent Kind | Whether a parent is where a requirement belongs in the document or where it derives from. The trace tool states the two in different fields and they answer different questions |
| Planned Set Basis | What a planned set counts |
| Phase | The phase a cadence belongs to |
| Capability Status | Lifecycle status for capabilities |
| Commit Source | Where the commit on a produced report was read from: the report itself where it states one, and the run that produced it otherwise, with the row saying which |
| Report Scope | What a produced report is about. A row states the scope, so a report about all the work says so, and a reader tells it apart from a report whose release the person recording it left out |
| Arrival Outcome | What a check found about one commit reaching a controlled branch. Four values, kept apart: an override and an unresolvable commit each have their own |
| Release Marking | One term of the release marking vocabulary the security classification guide states. The vocabulary comes from the guide, so each value names the guide paragraph it was read from |
| Country Tag | One partner's country tag for the trace tool, such as `partner_a`, with the case it marks and the label the site matrices use. The list every per-partner report filter of the trace tool is built from |
| FMS Build Option | How a partner's code reaches its build: a common build, removed at build time, shipped switched off, or a mix |
| Classification Domain | One classification domain the team or a party it works with operates in. The model takes any number of domains rather than assuming two, and the lookup is where they are named once so every record that names a side references it rather than spelling it |
| CR Type | The customer's kind of change as the customer's tracker records it, stated on the Feature a customer change request is |
| Feature State | A state a Feature may stand in, with the front category it stands under |
| Bug State | A state a Bug may stand in, with the front category it stands under |
| Feature Field | A field the Feature states on the front beyond the ones its type gives it, with its kind of value, its list, and when it is required |
| Bug Field | A field the Bug states on the front beyond the ones its type gives it, with its kind of value, its list, and when it is required |
| Relation | Which reference attribute on which type is a dependency, and which way it is followed |
| Record Edit Action | What an edit did to its record: added it, changed it, removed it, attested it, or rejected it. An attestation is an edit too, with the action Attested or Rejected |
| Alias Kind | What kind of identifier an Alias is |
| Platform Role | The kind of platform a configuration is fielded on, such as a planning workstation |
| Acceptance Class | How serious an accepted nonconformance is |
| Control Kind | How control of a branch began |
| Audited Kind | How the commit control began at was reached |
| Effectivity | What an acceptance covers |
| Release Decision Kind | What a release decision decided |
| Problem Source | What gave the day a release declared its problems |
| Transfer State | Where a transfer stands |
| Decision Origin | How a decision reached the CM database |

## Operational

The processes the team runs.

| Type | One record is | UAF basis |
| --- | --- | --- |
| Operational Activity | A process the team runs, such as configuration status accounting | OperationalActivity |

## Architecture Management

The other names an element is known by.

| Type | One record is | UAF basis |
| --- | --- | --- |
| Alias | Another name an element is known by: a CI number, a part number, a serial or lot number, a UID, or a crossing number | Alias |

## Requirements

Requirements and their versions, paragraphs, tests, and evidence. UAF leaves requirements to SysML, so these types extend UAF.

| Type | One record is | UAF basis |
| --- | --- | --- |
| Requirement | Requirement identity, the reference number | extends UAF |
| Requirement Version | A committed requirement record, immutable once written | extends UAF |
| Specification Paragraph | A numbered paragraph of a specification. Groups the requirements under it and prescribes the qualification method that applies to all of them | extends UAF |
| Test | A test declared before it is run, stating what it is for and which document declares it | extends UAF |
| Verification Evidence | Evidence for a qualification method satisfied by an artifact rather than by a run, such as analysis, or inspection | extends UAF |
| Requirement Parent | One parent of one requirement, so a requirement deriving from several names several. A parent absent from the store is kept by identifier and reported, unless it is external | extends UAF |
| Requirement Supplemental Reference | One supplemental information artifact a requirement refers to, by the identifier the trace tool states | extends UAF |
| Unmapped Requirement Field | A field arriving on a requirement that falls outside the schema's fields, with its value. Recorded so the next field the trace tool adds is met at the load rather than found later by an auditor | extends UAF |

## Deliverables

Contracts, their orders and line items, and their deliverables. These types extend UAF. A contract governs the services through Service Contracts.

| Type | One record is | UAF basis |
| --- | --- | --- |
| CDRL | A contract data requirements list item | extends UAF |
| CDRL Variant | One classification variant of a deliverable. The deliverable keeps its identity across them | extends UAF |
| Contract | A contract the work is done under, prime or subcontract | extends UAF |
| Delivery Order | A delivery order or task order issued under a contract | extends UAF |
| CLIN | A contract line item, on a contract or under one of its orders | extends UAF |
| Data Item Description | A data item description at one revision | extends UAF |
| Charge Code | A code hours are charged to in the company timekeeping system | extends UAF |

## Change Records

Changes recorded outside cm-kit's own work items, and the decisions cm-kit's decision files bring about commits, problems, and excerpts. These types extend UAF.

| Type | One record is | UAF basis |
| --- | --- | --- |
| Change Commitment Record | The record committing a schedule change against a WBS element and its deliverable | extends UAF |
| Process Change Request | A request to change how the team works, dispositioned by a Process Board. Not a software change record, so the move of change records to Azure DevOps does not reach it | extends UAF |
| Process Change Response | One dated response to a process change request. A record deferred three times has three of these, in order, rather than one status that lost the first two | extends UAF |
| Process Change Signature | One signatory on a process change request. A record naming seven has seven of these, so who approved a change is answerable rather than buried in a text field | extends UAF |
| EXPC Change Request | A change to the EXPC system, raised by another organization and affecting the teams that work on that system. Dispositioned at that organization's meeting before the team allocates any requirement from it | extends UAF |
| EXPC Affected Organization | One organization an EXPC change request affects. A request that affects other teams' work alone is recorded too, with the team absent from its list | extends UAF |
| Component Parent Change | One move of a component from one parent to another, with the date, who made it, and the decision behind it. The CI number does not change | extends UAF |
| Change Arrival | One commit reaching one controlled branch, with how it arrived and the outcome. A report shows a check's result once. This row keeps it, so a reader after the run sees what the check found then | extends UAF |
| Accepted Commit | One commit on a controlled branch accepted under an acceptance, with the status it had when proposed | extends UAF |
| Problem Declaration | The problems a release declared on its day, with the count and the area path read | extends UAF |
| Excerpt Mark | One mark that leaves a change out of a release's excerpt of changes, with the reason | extends UAF |
| Override | A completed pull request where a blocking policy was bypassed, with who did it and the reason recorded. This is a state of its own, because folding it into authorized reports the work as cleaner than it is | extends UAF |

## Audits And Reviews

Audits, reviews, and checks, with their findings. These types extend UAF.

| Type | One record is | UAF basis |
| --- | --- | --- |
| Transfer Verification | One verification performed for a transfer, with the hash each end computed. Both ends, because a single hash proves the file was read and not that it arrived unchanged | extends UAF |
| Distribution Verification | A verification performed before release, kept apart from the intake verification a library item records. The two check different things at different moments | extends UAF |
| Document Review Report | A document review and its dispositioned comments | extends UAF |
| Baseline Check | What checking a proposed baseline found, including a result that passed every check | extends UAF |
| Document Review Comment | One comment raised at a document review, with the disposition it was given | extends UAF |
| Configuration Audit | An audit as the traceability process records it: one comparison of what a build contains against what the documents and the authorizations say it contains, produced by the pipeline's run over the evidence rather than by a meeting, with the differences as its findings. The statement of work requires an internal configuration audit for each software release with the results posted to the Data Accession List, and a physical configuration audit reading the SRS, IDD, SVD, and quality control records against the as-coded item. The run that produces both sides and compares them is that audit. The whole traceability process is the audit | extends UAF |
| Audit Action Item | A finding with an owner and a due date | extends UAF |
| Assessment | A process or quality audit, such as an SQA audit or a CMMI appraisal | extends UAF |

## Status Accounting

The kit's own records of imports, reports, and edits. These types extend UAF.

| Type | One record is | UAF basis |
| --- | --- | --- |
| Refresh Run | One run of the mirror from an identity system | extends UAF |
| Import Run | One run of the reconciling import. It records which file was imported into which record type and the key fields it matched rows on. It also keeps the comment given for the run and the records the run touched. The run keeps the reason for each record the import changed | extends UAF |
| Planned Set | What was planned to be reviewed or tested for a scope | extends UAF |
| Report Cadence | How often status is produced for a phase. It differs by phase, and one figure would make a slower phase look like a miss | extends UAF |
| Standard Report | A defined output the team already produces, named so it is produced rather than assembled | extends UAF |
| Report Dependency | One table, and where known one attribute, that a standard report reads. A text value cannot be checked against a schema change, and this can | extends UAF |
| Record Edit | One edit a person made to a CM database record through the CM interface: who, when, which record, and each field's value before and after. The amend writes it with the edit, and it stays as the amend wrote it | extends UAF |

## Check Rules

`cm cmdb records check` applies the rules below to each record. A finding names the record's type and Name, then the rule, then the attribute or the detail.

| Rule | A record breaks it when |
| --- | --- |
| `not-a-list` | Its file is not a list, or it is not an object |
| `no-type` | Its file's name differs from the name of each type the model has |
| `no-name` | Its Name is missing or blank |
| `same-name` | Another record of its type has its Name |
| `unknown-attribute` | It states an attribute the type lacks |
| `no-value` | It leaves out an attribute the model marks required |
| `wrong-kind` | A value is not of its attribute's kind, a number is outside the range SQL Server's `int` takes, or the attribute is of a kind the kit does not know |
| `too-long` | A Name, or a value the database indexes, is longer than 255 characters |
| `listed-twice` | A list of references names one record twice |
| `no-such-record` | A reference names a record that is missing from each target type |
| `several-records` | A reference names a record that more than one target type has. Name the type before the record, as `Actual Location: Harbor Test Center` |
| `same-identity` | Another record of its type has its identity |
| `same-value` | Another record of its type has its value of a unique attribute |
| `disagrees` | A record it names states an attribute the model lists under `agreesOn`, and names another record there than it does, as a CDRL whose order is on another contract |
| `no CI number` | It is a configuration item, a Software that fills a Component role and is not retired, and it waits for a CI Number alias. `cm cmdb workbooks read` issues the number. See CI Number on [Everyday Records](../Introduction/Everyday-Records.md) |
| `software approval of no version` | It is an Authorization of the type `Software approval`, and its subject is a record of another type than Version |
| `software approval with no` and a value | It is a software approval, and it leaves out a value the approval needs. The rule names the value: `issue date`, `expiration date`, `reference`, or `authorizing official` |

### Data Files

Each type's records are in one file in the data folder, named for the type in lower case with hyphens, so Fielded Capability is `fielded-capability.json`. A type has records once its file is in the data folder. A record is an object with its `Name` and its attributes. A reference names the other record by its Name, and a list of references is a list of Names. Where a reference can name records of several types and two of them share the Name, it names the type first, as `Actual Location: Harbor Test Center`.

## UAF Rules

`cm cmdb model check` checks the model against UAF 1.3, where the model folder has `uaf-names.json`. Its first line names the sources the list was read from, with their versions, such as `formal-25-10-01.pdf (UAF 1.3 Part 1, the Domain Metamodel)`. Then it prints a line for each fault, or `no fault`.

| Rule | A type breaks it when |
| --- | --- |
| `cites <name>, which UAF 1.3 does not define` | Its description cites a name after `UAF element:`, `a kind of`, or `as a ... of` that the list lacks. A Part 2 name passes where the description names Part 2 |
| `cites <name> (<place>), not (<domain>, <package>)` | It cites an element with a domain and package other than the ones UAF gives it |
| `is a real thing with no start date`, or `no end date` | It is a real thing, and no date attribute has the mark for its start or its end |
| `has a lifespan mark, and is not a date` | A mark is on an attribute that is not a date |
| `lifespan is <word>, not start, end, or both` | A mark has another word |
| `datedBy names <attribute>, which is no reference to a real thing` | Its `datedBy` names no reference to a real thing |

A real thing is a type whose description cites one of UAF's Individual elements as its element or its kind: an element whose name begins `Actual`, less those that end `Kind`, with FieldedCapability and FillsPost. Repository and Transfer are real things, as kinds of ActualResource and ActualResourceRelationship. Baseline and Version are not. A Baseline ends where the next one's `supersedes` names it, and a Version names the milestones it was released and withdrawn at in `releasedAt` and `withdrawnAt`.

A real thing marks its dates in `schema-attributes.json` with a `lifespan` line on a date attribute. `start` marks the day it began and `end` the day it ended, such as Repository's `createdDate` and `retiredDate`. `both` marks the one day of an event, such as Transfer's `transferDate`, or Actual Project Milestone's `actualDate`, the day the milestone happened, not the day it was planned. A part of a dated record takes the record's dates, and names its reference to it with `datedBy` in its structure entry, as Transfer Item names `transfer`.

```json
"Repository": {
  "createdDate": {"type": 0, "defaultTypeId": 4, "description": "...", "lifespan": "start"},
  "retiredDate": {"type": 0, "defaultTypeId": 4, "description": "...", "lifespan": "end"}
}
```

## UAF Mapping

Each type, with how it stands to UAF 1.3 and the UAF names it cites. An element is the
UAF element itself. A kind of one specializes it. A type that extends UAF stands outside
UAF's elements, and its description says which type and attribute it gives values to.
The place is the document and the page its footer prints, where the name's entry is.

- formal/25-10-01, *Unified Architecture Framework (UAF) Domain Metamodel, Version 1.3*.
- formal/25-10-03, *Unified Architecture Framework Modeling Language (UAFML), Version 1.3*.
- dtc/24-11-07, the UAF 1.3 Measurements Library.

| Type | Area | Stands to UAF as | UAF names | Place |
| --- | --- | --- | --- | --- |
| Capability | Strategic | element | Capability | formal/25-10-01, page 141 |
| Service | Services | element | Service | formal/25-10-01, page 174 |
| Service Policy | Services | element | ServicePolicy | formal/25-10-01, page 183 |
| Resource Service | Services | element | ResourceService, Service | formal/25-10-01, page 195, and formal/25-10-01, page 174 |
| Service Contract | Services | element | ServiceContract, BillingItem | formal/25-10-01, page 183, and formal/25-10-03, page 276 |
| Required Service Level | Services | element | RequiredServiceLevel | formal/25-10-01, page 236 |
| Actual Service | Services | element | ActualService | formal/25-10-01, page 234 |
| Provided Service Level | Services | element | ProvidedServiceLevel | formal/25-10-01, page 235 |
| Software | Resources | element | Software | formal/25-10-01, page 195 |
| Hardware Model | Resources | element | ResourceArtifact | formal/25-10-01, page 193 |
| System | Resources | element | System | formal/25-10-01, page 195 |
| Technology | Resources | element | Technology | formal/25-10-01, page 207 |
| Resource Role | Resources | element | ResourceRole | formal/25-10-01, page 197 |
| Resource Exchange | Resources | element | ResourceExchange, ExchangeProperties | formal/25-10-01, page 199, and formal/25-10-03, page 278 |
| Version | Resources | element | VersionOfConfiguration, VersionSuccession | formal/25-10-01, page 208, and formal/25-10-01, page 208 |
| Resource Constraint | Resources | element | ResourceConstraint | formal/25-10-01, page 205 |
| Actual Resource | Actual Resources | element | ActualResource | formal/25-10-01, page 232 |
| Actual Resource Role | Actual Resources | element | ActualResourceRole | formal/25-10-03, page 160 |
| Actual Resource Relationship | Actual Resources | element | ActualResourceRelationship | formal/25-10-01, page 232 |
| Security Enclave | Security | element | SecurityEnclave | formal/25-10-01, page 215 |
| Actual Enclave | Security | element | ActualResource, SecurityEnclave | formal/25-10-01, page 232, and formal/25-10-01, page 215 |
| Security Control Family | Security | element | SecurityControlFamily | formal/25-10-01, page 212 |
| Security Control | Security | element | SecurityControl, SecurityControlProperties | formal/25-10-01, page 212, and formal/25-10-03, page 280 |
| Security Constraint | Security | element | SecurityConstraint | formal/25-10-01, page 220 |
| Security Control Assessment | Security | element | SecurityControlAssessmentProperties, SecurityImpactProperties | formal/25-10-03, page 280, and formal/25-10-03, page 281 |
| Authorization | Security | extends |   |   |
| Post | Personnel | element | Post | formal/25-10-01, page 186 |
| Responsibility | Personnel | element | Responsibility | formal/25-10-01, page 187 |
| Competence | Personnel | element | Competence | formal/25-10-01, page 190 |
| Actual Organization | Personnel | element | ActualOrganization | formal/25-10-01, page 230 |
| Actual Person | Personnel | element | ActualPerson | formal/25-10-01, page 231 |
| Actual Post | Personnel | element | ActualPost | formal/25-10-01, page 231 |
| Fills Post | Personnel | element | FillsPost | formal/25-10-01, page 191 |
| Actual Responsibility | Personnel | element | ActualResponsibility | formal/25-10-01, page 233 |
| Requires Competence | Personnel | element | RequiresCompetence | formal/25-10-01, page 191 |
| Provides Competence | Personnel | element | ProvidesCompetence | formal/25-10-01, page 235 |
| Clearance | Personnel | extends |   |   |
| Credential | Personnel | extends |   |   |
| Account Access | Personnel | element | ActualResourceRole, ActualPerson | formal/25-10-03, page 160, and formal/25-10-01, page 231 |
| Facility Access | Personnel | extends |   |   |
| Actual Risk | Security | element | ActualRisk, RiskProperties | formal/25-10-01, page 240, and formal/25-10-03, page 280 |
| Project | Projects | element | Project | formal/25-10-01, page 222 |
| Actual Project | Projects | element | ActualProject | formal/25-10-01, page 226 |
| Actual Project Milestone | Projects | element | ActualProjectMilestone | formal/25-10-01, page 227 |
| Standard | Standards | element | Standard | formal/25-10-01, page 229 |
| Protocol | Standards | element | Protocol | formal/25-10-01, page 228 |
| Actual Location | Parameters | element | ActualLocation | formal/25-10-01, page 237 |
| Measure | Parameters | element | Measurement | formal/25-10-01, page 246 |
| Actual Measurement | Parameters | element | ActualMeasurement | formal/25-10-01, page 238 |
| Readiness Kind | Lookup Types | element | ResourceReadinessKind, ActualMilestoneKind | formal/25-10-01, page 32, figure, and formal/25-10-03, page 141 |
| Role Kind | Lookup Types | element | RoleKind | formal/25-10-03, page 112 |
| Criticality | Lookup Types | element | Criticality, MotivationalMeasurements | Measurements Library, and formal/25-10-03, page 278 |
| Software Kind | Lookup Types | extends |   |   |
| Relationship Kind | Lookup Types | a kind of |   |   |
| Document State | Lookup Types | extends |   |   |
| Measurement Kind | Lookup Types | element | ActualMeasurementKind | formal/25-10-03, page 168 |
| Project Kind | Lookup Types | element | ProjectKind | formal/25-10-03, page 142 |
| Rule Kind | Lookup Types | element | RuleKind | formal/25-10-03, page 19 |
| Responsible Role Kind | Lookup Types | element | ResponsibleRoleKind | formal/25-10-03, page 103 |
| Pricing Type | Lookup Types | element | PricingType | formal/25-10-03, page 279 |
| Periodicity | Lookup Types | element | Periodicity | formal/25-10-03, page 279 |
| Location Kind | Lookup Types | a kind of |   |   |
| Security Level | Lookup Types | extends |   |   |
| Service Family | Lookup Types | extends |   |   |
| Contract Kind | Lookup Types | a kind of |   |   |
| Organization Type | Lookup Types | a kind of |   |   |
| Competence Kind | Lookup Types | a kind of |   |   |
| Competence Status | Lookup Types | extends |   |   |
| Actual Post Status | Lookup Types | extends |   |   |
| Employee Type | Lookup Types | extends |   |   |
| Employment Status | Lookup Types | extends |   |   |
| Support Type | Lookup Types | extends |   |   |
| Rank | Lookup Types | extends |   |   |
| Clearance Level | Lookup Types | extends |   |   |
| Clearance Status | Lookup Types | extends |   |   |
| Investigation Type | Lookup Types | extends |   |   |
| Credential Type | Lookup Types | a kind of |   |   |
| Credential Status | Lookup Types | extends |   |   |
| Account Type | Lookup Types | a kind of |   |   |
| Account Status | Lookup Types | extends |   |   |
| Facility Access Type | Lookup Types | a kind of |   |   |
| Facility Access Status | Lookup Types | extends |   |   |
| Authorization Type | Lookup Types | a kind of |   |   |
| Authorization Status | Lookup Types | extends |   |   |
| Document Type | Lookup Types | a kind of |   |   |
| Function | Resources | element | Function | formal/25-10-01, page 202 |
| Resource Interface | Resources | element | ResourceInterface | formal/25-10-01, page 200 |
| Operational Activity | Operational | element | OperationalActivity | formal/25-10-01, page 169 |
| Project Activity | Projects | element | ProjectActivity | formal/25-10-01, page 226 |
| Alias | Architecture Management | element | Alias | formal/25-10-01, page 126 |
| Whole Life Configuration | Resources | element | WholeLifeConfiguration | formal/25-10-01, page 209 |
| Fielded Capability | Actual Resources | element | FieldedCapability, ActualResource | formal/25-10-01, page 234, and formal/25-10-01, page 232 |
| Capability Configuration | Resources | element | CapabilityConfiguration | formal/25-10-01, page 192 |
| Baseline Member | Resources | extends |   |   |
| Information | Standards | element | Information, ClassificationAttributes | formal/25-10-01, page 128, and formal/25-10-03, page 276 |
| Skill Level | Lookup Types | extends |   |   |
| Store Kind | Lookup Types | extends |   |   |
| Baseline | Resources | a kind of | VersionOfConfiguration | formal/25-10-01, page 208 |
| Product Status | Lookup Types | extends |   |   |
| Version Status | Lookup Types | extends |   |   |
| Deployment Status | Lookup Types | extends |   |   |
| Environment Type | Lookup Types | extends |   |   |
| Document Status | Lookup Types | extends |   |   |
| Priority | Lookup Types | extends |   |   |
| Baseline Type | Lookup Types | extends |   |   |
| Baseline Status | Lookup Types | extends |   |   |
| Component Origin | Lookup Types | extends |   |   |
| Service Branch | Lookup Types | extends |   |   |
| Pay Grade | Lookup Types | extends |   |   |
| Board Decision | Projects | a kind of | ActualProjectMilestone | formal/25-10-01, page 227 |
| Acceptance | Projects | a kind of | ActualProjectMilestone | formal/25-10-01, page 227 |
| Board Decision Outcome | Lookup Types | extends |   |   |
| Change Class | Lookup Types | extends |   |   |
| Baseline Milestone | Lookup Types | extends |   |   |
| Delivery Method | Lookup Types | extends |   |   |
| Control Change | Projects | a kind of | ActualProjectMilestone | formal/25-10-01, page 227 |
| Management Baseline | Resources | a kind of | VersionOfConfiguration | formal/25-10-01, page 208 |
| Software Library | Actual Resources | a kind of | ActualResource | formal/25-10-01, page 232 |
| Library Transaction | Actual Resources | a kind of | ActualResourceRelationship | formal/25-10-01, page 232 |
| Change Commitment Record | Change Records | extends |   |   |
| Management Baseline Type | Lookup Types | extends |   |   |
| Library Tier | Lookup Types | extends |   |   |
| Library Transaction Type | Lookup Types | extends |   |   |
| Serialization Type | Lookup Types | extends |   |   |
| Interchangeability | Lookup Types | extends |   |   |
| Assessment Type | Lookup Types | extends |   |   |
| Assessment Status | Lookup Types | extends |   |   |
| Security Waiver | Security | a kind of | SecurityConstraint | formal/25-10-01, page 220 |
| Scan Finding Category | Lookup Types | extends |   |   |
| Refresh Run | Status Accounting | extends |   |   |
| Import Run | Status Accounting | extends |   |   |
| Dependency Mirror | Actual Resources | a kind of | ActualResource | formal/25-10-01, page 232 |
| Dependency Mirror Package | Resources | a kind of | VersionOfConfiguration | formal/25-10-01, page 208 |
| Transfer | Actual Resources | a kind of | ActualResourceRelationship | formal/25-10-01, page 232 |
| Transfer Item | Actual Resources | a kind of | ActualResourceRelationship | formal/25-10-01, page 232 |
| Transfer Verification | Audits And Reviews | extends |   |   |
| Transfer Media | Actual Resources | a kind of | ActualResource | formal/25-10-01, page 232 |
| Transfer Direction | Lookup Types | extends |   |   |
| Transfer Mechanism | Lookup Types | extends |   |   |
| Transfer Outcome | Lookup Types | extends |   |   |
| Seal Condition | Lookup Types | extends |   |   |
| Media Type | Lookup Types | element | ResourceInformationProperties | formal/25-10-03, page 280 |
| Media Disposition | Lookup Types | extends |   |   |
| Record Origin | Lookup Types | extends |   |   |
| Distribution Request | Actual Resources | a kind of | ActualResourceRelationship | formal/25-10-01, page 232 |
| Distribution | Actual Resources | a kind of | ActualResourceRelationship | formal/25-10-01, page 232 |
| Distribution Verification | Audits And Reviews | extends |   |   |
| Distribution Incident | Actual Resources | a kind of | ActualResourceRelationship | formal/25-10-01, page 232 |
| Distribution Protection | Actual Resources | a kind of | ActualResourceRelationship | formal/25-10-01, page 232 |
| Distribution Stage | Lookup Types | extends |   |   |
| Incident Kind | Lookup Types | extends |   |   |
| Network Type | Lookup Types | extends |   |   |
| Requirement | Requirements | extends |   |   |
| Requirement Version | Requirements | extends |   |   |
| Specification Paragraph | Requirements | extends |   |   |
| CDRL | Deliverables | extends |   |   |
| Library Item | Actual Resources | a kind of | ActualResource | formal/25-10-01, page 232 |
| Document Review Report | Audits And Reviews | extends |   |   |
| Requirement Type | Lookup Types | extends |   |   |
| Requirement Status | Lookup Types | extends |   |   |
| Verification Method | Lookup Types | extends |   |   |
| CDRL Frequency | Lookup Types | element | Periodicity | formal/25-10-03, page 279 |
| Library Item Type | Lookup Types | extends |   |   |
| Distribution Status | Lookup Types | extends |   |   |
| Review Status | Lookup Types | extends |   |   |
| ERB Status | Lookup Types | extends |   |   |
| Peer Review Type | Lookup Types | extends |   |   |
| Peer Review Role | Lookup Types | extends |   |   |
| Defect Category | Lookup Types | extends |   |   |
| Defect Type | Lookup Types | extends |   |   |
| Problem Cause | Lookup Types | extends |   |   |
| Lifecycle Phase | Lookup Types | extends |   |   |
| Baseline Manifest Row | Resources | extends |   |   |
| Baseline Check | Audits And Reviews | extends |   |   |
| Release | Projects | a kind of | ActualProjectMilestone | formal/25-10-01, page 227 |
| Release State History | Projects | a kind of | ActualProjectMilestone | formal/25-10-01, page 227 |
| Release Designation | Lookup Types | extends |   |   |
| Authorization Path | Lookup Types | extends |   |   |
| Baseline Finding Type | Lookup Types | extends |   |   |
| Document Review Comment | Audits And Reviews | extends |   |   |
| Comment Disposition | Lookup Types | extends |   |   |
| CDRL Variant | Deliverables | extends |   |   |
| Contract | Deliverables | extends |   |   |
| Delivery Order | Deliverables | extends |   |   |
| CLIN | Deliverables | extends |   |   |
| Data Item Description | Deliverables | extends |   |   |
| Charge Code | Deliverables | extends |   |   |
| Library Receipt | Actual Resources | a kind of | ActualResourceRelationship | formal/25-10-01, page 232 |
| Library Receipt Document | Actual Resources | a kind of | ActualResourceRelationship | formal/25-10-01, page 232 |
| Configuration Audit | Audits And Reviews | extends |   |   |
| Audit Action Item | Audits And Reviews | extends |   |   |
| Deliverable Direction | Lookup Types | extends |   |   |
| Contract Status | Lookup Types | extends |   |   |
| Charge Code Status | Lookup Types | extends |   |   |
| CLIN Contract Type | Lookup Types | extends |   |   |
| Receipt Outcome | Lookup Types | extends |   |   |
| Audit Kind | Lookup Types | extends |   |   |
| Action Item Status | Lookup Types | extends |   |   |
| Install Tool | Lookup Types | extends |   |   |
| Test Status | Lookup Types | extends |   |   |
| Test | Requirements | extends |   |   |
| Verification Evidence | Requirements | extends |   |   |
| Repository | Actual Resources | a kind of | ActualResource | formal/25-10-01, page 232 |
| Repository Split | Actual Resources | a kind of | ActualResourceRelationship | formal/25-10-01, page 232 |
| Split Destination | Actual Resources | a kind of | ActualResourceRelationship | formal/25-10-01, page 232 |
| Process Change Request | Change Records | extends |   |   |
| Process Change Response | Change Records | extends |   |   |
| Process Change Signature | Change Records | extends |   |   |
| EXPC Change Request | Change Records | extends |   |   |
| EXPC Affected Organization | Change Records | extends |   |   |
| Process Board | Lookup Types | extends |   |   |
| Process Change Form | Lookup Types | extends |   |   |
| Process Change Disposition | Lookup Types | extends |   |   |
| Software Level | Lookup Types | extends |   |   |
| Development Assurance Level | Lookup Types | extends |   |   |
| Level Of Rigor | Lookup Types | extends |   |   |
| Requirement Parent Kind | Lookup Types | extends |   |   |
| Requirement Parent | Requirements | extends |   |   |
| Requirement Supplemental Reference | Requirements | extends |   |   |
| Unmapped Requirement Field | Requirements | extends |   |   |
| Planned Set | Status Accounting | extends |   |   |
| Report Cadence | Status Accounting | extends |   |   |
| Standard Report | Status Accounting | extends |   |   |
| Report Dependency | Status Accounting | extends |   |   |
| Planned Set Basis | Lookup Types | extends |   |   |
| Phase | Lookup Types | extends |   |   |
| Capability Status | Lookup Types | extends |   |   |
| Partner Configuration | Resources | a kind of | CapabilityConfiguration | formal/25-10-01, page 192 |
| Component Parent Change | Change Records | extends |   |   |
| Commit Source | Lookup Types | extends |   |   |
| Report Scope | Lookup Types | extends |   |   |
| Controlled Branch | Actual Resources | a kind of | ActualResource | formal/25-10-01, page 232 |
| Change Arrival | Change Records | extends |   |   |
| Accepted Commit | Change Records | extends |   |   |
| Problem Declaration | Change Records | extends |   |   |
| Excerpt Mark | Change Records | extends |   |   |
| Override | Change Records | extends |   |   |
| Arrival Outcome | Lookup Types | extends |   |   |
| Release Marking | Lookup Types | element | DisseminationControls, ClassificationAttributes | Measurements Library, and formal/25-10-03, page 276 |
| Country Tag | Lookup Types | extends |   |   |
| FMS Build Option | Lookup Types | extends |   |   |
| Classification Domain | Lookup Types | extends |   |   |
| CR Type | Lookup Types | extends |   |   |
| Feature State | Lookup Types | extends |   |   |
| Bug State | Lookup Types | extends |   |   |
| Feature Field | Lookup Types | extends |   |   |
| Bug Field | Lookup Types | extends |   |   |
| Relation | Lookup Types | extends |   |   |
| DevOps Project | Actual Resources | a kind of | ActualResource | formal/25-10-01, page 232 |
| Pipeline | Actual Resources | a kind of | ActualResource | formal/25-10-01, page 232 |
| Record Edit Action | Lookup Types | extends |   |   |
| Record Edit | Status Accounting | extends |   |   |
| Alias Kind | Lookup Types | extends |   |   |
| Platform Role | Lookup Types | extends |   |   |
| Acceptance Class | Lookup Types | extends |   |   |
| Control Kind | Lookup Types | extends |   |   |
| Audited Kind | Lookup Types | extends |   |   |
| Effectivity | Lookup Types | extends |   |   |
| Release Decision Kind | Lookup Types | extends |   |   |
| Problem Source | Lookup Types | extends |   |   |
| Transfer State | Lookup Types | extends |   |   |
| Decision Origin | Lookup Types | extends |   |   |
| Assessment | Audits And Reviews | extends |   |   |
