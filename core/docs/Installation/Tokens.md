# Tokens

Give the kits the credentials they sign in with. cm-kit signs in to Azure DevOps Server with a personal access token, a password the server makes for your account with the scopes you choose and a day it ends. The CMDB module signs in to the CM database with Windows sign-in on Alpha, and on Bravo with a SQL login where the lab's SQL Server takes one. With either sign-in, a `certificate` line in a settings file has the kit encrypt the connection and check the SQL Server's certificate. See Server Certificate on [CM Tables](../Configuration/CM-Tables.md). The configuration management lead does this after [Accounts](Accounts.md), in each domain, on that domain's server. After this page, a terminal has the token and the password the kits read, and a check proves the server takes the token. A token acts within the permissions of the account that made it, and [Server Requirements](../Reference/Server-Requirements.md) lists what the kit expects of the server.

Make a token for one kind of work, with only the scopes that work needs, and set it in the terminal before that work. Server Project needs the widest token, and the loads and the reports the narrowest.

## Scopes

The server's page labels the second level of a scope with an ampersand, as `Read & write`.

| Work | Commands | Scopes |
| --- | --- | --- |
| Read the settings of the app's workspace, whose `settings.toml` lists the repositories | Each command run in that workspace | Code (Read) |
| Load the work items, or list a type's fields | `cm record load work-items`, `cm record fields` | Work Items (Read) |
| Load from the repository | `cm record load code`, `cm record load tags`, `cm record load files` | Code (Read) |
| Load the accounts in the project's groups | `cm record load people` | Identity (Read) |
| Run the gate | `cm pipeline gate`, which runs both loads | Work Items (Read) and Code (Read) |
| Turn change requests into Features and branches | `cm intake create` | Work Items (Read and write) and Code (Read and write) |
| Link a pull request to its change, in a build or by hand | `cm pipeline link` | Work Items (Read and write) and Code (Read) |
| Check the branch policies | `cm pipeline policies` | Code (Read), Build (Read), and Identity (Read) |
| Add the missing branch policies | `cm pipeline policies --write` | Code (Read and write), Build (Read), and Identity (Read) |
| Make the pull request pipeline | `cm pipeline create` | Code (Read), Build (Read and execute), and Agent Pools (Read) |
| Set up the work item types, the groups, and the repository permissions | `cm project setup` | Work Items (Read and write), Project and Team (Read), Code (Read), Identity (Read and manage), and Security (Manage) |
| Record a release's bill of materials from the build | `cm release sbom` | Build (Read) |
| Audit a release's database design, where the clone lacks a commit | `cm release design-audit` | Code (Read) |

A dry run of one of these commands reads the server, so it needs the token too. In the app's workspace, each command reads each repository's `cm-repository.toml` from the server, so each needs a token with Code (Read). The token of each row above has that scope, or add it. In a workspace with a single settings file, a command that reads only the store or a file runs whether the variable is set or not. Where the token lacks a scope a command needs, the server refuses it with `refused the credential (401)`, as it refuses a wrong or expired token. The answer `(403)` means your account lacks the permission, whatever the token's scopes.

## Token

### Tokens Page

In a browser, open `<collection>/_usersSettings/tokens`, where `<collection>` is the address of the domain's collection. From a page of the project, select your picture at the top right, then Security.

The page's heading is Personal Access Tokens. It lists your tokens. A row shows a token's name with its scopes under it, and the day the token expires.

### Token Form

Select New Token. The server opens a form with the title Create a new personal access token.

![The form Create a new personal access token, with Name, Organization, Expiration (UTC), and the scopes Work Items, Code, Build, and Release, and Show all scopes at its foot](../../src/setup/examples/screenshots/create-a-new-personal-access-token-form.png)

Under Name, type what the token is for, such as `kit setup` or `kit loads`, so you know later which one to renew. Leave Organization on the collection's name.

Under Expiration (UTC), choose how long the token lasts. The list offers 30 days, 60 days, 90 days, and Custom defined, and the box beside it shows the day the token ends. For another day, select Custom defined, then select the box and pick the day from the calendar. The calendar starts at today. Note the day where you will see it. On that day the server refuses the token, and the kit's first sign of it is `refused the credential (401)`.

Under Scopes, leave Custom defined selected. The form shows the scopes used most, with Work Items, Code, and Build among them. For Identity, Project and Team, or Security, select Show all scopes at the foot of the form. Select the levels the Scopes table gives for the work, and leave the other scopes clear.

Select Create. The button is gray until the token has a name and a scope.

The server opens a dialog with the title `Success!` and the token's name. It shows the token's text once, in a box with a copy button beside it, and warns that it will not show the text again. Copy it, and keep it where only you can read it. Select Close after you have set the variable. The list then shows the token with its scopes under its name.

### Token Variable

Put the token in the variable cm-kit reads, `CM_TOKEN` unless the settings file's `token_variable` line names another. `<token>` is the token's text. The kit reads the token from the variable, and keeps it there alone.

PowerShell:

```powershell
$env:<token-variable> = "<token>"
```

Git Bash:

```bash
export <token-variable>=<token>
```

The next prompt appears when the command ends. The variable lasts until you close the terminal.

## Token Check

### Variable

Check that the terminal has the variable. The check prints one word, and keeps the token's text off the screen.

PowerShell:

```powershell
Test-Path Env:<token-variable>
```

Git Bash:

```bash
[ -n "$<token-variable>" ] && echo set
```

PowerShell shows `True`, and Bash shows `set`.

### Server

Run a command that reads the server, with the terminal in cm-kit's workspace. For a token with the Work Items scope, list the fields of the Feature type. This command reads the server alone, so it runs before the workspace has a store.

PowerShell:

```powershell
cd <workspace-folder>
cm record fields Feature
```

Git Bash:

```bash
cd <workspace-folder>
cm record fields Feature
```

The kit shows a table with the headings `Field`, `Reference name`, and `Allowed values`, and a row for each field of the type. A token with only the Code scope is checked with `cm record load code --dry-run`, whose second line reads `Dry run: nothing written`.

## CMDB Password

Do this on Bravo.

The CMDB module signs in to Bravo's SQL Server with a SQL login. Put the login's password in the variable the CMDB module reads, `CMDB_PASSWORD` unless its settings file's `password_variable` line names another. The commands that reach the database read it from the terminal. Type the password and press Enter. PowerShell shows `Password:` and an asterisk for each character you type. Git Bash leaves the line blank while you type. On Alpha, the CMDB module signs in with your Windows account, so Alpha skips this section.

PowerShell:

```powershell
$secure = Read-Host -AsSecureString "Password"
$env:CMDB_PASSWORD = [System.Net.NetworkCredential]::new("", $secure).Password
```

Git Bash:

```bash
read -rs CMDB_PASSWORD && export CMDB_PASSWORD
```

After you press Enter, the next prompt appears. In PowerShell the first line reads the password and shows an asterisk for each character, and the second puts its text in the variable. A mistyped password shows when a command signs in. `cm cmdb tables check` then exits 2 with `Login failed for user` and the login's name. Set the variable again.

A settings file with a `rebuild_user` line has a backup and a rebuild sign in as that login. Set its password too, in `CMDB_REBUILD_PASSWORD` unless a `rebuild_password_variable` line names another.

PowerShell:

```powershell
$secure = Read-Host -AsSecureString "Password"
$env:CMDB_REBUILD_PASSWORD = [System.Net.NetworkCredential]::new("", $secure).Password
```

Git Bash:

```bash
read -rs CMDB_REBUILD_PASSWORD && export CMDB_REBUILD_PASSWORD
```

After you press Enter, the next prompt appears.

## Token For Your Account

A variable set in a terminal ends with the terminal. A token for the loads and the reports, with read scopes alone, can be set for your account, so each terminal you open has it. In the app's workspace, give it Code (Read) at least, so the reports can read the settings. Keep a token with write or manage scopes, such as the one for Server Project, in the terminal alone, and revoke it when its work is done.

On Windows, open the Start menu, type `environment`, and select Edit environment variables for your account. `rundll32 sysdm.cpl,EditEnvironmentVariables` in the Run box opens the same dialog. The title of the dialog is Environment Variables, and its upper list is User variables for your account. Select the New button under that list, not the one under System variables. The New User Variable dialog has Variable name and Variable value. Type the variable's name, paste the token as the value, and select OK in both dialogs. A window you open afterward has the variable. A window that was open does not, and neither does a program it starts.

PowerShell:

```powershell
Test-Path Env:<token-variable>
```

Git Bash:

```bash
[ -n "$<token-variable>" ] && echo set
```

In a window opened after you set the variable, PowerShell shows `True`, and Bash shows `set`.

## Examples

On the development computer, the server's Personal Access Tokens page listed the account's tokens. Each row shows a token's name with its scopes under it, and the day it expires. New Token is above the list.

![The Personal Access Tokens page under User settings, with New Token above a list of tokens and their scopes, status, organization, and expiry](../../src/setup/examples/screenshots/personal-access-tokens-page.png)

The token checks ran in the system's workspace, `C:\cm\projects\cm-workspace`, with the token in `CM_TOKEN`. PowerShell showed `True` and Git Bash showed `set`.

```text
PS C:\cm\projects\cm-workspace> cm record fields Feature
Field                      Reference name                         Allowed values
Activated By               Microsoft.VSTS.Common.ActivatedBy
Activated Date             Microsoft.VSTS.Common.ActivatedDate
...
PS C:\cm\projects\cm-workspace> cm record load code --dry-run
Load code, 2026-11-14T16:27:29Z to 2026-11-14T16:27:55Z
Dry run: nothing written
...
```

With the variable removed from the window, `Test-Path Env:CM_TOKEN` showed `False`, and `cm record fields Feature` showed `Environment variable CM_TOKEN is not set` and exited 2.

The system's CMDB workspace signs in with the SQL login `cmdbkit`. With a wrong value in `CMDB_PASSWORD`, and then with the variable unset, `cm cmdb tables check` exited 2.

```text
PS C:\cm\projects\cm-workspace> cm cmdb --workspace C:\cm\projects\cmdb-workspace tables check
Cannot reach CM on localhost:1433: ("Login failed for user 'cmdbkit'.", None)
PS C:\cm\projects\cm-workspace> cm cmdb --workspace C:\cm\projects\cmdb-workspace tables check
CMDB_PASSWORD is not set
```

A token was made under New Token for each row of Scopes, signed in to the server with the account's Windows sign-in, and the row's commands ran with it in the system's workspace. The Expiration list offered 30 days, 60 days, 90 days, and Custom defined. Agent Pools, Identity, Project and Team, and Security showed after Show all scopes. After Create, the dialog showed the token's text once.

![The Success dialog after Create, with the token's name, the box with its text hidden in this picture, a copy button, and the warning that the server will not show it again](../../src/setup/examples/screenshots/new-token-created-dialog.png)

Each row's commands passed with its token. For the policy rows and the pipeline row, the table first gave too few scopes. `cm pipeline policies` and `cm pipeline policies --write` with Code and Build alone showed `refused the credential (401)` and exited 2. With Identity (Read) added, each read its rows. `cm pipeline create` with Code (Read) and Build (Read and execute) alone showed the same, and with Agent Pools (Read) added it read the pipeline, its trigger, and its pool. The table gives the scopes that passed. The rows for a release ran in the workspace of the project `Proto`. With Build (Read) alone, `cm release sbom Release-8.1.0-ER-B13 --dry-run` read the build's bill of materials. With Code (Read) alone, `cm release design-audit Release-8.1.0-ER-B10 --database Planner` read one added column and exited 0.

```text
PS C:\cm\projects\cm-workspace> cm record load people
Load people, 2026-11-14T21:04:03Z to 2026-11-14T21:04:04Z
Read: group 24, account 26, membership 42
Added: 0
Changed: 0
No longer on the server: 0
```

The calendar of Custom defined starts at today, so the token past its day was made through the server's interface for programs, signed in with the same Windows account. `cm record fields Feature` with it showed `http://<server>/DefaultCollection refused the credential (401)` and exited 2.

The prompts of CMDB Password were typed into a Windows PowerShell console and a Git Bash console. PowerShell showed `Password:` and an asterisk for each character. Git Bash left the line blank while the password was typed. With the right passwords, `cm cmdb tables check` showed `CM: ready` and exited 0. With a mistyped password, it showed the `Login failed` line above and exited 2.

For Token For Your Account, a token with Work Items (Read) and Code (Read) was set as `CM_TOKEN` in the Environment Variables dialog, under User variables. The New User Variable dialog had the boxes Variable name and Variable value. The window that was open before showed `False`. A window opened afterward from the desktop showed `True` in PowerShell and `set` in Git Bash, and `cm record fields Feature` showed the fields. The variable was then deleted and each token made for the run revoked.

## Check

The token check shows the Feature type's fields, and each variable check shows `True` or `set`. On Bravo, `cm cmdb --workspace <cmdb-workspace-folder> tables check` signs in to the database, and shows the database's name and whether its tables are ready.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Environment variable CM_TOKEN is not set` | The variable is unset in this terminal, or the terminal was open before you set the variable for your account | Set the variable, or open another terminal |
| `<collection> refused the credential (401)` | The token is wrong, expired, or lacks a scope the command needs | Check that you pasted the whole token. Look at its expiration and its scopes on the Personal access tokens page, and make a token where one of them is short. See Scopes. |
| `<collection> refused the credential (403)` | Your account lacks the permission for what the command does, such as a write to a project where you are not a project administrator | Ask the project administrator for the permission |
| `refused the credential (401)` from a command that worked before | The token expired | Renew it. See [Token Renewal](../Maintenance/Token-Renewal.md). |
| New Token is absent from the page, or the page does not open | Your account cannot make tokens on this server | Ask the server's administrator |
| `Failed to add session token`, after you select Create | The browser is signed in to the server with a token. The server makes a token for a browser signed in with an account alone | Sign in to the server with your Windows account, and make the token again |
| The token's text is gone and you did not copy it | The server shows the text once | Revoke that token and make another |
| `Login failed for user`, then the login's name, from `cm cmdb` | The password in the variable is not the login's, or was mistyped at the prompt | Set the password again. See CMDB Password. |
| A window opened afterward lacks the variable you set for your account | The window was started by a program that was open before you set it, such as a terminal or an editor | Close that program, and open the window from the Start menu |
| `CMDB_PASSWORD is not set`, from `cm cmdb` | The CMDB module's password was not set in this terminal | Set the password. See CMDB Password. |
