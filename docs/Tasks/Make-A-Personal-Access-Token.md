# Make A Personal Access Token

Make a personal access token on the work tracking server, give it to the kit, check that it works, and renew it when it expires. The work tracking server is Azure DevOps Server. A personal access token is a secret text the server issues to your account, which the kit sends in place of your password. A person who runs a kit command that reaches the server does this, and so does the pipeline engineer for the token a build uses. [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) says where a build's token goes.

## Prerequisites

- An account on the server that can open the project in a browser.
- The permissions on the server that the work needs. A token can do no more than the account that made it. [Server Requirements](../Reference/Server-Requirements.md) lists what the kit expects of the server.
- For the check, the kit installed and a workspace folder with its settings file. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) and [Set Up The Settings File](Set-Up-The-Settings-File.md) cover them.

## Scopes

A scope limits what a token can do. Choose the scopes for the commands you run, and no more. The server's page labels the second level of a scope with an ampersand, as `Read & write`.

| Work | Commands | Scopes |
| --- | --- | --- |
| Load the work items, or list a type's fields | `cm record load work-items`, `cm record fields` | Work Items (Read) |
| Load from the repository | `cm record load code`, `cm record load tags`, `cm record load files` | Code (Read) |
| Run the gate | `cm pipeline gate`, which runs both loads | Work Items (Read) and Code (Read) |
| Turn change requests into Features and branches | `cm intake create` | Work Items (Read and write) and Code (Read and write) |
| Link a pull request to its change, in a build or by hand | `cm pipeline link` | Work Items (Read and write) and Code (Read) |
| Check the branch policies | `cm pipeline policies` | Code (Read) and Build (Read) |
| Add the missing branch policies | `cm pipeline policies --write` | Code (Read and write) and Build (Read) |
| Make the pull request pipeline | `cm pipeline create` | Code (Read) and Build (Read and execute) |
| Set up the work item types, the groups, and the repository permissions | `cm project setup` | Work Items (Read and write), Project and Team (Read), Code (Read), Identity (Read and manage), and Security (Manage) |
| Audit a release's database design, where the clone lacks a commit | `cm release design-audit` | Code (Read) |

A dry run of one of these commands reads the server, so it needs the token too. [Commands](../Reference/Commands.md) has the same scopes by command. A command that reads the store or a file needs no token.

## Steps

### Open The Tokens Page

In a browser, open `<collection>/_usersSettings/tokens`, where `<collection>` is the address of the collection on the server. You reach the same page from a page of the project. Select the User settings icon at the top right, then Personal access tokens.

### Start A Token

Select New Token.

### Name The Token

Under Name, type what the token is for, such as `kit loads`. A name that says the use tells you later which token to renew.

### Choose The Expiration

Under Expiration, choose the day the token ends. Note that day where you will see it, since the server sends no warning to the kit.

### Show The Scopes

Under Scopes, select Custom defined. Select Show all scopes where the scope you need is not listed.

### Select The Scope Levels

Select the level of each scope the table above gives for your work, and leave the other scopes clear.

### Create The Token

Select Create. The server shows the token's text once. Copy it, and keep it where only you can read it. Close the dialog after you have set the variable under Set The Token Variable.

### Set The Token Variable

Put the token in the `CM_TOKEN` environment variable of the terminal you work in. `<token>` is the token's text. The kit reads the token from the variable and writes it to no file.

PowerShell:

```powershell
$env:<token-variable> = "<token>"
```

Bash:

```bash
export <token-variable>=<token>
```

The command prints no line. The variable lasts until you close the terminal.

### Check The Variable

Check that the terminal has the variable, without showing the token.

PowerShell:

```powershell
Test-Path Env:<token-variable>
```

Bash:

```bash
[ -n "$<token-variable>" ] && echo set
```

PowerShell prints `True`, and Bash prints `set`.

## Token For Your Account

A variable set in a terminal ends with the terminal. To have the token in each terminal you open, set it for your account.

On Windows, open the Start menu, type `environment`, and select Edit environment variables for your account. Under User variables select New, type `CM_TOKEN` as the variable name, paste the token as the variable value, and select OK twice. A PowerShell window or a Git Bash window you open afterward has the variable. A window that was open does not.

On Linux, put a line that reads `export CM_TOKEN=`, then the token, in a file that only your account can read. `<token-file>` is that file's path. Read the file in a terminal before you run the kit.

PowerShell:

```powershell
Test-Path Env:<token-variable>
```

Bash:

```bash
chmod 600 <token-file>
. <token-file>
```

On Windows the PowerShell command prints `True` in a window opened after you set the variable. On Linux the two commands print no line, and the check under Check The Variable then prints `set`.

Where the settings file has a `token_variable` line, the kit reads the variable that line names in place of `CM_TOKEN`. Set that variable.

## Check

Run a kit command that reads the server, with the terminal in the workspace folder.

For a token with the Work Items scope, list the fields of a work item type. `<work-item-type>` is a type the project has, such as `Feature`. This command needs no store.

PowerShell:

```powershell
cm record fields <work-item-type>
```

Bash:

```bash
cm record fields <work-item-type>
```

The kit prints a table with the heading `Field` and `Reference name`, and a row for each field of the type.

For a token with the Code scope, run the code load as a dry run. It needs the store that `cm record create` makes, and it leaves the store unchanged.

PowerShell:

```powershell
cm record load code --dry-run
```

Bash:

```bash
cm record load code --dry-run
```

The kit prints the load report. Its second line reads `Dry run: nothing written`, and its `Read` line counts the commits and the pull requests.

## Renewal

A token stops on the day you chose under Expiration. From then on a kit command prints `refused the credential (401)`, which is the same message a wrong token gets. The kit cannot tell you the cause, so look at the token's row on the Personal access tokens page, which shows the day it expires.

To renew, make a token with the same scopes, as under Steps, and set the variable again in each place the old one was set.

| Place | Action |
| --- | --- |
| A terminal | Set `CM_TOKEN` again |
| Your Windows account | Open Edit environment variables for your account, select `CM_TOKEN`, select Edit, and paste the token |
| `<token-file>` on Linux | Replace the token on its line |
| A pipeline | Open the pipeline, select Edit, then Variables, and replace the value of `cm-token` |

Then select the old token on the Personal access tokens page and select Revoke, so that a copy of it left in a file or a window is of no use.

## Untested

The steps from Open The Tokens Page to Create The Token, and the Windows dialog under Token For Your Account, have not been walked from this page. No command has run with a token of one scope alone, and none with an expired token. Making a token for each row of the scopes table, and running that row's commands with it, proves the scopes. Running a command with a token past its day proves the message under Renewal.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Environment variable CM_TOKEN is not set` | This terminal has no token, or it was open before you set the variable for your account | Set the variable, or open another terminal |
| `<collection> refused the credential (401)` | The token is wrong, has expired, or lacks a scope the command needs | Check that you pasted the whole token. Look at its expiration and its scopes on the Personal access tokens page, and make a token where one of them is short |
| `<collection> refused the credential (403)` | The token lacks a scope, or your account lacks the permission for what the command does | Compare the token's scopes with the table. Then ask the project administrator for the permission |
| `refused the credential (401)` from a command that worked yesterday | The token expired | Renew it, as under Renewal |
| New Token is absent from the page, or the page does not open | Your account cannot make tokens on this server | Ask the server's administrator |
| The token's text is gone and you did not copy it | The server shows the text once | Revoke that token and make another |
