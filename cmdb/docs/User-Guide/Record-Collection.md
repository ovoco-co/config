# Record Collection

This chapter brings the program's records into the CMDB module, with the teams that keep them. The configuration management lead plans the collection and finds the sources. The configuration management lead fits the schema to one site, has Codex draft records from the program's documents, and brings the records in a batch at a time. Each keeping team has a section of its own under Team Records, with its part in each batch. After this chapter, each type of record is in the data files, checked against its sources, and each team keeps its own.

The sections run in the order the work goes. Find where you are in the table, and start at the first section that is not done.

| Section | Do it when | Done when |
| --- | --- | --- |
| Plan | You start, before any record | The batch plan names the teams, the leads, and the confirm-by days of each batch |
| Sources | The plan is written | The source inventory names a source for each area |
| Schema Fit | Before the first workbook. Its Findings has a decision for each fact the model lacks a place for | `cm cmdb records check --from cmdb\trial\data` ends with `no finding`, and `cm cmdb trial check` ends with `Checked <count> values: 0 not on their lines, 0 records with no Source`. See Trial Check |
| Codex Drafts | The trial's records are to come from documents' text, by Codex. Skip it where you took the trial records by hand | `cm cmdb trial check` ends with `Checked <count> values: 0 not on their lines, 0 records with no Source` |
| First Workbook, on [Workbooks](Workbooks.md) | Schema Fit is done, and the records in `cmdb\trial\data` are to be kept | The workbook is taken in, and the records are in the data folder |
| Batches | The teams hand over their records, a batch at a time | Each batch's records are loaded, and each batch but the Lists batch passed its sample check |
| Team Records | The records are in, and each team keeps its own | Each team has its workbook round |

## Before You Begin

- A terminal set up for the kit, in cm-kit's workspace folder. Go there with `cd <workspace-folder>` before the first command, since this page's relative paths, such as `cmdb\trial\files`, start at the terminal's folder. See New Terminal on Workspaces, in the Installation part of cm-kit's manual.

## Plan

Plan how the program's records get found and entered before a keeping team or Codex drafts one. The configuration management lead writes the plan with the lead of each keeping team. A keeping team is the team that answers for a group of record types. It confirms their values, and it approves a change to them. The plan decides what gets a record, which team keeps each type, and the batches the records come in.

### Configuration Items

A thing is a configuration item, and gets a record, where the program has to know what it is, which version of it is where, and what changed in it. Ask these of each candidate.

- Does a change to it need an approval, or a release, or an install record?
- Does a delivery, an audit, or a report name it?
- Is more than one version of it in use, or installed in more than one place?
- Would a fault in it be traced to its version?

A thing that earns a yes on one of these questions gets a record, and the rest stay out, such as a tool's own settings, or a runtime layer the program changes only with the product around it. Decide how far down a product breaks into parts by the same test. Break it where a part is changed, released, or installed apart from the rest, and stop there. Write down what is left out and why, so the next person reads the decision rather than making it again.

### Keeping Teams

The model names the keeping team of each record type. List the teams, with the types each keeps.

PowerShell:

```powershell
cm cmdb workbooks teams
```

Git Bash:

```bash
cm cmdb workbooks teams
```

The command shows each team with its count of types, and the types under it. Each team has a section of its own under Team Records, such as Field Service. Ask each team to name one lead, the person who answers for its records and returns its workbook.

### Batch Order

A batch is one step of the collection. It is a group of record types that the teams fill in during the same weeks, each team in its own workbook. The configuration management lead then checks the batch's records together, by one sample against their sources. A batch is small enough for the teams to fill in by a confirm-by day, and for one sample to check.

The batches run in a fixed order, because a record names other records. A Fills Post names an Actual Person and an Actual Post, for example. `cm cmdb records check` reports `no-such-record` where a record names one the data files lack. So a batch's records name only records of the same batch or of a batch before it, and each batch's check can pass.

- The Lists batch comes first, since the other types choose their values from the lists.
- The Directory batch brings in who works on the program, and the contracts they work under. Its records name only lists, and one another.
- The Products batch brings in what the program builds and uses, with its versions. A version names the milestone it was released at, so the projects come in this batch too.
- The Sites batch brings in the real things, each installed or kept in one place, such as a system fielded at a site. A site's system names the product it runs, so this batch follows the Products batch.
- The Changes batch comes last. Its records, such as a requirement or a board's decision, name records of the batches before it.

A few attributes name a record of a batch that comes after, such as a Capability Configuration's `authorizingDecision`, which names a Board Decision. Leave such a cell blank in its own batch, and write its Name in `Note to CM`. Once the batch that comes after is in, write that type's workbook for its team again, and the team fills the value.

### Batch Plan

Write the batch plan, a document with a section for each batch. In each section, name each team with types in the batch, the team's lead, and the day the team returns its workbook, its confirm-by day. The types of each batch are below, under each keeping team.

A small batch costs nearly as many checks as a large one. See Sample Size. Where a batch of yours has few records, such as the Directory batch of a small program, merge it with the next one.

#### Lists Batch

The lists are the record types whose records are the values another type chooses from, such as Deployment Status. The kit's model has each list's values already. Each team reads its lists, under Lists in its section under Team Records, and adds the values the program uses that a list lacks. The Lists batch skips the sample check, since a list's value comes from the team, not from a source document.

#### Directory Batch

Who works on the program, where, and the contracts they work under.

##### Project Management

- Post.
- Responsibility.
- Competence.
- Actual Organization.
- Actual Person.
- Actual Post.
- Fills Post.
- Actual Responsibility.
- Requires Competence.
- Clearance.
- Facility Access.
- CDRL.
- CDRL Variant.
- Contract.
- Delivery Order.
- CLIN.
- Data Item Description.
- Contract Modification.
- CDRL Submission.
- Charge Code.

##### Field Service

- Actual Location.

##### Training

- Provides Competence.

#### Products Batch

What the program builds and uses, its versions, and the projects that release them.

##### Systems Engineering

- Capability.
- Service.
- System.
- Measure.
- Function.
- Operational Activity.

##### Configuration Management

- Service Policy.
- Resource Service.
- Service Contract.
- Technology.
- Resource Role.
- Resource Exchange.
- Version.
- Resource Constraint.
- Project.
- Actual Project.
- Actual Project Milestone.
- Standard.
- Protocol.
- Resource Interface.
- Whole Life Configuration.
- Information.
- Partner Configuration.

##### Project Management

- Required Service Level.
- Project Activity.

##### Software Development

- Software.

##### Infrastructure

- Hardware Model.

#### Sites Batch

The real things, each installed or kept in one place, such as a system fielded at a site, a server, or an item of the library.

##### Configuration Management

- Actual Service.
- Provided Service Level.
- Actual Resource.
- Actual Resource Relationship.
- Security Enclave.
- Actual Enclave.
- Security Control Family.
- Security Control.
- Security Control Assessment.
- Credential.
- Software Library.
- Library Transaction.
- Distribution Request.
- Distribution.
- Distribution Incident.
- Library Item.
- Library Receipt.
- Library Receipt Document.
- DevOps Project.
- Pipeline.

##### Infrastructure

- Account Access.

##### Field Service

- Actual Resource Role.
- Actual Measurement.
- Fielded Capability.
- Capability Configuration.

##### Security

- Security Constraint.
- Authorization.
- Actual Risk.
- Transfer.
- Transfer Item.
- Transfer Media.
- Distribution Protection.

##### Product Security

- Security Waiver.

##### DevSecOps

- Dependency Mirror.
- Dependency Mirror Package.
- Repository.
- Repository Split.
- Split Destination.
- Controlled Branch.

#### Changes Batch

The requirements, and the records of each change, from a board's decision to a release and its audit.

##### Systems Engineering

- Requirement.
- Requirement Version.
- Specification Paragraph.
- EXPC Change Request.
- EXPC Affected Organization.
- Requirement Parent.
- Requirement Supplemental Reference.
- Unmapped Requirement Field.

##### Configuration Management

- Alias.
- Baseline.
- Board Decision.
- Acceptance.
- Control Change.
- Management Baseline.
- Import Run.
- Distribution Verification.
- Document Review Report.
- Baseline Manifest Row.
- Baseline Check.
- Release.
- Release State History.
- State Change.
- Document Review Comment.
- Configuration Audit.
- Audit Action Item.
- Planned Set.
- Report Cadence.
- Standard Report.
- Report Dependency.
- Component Parent Change.
- Accepted Commit.
- Problem Declaration.
- Excerpt Mark.
- Record Edit.
- Assessment.

##### Project Management

- Change Commitment Record.
- Refresh Run.
- Process Change Request.
- Process Change Response.
- Process Change Signature.

##### Security

- Transfer Verification.

##### DevSecOps

- Change Arrival.
- Override.

##### Test And Evaluation

- Test.
- Verification Evidence.

### Definitions Session

People often think they agree on what a word means when they do not. Two teams can both say "site" and mean a building and a ship. Before a team collects the values of a batch, meet with it for a short session.

Read the team the first line of each of its types in the batch from [Record Types](../Reference/Record-Types.md). Ask the team what it means by each, in its own words, with an example. Write down each place the team's meaning and the type's differ.

Settle each difference before the team starts. Either the team takes the type's meaning, or the database designer changes the model, through a model change with its own pull request. A meaning the team and Codex both need goes into the rules Codex reads, `cmdb\AGENTS.md` in the workspace.

### Sample Size

Before a batch counts as done, the configuration management lead checks a random sample of its records against their sources. See Sample Check under Batches. A batch passes where each value of the sample matches its source, and otherwise goes back to its team with the wrong values named. For a limit of 5 percent wrong values, checked with 90 percent confidence, the sample size is in this table. Plan the configuration management lead's time for each batch from it.

| Records in the batch | Records to check |
| --- | --- |
| 50 | 27 |
| 100 | 37 |
| 200 | 41 |
| 500 | 43 |
| 1,000 | 44 |
| 2,000 or more | 45 |

A large batch costs about 45 checks whatever its size. `cm cmdb batch sample` works out the number for any batch and draws the records.

### Progress

Run `cm cmdb records measures` after each batch. See Measures under Sample Check under Batches. It shows a line of counts for each keeping team. Keep the lines for each batch beside the batch plan, so the counts show the collection's progress. `cm cmdb trial gaps` lists, under `not stated:`, the attributes the draft records leave blank.

## Sources

Find where each batch's records are, and choose how each value gets found. The configuration management lead does this with each team's lead, after the plan and before the first batch.

### Source Inventory

List each source that gives records, one line for a source.

| Column | What goes in it |
| --- | --- |
| Source | The document, system, or person, such as the contract, the document register, or the directory |
| Holder | The person or office that keeps it |
| Network | The network it is on |
| Areas | The areas of the model it gives records for |
| Kind | A system that keeps the records, an approved document, a report, a person, or a draft |
| Date | When it was last brought up to date |

Take a value from the strongest source that gives it. A system that keeps the records comes first, then an approved document such as the contract or a signed plan. A report or a brief comes next, then a person who knows it, and last a draft. A copy of a document is weaker than the document's holder, and a copy of a superseded revision weaker still. Sources By Area names the usual sources for each area.

### Discovery Methods

Choose how each value gets found. The configuration management lead picks the method for each source in the Source Inventory. The methods below are in order of trust. A value found by a method higher on the list needs less checking than one found lower down.

#### System Of Record

Where a system keeps the records, read them from it rather than type them again. cm-kit reads Azure DevOps and the repositories, with their release tags. It also reads each release's software bill of materials, the design databases' catalogs, and the install tables. For another system, export its records, and have the kit read the export. See Tables From Documents on [Records](Records.md). The kit reads an export saved as a workbook or a CSV file, such as a directory's groups and members. It also reads a JSON export that lists records, such as a monitoring tool's hosts, and a software bill of materials in SPDX or CycloneDX. You map each export's columns once, and the map serves each export of the same tool after it.

#### Tables In Documents

Where the values are in tables, such as a register, a list, a log, or a folder of change request forms, have the kit make the records. See Tables From Documents on [Records](Records.md). You map each layout of table once, and the kit writes a record for every row of every table of that layout, with the file and line it came from. The kit reads every row the same way, so a long register takes the same checking as a short one. Do this before you give Codex the documents.

#### Codex Drafts From Documents

Where the values are in the text of documents, outside their tables, have Codex draft the records. See Record Drafts under Codex Drafts. Codex sorts before it writes, names the file and the line each record came from, and writes what it could not place into the trial's findings. Codex makes mistakes a table does not, so `cm cmdb trial check` lists each value that is not on the line its record names, and you read those values first. Give Codex the strongest copy of each document there is, the current revision from its holder, since a draft is only as good as its source.

#### Team's Workbook

Where only people know the values, the team fills them in its workbook, with what the system and the drafts found already in it. The team types the right value over what is wrong, for the configuration management lead to decide, fills each blank cell, and names its source in the `Source` column. See Filling In under Workbook Files on [File Layouts](../Reference/File-Layouts.md) for the rules.

#### Walk-Through

For a site, a product, or a process that only a person knows, meet that person, and fill the workbook as they talk. Name the person and the day in the `Source` column.

#### Values No Source Gives

A value the sources leave out stays a blank cell, and the reason goes into `Note to CM`. A guess is worse than a blank cell, since the next reader takes it as found.

### Sources By Area

Find where each area's records usually are. The configuration management lead uses this list to start the Source Inventory, and checks each source against what the program has. Within an area, the sources are in order of trust: take a value from the first source that has it.

#### Directory

Organizations, people, posts, and teams.

- The directory of each network: an export of its groups and their members gives the people and the teams, as the people sign in. Save it as a CSV file, such as PowerShell's `Export-Csv` writes, and the kit reads it as a table.
- The staffing plan and the organization chart, for the posts and who fills each.
- The contract's key personnel list.
- The team leads, for what the documents leave out.

#### Contracts

Contracts, orders, line items, data item descriptions, deliverables, and charge codes.

- The contract and each modification: its schedule of supplies or services for the line items, and its contract data requirements list, DD Form 1423, for each deliverable with its data item description, frequency, and first submission. A CDRL's `asOfDate`, `firstSubmission`, and `subsequentSubmissions` take the form's blocks 11 to 13 as written. Where those blocks print SEE BLOCK 16, the remarks of block 16 go in `dueTerms`, and the remarks on the data item description in `tailoring`. `approvalCode`, `distributionStatement`, and `addressees` take blocks 8, 9, and 14. A line item's `appropriation`, `option`, and `fmsCase` come from the schedule of supplies or services. Each modification is a Contract Modification.
- Each delivery order and its modifications.
- The statement of work, for the scope of each line item.
- The finance office's timekeeping system, for the charge codes.

#### Products

Software, systems, versions, and components.

- The code repositories, and their file to component map, for the components.
- Each release's software bill of materials, for the commercial and open source software inside it, with versions and suppliers. The kit reads an SPDX or CycloneDX file as a table of its packages.
- The release tags, and each release's version description document.
- The design databases' own catalogs, for the database resources.
- The solution model, for the components and the interfaces between them.

#### Sites

Where a product is used, and what is installed there.

- The sheet of what each site system should run, which the configuration management lead keeps.
- The monthly install tables the field service representatives send.
- Each site's support book and logbook, which stay at the site and which a field service representative reads there.
- Each site's authorization package, for the enclave it runs in.

#### Library

The definitive media library's items and the documents.

- The library's own folders, with each release's and each receipt's files and checksums.
- The document repository's record of each revision.
- The log of each deliverable's submission.

#### Requirements

Requirements, their versions, and the paragraphs they trace to.

- The specifications and their paragraphs.
- ATC's requirement files in the repositories.
- The customer's change request exports.

#### Changes

Process change requests, boards, and their decisions.

- Each board's minutes and decision log.
- The process change request log.

#### Audits

Audits, assessments, and their action items.

- Each audit's report and its action items.

#### Security

Authorizations, risks, waivers, and transfers.

- The authorization packages, with their controls and assessments.
- The risk register.
- The record of each transfer between networks.
- The classification guide, for where each kind of record is placed.

#### Infrastructure

Hardware, networks, and locations.

- The hardware inventory, with its asset tags.
- The network diagrams.

#### Services

The services the program uses and provides.

- The organization's catalog of IT services and products.
- The service agreements, for each service's levels and support end date.

## Schema Fit

Use one real site's paperwork to find where the kit's site records differ from how you keep them, and change the schema in your workspace to match. The configuration management lead does this before filling the site records. The Field Service Lead supplies the site's paperwork, so you work from that paperwork alone. You write the trial records by hand in a workbook, or have Codex write them.

This section also needs these.

- One site's paperwork from the Field Service Lead. See Site Paperwork, below.

### Site Paperwork

Send the Field Service Lead this request. Any site will do.

```text
For one site of your choice, please send what you have, in any form:
- the customer change requests the site is working now;
- the monthly and quarterly software lists the site installs;
- the hardware package list for the site, including what other contractors install onto;
- the site's systems, with each system's network and level.
```

Save what comes back in `cmdb\trial\files` in the workspace, as it arrived. Where `cmdb\trial` has this site's files already, leave them, and run the steps again over the same folder. For another site's files, rename `cmdb\trial` first, such as to `trial-first`.

### Site Types

The site paperwork feeds these types. Each record of a type is one of these things.

| Type | One record is |
| --- | --- |
| Actual Location | The site itself |
| Fielded Capability | One real system at the site. Its `location` names the site, its `resourceType` the System it is, such as Example Planner, and its `enclave` the Actual Enclave it is on. Where the site runs more than one kind of system, its `platformRole` names its kind |
| Capability Configuration | What the site should run on one kind of system. Its `location` names the site, `platformRole` the kind of system, `version` the product version, and `deploymentStatus` where the deployment stands. `startDate` and `endDate` are the first and last day it was what the site should run, and `replacedBy` names the configuration that came after it |
| Actual Resource Role | One build installed on a system. Its `whole` names the Fielded Capability, `version` the build, and `startDate` and `endDate` when it went in and came out. `installedBy` names the person who installed it |
| Version | One product version or one build of a component. Its `of` names the System or Software it is a version of, with its `versionNumber` and `buildNumber` |
| Library Item | The media the site installs from, as the library accepted it |

[Everyday Records](../Introduction/Everyday-Records.md) shows these records filled in, under Site System. Write a page of these types, to read beside the paperwork.

PowerShell:

```powershell
cm cmdb model describe --types "Actual Location" "Fielded Capability" "Capability Configuration" "Actual Resource Role" Version "Library Item" --out cmdb\trial\types.md
```

Git Bash:

```bash
cm cmdb model describe --types "Actual Location" "Fielded Capability" "Capability Configuration" "Actual Resource Role" Version "Library Item" --out cmdb/trial/types.md
```

The command shows `Wrote cmdb\trial\types.md: 6 types`. The page has a section per type with a row per attribute. Its section How These Types Link says which type names which, such as a Fielded Capability naming its Actual Location in `location`. Its section Types These Name lists the other types these types name, such as System and Actual Enclave, each with its description. The command makes the `cmdb\trial` folder where it does not exist.

### Trial Records By Hand

Use one route for a trial. Both write into `cmdb\trial\data` and `cmdb\trial\findings.md`, which `cmdb\AGENTS.md` and the Codex prompts name.

To write the trial by hand, write a workbook of the site types.

PowerShell:

```powershell
cm cmdb workbooks write --types "Actual Location" "Fielded Capability" "Capability Configuration" "Actual Resource Role" Version "Library Item" --out cmdb\trial\site.xlsx
```

Git Bash:

```bash
cm cmdb workbooks write --types "Actual Location" "Fielded Capability" "Capability Configuration" "Actual Resource Role" Version "Library Item" --out cmdb/trial/site.xlsx
```

The command shows `Wrote cmdb\trial\site.xlsx: 6 sheets of types, 0 records`.

Fill one row per item from the paperwork, with the file and row in Source, such as `systems.csv, row 2`. A column that takes a list value offers the list in a drop-down. A column that names another record takes that record's Name, from its own sheet in this workbook or from your data folder. Where the record it names is in neither, such as the System Example Planner that a Fielded Capability's `resourceType` names, leave the cell blank and write the Name in Note to CM. Where one row of the paperwork names several systems, write one row per system, unless the column takes several records, which the Kind column of `cmdb\trial\types.md` shows as `several`, and then separate the Names with `; `. Where the paperwork states a fact the columns lack a place for, write it in Note to CM. Then take the workbook into the trial folder, which the command makes.

PowerShell:

```powershell
cm cmdb workbooks read cmdb\trial\site.xlsx --into cmdb\trial\data
```

Git Bash:

```bash
cm cmdb workbooks read cmdb/trial/site.xlsx --into cmdb/trial/data
```

The command writes the trial records. It shows a line for each sheet with the records it added, such as `Fielded Capability: added 2, filled 0 blanks`. Where a row breaks a rule, it shows the fault by sheet, row, and column and writes the records anyway, since in a trial a fault is a finding. It calls each note, and each value that differs from a record already kept, a mark. The output runs in this order.

- Each fault, such as `Fielded Capability, row 4, enclave: names Actual Enclave "Blue", which no row or record has`.
- The line for each sheet.
- Each mark, with `: note:` in it for a note, such as `Fielded Capability North Site T4: note: System is Example Planner`.
- A line starting `Wrote`, with the count of data files and the count of marks.
- The count of marks, such as `1 mark to decide`, on the error stream. The count leaves the faults out. Where the output goes to a file or another program, this line can come first.

It exits 1 when there are faults or marks. Make `cmdb\trial\findings.md`, a plain text file, and copy each fault and each note line into it. Findings works from it. A file of the paperwork that the sheets lack a row for, such as the change request or the hardware package list, goes into `findings.md` by its filename, with what it states that the types lack a place for.

### Trial Records With Codex

Codex can write the trial in place of Trial Records By Hand. Follow Record Drafts under Codex Drafts, by its steps for a whole folder. Do Rules For Codex, then Text Of The Files, since the sort prompt reads the text in `cmdb\trial\text`. Open Codex in the workspace. The files and `cmdb\trial\types.md` are in place already, so go on from Sort Prompt to Value Check Against The Source. When Codex has written the findings, come back to Trial Check below.

### Trial Check

PowerShell:

```powershell
cm cmdb records check --from cmdb\trial\data
cm cmdb trial gaps --from cmdb\trial\data --types "Actual Location" "Fielded Capability" "Capability Configuration" "Actual Resource Role" Version "Library Item"
```

Git Bash:

```bash
cm cmdb records check --from cmdb/trial/data
cm cmdb trial gaps --from cmdb/trial/data --types "Actual Location" "Fielded Capability" "Capability Configuration" "Actual Resource Role" Version "Library Item"
```

The check reads the trial over your data folder, so a list value or a record the data folder already has is found there. It names each fault in the trial records by type and Name, such as `Fielded Capability North Site T5: no-such-record: enclave: Blue`, and ends with the count of records and the count of findings. See Check Rules on [Record Types](../Reference/Record-Types.md) for what each rule means. These rules come up in a trial.

- `no-such-record`: the value names a record that neither the trial nor the data folder has. Add that record to the trial, or write the fact in Note to CM.
- `same-identity`, or `another record has the same` from the take-in: records share the attributes that identify a record of the type, which the Identity column of `cmdb\trial\types.md` numbers. Where two real items share them, such as one build installed twice on one system on one day, in two folders, the identity lacks an attribute, and that is a finding for Findings. Where a link you left blank is part of the identity, such as a Version's `of`, the blank alone can make records look alike. Fill the link once its record exists, before treating it as a finding. Each take-in shows a fault in the trial's records again, by its type and Name, until you settle it.

The gaps list gives each type's count of trial records, such as `Fielded Capability: 2 records`. Below it, `not stated:` lists the attributes each record leaves blank, and a line for each other attribute says how many records state it, such as `enclave: 1 of 2`. A type that has zero trial records reads `no trial records`.

### Findings

Decide each fact the schema lacks a place for, each attribute in `not stated`, and each open item, and write the decision beside its line in `cmdb\trial\findings.md`:

- A fact the schema lacks a place for: add an attribute, or a type where the fact is about a thing of its own, such as a hardware package.
- An attribute the trial leaves unstated: keep it where a report or another file needs it, and drop it otherwise.
- An open item: answer it, or ask the Field Service Lead.

### Schema Changes

Make the decided changes in `cmdb\model\schema-structure.json` and `cmdb\model\schema-attributes.json`, by hand or with Codex. A type you add is one more entry at the end of the list in `schema-structure.json`, with its name, its parent area, and a description of one record. [Record Types](../Reference/Record-Types.md) lists the areas and the types under each, such as Resources for a kind of thing and Actual Resources for one real thing. Its attributes are one more entry in `schema-attributes.json`, under the type's name. An attribute is an entry under its type, with a description and its kind:

| The attribute takes | Write |
| --- | --- |
| Text | `{"type": 0, "description": "..."}` |
| A whole number | `{"type": 0, "defaultTypeId": 1, "description": "..."}` |
| Yes or no | `{"type": 0, "defaultTypeId": 2, "description": "..."}` |
| A date | `{"type": 0, "defaultTypeId": 4, "description": "..."}` |
| One record of a type | `{"type": 1, "referenceType": "Fielded Capability", "description": "..."}` |
| Several records of a type | `{"type": 1, "referenceType": "Fielded Capability", "max": -1, "description": "..."}` |

`"required": true` refuses a record that leaves the value blank. `"identity": 1` marks the first attribute that tells one record from another, `"identity": 2` the second, and so on. To add an attribute to an identity, give it the next number, such as `"identity": 7` on Actual Resource Role's `path`, where the type page shows six. That settles the `same-identity` finding of one build installed twice on one system on one day, since the folder now tells those records apart. `"agreesOn": ["contract"]` on a reference makes `cm cmdb records check` report `disagrees` where the record it names states another `contract` than this record does, as a CDRL's `deliveryOrder` does.

For example, a hardware package is a kind of thing, so it is a type of its own under `Resources`, in the structure:

```json
{ "name": "Hardware Package", "parent": "Resources", "description": "A named set of hardware a fielded capability is built from." }
```

Its attributes go in `schema-attributes.json`. Add the attribute inside the type's entry, here Fielded Capability's, among its other attributes, rather than as a second entry for the type:

```json
"Hardware Package": {
  "description": { "type": 0, "description": "What the package is for." },
  "items": { "type": 0, "description": "The hardware the package lists." }
},
"Fielded Capability": {
  "hardwarePackage": { "type": 1, "referenceType": "Hardware Package", "description": "The package the system is built from." }
}
```

Then check the schema.

PowerShell:

```powershell
cm cmdb model check
```

Git Bash:

```bash
cm cmdb model check
```

The command shows `no fault`, or names each fault with its type and attribute. Fix each, and run it again. The description of a type you add names the UAF 1.3 element it is, the element it is a kind of, or says it extends UAF and which attribute it gives values to. Read how each type stands to UAF, with the page of UAF's documents where each name is defined.

PowerShell:

```powershell
cm cmdb model mapping
```

Git Bash:

```bash
cm cmdb model mapping
```

The command shows the UAF Mapping section, a row for each type. The row of a type you added shows the name its description cites and the name's page. Then run the Trial Check commands again, with each type you added in `--types`, so the gaps list reads against the changed schema. A type you add starts with zero trial records until you write some, and an attribute you add is blank on the trial records already taken in. Write a workbook of the added type and of each type that gained an attribute, from the trial, with a filename of its own.

PowerShell:

```powershell
cm cmdb workbooks write --types "Hardware Package" "Fielded Capability" --from cmdb\trial\data --out cmdb\trial\site-2.xlsx
```

Git Bash:

```bash
cm cmdb workbooks write --types "Hardware Package" "Fielded Capability" --from cmdb/trial/data --out cmdb/trial/site-2.xlsx
```

The command shows `Wrote cmdb\trial\site-2.xlsx: 2 sheets of types,` and the count of trial records the sheets show. The Fielded Capability sheet shows the trial's records, each with the Source it gave the first time, and the added column blank. Fill the added sheet and column, and take the workbook into `cmdb\trial\data` as before.

### Second Site

Ask the Field Service Lead for a second site's paperwork, rename `cmdb\trial`, such as to `trial-first`, and run the steps again against the changed schema. A second site is advised before filling in the records, and is not required. A second site shows whether a change fits more than one site. A finding the second site does not repeat may belong to that one site rather than to the schema.

### Result

PowerShell:

```powershell
cm cmdb model check
cm cmdb records check
```

Git Bash:

```bash
cm cmdb model check
cm cmdb records check
```

The first shows `no fault`, and the second's last line ends `no finding`. These check the schema and your data folder. The trial in `cmdb\trial\data` is checked under Trial Check, and its faults are findings, not a reason to stop. Keep the site paperwork in `cmdb\trial\files` unchanged, and `cmdb\trial\findings.md` with your decisions. The records in `cmdb\trial\data` are for reading: the site records you keep come later, through First Workbook on [Workbooks](Workbooks.md), once the schema fits.

## Codex Drafts

### Component Outline

Have Codex read the developer documentation and write an outline of the software it describes. The outline puts each thing the documentation names into a table of its kind. Systems and products come first, then the components each product is made of, then the programs each component builds. The tables after them list the tools the developers use but the team does not deliver. Others list the servers and databases the software runs on. The last ones list the controlled documents and the data the team delivers, and the questions Codex could not settle.

A second prompt finds where each program installs. The configuration management lead does this before drafting the component records. Codex writes the outline and the answers into the trial folder and stops. You read them against the documentation and correct them. Codex drafts the records after that, sorted by your corrected outline.

This section also needs these.

- The developer documentation. An export of the developers' wiki is the usual start. The software design document and the version description documents add the component list and the installed files, and the installers' documentation says where each program goes.
- Codex, with the rules in `cmdb\AGENTS.md`. See Rules For Codex under Record Drafts. The outline prompt reads the `Folders` and `Words` sections of those rules.

#### Documentation In The Trial Folder

Copy the documentation into `cmdb\trial\files` in the workspace, as it came. Where `cmdb\trial` has the documentation already, leave it, and run the prompts again over the same folder. To keep the first outline beside the second, rename `cmdb\trial` first, such as to `trial-first`.

PowerShell:

```powershell
New-Item -ItemType Directory -Force cmdb\trial\files
```

Git Bash:

```bash
mkdir -p cmdb/trial/files
```

#### Component Types

Write the page of the types the outline sorts into, `cmdb\trial\types.md`. Codex reads it beside the documentation, to learn what each type is and what goes in each attribute.

PowerShell:

```powershell
cm cmdb model describe --types "System" "Software" "Resource Role" "Version" "Actual Resource" "Actual Resource Role" "Information" "Library Item" --out cmdb\trial\types.md
```

Git Bash:

```bash
cm cmdb model describe --types "System" "Software" "Resource Role" "Version" "Actual Resource" "Actual Resource Role" "Information" "Library Item" --out cmdb/trial/types.md
```

The command shows `Wrote`, the page, and `8 types`.

The outline puts each thing into one of these types:

| Thing in the documentation | Record it becomes |
| --- | --- |
| A system made of products, or a product | A System |
| A component of a product, or a program | A Software |
| The place of a system, a component, or a program in the larger one | A Resource Role, whose `whole` is the larger one and whose `filledBy` is this one |
| A version of a product or a tool | A Version, whose `of` names the System or the Software |
| A tool the developers use | A Software whose `softwareKind` is Tool |
| A server, or a database where it runs | An Actual Resource |
| A database on its server | An Actual Resource Role, whose `whole` is the server and whose `part` is the database |
| A controlled document | An Information |
| Data the team delivers | A Library Item |

#### Kit's Model In The Workspace

Where the command wrote the page, open `cmdb\trial\types.md` and check that each type's table lists the attributes the prompts name.

| Type | Attributes the prompts name |
| --- | --- |
| System | `productType`, `developedBy` |
| Software | `softwareKind`, `breakdownLevel`, `packaging`, `vendor`, `componentIdentifier`, `repository`, `buildOutputName`, `developedBy` |
| Resource Role | `whole`, `roleName`, `filledBy`, `roleKind` |
| Version | `of`, `versionNumber` |
| Actual Resource | `resourceType`, `version`, `environment`, `enclave` |
| Information | `documentType`, `product`, `version`, `documentNumber`, `revision` |
| Library Item | `libraryItemType`, `productVersion` |

Where every table lists them, the folder's model is up to date: go on to Codex In The Workspace.

Where any is missing, the folder's model is the copy `cm cmdb start` made from a kit version that lacked them. You can still write the outline, since the prompt explains each column. The draft records need the attributes, so bring them into the model now, in one of two ways.

Where the folder's model is still as `cm cmdb start` made it, copy the kit's two schema files over the folder's. The model changed if you did Schema Changes in Schema Fit, or edited either file by hand. First keep the folder's files in `cmdb\model-before`, then copy the kit's in. `<model-folder>` is the folder the `cmdb` section's `model` line names, `cmdb\model` unless you changed it. The kit's model is in `<kit-folder>\schema\uaf` where you have a clone of the kit's repository. Where you installed the kit from a wheel folder, it is in `<kit-env>\share\cmdb-kit\schema\uaf`, so write that folder in place of `<kit-folder>\schema\uaf` in the commands.

PowerShell:

```powershell
New-Item -ItemType Directory -Force cmdb\model-before
Copy-Item <model-folder>\schema-structure.json, <model-folder>\schema-attributes.json cmdb\model-before\
Copy-Item <kit-folder>\schema\uaf\schema-structure.json, <kit-folder>\schema\uaf\schema-attributes.json <model-folder>\
```

Git Bash:

```bash
mkdir -p cmdb/model-before
cp <model-folder>/schema-structure.json <model-folder>/schema-attributes.json cmdb/model-before/
cp <kit-folder>/schema/uaf/schema-structure.json <kit-folder>/schema/uaf/schema-attributes.json <model-folder>/
```

The copy also brings the kit's current descriptions, with the made-up example names the prompts use.

Where you changed the folder's model, keep your changes and copy only the missing attributes. Open `schema-attributes.json` in the kit's model folder, from the paragraph above, and `<model-folder>\schema-attributes.json` in the workspace side by side. For each attribute in the table above that the workspace's file lacks, copy its entry, from its name to its closing brace, into the same type's entry in the workspace's file.

Either way, check the schema files and the records next.

PowerShell:

```powershell
cm cmdb model check
cm cmdb records check
```

Git Bash:

```bash
cm cmdb model check
cm cmdb records check
```

The model check's first line starts `UAF names read from`. Its last line is `no fault`, or it names each fault with its type and attribute. See Schema Changes under Schema Fit. Fix each, and run it again. The records check shows the count of records and `no finding`. A Resource Role is required to name its `whole`, its `roleName`, and its `filledBy`, so where your data folder has one that leaves them blank, the check names it, such as `Resource Role Example Planner, Data Management: no-value: roleName`. Fill in the value in `<model-folder>\data\resource-role.json`, and run it again.

Where the CM database already has its tables, build them again for the columns you added. See CM Tables on CM Tables, in the Configuration part of cm-kit's manual.

Then write `cmdb\trial\types.md` again with the command under Component Types, and check the attributes once more.

#### Codex In The Workspace

Open Codex with the workspace as the folder it works in, so it reads `cmdb\AGENTS.md`.

#### Outline Prompt

Paste this into Codex as it stands:

```text
You are writing one file, cmdb\trial\outline.md. You are not writing records, scripts, or programs.
Follow these rules the whole time.

Where you are
- You are in the workspace. Every path below is from this folder.
- cmdb\AGENTS.md has a section called Folders and a section called Words. Read
  them first. Folders says what each folder holds and which one you may write in. Words says
  what an organization, a location, a site, and a system each are.
- The files to read are in cmdb\trial\files. Before anything else, list that folder. Where it is
  missing or empty, stop and tell the CM Lead.
- You write in cmdb\trial and nowhere else.

Rules
- Read every file in cmdb\trial\files from start to end before you write anything.
- Read cmdb\trial\types.md. It has a section for each type, with a table of what goes in each
  attribute. Its last section, Types These Name, lists the types those types link to,
  such as the lists some attributes take their values from.
- Write only cmdb\trial\outline.md. Do not write or change any other file.
- Do not write a script or a program, and do not offer to write one. Read the files yourself.
- Do not run a `cm cmdb` command.
- Write only what a file states. Do not guess, and do not fill a gap from what is usual.
- For a value no file states, write: not stated
- Copy each name exactly as the file spells it.
- Keep any question mark a file puts on a value, so the CM Lead sees the file was unsure.
- Give every row its source: the file name, then the line or page, such as: wiki.md, line 412
- One row is one thing. Do not put two things in one row.

How to tell what a thing is
Ask these questions about each thing the files name, in this order. Stop at the first yes,
and put the thing in that part. A database is the one exception: ask both database questions,
and where both answers are yes, write the database in both parts.

Is it work done on the software, such as a change request, a defect report, an anomaly
report, a review, a test plan, a sprint, or a meeting?
  Yes: leave it out of every part.
Is it a document a person reads, such as a design document, a manual, a guide, a plan, or a
specification, known by a title or a document number?
  Yes: Part 8, Documents.
Is it a machine: a host or a server, known by a name that a path, a share, or a connection
reaches?
  Yes: Part 6, Servers.
Is it a database known by where it runs, such as a database name with a server name, or a
database the files back up, copy, or connect to?
  Yes: Part 7, Databases. Then ask the next question as well.
Is it a database a product delivers: the design of the database, its tables, or its scripts,
as part of the product?
  Yes: Part 3, Components, with softwareKind Database.
Is it data the team delivers that is not code and not a document, such as a data file, a
map set, or a loaded table?
  Yes: Part 9, Data.
Is it software the team uses but does not deliver: software another company makes, such
as a code editor, a database client, or a viewer, or software the team builds only for
its own developers, such as a test driver or a build helper?
  Yes: Part 5, Tools.
Is it a system that products are part of: the files say it is made of products or of
computer software configuration items, or that it runs several of them?
  Yes: Part 1, Systems.
Is it a product: the files call it a computer software configuration item, or it has its own
versions, its own installer, or its own documents, and is delivered on its own? A
co-contractor's product is a product too.
  Yes: Part 2, Products.
Is it a part of a product: the files call it a computer software component, a module, a
subsystem, a web service, a guard, an extension, or a container image of the product?
  Yes: Part 3, Components.
Is it one program: it has an executable file name, a project name, a solution, or a startup
project, or it is a utility or a service that runs?
  Yes: Part 4, Programs.
None of these:
  Part 10, with Kind: not sorted.

Things that go in another row, never in a row of their own
- A company, a customer, or a government office. Where a company builds a thing, write the
  company in that thing's developedBy, or in the vendor of a tool. Write nothing else about it.
- A person.
- A version number. Write it in the description of the product or program it belongs to.
- A screen, a window, a menu, a form, or a tab. It is part of a program.
- A folder, a share, a drive, or a path. Use it as a clue, or as a program's repository.
- A file format, such as a map or image format. Where the files say the team delivers
  files of that format, the delivered files are a row in Part 9.

Clues that place a thing
- A path or a project name with a component's short name in it puts a program in that
  component, such as \dm\ or .DM. in a component called DM.
- Words such as part of, inside, under, or belongs to name the larger thing. Write the larger
  thing in the row's whole.
- A database in both Part 3 and Part 7 also gets a row in Part 10, with Kind: same database,
  naming both rows.
- One short name used for two different things, or one thing with two names, goes in Part 10.
  Do not choose between them. Write each reading.

The ten parts
Write cmdb\trial\outline.md with these ten parts, in this order. Put each part under a heading line
that starts with ## and gives the part as written below, such as: ## Part 1: Systems
Make each part a table with exactly the columns given, in the order given.
Most columns are attributes from cmdb\trial\types.md. whole, in Parts 1 to 4, is the whole of the
Resource Role that puts the row's thing in the larger one. server, in Part 7, becomes the
Actual Resource Role that puts the database on its server. Source, delivered in Part 4, and
level in Parts 6 and 7 are for the CM Lead to read, and are not attributes.

Part 1: Systems
Each system the files name that is made of products, such as a planning
center. The records drafted from these rows are Systems with productType System of Systems.
| Name | whole | developedBy | description | Source |
whole is the Name of another system in this part that this system is part of, or not stated.
A system in another one is placed by a Resource Role with roleKind SubSystemPart.
developedBy is the company that builds it, or not stated.

Part 2: Products
Each product: each computer software configuration item the files name. The records drafted
from these rows are Systems.
| Name | whole | productType | developedBy | description | Source |
whole is the Name of the system in Part 1 the product is part of, or not stated. A product in
a system is placed by a Resource Role with roleKind SubSystemPart.
productType is the kind of product the files give, such as planning, or not stated.
developedBy is the company that builds it, or not stated.

Part 3: Components
Each component of a product: each computer software component, and each component inside
one. The records drafted from these rows are Software, each placed in its whole by a
Resource Role with roleKind Component.
| Name | whole | breakdownLevel | softwareKind | packaging | componentIdentifier | developedBy | description | Source |
whole is the Name of the product in Part 2 the component is part of. For a component inside
another component, whole is the Name of that component in this part.
breakdownLevel is CSC, a computer software component, or Software Unit, a unit inside a CSC.
softwareKind, where the files say, is one of: Database, Web Service, Guard, Extension. A Guard
is a cross domain transfer component. An Extension is an add-in that runs inside another
application. packaging, where the files say, is Container Image, a built image delivered as a
runtime unit. A product itself is never a row here: it is in Part 2.
componentIdentifier is the dotted identifier the files give, such as ABC.DM for a
component DM of a product ABC, or not stated.

Part 4: Programs
Each program the files list: each executable, utility, service, or startup project. The
records drafted from these rows are Software, each placed in its whole by a Resource Role
with roleKind Component.
| Name | whole | componentIdentifier | buildOutputName | repository | delivered | Source |
whole is the Name of the component in Part 3 the program belongs to. Use the program's source
path or project name to find it, such as a path with \dm\ in it for a component called DM.
Where the files put the program in a product and in no component, whole is the Name of the
product in Part 2.
componentIdentifier is the project name. buildOutputName is the executable file name.
repository is the source path.
delivered is one of: deliverable, internal tool, co-contractor deliverable, not stated.

Part 5: Tools
Each piece of software the team uses and does not deliver, such as a test driver, a code
editor, or a database client. The records drafted from these rows are Software with
softwareKind Tool, and a Version of each tool where the files give its version.
| Name | vendor | versionNumber | description | Source |
vendor is the company that makes it, as its Actual Organization names it. For a tool the
team builds for its own developers, write the company that builds it for the team.
versionNumber is the version the files give, or not stated.
description says what kind of tool it is, such as source control, test, or database client.

Part 6: Servers
Each server or host the files name. The records drafted from these rows are Actual
Resources.
| Name | environment | enclave | level | description | Source |
environment is one of: Development, Integration, Test, Operational, not stated.
enclave is the network the files say the server is on, as they name it, or not stated.
level is one of: Unclassified, CUI, Confidential, Secret, TS, TS/SCI, SAP, Classified,
not stated. Where the files give the level in another word, such as Controlled
unclassified, write the value from this list, then the files' word in brackets, such as:
CUI (Controlled unclassified)

Part 7: Databases
Each database the files name by where it runs. The records drafted from these rows are
Actual Resources.
| Name | server | resourceType | version | environment | enclave | level | description | Source |
Name is the database's name as the files give it.
server is the Name of the server in Part 6 it runs on, or not stated.
resourceType is the database software, such as SQL Server, or not stated.
version is the database software's name with its version, such as SQL Server 2019, or not
stated.
environment, enclave, and level take the same values as in Part 6.

Part 8: Documents
Each controlled document the files name. The records drafted from these rows are
Information records.
| Name | documentType | documentNumber | revision | version | product | Source |
Name is the document's identifier as the files give it, such as its document number or its file
name, or its title where the files give neither.
documentType is one of: SDP, SRS, SDD, IDD, DBDD, STP, STD, STR, SVD, SUM, CMP, SSS, RWP,
PDWP, TCRWP, SPS, SCG, not stated.
documentNumber and revision, such as Rev B, are as the files give them, or not stated.
version is the product's Name from Part 2 with the version the document applies to, such as
Example Planner 8.0.0, or not stated.
product is the Name of the product in Part 2 the document describes, or not stated.

Part 9: Data
Each data file or data product the files say is delivered. The records drafted from these
rows are Library Items.
| Name | libraryItemType | productVersion | description | Source |
libraryItemType is one of: Product Media, Product Suite, Source Package, Test Package,
not stated.
productVersion is the product's Name from Part 2 with the version it is delivered in, or not
stated.

Part 10: Questions For The CM Lead
Each thing you could not place, and each conflict.
| Kind | What | Readings | Source |
Kind is one of: not sorted, two names for one thing, one name for two things, same
database, files disagree.
What says the thing in a sentence.
Readings gives each reading, each with its own source.

Check your work
When you have written all ten parts, check each of these, and correct what you find:
- Every part has its heading, and every table has every column, in the order given.
- Every row has a Source.
- Every whole in Part 1 is a Name in Part 1 or reads not stated.
- Every whole in Part 2 is a Name in Part 1 or reads not stated.
- Every whole in Part 3 is a Name in Part 2 or in Part 3.
- Every whole in Part 4 is a Name in Part 3 or in Part 2.
- Every product in Part 8 is a Name in Part 2 or reads not stated.
- Every server in Part 7 is a Name in Part 6 or reads not stated.
- Every softwareKind, breakdownLevel, packaging, environment, level, documentType, and libraryItemType is a value its
  part lists.
- No row is a change request, a defect report, an anomaly report, a review, a test plan, a
  sprint, or a meeting.
- No row is a company, a person, or a version number.

Then write this line, with the count of rows in each part, and stop:
Done: cmdb\trial\outline.md, with the count of rows in each part.
```

Codex writes `cmdb\trial\outline.md` and stops, and `cmdb\trial\data` stays as it was.

#### Outline Review

Open `cmdb\trial\outline.md` and read each row against the file and line its Source gives. Check these points.

- Each system in Part 1 is made of products, and each product in Part 2 is a configuration item of its own, not a system above it or a component below it.
- Each component in Part 3 has as its whole the product or the component the documentation puts it in.
- Each program in Part 4 has as its whole the component its source path or project name puts it in.
- Each database in Part 7 runs on the server the documentation names.
- Each row of Part 10 has your answer.

Correct a wrong row in the file itself. Write your answer beside each row of Part 10: the name the records use, or the part the thing belongs in. Codex reads the file as you leave it.

#### Install Questions Prompt

The outline lists the programs. Where each one installs comes from the installers' documentation and the version description documents, and this second prompt has Codex look there. Paste this into Codex as it stands:

```text
You are writing one file, cmdb\trial\install-places.md. You are not writing records, scripts, or
programs. Follow these rules the whole time.

Where you are
- You are in the workspace. Every path below is from this folder.
- cmdb\AGENTS.md has a section called Folders and a section called Words. Read
  them first. Folders says what each folder holds and which one you may write in. Words says
  what an organization, a location, a site, and a system each are.
- The files to read are in cmdb\trial\files. Before anything else, list that folder. Where it is
  missing or empty, stop and tell the CM Lead.
- You write in cmdb\trial and nowhere else.

Rules
- Read cmdb\trial\outline.md as it stands. The CM Lead has corrected it, so its names are the
  ones to use.
- Read every file in cmdb\trial\files from start to end before you write anything.
- Write only cmdb\trial\install-places.md. Do not write or change any other file.
- Do not write a script or a program, and do not offer to write one.
- Do not run a `cm cmdb` command.
- Write only what a file states. Do not guess.
- For a question no file answers, write: not stated. Then name the kind of document a person
  could ask for, such as an install guide or a version description document.
- Give every answer its source: the file name, then the line or page.

The three parts
Write cmdb\trial\install-places.md with these three parts, in this order. Put each part under a
heading line that starts with ## and gives the part as written below, such as:
## Part 1: Kinds Of Machine

Part 1: Kinds Of Machine
One row for each kind of machine a site has, such as a planner workstation, a management
server, a database server, or a web server.
| Kind | Other names in the files | At every site | Shares a machine with | Source |
Other names in the files lists each other name a file uses for the same kind of machine.
At every site is one of: yes, no, not stated.
Shares a machine with names each other Kind that a file says can run on the same machine,
or reads not stated.

Part 2: Where Each Program Goes
One row for each program in Part 4 of cmdb\trial\outline.md, in the same order.
| Program | Kind of machine | Installer or feature | Runs as a service | Installed by | Source |
Kind of machine is a Kind from Part 1. Where a program goes on two kinds, write both.
Installer or feature is the installer, or the feature of an installer, that puts the program
on the machine.
Runs as a service is one of: yes, no, not stated.
Installed by is who or what installs the program, as the files give it, such as an
administrator, the person using the machine, or the installer of another program, or reads
not stated.

Part 3: How Sure
Answer each of these three questions in a row of its own.
| Question | Answer | Source |
Does a version description document list the installed files by kind of machine?
For each program the outline marks with a question mark, does a file settle where it goes?
Has the place a program installs changed from one version to the next? Name each program
and the versions.

Check your work
When you have written all three parts, check each of these, and correct what you find:
- Every part has its heading, and every table has every column, in the order given.
- Every program in Part 4 of cmdb\trial\outline.md has a row in Part 2.
- Every Kind of machine in Part 2 is a Kind in Part 1.
- Every answer has a Source, or reads not stated with the document to ask for.

Then write this line, with the count of rows in each part, and stop:
Done: cmdb\trial\install-places.md, with the count of rows in each part.
```

Codex writes `cmdb\trial\install-places.md` and stops. Read each answer against the file and line its Source gives. For each answer that reads not stated, ask for the document it names.

Compare each Kind in Part 1 with the platform roles, in `<model-folder>\data\platform-role.json`. A kind of machine that matches a platform role takes that role's name. Where a kind differs from each platform role, decide whether it is a platform role to add or another name for one on the list.

The install places stay in `cmdb\trial\install-places.md`, beside the outline, until the schema has an attribute for them. The answer to the last question in Part 3 decides which type that attribute goes on. Where each program stayed on the same kind of machine in every version, the attribute goes on Software. Where a program moved from one kind of machine to another between versions, it goes on Version, the build of one version.

#### Result

The trial folder has `outline.md` and `install-places.md` as you corrected them, and each row of Part 10 of the outline has your answer.

Next, have Codex draft the component records from the outline, with `--types` naming the types the outline uses. See Record Drafts, from Type Descriptions. The sort prompt there reads `cmdb\trial\outline.md` and takes its sorting.

### Record Drafts

Have Codex read your files and write a draft of the records into the trial folder. The configuration management lead does this for a site trial or for records to keep. Give Codex one document at a time. The kit writes a short prompt for the document, with its lines outside the mapped tables and the types to draft. Codex writes its answer, and the kit takes the answer in and checks each value against its line. To draft a whole folder at once, such as one site's paperwork, Codex works in two passes instead. First it sorts the files into the types and stops, and you correct the sorting. Then it writes the records. Codex writes only into the trial folder. You write the workbook, take it in, and run each command that reaches the database, so a record reaches the CM database only when you load it.

Where your files have tables, have the kit make their records first. See Tables From Documents on [Records](Records.md). The kit reads each cell of a table as it is written, and Codex can misread one. Codex then drafts only what the tables do not give, such as the facts in a plan's paragraphs, and leaves the kit's records as they are. Every value Codex writes names the line it came from, and `cm cmdb trial check` lists each value that is not on its line, for Codex to correct and for you to read.

This section also needs these.

- Your files for the types to draft, such as one site's paperwork.
- For component records, the outline Codex wrote and you corrected. See Component Outline.
- The records each kind of thing takes. See [Everyday Records](../Introduction/Everyday-Records.md).
- Codex.

#### Rules For Codex

Codex reads `cmdb\AGENTS.md` in the workspace, the rules `cm cmdb start` wrote. They say which folders Codex writes in, the commands it runs, and the commands it leaves to you. Open `cmdb\AGENTS.md` and look for the sections `Folders` and `Words`, the rule `sort before you write`, and the command `cm cmdb trial take`. Where the file has all four, go on to the next step. A file that lacks any of them needs writing again. Rename the file, such as to `AGENTS-old.md`, and write it again:

PowerShell:

```powershell
cm cmdb start
```

Git Bash:

```bash
cm cmdb start
```

The command shows `Wrote` and the file.

#### Trial Files

Copy the source files into `cmdb\trial\files` in the workspace, as they came. The prompts below read them there. Where `cmdb\trial` has the files already, leave them, and run the prompts again over the same folder. To keep the first draft beside the second, rename `cmdb\trial` first, such as to `trial-first`, and for component records keep `cmdb\trial\outline.md` and `cmdb\trial\install-places.md` in the new `cmdb\trial` folder, since the sort prompt reads the outline.

PowerShell:

```powershell
New-Item -ItemType Directory -Force cmdb\trial\files
```

Git Bash:

```bash
mkdir -p cmdb/trial/files
```

#### Text Of The Files

Write each file's text, with its line numbers, into `cmdb\trial\text`. Codex reads the text, and names each value's lines by these numbers. Where you walked Tables From Documents on [Records](Records.md) over the same files, the text is there already.

PowerShell:

```powershell
cm cmdb trial text
```

Git Bash:

```bash
cm cmdb trial text
```

The command shows a line for each file it does not read, and why, then `Wrote` and the count of files. A picture is not read, and Codex reads it in `cmdb\trial\files` where it shows records.

#### Codex In The Workspace

Open Codex with the workspace as the folder it works in, so it reads `cmdb\AGENTS.md`.

#### Prompt For One Document

Have the kit write the prompt for one document. Name the document as it is under `cmdb\trial\files`, and the types to draft from it. Name a few types, the ones the document gives, since Codex does better with fewer.

PowerShell:

```powershell
cm cmdb trial prompt <file> --types <type> <type>
```

Git Bash:

```bash
cm cmdb trial prompt <file> --types <type> <type>
```

The command shows `Wrote` and the prompt file under `cmdb\trial\prompts`. Then it gives the count of the document's lines and of types, and the line to paste into Codex.

A long document gets a prompt for each part, since Codex reads a long prompt less carefully toward its end. A part has at most the number of lines `--lines` gives, 250 by default, with the mapped tables left out. The kit cuts the document at its headings, and each part takes whole sections up to that number. A longer section is cut at that number. Each part's prompt is named with `.part1.md`, `.part2.md`, and on, and names the headings the part comes under. The command shows a paste line for each part. To make the parts smaller or larger, give `--lines <count>`, such as `--lines 150`, from 50 up. The prompt has the document's lines with their numbers. A table whose records the kit made from the map is one line saying so, so Codex reads only the rest. It also has the types' attributes, and the Names already in `cmdb\trial\data` and the workspace's records of those types and of the types they name, so Codex links to them by the same Name.

Each prompt also shows worked examples where it can: records you took in already, each with the lines it came from and the answer that gives it. Codex follows an example better than a rule. The kit takes at most one record of each type and three in all. It prefers a record from the same document, then the same folder, then any document, and among those the record with the most values. A record is an example only where its Source names one file and every value but its description is on its lines. To leave the examples out, give `--no-examples`.

#### Prompt Run

Paste the line the command showed into Codex, such as the line below. For a document in parts, paste each part's line in turn, after Codex stops on the one before.

```text
Read cmdb\trial\prompts\plans\support-plan.md.md and do what it says.
```

Codex writes its answer into `cmdb\trial\answers`, named for the document with `.json` after it, and stops. The answer gives each record's values and the lines they came from.

#### Second Reading

Have Codex read the same document again, in another session, one that has not seen its first answer. Codex makes different mistakes each time it reads, so a value both readings give alike is likely right, and a value they give differently needs your eye. Do this for a document whose records matter, such as a plan that names the program's systems.

PowerShell:

```powershell
cm cmdb trial prompt <file> --types <type> <type> --second
```

Git Bash:

```bash
cm cmdb trial prompt <file> --types <type> <type> --second
```

The command writes the prompt again, named with `.second.md`, and shows its paste line. Start another Codex session in the workspace and paste the line. Codex writes its second answer named with `.second.json`.

#### Answer Taken In

Have the kit take Codex's answer into `cmdb\trial\data`.

PowerShell:

```powershell
cm cmdb trial take <file>
```

Git Bash:

```bash
cm cmdb trial take <file>
```

For a document in parts, the command takes every part's answer as one answer, and a Name in two parts is one record. It refuses until every part has its answer, and names the part that lacks one. Where there is a second answer, the command compares the two first. It takes a value both answers give alike, in any capitals or any form of the same day. It leaves out a value the two give differently, and shows both readings. A value or a record only one answer gives is taken where it is on its lines, and showed either way. Its line `Two readings:` gives the count of values agreed, taken from one reading, and left out.

The command shows a line for each type with the records it added and the blanks it filled. It writes each record's Source from the lines Codex gave, and grades each record D, a draft still to be confirmed by a person, keeping a higher grade a record has already. Raise the grade in the workbook once you check the row against its source. Then it shows a line for each value that differs from the one `cmdb\trial\data` has, each part of the answer it refused, such as an attribute the type lacks or a line the document does not have, and each value that is not on its lines. The last line is the count of records taken and of values not on their lines. The command exits 0 when it took the whole answer, every value is on its lines, and the readings kept every value, and 1 otherwise.

Where Codex asked questions in its answer, about values the document should give and does not, the command keeps them in `cmdb\trial\questions.json` and shows `Kept` and their count. A workbook written from the trial asks them on its Questions sheet, for the team that keeps the record.

Read each value it lists against its line in `cmdb\trial\text`, and correct it in the workbook when you check the rows. The workbook shows each row's lines in its `Lines` column, and names those values in its `Check` column. Then write the prompt for the next document. Each answer adds to `cmdb\trial\data`, so the next prompt lists the Names the documents before it gave.

#### Type Descriptions

The steps from here draft a whole folder at once, in two passes, with `cmdb\trial\mapping.md` between them. Use them for a site trial, or where the records of one thing are spread over many documents. Write the page of the types to draft, `cmdb\trial\types.md`, which Codex reads beside the files. For a site trial, these are the site types.

PowerShell:

```powershell
cm cmdb model describe --types "Actual Location" "Fielded Capability" "Capability Configuration" "Actual Resource Role" "Version" "Library Item" --out cmdb\trial\types.md
```

Git Bash:

```bash
cm cmdb model describe --types "Actual Location" "Fielded Capability" "Capability Configuration" "Actual Resource Role" "Version" "Library Item" --out cmdb/trial/types.md
```

For other types, name them in place of the site types, such as `--types "Actual Organization" "Actual Person" "Actual Post" "Fills Post"` for the people and organizations. For component records, name the types the outline uses. See Component Types under Component Outline. The command shows `Wrote`, the page, and its count of types, such as `Wrote cmdb\trial\types.md: 6 types`.

#### Sort Prompt

Open Codex in the workspace if it is not open. See Codex In The Workspace.

Paste this into Codex as it stands:

```text
You are writing one file, cmdb\trial\mapping.md. You are not writing records yet, and you are
not writing scripts or programs. Follow these rules the whole time.

Where you are
- You are in the workspace. Every path below is from this folder.
- cmdb\AGENTS.md has a section called Folders and a section called Words. Read
  them first. Folders says what each folder holds and which one you may write in. Words says
  what an organization, a location, a site, and a system each are.
- The files to read are in cmdb\trial\files. Before anything else, list that folder. Where it is
  missing or empty, stop and tell the CM Lead.
- Each file's text, with its line numbers, is in cmdb\trial\text, named for the file with .txt
  after it. Read the text, not the file. A picture has no text: read it in cmdb\trial\files.
- cmdb\trial\data can have records the CM Lead made from the tables. A thing whose Name a file in
  cmdb\trial\data has gets no row in Things.
- You write in cmdb\trial and nowhere else.

Rules
- Read the text of every file from start to end before you write anything.
- Read cmdb\trial\types.md. It has a section for each type you may sort into, with a table of what
  goes in each attribute. Its last section, Types These Name, lists the types those types link
  to. A type under Types These Name gets no record in this draft.
- For component records, cmdb\trial\outline.md is there too. Read it. The CM Lead has corrected
  it. Take each thing it names with the part it is in, and sort only what it leaves out.
  A row of Part 1 or Part 2 is a System. A row of Part 3 or Part 4 is a Software, and the
  product or component it is in is a Resource Role, with the product or component in whole
  and the row in filledBy. A row of Part 5 is a Software, and an Actual Resource for the copy
  the team runs. A row of Part 6 or Part 7 is an Actual Resource, of Part 8 an Information,
  and of Part 9 a Library Item. The CM Lead's answers in Part 10 settle the rows they name.
- A link that can name two types, such as whole, takes the type first where a System and a
  Software share the Name, such as: System: Product X
- Write only cmdb\trial\mapping.md. Do not write or change any other file.
- Do not write a script or a program, and do not offer to write one. Read the files yourself.
- Do not run a `cm cmdb` command.
- Sort by what the thing is, as each type's description says, not by a column's heading.
- One record is one thing of its type.
- Copy each name exactly as the file spells it.
- Give every row its source: the file name, then the number cmdb\trial\text gives the line, such
  as: site-systems.csv, line 4

How to tell what a site thing is
For the site types, ask these questions about each thing the files name, in this order. Stop
at the first yes.
Is it an organization: a customer, a service, a command that owns or pays for a system, a
company, or a government office, such as Customer A, Test Center B, or Support Activity C?
  Yes: No record. It is never a site, a system, a network, or part of any record's Name.
Is it a list or a delivery: a quarterly or monthly software list, a patch, or a package,
such as Q125?
  Yes: No record. Its name goes in deliveredIn of each install it lists.
Is it a place where the product is installed: a command, an activity, a center, or a ship,
such as North Site or South Site?
  Yes: an Actual Location. Its Name is the place's name alone.
Is it one system at one site: a site's name with a system after it, such as North Site T4, or
a row of a site sheet that gives a system with its network or its level?
  Yes: a Fielded Capability. Its Name is the site and the system. Its location is the Actual
  Location's Name, never the customer. Its resourceType is the product, such as Product X.
  Its enclave is the network's name, such as Development Network.
Is it a release of the product: the product's name with a version number, such as
Product X 8.0.0?
  Yes: a Version, with the product in of and the number alone, 8.0.0, in versionNumber.
Is it one build of one component: a component's name with a build number, such as Route
Planner b412?
  Yes: a Version, with the component in of and the build alone, b412, in buildNumber. Where
  the same component and build appear again, use the same record again.
Is it one build installed on one system on one date: a row of a software list that names a
system, a component, a build, and a date?
  Yes: an Actual Resource Role, and a Version for the build where there is none. Its whole is
  the Fielded Capability, its version the build, and its startDate the date.
Is it what one kind of system at a site was given to run: a site, a platform role, and a
version together, such as the planner workstation at North Site on Product X 8.0.0, from a
deployment plan or a column of a configuration matrix?
  Yes: a Capability Configuration, with the site in location, the kind of system in
  platformRole, and the product's Version in version.
Is it the media or the package a site was given to install from?
  Yes: a Library Item.
None of these:
  Not sorted.

Rules for the site files
- A workbook with a sheet for each country or customer group: the sheet's name is a
  grouping, not a site. Take each row's site from that row's own site column, never from
  the sheet's name, and never from a row on another sheet.
- One site or system name on several sheets or files is one record only where the files
  agree on its site, its network, and its level. Where they differ, write both readings
  under Not sorted, with the file and line of each. Do not reuse one record without saying so.
- A series of files, such as one for each month, shows the same sites again and again. A
  site or a system in several of them is one record. An install is the same install where
  its site, its build, and its date are the same, so a row repeated in a later file is not a
  second install.
- A row that names several systems gives one Actual Resource Role for each system.
- A date the files give as a range, as TBD, or not at all: leave startDate out, and write
  the row under Not sorted.

One row, sorted
A software list row reads:
  North Site T4 | Data Viewer | b412 | 2025-09-26 | Q125 | Customer A
It gives an Actual Location North Site, a Fielded Capability North Site T4 with location
North Site, a Version Data Viewer b412 with of Data Viewer and buildNumber b412, and an
Actual Resource Role North Site T4, Data Viewer b412 with whole North Site T4, version
Data Viewer b412, startDate 2025-09-26, and deliveredIn Q125. Q125 is No record: its
name is in deliveredIn. Customer A is No record: it is the customer, never the site.

Descriptions
A description says what its own record is. A fact about another thing, such as a change
request or a hardware package, belongs in findings, never in a description. In this file,
write it under Not sorted, with its source, and say which thing it is about.

The three parts
Write cmdb\trial\mapping.md with these three parts, in this order. Put each part under a heading
line that starts with ## and gives the part as written below, such as: ## Things
Make each part a table with exactly the columns given, in the order given.

Things
Each thing the files name, one row each.
| Thing | Type | Why | Source |
Type is a type with a section of its own on cmdb\trial\types.md, or: No record
Why quotes the words of cmdb\trial\types.md that say the thing is of that type. For No record,
Why says what the thing is, such as the customer, and where its name goes, such as in
deliveredIn, or in findings.

Columns
Each column of each file, and each kind of line in a file with no columns, one row each.
| File | Column | Type | Attribute | What goes in it |
What goes in it quotes the attribute's line on cmdb\trial\types.md. For a column with no place,
write: no place, in Type, Attribute, and What goes in it.

Not sorted
Each thing or column you could not sort, and each conflict between files.
| What | Readings | Source |
What says the thing in a sentence. Readings gives each reading, each with its own source.

Check your work
When you have written all three parts, check each of these, and correct what you find:
- Every part has its heading, and every table has every column, in the order given.
- Every row has a Source, or in Columns, a File.
- Every Type in Things and Columns has a section of its own on cmdb\trial\types.md, or reads
  No record or no place.
- No customer, service, or government office is an Actual Location, a Fielded Capability, or
  part of a Name.
- No software list or delivery is a Version.

Then write this line, with the count of rows in each part, and stop:
Done: cmdb\trial\mapping.md, with the count of rows in each part.
```

Codex writes `cmdb\trial\mapping.md` and stops, and `cmdb\trial\data` stays as it was.

#### Mapping Corrections

Open `cmdb\trial\mapping.md` and read each row against the line its Source gives, in the file's text in `cmdb\trial\text`. Check each of these.

- Each Actual Location is a place, not the customer.
- Each enclave is a network's name, not an owner.
- Each build is a component's build, not a software list.
- Each thing marked No record is an organization, a list, or a delivery, and says where its name goes.
- Each column the mapping leaves unplaced is one your files keep, and is a finding for the schema.

Correct a wrong row in the file itself. Write your answer beside each row under Not sorted. Codex reads the file as you leave it.

#### Drafting Prompt

Paste this into Codex as it stands:

```text
You are writing the draft records into cmdb\trial\data, their sources into
cmdb\trial\data\provenance, and cmdb\trial\findings.md. Follow these rules the whole time.

Where you are
- You are in the workspace. Every path below is from this folder.
- You write in cmdb\trial and nowhere else.

Rules
- Read cmdb\trial\mapping.md as it stands. The CM Lead has corrected it, and the CM Lead's answers
  under Not sorted settle the rows they name.
- Read cmdb\trial\types.md, and the text in cmdb\trial\text of the files cmdb\trial\mapping.md names.
- Write records only of the types with a section of their own on cmdb\trial\types.md. Write none
  of a type under Types These Name, and none for a thing cmdb\trial\mapping.md marks No record.
- Put each value only where cmdb\trial\mapping.md sorts it.
- Leave out any value the files do not state. Do not invent one.
- Do not write a script or a program, and do not offer to write one.
- Run no `cm cmdb` command but cm cmdb trial check, and change nothing under model.

The records
Write one JSON file per type into cmdb\trial\data, named for the type in lower case with hyphens,
such as fielded-capability.json. Each file is a list of records like this one:

  {"Name": "North Site T4", "location": "North Site", "resourceType": "Product X",
   "enclave": "Development Network", "description": "Planning workstation at North Site."}

- A link to one record is that record's Name.
- A link to several records is a list of Names, such as ["b412", "b413"].
- An attribute that takes a list's value takes one of the values in that list's file in
  cmdb\model\data. Where the files use another word for it, such as Fielded for Installed, write
  the list's value, and note the files' word in findings.
- A link to a record that neither cmdb\trial\data nor cmdb\model\data has stays out of the record.
  List it in findings.
- A type's file can be in cmdb\trial\data already. Add your records to it, and leave the records
  it has as they are. Draft no record whose Name it has. Do the same with its provenance file.

The sources
For each type, write a file of the same name in cmdb\trial\data\provenance. It is an object from
each record's Name to the file and the numbers cmdb\trial\text gives the lines its values came
from. Name every line a value is on:

  {"North Site T4": "site-systems.csv, line 4", "Route Planner": "plan.docx, lines 40, 52"}

The findings
Write cmdb\trial\findings.md with two lists, each under its own heading line.
## Facts With No Place
Each fact in the files that no type or attribute has a place for, each with its file and
line. Put here each thing cmdb\trial\mapping.md marks No record, such as a customer, each column
it marks no place, such as an owner, and each fact under Not sorted about another thing,
such as a change request or a hardware package.
## Not Decided
Each thing you could not decide, each with its file and line.

Check your work
- For each type, read three records against the rows they came from and against
  cmdb\trial\mapping.md. Correct each value that is not where the mapping sorts it.
- Every record in cmdb\trial\data has an entry in its provenance file.
- Run cm cmdb trial check. It lists each value that is not on the lines its record's source
  names. For each value of a record you wrote, read the line again, and correct the value,
  add the line the value is on to the source, or take the value out. Leave each line about
  a record you did not write. Run it again until it lists none of your values, and write
  what you could not settle under Not Decided.

Then write this line, with the count of records of each type, and stop:
Done: cmdb\trial\data, with the count of records of each type.
```

Codex writes the records, their sources, and the findings, and stops.

#### Value Check Against The Source

Check the draft yourself, the way Codex checked it.

PowerShell:

```powershell
cm cmdb trial check
```

Git Bash:

```bash
cm cmdb trial check
```

The command shows a line for each value whose words are not on its record's lines, then each record whose Source is blank, as `<type> <name>: no Source`. Then it shows each file a Source names that `cmdb\trial\text` lacks. The last line has the count of values checked and of those not on their lines. A record whose Source cites more lines than the limit of 20 is listed too, and counted at the end of the last line: read it against its lines and narrow its Source. It exits 0 when every value is on its lines and 1 when it lists a value, a record, or a file. Read each value it lists against its line in `cmdb\trial\text`, and correct it in the workbook when you check the rows.

#### Result

For one document at a time, `cmdb\trial\answers` has an answer for each document, and `cmdb\trial\data` the records the kit took from them. For a whole folder, the trial folder has `mapping.md` as you corrected it, `data` with one file per type and its `provenance` folder, and `findings.md`. `cm cmdb trial check` ends with `Checked <count> values: 0 not on their lines, 0 records with no Source`, or lists only values you mean to correct or confirm in the workbook.

Before you write the workbook, list the likely duplicates. See Likely Duplicates under Tables From Documents on [Records](Records.md).

Next, for a site trial, go on with Trial Check in Schema Fit. For records to keep, write the workbook from the draft with `--from cmdb\trial\data`. See First Workbook on [Workbooks](Workbooks.md), from Workbook. Each row comes with the Source Codex wrote in `cmdb\trial\data\provenance`, and the take-in keeps it. As you check the rows, write each word you decided in `cmdb\trial\findings.md` into the record's description. For example, where the files call the customer `Govt` and Codex used the list's word Customer, write `Govt` in the description.

## Batches

Bring the records in, one batch at a time, in the order of Batch Plan under Plan. The configuration management lead does this for each batch. For a batch, you write the batch's files, then run Batch, then Sample Check. Then you start the next batch.

### Batch Files

A batch's files say which types each team fills in. Write one text file for each team with types in the batch. The file has the team's types in that batch, one type's name on each line, and a blank line nowhere in it. Copy them from the team's list under Batch Plan. Keep a batch's files together, in a folder for the batch under `cmdb\batches` in the workspace. `<batch-folder>` is that folder, such as `cmdb\batches\directory`, and `<types-file>` is one team's file in it, such as `cmdb\batches\directory\project-management.txt`. The commands under Batch read the types from these files, so the commands you type name the file in place of the types.

Make the batch's folder.

PowerShell:

```powershell
New-Item -ItemType Directory -Force <batch-folder>
```

Git Bash:

```bash
mkdir -p <batch-folder>
```

Then write each team's file in Notepad or another text editor, and save it in the folder. For the Directory batch, `cmdb\batches\directory\project-management.txt` has these lines.

```text
Post
Responsibility
Competence
Actual Organization
Actual Person
Actual Post
Fills Post
Actual Responsibility
Requires Competence
Clearance
Facility Access
CDRL
CDRL Variant
Contract
Delivery Order
CLIN
Data Item Description
Contract Modification
CDRL Submission
Charge Code
```

For the Lists batch, each team's file has the team's lists, under Lists in its section under Team Records.

### Batch

Hand each team of the batch its workbook, take the workbooks back, check the records, and load them into the CM database before its cutover. Before the cutover every row comes from the data files, so the database can be built again at any time.

#### Definitions Session

Meet each team of the batch before it collects. See Definitions Session under Plan.

#### Team Workbooks

Write each team's workbook, with the types in its file. The workbook has the records the system reads and the drafts already in it. `<workbook-file>` is the workbook to write, such as `directory-project-management.xlsx`.

PowerShell:

```powershell
cm cmdb workbooks write --types (Get-Content <types-file>) --out <workbook-file>
```

Git Bash:

```bash
mapfile -t types < <(tr -d '\r' < <types-file>)
cm cmdb workbooks write --types "${types[@]}" --out <workbook-file>
```

In Git Bash, the first line reads the file's types into `types`, and drops the line ends Notepad writes. The command shows `Wrote`, the path of the workbook, and its count of sheets and records, such as `Wrote directory-project-management.xlsx: 18 sheets of types, 795 records`. Where it shows `No type <name>; the closest are <names>`, a line of the file is misspelled. Correct the line as the closest name shows it, and run the command again.

Send the workbook to the team's lead, with the confirm-by day and the team's section under Team Records.

#### Returned Workbooks

Read each returned workbook as a dry run first, then take it in.

PowerShell:

```powershell
cm cmdb workbooks read <workbook-file> --dry-run
cm cmdb workbooks read <workbook-file>
```

Git Bash:

```bash
cm cmdb workbooks read <workbook-file> --dry-run
cm cmdb workbooks read <workbook-file>
```

The dry run shows each sheet's rows whose `Source` cell is blank, and what the read would add and change. It also shows each mark, which is a value the team changed or cleared, or a note. Send a row with a blank `Source` back to the team for its source. Decide each mark. See Marks under Team Workbook on [Workbooks](Workbooks.md).

#### Records Check

PowerShell:

```powershell
cm cmdb records check
```

Git Bash:

```bash
cm cmdb records check
```

The last line ends `no finding`. Where it lists findings, fix each in the data files, or send it back to its team. A `no-such-record` finding names a record the batch's records name that the data files lack. A record of a batch that comes after takes a blank cell here, with its Name in `Note to CM`. See Batch Order under Plan.

#### Batch Load

Load the batch into the CM database. See Load on [Records](Records.md).

#### Sample

Check a random sample of the batch's records against their sources. See Sample Check. Skip it for the Lists batch.

#### Next Batch

Start the next batch with its files. Once each batch is in and passed its sample check, the database can become the master record. See Cutover on [Round Trip](Round-Trip.md).

### Sample Check

Check a random sample of a batch's records against their sources, and record whether the batch passes. The configuration management lead does this for each batch but the Lists batch, after the batch's workbooks are taken in and its records check ends with `no finding`. The kit works out the number of records to check, draws them at random, and writes them as a workbook. You check each value against its source and mark the wrong ones, and the kit records the result as an Assessment.

This section also needs these.

- The batch's records taken in, with `cm cmdb records check` ending `no finding`.
- The batch's files. See Batch Files.
- The sources the records name in their Source column, to check the values against.

#### Sample

Draw the sample from the types of every file in the batch's folder. `<batch-name>` is the batch's name, such as `Directory`. The Assessment that records the result is named for it.

PowerShell:

```powershell
cm cmdb batch sample --types (Get-Content <batch-folder>\*.txt) --name <batch-name> --out <workbook-file>
```

Git Bash:

```bash
mapfile -t types < <(cat <batch-folder>/*.txt | tr -d '\r')
cm cmdb batch sample --types "${types[@]}" --name <batch-name> --out <workbook-file>
```

The command shows the batch's count of records, the number to check, and the seed it drew with, then `Wrote` and the file. For example, `The batch Directory has 838 records; check 44, drawn with seed 396799`. The number is the fewest records that finds a wrong one with 90 percent confidence, where 5 percent of the batch is wrong. It is the table under Sample Size in Plan, worked out for the batch's size.

To find a smaller share of wrong records, or to be surer, add `--limit <count>` and `--confidence <count>`. Each takes a percent, such as `--limit 2 --confidence 95`.

The draw is random. To draw the same records again, such as to show how the sample was drawn, add `--seed <count>` with the seed it showed. To sample a working set in place of the data files, add `--from <working-set-folder>`. A batch that is one team's types alone can be drawn with `--team "<team>"` in place of `--types` and `--name`, and the batch takes the team's name.

#### Value Check

Open the workbook. Its `Sample` sheet has a row for each value of each record drawn. A row names the record and the attribute, then gives the value and its Source. Where the records came from a trial with its text, the `Lines` column gives the source lines too. Its `Batch` sheet records how the sample was drawn.

Its `Drawn` sheet lists each row the kit drew. Leave that sheet as it is. Keep the `Sample` sheet's rows as the kit drew them, since `cm cmdb batch check` refuses a sample whose rows differ from the `Drawn` sheet's.

Check each value against its source. Write `x` in `Wrong` for each wrong value, and the right value in `Right value` where you know it. Save the workbook.

#### Result Record

Have the kit read the checked sample.

PowerShell:

```powershell
cm cmdb batch check <workbook-file>
```

Git Bash:

```bash
cm cmdb batch check <workbook-file>
```

The command shows each wrong value after `Wrong:`, then whether the batch passes, with the counts of records and values checked and of values wrong. It writes an Assessment of the type Sampling Gate into the data files. The Assessment has the counts, the seed, and each wrong value with its right value. The first time, the command adds Sampling Gate to the Assessment Type list. To write into a working set, add `--into <working-set-folder>`.

The command exits 0 when each value of the sample is right and the batch passes, and 1 when it does not. Where it does not pass, send the batch back to its teams with the wrong values named. Draw another sample after they return it.

#### Measures

Show each keeping team's measures, to keep beside the batch plan.

PowerShell:

```powershell
cm cmdb records measures
cm cmdb records measures --from <working-set-folder>
```

Git Bash:

```bash
cm cmdb records measures
cm cmdb records measures --from <working-set-folder>
```

The command shows a line for each keeping team. The line gives the team's records, and how many of them are attested within their cycle. Then it gives the team's values, and the percent of the values with a source of their own or their record's. Then it gives the team's records by grade, and its open questions, the ones a workbook's Questions sheet would ask. See Attestation on [Workbooks](Workbooks.md) for the cycle. The counts after each batch show how far the collection has come.

#### Result

`cm cmdb batch check` shows that the batch passes, and the data files have an Assessment of the type Sampling Gate for the batch, dated today. `cm cmdb records check` ends `no finding`.

## Team Records

### Configuration Management

Configuration Management keeps the records of what the program builds, releases, and installs, and most of the lists the other types choose from. The configuration management lead leads it. This section is for the team's lead and its members. It gives the team's part in each batch of the collection, and the place in the manual for each job.

#### Workflow

The team takes part in each batch that has its types. Batch Plan under Plan lists the team's types in each batch.

- The team agrees with the configuration management lead what each of its types means, in a short session before it collects.
- The lead receives the team's workbook, with what the systems and the drafts found already in it.
- The team types the right value over each wrong one, for the configuration management lead to decide, fills each blank cell whose value it knows, adds each missing record as a row, and names its source in the `Source` column.
- The team writes in `Note to CM` why a value looks wrong, or why a cell stays blank.
- The lead returns the workbook by the batch's confirm-by day.
- The team answers the configuration management lead about each value the sample check found wrong.

After the database becomes the master record, the team asks for each change through its workbook.

#### Workbook Request

Ask the configuration management lead for the team's workbook and the batch's confirm-by day. Read the rules for the workbook, which are on [File Layouts](../Reference/File-Layouts.md), in Workbook Files under Filling In. Then read the first line of each type below on [Record Types](../Reference/Record-Types.md).

#### Types

- Service Policy.
- Resource Service.
- Service Contract.
- Actual Service.
- Provided Service Level.
- Technology.
- Resource Role.
- Resource Exchange.
- Version.
- Resource Constraint.
- Actual Resource.
- Actual Resource Relationship.
- Security Enclave.
- Actual Enclave.
- Security Control Family.
- Security Control.
- Security Control Assessment.
- Credential.
- Project.
- Actual Project.
- Actual Project Milestone.
- Standard.
- Protocol.
- Resource Interface.
- Alias.
- Whole Life Configuration.
- Information.
- Baseline.
- Board Decision.
- Acceptance.
- Control Change.
- Accepted Commit.
- Problem Declaration.
- Excerpt Mark.
- Management Baseline.
- Software Library.
- Library Transaction.
- Import Run.
- Distribution Request.
- Distribution.
- Distribution Verification.
- Distribution Incident.
- Library Item.
- Document Review Report.
- Baseline Manifest Row.
- Baseline Check.
- Release.
- Release State History.
- State Change.
- Document Review Comment.
- Library Receipt.
- Library Receipt Document.
- Configuration Audit.
- Audit Action Item.
- Planned Set.
- Report Cadence.
- Standard Report.
- Report Dependency.
- Partner Configuration.
- Component Parent Change.
- DevOps Project.
- Pipeline.
- Record Edit.
- Assessment.

#### Lists

The team also keeps these lists, which other types choose a value from.

- Role Kind.
- Criticality.
- Software Kind.
- Breakdown Level.
- Software Packaging.
- Relationship Kind.
- Measurement Kind.
- Project Kind.
- Rule Kind.
- Responsible Role Kind.
- Pricing Type.
- Periodicity.
- Competence Kind.
- Competence Status.
- Actual Post Status.
- Employee Type.
- Employment Status.
- Support Type.
- Clearance Level.
- Clearance Status.
- Investigation Type.
- Credential Type.
- Credential Status.
- Account Type.
- Account Status.
- Facility Access Type.
- Facility Access Status.
- Document Type.
- Product Status.
- Version Status.
- Deployment Status.
- Environment Type.
- Document Status.
- Priority.
- Baseline Type.
- Baseline Status.
- Component Origin.
- Board Decision Outcome.
- Change Class.
- Acceptance Class.
- Control Kind.
- Audited Kind.
- Effectivity.
- Release Decision Kind.
- Problem Source.
- Transfer State.
- Decision Origin.
- Baseline Milestone.
- Management Baseline Type.
- Library Tier.
- Library Transaction Type.
- Serialization Type.
- Interchangeability.
- Assessment Type.
- Assessment Status.
- Seal Condition.
- Media Type.
- Media Disposition.
- Record Origin.
- Distribution Stage.
- Incident Kind.
- Library Item Type.
- Distribution Status.
- Review Status.
- Release Designation.
- Authorization Path.
- Baseline Finding Type.
- Comment Disposition.
- Deliverable Direction.
- Contract Status.
- Charge Code Status.
- CLIN Contract Type.
- Contract Form.
- Appropriation.
- Submission Outcome.
- Receipt Outcome.
- Audit Kind.
- Action Item Status.
- Planned Set Basis.
- Phase.
- Country Tag.
- FMS Build Option.
- Record Edit Action.
- Alias Kind.
- Platform Role.

#### Sources

The values are usually in these, in order of trust. Take a value from the first that has it.

- The code repositories and their file to component map, which cm-kit reads, for the components.
- The release tags and each release's version description document, for the versions and the releases.
- Each release's software bill of materials, for the commercial and open source software inside it.
- The definitive media library's folders, for the library's items and their checksums.
- The document register and the document repository, for each document revision.
- Each audit's report and its action items.
- The organization's catalog of IT services, for the services the program uses.

#### Jobs

| Job | Place |
| --- | --- |
| Agree what each type means | Definitions Session under Plan |
| Find the batch each type comes in | Batch Plan under Plan |
| Fill in the workbook | Workbook Files on [File Layouts](../Reference/File-Layouts.md), under Filling In |
| Find what a type means | [Record Types](../Reference/Record-Types.md) |
| Find where a value usually is | Sources By Area under Sources |
| Choose how to find a value | Discovery Methods under Sources |
| See how the configuration management lead takes the workbook back | Batch under Batches |
| Ask for a change after the database is the master record | Team Workbook on [Workbooks](Workbooks.md) |

### Project Management

Project Management keeps the records of the contracts and their deliverables, of the organizations and the people in them, and of the process change requests. This section is for the team's lead and its members. It gives the team's part in each batch of the collection, and the place in the manual for each job.

#### Workflow

The team takes part in each batch that has its types. Batch Plan under Plan lists the team's types in each batch.

- The team agrees with the configuration management lead what each of its types means, in a short session before it collects.
- The lead receives the team's workbook, with what the systems and the drafts found already in it.
- The team types the right value over each wrong one, for the configuration management lead to decide, fills each blank cell whose value it knows, adds each missing record as a row, and names its source in the `Source` column.
- The team writes in `Note to CM` why a value looks wrong, or why a cell stays blank.
- The lead returns the workbook by the batch's confirm-by day.
- The team answers the configuration management lead about each value the sample check found wrong.

After the database becomes the master record, the team asks for each change through its workbook.

#### Workbook Request

Ask the configuration management lead for the team's workbook and the batch's confirm-by day. Read the rules for the workbook, which are on [File Layouts](../Reference/File-Layouts.md), in Workbook Files under Filling In. Then read the first line of each type below on [Record Types](../Reference/Record-Types.md).

#### Types

- Required Service Level.
- Post.
- Responsibility.
- Competence.
- Actual Organization.
- Actual Person.
- Actual Post.
- Fills Post.
- Actual Responsibility.
- Requires Competence.
- Clearance.
- Facility Access.
- Project Activity.
- Change Commitment Record.
- Refresh Run.
- CDRL.
- CDRL Variant.
- Contract.
- Delivery Order.
- CLIN.
- Data Item Description.
- Contract Modification.
- CDRL Submission.
- Charge Code.
- Process Change Request.
- Process Change Response.
- Process Change Signature.

#### Lists

The team also keeps these lists, which other types choose a value from.

- Organization Type.
- Rank.
- Service Branch.
- Pay Grade.
- CDRL Frequency.
- Process Board.
- Process Change Form.
- Process Change Disposition.

#### Sources

The values are usually in these, in order of trust. Take a value from the first that has it.

- The contract and each modification, with its schedule of supplies or services for the line items.
- The contract data requirements list, DD Form 1423, for each deliverable with its data item description, frequency, and first submission.
- Each delivery order and its modifications.
- The finance office's timekeeping system, for the charge codes.
- The directory of each network, the staffing plan, and the organization chart, for the people, the teams, and the posts.
- The process change request log and each board's decision log.

#### Jobs

| Job | Place |
| --- | --- |
| Agree what each type means | Definitions Session under Plan |
| Find the batch each type comes in | Batch Plan under Plan |
| Fill in the workbook | Workbook Files on [File Layouts](../Reference/File-Layouts.md), under Filling In |
| Find what a type means | [Record Types](../Reference/Record-Types.md) |
| Find where a value usually is | Sources By Area under Sources |
| Choose how to find a value | Discovery Methods under Sources |
| See how the configuration management lead takes the workbook back | Batch under Batches |
| Ask for a change after the database is the master record | Team Workbook on [Workbooks](Workbooks.md) |

### Systems Engineering

Systems Engineering keeps the records of what the program's products are for and what they must do, down to each requirement and the paragraph it traces to. This section is for the team's lead and its members. It gives the team's part in each batch of the collection, and the place in the manual for each job.

#### Workflow

The team takes part in each batch that has its types. Batch Plan under Plan lists the team's types in each batch.

- The team agrees with the configuration management lead what each of its types means, in a short session before it collects.
- The lead receives the team's workbook, with what the systems and the drafts found already in it.
- The team types the right value over each wrong one, for the configuration management lead to decide, fills each blank cell whose value it knows, adds each missing record as a row, and names its source in the `Source` column.
- The team writes in `Note to CM` why a value looks wrong, or why a cell stays blank.
- The lead returns the workbook by the batch's confirm-by day.
- The team answers the configuration management lead about each value the sample check found wrong.

After the database becomes the master record, the team asks for each change through its workbook.

#### Workbook Request

Ask the configuration management lead for the team's workbook and the batch's confirm-by day. Read the rules for the workbook, which are on [File Layouts](../Reference/File-Layouts.md), in Workbook Files under Filling In. Then read the first line of each type below on [Record Types](../Reference/Record-Types.md).

#### Types

- Capability.
- Service.
- System.
- Measure.
- Function.
- Operational Activity.
- Requirement.
- Requirement Version.
- Specification Paragraph.
- EXPC Change Request.
- EXPC Affected Organization.
- Requirement Parent.
- Requirement Supplemental Reference.
- Unmapped Requirement Field.

#### Lists

The team also keeps these lists, which other types choose a value from.

- Service Family.
- Requirement Type.
- Requirement Status.
- Verification Method.
- Software Level.
- Development Assurance Level.
- Level Of Rigor.
- Requirement Parent Kind.
- Capability Status.

#### Sources

The values are usually in these, in order of trust. Take a value from the first that has it.

- The specifications and their paragraphs, for the requirements and their parents.
- The solution model, for what the products are made of and how their parts connect.
- ATC's requirement files in the repositories.
- The customer's change request exports.
- The systems engineering plan, for the measures and the levels of rigor.

#### Jobs

| Job | Place |
| --- | --- |
| Agree what each type means | Definitions Session under Plan |
| Find the batch each type comes in | Batch Plan under Plan |
| Fill in the workbook | Workbook Files on [File Layouts](../Reference/File-Layouts.md), under Filling In |
| Find what a type means | [Record Types](../Reference/Record-Types.md) |
| Find where a value usually is | Sources By Area under Sources |
| Choose how to find a value | Discovery Methods under Sources |
| See how the configuration management lead takes the workbook back | Batch under Batches |
| Ask for a change after the database is the master record | Team Workbook on [Workbooks](Workbooks.md) |

### Field Service

Field Service keeps the records of where the products are used: the sites, and the systems fielded at each. The Field Service Lead leads it, and the field service representatives know the sites. This section is for the team's lead and its members. It gives the team's part in each batch of the collection, and the place in the manual for each job.

#### Workflow

The team takes part in each batch that has its types. Batch Plan under Plan lists the team's types in each batch.

- The team agrees with the configuration management lead what each of its types means, in a short session before it collects.
- The lead receives the team's workbook, with what the systems and the drafts found already in it.
- The team types the right value over each wrong one, for the configuration management lead to decide, fills each blank cell whose value it knows, adds each missing record as a row, and names its source in the `Source` column.
- The team writes in `Note to CM` why a value looks wrong, or why a cell stays blank.
- The lead returns the workbook by the batch's confirm-by day.
- The team answers the configuration management lead about each value the sample check found wrong.

After the database becomes the master record, the team asks for each change through its workbook.

#### Workbook Request

Ask the configuration management lead for the team's workbook and the batch's confirm-by day. Read the rules for the workbook, which are on [File Layouts](../Reference/File-Layouts.md), in Workbook Files under Filling In. Then read the first line of each type below on [Record Types](../Reference/Record-Types.md).

#### Types

- Actual Resource Role.
- Actual Location.
- Actual Measurement.
- Fielded Capability.
- Capability Configuration.

#### Lists

The team also keeps these lists, which other types choose a value from.

- Readiness Kind.

#### Sources

The values are usually in these, in order of trust. Take a value from the first that has it.

- The sheet of what each site system should run, which the configuration management lead keeps.
- The monthly install tables the field service representatives send.
- Each site's support book and logbook, which stay at the site, read by a field service representative there.
- Each site's authorization package, for the enclave its systems run in.

#### Jobs

| Job | Place |
| --- | --- |
| Agree what each type means | Definitions Session under Plan |
| Find the batch each type comes in | Batch Plan under Plan |
| Fill in the workbook | Workbook Files on [File Layouts](../Reference/File-Layouts.md), under Filling In |
| Find what a type means | [Record Types](../Reference/Record-Types.md) |
| Find where a value usually is | Sources By Area under Sources |
| Choose how to find a value | Discovery Methods under Sources |
| See how the configuration management lead takes the workbook back | Batch under Batches |
| Ask for a change after the database is the master record | Team Workbook on [Workbooks](Workbooks.md) |

### Security

Security keeps the records of what protects the program's systems and data, and of each transfer between networks. This section is for the team's lead and its members. It gives the team's part in each batch of the collection, and the place in the manual for each job.

#### Workflow

The team takes part in each batch that has its types. Batch Plan under Plan lists the team's types in each batch.

- The team agrees with the configuration management lead what each of its types means, in a short session before it collects.
- The lead receives the team's workbook, with what the systems and the drafts found already in it.
- The team types the right value over each wrong one, for the configuration management lead to decide, fills each blank cell whose value it knows, adds each missing record as a row, and names its source in the `Source` column.
- The team writes in `Note to CM` why a value looks wrong, or why a cell stays blank.
- The lead returns the workbook by the batch's confirm-by day.
- The team answers the configuration management lead about each value the sample check found wrong.

After the database becomes the master record, the team asks for each change through its workbook.

#### Workbook Request

Ask the configuration management lead for the team's workbook and the batch's confirm-by day. Read the rules for the workbook, which are on [File Layouts](../Reference/File-Layouts.md), in Workbook Files under Filling In. Then read the first line of each type below on [Record Types](../Reference/Record-Types.md).

#### Types

- Security Constraint.
- Authorization.
- Actual Risk.
- Transfer.
- Transfer Item.
- Transfer Verification.
- Transfer Media.
- Distribution Protection.

#### Lists

The team also keeps these lists, which other types choose a value from.

- Security Level.
- Authorization Type.
- Authorization Status.
- Transfer Direction.
- Transfer Mechanism.
- Transfer Outcome.
- Release Marking.

#### Sources

The values are usually in these, in order of trust. Take a value from the first that has it.

- The authorization packages, with their controls and assessments.
- The risk register.
- The record of each transfer between networks, which cm-kit keeps.
- The classification guide, for the markings and where each kind of record is placed.

#### Jobs

| Job | Place |
| --- | --- |
| Agree what each type means | Definitions Session under Plan |
| Find the batch each type comes in | Batch Plan under Plan |
| Fill in the workbook | Workbook Files on [File Layouts](../Reference/File-Layouts.md), under Filling In |
| Find what a type means | [Record Types](../Reference/Record-Types.md) |
| Find where a value usually is | Sources By Area under Sources |
| Choose how to find a value | Discovery Methods under Sources |
| See how the configuration management lead takes the workbook back | Batch under Batches |
| Ask for a change after the database is the master record | Team Workbook on [Workbooks](Workbooks.md) |

### Infrastructure

Infrastructure keeps the records of the hardware and the networks the program runs on. This section is for the team's lead and its members. It gives the team's part in each batch of the collection, and the place in the manual for each job.

#### Workflow

The team takes part in each batch that has its types. Batch Plan under Plan lists the team's types in each batch.

- The team agrees with the configuration management lead what each of its types means, in a short session before it collects.
- The lead receives the team's workbook, with what the systems and the drafts found already in it.
- The team types the right value over each wrong one, for the configuration management lead to decide, fills each blank cell whose value it knows, adds each missing record as a row, and names its source in the `Source` column.
- The team writes in `Note to CM` why a value looks wrong, or why a cell stays blank.
- The lead returns the workbook by the batch's confirm-by day.
- The team answers the configuration management lead about each value the sample check found wrong.

After the database becomes the master record, the team asks for each change through its workbook.

#### Workbook Request

Ask the configuration management lead for the team's workbook and the batch's confirm-by day. Read the rules for the workbook, which are on [File Layouts](../Reference/File-Layouts.md), in Workbook Files under Filling In. Then read the first line of each type below on [Record Types](../Reference/Record-Types.md).

#### Types

- Hardware Model.
- Account Access.

#### Lists

The team also keeps these lists, which other types choose a value from.

- Location Kind.
- Contract Kind.
- Network Type.

#### Sources

The values are usually in these, in order of trust. Take a value from the first that has it.

- The hardware inventory, with its asset tags.
- The network diagrams.
- The account requests and their approvals.

#### Jobs

| Job | Place |
| --- | --- |
| Agree what each type means | Definitions Session under Plan |
| Find the batch each type comes in | Batch Plan under Plan |
| Fill in the workbook | Workbook Files on [File Layouts](../Reference/File-Layouts.md), under Filling In |
| Find what a type means | [Record Types](../Reference/Record-Types.md) |
| Find where a value usually is | Sources By Area under Sources |
| Choose how to find a value | Discovery Methods under Sources |
| See how the configuration management lead takes the workbook back | Batch under Batches |
| Ask for a change after the database is the master record | Team Workbook on [Workbooks](Workbooks.md) |

### DevSecOps

DevSecOps keeps the records of where the code is kept and how it is built. This section is for the team's lead and its members. It gives the team's part in each batch of the collection, and the place in the manual for each job.

#### Workflow

The team takes part in each batch that has its types. Batch Plan under Plan lists the team's types in each batch.

- The team agrees with the configuration management lead what each of its types means, in a short session before it collects.
- The lead receives the team's workbook, with what the systems and the drafts found already in it.
- The team types the right value over each wrong one, for the configuration management lead to decide, fills each blank cell whose value it knows, adds each missing record as a row, and names its source in the `Source` column.
- The team writes in `Note to CM` why a value looks wrong, or why a cell stays blank.
- The lead returns the workbook by the batch's confirm-by day.
- The team answers the configuration management lead about each value the sample check found wrong.

After the database becomes the master record, the team asks for each change through its workbook.

#### Workbook Request

Ask the configuration management lead for the team's workbook and the batch's confirm-by day. Read the rules for the workbook, which are on [File Layouts](../Reference/File-Layouts.md), in Workbook Files under Filling In. Then read the first line of each type below on [Record Types](../Reference/Record-Types.md).

#### Types

- Dependency Mirror.
- Dependency Mirror Package.
- Repository.
- Repository Split.
- Split Destination.
- Controlled Branch.
- Change Arrival.
- Override.

#### Lists

The team also keeps these lists, which other types choose a value from.

- Install Tool.
- Arrival Outcome.

#### Sources

The values are usually in these, in order of trust. Take a value from the first that has it.

- Azure DevOps, for the repositories and their branches, which cm-kit reads.
- The package mirror, for the mirrored packages and their versions.
- The pipeline settings, for the install tools.

#### Jobs

| Job | Place |
| --- | --- |
| Agree what each type means | Definitions Session under Plan |
| Find the batch each type comes in | Batch Plan under Plan |
| Fill in the workbook | Workbook Files on [File Layouts](../Reference/File-Layouts.md), under Filling In |
| Find what a type means | [Record Types](../Reference/Record-Types.md) |
| Find where a value usually is | Sources By Area under Sources |
| Choose how to find a value | Discovery Methods under Sources |
| See how the configuration management lead takes the workbook back | Batch under Batches |
| Ask for a change after the database is the master record | Team Workbook on [Workbooks](Workbooks.md) |

### Software Development

Software Development keeps the records of the software, how it is reviewed, and how its problems are sorted. This section is for the team's lead and its members. It gives the team's part in each batch of the collection, and the place in the manual for each job.

#### Workflow

The team takes part in each batch that has its types. Batch Plan under Plan lists the team's types in each batch.

- The team agrees with the configuration management lead what each of its types means, in a short session before it collects.
- The lead receives the team's workbook, with what the systems and the drafts found already in it.
- The team types the right value over each wrong one, for the configuration management lead to decide, fills each blank cell whose value it knows, adds each missing record as a row, and names its source in the `Source` column.
- The team writes in `Note to CM` why a value looks wrong, or why a cell stays blank.
- The lead returns the workbook by the batch's confirm-by day.
- The team answers the configuration management lead about each value the sample check found wrong.

After the database becomes the master record, the team asks for each change through its workbook.

#### Workbook Request

Ask the configuration management lead for the team's workbook and the batch's confirm-by day. Read the rules for the workbook, which are on [File Layouts](../Reference/File-Layouts.md), in Workbook Files under Filling In. Then read the first line of each type below on [Record Types](../Reference/Record-Types.md).

#### Types

- Software.

#### Lists

The team also keeps these lists, which other types choose a value from.

- Peer Review Type.
- Defect Category.
- Defect Type.

#### Sources

The values are usually in these, in order of trust. Take a value from the first that has it.

- The software development plan, for the lifecycle phases.
- The peer review procedure, for the review types and roles.
- The problem reporting procedure, for the defect categories, types, and causes.

#### Jobs

| Job | Place |
| --- | --- |
| Agree what each type means | Definitions Session under Plan |
| Find the batch each type comes in | Batch Plan under Plan |
| Fill in the workbook | Workbook Files on [File Layouts](../Reference/File-Layouts.md), under Filling In |
| Find what a type means | [Record Types](../Reference/Record-Types.md) |
| Find where a value usually is | Sources By Area under Sources |
| Choose how to find a value | Discovery Methods under Sources |
| See how the configuration management lead takes the workbook back | Batch under Batches |
| Ask for a change after the database is the master record | Team Workbook on [Workbooks](Workbooks.md) |

### Test And Evaluation

Test And Evaluation keeps the records of how the products are verified. This section is for the team's lead and its members. It gives the team's part in each batch of the collection, and the place in the manual for each job.

#### Workflow

The team takes part in each batch that has its types. Batch Plan under Plan lists the team's types in each batch.

- The team agrees with the configuration management lead what each of its types means, in a short session before it collects.
- The lead receives the team's workbook, with what the systems and the drafts found already in it.
- The team types the right value over each wrong one, for the configuration management lead to decide, fills each blank cell whose value it knows, adds each missing record as a row, and names its source in the `Source` column.
- The team writes in `Note to CM` why a value looks wrong, or why a cell stays blank.
- The lead returns the workbook by the batch's confirm-by day.
- The team answers the configuration management lead about each value the sample check found wrong.

After the database becomes the master record, the team asks for each change through its workbook.

#### Workbook Request

Ask the configuration management lead for the team's workbook and the batch's confirm-by day. Read the rules for the workbook, which are on [File Layouts](../Reference/File-Layouts.md), in Workbook Files under Filling In. Then read the first line of each type below on [Record Types](../Reference/Record-Types.md).

#### Types

- Test.
- Verification Evidence.

#### Lists

The team also keeps these lists, which other types choose a value from.

- Test Status.

#### Sources

The values are usually in these, in order of trust. Take a value from the first that has it.

- The test procedures and the test plans.
- The test reports, and ATC's test results, which cm-kit reads.

#### Jobs

| Job | Place |
| --- | --- |
| Agree what each type means | Definitions Session under Plan |
| Find the batch each type comes in | Batch Plan under Plan |
| Fill in the workbook | Workbook Files on [File Layouts](../Reference/File-Layouts.md), under Filling In |
| Find what a type means | [Record Types](../Reference/Record-Types.md) |
| Find where a value usually is | Sources By Area under Sources |
| Choose how to find a value | Discovery Methods under Sources |
| See how the configuration management lead takes the workbook back | Batch under Batches |
| Ask for a change after the database is the master record | Team Workbook on [Workbooks](Workbooks.md) |

### Product Security

Product Security keeps the records of the products' security scans and their waivers. This section is for the team's lead and its members. It gives the team's part in each batch of the collection, and the place in the manual for each job.

#### Workflow

The team takes part in each batch that has its types. Batch Plan under Plan lists the team's types in each batch.

- The team agrees with the configuration management lead what each of its types means, in a short session before it collects.
- The lead receives the team's workbook, with what the systems and the drafts found already in it.
- The team types the right value over each wrong one, for the configuration management lead to decide, fills each blank cell whose value it knows, adds each missing record as a row, and names its source in the `Source` column.
- The team writes in `Note to CM` why a value looks wrong, or why a cell stays blank.
- The lead returns the workbook by the batch's confirm-by day.
- The team answers the configuration management lead about each value the sample check found wrong.

After the database becomes the master record, the team asks for each change through its workbook.

#### Workbook Request

Ask the configuration management lead for the team's workbook and the batch's confirm-by day. Read the rules for the workbook, which are on [File Layouts](../Reference/File-Layouts.md), in Workbook Files under Filling In. Then read the first line of each type below on [Record Types](../Reference/Record-Types.md).

#### Types

- Security Waiver.

#### Lists

The team also keeps these lists, which other types choose a value from.


#### Sources

The values are usually in these, in order of trust. Take a value from the first that has it.

- Each waiver's approval.
- The scan tools' own categories of findings.

#### Jobs

| Job | Place |
| --- | --- |
| Agree what each type means | Definitions Session under Plan |
| Find the batch each type comes in | Batch Plan under Plan |
| Fill in the workbook | Workbook Files on [File Layouts](../Reference/File-Layouts.md), under Filling In |
| Find what a type means | [Record Types](../Reference/Record-Types.md) |
| Find where a value usually is | Sources By Area under Sources |
| Choose how to find a value | Discovery Methods under Sources |
| See how the configuration management lead takes the workbook back | Batch under Batches |
| Ask for a change after the database is the master record | Team Workbook on [Workbooks](Workbooks.md) |

### Training

Training keeps the records of what each course teaches, and the skill levels. This section is for the team's lead and its members. It gives the team's part in each batch of the collection, and the place in the manual for each job.

#### Workflow

The team takes part in each batch that has its types. Batch Plan under Plan lists the team's types in each batch.

- The team agrees with the configuration management lead what each of its types means, in a short session before it collects.
- The lead receives the team's workbook, with what the systems and the drafts found already in it.
- The team types the right value over each wrong one, for the configuration management lead to decide, fills each blank cell whose value it knows, adds each missing record as a row, and names its source in the `Source` column.
- The team writes in `Note to CM` why a value looks wrong, or why a cell stays blank.
- The lead returns the workbook by the batch's confirm-by day.
- The team answers the configuration management lead about each value the sample check found wrong.

After the database becomes the master record, the team asks for each change through its workbook.

#### Workbook Request

Ask the configuration management lead for the team's workbook and the batch's confirm-by day. Read the rules for the workbook, which are on [File Layouts](../Reference/File-Layouts.md), in Workbook Files under Filling In. Then read the first line of each type below on [Record Types](../Reference/Record-Types.md).

#### Types

- Provides Competence.

#### Lists

The team also keeps these lists, which other types choose a value from.

- Skill Level.

#### Sources

The values are usually in these, in order of trust. Take a value from the first that has it.

- The course catalog.
- The training records.

#### Jobs

| Job | Place |
| --- | --- |
| Agree what each type means | Definitions Session under Plan |
| Find the batch each type comes in | Batch Plan under Plan |
| Fill in the workbook | Workbook Files on [File Layouts](../Reference/File-Layouts.md), under Filling In |
| Find what a type means | [Record Types](../Reference/Record-Types.md) |
| Find where a value usually is | Sources By Area under Sources |
| Choose how to find a value | Discovery Methods under Sources |
| See how the configuration management lead takes the workbook back | Batch under Batches |
| Ask for a change after the database is the master record | Team Workbook on [Workbooks](Workbooks.md) |

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `No type <name>; the closest are <names>` | A type in `--types` is misspelled | Type it as the closest name shows, in quotation marks where it has spaces |
| `<file>: no type has this file`, from `cm cmdb trial gaps` | A trial file's name differs from each type's name in lower case with hyphens | Rename it for its type in lower case with hyphens, or decide whether its records need a type of their own |
| `<type> <attribute>: names <type>, which the structure does not declare` | An attribute you added names a type the schema lacks | Add the type to the structure, or name a type it has |
| `<type> <attribute>: has no description` | An attribute you added lacks its `description` | Write one |
| `<type>: has attributes declared twice` | A type has a second entry in `schema-attributes.json`, often an attribute added as its own entry | Move the attribute into the type's first entry, and delete the second |
| `<type> <attribute>: is of a kind the kit does not know` | An attribute's definition is not one of the forms in Schema Changes, such as `"type": "text"` | Write it in one of those forms |
| Codex offers to write a script | Codex was opened in another folder, or the workspace lacks `cmdb\AGENTS.md` | Open Codex in the workspace, and write the rules. See Rules For Codex under Record Drafts. |
| Codex writes a file outside `cmdb\trial`, or calls a customer a site | `cmdb\AGENTS.md` lacks the `Folders` and `Words` sections, which the kit writes | Write the rules again. See Rules For Codex under Record Drafts. |
| `cmdb\trial\types.md` lacks an attribute the prompts name | The workspace's model was copied from a kit version that lacked the attribute | Bring the attributes into the model. See Kit's Model In The Workspace. |
| Codex writes records before it writes `cmdb\trial\mapping.md` | `cmdb\AGENTS.md` lacks the rule `sort before you write`, which the kit writes | Move the records it wrote out of `cmdb\trial`, write the rules again, and paste the sort prompt again. See Rules For Codex. |
| `No folder cmdb\trial\data; there is no draft to check` | `cm cmdb trial check` ran before Codex wrote the draft | Paste the drafting prompt first. See Drafting Prompt. |
| `No text of <file> in cmdb\trial\text; name a file under cmdb\trial\files as it is there, and run cm cmdb trial text` | The document is named another way, or its text is not written | Name it from `cmdb\trial\files` down, such as `plans\support-plan.md`, or write the text. See Text Of The Files. |
| `No cmdb\trial\answers\<file>.json; give Codex the prompt first` | Codex has not answered, or wrote the answer elsewhere | Give Codex the prompt, and check where it wrote the answer. See Prompt Run. |
| `Refused: <type> <name>: lines <lines> are not lines of the file` | Codex gave a line the document does not have, or left the line out | Read the record's lines in the prompt, and correct the answer, or give Codex the prompt again |
| `Refused: <type> <name>: no attribute <attribute>; the closest are <names>` | Codex named an attribute the type lacks | Correct the attribute's name in the answer, and take it in again |
| `--lines <count>: a part needs at least 50 lines` | `cm cmdb trial prompt` was given `--lines` with a number under 50 | Give 50 or more |
| `<team> keeps no type; run cm cmdb workbooks teams` | The name after `--team` is not a team's name as the model spells it | Run `cm cmdb workbooks teams`, and type the team as it shows it, in quotation marks where it has a space |
| `<file> exists; name a new file` | A workbook of that name is there | Name another file, such as with the batch and the day |
| `The batch <name> has no records in <path>` | The batch's workbooks are still to be taken in | Take the batch's workbooks in first |
| `The batch's name makes its Assessment's Name longer than 255 characters; name the batch with --name` | `cm cmdb batch sample` was given the types of a whole batch, and `--name` was left out | Add `--name <batch-name>`. See Sample under Sample Check |
| `The batch's name makes its Assessment's Name longer than 255 characters; name the batch with a shorter --name` | The name after `--name` is too long | Give a short name, such as `Directory` |
| `--limit and --confidence are percents between 0 and 100` | A percent is out of range | Give each as a number such as `5` or `90` |
| `<file>: no Sample and Batch sheets; not a sample` | The workbook is not one `cm cmdb batch sample` wrote | Name the sample workbook |
| `<file>: the Sample sheet has no row; no value was checked` | The Sample sheet's rows were deleted | Draw the sample again with the seed the Batch sheet gives, and check its rows |
| `<file>: the Sample sheet lacks <count> rows the sample drew: <type> <name> <attribute>` | A row the kit drew was deleted from the Sample sheet. The message names each one by its type, Name, and attribute | Draw the sample again with the seed the Batch sheet gives, and copy your `Wrong` and `Right value` cells into it |
| `<file>: the Sample sheet has <count> rows the sample did not draw: <type> <name> <attribute>` | A row was added to the Sample sheet by hand, or a row's type, Name, or attribute was changed | Delete the added row, or draw the sample again with the seed the Batch sheet gives |
| `<file>: no Drawn sheet; draw the sample again with --seed <count>` | The workbook lacks its Drawn sheet. `cmdb-kit` 0.2.2 or a version before it wrote the workbook, or the sheet was deleted | Draw the sample again with `--seed <count>` into another file, and copy your `Wrong` and `Right value` cells into it |
