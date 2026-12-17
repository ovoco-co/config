# cm-kit SQLite Trial On OpenShift

> Historical alternate procedure. Keep this 0.25.20 trial separate from the active
> 0.25.21 SQL-backed deployment, its `cm-share` PVC, and the settings under
> `C:\cm\projects\cm-docker-settings`.

This guide runs cm-kit 0.25.20 with a SQLite `record.db` store in the OpenShift project `mission-planing`.

Use this only as a temporary trial while the SQL Server deployment is being prepared. Keep it separate from the current `config` 0.25.21 image and from the live workspace at `C:\cm\projects\cm-workspace`.

## Version Boundary

Use the same release for the image, settings, workspace pin, and `record.db`:

```text
cm-kit image: 0.25.20
workspace pin: 0.25.20
store: record.db
SQL Server: not used by this trial
```

Do not mount the live `record.db` into the 0.25.21 image.

## Values

| Value | Example | Meaning |
| --- | --- | --- |
| `<namespace>` | `mission-planing` | The OpenShift project |
| `<image-tag>` | `0.25.20-sqlite-trial` | The separate image tag |
| `<workspace-pvc>` | `cm-kit-sqlite-workspace` | The persistent volume claim |
| `<repository>` | `Route-Planner` | The default repository in the settings |

## OpenShift Access

```powershell
oc project mission-planing
oc whoami
oc project
oc version
```

Check the permissions:

```powershell
oc auth can-i create configmap
oc auth can-i create secret
oc auth can-i create job
oc auth can-i create pvc
oc auth can-i get pods
```

Each command should answer `yes`.

## Source Checkout

Use a checkout of the 0.25.20 release, not the current `config` checkout:

```powershell
Set-Location C:\cm\kits\cm-kit
git fetch --tags
git checkout Release-cm-kit-0.25.20-ER-B1
Get-Content VERSION
```

The last command must show:

```text
0.25.20
```

## Build The Trial Image

Build the wheels required by cm-kit 0.25.20. Use the Linux-compatible dependencies required by the base image.

```powershell
python -m pip install build
python -m build --wheel . --outdir dist
python -m build --wheel .\core --outdir dist
python -m build --wheel .\cmdb --outdir dist
python -m build --wheel .\platform --outdir dist
```

Check the wheel names:

```powershell
Get-ChildItem .\dist\*.whl | Select-Object -ExpandProperty Name
```

Create a separate OpenShift BuildConfig and tag. Do not reuse `cm-kit:0.25.21`.

```powershell
oc delete buildconfig cm-kit-02520 --ignore-not-found
oc delete imagestream cm-kit-02520 --ignore-not-found

oc new-build `
  --name=cm-kit-02520 `
  --binary `
  --strategy=docker `
  --to=cm-kit-02520:0.25.20-sqlite-trial
```

Read the Dockerfile from the 0.25.20 checkout. If the Dockerfile is not at the repository root, patch its contents into the BuildConfig as the current OpenShift build requires.

```powershell
$dockerfile = Get-Content .\Dockerfile -Raw
$patch = @{ spec = @{ source = @{ dockerfile = $dockerfile } } } |
  ConvertTo-Json -Depth 10
$patch | Set-Content .\dockerfile-patch-02520.json -Encoding UTF8

oc patch buildconfig cm-kit-02520 `
  --type=merge `
  --patch-file .\dockerfile-patch-02520.json

Remove-Item .\dockerfile-patch-02520.json
```

Start the build from the 0.25.20 repository root:

```powershell
oc start-build cm-kit-02520 `
  --from-dir=C:\cm\kits\cm-kit `
  --follow `
  --wait
```

Check the image:

```powershell
oc get builds
oc get imagestream cm-kit-02520
oc describe istag cm-kit-02520:0.25.20-sqlite-trial
```

## Test The Image

The image already has `ENTRYPOINT ["cm"]`. Pass the command arguments after `--`.

```powershell
oc run cm-kit-02520-version `
  --rm `
  -it `
  --restart=Never `
  --image=image-registry.openshift-image-registry.svc:5000/mission-planing/cm-kit-02520:0.25.20-sqlite-trial `
  -- --version
```

The Pod must report cm-kit `0.25.20`, then OpenShift deletes the Pod.

## Create A Trial Workspace

Do not use `C:\cm\projects\cm-workspace` directly. Make a separate copy on the workstation:

```powershell
$trial = "C:\cm\projects\cm-workspace-openshift-02520"
New-Item -ItemType Directory -Force $trial | Out-Null

Copy-Item C:\cm\projects\cm-workspace\settings.toml $trial\settings.toml
Copy-Item C:\cm\projects\cm-workspace\cm-local.toml $trial\cm-local.toml
Copy-Item C:\cm\projects\cm-workspace\workspace.toml $trial\workspace.toml
Copy-Item C:\cm\projects\cm-workspace\record.db $trial\record.db -Force
```

The copy contains the store and settings. Do not run a desktop cm-kit command against this copy while OpenShift uses it.

## Create The Workspace PVC

Create a `ReadWriteOnce` PVC. Replace `<storage-class>` with the storage class approved for the project.

Save this as `cm-kit-sqlite-pvc.yaml`:

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: cm-kit-sqlite-workspace
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 5Gi
  storageClassName: <storage-class>
```

Apply it:

```powershell
oc apply -f .\cm-kit-sqlite-pvc.yaml
oc get pvc cm-kit-sqlite-workspace
```

Continue when the PVC shows `Bound`.

## Copy The Workspace Into The PVC

Start a temporary Pod with the PVC mounted. Use the 0.25.20 image and keep the Pod alive for the copy:

```powershell
oc run cm-kit-02520-copy `
  --restart=Never `
  --image=image-registry.openshift-image-registry.svc:5000/mission-planing/cm-kit-02520:0.25.20-sqlite-trial `
  --overrides='{"spec":{"containers":[{"name":"copy","image":"image-registry.openshift-image-registry.svc:5000/mission-planing/cm-kit-02520:0.25.20-sqlite-trial","command":["sh","-c","sleep 3600"],"volumeMounts":[{"name":"workspace","mountPath":"/workspace"}]}],"volumes":[{"name":"workspace","persistentVolumeClaim":{"claimName":"cm-kit-sqlite-workspace"}}]}}'
```

Wait for the Pod:

```powershell
oc wait --for=condition=Ready pod/cm-kit-02520-copy --timeout=10m
```

Copy the trial workspace into the PVC:

```powershell
oc cp C:\cm\projects\cm-workspace-openshift-02520\. `
  mission-planing/cm-kit-02520-copy:/workspace
```

Check the files:

```powershell
oc exec cm-kit-02520-copy -- ls -la /workspace
```

The listing must include `settings.toml`, `cm-local.toml`, `workspace.toml`, and `record.db`.

Delete the copy Pod after the files are in the PVC:

```powershell
oc delete pod cm-kit-02520-copy
```

## Create The Azure DevOps Secret

The trial needs the token variable named by the 0.25.20 settings. The usual name is `CM_TOKEN`.

```powershell
$token = Read-Host "Azure DevOps token" -AsSecureString
$tokenText = [System.Net.NetworkCredential]::new("", $token).Password

oc create secret generic cm-kit-02520-secrets `
  --namespace mission-planing `
  --from-literal=CM_TOKEN="$tokenText"

Remove-Variable token, tokenText
```

Check the Secret without displaying its value:

```powershell
oc describe secret cm-kit-02520-secrets
```

## Mount The CA Certificate

If Azure DevOps uses the Boeing private CA, create a ConfigMap from the approved CA bundle:

```powershell
oc create configmap boeing-ca `
  --namespace mission-planing `
  --from-file=boeing-ca-bundle.pem=C:\path\to\boeing-ca-bundle.pem
```

The Job must mount it at:

```text
/etc/ssl/certs/boeing-ca-bundle.pem
```

and set:

```text
SSL_CERT_FILE=/etc/ssl/certs/boeing-ca-bundle.pem
```

## Run The Work Item Load

Create a one-off Job with the PVC and Secret. Save this as `cm-kit-02520-work-items.yaml` after replacing the storage and certificate details as needed:

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: cm-kit-02520-work-items
spec:
  backoffLimit: 0
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: cm-kit
          image: image-registry.openshift-image-registry.svc:5000/mission-planing/cm-kit-02520:0.25.20-sqlite-trial
          command: ["cm"]
          args: ["record", "load", "work-items"]
          env:
            - name: CM_WORKSPACE
              value: /workspace
            - name: SSL_CERT_FILE
              value: /etc/ssl/certs/boeing-ca-bundle.pem
          envFrom:
            - secretRef:
                name: cm-kit-02520-secrets
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            seccompProfile:
              type: RuntimeDefault
            capabilities:
              drop: [ALL]
          volumeMounts:
            - name: workspace
              mountPath: /workspace
            - name: boeing-ca
              mountPath: /etc/ssl/certs/boeing-ca-bundle.pem
              subPath: boeing-ca-bundle.pem
      volumes:
        - name: workspace
          persistentVolumeClaim:
            claimName: cm-kit-sqlite-workspace
        - name: boeing-ca
          configMap:
            name: boeing-ca
```

If the certificate is not needed, remove the `SSL_CERT_FILE` environment entry, certificate volume mount, and `boeing-ca` volume.

Apply and inspect the Job:

```powershell
oc apply -f .\cm-kit-02520-work-items.yaml
oc wait --for=condition=complete job/cm-kit-02520-work-items --timeout=50m
oc logs job/cm-kit-02520-work-items
```

## Run The Code Load

Run the code load after the work-item load completes:

```powershell
oc create job cm-kit-02520-code --from=job/cm-kit-02520-work-items
```

Edit the created Job so its arguments are:

```text
cm record load code
```

Alternatively, create a second manifest with the same Pod template and these arguments:

```yaml
args: ["record", "load", "code"]
```

Run it:

```powershell
oc apply -f .\cm-kit-02520-code.yaml
oc wait --for=condition=complete job/cm-kit-02520-code --timeout=50m
oc logs job/cm-kit-02520-code
```

## Run The Change Listing

Run the read-only change listing against the same PVC:

```powershell
oc create job cm-kit-02520-change-list `
  --image=image-registry.openshift-image-registry.svc:5000/mission-planing/cm-kit-02520:0.25.20-sqlite-trial `
  -- cm change list
```

The Job must use the same `CM_WORKSPACE=/workspace` and PVC mount as the load Jobs. Use a manifest copied from the work-item Job and change only the arguments to:

```yaml
args: ["change", "list"]
```

## SQLite Safety

Use one writer at a time. Do not run the work-item and code loads simultaneously. Set `concurrencyPolicy: Forbid` when these Jobs become a CronJob.

Do not place `record.db` on an SMB share. Use the `ReadWriteOnce` PVC.

Do not run a desktop cm-kit command against the copied database while an OpenShift Job uses it.

## Check The Trial

```powershell
oc get jobs
oc get pods
oc get pvc cm-kit-sqlite-workspace
oc get events --sort-by=.lastTimestamp
```

Inspect a failure:

```powershell
oc describe job <job-name>
oc logs job/<job-name>
```

A successful trial has a bound PVC, a completed work-item load, a completed code load, and a change listing that reads the stored records.

## Cleanup

Remove Jobs and the PVC when the trial is no longer needed:

```powershell
oc delete job `
  cm-kit-02520-work-items, `
  cm-kit-02520-code, `
  cm-kit-02520-change-list `
  --ignore-not-found

oc delete pvc cm-kit-sqlite-workspace --ignore-not-found
oc delete secret cm-kit-02520-secrets --ignore-not-found
oc delete configmap boeing-ca --ignore-not-found
oc delete buildconfig cm-kit-02520 --ignore-not-found
oc delete imagestream cm-kit-02520 --ignore-not-found
```

Keep the workstation's original `C:\cm\projects\cm-workspace` unchanged.
