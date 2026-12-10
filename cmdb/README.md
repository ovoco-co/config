# CMDB Module

The CMDB module of cm-kit keeps configuration items in the CM database on SQL Server. The
`cm cmdb` command plans the
CM tables from the model, loads the records into them, takes the database to files and back,
writes each team's workbook, and writes the files cm-kit reads.

The rest of cm-kit keeps the changes and how they moved: work items, commits, pull requests, ATC
runs, and the
reports on them. It also builds the reporting warehouse the dashboards read, from the CM tables.
The module and the rest of cm-kit meet through files and through those tables.

The manual is `docs/Manual.md`, written for the people who run the command. The module is installed
with cm-kit and ATC, from the Installation part of cm-kit's manual, which also starts your own
workspace and fills the manual with your values. [Installation](docs/Installation.md) names the
page for each. The [Manual](docs/Manual.md) lists each part.

## Layout

```
cmdbkit/          The cmdb command
tests/python/     The command's tests
docs/             The manual
model/            The mission, the capabilities, and the module each serves
schema/uaf/       The model: the record types, their attributes, and the records
```

## License

MIT
