# Commands

The module's commands, each with its options and exit codes. Each command also takes the options `cm` takes before a module, such as `--workspace` and `--json`. Each reads the platform's Baselines from the CM database, which the `warehouse` section of the settings names.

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
