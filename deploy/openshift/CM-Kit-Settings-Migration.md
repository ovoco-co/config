# Migrate cm-kit Settings For OpenShift

> The active 0.25.21 deployment uses
> `C:\cm\projects\cm-docker-settings\settings.toml` and
> `C:\cm\projects\cm-docker-settings\cm-local.toml`. This document is only for
> making a separate migration copy from the older workspace.

This procedure makes a separate settings copy for the cm-kit image built from `C:\cm\kits\config`. It does not change the live workspace at `C:\cm\projects\cm-workspace`.

The live workspace uses cm-kit 0.25.20 and has these files:

```text
C:\cm\projects\cm-workspace\settings.toml
C:\cm\projects\cm-workspace\cm-local.toml
C:\cm\projects\cm-workspace\workspace.toml
C:\cm\projects\cm-workspace\record.db
```

The current `config` checkout reports version 0.25.21 and uses the SQL Server as the system of record. Do not copy `record.db` into the new configuration until the installed kit and its migration path have been checked.

## Migration Values

Keep these values from the live settings:

```text
Azure DevOps collection: https://mpdv-ado-01.nos.boeing.com/Tomahawk
Settings repository: cm-settings
Settings branch: cm-settings-dev
SQL Server: SQL-S-22D501S.nos.boeing.com
SQL port: 1433
CM database: TMHK-Data-Dev
Certificate inside the container: /etc/ssl/certs/boeing-ca-bundle.pem
OpenShift project: mission-planing
Image: image-registry.openshift-image-registry.svc:5000/mission-planing/cm-kit:0.25.21
```

The live workspace currently uses Windows authentication. A Linux OpenShift container cannot use the workstation's Windows account through that setting.

Choose one authentication path before writing the OpenShift settings:

- Use an approved SQL login.
- Use a Linux-compatible identity method approved by the SQL Server administrator.
- Run the workload on a Windows-capable environment.

Do not continue with the current Windows authentication in a Linux container.

## Back Up The Live Workspace

Close cm-kit terminals and scheduled jobs before making the backup. Copy the workspace before creating the migration folder.

```powershell
$source = "C:\cm\projects\cm-workspace"
$stamp = Get-Date -Format yyyyMMdd-HHmmss
$backup = "C:\cm\projects\cm-workspace-backup-$stamp"

Copy-Item $source $backup -Recurse
Get-ChildItem $backup -Force
```

The backup contains `settings.toml`, `cm-local.toml`, `workspace.toml`, and `record.db`.

Do not delete the source workspace.

## Create The Migration Folder

Create a separate folder for the OpenShift configuration.

```powershell
$target = "C:\cm\projects\cm-openshift-settings"
New-Item -ItemType Directory -Force $target | Out-Null
```

Copy the live files into the migration folder so the values can be edited without changing the live workspace.

```powershell
Copy-Item C:\cm\projects\cm-workspace\settings.toml $target\settings.toml
Copy-Item C:\cm\projects\cm-workspace\cm-local.toml $target\cm-local.toml
```

Do not copy `record.db` into the migration folder.

## Remove Workstation Values

Open the copied files:

```powershell
notepad C:\cm\projects\cm-openshift-settings\settings.toml
notepad C:\cm\projects\cm-openshift-settings\cm-local.toml
```

Remove these workstation-only values from the OpenShift copy:

- The `[manual]` section.
- The `[kit]` section that names the local wheel folder.
- Clone paths under `C:/cm/projects`.
- ATC workstation paths.
- Build-agent paths.
- Arrival and transfer folders on the workstation.
- The Windows certificate path under `C:/Users/tf268e`.
- Any `record.db` or local workspace path setting.

Keep the Azure DevOps collection, settings repository, settings branch, repository entries, policies, intake values, release values, ATC values that the container needs, and platform values that the deployment uses.

## Write The Database Settings

The current `config` layout uses the database settings required by the installed 0.25.21 package. Use the settings reference in the `config` checkout to confirm the exact section and line names before saving the file.

For an approved SQL login, the database settings need the equivalent of:

```toml
[database]
server = "SQL-S-22D501S.nos.boeing.com"
port = 1433
cm_database = "TMHK-Data-Dev"
authentication = "sql"
user = "<sql-user>"
password_variable = "CM_DATABASE_PASSWORD"
certificate = "/etc/ssl/certs/boeing-ca-bundle.pem"
```

Replace `<sql-user>` with the login the SQL Server administrator gives you. Do not put the password in this file.

If the installed 0.25.21 package uses a different password variable, use that name in both the settings file and the OpenShift Secret. Do not mix the old 0.25.19 `CM_WAREHOUSE_PASSWORD` convention with the current package without checking the current settings reference.

## Write The Local Settings

The local file contains values specific to the OpenShift workload. Keep the certificate path inside the container and keep the output folder under the workspace.

Use the current `config` settings reference to confirm the accepted section names. The
current app file uses the split layout: `format = 2` with top-level
`[repositories.<name>]` tables. Do not add `[code].default` to that app file. The
intended local values are:

```toml
format = 1

[warehouse]
certificate = "/etc/ssl/certs/boeing-ca-bundle.pem"
```

If the current package places the certificate under `[database]` instead, keep it there and remove the duplicate `[warehouse]` line. A settings line must occur in the file the current package allows.

## Create The OpenShift Secret

Create the Secret with the variable names used by the migrated settings.

```powershell
$databasePassword = Read-Host "SQL Server password" -AsSecureString
$token = Read-Host "Azure DevOps token" -AsSecureString
$databasePasswordText = [System.Net.NetworkCredential]::new("", $databasePassword).Password
$tokenText = [System.Net.NetworkCredential]::new("", $token).Password

oc create secret generic cm-kit-secrets `
  --namespace mission-planing `
  --from-literal=CM_DATABASE_PASSWORD="$databasePasswordText" `
  --from-literal=CM_TOKEN="$tokenText"

Remove-Variable databasePassword, token, databasePasswordText, tokenText
```

Check the Secret without showing its values:

```powershell
oc describe secret cm-kit-secrets --namespace mission-planing
```

## Load The Boeing CA Certificate

Obtain the approved CA bundle from the network administrator. Do not use the workstation path inside the container.

```powershell
oc create configmap boeing-ca `
  --namespace mission-planing `
  --from-file=boeing-ca-bundle.pem=C:\path\to\boeing-ca-bundle.pem
```

The Job and CronJob templates must mount this ConfigMap at:

```text
/etc/ssl/certs/boeing-ca-bundle.pem
```

They must also set:

```text
SSL_CERT_FILE=/etc/ssl/certs/boeing-ca-bundle.pem
```

Do not deploy the jobs until the templates mount the certificate and set the environment variable.

## Build A Settings ConfigMap

The current chart creates its settings ConfigMap from Helm values. Do not create a second ConfigMap with the same name unless the chart is changed to reference it.

Paste the migrated files into a private values file:

```yaml
settings:
  app: |
    # Paste the migrated settings.toml here, indented four spaces.
  local: |
    # Paste the migrated cm-local.toml here, indented four spaces.

secret:
  name: cm-kit-secrets

workspace:
  repository: Route-Planner
```

Use the repository the settings file lists as the default when the settings check requires one.

## Validate Before Deployment

Install the current package environment or use the image. Check the settings without changing the live workspace.

```powershell
$env:CM_WORKSPACE = "C:\cm\projects\cm-openshift-settings"
C:\cm\kits\config\.venv\Scripts\cm.exe settings check --repository Route-Planner
C:\cm\kits\config\.venv\Scripts\cm.exe database status
Remove-Item Env:CM_WORKSPACE
```

If the command reports an unknown section or line, correct the migration copy. Do not remove the line from the live workspace until the migration copy passes.

The Linux container must also be able to resolve and reach the SQL Server:

```powershell
oc run sql-network-test `
  --rm `
  -it `
  --restart=Never `
  --image=image-registry.openshift-image-registry.svc:5000/mission-planing/cm-kit:0.25.21 `
  --command -- `
  python3.13 -c "import socket; print(socket.create_connection(('SQL-S-22D501S.nos.boeing.com', 1433), 10))"
```

This checks TCP access only. It does not check the SQL login or the certificate.

## Workspace Storage

The 0.25.20 workspace contains `record.db`. The current `config` architecture does not use it. Do not mount the live `record.db` into the 0.25.21 image.

If the migration proves that a compatibility run is required, make a separate `ReadWriteOnce` PVC and copy the backed-up database into a trial workspace. Run one image version against that copy only.

## Deployment Gate

Deploy only after these checks pass:

- The migrated settings pass the current package's settings check.
- The SQL Server administrator has approved the authentication method.
- The OpenShift project can reach `SQL-S-22D501S.nos.boeing.com:1433`.
- The Boeing CA ConfigMap is mounted at the container path.
- The runtime Secret has the variable names the settings use.
- The database migration command is understood for the installed package.
- The deployment does not run the live 0.25.20 `record.db` with the 0.25.21 image.
- Every Job or CronJob pod specifies `seccompProfile.type: RuntimeDefault` so it
  complies with the OpenShift `restricted` Pod Security profile.

Keep the live workspace unchanged until the OpenShift trial completes and the results are reviewed.
