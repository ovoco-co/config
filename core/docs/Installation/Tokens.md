# Tokens

Give the kit the token it signs in to Azure DevOps Server with, and the CMDB module its password where it signs in with a SQL login. The configuration management lead does this on each network, on that network's server, after [Accounts](Accounts.md). After this page, Windows Credential Manager keeps the token for your account, and a check shows the server takes it.

A personal access token is a password the server makes for your account, with the scopes you choose and a day it ends. It acts within the permissions of your account. [Server Requirements](../Reference/Server-Requirements.md) lists what the kit expects of the server.

Do the sections in this order.

1. Token Choice says which token your work needs.
2. Token makes it on the server and stores it.
3. Token Check shows the kit reads it and the server takes it.
4. CMDB Password stores a password, where the CMDB module signs in with a SQL login.

## Token Choice

Make a token for one kind of work, with only the scopes that work needs. Most readers need these.

- A token for the loads and the reports, with Work Items (Read), Code (Read), and Identity (Read). Store it in Credential Manager. Each terminal you open reads it from there.
- A token for the server's setup, with the scopes Before You Begin on [Server Project](../Configuration/Server-Project.md) gives. Give it to the one terminal that does the setup, and revoke it when the setup is done. See Terminal Token.

Scopes gives the scopes of each other kind of work.

## Scopes

The server's page labels the second level of a scope with an ampersand, as `Read & write`.

- To read the settings of the app's workspace, each command run in that workspace needs Code (Read). The app's `settings.toml` lists the repositories, and the kit reads each one's file from the server.
- To load the work items or list a type's fields, `cm record load work-items` and `cm record fields` need Work Items (Read).
- To load from the repository, `cm record load code`, `cm record load tags`, and `cm record load files` need Code (Read).
- To load the accounts in the project's groups, `cm record load people` needs Identity (Read).
- To run the gate, `cm pipeline gate` needs Work Items (Read) and Code (Read), since it runs both loads.
- To turn change requests into Features and branches, `cm intake create` needs Work Items (Read and write) and Code (Read and write).
- To link a pull request to its change, `cm pipeline link` needs Work Items (Read and write) and Code (Read).
- To check the branch policies, `cm pipeline policies` needs Code (Read), Build (Read), and Identity (Read).
- To add the missing branch policies, `cm pipeline policies --write` needs Code (Read and write), Build (Read), and Identity (Read).
- To make the pull request pipeline, `cm pipeline create` needs Code (Read), Build (Read and execute), and Agent Pools (Read).
- To set up the project, `cm project setup` needs Work Items (Read and write), Project and Team (Read), Code (Read), Identity (Read and manage), and Security (Manage).
- To record a release's bill of materials from the build, `cm release sbom` needs Build (Read).
- To audit a release's database design where the clone lacks a commit, `cm release design-audit` needs Code (Read).

A dry run of one of these commands reads the server, so it needs the token too. In a workspace with a single settings file, a command that reads only the store or a file runs without the token.

Where the token lacks a scope a command needs, the server refuses it with `refused the credential (401)`, as it refuses a wrong or expired token. The answer `(403)` means your account lacks the permission, whatever the token's scopes.

## Token

### New Token

1. In a browser, open `<collection>/_usersSettings/tokens`, where `<collection>` is the address of the network's collection. Or, from a page of the project, select your picture at the top right, then Security. The page's heading is Personal Access Tokens, and it lists your tokens.

2. Select New Token. The server opens a form with the title Create a new personal access token.

   ![The form Create a new personal access token, with Name, Organization, Expiration (UTC), and the scopes Work Items, Code, Build, and Release, and Show all scopes at its foot](../../src/setup/examples/screenshots/create-a-new-personal-access-token-form.png)

3. Under Name, type what the token is for, such as `kit loads` or `kit setup`, so you know later which one to renew. Leave Organization on the collection's name. A token works on the collection it was made on. For repositories in more than one collection, see Several Collections on [Workspaces](Workspaces.md).

4. Under Expiration (UTC), choose how long the token lasts. For a day the list does not offer, select Custom defined, then pick the day from the calendar. Note the day where you will see it. On that day the server refuses the token, and the kit's first sign of it is `refused the credential (401)`.

5. Under Scopes, leave Custom defined selected, and select the levels your work needs. Leave the other scopes clear. The form shows the scopes used most. For Identity, Project and Team, Security, or Agent Pools, select Show all scopes at the foot of the form first.

6. Select Create. The button is gray until the token has a name and a scope.

7. Copy the token's text from the dialog the server opens, with the copy button beside the box. The server shows the text this once. Keep the dialog open until the token is stored, then select Close.

### Stored Token

Credential Manager keeps the token for your Windows account alone. Another account that runs the kit, such as a data transfer agent's, stores a token of its own.

1. Run the command. `<token-variable>` is `CM_TOKEN`, unless the settings file's `token_variable` line names another.

   PowerShell:

   ```powershell
   cmdkey /generic:cm-kit/<token-variable> /user:<token-variable> /pass
   ```

   Git Bash:

   ```bash
   MSYS_NO_PATHCONV=1 cmdkey /generic:cm-kit/<token-variable> /user:<token-variable> /pass
   ```

2. Paste the token at the prompt, and press Enter. The text stays off the screen and out of the command history. The command shows `CMDKEY: Credential added successfully.`

A second run of the command replaces the token.

### Terminal Token

A variable of the token's name, set in a terminal, comes before the stored token, for that terminal alone. Give a token with write or manage scopes to its terminal this way, and revoke it on the server's page when its work is done. `<token>` is the token's text.

PowerShell:

```powershell
$env:<token-variable> = "<token>"
```

Git Bash:

```bash
export <token-variable>=<token>
```

The next prompt appears. Each `cm` command in that terminal then signs in with that token.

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

The list shows `Target: cm-kit/<token-variable>`. Where it shows `* NONE *`, store the token. See Stored Token.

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

The kit shows a table with the headings `Field`, `Reference name`, and `Allowed values`, and a row for each field of the type. Check a token with only the Code scope with `cm record load code --dry-run`, whose second line reads `Dry run: nothing written`.

## CMDB Password (only where the CMDB module signs in with a SQL login)

The module's `cmdb` section signs in with a SQL login unless its `authentication` line says `windows`. Keep the login's password in Credential Manager, under `cm-kit/` and the variable the module reads. That is `CMDB_PASSWORD`, unless the `password_variable` line of the `cmdb` section names another.

1. Run the command.

   PowerShell:

   ```powershell
   cmdkey /generic:cm-kit/CMDB_PASSWORD /user:CMDB_PASSWORD /pass
   ```

   Git Bash:

   ```bash
   MSYS_NO_PATHCONV=1 cmdkey /generic:cm-kit/CMDB_PASSWORD /user:CMDB_PASSWORD /pass
   ```

2. Type the password at the prompt, and press Enter. The command shows `CMDKEY: Credential added successfully.`

A mistyped password shows when a command signs in. `cm cmdb tables check` then exits 2 with `Login failed for user` and the login's name. Store the password again.

A `cmdb` section with a `rebuild_user` line has a backup and a rebuild sign in as that login. Keep its password too, under `cm-kit/CMDB_REBUILD_PASSWORD`, unless a `rebuild_password_variable` line names another.

PowerShell:

```powershell
cmdkey /generic:cm-kit/CMDB_REBUILD_PASSWORD /user:CMDB_REBUILD_PASSWORD /pass
```

Git Bash:

```bash
MSYS_NO_PATHCONV=1 cmdkey /generic:cm-kit/CMDB_REBUILD_PASSWORD /user:CMDB_REBUILD_PASSWORD /pass
```

A build passes each password as a secret variable of the same name, and the kit reads the variable there. See [Pipelines](../Configuration/Pipelines.md). With either sign-in, a `certificate` line in the settings has the kit encrypt the connection and check the SQL Server's certificate. See Server Certificate on [CM Tables](../Configuration/CM-Tables.md).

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

1. Run the stored check. It names `cm-kit/<token-variable>`.

2. Run the server check. It shows the Feature type's fields.

3. On Bravo, run `cm cmdb tables check`. It signs in to the database, and shows the database's name and whether its tables are ready.

Next, take the project to its first change. See [First Change](../Introduction/First-Change.md).

## Troubleshooting

### Token

#### Token Missing

`CM_TOKEN is not set, and Credential Manager has no cm-kit/CM_TOKEN`

Credential Manager has no token for your account, and the terminal has no variable. Store the token. See Stored Token.

#### Token Missing For Another Account

The same message, from a command run as another Windows account than the one that stored the token.

Credential Manager keeps a token for one account alone. Sign in as that account, and store a token of its own.

#### Token Gone After A Password Reset

The same message, from an account whose token was stored before.

An administrator set the account's Windows password again. Windows keeps an account's stored credentials under its password, and a password set by another person leaves them unreadable. Store the token again.

#### Token Refused

`<collection> refused the credential (401)`

The token is wrong, expired, or lacks a scope the command needs. Check that you pasted the whole token. Look at its expiration and its scopes on the Personal Access Tokens page, and make a token where one of them is short. See Scopes. For a token that worked before and is past its day, see [Token Renewal](../Maintenance/Token-Renewal.md).

#### Permission Missing

`<collection> refused the credential (403)`

Your account lacks the permission for what the command does, such as a write to a project where you are not a project administrator. Ask the project administrator for the permission.

### Server's Form

#### New Token Absent

New Token is absent from the page, or the page does not open.

Your account cannot make tokens on this server. Ask the server's administrator.

#### Session Token Refused

`Failed to add session token`, after you select Create

The browser is signed in to the server with a token. The server makes a token for a browser signed in with an account alone. Sign in to the server with your Windows account, and make the token again.

#### Token Text Lost

The token's text is gone, and you did not copy it.

The server shows the text once. Revoke that token on the page, and make another.

### CMDB Sign-In

#### Login Failed

`Login failed for user`, then the login's name, from `cm cmdb`

The stored password is not the login's, or was mistyped at the prompt. Store the password again. See CMDB Password.

#### Password Missing

`CMDB_PASSWORD is not set, and Credential Manager has no cm-kit/CMDB_PASSWORD`, from `cm cmdb`

Credential Manager has no CMDB password for your account. Store the password. See CMDB Password.
