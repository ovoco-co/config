# Everyday Records

The kit's model follows the UAF 1.3 domain metamodel, so an everyday job can take more than one record. A person, the position they fill, and their time in it are each a record of its own. An owner is a record of its own, a duty. A CI number is a record of its own too, an Alias. Each everyday job has a section below with the records it makes, and an example of each record, first as its data file has it and then as a row of a team's workbook. The examples use the kit's sample records, and their people are made up.

Every job follows two rules.

- A kind of thing and one real thing are different records. A System such as Example Planner is a kind. A Fielded Capability such as the planning system at a site is one real system. A Post is a kind of job. An Actual Post is one position.
- A fact that changes over time is a record with dates, not an attribute of the thing it is about. A person's time in a position, a duty, and a build installed on a system each have a `startDate`, and an `endDate` once they end.

## Before You Begin

Each reference in a record names another record your data files have. The examples name records of the kit's sample, such as Example Solutions, North Site, and Distribution Service. In your workspace, put the Names of your own records in their place.

Where a record a reference needs is missing, add it first. A Post, the kind of job, needs only its Name, and so does a Responsibility, the kind of duty. Before you add one, search its data file, such as `responsibility.json`, for the Name, and use the record and its spelling where it is there: `cm cmdb records check` reports a second record of one Name as `same-name`. A job can need the records another job adds. A server's software and a site's system each name a Version, so record the version first.

`cm cmdb records check` reports a reference to a record the files lack as `no-such-record`, with the attribute and the Name. Check Rules on [Record Types](../Reference/Record-Types.md) explains each rule, and [Record Types](../Reference/Record-Types.md) lists every type and what one record of it is.

## Records For Each Job

| Job | Records it makes |
| --- | --- |
| Add a team member | Actual Person, Actual Post, Fills Post |
| Add a client contact | Actual Person, Actual Post, Fills Post |
| Record the owner of a service, a system, or a site | Actual Responsibility |
| Record who uses a shared service | Service Contract |
| Record a server and what is installed on it | Actual Resource for each, Actual Resource Role between them |
| Record a product | System |
| Record a version | Version |
| Give an item its CI number | Alias, which the kit issues |
| Record a document's revision | Information |
| Record a product baseline and its approval | Baseline, Board Decision |
| Record a site's system | Fielded Capability, Capability Configuration |
| Rename a record | The record and each reference to it, and an Alias of the kind Former Name |
| Record a contract that follows another | Contract, and each CDRL that continues an earlier one |

## Team Member

The person is an Actual Person. The position is an Actual Post, which names the kind of job, a Post. The person's time in the position is a Fills Post. When the person moves to another position, give the Fills Post an `endDate` and add another Fills Post for the position the person moves to.

The employer is an Actual Organization, and a client's office is one too.

`actual-organization.json`:

```json
[
  {
    "Name": "Example Solutions",
    "description": "The company the team works for"
  },
  {
    "Name": "Example Agency",
    "description": "The government agency the team supports"
  }
]
```

`actual-person.json`:

```json
[
  {
    "Name": "Dana Reyes",
    "firstName": "Dana",
    "lastName": "Reyes",
    "employerEmail": "dana.reyes@example.com",
    "employerPhone": "(555) 555-0117",
    "employer": "Example Solutions",
    "startDate": "2026-01-12"
  }
]
```

`actual-post.json`:

```json
[
  {
    "Name": "System Administrator (Dana Reyes)",
    "post": "System Administrator",
    "organization": "Example Solutions",
    "postStatus": "Filled",
    "startDate": "2026-01-12"
  }
]
```

`fills-post.json`:

```json
[
  {
    "Name": "Dana Reyes in System Administrator (Dana Reyes)",
    "person": "Dana Reyes",
    "actualPost": "System Administrator (Dana Reyes)",
    "employmentStatus": "Working",
    "startDate": "2026-01-12"
  }
]
```

In the Actual Person sheet of the configuration management lead's workbook, the person is this row.

| Name | `firstName` | `lastName` | `employerEmail` | `employer` | `startDate` |
| --- | --- | --- | --- | --- | --- |
| Dana Reyes | Dana | Reyes | dana.reyes@example.com | Example Solutions | 2026-01-12 |

## Client Contact

A client contact is in the directory beside the team, as an Actual Person whose `employer` is the client's organization. A commander or a service member is added the same way, with `rank` where you know it.

`actual-person.json`:

```json
[
  {
    "Name": "Morgan Hale",
    "firstName": "Morgan",
    "lastName": "Hale",
    "workEmail": "morgan.hale@example.mil",
    "employer": "Example Agency",
    "startDate": "2025-06-02"
  }
]
```

`actual-post.json`:

```json
[
  {
    "Name": "Agency software lead (Morgan Hale)",
    "post": "Software Engineer-Systems",
    "organization": "Example Agency",
    "postStatus": "Filled",
    "startDate": "2025-06-02"
  }
]
```

`fills-post.json`:

```json
[
  {
    "Name": "Morgan Hale in Agency software lead (Morgan Hale)",
    "person": "Morgan Hale",
    "actualPost": "Agency software lead (Morgan Hale)",
    "employmentStatus": "Working",
    "startDate": "2025-06-02"
  }
]
```

## Owner

An owner, a point of contact, a team lead, or a board chair is an Actual Responsibility. It names the duty, a Responsibility such as Owner. It names who has the duty, a person, a post, or an organization, and what the duty is for. Mark an owner `ResponsibleOwner`, so the services sheet cm-kit loads names the owner. Exchange Files on [File Layouts](../Reference/File-Layouts.md) gives the sheet.

`actual-responsibility.json`:

```json
[
  {
    "Name": "Owner, Distribution Service, Dana Reyes",
    "responsibility": "Owner",
    "responsibleRoleKind": "ResponsibleOwner",
    "assignedTo": "Dana Reyes",
    "scopeOf": "Distribution Service",
    "startDate": "2026-02-01"
  }
]
```

| Name | `responsibility` | `responsibleRoleKind` | `assignedTo` | `scopeOf` | `startDate` |
| --- | --- | --- | --- | --- | --- |
| Owner, Distribution Service, Dana Reyes | Owner | ResponsibleOwner | Dana Reyes | Distribution Service | 2026-02-01 |

## Shared Service User

The team runs each service for itself and for every contract, client, and command it serves. A Service Contract names the services it covers, who provides them, and in `consumers` each one that uses them: a person, a post, an organization, a contract, or a system.

`service-contract.json`:

```json
[
  {
    "Name": "Distribution Service for the agency",
    "provider": "Example Solutions",
    "covers": ["Distribution Service"],
    "consumers": ["Example Agency", "Morgan Hale", "Agency software lead (Morgan Hale)"],
    "startDate": "2026-02-01"
  }
]
```

## Product

A product the team builds is a System. Its versions, its sites' systems, and its documents name it.

`system.json`:

```json
[
  {
    "Name": "Example Planner",
    "description": "A made-up planning product"
  }
]
```

## Version

A Version names the kind of thing it is a version of in `of`: a System, a Software, or a Hardware Model. A release of the whole product is a Version of its System. A build of one piece of software, such as one installed on a server, is a Version of that Software.

`version.json`:

```json
[
  {
    "Name": "Example Planner 8.1.0",
    "of": "Example Planner",
    "versionNumber": "8.1.0",
    "versionStatus": "In Test"
  },
  {
    "Name": "Workflow Control 6.0.0 build 1305",
    "of": "Workflow Control",
    "versionNumber": "6.0.0",
    "buildNumber": "1305"
  }
]
```

## Installed Software

The server is an Actual Resource whose `resourceType` is its Hardware Model. A piece of software installed on it is an Actual Resource too, whose `resourceType` is the Software and whose `version` is the Version. An Actual Resource Role puts the software on the server, from the day it was installed.

`actual-resource.json`:

```json
[
  {
    "Name": "build-02",
    "resourceType": "Dell PowerEdge R750",
    "hostname": "build-02",
    "readiness": "InService",
    "startDate": "2026-03-01"
  },
  {
    "Name": "build-02 Workflow Control",
    "resourceType": "Workflow Control",
    "version": "Workflow Control 6.0.0 build 1305",
    "startDate": "2026-03-02"
  }
]
```

`actual-resource-role.json`:

```json
[
  {
    "Name": "build-02, build-02 Workflow Control",
    "whole": "build-02",
    "part": "build-02 Workflow Control",
    "roleKind": "HostedSoftware",
    "startDate": "2026-03-02"
  }
]
```

## CI Number

An identifier, such as a CI number, a part number, or a serial number, is an Alias. Its Name is the number itself. Its `aliasKind` says which kind of identifier it is, and `of` names the thing it identifies.

A configuration item is a product, a System record whose `configurationItem` is true. A System of another kind, such as a site type, a machine role, or a build host, leaves it blank and gets no number. A baseline, a change request, and an audit each name the product, so the kit gives the product the number. Its parts are its components: each is a Software record that fills a Component role in the System, and it keeps its Name but gets no CI number. Where the program manages a part as a configuration item of its own, its `breakdownLevel` is `CSCI`, and it gets a number too. The kit gives each configuration item its CI number. When `cm cmdb workbooks read` takes in a configuration item whose CI number is blank, it adds an Alias with the next number, `CI-` and five digits, the day in `issuedDate`, and `reissuable` false, and its report names the number and the item. The next number is one after the highest `CI-` number the records have, a retired number included, so each number is issued once in the data files. The kit numbers each System whose `configurationItem` is true and whose `status` is not `Retired`, and each Software whose `breakdownLevel` is `CSCI` and whose `retiredDate` is blank. Every other Software, such as a component or a tool the team uses, stays unnumbered. An item whose number alone is retired, with its `retiredDate`, and that stays in service gets the next number at the next read. `cm cmdb records check` names a configuration item whose CI number is blank, such as one typed into a data file by hand, and exits 1 until the next workbook is taken in.

A read into a trial folder or a working set issues numbers there, for the trial. The read into the data files issues them again, from the data files' own highest number.

An issued number's Source is blank, since the kit gave it. The kit alone issues a number. Each workbook written afterward with an Alias sheet counts the issued numbers among its rows with a blank Source.

`alias.json`:

```json
[
  {
    "Name": "CI-00011",
    "description": "Issued to PLN.",
    "of": "System: PLN",
    "issuedDate": "2026-08-19",
    "reissuable": false,
    "aliasKind": "CI Number",
    "recordName": "CI-00011"
  }
]
```

## Document Revision

A controlled document is an Information record. Its `revision` is the revision letter, and its `publishDate` the day it was released. `product` names the System it documents, and `version` the Version, where it documents one release. The person who wrote it is an Actual Responsibility for it, whose `responsibility` is Author, spelled as your Responsibility list spells it, such as `Author` or `AUTHOR`.

`information.json`:

```json
[
  {
    "Name": "Example Planner 8.1.0 SVD",
    "documentType": "SVD",
    "documentNumber": "SVD-0810",
    "revision": "A",
    "publishDate": "2026-05-15",
    "product": "Example Planner"
  }
]
```

`actual-responsibility.json`:

```json
[
  {
    "Name": "Author, Example Planner 8.1.0 SVD, Dana Reyes",
    "responsibility": "Author",
    "assignedTo": "Dana Reyes",
    "scopeOf": "Example Planner 8.1.0 SVD"
  }
]
```

## Product Baseline

A product baseline is the approved as-built set of one release. It is a Baseline whose `baselineType` is `Product`. Its `product` names the System, and its `version` the System's Version. `componentInstances` names each build in the set, as a Version. A build can be an image, a piece of software, or firmware, and each is a Version of its Software or Hardware Model. `documents` names each document of the set, such as its install procedure, as an Information record. `requirementVersions` names each requirement version in the set. These lists are the baseline's members, and no other record states them. An operational baseline, the configuration as a site installs and runs it, has the `baselineType` `Operational`.

The board's approval is a Board Decision, which the Baseline names in `boardDecision`. Where the program approves a change by its number, give the number in `changeReference`, such as an ECP number. Give its class in `changeClass`, from the Change Class list. Set the Baseline's `status` to `Approved` once the board approves it, with `approvedBy` and `approvalDate`.

An approved baseline's members do not change, and `cm cmdb sets amend` refuses a working set that changes them. A later change to it is a Baseline of its own, which names the one it replaces in `supersedes`. Set the replaced baseline's `status` to `Superseded`.

Record each Version and each document first. See Version and Document Revision.

`baseline.json`:

```json
[
  {
    "Name": "Example Planner 8.1.0 Product Baseline",
    "description": "The as-built set of the 8.1.0 release",
    "baselineType": "Product",
    "product": "Example Planner",
    "version": "Example Planner 8.1.0",
    "status": "Approved",
    "approvedBy": "Dana Reyes",
    "approvalDate": "2026-06-10",
    "componentInstances": ["Workflow Control 6.0.0 build 1305"],
    "documents": ["Example Planner 8.1.0 SVD"],
    "boardDecision": "System CCB 2026-06-10 Example Planner 8.1.0 Product Baseline"
  }
]
```

`board-decision.json`:

```json
[
  {
    "Name": "System CCB 2026-06-10 Example Planner 8.1.0 Product Baseline",
    "description": "Approval of the as-built set of the 8.1.0 release",
    "board": "System CCB",
    "decisionDate": "2026-06-10",
    "decision": "Approved",
    "changeReference": "ECP-0810",
    "changeClass": "Class II",
    "members": ["Dana Reyes"]
  }
]
```

## Site System

The system at a site is a Fielded Capability, whose `location` is the site, an Actual Location, and whose `resourceType` is the System it is. What it should run is a Capability Configuration at the same location, naming the Version. Where a site runs more than one kind of system, give each configuration its `platformRole`, the kind of platform it is for, from the Platform Role list, and put the role in its Name. Give each system at that site the same `platformRole`, so the expected installs sheet gives each system the configuration for its kind. A configuration's `startDate` is the day the site was given the version, and its `endDate` the last day it was what the site should run. When a new version goes to the site, write its configuration and name it in the old one's `replacedBy`. `deploymentStatus` says where the install stands, such as `Installed`, from the Deployment Status list. A change to what a site runs names its authority: `authorizingDecision` the Board Decision, and `authorizingDocuments` each document that authorizes it, such as the installation notice and the Class II engineering change proposal, as Information records.

The site is an Actual Location, and the platform role a value of the Platform Role list.

`actual-location.json`:

```json
[
  {
    "Name": "North Site",
    "description": "A made-up site"
  }
]
```

`platform-role.json`:

```json
[
  {
    "Name": "Planning Workstation",
    "description": "A workstation that plans"
  }
]
```

`fielded-capability.json`:

```json
[
  {
    "Name": "North Site planning system 2",
    "location": "North Site",
    "resourceType": "Example Planner",
    "platformRole": "Planning Workstation",
    "startDate": "2026-06-01"
  }
]
```

`capability-configuration.json`:

```json
[
  {
    "Name": "North Site, Example Planner 8.1.0",
    "location": "North Site",
    "version": "Example Planner 8.1.0"
  },
  {
    "Name": "North Site, Planning Workstation, Example Planner 8.1.0",
    "location": "North Site",
    "platformRole": "Planning Workstation",
    "version": "Example Planner 8.1.0",
    "deploymentStatus": "Installed"
  }
]
```

## Shared Name

Some names belong to two kinds of record. Harbor Test Center is an organization, the center's command, and a place, the site. Where an attribute can name either kind and records of both kinds share the name, write the kind first, then a colon and a space, then the name. `cm cmdb records check` reports a shared name written alone as `several-records`.

`actual-organization.json`:

```json
[
  {
    "Name": "Harbor Test Center",
    "description": "A made-up test center"
  }
]
```

`actual-location.json`:

```json
[
  {
    "Name": "Harbor Test Center",
    "description": "The test center's site"
  }
]
```

`actual-responsibility.json`:

```json
[
  {
    "Name": "Site Point Of Contact, Harbor Test Center, Morgan Hale",
    "responsibility": "Site Point Of Contact",
    "assignedTo": "Morgan Hale",
    "scopeOf": "Actual Location: Harbor Test Center"
  }
]
```

## Renamed Record

A reference names a record by its Name, so a new Name means changing every reference too. Rename a record where its Name is wrong or the program renamed the thing, such as a product given a new name. Its CI number and its other identifiers stay as they were.

Before the cutover, change the data files in `cmdb\data` in the workspace. After it, export a working set, change its files, and use its folder in place of `cmdb\data` below. See Amendment on [Round Trip](../User-Guide/Round-Trip.md).

1. Find each file that names the record. `<old-name>` is the record's Name as it stands. The search finds a reference written alone and one written after its type, such as `System: <old-name>`.

   PowerShell:

   ```powershell
   Select-String -Path cmdb\data\*.json -SimpleMatch -Pattern '<old-name>"'
   ```

   Git Bash:

   ```bash
   grep -n -F '<old-name>"' cmdb/data/*.json
   ```

2. Change the record's Name, then each reference the search found. Leave a line whose Name only ends in `<old-name>`, since it names another record. A reference in a list, such as a baseline's `components`, is one value of the list.
3. Keep the old Name as an Alias of the kind `Former Name`, so a reader of an older document finds the record. Its Name is the old Name, and `of` names the record by its new Name. An Alias names a System, a Software, a Version, an Actual Resource, an Information, a Baseline, a CDRL, or an Actual Organization. For a record of another type, write the old Name in its `description`.
4. Run `cm cmdb records check`. A reference the search missed is `no-such-record`, with its attribute and the old Name.

An approved baseline's members stay as the board approved them. Where an approved baseline names the record, `cm cmdb sets amend` refuses the change and names the baseline. Record a new baseline that `supersedes` it, with the new Name, for the board to approve.

At the amend, the dry run shows the record under its old Name as `removed`, and under its new Name as added. The database gives the record a new row, and the amend writes each reference to it again.

`alias.json`:

```json
[
  {
    "Name": "Example Planner",
    "description": "The product's Name before its renaming.",
    "of": "System: PLN",
    "aliasKind": "Former Name"
  }
]
```

## Follow-On Contract

When a new contract takes the work over, the old contract stays as it is, with its orders and its deliverables. Give the new Contract its `follows`, the old contract's Name. Give each deliverable of the new contract that continues an old one its `continues`, the old CDRL's Name. A report can then put the old and the new deliverable side by side, where their numbers or their data item descriptions differ.

A deliverable's `asOfDate`, `firstSubmission`, and `subsequentSubmissions` are blocks 11 to 13 of DD Form 1423, in the form's own words.

`contract.json`:

```json
[
  {
    "Name": "N00000-20C0001",
    "contractNumber": "N00000-20C0001"
  },
  {
    "Name": "N00000-26G0001",
    "contractNumber": "N00000-26G0001",
    "follows": "N00000-20C0001"
  }
]
```

`cdrl.json`:

```json
[
  {
    "Name": "N00000-20C0001 A003 Software Version Description",
    "cdrlNumber": "A003",
    "title": "Software Version Description",
    "contract": "N00000-20C0001"
  },
  {
    "Name": "N00000-26G0001 A005 Software Version Description",
    "cdrlNumber": "A005",
    "title": "Software Version Description",
    "contract": "N00000-26G0001",
    "firstSubmission": "With each release",
    "continues": "N00000-20C0001 A003 Software Version Description"
  }
]
```

`cm cmdb records check` reports a contract whose `follows` is its own Name, or a deliverable that continues itself, as `names-itself`.

## Check

Run `cm cmdb records check` once more, and fix each finding it names. The records are then in the data files, and not yet in the database: Load on [Records](../User-Guide/Records.md) takes them in.
