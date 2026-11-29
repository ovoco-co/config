# Accounts

Name the accounts the kits sign in through, and choose how each kit signs in to SQL Server. The kits sign in to two servers. On Azure DevOps Server, a command signs in with the token of the person who runs it, which [Tokens](Tokens.md) makes. On SQL Server, a kit signs in one of two ways, with the Windows account it runs as or with a SQL login and its password, and each domain uses the way its server takes. The configuration management lead does this once for each domain, after [Filled Manuals](Filled-Manuals.md), with the site's account administrators and the DBA group. After this page, each kit's settings file says how it signs in to SQL Server, and each account that runs a kit has a login there.

## Service Account

The service account is the Windows account the kits run as in a build or a scheduled check. `<service-account>` is its name, written `domain\name`. The site's account administrators make it, and the DBA group gives it a login on the SQL Server.

| Work | Runs as the service account | Page |
| --- | --- | --- |
| The build agent | The agent's Windows service, so each step of a build is the account's | [Build Agent](../Configuration/Build-Agent.md) |
| The scheduled checks | The task of Windows Task Scheduler, whether or not a person is signed in | [Scheduled Checks](../Configuration/Scheduled-Checks.md) |
| The loads of a build, on Alpha | The sign-in to the CM database, with Windows sign-in | [Warehouse](../Configuration/Warehouse.md) |

Ask the account administrators for the account's name and its password. You type the password when you configure the agent's service and when you make the scheduled task, and Windows keeps it with the service and the task. The account has its own token variable, since a task that runs as the account reads the account's variables and not yours. See Schedule on Scheduled Checks.

### Account's Name

Where a build agent runs on the computer as a Windows service, the account it runs as is the service account. Read its name from the agent's service.

PowerShell:

```powershell
Get-CimInstance Win32_Service | Where-Object Name -like "vstsagent*" | Select-Object Name, StartName, State
```

Git Bash:

```bash
powershell -NoProfile -Command 'Get-CimInstance Win32_Service | Where-Object Name -like "vstsagent*" | Select-Object Name, StartName, State'
```

PowerShell shows a row for each agent's service. `StartName` is the account, such as `.\cm-svc` for an account of the computer itself or `domain\name` for an account of the domain. Give that name as `<service-account>`. The same name is on the Log On tab of the service's properties, in the Services window, `services.msc`.

Your own Windows account and its domain come from `whoami`. In Git Bash, give the Windows program's path, since Git Bash's own `whoami` leaves the domain out.

PowerShell:

```powershell
whoami
```

Git Bash:

```bash
/c/Windows/System32/whoami.exe
```

The command shows the account as `domain\name`, such as `nos\jsmith`. An agent you run by hand runs as that account. Where the agent's service is to run as you, give that name as `<service-account>`.

When the first command prints the next prompt at once, each agent on the computer runs from its folder with `run.cmd`, as the person who started it, or the agent is still to be set up. Choose one of two ways.

| Way | What it needs | Page |
| --- | --- | --- |
| The agent runs as you, in a window of its own | Your own account. Builds run while you are signed in and the agent's window is open | Agent Run By Hand on [Build Agent](../Configuration/Build-Agent.md) |
| The agent runs as a Windows service | A service account from the account administrators, and its password. Builds and scheduled checks run while you are signed out | Service Setup on Build Agent |

Put the name in the `manual` section of `cm-local.toml`, so the filled manual has it in each command. Write the backslash twice. See Lines To Add on [Filled Manuals](Filled-Manuals.md).

```toml
service-account = "domain\\name"
```

## Database Login

Each kit signs in to SQL Server one of two ways. The settings file of each kit says which, on its `authentication` line.

| Way | Signs in as | Password | Use it where |
| --- | --- | --- | --- |
| Windows sign-in | The Windows account the kit runs as. That is your own account in your terminal, and the service account in a build or a scheduled check | Windows signs the account in | The server knows the domain's Windows accounts, as Alpha's does |
| SQL login | A login that SQL Server itself keeps, `<sql-user>` | In a variable of the terminal alone | The server takes SQL logins, as a lab's server on Bravo can |

cm-kit states the sign-in in the `warehouse` section of its settings file, which [Warehouse](../Configuration/Warehouse.md) adds under Warehouse Settings. The CMDB module states it in the `database` section of its own settings file, which [Workspaces](Workspaces.md) writes under CMDB Workspace. Give both kits the same way on one domain.

### Windows Sign-In

With Windows sign-in, each section has the `authentication` line, and leaves out the `user` line. cm-kit's section reads like this.

```toml
[warehouse]
server = "<sql-server>"
cm_database = "<cm-database>"
authentication = "windows"
```

The CMDB module's section reads like this.

```toml
[database]
server = "<sql-server>"
name = "<cm-database>"
authentication = "windows"
```

The DBA group gives a login on the server, and a user in the CM database, to each Windows account that runs a kit. These are your account, the account of each other person who runs the kits, and the service account.

### SQL Login

With a SQL login, the `user` line gives the login's name. A kit takes `sql` as the way when the settings file leaves out the `authentication` line. cm-kit's section reads like this.

```toml
[warehouse]
server = "<sql-server>"
cm_database = "<cm-database>"
user = "<sql-user>"
```

The CMDB module's section reads like this.

```toml
[database]
server = "<sql-server>"
name = "<cm-database>"
user = "<sql-user>"
```

Each kit reads the login's password from a variable of the terminal. cm-kit reads `CM_WAREHOUSE_PASSWORD`, and the CMDB module reads `CMDB_PASSWORD`, unless a `password_variable` line names another. See Password on [Warehouse](../Configuration/Warehouse.md), and CMDB Password on [Tokens](Tokens.md).

### Company Certificate

Where the SQL Server asks for an encrypted connection, as a company's server often does, add a `certificate` line to each section. With cm-kit's split layout, the `certificate` line goes under `warehouse` in `cm-local.toml`, since it is a path on your computer. The line works with either way of signing in. It names the file of the certificate of the authority that signed the server's certificate, such as the company's root certificate. With the line, a kit encrypts the connection and checks the server's certificate. The `server` line has to be the name in the subject of the server's certificate, its common name. A name the certificate gives under its other names alone fails with `'X509' object has no attribute 'get_extension'`. A section that leaves out the line connects unencrypted.

```toml
certificate = "<database-certificate>"
```

Server Certificate on [CM Tables](../Configuration/CM-Tables.md) saves the file from Windows, which keeps the certificate among its trusted root authorities.

### Rights

The DBA group decides the login's rights in the CM database. The table names the work that needs more than reading and writing rows.

| Work | Right it needs | Where the login lacks it |
| --- | --- | --- |
| Building the CM tables and the warehouse's tables | The right to create tables in the database | The kit writes a script, and a DBA runs it. See CM Tables on [CM Tables](../Configuration/CM-Tables.md). |
| A backup with the CMDB module | The right to back up the database, and to create a database, which verifying the backup needs | The `rebuild_user` line of the CMDB module's settings file names a login that has them, or the DBA group makes the backup. See [Backups](../Maintenance/Backups.md). |
| A rebuild of the CM database before its cutover, or of the warehouse | The right to drop and create the tables | The `rebuild_user` line names a login for rebuilds. See Rebuild on Round Trip, in the CMDB module's User Guide, and [Warehouse Rebuild](../Maintenance/Warehouse-Rebuild.md). |

## Groups

The kits read approvals and votes from groups of the server's project, such as the product owners, the team leads, and the groups that may tag a release. `cm project setup` makes each group the settings file names, and the project administrator adds its members. See Groups on [Server Project](../Configuration/Server-Project.md). The DBA group and the group that decides with the chief engineer are named in the settings file's `policies` section. See Policies on Server Project.

## Check

Run each kit's check of its tables. Each check signs in to the database first, so it proves the sign-in. The CMDB module's check runs once [Workspaces](Workspaces.md) has written the `database` section. cm-kit's check runs once [Warehouse](../Configuration/Warehouse.md) has written the `warehouse` section. Until then it shows `Settings file names no warehouse.server`, so come back to it from that page.

PowerShell:

```powershell
cm cmdb --workspace <cmdb-workspace-folder> tables check
cm warehouse tables check
```

Git Bash:

```bash
cm cmdb --workspace <cmdb-workspace-folder> tables check
cm warehouse tables check
```

Each command shows the database's name. It then shows `ready`, or the statements the database lacks where the tables are not built yet. The statements start with `lacks:` or `describes otherwise:`. Either answer shows the kit signed in. A sign-in that fails shows `Cannot reach`, the database, and the server.

## Examples

On the development computer, cm-kit and the CMDB module signed in to the computer's SQL Server with the SQL login `cmdbkit`, and both settings files left out the `certificate` line. cm-kit's `warehouse` section read like this.

```toml
[warehouse]
server = "localhost"
cm_database = "CM"
authentication = "sql"
user = "cmdbkit"
```

The two checks ran in the system's cm-kit workspace, with `CM_WAREHOUSE_PASSWORD` and `CMDB_PASSWORD` set. Each exited 0.

```text
PS C:\cm\projects\cm-workspace> cm cmdb --workspace C:\cm\projects\cmdb-workspace tables check
CM: ready
PS C:\cm\projects\cm-workspace> cm warehouse tables check
CM: ready
```

With `CM_WAREHOUSE_PASSWORD` removed from the window, `cm warehouse tables check` showed `Cannot reach CM on localhost:1433: CM_WAREHOUSE_PASSWORD is not set` and exited 2. Git Bash showed the same lines.

Windows sign-in ran on a second CM database, `CM_TEST`, with the account that was signed in to Windows. Its cm-kit `warehouse` section and its CMDB `database` section each had `authentication = "windows"` and left out the `user` line. With both password variables unset, `cm cmdb tables check` and `cm warehouse tables check` each showed `CM_TEST: ready` and exited 0, in PowerShell and in Git Bash.

That SQL Server had a certificate signed by an authority made on the development computer, which stood in for the company's. A `certificate` line in each section named that authority's file, and the server line named the server as the certificate's subject does. Each check showed `ready`. With the file of another authority, each check exited 2.

```text
Cannot reach CM_TEST on <sql-server>:1433: [('SSL routines', '', 'certificate verify failed')]. Check that <database-certificate> is the certificate of the authority that signed the server's certificate, and that the server line, <sql-server>, is the name on the server's certificate
```

With a file that was not there, the CMDB module showed `No certificate file:` and the path. cm-kit showed the same after `Cannot reach CM_TEST on <sql-server>:1433:`. With the right file and `localhost` on the server line, each check exited 2 with `'X509' object has no attribute 'get_extension'` in the message.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Cannot reach <cm-database> on <sql-server>:<sql-port>` | The server did not answer, refused the sign-in, or lacks a database of that name | Check the `server` line and the port. Ask the DBA group whether the account or the login has a user in the database |
| `Settings file names no warehouse.server` | cm-kit's settings file is still to get its `warehouse` section | Do Warehouse Settings on [Warehouse](../Configuration/Warehouse.md), then run the check again |
| `Cannot reach <cm-database> on <sql-server>:<sql-port>: CM_WAREHOUSE_PASSWORD is not set, and Credential Manager has no cm-kit/CM_WAREHOUSE_PASSWORD`, or the same for `CMDB_PASSWORD` | The section names a SQL login, and Credential Manager has no password for it | Store the password. See SQL Login. |
| `Settings file warehouse.authentication has to be sql or windows` | The `authentication` line has another value | Write `sql` or `windows` |
| `No certificate file:` and a path | The `certificate` line names a file that is not there | Save the certificate, then check that the line names that file. See Company Certificate. |
| `certificate verify failed`, then `Check that` the file `is the certificate of the authority` | The file is the certificate of another authority, or the `server` line is not the name on the server's certificate | Ask the DBA group for the authority's name and the server's full name |
| `'X509' object has no attribute 'get_extension'`, then `Check that` the file `is the certificate of the authority` | The `server` line is not the name in the subject of the server's certificate | Ask the DBA group for the name in the certificate's subject, and write it on the `server` line |
| `You are trying to use encryption but pyOpenSSL does not work` | The kit's environment lacks the `pyOpenSSL` package, as after an upgrade that installed the kit's wheel alone | Install the packages the kit needs. See Kit Install on [Upgrades](../Maintenance/Upgrades.md). |
| A scheduled check or a build cannot sign in, and your own terminal can | The service account still needs a login on the server, or a user in the database | Ask the DBA group for the login and the user |
