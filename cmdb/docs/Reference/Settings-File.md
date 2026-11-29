# Settings File

The CMDB module reads its values from the `cmdb` section of cm-kit's settings, in cm-kit's workspace. The section is in `cm-local.toml` in the app's workspace, the file for what is true on the lead's computer alone, since the CM database is kept there. In a workspace with a single settings file, it is in `settings.toml`. `cm cmdb start` writes it. See CMDB Section on Workspaces, in the Installation part of cm-kit's manual. The workspace's name and network, and the `manual` lines, are cm-kit's own. See Settings File, in the Reference part of cm-kit's manual.

The section is in TOML. It starts with `[cmdb]`, and a line under it is a name, an equals sign, and a value. Text is in quotation marks, a number is plain, and `true` or `false` is plain. The module refuses a line it does not know, a value of the wrong kind, and a blank value, and names the line. It also refuses the section in both files at once. A model, data, or certificate path is from the workspace's `cmdb` folder unless it starts at a drive or at `/`.

## CMDB Section

The section name is `cmdb`. `server` and `database` are required. cm-kit's warehouse reads the CM database's name from the `database` line, and refuses a `warehouse.cm_database` line that names another.

| Line | Value | Default |
| --- | --- | --- |
| `server` | The SQL Server's host name | Required |
| `port` | The port the server listens on | `1433` |
| `database` | The CM database | Required |
| `authentication` | `sql` for a SQL login, or `windows` for the Windows account you are signed in as | `sql` |
| `user` | The login, for `sql` | Required for `sql` |
| `password_variable` | The name of the secret: Credential Manager keeps it as `cm-kit/` and this name, and a build passes it as a variable of this name | `CMDB_PASSWORD` |
| `rebuildable` | `true` where `cm cmdb rebuild` may drop and build the `cm` tables | `false` |
| `backup_folder` | The server's folder for backup files | The server's default backup folder |
| `rebuild_user` | The login `cm cmdb backup` and `cm cmdb rebuild` sign in as, for `sql`. Verifying a backup needs the right to create a database, so this login has the `dbcreator` role and is `db_owner` of the CM database, and the everyday login has neither | The `user` line |
| `rebuild_password_variable` | The name of the rebuild login's secret, read only where the section has a `rebuild_user` line. With that line left out, `cm cmdb backup` and `cm cmdb rebuild` sign in as the everyday login, with its secret | `CMDB_REBUILD_PASSWORD` |
| `certificate` | The file of the certificate of the authority that signed the SQL Server's certificate, such as your company's root certificate, in Base-64 form. With the line, the kit encrypts the connection and checks the server's certificate | The connection runs unencrypted |
| `model` | The model folder, with `schema-structure.json` and `schema-attributes.json` | `model`, in the workspace's `cmdb` folder |
| `data` | The data files' folder | `data` under the model folder |
| `library` | The folder of the definitive media library, as the computer that runs cm-kit reaches it. `cm cmdb exchange write` puts it in front of a document item's place in `document-revisions.csv`, so cm-kit finds the file. A place that is a whole path already is written as it is | Each place is written as it is |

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

Then add the line to the `cmdb` section.

```toml
[cmdb]
server = "<sql-server>"
database = "<database>"
authentication = "windows"
certificate = "<database-certificate>"
```

With the line, the kit checks that the `server` line is the name on the server's certificate. Write the server's full name, such as `sql01.example.com`, as the certificate names it. An address or a short name is refused, even when the network finds the server by it.
