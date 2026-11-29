# Manual

This manual covers cm-kit, and it installs, configures, and maintains the whole configuration management system. The system is cm-kit, the CMDB module, and ATC with its additions. It is for the people who set the system up, the people who run it, and the people whose work it reads. After this page you know which part of the manual your work is in, and which page to start at.

cm-kit is a command-line program named `cm`. It reads the work items, pull requests, and commits that Azure DevOps Server records. It reports whether each commit on an integration branch came from an approved change. It also keeps the rest of the configuration management record, such as the status reports, the audit of a release, and what each site runs.

## Parts

The manual has seven parts. Read them in this order the first time. After that, go to the part your work is in.

| Part | What it covers |
| --- | --- |
| [Introduction](Introduction.md) | What the system does, the roles that use it, and a first run on one repository |
| [Installation](Installation.md) | A Windows computer made ready, with the kits installed and their workspace folders started |
| [Configuration](Configuration.md) | The server project, the build agent, the pipelines, ATC, and the CM database, set up once |
| [User Guide](User-Guide.md) | The work, a chapter for each part of it, with a section for each task |
| [Reference](Reference.md) | The lists you look things up in, such as the commands, the settings files, and the reports |
| [Maintenance](Maintenance.md) | Upgrades, backups, token renewal, and the other work that keeps the system running |
| [Troubleshooting](Troubleshooting.md) | The messages of a connection to the server, each with its cause and its fix |

A chapter of the User Guide ends with the messages of its own work, and so does each page of Installation, Configuration, and Maintenance.

## First Page For Each Reader

Find your role in the table, and start at the page in the second column. [Roles](Introduction/Roles.md) says what each role does, what others hand it, and what the kit reads from its work.

| Reader | Start at |
| --- | --- |
| A manager deciding whether to adopt the system | [Overview](Introduction/Overview.md) |
| The configuration management lead, checking one repository's branch | [First Run](Introduction/First-Run.md) |
| The person who sets the system up | [Computer](Installation/Computer.md), then each page of Installation and Configuration in order |
| Configuration management lead | [Roles](Introduction/Roles.md), then [Records](User-Guide/cm-kit/Records.md) and [Change Control](User-Guide/cm-kit/Change-Control.md) |
| Analyst | [Records](User-Guide/cm-kit/Records.md), then [Reports](User-Guide/cm-kit/Reports.md) |
| Project administrator | [Server Project](Configuration/Server-Project.md) |
| Pipeline engineer | [Build Agent](Configuration/Build-Agent.md), then [Pipelines](Configuration/Pipelines.md) and [ATC](Configuration/ATC.md) |
| Requirements developer | [Change Requests](User-Guide/cm-kit/Change-Requests.md) |
| Product owner | Product Owner on [Roles](Introduction/Roles.md), which says how to approve a change |
| Responsible engineer | Requirement Files on [Change Requests](User-Guide/cm-kit/Change-Requests.md) |
| Developer, reviewer, team lead, or project lead | [Development](User-Guide/cm-kit/Development.md) |
| Build engineer | Release Tag on [Releases](User-Guide/cm-kit/Releases.md), and Stopped Builds on [Change Control](Troubleshooting/Change-Control.md) |
| Chief engineer | [Governance](User-Guide/cm-kit/Governance.md) |
| DBA group | [Database Designs](User-Guide/cm-kit/Database-Designs.md) |
| Systems engineering lead | Excerpt on [Model Excerpts](User-Guide/cm-kit/Model-Excerpts.md) |
| Product security engineer or security manager | Scans on [Releases](User-Guide/cm-kit/Releases.md) |
| Field service lead or field service representative | [Sites](User-Guide/cm-kit/Sites.md) |
| Records team | Records Team on [Roles](Introduction/Roles.md), which says how a team's workbook comes and goes |
| Platform maintainer | Platform Maintainer on [Roles](Introduction/Roles.md) |
| An auditor | [Limits](Introduction/Limits.md), which says what each check covers and what it does not |

## Your Values

The commands in this manual have placeholders in angle brackets, such as `<workspace-folder>`, where your own values go. [Placeholders](Reference/Placeholders.md) says what to type for each one. [Filled Manuals](Installation/Filled-Manuals.md) writes a copy of the manual with your values in each command, ready to copy and paste.

Each terminal you open needs the kits on its path and the token in a variable before it runs a command. See New Terminal on [Workspaces](Installation/Workspaces.md). A word the manual uses in its own sense is in the [Glossary](Reference/Glossary.md).
