# Gate Runs

Run a kit's gate on your clone before a change of yours merges. Each kit's repository has the gate, `check.py`. It runs the kit's checks one after another, as steps, and records the run. `py check.py --help` lists the steps. The developer who made the change runs it, on Windows, from the clone's folder, on a committed tree. After this page, the run is recorded and committed in the clone, and a passing run is the one the merge names.

## Before You Begin

The clone has its own Python environment in its `.venv` folder, with the kit and its development tools installed, as the kit's README says. Vale is on the path. Commit your change: the gate refuses a tree with uncommitted changes, names them, and leaves the folder as it was.

## Run

In the clone's folder:

PowerShell:

```powershell
cd <kit-repository>
py check.py
```

Git Bash:

```bash
cd <kit-repository>
py check.py
```

The gate shows `==` and the step's name, then `pass` or `FAIL`, for each step, with the log to read for a failure. The last line names the run's folder under `evidence/` and the result, `pass` or `fail`. The run commits that folder, whatever its result.

| Exit code | Meaning |
| --- | --- |
| 0 | Every step passed, and the run was recorded and committed |
| 1 | A step failed, and the run was recorded and committed as a failure |
| 2 | The gate refused before any step, for uncommitted changes, a clone that lacks `.venv`, or settings it cannot read, and left the folder as it was |

## One Step

To see one step's result while you work, run it alone. A step run alone is recorded nowhere.

PowerShell:

```powershell
py check.py --help
py check.py step lint
```

Git Bash:

```bash
py check.py --help
py check.py step lint
```

`--help` lists each step with the command it runs. `step lint` shows the lint's log, then `pass` or `FAIL`.

## Check

The gate's last line ends with `pass`, and the clone's last commit is the run's record.

PowerShell:

```powershell
git log -1 --format=%s
```

Git Bash:

```bash
git log -1 --format=%s
```

The line reads `Gate run`, the run's folder name, the branch, and `: pass`.

## Troubleshooting

Open the log a failed step names, under the run's folder in `evidence/`, fix the cause, commit, and run the gate again. The failed run stays committed, as the record that it ran.

| Message | Cause | Fix |
| --- | --- | --- |
| The gate names files and exits 2 | Those files changed after the last commit | Commit them, then run the gate again |
| `no Python environment at .venv` | The clone lacks `.venv` | Make the environment, as the kit's README says |
