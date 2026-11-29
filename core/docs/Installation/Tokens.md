# Tokens

Give the kits the credentials they sign in with. cm-kit signs in to Azure DevOps Server with a personal access token, a password the server makes for your account with the scopes you choose and a day it ends. The CMDB module signs in to the CM database with Windows sign-in on Alpha, and on Bravo with a SQL login where the lab's SQL Server takes one. With either sign-in, a `certificate` line in a settings file has the kit encrypt the connection and check the SQL Server's certificate. See Server Certificate on [CM Tables](../Configuration/CM-Tables.md). The configuration management lead does this after [Accounts](Accounts.md), in each domain, on that domain's server. After this page, Windows Credential Manager keeps the token and the password the kits read, for your account alone, and a check proves the server takes the token. A token acts within the permissions of the account that made it, and [Server Requirements](../Reference/Server-Requirements.md) lists what the kit expects of the server.

Make a token for one kind of work, with only the scopes that work needs. Server Project needs the widest token, and the loads and the reports the narrowest. Keep the narrow token in Credential Manager, and give a wider one to the one terminal that does its work.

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

A dry run of one of these commands reads the server, so it needs the token too. In the app's workspace, each command reads each repository's `cm-repository.toml` from the server, so each needs a token with Code (Read). The token of each row above has that scope, or add it. In a workspace with a single settings file, a command that reads only the store or a file runs without the token. Where the token lacks a scope a command needs, the server refuses it with `refused the credential (401)`, as it refuses a wrong or expired token. The answer `(403)` means your account lacks the permission, whatever the token's scopes.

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

The server opens a dialog with the title `Success!` and the token's name. It shows the token's text once, in a box with a copy button beside it, and warns that it will not show the text again. Copy it, and keep it where only you can read it. Select Close once the token is stored. The list then shows the token with its scopes under its name.

### Stored Token

Keep the token in Credential Manager, under `cm-kit/` and the variable's name, `CM_TOKEN` unless the settings file's `token_variable` line names another. The kits read it from there in each terminal you open. The command asks for the token: paste it and press Enter. The text stays off the screen and out of the command history.

PowerShell:

```powershell
cmdkey /generic:cm-kit/<token-variable> /user:<token-variable> /pass
```

Git Bash:

```bash
MSYS_NO_PATHCONV=1 cmdkey /generic:cm-kit/<token-variable> /user:<token-variable> /pass
```

The command shows `CMDKEY: Credential added successfully.` A second run replaces the token.

A variable of that name, set in a terminal, comes before the stored token, for that terminal alone. Give a token with write or manage scopes, such as the one for Server Project, to its terminal that way, and revoke it when its work is done. `<token>` is the token's text.

PowerShell:

```powershell
$env:<token-variable> = "<token>"
```

Git Bash:

```bash
export <token-variable>=<token>
```

## Token Check

### Stored

Check that Credential Manager has the token. The check names the credential and keeps the token's text off the screen.

PowerShell:

```powershell
cmdkey /list:cm-kit/<token-variable>
```

Git Bash:

```bash
MSYS_NO_PATHCONV=1 cmdkey /list:cm-kit/<token-variable>
```

The list shows `Target: LegacyGeneric:target=cm-kit/<token-variable>`. Where it shows `* NONE *`, store the token. See Stored Token.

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

The CMDB module signs in to Bravo's SQL Server with a SQL login. Keep the login's password in Credential Manager, under `cm-kit/` and the variable the CMDB module reads, `CMDB_PASSWORD` unless its settings file's `password_variable` line names another. The command asks for the password: type it and press Enter. On Alpha, the CMDB module signs in with your Windows account, so Alpha skips this section.

PowerShell:

```powershell
cmdkey /generic:cm-kit/CMDB_PASSWORD /user:CMDB_PASSWORD /pass
```

Git Bash:

```bash
MSYS_NO_PATHCONV=1 cmdkey /generic:cm-kit/CMDB_PASSWORD /user:CMDB_PASSWORD /pass
```

The command shows `CMDKEY: Credential added successfully.` A mistyped password shows when a command signs in. `cm cmdb tables check` then exits 2 with `Login failed for user` and the login's name. Store the password again.

A settings file with a `rebuild_user` line has a backup and a rebuild sign in as that login. Keep its password too, under `cm-kit/CMDB_REBUILD_PASSWORD` unless a `rebuild_password_variable` line names another.

PowerShell:

```powershell
cmdkey /generic:cm-kit/CMDB_REBUILD_PASSWORD /user:CMDB_REBUILD_PASSWORD /pass
```

Git Bash:

```bash
MSYS_NO_PATHCONV=1 cmdkey /generic:cm-kit/CMDB_REBUILD_PASSWORD /user:CMDB_REBUILD_PASSWORD /pass
```

A build passes each password as a secret variable of the same name, and the kits read the variable there. See [Pipelines](../../docs/Configuration/Pipelines.md).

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


The system's CMDB workspace signs in with the SQL login `cmdbkit`. With a wrong password, and then with none, `cm cmdb tables check` exited 2.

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

With the right passwords, `cm cmdb tables check` showed `CM: ready` and exited 0. With a mistyped password, it showed the `Login failed` line above and exited 2.


## Check

The token check shows the Feature type's fields, and the stored check names `cm-kit/<token-variable>`. On Bravo, `cm cmdb --workspace <cmdb-workspace-folder> tables check` signs in to the database, and shows the database's name and whether its tables are ready.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `CM_TOKEN is not set, and Credential Manager has no cm-kit/CM_TOKEN` | Credential Manager has no token for your account, and the terminal has no variable | Store the token. See Stored Token. |
| `<collection> refused the credential (401)` | The token is wrong, expired, or lacks a scope the command needs | Check that you pasted the whole token. Look at its expiration and its scopes on the Personal access tokens page, and make a token where one of them is short. See Scopes. |
| `<collection> refused the credential (403)` | Your account lacks the permission for what the command does, such as a write to a project where you are not a project administrator | Ask the project administrator for the permission |
| `refused the credential (401)` from a command that worked before | The token expired | Renew it. See [Token Renewal](../Maintenance/Token-Renewal.md). |
| New Token is absent from the page, or the page does not open | Your account cannot make tokens on this server | Ask the server's administrator |
| `Failed to add session token`, after you select Create | The browser is signed in to the server with a token. The server makes a token for a browser signed in with an account alone | Sign in to the server with your Windows account, and make the token again |
| The token's text is gone and you did not copy it | The server shows the text once | Revoke that token and make another |
| `Login failed for user`, then the login's name, from `cm cmdb` | The stored password is not the login's, or was mistyped at the prompt | Store the password again. See CMDB Password. |
| `CMDB_PASSWORD is not set, and Credential Manager has no cm-kit/CMDB_PASSWORD`, from `cm cmdb` | Credential Manager has no CMDB password for your account | Store the password. See CMDB Password. |
