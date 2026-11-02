# Set Up ATC On Your Workstation

Install ATC in your own clone of a repository, and install the check that runs before each commit. A developer does this once for a clone. The setup goes into a clone of the repository you work in, the one with `atc_config.yaml` at its top, and not into the repository of your additions. After it, Git runs ATC on your requirement files, test cases, test procedures, and trace comments each time you commit, and refuses a commit that has a mistake in one of them. The pull request build runs the same checks, so this setup saves you a failed build. [Write The ATC Files For A Change](Write-The-ATC-Files-For-A-Change.md) is the page for the work itself, and [Fix A Refused Commit Or A Failed ATC Run](Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md) lists the messages.

The install itself is the one [Install ATC With The Additions](Install-ATC-With-The-Additions.md) gives under Install. The steps below put it in your clone and add what a developer needs beside it.

## Commit Check Tools

`atc-lab` takes the same arguments as `atc`. It makes its own checks first, then starts ATC. It stops before ATC starts when the installed ATC is not your build, when Git is not on the path, when the pipeline id is not a whole number, when a test procedure has a tag with no value, or when a report filter does not parse. [Fix A Refused Commit Or A Failed ATC Run](Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md) has its messages.

A plugin is ATC's word for a part of ATC that reads one format of file or writes one report. The repository's `atc_config.yaml` lists the plugins the repository uses, and ATC's messages name them, as in `no plugins configured`.

`pre-commit` is the tool Git starts before each commit, which runs the checks. The install puts it in the environment with ATC.

## Prerequisites

- Git on your computer, and a clone of the repository with an `atc_config.yaml` file at its top. `<clone-folder>` is the clone's folder. The clone is your own, in a folder of its own, since the setup writes the `.atc` folder and the commit hook into the clone and your checkout changes its branch. Use no clone the kit reads, such as the one the settings file's `clone` line names. On Windows, [Set Up A Windows Computer](Set-Up-A-Windows-Computer.md) installs Python and Git and makes the clone. On Linux, [Server Connection Faults](../Reference/Server-Connection-Faults.md) has the clone command under Token For Git.
- The branch your work goes on, checked out. [Developer Guide](../Overviews/Developer-Guide.md) says under Branch Checkout how you learn its name, and gives the commands.
- A terminal at the top of the clone: PowerShell on Windows, Bash on Linux. In WSL, keep the clone in your Linux home folder, such as `~/projects`, and not under `/mnt/c`.
- The wheel folder on your computer or on a drive it reaches, made for your computer's system and Python version. `<atc-wheel-folder>` is that folder. The pipeline engineer makes it and gives you the path, or you make it yourself, as [Install ATC With The Additions](Install-ATC-With-The-Additions.md) gives under Make The Wheel Folder.

## Steps

### Install ATC In The Clone

Install ATC into a folder named `.atc` at the top of the clone. Go to the clone, then follow the whole Install part of [Install ATC With The Additions](Install-ATC-With-The-Additions.md). Where that page writes `<atc-env>`, use `.atc`, and run its commands from the top of the clone.

PowerShell:

```powershell
cd <clone-folder>
```

Bash:

```bash
cd <clone-folder>
```

Then check the install in the same terminal.

PowerShell:

```powershell
atc-lab version
```

Bash:

```bash
atc-lab version
```

It prints the letters ATC and the version drawn large, then a line that ends with `ATC Version: <atc-build>`, the version of your build.

### Keep The Environment Out Of Git

Keep the environment out of Git. Open `.gitignore` at the top of the clone. Where it has the line `.atc/`, go on to Keep The Path In Later Terminals. Where it lacks the line, add it with this command. Where it also lacks the line `atc_output/`, add that line the same way, since ATC writes its output to that folder.

PowerShell:

```powershell
Add-Content .gitignore ".atc/"
```

Bash:

```bash
echo ".atc/" >> .gitignore
```

The command prints no line. `git status --short` then lists `.gitignore` as changed. Commit the file with your next change, so the other clones get the line.

### Keep The Path In Later Terminals

Keep the environment at the front of the path in each terminal you open later. This command writes `.atc\Scripts` on Windows, or `.atc/bin` on Linux, to the front of your account's path, so each terminal you open after it has the folder, and so does a program you start outside the terminal, such as Visual Studio. Run it from the top of the clone, since it reads the folder you are in.

PowerShell:

```powershell
[Environment]::SetEnvironmentVariable('Path', "$PWD\.atc\Scripts;" + [Environment]::GetEnvironmentVariable('Path', 'User'), 'User')
```

Bash:

```bash
echo "export PATH=\"$PWD/.atc/bin:\$PATH\"" >> ~/.bashrc
```

The command prints no line. It leaves the terminal you are in as it was, where the Install part already put the folder at the front. Restart Visual Studio where you commit from it.

### Make The Hook File

Look for the file `.pre-commit-config.yaml` at the top of the clone. Where the repository has it, open it and check that each entry under `repos` reads `repo: local`, and each hook under it `language: system`. Such a hook runs `atc-lab` from your environment and downloads no file. A hook from another repository, such as ATC's own hooks, clones that repository at the first commit and needs a network that reaches it, so on a network with no internet, have the file replaced by one written as below, by a pull request. Where each entry is local, go on to Install The Commit Check. Where it has none, you are the first developer to set up the check in this repository, and you make the file.

First see which types of file your repository has. Open `atc_config.yaml` and read the names under `adaption`. The file you make has one entry for each of these names that is there.

| Name under `adaption` | Entry |
| --- | --- |
| `requirements` | `validate requirements` |
| `test_cases` | `validate test cases` |
| `test_procedures` | `validate test procedures` |
| `source_code` | `validate source code traces` |
| `design_elements` | `validate design elements` |
| `manual_verifications` | `validate manual verifications` |
| `code_coverage_by_analysis` | `validate code coverage by analysis` |
| `interface_control_documents` | `validate interface control documents` |

Then make the file with these lines, and leave out the entry of each name that `atc_config.yaml` lacks. An entry is the lines from `- id` down to `always_run`. Its `entry` line ends with the name from the table. Commit the file with your next change, so each later clone has it.

```yaml
repos:
  - repo: local
    hooks:
      - id: atc-validate-requirements
        name: validate requirements
        entry: atc-lab -c atc_config.yaml -p 1 adapt --artifact_type requirements
        language: system
        pass_filenames: false
        always_run: true
      - id: atc-validate-test-cases
        name: validate test cases
        entry: atc-lab -c atc_config.yaml -p 1 adapt --artifact_type test_cases
        language: system
        pass_filenames: false
        always_run: true
      - id: atc-validate-test-procedures
        name: validate test procedures
        entry: atc-lab -c atc_config.yaml -p 1 adapt --artifact_type test_procedures
        language: system
        pass_filenames: false
        always_run: true
      - id: atc-validate-source-code
        name: validate source code traces
        entry: atc-lab -c atc_config.yaml -p 1 adapt --artifact_type source_code
        language: system
        pass_filenames: false
        always_run: true
      - id: atc-validate-design-elements
        name: validate design elements
        entry: atc-lab -c atc_config.yaml -p 1 adapt --artifact_type design_elements
        language: system
        pass_filenames: false
        always_run: true
      - id: atc-validate-manual-verifications
        name: validate manual verifications
        entry: atc-lab -c atc_config.yaml -p 1 adapt --artifact_type manual_verifications
        language: system
        pass_filenames: false
        always_run: true
      - id: atc-validate-coverage-by-analysis
        name: validate code coverage by analysis
        entry: atc-lab -c atc_config.yaml -p 1 adapt --artifact_type code_coverage_by_analysis
        language: system
        pass_filenames: false
        always_run: true
      - id: atc-validate-interface-control-documents
        name: validate interface control documents
        entry: atc-lab -c atc_config.yaml -p 1 adapt --artifact_type interface_control_documents
        language: system
        pass_filenames: false
        always_run: true
```

An entry for a name that `atc_config.yaml` lacks checks no file. ATC reads no file for that type and exits 0, so the check prints `Passed` all the same. `test_results` and `code_coverage` under `adaption` get no entry, since a build writes those files.

### Install The Commit Check

Install the check in the clone. Git calls a program it runs before a commit a hook, and this command writes that hook.

PowerShell:

```powershell
pre-commit install
```

Bash:

```bash
pre-commit install
```

It prints `pre-commit installed at .git\hooks\pre-commit` on Windows and `pre-commit installed at .git/hooks/pre-commit` on Linux.

### Run The Checks Once

Run the checks once without a commit.

PowerShell:

```powershell
pre-commit run --all-files
```

Bash:

```bash
pre-commit run --all-files
```

It prints one line for each entry of the file, in the file's order, so count the lines against the entries. In a repository whose files are right, each line ends in `Passed`, and the command exits 0. A file with each entry that Make The Hook File shows gives these lines, and a file with fewer entries gives fewer.

```text
validate requirements....................................................Passed
validate test cases......................................................Passed
validate test procedures.................................................Passed
validate source code traces..............................................Passed
validate design elements.................................................Passed
validate manual verifications............................................Passed
validate code coverage by analysis.......................................Passed
validate interface control documents.....................................Passed
```

## Hook Configuration

The file `.pre-commit-config.yaml` is a file of the repository. Once a developer has committed it, each clone has the same checks. A repository that ATC was added to can still lack the file, and the first developer to set up the check makes it, as Make The Hook File shows.

Each entry is one check. Its `entry` line is the command the check runs, which is `atc-lab adapt` for one type of file. ATC's word for reading one type of file and checking it is adapt. `language: system` makes `pre-commit` run the `atc-lab` on your computer, so it downloads no package. `always_run: true` and `pass_filenames: false` make each check read the whole repository on each commit, because ATC checks a file against the others. `pre-commit run --all-files` reads the files as they are in your folder.

The checks run with no `PYTHONPATH` set, also in a repository whose `atc_config.yaml` names report plugins of its own, since `adapt` loads no report plugin. The `validate` and `post_build` commands need the variable, as [Fix A Refused Commit Or A Failed ATC Run](Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md) says under Build Checks.

The `id` and the `name` are yours to word. The `id` is the name you give `pre-commit run` to run one check, and the `name` is the text at the start of the check's line. The text after `--artifact_type` is ATC's name for the type, which [ATC Artifacts](../Reference/ATC-Artifacts.md) lists under File Types with what each type is.

When your repository gets a type of file it did not have, such as its first design element, add the type's entry to the hook file in the change that adds the type to `atc_config.yaml`. For a type that `atc_config.yaml` lacks, ATC prints `There appear to be no plugins configured for` and the type's name, and exits 0.

## Check

Prove that the check refuses a bad commit. `<requirement-file>` is the path of a requirement file in your repository, which is a file whose name ends in `.req.md`.

Open `<requirement-file>` in an editor, delete one line that starts with `` - `Verification Method` ``, and save the file. Then stage the file and commit. Where `.gitignore` or `.pre-commit-config.yaml` changed in the setup and is not staged yet, name it in the same `git add`, so that each change in your folder is staged. The paragraphs after the output say what `pre-commit` does with a change you did not stage.

PowerShell:

```powershell
git add <requirement-file>
git commit -m "Try the commit check"
```

Bash:

```bash
git add <requirement-file>
git commit -m "Try the commit check"
```

Git prints the check that failed, then ATC's lines, and makes no commit. The lines that matter are these. ATC prints the date and the time before each of its lines, and the whole path of your file. It also prints lines marked `DEBUG` and many marked `INFO`, which report no fault. The requirement it names is the one whose line you deleted.

```text
validate requirements....................................................Failed
- hook id: atc-validate-requirements
- exit code: 1

ERROR: Validation Error(s) in Requirements File at <requirement-file>:
ERROR:   - Requirement CR1001-HLR-1 => ATCVR-REQ-0011: Missing or Invalid Verification Method.
ERROR:   - Requirement CR1001-HLR-1 => ATCVR-REQ-0012: Missing Verification Method Rationale.
CRITICAL: One or more plugins had validation failures that were not skipped. Exiting.

validate test cases......................................................Passed
validate test procedures.................................................Passed
validate source code traces..............................................Passed
```

Your output has a line for each other entry of your hook file too, under these.

`git commit` exits 1, and `git log` shows no commit named `Try the commit check`. Your change is still staged.

The checks read what you staged. Where your folder also has changes you did not stage, `pre-commit` sets them aside while the checks run and puts them back after. It prints `[WARNING] Unstaged files detected.` and `[INFO] Stashing unstaged files to`, then a file's path, above the checks. Below them it prints `[INFO] Restored changes from` and the same path. The file is a patch with your changes in it. `pre-commit` writes it to the folder `.cache\pre-commit` in your home folder on Windows, and `.cache/pre-commit` in your home folder on Linux. `git status --short` then lists the files you had not staged as it did before the commit.

Where `pre-commit` prints `[WARNING] Stashed changes conflicted with hook auto-fixes... Rolling back fixes...` in place of `Restored changes from`, it could not read the patch file back, and its `pre-commit.log` in the same folder reads `can't open patch`. The changes you did not stage are then gone from your folder. Make them again, the `.gitignore` line of the setup among them. The Failures table has the row. Staging each changed file before a commit, as the start of this section says, keeps the changes out of the stash.

Once `pre-commit` has printed `Restored changes from`, it reads the patch file no more. Where the folder still has files whose names start with `patch`, you can delete them. Leave the folder's other files, which `pre-commit` uses.

Put the requirement file back as it was.

PowerShell:

```powershell
git restore --staged --worktree <requirement-file>
```

Bash:

```bash
git restore --staged --worktree <requirement-file>
```

`git status --short` does not list the file. Your next commit prints `Passed` for each check, and Git records it.

## After A Restart

The Install part of [Install ATC With The Additions](Install-ATC-With-The-Additions.md) puts the environment at the front of the path for its own terminal alone. After a restart, or in a terminal you open later, go to the clone and run these commands, unless you ran the command under Keep The Path In Later Terminals on that computer. In PowerShell, also set `PYTHONUTF8`, so that `validate` can print the check mark in its summary.

PowerShell:

```powershell
cd <clone-folder>
$env:Path = "$PWD\.atc\Scripts;" + $env:Path
$env:PYTHONUTF8 = '1'
atc-lab version
```

Bash:

```bash
cd <clone-folder>
export PATH="$PWD/.atc/bin:$PATH"
atc-lab version
```

The last line ends with `ATC Version:` and your `<atc-build>`. Where `atc-lab` is not found, or the version is the release's, install the environment again as Install ATC In The Clone gives.

## Untested

A commit from Visual Studio has not been run. To prove it, commit the same bad requirement from Visual Studio's Git Changes window and see where it shows the check's lines.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| A message of the install, from `pip` or `py` | The install did not finish | [Install ATC With The Additions](Install-ATC-With-The-Additions.md) lists its messages under Failures |
| `ModuleNotFoundError: No module named 'atc'`, under the `atc` program of another folder | Another environment's `atc` is ahead on the path | Put the environment's folder at the front of the path, as After A Restart gives |
| `atc-lab: command not found`, or `The term 'atc-lab' is not recognized` | The environment's folder is not on the path of this terminal | Run the commands under After A Restart |
| ``Executable `atc-lab` not found``, under each check of a commit | Git ran the hook in a terminal or a program whose path lacks the environment's folder | In a terminal, run the commands under After A Restart. For Visual Studio, run the command under Keep The Path In Later Terminals and restart Visual Studio |
| `git is not installed or not on the path` | `atc-lab` found no Git | Install Git, or open a terminal that has it |
| `.pre-commit-config.yaml is not a file` | You ran `pre-commit` outside the top of the clone, or the repository has no hook configuration | Go to the top of the clone, or make the file as Make The Hook File shows |
| `No .pre-commit-config.yaml file was found`, at a commit | The hook is installed and the branch you are on has no hook configuration | Make the file as Make The Hook File shows, or bring it from the integration branch |
| The commit in the Check section is recorded | The hook is not installed in this clone | Take the commit back with `git reset --soft HEAD~1`, put the file back as the Check section shows, and run `pre-commit install` |
| `[WARNING] Stashed changes conflicted with hook auto-fixes... Rolling back fixes...`, after a refused commit, and a change you did not stage is gone from your folder | `pre-commit` set the changes you did not stage aside in a patch file and could not read the file back when the checks ended | Make the changes again. Before the next commit, stage every changed file, so `pre-commit` sets none aside |
