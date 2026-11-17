# Commands

The module's commands, each with its options and exit codes. Each command also takes the options `cm` takes before a module, such as `--workspace` and `--json`.

## Module Commands

### `cm platform list`

Lists each platform baseline, a row for each. The Baseline List section of Platform Baselines gives what a row shows.

PowerShell:

```powershell
cm platform list --from <records-folder>
cm platform list --from <records-folder> --kind fielded
```

Git Bash:

```bash
cm platform list --from <records-folder>
cm platform list --from <records-folder> --kind fielded
```

Options:

- `--from <records-folder>`: the folder of the CMDB-kit records.
- `--kind fielded` or `--kind lab`: lists one kind alone.

Exit codes:

- 0: the list is printed.
- 2: the folder is absent, the settings file lacks the Platform Section, or a record file is not a list.

### `cm platform show <platform-baseline>`

Shows one platform baseline: its kind, its state, its version, its install procedures, its members, and its approval.

PowerShell:

```powershell
cm platform show <platform-baseline> --from <records-folder>
```

Git Bash:

```bash
cm platform show <platform-baseline> --from <records-folder>
```

Options:

- `--from <records-folder>`: the folder of the CMDB-kit records.

Exit codes:

- 0: the baseline is shown.
- 2: the Name is of no platform baseline, the folder is absent, or the settings file lacks the Platform Section.

## Placeholders

| Placeholder | Value |
| --- | --- |
| `<records-folder>` | The folder of the platform's CMDB-kit records |
| `<platform-baseline>` | A platform baseline's Name |
| `<platform-repository>` | The platform repository's name on the server |
| `<project>` | The project on the server that has the platform repository |
| `<integration-branch>` | The platform repository's integration branch |
| `<data-folder>` | The folder of the records, from the top of the platform repository |
| `<fielded-system>` | The Name of the fielded platform's System record |
| `<lab-system>` | The Name of the lab's System record |
| `<program-ccb>` | The program office's change board |
| `<chief-engineer>` | The program office's chief engineer |
| `<issm>` | The lab's information system security manager |
| `<isso>` | The lab's information system security officer |
| `<package-wheel-folder>` | The folder of the package's wheel |
| `<kit-repository>` | Your copy of cm-kit's repository |
| `<kit-env>` | cm-kit's environment |
| `<wheel-folder>` | cm-kit's wheel folder |
