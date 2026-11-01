# Install

Install records what each site system should run and what the install reports say it runs, and compares the two. The configuration management lead runs it when a release is assigned to a site and when the install reports come in. A site system is one system at one site. Install reads files you give it and sends no request to the server.

## Behavior

Install compares what each site system should run with what its latest install report says it runs.

### Expect Command

You keep a sheet with one row for a site system. The row names the site and the system, the release the system should run, and its updates. The expect command loads the sheet and makes the store equal to it. Its report names the site systems that were added, changed, and removed since the last load. To correct what a site system should run, have the sheet corrected at its source, as [Record What A Site Should Run](../Tasks/Record-What-A-Site-Should-Run.md) gives, and load it again.

### Report Command

The field service representatives report an install in a table. A row names the site system and gives the day of the install. It gives the release and the updates installed, with the media used and the person who installed it. The report command loads the table and writes an install once, so you can load a table that repeats earlier rows.

The kit knows an install by its site, system, date, and release. To correct another cell of an install, such as its updates, fix its row in the table and load the table again. The report names the install on its `Corrected` line.

### List Command

The list command lists the installs, newest first.

### Compare Command

The compare command takes the latest install of a site system and compares its release and updates with what the system should run. It lists the site systems that differ and exits 1 when one does. It also writes the comparison as a CSV file.

## Commands

| Command | Result |
| --- | --- |
| `cm install expect <sheet-file>` | Loads the sheet of what the site systems should run |
| `cm install report <table-file>` | Loads a table of install reports |
| `cm install list` | Lists the installs, newest first |
| `cm install compare` | Lists the site systems whose latest install differs from what they should run |

The steps are on [Record What A Site Should Run](../Tasks/Record-What-A-Site-Should-Run.md) and [Load Install Reports And Run The Site Comparison](../Tasks/Load-Install-Reports-And-Run-The-Site-Comparison.md). [Install Files](../Reference/Install-Files.md) shows the layout of the sheet and the table.

## Records

Install owns the site expected record and the install record. It also owns the report files under `output/reports` whose names start with `install-compare-`. [Records](../Reference/Records.md) lists the fields. [Exchanges](../Reference/Exchanges.md) says who reports an install and who takes the comparison.
