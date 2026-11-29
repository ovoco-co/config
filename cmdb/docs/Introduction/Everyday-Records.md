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

In the Actual Person sheet of the CM Lead's workbook, the person is this row.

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

A configuration item is a Software record that fills a Component role in a System: a Resource Role whose `roleKind` is `Component` names it in `filledBy`. The kit gives each configuration item its CI number. When `cm cmdb workbooks read` takes in a configuration item whose CI number is blank, it adds an Alias with the next number, `CI-` and five digits, the day in `issuedDate`, and `reissuable` false, and its report names the number and the item. The next number is one after the highest `CI-` number the records have, a retired number included, so each number is issued once in the data files. The kit numbers the Software records that fill a Component role and are in service. A Software record outside a Component role, such as a tool the team uses, and a retired one, whose `retiredDate` is stated, stay unnumbered. An item whose number alone is retired, with its `retiredDate`, and that stays in service gets the next number at the next read. `cm cmdb records check` names a configuration item whose CI number is blank, such as one typed into a data file by hand, and exits 1 until the next workbook is taken in.

A read into a trial folder or a working set issues numbers there, for the rehearsal. The read into the data files issues them again, from the data files' own highest number.

An issued number's Source is blank, since the kit gave it. The kit alone issues a number. Each workbook written afterward with an Alias sheet counts the issued numbers among its rows with a blank Source.

`alias.json`:

```json
[
  {
    "Name": "CI-00001",
    "description": "Issued to Workflow Control.",
    "of": "Workflow Control",
    "issuedDate": "2026-08-19",
    "reissuable": false,
    "aliasKind": "CI Number",
    "recordName": "CI-00001"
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

A product baseline is the approved as-built set of one release. It is a Baseline whose `baselineType` is `Product`. Its `product` names the System, and its `version` the System's Version. `componentInstances` names each build in the set, as a Version. A build can be an image, a piece of software, or firmware, and each is a Version of its Software or Hardware Model. `documents` names each document of the set, such as its install procedure, as an Information record.

The board's approval is a Board Decision, which the Baseline names in `boardDecision`. Where the program approves a change by its number, give the number in `changeReference`, such as an ECP number. Give its class in `changeClass`, from the Change Class list. Set the Baseline's `status` to `Approved` once the board approves it, with `approvedBy` and `approvalDate`.

An approved baseline's members do not change. A later change to it is a Baseline of its own, which names the one it replaces in `supersedes`. Set the replaced baseline's `status` to `Superseded`.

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

The system at a site is a Fielded Capability, whose `location` is the site, an Actual Location, and whose `resourceType` is the System it is. What it should run is a Capability Configuration at the same location, naming the Version. Where a site runs more than one kind of system, give each configuration its `platformRole`, the kind of platform it is for, from the Platform Role list, and put the role in its Name. `deploymentStatus` says where the install stands, such as `Installed`, from the Deployment Status list.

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

## Final Check

Run `cm cmdb records check` once more, and fix each finding it names. The records are then in the data files, and not yet in the database: Load on [Records](../User-Guide/Records.md) takes them in.
