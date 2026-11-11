# Manual

This manual is for the people who run the kit and the people whose work it reads. The kit is a command-line program named `cm`. It reads the work items, pull requests, and commits that Azure DevOps Server records. Its first job is to report whether a commit on the integration branch came from an approved change. It also keeps the rest of the configuration management record, such as the status reports, the audit of a release, and the comparison of what the sites run.

The manual also installs, configures, and maintains CMDB-kit and ATC, since the three are installed together.

## Each Day

Do two things in each new terminal before any command of this manual.

- Turn the kits' environments on, so that `cm`, `cmdb`, and `atc` run. See New Terminal on [Workspaces](Installation/Workspaces.md).
- Set the token, so that a command can reach the server. See Token on [Tokens](Installation/Tokens.md).

## Parts

Read the parts in this order the first time. After that, go to the part your work is in.

| Part | Contents |
| --- | --- |
| [Introduction](Introduction.md) | The kit, the people who use it, and the first run. |
| [Installation](Installation.md) | A new computer made ready, with the kits and their workspaces. |
| [Configuration](Configuration.md) | The server project, the builds, ATC, and the CM database, set up once. |
| [User Guide](User-Guide.md) | One chapter for each module of the work, with a section for each task. |
| [Reference](Reference.md) | The catalogs, such as the commands, the settings file, and the reports. |
| [Maintenance](Maintenance.md) | Upgrades, backups, renewals, and rebuilds. |
| [Troubleshooting](Troubleshooting.md) | The messages of the whole system, each with its cause and its fix. |

## First Page For Each Reader

Find your part in the work. The second column is the page to start at.

| Reader | Start at |
| --- | --- |
| A manager deciding whether to adopt the kit | [Overview](Introduction/Overview.md) |
| A person trying the kit for the first time | [First Run](Introduction/First-Run.md) |
| A person setting the system up | [Computer](Installation/Computer.md), then each page of Installation and Configuration in order |
| Configuration management lead or analyst | [Roles](Introduction/Roles.md), then [Records](User-Guide/Records.md) and [Change Control](User-Guide/Change-Control.md) |
| Requirements developer | [Change Requests](User-Guide/Change-Requests.md) |
| Developer, reviewer, team lead, or project lead | [Development](User-Guide/Development.md) |
| Build engineer | [Releases](User-Guide/Releases.md), under Release Tag, and [Change Control](User-Guide/Change-Control.md), under Stopped Builds |
| Pipeline engineer | [Build Agent](Configuration/Build-Agent.md), [Pipelines](Configuration/Pipelines.md), and [ATC](Configuration/ATC.md) |
| Project administrator | [Server Project](Configuration/Server-Project.md) |
| Chief engineer | [Governance](User-Guide/Governance.md) |
| Records owner or data manager | [Documents](User-Guide/Documents.md) |
| A person who moves files between networks, or receives software | [Transfers](User-Guide/Transfers.md) |
| DBA group | [Database Designs](User-Guide/Database-Designs.md) |
| Product security engineer or security manager | [Releases](User-Guide/Releases.md), under Scans And Promotion |
| Field service lead or representative | [Sites](User-Guide/Sites.md) |
| Service owner, or a person asking for a shared service | [Shared Services](User-Guide/Shared-Services.md) |
| An auditor | [Limits](Introduction/Limits.md) |

[Roles](Introduction/Roles.md) says what each role does, what others hand it, and what the kit reads from its work.

## Your Values

A command in this manual has placeholders in angle brackets for your own values. [Filled Manuals](Installation/Filled-Manuals.md) writes a copy of the manual that shows each command again with your values in place, ready to copy and paste. [Placeholders](Reference/Placeholders.md) lists each one.

A word this manual uses in its own sense is in the [Glossary](Reference/Glossary.md).
