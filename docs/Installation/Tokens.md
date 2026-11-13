# Tokens

Give the kits the credentials they sign in with. cm-kit signs in to Azure DevOps Server with a personal access token, a password the server makes for your account with the scopes you choose and a day it ends. CMDB-kit signs in to the CM database with Windows sign-in on Alpha, and on Bravo with a SQL login where the lab's SQL Server takes one. With either sign-in, a `certificate` line in a settings file has the kit encrypt the connection and check the SQL Server's certificate. See Server Certificate on [CM Database](../Configuration/CM-Database.md). The configuration management lead does this after [Accounts](Accounts.md), in each domain, on that domain's server. A token can do no more than the account that made it, and [Server Requirements](../Reference/Server-Requirements.md) lists what the kit expects of the server.

Make a token for one kind of work, with the scopes that work needs and no more, and set it in the terminal before that work. Server Project needs the widest token, and the loads and the reports the narrowest.

## Scopes

The server's page labels the second level of a scope with an ampersand, as `Read & write`.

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
| Record a release's bill of materials from the build | `cm release sbom` | Build (Read) |
| Audit a release's database design, where the clone lacks a commit | `cm release design-audit` | Code (Read) |

A dry run of one of these commands reads the server, so it needs the token too. A command that reads only the store or a file needs no token.

## Token

### Tokens Page

In a browser, open `<collection>/_usersSettings/tokens`, where `<collection>` is the address of the domain's collection. From a page of the project, the same page is under the User settings icon at the top right, then Personal access tokens.

### New Token

Select New Token. Under Name, type what the token is for, such as `kit setup` or `kit loads`, so you know later which one to renew. Under Expiration, choose the day the token ends, and note that day where you will see it, since the server sends the kit no warning. Under Scopes, select Custom defined, then Show all scopes, and select the levels the Scopes table gives for the work. Leave the other scopes clear. Select Create.

The server shows the token's text once. Copy it, and keep it where only you can read it. Close the dialog after you have set the variable.

### Token Variable

Put the token in the variable cm-kit reads, `CM_TOKEN` unless the settings file's `token_variable` line names another. `<token>` is the token's text. The kit reads the token from the variable and writes it to no file.

PowerShell:

```powershell
$env:<token-variable> = "<token>"
```

Bash:

```bash
export <token-variable>=<token>
```

The command prints no line. The variable lasts until you close the terminal.

## Token Check

### Variable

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

### Server

Run a command that reads the server, with the terminal in cm-kit's workspace. For a token with the Work Items scope, list the fields of the Feature type. This command needs no store.

PowerShell:

```powershell
cd <workspace-folder>
cm record fields Feature
```

Bash:

```bash
cd <workspace-folder>
cm record fields Feature
```

The kit prints a table with the headings `Field`, `Reference name`, and `Allowed values`, and a row for each field of the type. A token with only the Code scope is checked with `cm record load code --dry-run`, whose second line reads `Dry run: nothing written`.

## CMDB-kit Password

Do this on Bravo.

Where CMDB-kit signs in to Bravo's SQL Server with a SQL login, put the login's password in the variable CMDB-kit reads, `CMDB_PASSWORD` unless its settings file's `password_variable` line names another. The commands that reach the database read it from the terminal. Type the password and press Enter. The terminal shows no characters. On Alpha, CMDB-kit signs in with Windows, and needs no password.

PowerShell:

```powershell
$secure = Read-Host -AsSecureString "Password"
$env:CMDB_PASSWORD = [System.Net.NetworkCredential]::new("", $secure).Password
```

Bash:

```bash
read -rs CMDB_PASSWORD && export CMDB_PASSWORD
```

The command prints no line after the prompt. In PowerShell the first line reads the password without showing it, and the second puts its text in the variable.

Where CMDB-kit's settings file has a `rebuild_user` line, a backup and a rebuild sign in as that login, so set its password too, in `CMDB_REBUILD_PASSWORD` unless a `rebuild_password_variable` line names another.

PowerShell:

```powershell
$secure = Read-Host -AsSecureString "Password"
$env:CMDB_REBUILD_PASSWORD = [System.Net.NetworkCredential]::new("", $secure).Password
```

Bash:

```bash
read -rs CMDB_REBUILD_PASSWORD && export CMDB_REBUILD_PASSWORD
```

The command prints no line after the prompt.

## Token For Your Account

A variable set in a terminal ends with the terminal. A token for the loads and the reports, with read scopes alone, can be set for your account, so each terminal you open has it. Keep a token with write or manage scopes, such as the one for Server Project, in the terminal alone, and revoke it when its work is done.

On Windows, open the Start menu, type `environment`, and select Edit environment variables for your account. Under User variables select New, type the variable's name, paste the token as the value, and select OK twice. A window you open afterward has the variable. A window that was open does not.

PowerShell:

```powershell
Test-Path Env:<token-variable>
```

Bash:

```bash
[ -n "$<token-variable>" ] && echo set
```

In a window opened after you set the variable, PowerShell prints `True`, and Bash prints `set`.

## Check

The token check prints the Feature type's fields, and each variable check prints `True` or `set`. On Bravo, `cmdb --workspace <cmdb-workspace-folder> tables check` signs in to the database, and prints the database's name and whether its tables are ready.

## Untested

No command has run with a token of one scope alone, and none with an expired token. Making a token for each row of the Scopes table, and running that row's commands with it, proves the scopes. Running a command with a token past its day proves the `refused the credential (401)` row for an expired token under Troubleshooting. A value that is no token did show that message.

Tokens Page, New Token, and Token For Your Account have not been followed from this page, since each is done by a person in a browser or in Windows' own dialog. Making a token under New Token, then Token Check with it, proves the first two. Setting the variable for an account, then the check in a window opened afterward, proves the third.

The PowerShell blocks of CMDB-kit Password have not run from this page, since `Read-Host` waits for a person at the keyboard. The Bash blocks ran. To prove the PowerShell blocks, type the password at the prompt on a computer whose CMDB-kit signs in with a SQL login, then run `cmdb --workspace <cmdb-workspace-folder> tables check`.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Environment variable CM_TOKEN is not set` | This terminal has no token, or it was open before you set the variable for your account | Set the variable, or open another terminal |
| `<collection> refused the credential (401)` | The token is wrong, expired, or lacks a scope the command needs | Check that you pasted the whole token. Look at its expiration and its scopes on the Personal access tokens page, and make a token where one of them is short |
| `<collection> refused the credential (403)` | The token lacks a scope, or your account lacks the permission for what the command does | Compare the token's scopes with the table, then ask the project administrator for the permission |
| `refused the credential (401)` from a command that worked before | The token expired | Renew it. See [Token Renewal](../Maintenance/Token-Renewal.md). |
| New Token is absent from the page, or the page does not open | Your account cannot make tokens on this server | Ask the server's administrator |
| The token's text is gone and you did not copy it | The server shows the text once | Revoke that token and make another |
| `CMDB_PASSWORD is not set`, from `cmdb` | CMDB-kit's password was not set in this terminal | Set the password. See CMDB-kit Password. |
