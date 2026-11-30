# CM Tables

Build the tables of the CM database, where the CMDB module keeps the configuration items in the schema `cm`. The database designer does this, with the configuration management lead, after [Build Agent](Build-Agent.md) and before [Warehouse](Warehouse.md), since the warehouse's dimensions read these tables. On Bravo, a member of the DBA group also gives the lead read access to the design databases. After this page, the CM database has each table the CMDB module's model states, and the lead's commands can read the design databases.

The CMDB module creates tables only where its sign-in may. On Alpha, the kits' service account may create tables in the Dev database alone, so for the system's database, Prod, and for Test, the CMDB module writes a script and a DBA runs it. On Bravo, create the tables with the CMDB module where the lab's SQL Server lets the sign-in, and otherwise write the script the same way.

## Before You Begin

- The CM database on the server, with zero tables or with part of them, which the DBA group makes. The name is `<cm-database>`, as you gave it to the CMDB module under CMDB Section on [Workspaces](../Installation/Workspaces.md).
- A terminal set up for the kits, in cm-kit's workspace folder, and on Bravo the CMDB module's password set. See [Workspaces](../Installation/Workspaces.md). These commands reach SQL Server alone, with the CMDB module's sign-in.

## Values

| Placeholder | Value |
| --- | --- |
| `<sql-server>` | The SQL Server with the CM database |
| `<cm-database>` | The CM database |
| `<authority-name>` | Where the SQL Server asks for an encrypted connection, the name of the authority that signed its certificate, such as your company's root authority. The DBA group names it |
| `<database-certificate>` | The file you save that authority's certificate in, such as `<workspace-folder>\company-root.cer` |

## CM Tables

### Plan

Show the tables the CMDB module's model needs.

PowerShell:

```powershell
cm cmdb tables plan
```

Git Bash:

```bash
cm cmdb tables plan
```

The command shows the database with the count of its tables and link tables in `cm`, and exits 0. An attribute the plan cannot give a column is shown with the reason, and the command exits 1.

### Script

Write the script where the kit's sign-in cannot create tables, as on Alpha's Prod and Test. For a database with zero tables, give `--empty`, and the command writes every table of the plan, from the plan alone. Leave `--empty` out for a database with part of the tables, and the script creates only what the database lacks.

PowerShell:

```powershell
cm cmdb tables script --empty
```

Git Bash:

```bash
cm cmdb tables script --empty
```

The command shows `Wrote`, the path of `cmdb/output/scripts/<cm-database>.sql` in the workspace folder, and the count of its statements. Give the file to a DBA, who connects to `<cm-database>`, in SQL Server Management Studio or with `sqlcmd -d <cm-database>`, and runs it. The script runs in the database the DBA connects to, and each batch ends with `GO`.

### Tables Built

Where the kit's sign-in can create tables, as on Alpha's Dev database, look at the statements, then apply them.

PowerShell:

```powershell
cm cmdb tables apply --dry-run
cm cmdb tables apply
```

Git Bash:

```bash
cm cmdb tables apply --dry-run
cm cmdb tables apply
```

The dry run shows the script and leaves the database as it was. The apply shows the database and the count of statements it ran. After the cutover, the apply first checks that the database has a full backup since its last write, and refuses without one. Back up with `cm cmdb backup`. A required column on a table that has rows comes in allowing empty values, and the apply shows `required, not yet enforced`. A later apply makes it required once each row has its value. See Model Change After Cutover on Round Trip, in the CMDB module's manual. A column the database types otherwise than the model, a column the model lacks, as for a removed attribute, and a table the model lacks, as for a renamed type, each stop the apply after its additions, with `it needs a specification of its own`, and the command exits 1.

### Tables Check

PowerShell:

```powershell
cm cmdb tables check
```

Git Bash:

```bash
cm cmdb tables check
```

The command shows the database's name and `ready`, and exits 0. Where it exits 1, it names each statement the database lacks, each column the database types otherwise than the plan, and each table in `cm` the model does not state. The commands add tables and columns alone. A column typed otherwise, and a table the model does not state, stay as they are until you or a DBA decide each one and change it by hand.

## Server Certificate

Do this step where the SQL Server asks for an encrypted connection. Skip it where the server does not. Save the certificate of the authority that signed the server's certificate as a file. Windows keeps it among the trusted root authorities, so read it from there.

PowerShell:

```powershell
$root = Get-ChildItem Cert:\LocalMachine\Root | Where-Object Subject -like "*<authority-name>*" | Select-Object -First 1
"-----BEGIN CERTIFICATE-----", [Convert]::ToBase64String($root.RawData, "InsertLineBreaks"), "-----END CERTIFICATE-----" | Set-Content -Encoding ascii <database-certificate>
$root.Subject
```

Git Bash:

```bash
powershell.exe -NoProfile -Command '$root = Get-ChildItem Cert:\LocalMachine\Root | Where-Object Subject -like "*<authority-name>*" | Select-Object -First 1; "-----BEGIN CERTIFICATE-----", [Convert]::ToBase64String($root.RawData, "InsertLineBreaks"), "-----END CERTIFICATE-----" | Set-Content -Encoding ascii <database-certificate>; $root.Subject'
```

The last line shows the authority's full name, which starts `CN=` and the name you gave. A name Windows' root authorities lack makes PowerShell show `Exception calling "ToBase64String"` and `Value cannot be null`, and the certificate file stays unwritten. Ask the DBA group for the name again.

## Design Databases

Do this on Bravo.

A member of the DBA group gives the configuration management lead's login the right to read the objects of the design database, `<design-database>`, and of the delivered database, `<delivered-database>`, so the kit reads each database's design. The lead's commands read SQL Server's own list of a database's objects, and leave its data as it is. Do this once for each of the two databases, and again for each login you add.

Where the team has neither database yet, the DBA group makes both first, with names agreed with the lead. The group gives the lead the names, the server, and its port for the `designs` section of the settings file. See DBA Group on [Roles](../Introduction/Roles.md). `<sql-user>` is the lead's login, which the lead's settings file names on the `user` line of that section, or the lead's Windows account where the lead signs in that way. A login in `sysadmin`, or one that owns the database, reads each object already, so for such a login skip to telling the lead.

Run these in each of the two databases, with SQL Server Management Studio or `sqlcmd`, signed in as one who can create a user and grant a permission there, such as the database's owner. The first statement makes a user for the login, and the second gives the user the right to see the database's objects.

```sql
CREATE USER [<sql-user>] FOR LOGIN [<sql-user>];
GRANT VIEW DEFINITION TO [<sql-user>];
```

SQL Server Management Studio shows `Commands completed successfully.`, and `sqlcmd` returns to its prompt. Where the database has a user for the login already, the first statement reports that it exists, and you run the grant alone. Then tell the lead the access is in place, and give the lead the login's password by the way your team passes a secret, where the lead does not have it.

SQL Server shows a login the objects it has a permission on, and hides the rest silently. A login that lacks the grant sees zero objects, and the kit refuses the reading with `The design of <design-database> on <design-server> has no table`. A database before its first script has zero tables, and the kit gives the same message, so the message alone leaves the cause open. To read the permission itself, the lead runs this in each database, signed in as the lead's login.

```sql
SELECT HAS_PERMS_BY_NAME(DB_NAME(), 'DATABASE', 'VIEW DEFINITION');
```

It shows `1` where the login has the permission in that database, and `0` where it lacks it. With `1`, the `has no table` message means the database's first script is still to be applied, and the kit reads it once it is.

## Examples

On the development computer, the CMDB module's section names the CM database `CM`, signed in with a SQL login. `cm cmdb tables plan` showed `CM: 250 tables and 40 link tables in cm`, and `cm cmdb tables check` showed `CM: ready`. The dry run of the apply showed one comment line.

```text
-- The database is ready. It has every table, key, index, and description the plan states.
```

The lead's login for the design databases, `PROTO_DESIGN` and `PROTO_DELIVERED`, is in `sysadmin`. The check query showed `1` in each database, so the grants were not needed.

### Design Database Grants

The SQL login `rebuilder` is outside `sysadmin`, and `PROTO_DESIGN` and `PROTO_DELIVERED` were still to get a user for it. Signed in as that login, `sqlcmd` could not open either database, and the reading of the design stopped.

```text
Cannot reach PROTO_DESIGN on localhost:1433: Cannot open database "PROTO_DESIGN" requested by the login. The login failed. Login failed for user 'rebuilder'.
```

The two statements ran in each database, signed in with a Windows account in `sysadmin`. The check query, signed in as `rebuilder`, then showed `1` in each. With the `designs` section's `user` line naming `rebuilder`, the dry run of each reading read the design.

```text
Read Planner designed at Release-8.1.0-ER-B15: 1 table, 6 column, 1 key, 0 function, 0 stored procedure
Dry run: nothing written
Read Planner delivered at Release-8.1.0-ER-B15: 1 table, 5 column, 1 key, 0 function, 0 stored procedure
Dry run: nothing written
```

The first statement run a second time showed `User, group, or role 'rebuilder' already exists in the current database.` With the grant taken back, the check query showed `0`, and the reading stopped.

```text
The design of PROTO_DESIGN on localhost has no table. A login with no permission on the database's objects reads none and is told nothing; grant it VIEW DEFINITION
```

The users were dropped afterward, and the settings file was put back.

### Server Certificate On The Development Computer

On a team's network the DBA group gives SQL Server its certificate. The development computer has no such group, so on Nov 23, 2026 an authority made on the computer signed one for the server's name, `<sql-server>`, in an administrator's PowerShell. The certificate before it named the server's IP address alone, and a connection by the name stopped with `'X509' object has no attribute 'get_extension'`: the library that reaches SQL Server checks the name in the certificate's `CN` first, and pyOpenSSL 26 lacks the call it reads the other names with.

```powershell
$authority = New-SelfSignedCertificate -Subject 'CN=cm-kit Test Authority 2' -KeyUsage CertSign, CRLSign -TextExtension '2.5.29.19={critical}{text}ca=true' -CertStoreLocation Cert:\LocalMachine\My -NotAfter (Get-Date).AddYears(3)
$server = New-SelfSignedCertificate -Subject 'CN=<sql-server>' -DnsName '<sql-server>' -Signer $authority -KeySpec KeyExchange -CertStoreLocation Cert:\LocalMachine\My -NotAfter (Get-Date).AddYears(2)
```

The command also gave the IP address after the name, so a connection by the address passed as well. In certlm.msc, `CN=<sql-server>` under Personal, Certificates gave `NETWORK SERVICE` Read on its private key, under All Tasks, Manage Private Keys. SQL Server Configuration Manager chose the certificate `<sql-server>` on the Certificate tab of Protocols for SQLEXPRESS, and SQL Server restarted. The authority's certificate, saved in Base-64 with `certutil -encode`, is the file the `certificate` lines name. A connection by `<sql-server>` with a login that did not exist then showed `Login failed for user`, which comes after the certificate check.

## Check

`cm cmdb tables check` shows the CM database's name and `ready`, and exits 0. A second apply shows `ran 0 statements`.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `The model does not map to the plan; run cm cmdb tables plan` | The plan cannot give an attribute a column | Plan the CM tables again, and fix the model. See CM Tables. |
| A statement, then the server's reason | The server refused a statement, such as for lack of permission | Write the script, and have a DBA run it |
| `ALTER TABLE only allows columns to be added that can contain nulls`, after an `ALTER TABLE` | The model requires an attribute, and the table has rows | Before the cutover, fill the attribute in the data files and rebuild the database. See Rebuild on Round Trip, in the CMDB module's User Guide. On a database past its cutover, add the column allowing nulls, fill it, then make it required |
| `Exception calling "ToBase64String"`, then `Value cannot be null` | Windows' root authorities lack the name you gave | Ask the DBA group for the authority's name again |
| `No certificate file:` and a path | The `certificate` line names a file that is not there | Save the certificate. See Server Certificate. Then check the line names that file |
| `certificate verify failed`, then `Check that` the file `is the certificate of the authority` | The file is not the certificate of the authority that signed the server's certificate, or the `server` line is not the name on the server's certificate | Ask the DBA group for the authority's name and the server's full name. Save the certificate again, and write the full name on the `server` line |
| `Cannot open database`, the database's name, then `requested by the login` | The login still needs a user in that database | Make the user and give the grant. See Design Databases |
| `Cannot find the login '<sql-user>'` | That login is still to be made on the server | Have the server's administrator make the login, then make the user |
| `User, group, or role '<sql-user>' already exists in the current database.` | The database has a user for the login already | Run the grant alone |
| The lead's reading says `The design of <design-database> on <design-server> has no table` | The login lacks `VIEW DEFINITION` in that database, or the database's first script is still to be applied | Run the check query as the lead's login. With `0`, run the grant. With `1`, the reading works once the database's first script is applied |
