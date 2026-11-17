# Commands

The module's commands, each with its options and exit codes. Each command also takes the options `cm` takes before a module, such as `--workspace` and `--json`.

## Module Commands

### `cm platform list`

Lists each platform baseline, a row for each. The Baseline List section of Platform Baselines gives what a row shows.

PowerShell:

```powershell
cm platform list --from <platform-records-folder>
cm platform list --from <platform-records-folder> --kind fielded
```

Git Bash:

```bash
cm platform list --from <platform-records-folder>
cm platform list --from <platform-records-folder> --kind fielded
```

Options:

- `--from <platform-records-folder>`: the folder of the CMDB-kit records.
- `--kind fielded` or `--kind lab`: lists one kind alone.

Exit codes:

- 0: the list is printed.
- 2: the folder is absent, the settings file lacks the Platform Section, or a record file is not a list.

### `cm platform show <platform-baseline>`

Shows one platform baseline: its kind, its state, its version, its install procedures, its members, and its approval.

PowerShell:

```powershell
cm platform show <platform-baseline> --from <platform-records-folder>
```

Git Bash:

```bash
cm platform show <platform-baseline> --from <platform-records-folder>
```

Options:

- `--from <platform-records-folder>`: the folder of the CMDB-kit records.

Exit codes:

- 0: the baseline is shown.
- 2: the Name is of no platform baseline, the folder is absent, or the settings file lacks the Platform Section.
