# Commands

The module's commands, each with its options and exit codes. Each command also takes the options `cm` takes before a module, such as `--workspace` and `--json`. `cm platform list` and `cm platform show` read the platform's Baselines from the CM database, which the `warehouse` section of the settings names. `cm platform read` reads a workbook, and writes what it read into a folder.

## Module Commands

### `cm platform list`

Lists each platform baseline, a row for each. The Baseline List section of Platform Baselines gives what a row shows.

PowerShell:

```powershell
cm platform list
cm platform list --kind fielded
```

Git Bash:

```bash
cm platform list
cm platform list --kind fielded
```

Options:

- `--kind fielded` or `--kind lab`: lists one kind alone.

Exit codes:

- 0: the list is shown.
- 2: the settings file lacks the Platform Section or the `warehouse` section, or the CM database cannot be reached.

### `cm platform show <platform-baseline>`

Shows one platform baseline: its kind, its state, its version, its install procedures, its members, and its approval.

PowerShell:

```powershell
cm platform show <platform-baseline>
```

Git Bash:

```bash
cm platform show <platform-baseline>
```

Exit codes:

- 0: the baseline is shown.
- 2: the Name differs from the Name of each platform baseline, the settings file lacks the Platform Section or the `warehouse` section, or the CM database cannot be reached.

### `cm platform read software-list <workbook>`

Reads the platform team's software list into decision files for `cm cmdb records add`, and writes `questions.csv` beside them. It changes no store. The Software List page gives the steps.

PowerShell:

```powershell
cm platform read software-list <workbook> --dated <date> --out <folder>
```

Git Bash:

```bash
cm platform read software-list <workbook> --dated <date> --out <folder>
```

Options:

- `--dated <date>`: the list's date as YYYY-MM-DD, which names each Baseline. Required.
- `--out <folder>`: the folder for the files. It has no file in it. Required.

Exit codes:

- 0: the files are written.
- 2: the workbook is missing, it has no sheet whose name ends `COTS-GOTS List`, its heading row lacks a column the kit reads, the folder has a file in it, `--dated` is left out or is not a date, a sheet has no row that starts `Line #`, or the settings file lacks the Platform Section.

### `cm platform read media-log <workbook>`

Reads the platform team's media log into Transfer Media decision files for `cm cmdb records add`, and writes `questions.csv` beside them. It changes no store. The Media Log page gives the steps.

PowerShell:

```powershell
cm platform read media-log <workbook> --out <folder>
```

Git Bash:

```bash
cm platform read media-log <workbook> --out <folder>
```

Options:

- `--out <folder>`: the folder for the files. It has no file in it. Required.

Exit codes:

- 0: the files are written.
- 2: the workbook is missing, it has no sheet with the heading `Assigned Media Number`, a sheet lacks a column the kit reads, the folder has a file in it, or `--dated` is given.
