# cm-kit On OpenShift

The active deployment is cm-kit 0.25.21. Its settings files are
`C:\cm\projects\cm-docker-settings\settings.toml` and
`C:\cm\projects\cm-docker-settings\cm-local.toml`; do not substitute the older
`C:\cm\projects\cm-workspace` files.

This guide builds the cm-kit image and installs its Helm chart in the OpenShift project `mission-planing`. The build pulls the approved Boeing CWG Python image and stores the finished cm-kit image in the project.

The source checkout is `C:\cm\kits\config`.

## Image Build

Build the package wheels from the repository root. The Dockerfile copies wheels from `dist`.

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

The dependency wheels must be Linux-compatible; do not continue if a wheel has a
`win_amd64` tag. The Dockerfile installs only from `dist` with `--no-index`, so the
OpenShift builder does not need DNS or access to a Python package index.

Create or refresh the binary BuildConfig:

```powershell
oc project mission-planing
oc delete buildconfig cm-kit --ignore-not-found
oc delete imagestream cm-kit --ignore-not-found
oc new-build `
  --name=cm-kit `
  --binary `
  --strategy=docker `
  --to=cm-kit:0.25.21
```

Patch the Dockerfile source and the base-image build argument. The `oc` client used by this project does not accept `--dockerfile` with `--binary`.

```powershell
$dockerfile = Get-Content .\deploy\container\Dockerfile -Raw
$patch = @{
    spec = @{
        source = @{ dockerfile = $dockerfile }
        strategy = @{
            dockerStrategy = @{
                buildArgs = @(
                    @{
                        name = "BASE"
                        value = "registry.web.boeing.com/container/images/stack/ubi10-python313:10.2-1779778629-1-4"
                    }
                )
                pullSecret = @{ name = "sres-artifactory" }
            }
        }
    }
} | ConvertTo-Json -Depth 12

$patch | Set-Content .\buildconfig-patch.json -Encoding UTF8
oc patch buildconfig cm-kit --type=merge --patch-file .\buildconfig-patch.json
Remove-Item .\buildconfig-patch.json
```

Link the SRES pull Secret to the builder:

```powershell
oc secrets link builder sres-artifactory --for=pull --namespace mission-planing
```

Check the stored settings:

```powershell
oc get buildconfig cm-kit -o jsonpath='{.spec.strategy.dockerStrategy.pullSecret.name}'
oc get buildconfig cm-kit -o jsonpath='{.spec.strategy.dockerStrategy.buildArgs}'
oc get buildconfig cm-kit -o jsonpath='{.spec.source.dockerfile}'
```

The stored Dockerfile must contain `python3.13 -m pip install` and `--no-index`.
The approved `ubi10-python313` image is supplied separately through the stored
`BASE` build argument.

Start the binary build from the repository root:

```powershell
oc start-build cm-kit `
  --from-dir=C:\cm\kits\config `
  --follow `
  --wait
```

Check the ImageStream tag:

```powershell
oc describe istag cm-kit:0.25.21
```

## Image Smoke Test

The image entrypoint is `cm`. Pass cm-kit arguments after `--`:

```powershell
oc run cm-kit-version `
  --rm `
  -it `
  --restart=Never `
  --image=image-registry.openshift-image-registry.svc:5000/mission-planing/cm-kit:0.25.21 `
  -- --version
```

Do not write `-- cm --version`. That would run `cm cm --version`.

## Settings And Secret

Create the ConfigMap from the active deployment files in
`C:\cm\projects\cm-docker-settings`. They use the split settings layout: `format = 2`
with top-level `[repositories.<name>]` tables. Do not add `[code].default` to the app
file or substitute the older `C:\cm\projects\cm-workspace` files.

```powershell
oc create configmap cm-settings `
  --namespace mission-planing `
  --from-file=settings.toml=C:\cm\projects\cm-docker-settings\settings.toml `
  --from-file=cm-local.toml=C:\cm\projects\cm-docker-settings\cm-local.toml `
  --dry-run=client -o yaml | oc apply -f -
```

Create or update the Secret with the variable names the settings use:

```powershell
$token = Read-Host "Azure DevOps PAT" -AsSecureString
$tokenText = [System.Net.NetworkCredential]::new("", $token).Password
$sqlPassword = Read-Host "SQL Server password" -AsSecureString
$sqlPasswordText = [System.Net.NetworkCredential]::new("", $sqlPassword).Password

oc create secret generic cm-secrets `
  --namespace mission-planing `
  --from-literal=CM_TOKEN="$tokenText" `
  --from-literal=CM_DATABASE_PASSWORD="$sqlPasswordText" `
  --dry-run=client -o yaml | oc apply -f -

Remove-Variable token, tokenText, sqlPassword, sqlPasswordText
```

Check its keys without displaying values:

```powershell
oc describe secret cm-secrets --namespace mission-planing
```

## Chart Install

The chart expects `cm-settings`, `cm-secrets`, and the `cm-share` PVC. The current
cluster uses `ocs-storagecluster-cephfs` for shared files; `cm-share` must be a
`ReadWriteMany` claim and must be `Bound` before installing the chart.

```powershell
oc get pvc cm-share --namespace mission-planing
```

Check Helm:

```powershell
helm version
```

Lint and render the official chart:

```powershell
Set-Location C:\cm\kits\config
helm lint .\deploy\helm\cm-kit
helm template cm-kit .\deploy\helm\cm-kit --set image.repository=image-registry.openshift-image-registry.svc:5000/mission-planing/cm-kit --set image.tag=0.25.21
```

Install it:

```powershell
helm upgrade --install cm-kit .\deploy\helm\cm-kit `
  --namespace mission-planing `
  --set image.repository=image-registry.openshift-image-registry.svc:5000/mission-planing/cm-kit `
  --set image.tag=0.25.21 `
  --wait `
  --timeout 30m
```

The chart runs the database upgrade, starts the CMDB model, applies the CMDB tables, and then enables the scheduled Jobs.
The pod template sets `runAsNonRoot` and
`seccompProfile.type: RuntimeDefault` for the OpenShift `restricted` Pod Security
profile. It does not set a fixed UID/GID; OpenShift assigns the namespace-approved
UID range through its security context constraint.

If a previous install or upgrade failed, delete only the failed hook Job before retrying:

```powershell
oc delete job cm-upgrade-0-25-21 --namespace mission-planing --ignore-not-found
```

## Checks

```powershell
oc get jobs,cronjobs,pods --namespace mission-planing
oc logs job/cm-upgrade-0-25-21 --namespace mission-planing
```

Run a scheduled load by hand:

```powershell
oc create job load-now --from=cronjob/load-work-items --namespace mission-planing
oc wait --for=condition=complete job/load-now --namespace mission-planing --timeout=10m
oc logs job/load-now --namespace mission-planing
```

The cm-kit Jobs need no Service or Route. They run commands and stop.
