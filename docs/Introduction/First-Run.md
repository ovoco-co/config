# First Run

Take the kit from its repository to the status of each commit on one repository's integration branch, on this one page. The configuration management lead does this on one computer, against an Azure DevOps Server project they can read. The pages of [Installation](../Installation.md) set up the whole system, with each repository, the workspace, and the build agent. The run reads the server and leaves its work items, branches, and pull requests as they are. The pages for the single tasks, listed on [User Guide](../User-Guide.md), explain the same steps in more depth.

## Before You Begin

- A copy of the kit's repository on the computer.
- Python 3.12 or later on the computer. `py --version` shows the version.
- A way for the wheel build to get `setuptools`, which is an internet connection or a package index of your own. For such an index, see Package Index under Kit Install.
- A project on Azure DevOps Server with a Feature or a Bug in it, and a repository with a branch that pull requests complete into. This manual calls that branch the integration branch.
- A personal access token for the server with the scopes Work Items (Read) and Code (Read). You make a token on the server, under your user settings, on the Personal access tokens page.
- A note of the values you type, so you can use them again in later commands.

## Values

A value in angle brackets stands for a value of your own. Replace the placeholder and its angle brackets with your value.

| Placeholder | Value to type |
| --- | --- |
| `<kit-repository>` | The folder your copy of the kit's repository is in |
| `<kit-env>` | The full path of a new folder for the kit's install, such as a folder `kit-env` in your home folder |
| `<workspace-folder>` | The full path of a new folder for the kit's files, such as a folder `cm-workspace` in your home folder |
| `<collection>` | The address of the collection on the server, such as `https://<server>/DefaultCollection` |
| `<project>` | The name of the project |
| `<repository>` | The name of the repository |
| `<integration-branch>` | The name of the integration branch |
| `<token>` | The text of your personal access token |
| `<index-url>` | The address of your own package index, where the computer has no internet connection |

## Kit Install

### Wheels

Go to the kit's repository.

PowerShell:

```powershell
cd <kit-repository>
```

Git Bash:

```bash
cd <kit-repository>
```

Build the kit's wheel and the wheel of `kit-core`, the core the kits share. The kit installs from them.

PowerShell:

```powershell
py -m pip wheel . --no-deps --wheel-dir dist
py -m pip wheel .\core --no-deps --wheel-dir dist
```

Git Bash:

```bash
py -m pip wheel . --no-deps --wheel-dir dist
py -m pip wheel ./core --no-deps --wheel-dir dist
```

The output has the lines `Successfully built cm-kit` and `Successfully built kit-core`.

### Package Index

Add `--index-url <index-url>` to each `pip` command on this page when you use a package index of your own. Leave it out when the computer has an internet connection. The build commands then read like this.

PowerShell:

```powershell
py -m pip wheel . --no-deps --wheel-dir dist --index-url <index-url>
py -m pip wheel .\core --no-deps --wheel-dir dist --index-url <index-url>
```

Git Bash:

```bash
py -m pip wheel . --no-deps --wheel-dir dist --index-url <index-url>
py -m pip wheel ./core --no-deps --wheel-dir dist --index-url <index-url>
```

### Environment

Make a virtual environment for the kit. This is a folder with its own copy of Python.

PowerShell:

```powershell
py -m venv <kit-env>
```

Git Bash:

```bash
py -m venv <kit-env>
```

Install the wheel into the environment. Add `--index-url <index-url>` here too when you use your own package index.

PowerShell:

```powershell
<kit-env>\Scripts\pip install --find-links dist cm-kit
```

Git Bash:

```bash
<kit-env>/Scripts/pip install --find-links dist cm-kit
```

Pip takes the kit's two wheels from `dist`, and the SQL Server drivers they need from the package index. The output has the line `Successfully installed cm-kit-` followed by the version, at or near its end.

### Command

Give this terminal the `cm` command, which runs the kit from its environment by its full path. To have `cm` in each PowerShell window you open, add the `function` line to the file `$PROFILE` names. In Git Bash, add the `cm()` line to `~/.bashrc`. See Kit Commands on [Kits](../Installation/Kits.md).

PowerShell:

```powershell
function cm { & '<kit-env>\Scripts\cm.exe' @args }
cm --version
```

Git Bash:

```bash
cm() { "<kit-env>/Scripts/cm.exe" "$@"; }
cm --version
```

`cm --version` shows the version installed.

## Workspace

Make the workspace folder, write the settings file in it, and create the store, which is the database the kit keeps what it reads in. Replace the values in angle brackets. The workspace takes the folder's name and the network `local`, and its token's name is `CM_TOKEN`, which this page uses. A team's workspace gives its own name, network, and token name. See [Workspaces](../Installation/Workspaces.md).

PowerShell:

```powershell
cm --workspace <workspace-folder> record start --collection <collection> --project <project> --repository <repository> --integration-branch <integration-branch>
```

Git Bash:

```bash
cm --workspace <workspace-folder> record start --collection <collection> --project <project> --repository <repository> --integration-branch <integration-branch>
```

The kit shows `Made` and the folder, then `Wrote settings.toml` with each line it wrote and where its value came from. Then it shows `Created record.db` and the command that fills the manual, which this page does not need. It also writes `workspace.toml`, the workspace's pin. See Workspace Pin on [Workspaces](../Installation/Workspaces.md).

Go into the workspace folder.

PowerShell:

```powershell
cd <workspace-folder>
```

Git Bash:

```bash
cd <workspace-folder>
```

Keep your token in Credential Manager, where the kit reads it, under the name `CM_TOKEN`. The command asks for the token: paste it and press Enter.

PowerShell:

```powershell
cmdkey /generic:cm-kit/CM_TOKEN /user:CM_TOKEN /pass
```

Git Bash:

```bash
MSYS_NO_PATHCONV=1 cmdkey /generic:cm-kit/CM_TOKEN /user:CM_TOKEN /pass
```

It shows `CMDKEY: Credential added successfully.`

## Loads

Load the project's work items.

PowerShell:

```powershell
cm record load work-items
```

Git Bash:

```bash
cm record load work-items
```

The kit shows a report like this one. The `Read` line counts the work items by type. The `New` line counts rows, and a work item has one row for each of its revisions, so that count is the larger.

```text
Load work-items, 2026-10-11T17:07:10Z to 2026-10-11T17:07:10Z
Read: Feature 6, User Story 1, Bug 2
New: work_item 38, work_item_state 13
Parents absent from the store: none
Absent from the server: none
```

Load the commits on the integration branch and the pull requests into it.

PowerShell:

```powershell
cm record load code
```

Git Bash:

```bash
cm record load code
```

The kit shows a report like this one. The `Read` line counts the commits on the integration branch and the pull requests completed into it. The `New` line counts the rows written, such as the links from pull requests to work items and to commits.

```text
Load code, 2026-10-11T17:08:02Z to 2026-10-11T17:08:05Z
Read: commit 14, pull_request 5
New: commit 14, pull_request 5, pull_request_work_item 5, pull_request_vote 5, pull_request_commit 13
Parents absent from the store: none
Absent from the server: none
```

## Branch List

List the branch.

PowerShell:

```powershell
cm change list
```

Git Bash:

```bash
cm change list
```

The kit shows a table with one row for each commit, newest first.

The branch list has these columns. A wide table wraps in a narrow terminal, so widen the terminal or add `--json` after `cm`.

| Column | Contents |
| --- | --- |
| `Commit`, `Author`, `Date` | The commit, its author, and its date |
| `Pull request` | The id of the completed pull request that brought the commit |
| `Change`, `Type`, `Title`, `State` | The Feature or Bug the pull request leads to, and its state |
| `Approved by`, `Approved at` | Who moved the change to the approved state, and when |
| `Status` | The kit's verdict on the commit |

A commit reads `authorized` when a completed pull request brought it and that pull request is linked to a Feature or Bug that was moved into the `Approved` state. The approval stands after the change moves on to a later state. The other statuses say what is missing, and Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md) explains each with its fix. The command exits 1 while a row needs a person, which is usual on a first run, since the commit that started the repository reads `unauthorized`.

A project whose work items use another state name for approval shows `unapproved` on its rows. Name that state on an `approved_state` line in the `[work_tracking]` section of `settings.toml` in the workspace folder, such as `approved_state = "Accepted"`, and run `cm change list` again. See Work Tracking Section on [Settings File](../Reference/Settings-File.md).

## Next Tasks

| Task | Page |
| --- | --- |
| Bring customer change requests in as Features | Change Request Export on [Change Requests](../User-Guide/cm-kit/Change-Requests.md) |
| Have a build link pull requests to their changes | [Pipelines](../Configuration/Pipelines.md) |
| Stop the build of a commit that reads other than `authorized` | [Pipelines](../Configuration/Pipelines.md) |

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `cm: command not found`, or `cm is not recognized` in PowerShell | This terminal lacks the `cm` command | Run the line that gives it, under Kit Install, again |
| `No settings file` | The terminal is in another folder than the workspace folder | Go to the workspace folder |
| `is not valid TOML`, then the fault and its line | A value lacks a quotation mark, or a section name lacks a bracket | Correct the line the message names |
| `CM_TOKEN is not set, and Credential Manager has no cm-kit/CM_TOKEN` | Credential Manager has no token for your account, and the terminal has no variable | Store the token. See Stored Token on [Tokens](../Installation/Tokens.md). |
| `refused the credential (401)`, or `(403)` | The token is wrong, expired, or lacks a scope | Make a token with the scopes Before You Begin names |
| `Could not reach`, then the address | The server is down, or the `collection` line is wrong | Open the address in a browser, and correct the line |
| `Could not reach`, then the address and `certificate verify failed` | The server's certificate comes from an authority this computer does not trust | Have that authority's certificate added to the computer's trusted certificates |
| `answered 404`, then an address | The collection name or the project name in the settings file is wrong | Correct the `collection` line or the `project` line |
| `Settings file work_tracking.collection has to be a web address`, or `still has its angle brackets` | The `collection` line lacks `http://` or `https://`, has a space, or still has a placeholder in it | Write the address as the browser shows it |
