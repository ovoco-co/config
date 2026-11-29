# Records

This chapter keeps the records in the data files and loads them into the CM tables. The CM Lead checks the data files and loads them each time they change, until the cutover. It also enters the decisions people record with cm-kit, from their decision files. The chapter also has the records of a contract and of the library, and the draft records the kit makes from the tables in your documents.

## Before You Begin

- A terminal set up for the kit, in cm-kit's workspace folder. Go there with `cd <workspace-folder>` before the first command, since this page's relative paths, such as `cmdb\trial\files`, start at the terminal's folder. See New Terminal on Workspaces, in the Installation part of cm-kit's manual.
- The CM tables built in the CM database. See CM Tables on CM Tables, in the Configuration part of cm-kit's manual.

## Record Files

The records are JSON data files in the workspace, and the CM database has a table for each record type. This section says what the data files are, how the model becomes the tables, and what the tables are named.

### Data Files

Records checks the records in the data files against the model and loads them into the CM tables. The CM Lead runs it after the tables exist, each time the data files change, until the cutover.

The data files are one JSON file per record type, in the data folder. A record names another record by its Name.

#### Check Command

The check command applies the rules Check Rules on [Record Types](../Reference/Record-Types.md) lists, to the data files alone.

#### Load Command

The load command adds the records the database lacks, changes the columns that differ, and makes each list of references match the file in its order. It writes the id of each record a reference names, so the foreign keys check every reference. It runs in one transaction, so a statement the server refuses leaves every row as it was. A row the database has and the files lack stays, and the load names it for you to decide.

Past the cutover the database is the master record, and the load refuses. Working Sets on [Round Trip](Round-Trip.md) explains why under Master Record.

#### Record Commands

| Command | Result |
| --- | --- |
| `cm cmdb records check` | Checks the records against the model, and prints each record that breaks a rule |
| `cm cmdb records load` | Makes the CM tables match the records |

The steps are under Load.

### CM Tables

Tables plans the CM tables from the model and makes a database match the plan. The database designer runs it when the CM database is first made and after each change to the model. You run the script it writes with a login that can create tables when the kit's login cannot.

The commands read the model, and keep each column that exists as it is.

#### Plan Command

The plan command gives each record type that has attributes a table, and names each attribute that stays out of the columns, with why. See Tables In The Database.

#### Script Command

The script command writes the statements of what the database lacks under `cmdb/output/scripts`. For a database still to be built, the script creates every table. For a database that has part of the tables it creates only what the database lacks, and sets each description that differs from the model.

#### Apply Command

The apply command runs those statements on the database itself, where the kit's login can create tables.

#### Check Command

The check command reports what a database lacks, a column it types otherwise, and a table the model does not state, and leaves each one for you to decide.

### Tables In The Database

The CM database keeps the configuration items, one table per record type, in the schema `cm`. The names below let you read a table or write a query against one.

#### Names

Each name is the model's name in lower case with underscores.

A table is named for its type, so Fielded Capability is `cm.fielded_capability`.

A column is named for its attribute, so `supportEndsOn` is `support_ends_on`.

The primary key is `pk_` and the table. Each foreign key, index, check, and default starts with what it is, then the table, then two underscores, then the rest of its name. `fk_product_component__ci_status` is the foreign key of the column `ci_status_id` in `product_component`. The two underscores keep the table's part apart from the column's part.

#### Columns

Every type's table has `id`, the row's key, and `name`, the record's Name, which is unique in its table. It also has `created_at` and `updated_at`, the times the row was written and last changed.

An attribute that names one value is a column of its kind, such as text, a whole number, true or false, or a date. An attribute that names one record is a column ending `_id`, with the id of that record's row and a foreign key to its table. The database then refuses a reference to a record it lacks.

#### Link Tables

An attribute that names several records is a link table, `cm.<type>__<attribute>`. A row of it has `source_id`, the record that names the others, `target_id`, one record it names, and `position`, its place in the list.

Where the attribute can name records of several types, the link table has its own `id` and a column `<type>_id` for each type in place of `target_id`. A check keeps exactly one of those columns filled in each row.

#### Identity

Most types are known by their Name. A type whose model marks attributes as its identity is known by those attributes together, and the database refuses a second row with an identity already in the table.

#### Descriptions

Each table and column has the description the model gives its type or attribute, as the SQL Server property `MS_Description`. SQL Server Management Studio shows it, and cm-kit copies it into the warehouse.

### Table Commands

| Command | Result |
| --- | --- |
| `cm cmdb tables plan` | Prints the tables the model needs, and each attribute that stays out of the columns |
| `cm cmdb tables script` | Writes the script of what the database lacks under `cmdb/output/scripts` |
| `cm cmdb tables apply` | Creates what the database lacks |
| `cm cmdb tables check` | Reports what the database lacks or states otherwise |

The steps are under CM Tables on CM Tables, in the Configuration part of cm-kit's manual.

## Load

Check the records in the data files and load them into the CM tables. The CM Lead does this each time the data files change, until the cutover. Data Files under Record Files describes the module.

This section also needs a database that has not passed its cutover. Working Sets on [Round Trip](Round-Trip.md) says why under Master Record.

### Records Check

PowerShell:

```powershell
cm cmdb records check
```

Git Bash:

```bash
cm cmdb records check
```

The command prints a line for each record that breaks a rule, with its type, Name, rule, and attribute. The last line gives the records read and the findings. Check Rules on [Record Types](../Reference/Record-Types.md) explains each rule. Fix each finding in its data file, then check again until the last line reads `no finding`.

### Dry Run

See what the load would change.

PowerShell:

```powershell
cm cmdb records load --dry-run
```

Git Bash:

```bash
cm cmdb records load --dry-run
```

Under `Would change`, the command prints a line for each table with the records it would add and change and the lists of references it would replace. It then names each row the database has and the files lack. The database stays as it was.

### Records Load

PowerShell:

```powershell
cm cmdb records load
```

Git Bash:

```bash
cm cmdb records load
```

The command prints the same lines, then the totals.

### Result

PowerShell:

```powershell
cm cmdb records load --dry-run
```

Git Bash:

```bash
cm cmdb records load --dry-run
```

The command prints `Would change:` and the database's name with `no change`.

A row the files lack is named with `not in the files` and stays in the database. Add it to the files, or remove it from the database with Amendment on [Round Trip](Round-Trip.md).

## Decision Files

Enter a person's decisions from their decision files. cm-kit writes each decision to a file in a repository's `cm-decisions` folder, and a reviewed pull request merges it. The pipeline after the merge runs the add on its checkout's folder. The CM Lead runs it on a clone's folder or a transfer's. The add only adds records, and keeps each record that exists as it is.

Before the cutover, the add writes the data files, and the load brings them into the CM tables. After the cutover, the add puts the rows into the CM database itself. Cutover on [Round Trip](Round-Trip.md) explains the cutover. Decision Files on [File Layouts](../Reference/File-Layouts.md) gives the file's fields.

This section also needs the CM database reachable, even for a dry run, since the add reads the cutover there.

### Decisions Dry Run

See what the add would do. Type the folder of decision files in place of `<decisions-folder>`, such as a clone's `cm-decisions` folder.

PowerShell:

```powershell
cm cmdb records add --from <decisions-folder> --dry-run
```

Git Bash:

```bash
cm cmdb records add --from <decisions-folder> --dry-run
```

Under `Would add:`, the command shows a line for each file. The line gives the file, then `added`, `unchanged`, or `refused`, then the record's type and Name. A refused file's line ends with the reason. A line follows for each written value that differs from each record's Name. The data files and the database stay as they were.

### Records Add

PowerShell:

```powershell
cm cmdb records add --from <decisions-folder>
```

Git Bash:

```bash
cm cmdb records add --from <decisions-folder>
```

The command shows the same lines, then the totals. Before the cutover, load the records next. See Records Load under Load.

### Written Values

A decision names people, releases, and branches as cm-kit wrote them. The add keeps each value in the attribute named for it with `AsWritten`, such as `decidedByAsWritten`. Where a record matches the value, the add also sets the reference beside it, such as `decidedBy`.

| Written value | Record it matches |
| --- | --- |
| An account, `<domain>\<name>` | The Actual Person whose Account Access record has that `domain` and `accountName` |
| A release's tag | The Release with that Name |
| A repository and branch, `<repository>/<branch>` | The Controlled Branch with that repository and branch name |
| A direction or a medium | The value of the list with that Name, capitals aside |

A value that differs from each record's Name stays as text, and the add exits 1 with a line for it. The record goes in all the same. Add the record the value names, such as an Account Access record for the account, so the next decision that names it matches.

### Decisions Result

Run the add again on the same folder.

PowerShell:

```powershell
cm cmdb records add --from <decisions-folder>
```

Git Bash:

```bash
cm cmdb records add --from <decisions-folder>
```

The last line shows `added 0` and `refused 0`, and each file's line shows `unchanged`. A file goes in once, and a later run finds it unchanged.

## Contract

Record a follow-on contract beside the contracts the records already have, and close the contract it replaces. The CM Lead does this when work starts under a follow-on contract. The replaced contract's records stay as history, and each CDRL keeps the contract it was delivered under.

This section also needs these.

- The follow-on contract's papers, which give its numbers and dates, and its CDRL list, which names the DID for each CDRL.
- The charge codes the company timekeeping system gives the contract's work.
- The CM database before its cutover, whose rows all come from the data files.

### Contract Records

A contract's records are filed under Deliverables. Each record's Name is built from its numbers, so two contracts can each have an A001.

| Type | One record is | Its Name |
| --- | --- | --- |
| Contract | A contract, prime or subcontract | The contract number, such as `EX0000-26C0001` |
| Delivery Order | A delivery order or a task order under a contract | The contract number, a space, and the order number, such as `EX0000-26C0001 26F0001` |
| CLIN | A line item, on the contract or under an order | The order's Name, or the contract number for a line item on the contract itself, then `CLIN` and the line item's number, such as `EX0000-26C0001 26F0001 CLIN 0002` |
| Data Item Description | A DID at one revision | The number and revision letter of the DID run together, as the CDRL list prints it, such as `DI-IPSC-81427B` |
| Charge Code | A code hours are charged to in the timekeeping system | The code itself |
| CDRL | A deliverable on one contract and order | The order's Name, or the contract number, then the CDRL number and title, such as `EX0000-26C0001 26F0001 A001 Report, Record of Meeting Minutes` |

A line item that is not separately priced, as data line items often are, has `notSeparatelyPriced` set to `true` and may leave `contractType` blank. A DID at a higher revision is a record of its own. The follow-on contract's CDRL names that record, and the replaced contract's CDRL keeps the one it named. Charge codes stay in the CM database and the timekeeping system, and Azure DevOps work items leave them out.

### Attributes

Each record has a `Name` and a `description`, and these attributes. A value in the last column comes from a list the model keeps, and a record names a list value as it is written here.

| Type | Attributes | Values from a list |
| --- | --- | --- |
| Contract | `contractNumber`, `customer`, `contractor`, `periodStart`, `periodEnd`, `status` | `status`: `Active` or `Closed` |
| Delivery Order | `contract`, `orderNumber`, `periodStart`, `periodEnd` | Each takes its value as typed |
| CLIN | `contract`, `deliveryOrder`, `clinNumber`, `contractType`, `notSeparatelyPriced`, `status` | `contractType`: `FFP`, `CPFF`, `T&M`, or `Cost`. `status`: `Active` or `Closed` |
| Data Item Description | `didNumber`, `revision`, `title` | Each takes its value as typed |
| Charge Code | `code`, `contract`, `deliveryOrder`, `clin`, `status` | `status`: `Open` or `Closed` |
| CDRL | `cdrlNumber`, `title`, `did`, `contract`, `deliveryOrder`, `clin`, `chargeCode`, `direction`, and the others the CDRL list gives | `direction`: `Owed by the team` or `Owed to the team` |

`customer` and `contractor` name Actual Organization records. A date is written `YYYY-MM-DD`, and `notSeparatelyPriced` is `true` or `false`. A DID that already has a record is named again, not added again. Add a Data Item Description only for a DID, or a revision of one, that the data does not have yet.

### Follow-On Contract Records

Add the follow-on contract's records to the data files in the workspace's data folder, one file per type: `contract.json`, `delivery-order.json`, `clin.json`, `data-item-description.json`, `charge-code.json`, and `cdrl.json`. A record names another by its Name. For example, the follow-on contract's A001:

```json
{
  "Name": "<contract> <order> A001 Report, Record of Meeting Minutes",
  "cdrlNumber": "A001",
  "title": "Report, Record of Meeting Minutes",
  "did": "DI-ADMN-81505",
  "contract": "<contract>",
  "deliveryOrder": "<contract> <order>",
  "clin": "<contract> <order> CLIN 0002",
  "chargeCode": "<charge-code>",
  "direction": "Owed by the team"
}
```

A CDRL's order, CLIN, and charge code must be on the CDRL's own contract, and a line item's or charge code's order on its contract.

To fill the records in Excel instead, write a workbook for the types in the table above and take it in. See First Workbook on [Workbooks](Workbooks.md).

### Replaced Contract

In `contract.json`, set the replaced contract's `status` to `Closed` and its `periodEnd` to the last day of its period of performance. A closed contract always states its period end. In `clin.json` and `charge-code.json`, set the replaced contract's line items and charge codes to `Closed`. Leave its orders, data item descriptions, and CDRLs as they are.

### Records Check

PowerShell:

```powershell
cm cmdb records check
```

Git Bash:

```bash
cm cmdb records check
```

The last line reads `no finding`. Check Rules on [Record Types](../Reference/Record-Types.md) explains each rule a line names.

### Database Rebuild

The database takes the added records from the files. Rebuild it. See Rebuild on [Round Trip](Round-Trip.md).

The rebuild backs the database up, builds the tables again from the model, and loads the records of both contracts.

### Exchange

PowerShell:

```powershell
cm cmdb exchange write --out <exchange-folder>
```

Git Bash:

```bash
cm cmdb exchange write --out <exchange-folder>
```

`cdrls.csv` lists every contract's CDRLs, each row with its contract number, order number, CLIN, charge code, and DID. Exchange Files on [File Layouts](../Reference/File-Layouts.md) gives the columns. The command ends with 1 where another sheet left a record out or lacked a row, such as a document whose `publishDate` is blank. Those lines name records that are not contracts, and `cdrls.csv` is written all the same.

### Result

PowerShell:

```powershell
cm cmdb tables check
```

Git Bash:

```bash
cm cmdb tables check
```

The command prints `ready`. `cdrls.csv` has a row for the follow-on contract's A001 and a row for the replaced one's.

## Library

Record what goes into the definitive media library, the DML, so the records say where each controlled copy is, what its checks found, and who accepted it. The CM Lead does this when a release's media is recorded, when software arrives from another organization, and when an item moves, goes out, or is retired. cm-kit records the files and their hashes, and these records name each file's place and say who accepted it.

This section also needs these.

- The folders of the DML. The DML has a folder for each product, with a `scm-master-library` folder for formal releases, a `scm-baseline-library` folder for engineering releases, patches, and received software, and a `docs` folder for the document library. A release's folder is named for its tag, and its `build` folder is the release's media. See Folders under Release Kinds on Releases, in the User Guide of cm-kit's manual.
- For a release, its media recorded and its zip and `SHA256SUMS.txt` written. See Media on Release Delivery, in the User Guide of cm-kit's manual.
- For received software, its receipt recorded in cm-kit. See Receipt on Transfers, in the User Guide of cm-kit's manual.

### Library Records

The library's records are filed under Actual Resources. A record names another by its Name, and each record of a type has a Name of its own.

| Type | One record is | Its Name |
| --- | --- | --- |
| Software Library | One tier of the library for one product | The product's short name and the tier, such as `PLN SCM Master Library` |
| Library Item | One artifact accepted into the library | What it is, such as `PLN 6.0.0 FR-B1 release media`, or for received software the version and the receipt's reference, such as `PLN 6.0.0 south-R1 delivery` |
| Library Receipt | Material received into the library, accepted or rejected | The reference cm-kit gave the receipt, or a number of your own in the same form for a receipt outside cm-kit |
| Library Transaction | A check in, a check out, a promotion, or a release between two libraries | A number of your own, such as `LT-0010` |
| Distribution | One copy that goes to a receiver | The version and the release's tag, the receiver, and the day |
| Transfer Media | One piece of physical media, such as a CD | The label on the media |

A Library Item's kind comes from the Library Item Type list. A release's folder is a `Product Suite`. It contains a `Product Media` item for `build`, a `Source Package` item for the bundle, and a `Documentation Suite` item for the documents the release delivers. A document revision is a `Document`.

A place in the DML, in a Library Item's `libraryLocation` and a Version's `dmlPath`, is written from the folder of the DML, with forward slashes, such as `pln/scm-master-library/Release-6.0.0-FR-B1/`. A folder's place ends with a slash, and a `Document` item's place is the path of its file. The `library` line of the `cmdb` section names the folder of the DML, so the exchange can give cm-kit the whole path of a document's file. See CMDB Section on [Settings File](../Reference/Settings-File.md).

A Library Item's distribution status comes from the Distribution Status list. It reads `Held` while the item waits for a check, such as the verification of a release's media, `Releasable` once the item may go out, `Distributed` once a copy has gone, and `Withdrawn` when the release is retired. An item is accepted into the library, with `acceptedBy` and `acceptedDate`, once it passes its intake checks, and may still be `Held`.

### Media Listing

Have cm-kit write the listing of the release's media, in a terminal where cm-kit's `cm` command runs. New Terminal on Workspaces, in the Installation part of cm-kit's manual, sets one up. `<cm-kit-folder>` is cm-kit's workspace folder, `<tag>` the release's tag, `<release-folder>` the release's folder in the DML, and `<listing-file>` the file the listing goes in.

PowerShell:

```powershell
cm --workspace <cm-kit-folder> --json release verify <tag> <release-folder>\build | Out-File -Encoding utf8 <listing-file>
```

Git Bash:

```bash
cm --workspace <cm-kit-folder> --json release verify <tag> <release-folder>/build > <listing-file>
```

The listing has `"result": "intact"` and one row for each of the media's files with its size.

### Release

Write the release's media item with `cm cmdb library media`, from the listing and the release's `SHA256SUMS.txt`. `<item>` is the item's Name, `<sums-file>` the release's `SHA256SUMS.txt`, `<zip-file>` the zip's name, `<version>` the release's Version record, and `<place>` the place of the release's `build` folder. Run it as a dry run first, with `--dry-run`, which prints `Dry run: nothing written` and the line the run would print.

PowerShell:

```powershell
cm cmdb library media <item> <listing-file> <sums-file> --zip <zip-file> --version <version> --location <place> --dry-run
```

Git Bash:

```bash
cm cmdb library media <item> <listing-file> <sums-file> --zip <zip-file> --version <version> --location <place> --dry-run
```

Then run it again, with `--dry-run` left out.

PowerShell:

```powershell
cm cmdb library media <item> <listing-file> <sums-file> --zip <zip-file> --version <version> --location <place>
```

Git Bash:

```bash
cm cmdb library media <item> <listing-file> <sums-file> --zip <zip-file> --version <version> --location <place>
```

The command prints `Library Item`, the item's Name, and `new`, and writes the item in `library-item.json` as `Held`. It sets the count of the media's files and their size in bytes. It sets the zip's hash, with `sha256:` in front, and the zip's name. A second run prints `unchanged`.

Then fill in `library-item.json` the values the command cannot know. Write the result of each intake check you made, in your words, in `manifestVerified`, `threatScanResult`, `integrityCheckResult`, `namingConventionCheck`, and `classificationMarkingCheck`. Name the developer who signed the item off in `developerSignOffBy` and the librarian who accepted it in `acceptedBy`, each the Name of an Actual Person record, with the day in `acceptedDate`. Fill the item's `description`, and the days it was received and placed in the library in `receivedDate` and `storedDate`. Add the release's `Documentation Suite` item, which names in `documents` the Information records of the documents the release copied into its `docs` folder, and its `Product Suite` item, which contains the others. A release that copied zero documents into its `docs` folder leaves out the `Documentation Suite` item. For example, a formal release accepted into the library that waits for the verification of its media:

`library-item.json`:

```json
[
  {
    "Name": "PLN 6.0.0 FR-B1 release media",
    "description": "The installation files of the 6.0.0 release, as the zip goes to the receivers.",
    "libraryItemType": "Product Media",
    "productVersion": "PLN 6.0.0",
    "checksum": "sha256:2627586878749d43da1ade0dfcdce8b386e41e3fec2176a166df5cd29aa084c2",
    "digestFileName": "PLN-6.0.0.zip",
    "fileCount": 148,
    "totalSize": "2147483648 bytes",
    "libraryLocation": "pln/scm-master-library/Release-6.0.0-FR-B1/build/",
    "receivedDate": "2026-11-01",
    "storedDate": "2026-11-01",
    "distributionStatus": "Held",
    "manifestVerified": "148 of 148 files present",
    "threatScanResult": "Clean",
    "integrityCheckResult": "cm release verify read the copy as intact",
    "namingConventionCheck": "Conforms",
    "classificationMarkingCheck": "Unclassified markings correct",
    "developerSignOffBy": "Indra Juniper",
    "acceptedBy": "Teagan Upton",
    "acceptedDate": "2026-11-01"
  },
  {
    "Name": "PLN 6.0.0 FR-B1 documentation suite",
    "description": "The documents the 6.0.0 release delivers.",
    "libraryItemType": "Documentation Suite",
    "productVersion": "PLN 6.0.0",
    "libraryLocation": "pln/scm-master-library/Release-6.0.0-FR-B1/docs/",
    "documents": ["EXD0000030P"],
    "distributionStatus": "Held"
  },
  {
    "Name": "PLN 6.0.0 FR-B1 delivery",
    "description": "The release's folder, with the media, the documents, and the reports.",
    "libraryItemType": "Product Suite",
    "productVersion": "PLN 6.0.0",
    "libraryLocation": "pln/scm-master-library/Release-6.0.0-FR-B1/",
    "contains": ["PLN 6.0.0 FR-B1 release media", "PLN 6.0.0 FR-B1 documentation suite"],
    "distributionStatus": "Held"
  }
]
```

A release delivered with its source has a `Source Package` item for its bundle too, with the bundle's checksum, which cm-kit's `cm document bundles` prints. In `version.json`, set the release's version's `dmlPath` to the release's folder. A version has one `dmlPath`, so where a rebuild of the version has a folder too, it names the folder of the release that ships.

The system verification test team installs the recorded media on the test suite and verifies it. See Media on Release Delivery, in the User Guide of cm-kit's manual. Once the team reports the verification, write what it found in the media item's `knownIssues`, or `None found`, and set each of the release's items to `Releasable`. The items stay `Held` until the report comes.

### Received Item

Have cm-kit write its receipts and the receipt's files, in a terminal where cm-kit's `cm` command runs. `<reference>` is the receipt's reference, which cm-kit printed when it recorded the receipt. `<receipts-file>` and `<items-file>` are the files they go in.

PowerShell:

```powershell
cm --workspace <cm-kit-folder> --json transfer receipts | Out-File -Encoding utf8 <receipts-file>
cm --workspace <cm-kit-folder> --json transfer receipts --reference <reference> | Out-File -Encoding utf8 <items-file>
```

Git Bash:

```bash
cm --workspace <cm-kit-folder> --json transfer receipts > <receipts-file>
cm --workspace <cm-kit-folder> --json transfer receipts --reference <reference> > <items-file>
```

Write the received item and its receipt with `cm cmdb library receipt`. Its place is the folder named for the receipt's reference, under the product's `scm-baseline-library/received/`, where Files In The Library, under Receipt on Transfers in cm-kit's manual, has you put the files. The command reads the receipts file and the items file alone. `<place>` is that folder's place, `<item>` the item's Name, such as `PLN 6.0.0 south-R1 delivery`, and `<version>` the Version record of the software received. A new delivery is an item of its own, even of material the library has an item for. Add `--type` and a value of the Library Item Type list where the item is not `Product Media`. Run it as a dry run first, with `--dry-run`.

PowerShell:

```powershell
cm cmdb library receipt <reference> <receipts-file> <items-file> --item <item> --version <version> --location <place> --dry-run
```

Git Bash:

```bash
cm cmdb library receipt <reference> <receipts-file> <items-file> --item <item> --version <version> --location <place> --dry-run
```

Then run it again, with `--dry-run` left out.

PowerShell:

```powershell
cm cmdb library receipt <reference> <receipts-file> <items-file> --item <item> --version <version> --location <place>
```

Git Bash:

```bash
cm cmdb library receipt <reference> <receipts-file> <items-file> --item <item> --version <version> --location <place>
```

The command prints a line for the item and one for the receipt, each with `new`. The receipt takes the sender in `receivedFrom` where an Actual Organization of that name exists, the agreement in `acceptedAgainst`, and the checks in its description. Its `outcome` is `Accepted`, or `Accepted with exception` where cm-kit recorded an exception, from the Receipt Outcome list. A line `Left for you:` names a value the command could not fill, such as a sender the Actual Organization records lack, and the command exits 1. Fill that value in `library-receipt.json`, or add the record it names, and fill `decidedBy` with the Actual Person who decided the receipt. Fill the item's check results and its acceptance. See Release. A receipt keeps the item it names, so the command refuses, with exit 2, a second run that names another item for the same reference. It prints `Library Receipt`, the reference, `names`, the item it has, and the `--item` to give. The receipt's file looks like this example.

`library-receipt.json`:

```json
[
  {
    "Name": "south-R1",
    "description": "Intake checks: virus scan: pass; manifest: 148 of 148.",
    "libraryItem": "PLN 6.0.0 delivery package",
    "receivedFrom": "Example Integrator Two",
    "receivedDate": "2026-11-01",
    "acceptedAgainst": "The delivery manifest and the subcontract statement of work",
    "outcome": "Accepted",
    "decidedBy": "Teagan Upton"
  }
]
```

An exception goes in the receipt's `exception`, with the person who authorized it in `exceptionAuthorizedBy`.

### Rejection

A submission that fails a check gets a receipt with the outcome `Rejected` and the reason in `rejectionReason`. Its `libraryItem` is blank, since the library rejected the submission.

`library-receipt.json`:

```json
[
  {
    "Name": "south-R2",
    "description": "A second copy of the 6.0.0 delivery, which arrived with three files whose checksums did not match.",
    "receivedFrom": "Example Integrator Two",
    "receivedDate": "2026-11-01",
    "acceptedAgainst": "The delivery manifest",
    "outcome": "Rejected",
    "rejectionReason": "Three files differ from the manifest's checksums",
    "decidedBy": "Teagan Upton"
  }
]
```

### Promotion

A formal release goes into the master library directly when it is recorded. A promotion is for an item first accepted into the baseline library that the program later approves for formal delivery, such as received software. It is a Library Transaction in `library-transaction.json`, and its `transactionType` comes from the Library Transaction Type list, which is `Check In`, `Check Out`, `Promote`, or `Release`. Move the item's files to the master library, into a folder named for the receipt's reference, and set its `libraryLocation` to their new place.

`library-transaction.json`:

```json
[
  {
    "Name": "LT-0010",
    "description": "Promoted the 6.0.0 delivery package from the baseline library into the master library.",
    "transactionType": "Promote",
    "fromLibrary": "PLN SCM Baseline Library",
    "toLibrary": "PLN SCM Master Library",
    "item": "PLN 6.0.0 delivery package",
    "approvedBy": "Delaney Eastwick",
    "transactionDate": "2026-11-01"
  }
]
```

### Outgoing Copy

A copy that goes to a receiver is a Distribution in `distribution.json`. Its `recipientOrganization` names the receiving organization's record, and its `recipient` names the system or person that received it, in your words. Its `dispatchMechanism` comes from the Transfer Mechanism list, which is `Media` for a CD and `Approved Transfer` for an electronic transfer. Its `direction` comes from the Transfer Direction list, and a copy that goes out is `Down`. Its `stage` comes from the Distribution Stage list. It reads `Dispatched` once the copy is sent. Once the receiver confirms the copy arrived, set it to `Received`, with the day in `receiptConfirmedDate` and the person in `receiptConfirmedBy`.

`distribution.json`:

```json
[
  {
    "Name": "PLN 6.0.0 FR-B1 to Example Test Site, 2 November 2026",
    "description": "The 6.0.0 release, sent on the CD PLN 6.0.0 FR-B1 disc 1.",
    "direction": "Down",
    "stage": "Dispatched",
    "productVersion": "PLN 6.0.0",
    "recipient": "Example Test Site planning system",
    "recipientOrganization": "Example Test Site",
    "dispatchedDate": "2026-11-02",
    "dispatchMechanism": "Media"
  }
]
```

A CD is also a Transfer Media record, with its label as its Name and the media type `Optical Disc`. The Distribution's description names the CD it went on.

`transfer-media.json`:

```json
[
  {
    "Name": "PLN 6.0.0 FR-B1 disc 1",
    "description": "The CD the 6.0.0 release went out on.",
    "mediaIdentifier": "PLN 6.0.0 FR-B1 disc 1",
    "mediaType": "Optical Disc",
    "marking": "Unclassified",
    "issuedDate": "2026-11-02"
  }
]
```

Once the copy has gone, set each of the release's items to `Distributed`.

### Moved Document

A document revision that moves, from a category's `current` folder to its `archive` folder or to long-term storage, takes the path of the place its file moves to in its `Document` item's `libraryLocation`, and in its Information record's `dmlPath`. The `Document` item names its document in `document`, and the Information record needs its `revision` and its `publishDate` for the exchange to write it. The exchange takes the revision's approver from the document's Author, an Actual Responsibility with `responsibility` `Author` whose `scopeOf` names the document, and cm-kit skips a revision whose document lacks an Author. Then write the exchange. See Exchange Write on [Exchange](Exchange.md). `document-revisions.csv` gives the revision the place of its own `Document` item, before the place of a suite that lists it, with the settings file's library folder in front. cm-kit's `cm document register` takes the new path once it finds the file is the one registered.

### Withdrawn Release

A retired release keeps its folder. Set each of its items' `distributionStatus` to `Withdrawn`. Once every release of the version is retired, set the version's `versionStatus` to `Retired` in `version.json`, and its `withdrawnAt` to the project milestone it was withdrawn at, where one fits.

### Records Check

PowerShell:

```powershell
cm cmdb records check
```

Git Bash:

```bash
cm cmdb records check
```

The command prints the count of records and `no finding` when each record names records that exist and each value is one its list has.

### Result

The release's suite, media, and documentation suite items name the release's version, and the version's `dmlPath` names the release's folder. Each received item has a receipt. Each promotion names the two libraries and the item. `document-revisions.csv` gives a moved revision the path of its file's place after the move.

### Exit Codes

`cm cmdb library media` exits 0 when the item is written or has the values already, and 2 when it refuses. `cm cmdb library receipt` exits 0 when both records are written or have the values already, 1 when it left a value for you, and 2 when it refuses. A refusal leaves the data files as they were.

## Software Approvals

List the software approvals that lapse soon, so you see each one before it runs out. The configuration management lead runs this report each month, and the security team renews or replaces the software it names. A software approval is an Authorization record of the type `Software approval`. Its subject is the Version approved for use. It also gives the day the approval was issued and the day it expires. Its reference is the number of the approving document, and its authorizing official is the person or office that approved it. `cm cmdb records check` names a software approval that leaves out one of these.

### Approvals Report

List the approvals that lapse within the next 30 days, and those that lapsed already.

PowerShell:

```powershell
cm cmdb records approvals --expiring 30
```

Git Bash:

```bash
cm cmdb records approvals --expiring 30
```

The report prints a row for each approval, soonest first, with the days left and the baselines that list the version. It ends with `No software approval lapses in the window` and exits 0 when the window is clear. A row makes it exit 1.

### Versions With No Approval

List the versions a baseline names whose approval is missing or expired.

PowerShell:

```powershell
cm cmdb records approvals --expiring 30 --missing
```

Git Bash:

```bash
cm cmdb records approvals --expiring 30 --missing
```

A second list follows the first, under `Versions a baseline lists with no approval that stands:`, with each version and the baselines that name it. Record each version's approval as an Authorization, or take the version out of the baseline through a change.

## Tables From Documents

Make draft records from the tables in your files, with the kit doing the reading. The CM Lead does this before any drafting with Codex. Registers, lists, logs, and forms such as change requests hold most of a program's records in tables. The kit finds every table, sorts the tables by their columns, and you say once for each kind of table which column goes to which attribute. The kit then writes a record for each row into the trial folder, notes the line each record came from, and checks every value against that line. A draft record reaches the CM database only when you take it in.

This section also needs these.

- Your files for the records, such as registers, software lists, plans, and change request exports. The kit reads Word files, workbooks, CSV files, Markdown, and text files. It reads JSON exports too. See Text Of The Files. A PDF is read once you save it as a Word file or text.
- The team whose records the files give, as `cm cmdb workbooks teams` names it, or the types to draft.

### Trial Files

Copy the files into `cmdb\trial\files` in the workspace, as they came. Folders inside it are fine.

PowerShell:

```powershell
New-Item -ItemType Directory -Force cmdb\trial\files
```

Git Bash:

```bash
mkdir -p cmdb/trial/files
```

### Text Of The Files

Write each file's text, with its line numbers, into `cmdb\trial\text`.

PowerShell:

```powershell
cm cmdb trial text
```

Git Bash:

```bash
cm cmdb trial text
```

The command prints a line for each file it does not read, and why, then `Wrote`, the count of files, and `cmdb\trial\text`. Each text file is named for its file with `.txt` after it, such as `cmdb\trial\text\registers\documents.xlsx.txt`. A workbook's text gives each sheet under a line `## Sheet` and its name, and each row as a table row. A cell that the workbook shows as a date reads as its day, such as `2025-01-13`, and with its time where the cell has one. A Word file's text gives its paragraphs and its tables in the order the file has them. Every record the kit or Codex drafts names its lines by these numbers, so run the command again whenever you add a file.

A JSON export is read as a table too. A software bill of materials in SPDX gives a row for each package, with its SPDXID, name, version, supplier, license, checksum, and package URL. One in CycloneDX gives a row for each component. Any other JSON file that lists records, such as a tool's export of its hosts, gives a column for each key. A nested value is written on one line, as JSON. The text of each opens with a line saying what it is, such as `# SPDX-2.3 packages of` and the document's name. A JSON file that is a settings file or a single object, in place of a list of records, is not read.

A picture is not read. Where a picture shows records, such as a screen of a tool, type its rows into a workbook in `cmdb\trial\files` and run the command again.

### Tables Workbook

Have the kit find every table and propose where its columns go. Name the team whose records these are.

PowerShell:

```powershell
cm cmdb trial tables --team <team>
```

Git Bash:

```bash
cm cmdb trial tables --team <team>
```

To name the types yourself, give `--types <type> <type>` in place of `--team`. The command prints `Found`, the count of tables and of layouts, then `Wrote cmdb\trial\tables.xlsx` and the count of layouts it proposed a map for.

A layout is every table with the same column headings, such as one register kept in several files. A form, a table of a Field column and a Value column, is one record, and forms with mostly the same fields are one layout, so a folder of change request exports is one layout however many requests it has.

### Layout Map

Open `cmdb\trial\tables.xlsx`. The Layouts sheet lists each layout, the layout with the most rows first: its identifier, such as `L4`, its kind, `rows` or `form`, its count of tables and of rows, the file and line of its first table, and its headings. The Map sheet has a row for each attribute a layout gives.

Where the kit matched two or more headings to one type's attributes, the Map sheet already has that type's rows for the layout: a `Name` row, then a row for each attribute, with `From` filled where a heading matched and `Samples` showing the values it gives. Read each proposal against its samples. Correct a wrong row, fill the `From` of each attribute the layout gives, and delete the rows of a proposal you do not want. For a layout the Map sheet lacks rows for, add the rows yourself.

`From` is the heading in braces, text, or both.

| From | Gives |
| --- | --- |
| `{Doc Number}` | The row's value under `Doc Number` |
| `{Site} {System}` | The two values with a space between, such as `North Site T4` |
| `Change Board` | The same text on every record, such as a name the document states once in its title |

A form's headings are its fields, so `{Formal Number}` gives the form's value of the field `Formal Number`. A row whose `From` names a blank cell leaves that attribute blank.

Each layout and type needs a `Name` row, which gives the record's Name. The kit makes records for the layouts and types that have one. A layout can give records of several types, each with its own `Name` row. For example, a software list row can give a Fielded Capability and an Actual Resource Role.

| Layout | Type | Attribute | From |
| --- | --- | --- | --- |
| L12 | Fielded Capability | Name | `{Site} {System}` |
| L12 | Fielded Capability | location | `{Site}` |
| L12 | Actual Resource Role | Name | `{Site} {System}, {Component} {Build}` |
| L12 | Actual Resource Role | whole | `{Site} {System}` |
| L12 | Actual Resource Role | `startDate` | `{Installed}` |

On the Layouts sheet, give each layout you map its grade in the `Grade` column, from this table.

| Grade | Source |
| --- | --- |
| A | A source of record, such as the contract's line item table |
| B | An approved plan, a register, or a report |
| C | A person's list |
| D | A draft |

Each record made from the layout takes that grade, and the workbook shows it. A record from several layouts takes the highest.

Save the workbook under the same name.

### Draft Records

Have the kit write the records the map gives into `cmdb\trial\data`.

PowerShell:

```powershell
cm cmdb trial rows
```

Git Bash:

```bash
cm cmdb trial rows
```

The command prints a line for each type, with the records it added and the blanks it filled in records `cmdb\trial\data` had, and the count of rows whose Name is blank, as `<count> rows with no Name`. A Name on several rows is one record. Where its rows give an attribute different values, the command keeps the first and prints the other with its file and line. A date in a common form, such as `14/May/25` or `May 14, 2025`, is written as the day, `2025-05-14`. The last line is `Wrote` and the count of data files.

Each record's lines are in `cmdb\trial\data\provenance`, as the file and its line numbers, such as `registers/documents.md, lines 12, 40`. A `From` with text of its own, such as a contract number, also names the first line of the file that has the text. The workbook shows these lines in its Source column, and the text of the lines in its Lines column.

Run the command again after you change the map. It adds the records the changed map finds, and fills blanks. A value that differs from the one `cmdb\trial\data` has replaces it where the layout's grade is higher than the value's, such as a contract table graded A over a Codex draft graded D, and the command prints `replaced`. Otherwise it keeps the value it has and prints the other.

### Value Check Against The Source

Have the kit read each record's lines and list each value not on them.

PowerShell:

```powershell
cm cmdb trial check
```

Git Bash:

```bash
cm cmdb trial check
```

The command prints a line for each value whose words are not on its record's lines. The line opens with the record's type and Name, and ends with the lines its Source names. A date counts as on its line in any form. A description is not checked. Where a record's identity values run together make its Name, such as the number and revision letter of a data item description in `DI-IPSC-81433A`, and the Name is on its lines, those values count as on them too. A reference that names its type first, such as `Software: MDS`, counts as on its lines where the Name after the type is. Then it lists each record whose Source is blank, as `<type> <name>: no Source`, and each file a Source names that `cmdb\trial\text` lacks. The last line is the count of values checked and of those not on their lines. The command exits 0 when every value is on its lines and 1 when it lists any.

A value the map gives from a heading is on its line. A value it lists is text from the map that the file's lines lack, or a value a person or Codex wrote. Correct the map or the value, or confirm it yourself when you check the workbook.

### Repeated Export

A list a tool exports again and again, such as the hosts a monitoring tool sees or the software a scanner finds, keeps its records current the same way. Save each export over the one before it in `cmdb\trial\files`, under the same name, so the map reads it. Then write the text and make the records again.

PowerShell:

```powershell
cm cmdb trial text
cm cmdb trial rows
```

Git Bash:

```bash
cm cmdb trial text
cm cmdb trial rows
```

Rows adds the records the export adds, fills blanks, and prints each value that differs from the one `cmdb\trial\data` has. It also prints each record that is missing from the files it read, as `no longer in` and the files, and counts them on the type's line. It leaves those records in `cmdb\trial\data`, since a missing row can be the export's filter as well as a thing taken away. Decide each one, and record a thing taken away through your change process. A record found again gets its lines in the new export as its Source, and keeps its lines in other files.

### Likely Duplicates

Have the kit list the Names of each type that are likely one thing, in `cmdb\trial\data` and in your records.

PowerShell:

```powershell
cm cmdb trial alike
```

Git Bash:

```bash
cm cmdb trial alike
```

To compare only some types, give `--types <type> <type>`. The command prints a line for each likely pair: the type, each Name with where it is, `cmdb\trial\data` or `the records`, and how alike they are, up to `1.00`. The last line is the count of pairs, or `No likely pair`. It exits 1 when it lists a pair, and 0 otherwise.

Two Names are likely one thing where they are the same once capitals, spaces, and punctuation are set aside, such as `PEO(U&W)` and `PEO (U&W)`. They are also likely one where they differ in one word of five letters or more by one slip, such as `Route Office` and `Route Ofice`. The command compares only Names with the same numbers, so two versions of one product stay apart. It also keeps apart short codes and identifiers that differ in a letter. For each pair that is one thing, give its rows one Name when you check the workbook, the Name of the record it is.

### Result

`cmdb\trial\data` has a file for each type you mapped, and `cmdb\trial\data\provenance` a file of the same name. `cm cmdb trial check` exits 0, or lists only values you mean to confirm. Next, have Codex draft what the tables do not give. See Record Drafts on [Record Collection](Record-Collection.md). Where the tables give all you need, write the workbook from the draft with `--from cmdb\trial\data`. See First Workbook on [Workbooks](Workbooks.md), from Workbook.

## Examples

On the development computer, the contract `EX0000-26C0119` and a release's library items went in from workbooks filled in Excel, in the CMDB module's workspace `C:\cm\projects\cmdb-workspace`, in Windows PowerShell with the installed kit.

The contract's workbook had a sheet for each type of the table under Contract Records.

```text
PS C:\cm\projects\cmdb-workspace> cm cmdb workbooks write --types Contract 'Delivery Order' CLIN 'Data Item Description' 'Charge Code' CDRL --out C:\cm\projects\cmdb-workspace\inputs\exchange\contract.xlsx
Wrote C:\cm\projects\cmdb-workspace\inputs\exchange\contract.xlsx: 6 sheets of types, 60 records
```

Each sheet's first row under the column names says what the column takes. In Excel, a row was added on each sheet but `Data Item Description`, for the made-up contract `EX0000-26C0119`. The rows give the contract, its order `26F0119`, a data line item that is not separately priced, a charge code, and the CDRL A001. The `Source` and `Grade` columns were filled on each row. The DID was the one the data had, so the `Data Item Description` sheet kept its rows as they were.

The first read refused the charge code's status, which named a value the `Charge Code Status` list lacks, and left the data files as they were.

```text
Charge Code, row 7, status: names Charge Code Status "Active", which no row or record has
1 fault. No file written
```

With the status chosen from the list, `Open`, the read took the rows in.

```text
PS C:\cm\projects\cmdb-workspace> cm cmdb workbooks read C:\cm\projects\cmdb-workspace\inputs\exchange\contract.xlsx
Contract: added 1, filled 0 blanks
Delivery Order: added 1, filled 0 blanks
CLIN: added 1, filled 0 blanks
Charge Code: added 1, filled 0 blanks
CDRL: added 1, filled 0 blanks
Wrote 5 data files in C:\cm\projects\cmdb-workspace\model\data
```

The read also printed a line for each type with the count of its rows whose `Source` is blank. `cm cmdb records check` ended with `no finding`, and `cm cmdb exchange write` wrote `cdrls.csv` with a row for A001.

```text
A001,"Report, Record of Meeting Minutes",DI-ADMN-81505,EX0000-26C0119,26F0119,Owed by the team,0002,EX.26C0119.26F0119.0002.CM,
```

For the library, `cm cmdb workbooks write --types 'Library Item'` wrote a workbook whose `libraryItemType` cells offer the Library Item Type list. A `Product Media` row for a release's `build` folder and a `Product Suite` row that contains it were filled in Excel, with their places, their checks, and their status `Held`. The read printed `Library Item: added 2, filled 0 blanks` and wrote `library-item.json`, and the records check ended with `no finding`.

The contract and the release are made up, so the data files were put back afterwards from the copy taken before the run.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `The records have <count> findings; run cm cmdb records check` | The check finds a fault | Run the records check and fix each finding. See Records Check under Load. |
| `<database> lacks <count> statements of the table plan; run cm cmdb tables check` | The model changed since the tables were built | Build the tables again with CM Tables on CM Tables, in the Configuration part of cm-kit's manual |
| `<database> passed cutover on <date>, recorded by <name>; the data files are no longer the record. Amend from a working set with cm cmdb sets amend --from <working-set-folder>` | The database is the master record | Make the change with Amendment on [Round Trip](Round-Trip.md) |
| `These types need each other's records first` | References that are required, or part of a type's identity, form a loop among types | Make one of the references optional in the model |
| A statement, then the server's reason | The server refused a statement. The load leaves every row as it was | Read the reason, fix the record, and load again |
| `same-identity` on a CDRL | Two CDRLs have the same contract, order, and number | Give each its own order or number, as the contract's CDRL list does |
| `disagrees`, such as `deliveryOrder: <name> names contract <name>, and this record names <name>` | The record's order, CLIN, or charge code is on another contract | Name the order, CLIN, or charge code of the record's own contract |
| `no-such-record` | A record names a contract, order, CLIN, DID, or charge code that the data files lack | Add the record, or correct the Name |
| `<database> passed cutover on <date>, recorded by <name>; a rebuild would lose the records entered since` | The database has a cutover recorded | After the cutover the database is the master record. Change it through a working set. See After Cutover and Amendment on [Round Trip](Round-Trip.md) |
| cm-kit's `cm document cdrls` prints `<name> is on line <row> already` | Two CDRL records have the same contract, order, and number, which is how cm-kit tells one CDRL from another | Correct the record that repeats, write the exchange again, and load `cdrls.csv` again |
| `no-such-record` on a version, a person, a library, or an item | The record names one that the data files lack | Add the record, or correct the Name |
| `no-such-record` on a value from a list | A distribution status, an outcome, a type, or a mechanism is spelled another way than its list writes it | Use the value as the list writes it |
| `unknown-attribute` | An attribute's name is spelled another way than the model writes it | Use the attribute's name from the examples under Library |
| `same-name` | A Name is used by another record of the same type | Give the record a Name of its own |
| `document-revisions.csv: no row, not written`, or a revision missing from it | The document's Information record leaves `revision` or `publishDate` blank | Fill both on the Information record |
| cm-kit's `cm document register` prints `Skipped:` with `no Approved By` | The document lacks an Author responsibility | Add an Actual Responsibility with `responsibility` `Author` whose `scopeOf` names the document |
| `document-revisions.csv: Information <name>: no library item with a location names it` | The `Document` items lack one that names the document with a place | Add the `Document` item, or fill its `document` and `libraryLocation` |
| `No Version record: <version>`, or `No Library Item Type: <type>` | The records lack a version or a type of that Name | Give a Name the records have |
| `The listing reads differs, not intact` | cm-kit's listing found a file that differs from the media record | Record the media again, or correct the copy, and write the listing again |
| `The sums file has no line for <zip-file>` | `SHA256SUMS.txt` lacks a line for a file of that name | Give the zip's name as the file names it, or write the file again |
| `The receipts file has no receipt <reference>` | The receipts file was written before the receipt was recorded, or the reference is spelled another way | Write the receipts file again, and give the reference cm-kit printed |
| `Library Receipt <reference> names <item>; give --item <item>` | The reference's receipt names another item | Give that item, or record the delivery under a receipt of its own |
| A file `is not the output cm-kit writes` | The file is another command's output, or was changed by hand | Write it again with the `cm` command under Media Listing or Received Item |
| `No folder cmdb\trial\files; copy the source files there` | The files are not in the trial folder | Copy them. See Trial Files. |
| `<file>: not read; save it as a Word file, a workbook, or text, and run the command again` | The file is a PDF, or a `.doc` or `.xls` file | Save it as the message says, in `cmdb\trial\files`, and write the text again |
| `No folder cmdb\trial\text; run cm cmdb trial text` | The text of the files is not written | Write it. See Text Of The Files. |
| `cmdb\trial\tables.xlsx exists; your map is in it. Rename it to write it again` | The workbook is there from the last run | Keep it and go on, or rename it, such as to `tables-first.xlsx`, and write it again |
| `Map, <layout> <type> <attribute>: <type> has no attribute <attribute>; the closest are <names>` | An attribute on the Map sheet is misspelled | Type it as the closest name shows |
| `Map, <layout> <type> <attribute>: <layout> has no heading <heading>; the closest are <names>` | A `From` names a heading the layout lacks | Type the heading as the Layouts sheet gives it, inside braces |
| `No Name row, so no records: <layout> <type>` | A layout and type on the Map sheet lack a `Name` row with a `From` | Fill the `Name` row's `From`, or delete the layout's rows for that type |
| `<layout>: no table in cmdb\trial\text has its headings now` | A file changed after the workbook was written, and its table's headings changed | Write the workbook again, under another name, and copy your map rows into it |
| `<file>: refused <type> <name>: the model has no type <type>` | The workspace's model is from a lower cm-kit version than the one that wrote the file | Take the workspace's model to the kit's with `cm cmdb model upgrade`. See CMDB Model on Upgrades, in the Maintenance part of cm-kit's manual |
| `<file>: refused <type> <name>: <type> <name> is on file with other values: <attributes>` | The record went in on a past run, and the file changed since | Leave the record as it went in. Record a decision in cm-kit that supersedes it |
| `<file>: refused <type> <name>: the number <number> is <name>'s` | Two leads gave two decisions one number at once | Record the second decision again in cm-kit, which numbers it after the one on file |
| `<file>: refused <type> <name>: it names <name>, which was refused` | The decision it follows was refused in the same run | Fix the first file's fault, and run the add again |
| `<file>: refused <type> <name>: no-such-record <attribute>: <name>` | The record the decision names is missing from the data files and from the run's files | Run the add on the folder with that decision's file first, or correct the Name |
| `<file>: refused: not a decision file: it lacks <fields>` | The file is not one cm-kit wrote, or was changed by hand | Record the decision again with cm-kit |
| `<file>: <attribute> <value> matches no <type>, kept as text` | The written value differs from each record's Name | Add the record it names. See Written Values under Decision Files |
| `No folder of decision files: <folder>` | The folder given with `--from` is not there | Give the folder of decision files |
