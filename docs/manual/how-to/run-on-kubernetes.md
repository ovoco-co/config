# Run the kit on Kubernetes

The kit's scheduled work (the loads each hour, the warehouse and the settings check each
night) can run in a Kubernetes cluster instead of on someone's computer, as CronJobs from the
kit's Helm chart. The chart also updates the CM database's tables before each new version
starts, and, if your program runs its own build agents, can start one for each build waiting.

```mermaid
flowchart LR
    git["Settings in Git"] --> cm["ConfigMap<br/>cm-settings"]
    vault["Your secret store"] --> secret["Secret<br/>cm-secrets"]
    chart["The cm-kit chart"] --> hook["Database update<br/>before each version"]
    chart --> jobs["CronJobs<br/>loads, warehouse, settings check"]
    cm --> jobs
    secret --> jobs
    jobs --> sql[("The CM database")]
    jobs --> share["The file share<br/>output, evidence"]
```

Why it's built this way, step by step with the reasons, is in the
[Phase 11 design](../../architecture/phase-11-kubernetes.md). The chart is tested in CI on a
throwaway cluster with SQL Server, where its database update and a load run to completion.

You need:

- a cluster, with `kubectl` and `helm` signed in to it, and a namespace for the network;
- a registry the cluster pulls from, and the kit's wheels;
- the CM database, reachable from the cluster, and a login for the jobs;
- the program's settings files: `settings.toml`, and this network's `cm-local.toml`;
- a file share for the jobs' output, and its SMB CSI driver (see the design's step 3).

The commands below are for you to run; the manual's tests don't run them. Replace the example
names (`cm-unclass`, `registry.example.local`) with yours.

## Step 1: the namespace

```text
Bash and PowerShell:
kubectl create namespace cm-unclass
kubectl config set-context --current --namespace=cm-unclass
```

**Check:** `kubectl get namespace cm-unclass` shows `Active`.

## Step 2: the secrets

The jobs read the CM database's password and the Azure DevOps token as variables, named as the
settings name them (`CM_DATABASE_PASSWORD` and `CM_TOKEN` by default). Here they're made by
hand, typed hidden; in production they come from your secret store, through the External
Secrets Operator or the Secrets Store CSI Driver. The chart never makes or holds a secret.

```text
Bash:
read -rsp "CM database password: " CM_DATABASE_PASSWORD; echo
read -rsp "Azure DevOps token: " CM_TOKEN; echo
kubectl create secret generic cm-secrets \
  --from-literal=CM_DATABASE_PASSWORD="$CM_DATABASE_PASSWORD" \
  --from-literal=CM_TOKEN="$CM_TOKEN"
unset CM_DATABASE_PASSWORD CM_TOKEN
```

```text
PowerShell:
function Read-Secret($prompt) {
    $s = Read-Host $prompt -AsSecureString
    [System.Net.NetworkCredential]::new('', $s).Password
}
$env:CM_DATABASE_PASSWORD = Read-Secret "CM database password"
$env:CM_TOKEN = Read-Secret "Azure DevOps token"
kubectl create secret generic cm-secrets `
  --from-literal=CM_DATABASE_PASSWORD="$env:CM_DATABASE_PASSWORD" `
  --from-literal=CM_TOKEN="$env:CM_TOKEN"
Remove-Item Env:CM_DATABASE_PASSWORD, Env:CM_TOKEN
```

**Check:** `kubectl get secrets` lists `cm-secrets`, its values not shown.

## Step 3: the settings

Put the two settings files in a ConfigMap; in production your GitOps tool (Argo CD or Flux)
keeps it from Git. A job can't write to these files, so `cm-local.toml` carries the `[cmdb]`
section, even an empty one, and its folders point where the share is mounted: `output`, and
`/share/atc-evidence` for the ATC evidence.

```text
Bash and PowerShell:
kubectl create configmap cm-settings --from-file=settings.toml --from-file=cm-local.toml
```

**Check:** `kubectl describe configmap cm-settings` lists both files.

## Step 4: the image

Build the wheels, then the image from `deploy/container/Dockerfile`, and push it. A closed
network names its registry's copy of the base image with `--build-arg BASE=...`.

```text
Bash:
VERSION=$(cat VERSION)
for p in core cm cmdb; do python -m build --wheel "packages/$p" -o dist; done
docker build -f deploy/container/Dockerfile -t registry.example.local/cm-kit:"$VERSION" .
docker push registry.example.local/cm-kit:"$VERSION"
```

```text
PowerShell:
$Version = (Get-Content VERSION).Trim()
foreach ($p in 'core', 'cm', 'cmdb') { python -m build --wheel "packages/$p" -o dist }
docker build -f deploy/container/Dockerfile -t "registry.example.local/cm-kit:$Version" .
docker push "registry.example.local/cm-kit:$Version"
```

**Check:** `docker run --rm registry.example.local/cm-kit:<version>` prints `cm <version>`.

## Step 5: install the chart

The chart's values name the image, the ConfigMap, the Secret and the share's claim; their
defaults are in `deploy/helm/cm-kit/values.yaml`. Before the jobs are made, the chart's
database update runs once: the kit's migrations, then the CMDB's tables. Use a login allowed
to change tables for it, and take a backup first: the CMDB's update checks one is newer than
the last write.

```text
Bash and PowerShell:
helm install cm-kit deploy/helm/cm-kit --set image.repository=registry.example.local/cm-kit --wait --timeout 15m
```

**Check:** `kubectl get cronjobs` lists the six jobs with their schedules, and
`kubectl logs job/cm-upgrade-<version>` ends with the migrations it ran. If the update fails,
the tables are as they were and no job was made: read its log, fix the cause, and install
again.

## Step 6: run a job now

You don't have to wait for the schedule:

```text
Bash and PowerShell:
kubectl create job load-now --from=cronjob/load-work-items
kubectl logs -f job/load-now
```

**Check:** the log ends as the load does on a computer, and `kubectl get jobs` shows the job
complete. Each job keeps the safety rules: never two runs at once, at most two retries, a time
limit, and its last runs kept with their logs.

## Step 7: a new version

Build and push the new image (step 4), then upgrade. The database update runs again first, so
the tables match the new version before any job does.

```text
Bash and PowerShell:
helm upgrade cm-kit deploy/helm/cm-kit --set image.repository=registry.example.local/cm-kit --wait --timeout 15m
```

## Build agents, if you run your own

With KEDA in the cluster and an agent image of your own (Microsoft's self-hosted agent in a
container, with the kit's wheels added), the chart can start one agent for each build waiting
in a pool, and none when it's empty:

```text
Bash and PowerShell:
helm upgrade cm-kit deploy/helm/cm-kit --reuse-values --set agents.enabled=true --set agents.url=https://dev.azure.com/your-organization --set agents.image=registry.example.local/azp-agent-cm:<version>
```

On Azure DevOps Server, check KEDA's Azure Pipelines scaler against your server's version
first.
