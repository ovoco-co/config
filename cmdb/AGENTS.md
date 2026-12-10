# Rules For An Assistant In The Kit's Folder

This folder is the CMDB module of cm-kit: the `cm cmdb` command, its manual, and the module's model. It keeps configuration items in a CM database on SQL Server. The CM Lead runs it. The records are not here. They are in the workspace, which `cm cmdb start` makes from this kit.

## Kit Layout

- The `cmdb` command does the kit's work. `cm cmdb --help` lists its modules, and `cmdb <module> --help` lists each module's commands, such as `cm cmdb records --help`.
- The manual is `docs/Manual.md`. The kit is installed and its workspace started from cm-kit's manual, and `docs/Installation.md` names the page for each piece of that work. `docs/User-Guide.md` lists the chapters of the work on the records, and under First Use the sections the CM Lead does first, in order.
- `docs/Reference/Commands.md` says what each command does and the codes it ends with.
- `schema/uaf` is the kit's model, the start of each workspace's own copy.
- An old install: where `cmdb` refuses a command the manual names with `invalid choice`, the installed command is older than this folder. Give the CM Lead the page Upgrades, in the Maintenance part of cm-kit's manual, which installs the later kit over the earlier one.

## Rules

- Change no file in this folder unless the CM Lead asks for a change to the kit itself. The kit's files are the same for each workspace.
- Do a workspace's work in that workspace, and read the `AGENTS.md` there, which `cm cmdb start` writes. Where the CM Lead asks for that work here, say that it belongs in the workspace and ask for that folder.
- Write no program or script. Each step has a `cmdb` command, and its section of the manual gives it. Where you cannot find one, say so, and name the page you read.
- A record reaches the CM database only through the CM Lead's push. Run only `cm cmdb --help`, `cm cmdb model describe`, `cm cmdb model check`, `cm cmdb records check`, and `cm cmdb trial gaps`. Each other command is the CM Lead's, such as `cm cmdb workbooks read`, which writes the data files, and `cm cmdb records load`, which writes the database. Give the CM Lead the command and the page instead.
- To draft records from source files, read the kit's page `docs/User-Guide/Record-Collection.md` under Record Drafts, and do the work it gives in the workspace.

## Writing

The repository's `WRITING.md`, at its top, is the rulebook for each page, README, comment, test name, and commit message in this folder. Read it in full before you write.

Before you finish a change to a page, run Vale with the folder's settings, and fix each line it reports.

PowerShell:

```powershell
vale docs README.md AGENTS.md
```

Git Bash:

```bash
vale docs README.md AGENTS.md
```

Vale ends with `0 errors, 0 warnings`.
