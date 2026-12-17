# cm-kit On OpenShift — legacy workspace reference

> This document describes the older 0.25.20 `C:\cm\projects\cm-workspace` and SQLite
> context. It is not the active 0.25.21 deployment procedure. Use
> `CM-Kit-OpenShift-Runbook.md` for the current deployment and
> `C:\cm\projects\cm-docker-settings` for the active settings.

This guide runs the cm-kit workspace at `C:\cm\projects\cm-workspace` in the OpenShift project `mission-planing`.

The project display name is `mission-planning`. OpenShift commands and image paths use the internal project name, `mission-planing`.

The workspace currently uses cm-kit 0.25.20 settings. Its SQL Server is already running outside OpenShift.

## Actual Workspace Files

The source workspace has these files:

```text
C:\cm\projects\cm-workspace\settings.toml
C:\cm\projects\cm-workspace\cm-local.toml
C:\cm\projects\cm-workspace\workspace.toml
C:\cm\projects\cm-workspace\record.db
```

Read them before preparing the deployment values:

```powershell
Get-Content C:\cm\projects\cm-workspace\settings.toml
Get-Content C:\cm\projects\cm-workspace\cm-local.toml
Get-Content C:\cm\projects\cm-workspace\workspace.toml
```

The actual settings identify:

```toml
[warehouse]
server = "SQL-S-22D501S.nos.boeing.com"
authentication = "windows"
cm_database = "TMHK-Data-Dev"

[cmdb]
server = "SQL-S-22D501S.nos.boeing.com"
database = "TMHK-Data-Dev"
port = 1433
authentication = "windows"
certificate = "C:/Users/tf268e/.ssl/certs/boeing-ca-bundle.pem"
```

The local settings also name the certificate:

```toml
[warehouse]
certificate = "C:/Users/tf268e/.ssl/certs/boeing-ca-bundle.pem"
```

## Deployment Blocker

The actual workspace uses Windows authentication for SQL Server. A Linux OpenShift container cannot use the workstation's Windows account through this setting.

Do not deploy this workspace unchanged. Choose one of these paths first:

1. Give the OpenShift workload a SQL login and change the container settings to SQL authentication.
2. Use a supported Linux-compatible identity method approved by the SQL Server administrator.
3. Run the workload on a Windows-capable environment that can use the required Windows authentication.

The SQL Server certificate path also points to a Windows workstation path. A container needs the Boeing CA certificate mounted at a Linux path, such as `/etc/ssl/certs/boeing-ca-bundle.pem`, and the settings must use that path.

## Workspace Storage

The actual 0.25.20 workspace contains `record.db`. SQLite requires persistent storage. Do not put `record.db` on an SMB share.

The OpenShift deployment therefore needs a `ReadWriteOnce` PVC for the workspace. Mount it at `/workspace`, then place these files on it:

```text
/workspace/settings.toml
/workspace/cm-local.toml
/workspace/workspace.toml
/workspace/record.db
/workspace/output/
```

The existing workspace should not be copied into a second running instance. Make a separate trial workspace and use a backup before copying `record.db`.

## OpenShift Access

```powershell
oc project mission-planing
oc whoami
oc project
oc version
oc status
```

Check permissions:

```powershell
oc auth can-i create configmap
oc auth can-i create secret
oc auth can-i create job
oc auth can-i create cronjob
oc auth can-i create buildconfig
oc auth can-i create imagestream
oc auth can-i create pvc
oc auth can-i get pods
```

Each command should answer `yes`.

Check quota and storage:

```powershell
oc get resourcequota
oc get limitrange
oc get pvc
oc get serviceaccounts
```

## Source Checkout

Use the active source checkout:

```powershell
Set-Location C:\cm\kits\config
Get-Content VERSION
Get-ChildItem packages
Get-ChildItem deploy -Recurse -File
```

The current deployment files are under `deploy/`. The active deployment settings are
under `C:\cm\projects\cm-docker-settings`; the `cm-workspace` paths below describe the
older workspace only.

## Build The Image

Build the four package wheels and Linux-compatible SQL Server dependencies:

```powershell
Set-Location C:\cm\kits\config
python -m build --wheel packages/core --outdir dist
python -m build --wheel packages/cm --outdir dist
python -m build --wheel packages/cmdb --outdir dist
python -m pip download `
  --only-binary=:all: `
  --platform manylinux_2_17_x86_64 `
  --python-version 313 `
  --implementation cp `
  --dest dist `
  python-tds pyOpenSSL
Get-ChildItem .\dist\*.whl | Select-Object -ExpandProperty Name
```

Do not continue when a dependency wheel has a `win_amd64` tag.

The approved CWG base image is:

```text
registry.web.boeing.com/container/images/stack/ubi10-python313:10.2-1779778629-1-4
```

Create the binary OpenShift build. This `oc` client does not accept `--dockerfile` together with `--binary`. Create the binary BuildConfig first, then patch its Dockerfile source. Upload the repository root because the Dockerfile copies wheels from `dist`.

```powershell
oc delete buildconfig cm-kit --ignore-not-found
oc delete imagestream cm-kit --ignore-not-found

oc new-build `
  --name=cm-kit `
  --binary `
  --strategy=docker `
  --to=cm-kit:0.25.21

$dockerfile = Get-Content .\deploy\container\Dockerfile -Raw

if ($dockerfile -notmatch 'ARG BASE=python:3\.13-slim') {
    throw 'The Dockerfile does not define the expected BASE build argument.'
}
if ($dockerfile -notmatch 'python3\.13\s+-m\s+pip\s+install') {
    throw 'The Dockerfile does not use python3.13 for pip.'
}
if ($dockerfile -notmatch '--no-index') {
    throw 'The Dockerfile must install from the uploaded wheel directory without an index.'
}

$patch = @{ spec = @{ source = @{ dockerfile = $dockerfile } } } |
  ConvertTo-Json -Depth 10
$patch | Set-Content .\dockerfile-patch.json -Encoding UTF8

oc patch buildconfig cm-kit `
  --type=merge `
  --patch-file .\dockerfile-patch.json

$basePatch = @{
    spec = @{
        strategy = @{
            dockerStrategy = @{
                buildArgs = @(
                    @{
                        name = 'BASE'
                        value = 'registry.web.boeing.com/container/images/stack/ubi10-python313:10.2-1779778629-1-4'
                    }
                )
            }
        }
    }
} | ConvertTo-Json -Depth 10
$basePatch | Set-Content .\base-image-patch.json -Encoding UTF8
oc patch buildconfig cm-kit `
  --type=merge `
  --patch-file .\base-image-patch.json

oc secrets link builder sres-artifactory --for=pull

oc patch buildconfig cm-kit `
  --type=merge `
  -p '{"spec":{"strategy":{"dockerStrategy":{"pullSecret":{"name":"sres-artifactory"}}}}}'

Remove-Item .\dockerfile-patch.json
Remove-Item .\base-image-patch.json

$storedDockerfile = oc get buildconfig cm-kit `
  -o jsonpath='{.spec.source.dockerfile}'
$storedDockerfile
if ($storedDockerfile -notmatch 'ARG BASE=python:3\.13-slim') {
    throw 'The BuildConfig Dockerfile does not define the expected BASE build argument.'
}
if ($storedDockerfile -notmatch 'python3\.13\s+-m\s+pip\s+install') {
    throw 'The BuildConfig does not use python3.13 for pip.'
}
if ($storedDockerfile -notmatch '--no-index') {
    throw 'The BuildConfig Dockerfile must install from the uploaded wheel directory without an index.'
}
$storedBuildArgs = oc get buildconfig cm-kit `
  -o jsonpath='{.spec.strategy.dockerStrategy.buildArgs}'
$storedBuildArgs
if ($storedBuildArgs -notmatch 'ubi10-python313:10\.2-1779778629-1-4') {
    throw 'The BuildConfig does not set the approved CWG base image build argument.'
}
```

The stored Dockerfile keeps `ARG BASE=python:3.13-slim`; the BuildConfig's `BASE` argument must contain the approved `ubi10-python313:10.2-1779778629-1-4` image. The pull Secret command should return `sres-artifactory`:

```powershell
oc get buildconfig cm-kit `
  -o jsonpath='{.spec.strategy.dockerStrategy.pullSecret.name}'
```

Start the build:

```powershell
oc start-build cm-kit `
  --from-dir=C:\cm\kits\config `
  --follow `
  --wait
```

Check the image:

```powershell
oc get buildconfig cm-kit
oc get builds
oc get imagestream cm-kit
oc describe istag cm-kit:0.25.21
```

Test the image's version command. The image already has `ENTRYPOINT ["cm"]`, so pass `--version` after the `--`. Do not write `cm --version`, which would run `cm cm --version`.

```powershell
oc run cm-kit-version `
  --rm `
  -it `
  --restart=Never `
  --image=image-registry.openshift-image-registry.svc:5000/mission-planing/cm-kit:0.25.21 `
  -- --version
```

The Pod prints `cm` and version `0.25.21`, then OpenShift deletes the Pod.

The image is available from the project registry at:

```text
default-route-openshift-image-registry.apps.kcs-td-clt.k8s.boeing.com/mission-planing/cm-kit:0.25.21
```

If the build reports `open /tmp/build/inputs/Dockerfile: no such file or directory`, the Dockerfile was not stored in the BuildConfig. Delete the BuildConfig and ImageStream, repeat the create-and-patch commands, and upload `C:\cm\kits\config` again. Do not start the build from `deploy\container`, because that omits `dist`.

## Settings And Secrets

The deployment settings source is `C:\cm\projects\cm-docker-settings`. Use its
`settings.toml` and `cm-local.toml` for the ConfigMap. This is the split settings
layout: `settings.toml` uses `format = 2` and top-level `[repositories.<name>]`
tables; do not add `[code].default` to that app file. Do not substitute the older
`C:\cm\projects\cm-workspace` files or upload files containing Windows-only paths.

For a SQL-authenticated container trial, create a separate settings copy with:

```toml
[warehouse]
server = "SQL-S-22D501S.nos.boeing.com"
cm_database = "TMHK-Data-Dev"
authentication = "sql"
user = "<sql-user>"

[cmdb]
server = "SQL-S-22D501S.nos.boeing.com"
database = "TMHK-Data-Dev"
port = 1433
authentication = "sql"
user = "<sql-user>"
certificate = "/etc/ssl/certs/boeing-ca-bundle.pem"
```

Ask the SQL Server administrator for the approved SQL login and password variable names. Do not invent a password or put one in a ConfigMap.

Create the runtime Secret with the variable names the trial settings use:

```powershell
$password = Read-Host "SQL Server password" -AsSecureString
$passwordText = [System.Net.NetworkCredential]::new("", $password).Password
$token = Read-Host "Azure DevOps token" -AsSecureString
$tokenText = [System.Net.NetworkCredential]::new("", $token).Password

oc create secret generic cm-kit-secrets `
  --from-literal=CM_DATABASE_PASSWORD="$passwordText" `
  --from-literal=CM_TOKEN="$tokenText"

Remove-Variable password, passwordText, token, tokenText
```

Check the Secret without printing its values:

```powershell
oc describe secret cm-kit-secrets
```

## Certificate

Create a ConfigMap from the approved Boeing CA certificate. Use the actual certificate file supplied by the network team:

```powershell
oc create configmap boeing-ca `
  --from-file=boeing-ca-bundle.pem=C:\path\to\boeing-ca-bundle.pem
```

Mount it into the Job and set the environment variable:

```text
SSL_CERT_FILE=/etc/ssl/certs/boeing-ca-bundle.pem
```

The Helm templates need a certificate-volume option before this step can run. Do not mount the workstation path into a Linux container.

## Workspace PVC

The current OpenShift project has no PVC. Request or create a `ReadWriteOnce` PVC with the storage administrator. The PVC must have enough space for `record.db`, backups, and output.

Check it:

```powershell
oc get pvc
```

The claim must show `Bound` before the workspace Job runs.

## Helm

Check the local Helm command:

```powershell
Get-Command helm -ErrorAction SilentlyContinue
helm version
```

The chart's pod template sets `runAsNonRoot` and
`seccompProfile.type: RuntimeDefault` for the OpenShift `restricted` Pod Security
profile. Do not set a fixed UID/GID: this namespace's SCC assigns the pod identity
from its namespace range. Run the lint and render checks before installing:

```powershell
Set-Location C:\cm\kits\config
helm lint .\deploy\helm\cm-kit
helm template cm-kit .\deploy\helm\cm-kit `
  --namespace mission-planing `
  --set image.repository=image-registry.openshift-image-registry.svc:5000/mission-planing/cm-kit `
  --set image.tag=0.25.21
```

The OpenShift console's Helm feature does not install `helm.exe` in PowerShell.

The current chart was designed for the SQL Server-backed `config` architecture. It still needs a 0.25.20-compatible workspace volume, Windows-authentication replacement, and certificate mount before it can run this actual workspace safely. Do not install it against `C:\cm\projects\cm-workspace` as it stands.

## Project Name

Use the internal project name in commands and image paths:

```text
mission-planing
image-registry.openshift-image-registry.svc:5000/mission-planing/cm-kit:0.25.20
```

The dashboard display name is:

```text
mission-planning
```
