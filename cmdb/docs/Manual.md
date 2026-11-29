# Manual

This manual is for the people who keep the CM database with the `cm cmdb` command. The command plans the CM tables from the model, loads the records into them, and takes the database to files and back. It also writes each team's workbook and writes the files cm-kit reads. From the CM tables, cm-kit builds the warehouse the dashboards read.

The CMDB module is installed, configured, and maintained with cm-kit and ATC, from cm-kit's manual. The Installation, Configuration, and Maintenance parts of this manual name the page of cm-kit's manual that does each piece of that work.

## Parts

| Part | Contents |
| --- | --- |
| [Introduction](Introduction.md) | The kit, and the records each everyday job makes. |
| [Installation](Installation.md) | The pages of cm-kit's manual that install the kit and start its workspace. |
| [Configuration](Configuration.md) | The page of cm-kit's manual that builds the CM tables. |
| [User Guide](User-Guide.md) | One chapter for each module of the work on the records, with a section for each task. |
| [Reference](Reference.md) | The catalogs, such as the commands, the settings file, and the record types. |
| [Maintenance](Maintenance.md) | The pages of cm-kit's manual that upgrade, back up, rebuild, and move the records. |
| [Troubleshooting](Troubleshooting.md) | The chapter that has each command's messages, with their causes and fixes. |

## First Page For Each Reader

Find your part in the work. The second column says what the command asks of you, and the third is the place to start.

| Reader | Part in the work | Start at |
| --- | --- | --- |
| A person who wants to know what the command does | Reads before running it | [Overview](Introduction/Overview.md) |
| Database designer | Builds the CM tables, or writes the script that builds them | [Configuration](Configuration.md), then CM Tables on [Records](User-Guide/Records.md) |
| CM Lead | Loads the records, keeps the database after cutover, and collects the teams' workbooks | First Use on [User Guide](User-Guide.md) |
| A team that keeps records | Fills in the workbook the CM Lead hands over | Its own section under Team Records on [Record Collection](User-Guide/Record-Collection.md) |

## Your Values

A command in this manual has placeholders in angle brackets for your own values. `cm cmdb manual` writes a copy of the manual that shows each command again with your values in place, ready to copy and paste. `cm cmdb start` prints the command that writes it, and from then on read the copy. See CMDB Module Pages on Filled Manuals, in the Installation part of cm-kit's manual. [Placeholders](Reference/Placeholders.md) lists the placeholders.

A word this manual uses in its own sense is in the [Glossary](Reference/Glossary.md).
