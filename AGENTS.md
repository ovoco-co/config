# Rules For An Assistant In The Kit's Folder

This folder is cm-kit: the `cm` command and its manual. The configuration management lead runs it from a workspace folder, where the settings file and the store are. The records are in the workspace, not here.

## Kit Layout

- The `cm` command does the kit's work. `cm --help` lists its nouns, and `cm <noun> --help` lists each noun's verbs.
- The manual is `docs/Manual.md`. Its parts are Introduction, Installation, Configuration, User Guide, Reference, Maintenance, and Troubleshooting. The daily work is under `docs/User-Guide.md`.
- `docs/Reference/Commands.md` says what each command does and the codes it ends with.

## Rules

- Change no file in this folder unless the lead asks for a change to the kit itself.
- Do a workspace's work in that workspace.

## Writing

`WRITING.md` is the rulebook for each page, README, comment, test name, and commit message in this folder. Read it in full before you write. Where a writing skill, such as the ASD-STE100 skill, disagrees with it, `WRITING.md` wins.

Before you finish a change to a page or to code, run Vale with the folder's settings, and fix each line it reports.

PowerShell:

```powershell
vale --config .vale.ini docs README.md AGENTS.md
```

Git Bash:

```bash
vale --config .vale.ini docs README.md AGENTS.md
```

Vale ends with `0 errors, 0 warnings`.
