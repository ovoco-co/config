# First Run

Take the kit from its repository to a checked branch on this one page. A person trying the kit for the first time does this on one computer, against an Azure DevOps Server project they can read. To set the system up for real, follow the Setup pages of [Administration](../Administration.md) in its place. The run reads the server and changes no work item, branch, or pull request on it. The pages for the single tasks, listed on [Tasks](../Tasks.md), explain the same steps in more depth.

## Prerequisites

- A copy of the kit's repository on the computer.
- Python 3.12 or later on the computer.
- A way for the wheel build to get `setuptools`, which is an internet connection or a package index of your own. For such an index, add `--index-url` and its address to the build command, as [Build The Kit Wheel Folder](Build-The-Kit-Wheel-Folder.md) shows.
- A project on Azure DevOps Server with a Feature or a Bug in it, and a repository with a branch that pull requests complete into. This manual calls that branch the integration branch.
- A personal access token for the server with the scopes Work Items (Read) and Code (Read). You make a token on the server, under your user settings, on the Personal access tokens page.
- A note of the values you type, so you can reuse them in later steps.

## Placeholders

A value in angle brackets stands for a value of your own. Type your value in its place, without the brackets.

| Placeholder | Value to type |
| --- | --- |
| `<kit-repository>` | The folder your copy of the kit's repository is in |
| `<kit-env>` | A folder for the kit's install to be made in, such as `kit-env` in your home folder |
| `<workspace-folder>` | A folder for the kit's files to be made in, such as `cm-workspace` in your home folder |
| `<collection>` | The address of the collection on the server, such as `https://<server>/DefaultCollection` |
| `<project>` | The name of the project |
| `<repository>` | The name of the repository |
| `<integration-branch>` | The name of the integration branch |
| `<token>` | The text of your personal access token |

## Steps

### Go To The Kit's Repository

Go to the kit's repository.

PowerShell:

```powershell
cd <kit-repository>
```

Bash:

```bash
cd <kit-repository>
```

### Build The Wheel

Build the wheel, which is the one file the kit installs from.

PowerShell:

```powershell
py -m pip wheel . --no-deps --wheel-dir dist
```

Bash:

```bash
python3 -m pip wheel . --no-deps --wheel-dir dist
```

The output has the line `Successfully built cm-kit` at or near its end.

### Make A Virtual Environment

Make a virtual environment for the kit. This is a folder with its own copy of Python.

PowerShell:

```powershell
py -m venv <kit-env>
```

Bash:

```bash
python3 -m venv <kit-env>
```

### Install The Wheel

Install the wheel into the environment.

PowerShell:

```powershell
<kit-env>\Scripts\pip install --no-index --find-links dist cm-kit
```

Bash:

```bash
<kit-env>/bin/pip install --no-index --find-links dist cm-kit
```

The output has the line `Successfully installed cm-kit-` followed by the version, at or near its end.

### Activate The Environment

Activate the environment, so this terminal finds the `cm` command.

PowerShell:

```powershell
<kit-env>\Scripts\Activate.ps1
```

Bash:

```bash
source <kit-env>/bin/activate
```

The prompt gains the environment's name in brackets.

### Start The Workspace

Make the workspace folder, write the settings file in it, and create the store, which is the database the kit keeps what it reads in. Replace the values in angle brackets. `<workspace-name>` and `<network>` are the team's workspace name and network, as [Set Up The Settings File](Set-Up-The-Settings-File.md) explains them, or any names for a trial. Where this folder is to become the team's workspace, add `--token-variable <token-variable>` where your token is in a variable other than `CM_TOKEN`. That page's command then finds the folder started and leaves each file as it is.

PowerShell:

```powershell
cm --workspace <workspace-folder> record start --name <workspace-name> --network <network> --collection <collection> --project <project> --repository <repository> --integration-branch <integration-branch>
```

Bash:

```bash
cm --workspace <workspace-folder> record start --name <workspace-name> --network <network> --collection <collection> --project <project> --repository <repository> --integration-branch <integration-branch>
```

The kit prints `Made` and the folder, `Wrote settings.toml`, and `Created record.db` followed by the count of record types.

### Go Into The Workspace Folder

Go into the workspace folder.

PowerShell:

```powershell
cd <workspace-folder>
```

Bash:

```bash
cd <workspace-folder>
```

### Set The Token

Put your token in the `CM_TOKEN` environment variable, or in the variable you gave after `--token-variable`.

PowerShell:

```powershell
$env:<token-variable> = "<token>"
```

Bash:

```bash
export <token-variable>=<token>
```

### Load The Work Items

Load the project's work items.

PowerShell:

```powershell
cm record load work-items
```

Bash:

```bash
cm record load work-items
```

The kit prints a report like this one. The `Read` line counts the work items by type. The `New` line counts rows, and a work item has one row for each of its revisions, so that count is the larger.

```text
Load work-items, 2026-10-11T17:07:10Z to 2026-10-11T17:07:10Z
Read: Feature 6, User Story 1, Bug 2
New: work_item 38, work_item_state 13
Parents absent from the store: none
Absent from the server: none
```

### Load The Code

Load the commits on the integration branch and the pull requests into it.

PowerShell:

```powershell
cm record load code
```

Bash:

```bash
cm record load code
```

The kit prints a report whose `Read` line counts the commits and the pull requests.

### List The Branch

List the branch.

PowerShell:

```powershell
cm change list
```

Bash:

```bash
cm change list
```

The kit prints a table with one row for a commit, newest first.

## Check

The table from List The Branch has these columns. A wide table wraps in a narrow terminal, so widen the terminal or add `--json` after `cm`.

| Column | Contents |
| --- | --- |
| `Commit`, `Author`, `Date` | The commit, its author, and its date |
| `Pull request` | The id of the completed pull request that brought the commit |
| `Change`, `Type`, `Title`, `State` | The Feature or Bug the pull request leads to, and its state |
| `Approved by`, `Approved at` | Who moved the change to the approved state, and when |
| `Status` | The kit's verdict on the commit |

A commit reads `authorized` when a completed pull request brought it and that pull request is linked to a Feature or Bug that was moved into the `Approved` state. The approval stands after the change moves on to a later state. The other statuses say what is missing, and [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) explains each with its fix. The command exits 1 while a row needs a person, which is usual on a first run, since the commit that started the repository reads `unauthorized`.

A project whose work items use another state name for approval shows `unapproved` on its rows. Name that state on an `approved_state` line, as [Settings File](../Reference/Settings-File.md) shows, and run `cm change list` again.

## Next Tasks

| Task | Page |
| --- | --- |
| Bring customer change requests in as Features | [Convert A Change Request Export](Convert-A-Change-Request-Export.md) |
| Have a build link pull requests to their changes | [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) |
| Stop a build whose commit has no approved change | [Add The Deployment Gate To A Pipeline](Add-The-Deployment-Gate-To-A-Pipeline.md) |

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `cm: command not found`, or `cm is not recognized` in PowerShell | The environment is inactive in this terminal | Run the activate command from the steps again |
| PowerShell refuses to run `Activate.ps1` | The computer's execution policy blocks scripts | Run the kit by its full path, `<kit-env>\Scripts\cm`, in place of `cm` |
| `No settings file` | The terminal is in another folder than the workspace folder | Go to the workspace folder |
| `is not valid TOML`, then the fault and its line | A value lacks a quotation mark, or a section name lacks a bracket | Correct the line the message names |
| `Environment variable CM_TOKEN is not set` | This terminal has no token | Set the variable, as in the steps |
| `refused the credential (401)`, or `(403)` | The token is wrong, has expired, or lacks a scope | Make a token with the scopes under Prerequisites |
| `Could not reach`, then the address | The server is down, or the `collection` line is wrong | Open the address in a browser, and correct the line |
| `Could not reach`, then the address and `certificate verify failed` | The server's certificate comes from an authority this computer does not trust | Have that authority's certificate added to the computer's trusted certificates |
| `answered 404`, then an address | The collection name or the project name in the settings file is wrong | Correct the `collection` line or the `project` line |
| `Settings file work_tracking.collection has to be a web address`, or `still has its angle brackets` | The `collection` line lacks `http://` or `https://`, has a space, or still has a placeholder in it | Write the address as the browser shows it |
