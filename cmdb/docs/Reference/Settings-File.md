# Settings File

`settings.toml` is the file in the workspace that gives the command its values. The steps that write it are under CMDB-kit Workspace on Workspaces, in the Installation part of cm-kit's manual.

The file is in TOML. A section starts with its name in square brackets, and a line under it is a name, an equals sign, and a value. Text is in quotation marks, a number is plain, and `true` or `false` is plain. The command refuses a section or a line it does not know, a value of the wrong kind, and a blank value, and names the line. A model or data folder's path is from the workspace unless it is written in full. Write a Windows path with forward slashes, as in `"C:/cmdb/model"`. The backup folder is a folder on the server, written in full.

## Workspace Section

The section name is `workspace`. Both lines are required.

| Line | Value |
| --- | --- |
| `name` | The workspace's name |
| `network` | The security domain this workspace is in, such as `north` |

## Database Section

The section name is `database`. `server` and `name` are required.

| Line | Value | Default |
| --- | --- | --- |
| `server` | The SQL Server's host name | Required |
| `port` | The port the server listens on | `1433` |
| `name` | The CM database | Required |
| `authentication` | `sql` for a SQL login, or `windows` for the Windows account you are signed in as | `sql` |
| `user` | The login, for `sql` | Required for `sql` |
| `password_variable` | The variable you set to the password | `CMDB_PASSWORD` |
| `rebuildable` | `true` where `cm cmdb rebuild` may drop and build the `cm` tables | `false` |
| `backup_folder` | The server's folder for backup files | The server's default backup folder |
| `rebuild_user` | The login `cm cmdb backup` and `cm cmdb rebuild` sign in as, for `sql`. Verifying a backup needs the right to create a database, so this login has the `dbcreator` role and is `db_owner` of the CM database, and the everyday login has neither | The `user` line |
| `rebuild_password_variable` | The variable you set to the rebuild login's password. The kit reads it only where the file has a `rebuild_user` line. With the line left out, `cm cmdb backup` and `cm cmdb rebuild` sign in as the everyday login, with its variable | `CMDB_REBUILD_PASSWORD` |
| `certificate` | The file of the certificate of the authority that signed the SQL Server's certificate, such as your company's root certificate, in Base-64 form. With the line, the kit encrypts the connection and checks the server's certificate. A path that does not start at a drive or at `/` is read from the workspace folder | The connection runs unencrypted |

### Certificate Line

Add the `certificate` line where the SQL Server asks for an encrypted connection. The line works with either `authentication`, and the rebuild login uses it too. `<database-certificate>` is the file of the certificate of the authority that signed the server's certificate. `<authority-name>` is that authority's name, which the DBA group gives you.

Save the certificate from Windows, which keeps it among the trusted root authorities.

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

The last line shows the authority's full name, which starts `CN=` and the name you gave. A blank line means each authority in the Trusted Root store has another name. Compare `<authority-name>` with the `Subject` column of `Get-ChildItem Cert:\LocalMachine\Root`, and run the commands again.

Then add the line to the `database` section.

```toml
[database]
server = "<sql-server>"
name = "<database>"
authentication = "windows"
certificate = "<database-certificate>"
```

With the line, the kit checks that the `server` line is the name on the server's certificate. Write the server's full name, such as `sql01.example.com`, as the certificate names it. An address or a short name is refused, even when the network finds the server by it.

## Model Section

The section name is `model`. `folder` is required.

| Line | Value | Default |
| --- | --- | --- |
| `folder` | The model folder, with `schema-structure.json` and `schema-attributes.json` | Required |
| `data` | The data files' folder | `data` under the model folder |
| `familiar` | The pre-UAF model folder, whose sheets the teams fill in, under the workspace or as a whole path. `cm cmdb workbooks read` reads a sheet of the pre-UAF model through the map the move wrote into the model folder. A team keeps the workbook it had before the move to the UAF model | The workbooks read the `folder` line's model |

## Library Section

The section name is `library`. It is optional.

| Line | Value | Default |
| --- | --- | --- |
| `folder` | The folder of the definitive media library, as the computer that runs cm-kit reaches it. `cm cmdb exchange write` puts it in front of a document item's place in `document-revisions.csv`, so cm-kit finds the file. A place that is a whole path already is written as it is | Each place is written as it is |

## Manual Section

The section name is `manual`, and it is optional. `cm cmdb manual` reads it. A line gives a placeholder's name, such as `database` for `<database>`, and the value to show in its place. A value is text, in quotation marks. A `manual.bash` section gives a value to use in Bash commands where it differs, and a `manual.powershell` section one to use in PowerShell commands. The steps are under CMDB-kit Manual on Filled Manuals, in the Installation part of cm-kit's manual.

The Workspace, Database, and Model sections fill their own placeholders, such as `<database>` and `<sql-server>`, so the manual shows their values from those sections. A line of the `manual` section for one of them is shown in place of the section's value. A folder the section leaves out takes its place in the default layout, `C:\cm\kits\cmdb-kit` for the kit's folder. `cm cmdb start` writes the `kit-folder` and `docs-folder` lines into a new settings file, where the kit's folder has its manual.

`cm cmdb manual` refuses a line named `password` or `token`, and a value with a quotation mark in it. A password or a token does not go in the settings file.

```toml
[manual]
kit-folder = "C:\\work\\cmdb-kit"

[manual.bash]
kit-folder = "/c/work/cmdb-kit"
```
