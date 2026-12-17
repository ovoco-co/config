# cm-kit OpenShift Deployment Runbook

Ordered procedure for cm-kit 0.25.21 in project `mission-planing`.

Source checkout: `C:\cm\kits\config`.

Do not use the live Windows workspace settings unchanged. The OpenShift workload is Linux-based.

## 0. Prerequisites

Install `helm.exe` using Boeing's approved Artifactory procedure. Do not use an unapproved public package source.

```powershell
oc version
helm version
python --version
oc login <cluster-api>
oc project mission-planing
oc whoami
```

## 1. Build the wheels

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

Do not continue if a dependency wheel has a `win_amd64` tag. The build must have Linux-compatible wheels in `dist`.

## 2. Create the binary BuildConfig

```powershell
oc delete buildconfig cm-kit --ignore-not-found
oc delete imagestream cm-kit --ignore-not-found
oc new-build --name=cm-kit --binary --strategy=docker --to=cm-kit:0.25.21
```

## 3. Store and verify the Dockerfile

The Dockerfile must use `python3.13 -m pip` and `--no-index`. The approved Boeing image is supplied through the BuildConfig `BASE` argument.

```powershell
$dockerfile = Get-Content .\deploy\container\Dockerfile -Raw
if ($dockerfile -notmatch 'python3\.13\s+-m\s+pip\s+install') { throw 'Wrong pip command.' }
if ($dockerfile -notmatch '--no-index') { throw 'Offline installation is missing.' }

$patch = @{
  spec = @{
    source = @{ dockerfile = $dockerfile }
    strategy = @{ dockerStrategy = @{
      buildArgs = @(@{ name = 'BASE'; value = 'registry.web.boeing.com/container/images/stack/ubi10-python313:10.2-1779778629-1-4' })
      pullSecret = @{ name = 'sres-artifactory' }
    }}
  }
} | ConvertTo-Json -Depth 12

$patch | Set-Content .\buildconfig-patch.json -Encoding UTF8
oc patch buildconfig cm-kit --type=merge --patch-file .\buildconfig-patch.json
Remove-Item .\buildconfig-patch.json
oc secrets link builder sres-artifactory --for=pull --namespace mission-planing
```

Verify before building:

```powershell
oc get buildconfig cm-kit -o jsonpath='{.spec.source.dockerfile}'
oc get buildconfig cm-kit -o jsonpath='{.spec.strategy.dockerStrategy.buildArgs}'
oc get buildconfig cm-kit -o jsonpath='{.spec.strategy.dockerStrategy.pullSecret.name}'
```

The output must contain `python3.13 -m pip`, `--no-index`, `ubi10-python313:10.2-1779778629-1-4`, and `sres-artifactory`.

## 4. Build and smoke-test the image

Upload the repository root because the Dockerfile copies wheels from `dist`:

```powershell
oc start-build cm-kit --from-dir=C:\cm\kits\config --follow --wait
oc describe istag cm-kit:0.25.21
oc run cm-kit-version --rm -it --restart=Never `
  --image=image-registry.openshift-image-registry.svc:5000/mission-planing/cm-kit:0.25.21 `
  -- --version
```

## 5. Prepare runtime configuration

The settings source for this deployment is `C:\cm\projects\cm-docker-settings`. Use these files:

- `C:\cm\projects\cm-docker-settings\settings.toml`
- `C:\cm\projects\cm-docker-settings\cm-local.toml`

These are separate from the older `C:\cm\projects\cm-workspace` documentation. This deployment uses the split settings layout: `settings.toml` must use `format = 2` and top-level `[repositories.<name>]` tables. Do not add `[code].default` to the app file. Before uploading, confirm approved SQL authentication, `/workspace` container paths, and no workstation-only certificate paths.

```powershell
oc create configmap cm-settings --namespace mission-planing `
  --from-file=settings.toml=C:\cm\projects\cm-docker-settings\settings.toml `
  --from-file=cm-local.toml=C:\cm\projects\cm-docker-settings\cm-local.toml `
  --dry-run=client -o yaml | oc apply -f -
```

Create the runtime Secret:

```powershell
$token = Read-Host 'Azure DevOps token' -AsSecureString
$tokenText = [System.Net.NetworkCredential]::new('', $token).Password
$password = Read-Host 'SQL Server password' -AsSecureString
$passwordText = [System.Net.NetworkCredential]::new('', $password).Password
oc create secret generic cm-secrets --namespace mission-planing `
  --from-literal=CM_TOKEN="$tokenText" --from-literal=CM_DATABASE_PASSWORD="$passwordText" `
  --dry-run=client -o yaml | oc apply -f -
Remove-Variable token, tokenText, password, passwordText
```

Verify the required PVC exists and is Bound:

```powershell
oc get pvc cm-share --namespace mission-planing
```

The current cluster uses `ocs-storagecluster-cephfs` for this shared claim. Use
`ReadWriteMany`; do not use a fixed UID/GID in the chart because the namespace SCC
assigns the permitted UID range.

## 6. Validate and install Helm chart

The chart must render `runAsNonRoot` and `seccompProfile.type: RuntimeDefault`. Do not set a fixed UID or GID: this OpenShift namespace uses the SCC-assigned range `1001170000-1001179999`.

```powershell
Set-Location C:\cm\kits\config
helm lint .\deploy\helm\cm-kit
helm template cm-kit .\deploy\helm\cm-kit --namespace mission-planing `
  --set image.repository=image-registry.openshift-image-registry.svc:5000/mission-planing/cm-kit `
  --set image.tag=0.25.21
helm upgrade --install cm-kit .\deploy\helm\cm-kit --namespace mission-planing `
  --set image.repository=image-registry.openshift-image-registry.svc:5000/mission-planing/cm-kit `
  --set image.tag=0.25.21 --wait --timeout 30m
```

If the pre-upgrade hook previously failed, remove only the failed hook Job and rerun
the command after refreshing the ConfigMap:

```powershell
oc delete job cm-upgrade-0-25-21 --namespace mission-planing --ignore-not-found
```

## 7. Check the deployment

```powershell
oc get jobs,cronjobs,pods --namespace mission-planing
oc get events --sort-by=.lastTimestamp --namespace mission-planing
oc logs job/cm-upgrade-0-25-21 --namespace mission-planing
```

Do not start scheduled loads until the upgrade Job completes successfully.