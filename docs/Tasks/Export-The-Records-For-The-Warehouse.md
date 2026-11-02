# Export The Records For The Warehouse

Write the records the warehouse reads as CSV files a reviewer can read, and send them to the network the warehouse is on. The warehouse is the set of database tables your dashboards read. The kit loads it from these files, with [Load The Warehouse](Load-The-Warehouse.md), on the network the warehouse is on. The configuration management lead does this on the reporting schedule, after the loads. [Record Export Files](../Reference/Record-Export-Files.md) shows their layout.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. These commands need no token.
- The loads run, so the store has the records to send. [Load The Work Items](Load-The-Work-Items.md) and [Load Install Reports And Run The Site Comparison](Load-Install-Reports-And-Run-The-Site-Comparison.md) cover the work items, their state changes, and the installs, which the warehouse reads.
- A reviewer and a data transfer agent, where the warehouse is on another network, and a workspace folder with its store on that network, as [Request And Record A Transfer](Request-And-Record-A-Transfer.md) lists.

## Steps

### Write The Records

Write the records the warehouse reads. The kit writes them into `output/records` under the workspace folder, and replaces an earlier export there. The warehouse loads the record types `work_item`, `work_item_state`, `install`, `iteration`, `work_item_release`, `pi_objective`, `pull_request`, `pull_request_vote`, `atc_run`, `atc_measure`, `tag`, `submission`, `release_scan`, `design_finding`, `design_object`, and `site_expected`. Name those, as this step does, and no other, so the files have no more than the warehouse needs. The warehouse keeps the project's iterations from `iteration`, each work item's earliest delivering release from `work_item_release`, which the tag load writes, the PI objectives from `pi_objective`, which the objectives load writes, the pull requests and their review results from `pull_request` and `pull_request_vote`, which the code load writes, the ATC runs and their measures from `atc_run` and `atc_measure`, which the collect writes, the tags from `tag`, which the tag load writes, the deliverables' submissions from `submission`, which the submissions load writes, the releases' scan results from `release_scan`, their database design findings and readings from `design_finding` and `design_object`, and the expected site systems from `site_expected`. An export without one of the types after `install` leaves the warehouse's rows of it as they were. A type's name is in small letters, as [Records](../Reference/Records.md) gives it.

PowerShell:

```powershell
cm record export --type work_item --type work_item_state --type install --type iteration --type work_item_release --type pi_objective --type pull_request --type pull_request_vote --type atc_run --type atc_measure --type tag --type submission --type release_scan --type design_finding --type design_object --type site_expected
```

Bash:

```bash
cm record export --type work_item --type work_item_state --type install --type iteration --type work_item_release --type pi_objective --type pull_request --type pull_request_vote --type atc_run --type atc_measure --type tag --type submission --type release_scan --type design_finding --type design_object --type site_expected
```

The kit prints a table with the columns `Record type`, `File`, and `Rows`, one row for a file in the order [Records](../Reference/Records.md) lists the types. Then it prints `Wrote` and the path of `manifest.json`.

### Load A Warehouse On This Network

Where the warehouse is on the same network, load it from `output/records`, as [Load The Warehouse](Load-The-Warehouse.md) shows, and stop here.

### Review The Files

Where the warehouse is on another network, the reviewer reads each file and `manifest.json`, and finds them releasable. Give the reviewer the folder's path, or a copy, which keeps its hashes. Where the reviewer will not release a row, correct the record in the store, or leave its type out with `--type`, and export again. The files are plain text. Read them in a text editor, or open them read-only in a spreadsheet, and save no change: a saved file has another hash, and the warehouse load refuses it. A spreadsheet can show a letter outside English wrongly, though the file is right.

### Move The Folder To The Other Network

Move the folder with [Request And Record A Transfer](Request-And-Record-A-Transfer.md). Type `output/records` in place of its `<items-folder>`. The transfer lists the export's `manifest.json` as one of its files. The transfer writes a manifest of its own, `transfer-` with the transfer's reference, under `output/transfers`. Under Check The Files on that page, put that file in another place than the folder the export arrives in, and type its path in place of `<manifest-file>`, so the warehouse load finds the export's files alone. Export no more between the request and the copy to the media: an export writes a new `manifest.json`, and Check The Files reports it `altered`. To send a newer export, make a new request.

## Check

Count the records in the store, and compare each count with the `Rows` the export printed.

PowerShell:

```powershell
cm record status
```

Bash:

```bash
cm record status
```

The kit prints a table with the columns `Record type` and `Rows`, one row for each record type. The rows of the types you exported equal the `Rows` the export printed.

On the warehouse's network, the fact load prints for each fact table the count of rows it read, added, changed, and left unchanged, and refuses the export when a file it loads differs from its manifest entry.

## Untested

- The warehouse load of an export that crossed between networks. A transfer of an export folder was requested, approved, and received with the result `intact`, on one computer. The kit then loaded the arrived folder into a warehouse, with the same rows as the folder before the transfer, on the same computer. To prove it across networks, move an export to a workspace folder on another network and load it there with [Load The Warehouse](Load-The-Warehouse.md).

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Not a record type: <record-type>` | A `--type` is misspelled, or names a type the kit does not keep | Type the name as [Records](../Reference/Records.md) gives it |
| `<path> has <entry>, which no export wrote; move it out of the folder` | `output/records` has a file or folder that no earlier export listed in its `manifest.json`, or a `manifest.json` no export wrote | Move the file or folder away |
| `No settings file: <path>` | The terminal is in another folder than the workspace folder | Change to the workspace folder |
| `No record store: <path>; run cm record create` | The workspace folder has no store | Run `cm record create`, then the loads |
