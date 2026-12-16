# Phase 11: running the kit on Kubernetes

Status: the architect's design and implementation guide, 2026-12-15. It comes after the other
phases, because it needs the kit's final shape: SQL Server as the system of record with no
`record.db` (Phase 9), one settings layout (Phase 7), and Entra ID or token sign-in to Azure
DevOps (Phase 8).

**Who this is for:** the team that sets the cluster up and keeps it running. Part 1 explains
the design in pictures. Part 2 is the build, step by step. Every command is given for **Linux
(bash)** and for **Windows (PowerShell)**, and each step ends with a check that it worked.

---

# Part 1: the design

## 1.1 The big picture

The kit is a **command-line tool**. It runs a command, such as "load the work items", and
stops. Nothing in it waits for requests. So in Kubernetes the kit runs as **scheduled jobs**,
not as an always-on service.

Everything that **holds data** stays **outside** the cluster, run and backed up by the team
that owns it. The cluster holds nothing it would miss if it were rebuilt.

```mermaid
flowchart LR
    subgraph inside["INSIDE the cluster: holds no data"]
        jobs["Scheduled jobs<br/>each runs one cm command, then stops"]
        agents["Build agents<br/>start when a build is queued"]
    end

    subgraph outside["OUTSIDE the cluster: holds all the data"]
        sql[("SQL Server<br/>the CM database")]
        ado["Azure DevOps<br/>work items, code, builds"]
        share[("File share<br/>reports, evidence, media")]
    end

    jobs -->|"reads and writes records"| sql
    jobs -->|"reads work items and code"| ado
    jobs -->|"writes reports"| share
    agents -->|"runs the gate in each build"| ado
    agents -->|"writes test evidence"| share
```

**Read it like this:** the cluster is a set of workers. They fetch from Azure DevOps, record in
SQL Server, and leave their reports on the file share. If the cluster disappeared tonight, no
record would be lost. You'd rebuild it, and the next scheduled job would carry on.

## 1.2 Who does what

Some work belongs to **people**, and some to **the cluster**.

```mermaid
flowchart TB
    subgraph people["PEOPLE, on their own computers"]
        p1["Approve or accept a change"]
        p2["Record a transfer"]
        p3["Review a document"]
    end
    subgraph cluster["THE CLUSTER, on a schedule"]
        c1["Load work items and code"]
        c2["Build the warehouse"]
        c3["Write the status reports"]
        c4["Run the gate in builds"]
    end
    people -->|"signed in as themselves"| sql[("SQL Server")]
    cluster -->|"signed in as a service account"| sql
```

**Why the split matters:** every decision is recorded with the name of the person who made
it. A job in the cluster runs as a service account, so it may only do work that no person
decides: loading, building and reporting.

## 1.3 What runs when

```mermaid
flowchart LR
    subgraph hourly["EVERY HOUR"]
        h1["Load work items"] --> h2["Load code"] --> h3["Load tags"]
    end
    subgraph nightly["EVERY NIGHT"]
        n1["Build the warehouse"] --> n2["Check the settings"] --> n3["Write the reports"]
    end
    subgraph release["ONCE PER NEW VERSION"]
        r1["Update the database's tables"]
    end
    subgraph build["WHEN A BUILD IS QUEUED"]
        b1["Start an agent"] --> b2["Run the gate"] --> b3["Agent stops"]
    end
```

| Job | Command | When | Why then |
| --- | --- | --- | --- |
| Load work items | `cm record load work-items` | every hour | so reports and gates see recent changes |
| Load code | `cm record load code` | every hour | the same |
| Load tags | `cm record load tags` | every hour | the same |
| Warehouse | `cm warehouse dimensions`, then `cm warehouse facts` | every night | heavy, and reports read it in the morning |
| Settings check | `cm settings check` | every night | catches a team's settings drifting |
| Reports | the `cm status` reports the program reads | as the program's calendar sets | |
| Database tables | `cm database upgrade` and `cm cmdb tables apply` | once per new version | the tables must match the new version first |

## 1.4 How one scheduled job works

This is what happens, every time, when the clock reaches a job's time:

```mermaid
sequenceDiagram
    autonumber
    participant K as Kubernetes
    participant P as The job's container
    participant S as Secrets
    participant D as SQL Server
    participant A as Azure DevOps
    participant F as File share
    K->>P: Time is up: start a container from the cm-kit image
    P->>S: Read the SQL password and the Azure DevOps token
    P->>P: Read the settings files (mounted from Git)
    P->>A: Fetch what changed since the last load
    P->>D: Write the records, all in one transaction
    P->>F: Write the run's evidence and reports
    P->>K: Exit: 0 if it worked, not 0 if it didn't
    K->>K: Keep the log. Retry at most twice. Never run two at once
```

**The safety rules on every job:**
- **Never two at once.** If the last load is still running, the next is skipped.
- **A time limit.** A job that hangs is stopped, so it can't block the next one.
- **At most two retries.** A job that keeps failing stops and waits for a person.
- **History.** The last 3 good runs and 5 failed runs are kept, with their logs.

## 1.5 How a new version reaches the cluster

```mermaid
flowchart LR
    tag["A new version<br/>is tagged in Git"] --> ci["CI tests it<br/>and builds the image"]
    ci --> reg["The image goes to<br/>the registry"]
    reg --> up["A one-off job updates<br/>the database's tables"]
    up -->|"if the update worked"| swap["The scheduled jobs switch<br/>to the new image"]
    up -->|"if the update failed"| stop["Nothing changes.<br/>The old version keeps running"]
```

The table update runs **once**, before any scheduled job uses the new version. Each update is
a database transaction, so a failure leaves the tables exactly as they were.

## 1.6 The design decisions, and why

| Decision | Why |
| --- | --- |
| SQL Server, Azure DevOps and the file share stay outside the cluster | They hold the data, and their owners already back them up and patch them. A cluster that holds no data can be rebuilt without fear |
| The kit runs as Jobs and CronJobs, not Deployments | It's a command-line tool: it runs and stops. A Deployment would keep an idle container running for nothing |
| People record decisions from their own computers | A decision must carry the person's name. A shared job account names no one |
| The database update is a Job run once per version, not an init container | An init container runs in every container that starts, so several would try to update the tables at once |
| A file share (SMB), not object storage | The kit writes ordinary files, so it needs no change, and people open reports from the same share in Windows |
| Secrets come from a vault, and Kubernetes encrypts them at rest | Kubernetes keeps Secrets unencrypted by default. A vault is where they're managed and rotated |
| Build agents start per build and stop after (KEDA) | No idle agents. The gate reads the decisions file in Git, so agents need no database access |
| One namespace per network, or one cluster on networks kept apart | Each network has its own SQL Server and its own records |

## 1.7 Levels: you don't have to do it all at once

```mermaid
flowchart LR
    l1["Level 1<br/>Everything on people's computers<br/>(today)"] --> l2["Level 2<br/>Scheduled jobs in the cluster"]
    l2 --> l3["Level 3<br/>Build agents in the cluster too"]
```

| Level | In the cluster | Good for |
| --- | --- | --- |
| **1** | nothing; loads run by Windows Task Scheduler | a small program |
| **2** | the scheduled jobs and the table update | most programs: unattended work becomes reliable and visible |
| **3** | level 2, plus build agents scaled by KEDA | programs that run their own build agents |

Part 2 builds level 2 in steps 1 to 8, and level 3 in step 9.

---

# Part 2: building it, step by step

The steps use plain `kubectl` and manifest files, so each piece can be seen and checked.
Phase 11 turns them into a Helm chart in the repository (`deploy/helm/cm-kit/`) once they're
proven. Names such as `cm-unclass`, `files.example.local` and `registry.example.local` are
examples: replace them with yours.

```mermaid
flowchart LR
    s0["0. Check the tools"] --> s1["1. Namespace"] --> s2["2. Secrets"]
    s2 --> s3["3. File share"] --> s4["4. Image"] --> s5["5. Settings"]
    s5 --> s6["6. Database tables"] --> s7["7. Scheduled jobs"] --> s8["8. Run and watch"]
    s8 --> s9["9. Build agents<br/>(level 3)"]
```

## Step 0: check the tools and the access

You need `kubectl`, `helm` and `docker`, signed in to the cluster with rights to create
namespaces. You also need SQL Server, Azure DevOps and the file share already running.

**bash**
```bash
kubectl version --client
helm version
docker version --format '{{.Client.Version}}'
kubectl auth can-i create namespace
```

**PowerShell**
```powershell
kubectl version --client
helm version
docker version --format '{{.Client.Version}}'
kubectl auth can-i create namespace
```

**Check:** every command prints a version, and the last prints `yes`.

## Step 1: a namespace for the network

**bash**
```bash
kubectl create namespace cm-unclass
kubectl config set-context --current --namespace=cm-unclass
```

**PowerShell**
```powershell
kubectl create namespace cm-unclass
kubectl config set-context --current --namespace=cm-unclass
```

**Check:** `kubectl get namespace cm-unclass` shows `Active`.

## Step 2: the secrets

The jobs need three secrets: the SQL login's password, the Azure DevOps token, and the file
share's sign-in. Here they're created by hand. In production they come from your vault through
the External Secrets Operator or the Secrets Store CSI Driver, with etcd encryption at rest
turned on.

Put the values in environment variables first, so they're not typed into the command or kept
in your shell history.

**bash**
```bash
read -rsp "SQL password: " CM_SQL_PASSWORD; echo
read -rsp "Azure DevOps token: " CM_TOKEN; echo
read -rsp "File share password: " CM_SHARE_PASSWORD; echo

kubectl create secret generic cm-secrets \
  --from-literal=CM_SQL_PASSWORD="$CM_SQL_PASSWORD" \
  --from-literal=CM_TOKEN="$CM_TOKEN"

kubectl create secret generic cm-share-credentials \
  --from-literal=username='svc-cm-kit' \
  --from-literal=password="$CM_SHARE_PASSWORD"

unset CM_SQL_PASSWORD CM_TOKEN CM_SHARE_PASSWORD
```

**PowerShell**
```powershell
# Works in Windows PowerShell 5.1 and PowerShell 7: the value is typed hidden.
function Read-Secret($prompt) {
    $s = Read-Host $prompt -AsSecureString
    [System.Net.NetworkCredential]::new('', $s).Password
}
$env:CM_SQL_PASSWORD   = Read-Secret "SQL password"
$env:CM_TOKEN          = Read-Secret "Azure DevOps token"
$env:CM_SHARE_PASSWORD = Read-Secret "File share password"

kubectl create secret generic cm-secrets `
  --from-literal=CM_SQL_PASSWORD="$env:CM_SQL_PASSWORD" `
  --from-literal=CM_TOKEN="$env:CM_TOKEN"

kubectl create secret generic cm-share-credentials `
  --from-literal=username='svc-cm-kit' `
  --from-literal=password="$env:CM_SHARE_PASSWORD"

Remove-Item Env:CM_SQL_PASSWORD, Env:CM_TOKEN, Env:CM_SHARE_PASSWORD
```

**Check:** `kubectl get secrets` lists `cm-secrets` and `cm-share-credentials`. The values
aren't shown, which is right.

## Step 3: the file share

First install the Kubernetes project's SMB driver, once per cluster. Then tell the cluster
where the share is.

**bash**
```bash
helm repo add csi-driver-smb https://raw.githubusercontent.com/kubernetes-csi/csi-driver-smb/master/charts
helm install csi-driver-smb csi-driver-smb/csi-driver-smb --namespace kube-system
```

**PowerShell**
```powershell
helm repo add csi-driver-smb https://raw.githubusercontent.com/kubernetes-csi/csi-driver-smb/master/charts
helm install csi-driver-smb csi-driver-smb/csi-driver-smb --namespace kube-system
```

Save this as `share.yaml`. It's the same file for both shells:

```yaml
apiVersion: v1
kind: PersistentVolume
metadata:
  name: cm-share
spec:
  capacity:
    storage: 100Gi
  accessModes: [ReadWriteMany]        # many jobs may use it at once
  persistentVolumeReclaimPolicy: Retain   # never delete the share's files
  storageClassName: ""
  mountOptions:
    - dir_mode=0770
    - file_mode=0660
    - uid=1000                        # the user the cm-kit image runs as
    - gid=1000
    - noserverino                     # keeps files intact on SMB
  csi:
    driver: smb.csi.k8s.io
    volumeHandle: cm-share            # any name unique in the cluster
    volumeAttributes:
      source: //files.example.local/cm
    nodeStageSecretRef:
      name: cm-share-credentials
      namespace: cm-unclass
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: cm-share
spec:
  accessModes: [ReadWriteMany]
  storageClassName: ""
  volumeName: cm-share
  resources:
    requests:
      storage: 100Gi
```

**bash**
```bash
kubectl apply -f share.yaml
```

**PowerShell**
```powershell
kubectl apply -f share.yaml
```

**Check:** `kubectl get pvc cm-share` shows `Bound`. On the share, from Windows, make the
folders `output`, `atc-evidence`, `media`, `transfers` and `wheels` if they aren't there.

## Step 4: the image

The image is built from the kit's own wheels. Save this as `Dockerfile` at the top of the
repository:

```dockerfile
FROM python:3.13-slim
RUN useradd --uid 1000 --create-home cm
COPY dist/*.whl /tmp/wheels/
RUN pip install --no-cache-dir --find-links /tmp/wheels \
      "kit-core[sqlserver]" cm-kit cmdb-kit \
 && rm -rf /tmp/wheels
USER cm
WORKDIR /workspace
ENTRYPOINT ["cm"]
CMD ["--version"]
```

Build the wheels, then the image, then push it. The version is read from `VERSION`.

**bash**
```bash
VERSION=$(cat VERSION)
for p in core cm cmdb; do python -m build --wheel "packages/$p" -o dist; done
docker build -t registry.example.local/cm-kit:"$VERSION" .
docker push registry.example.local/cm-kit:"$VERSION"
```

**PowerShell**
```powershell
$Version = (Get-Content VERSION).Trim()
foreach ($p in 'core', 'cm', 'cmdb') { python -m build --wheel "packages/$p" -o dist }
docker build -t "registry.example.local/cm-kit:$Version" .
docker push "registry.example.local/cm-kit:$Version"
```

**Check:** `docker run --rm registry.example.local/cm-kit:<version>` prints `cm <version>`.

On a closed network, the image crosses with the kit's own transfer process (`cm transfer`,
with its hashes), into a private registry such as Harbor.

## Step 5: the settings

The jobs read the same settings files people do: the app's `settings.toml` from the settings
repository, and this network's `cm-local.toml`. Load them into the cluster as a ConfigMap. In
production, the GitOps tool (Argo CD or Flux) does this from Git on every change.

In `cm-local.toml`, the folders point to where the share is mounted in the job:

```toml
[output]
folder = "output"                # /workspace/output, the share's output folder

[atc]
evidence_store = "/share/atc-evidence"
```

**bash**
```bash
kubectl create configmap cm-settings \
  --from-file=settings.toml=./settings.toml \
  --from-file=cm-local.toml=./cm-local.toml \
  --dry-run=client -o yaml | kubectl apply -f -
```

**PowerShell**
```powershell
kubectl create configmap cm-settings `
  --from-file=settings.toml=./settings.toml `
  --from-file=cm-local.toml=./cm-local.toml `
  --dry-run=client -o yaml | kubectl apply -f -
```

**Check:** `kubectl describe configmap cm-settings` lists both files.

## Step 6: the database tables, once per version

Save this as `upgrade-job.yaml`. It runs the table updates once and stops. Use the version
you pushed in step 4.

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: cm-upgrade-0-26-0               # one name per version
spec:
  backoffLimit: 0                       # a failed update is looked at, not retried
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: upgrade
          image: registry.example.local/cm-kit:0.26.0
          command: ["sh", "-c", "cm database upgrade && cm cmdb tables apply"]
          env:
            - name: CM_WORKSPACE
              value: /workspace
          envFrom:
            - secretRef: {name: cm-secrets}   # use a login allowed to change tables here
          volumeMounts:
            - {name: workspace, mountPath: /workspace}
            - {name: settings, mountPath: /workspace/settings.toml, subPath: settings.toml}
            - {name: settings, mountPath: /workspace/cm-local.toml, subPath: cm-local.toml}
      volumes:
        - {name: workspace, emptyDir: {}}
        - {name: settings, configMap: {name: cm-settings}}
```

**bash**
```bash
kubectl apply -f upgrade-job.yaml
kubectl wait --for=condition=complete job/cm-upgrade-0-26-0 --timeout=10m
kubectl logs job/cm-upgrade-0-26-0
```

**PowerShell**
```powershell
kubectl apply -f upgrade-job.yaml
kubectl wait --for=condition=complete job/cm-upgrade-0-26-0 --timeout=10m
kubectl logs job/cm-upgrade-0-26-0
```

**Check:** the log ends with the migrations it ran, or says the schema is at the latest. If
the job fails, the tables are unchanged. Read the log, fix the cause, and run it again.

## Step 7: the scheduled jobs

One CronJob for each row of the table in 1.3. This is the hourly work-item load. The others
are the same apart from the name, the schedule and the command. Save it as
`load-work-items.yaml`:

```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: load-work-items
spec:
  schedule: "5 * * * *"                 # five past every hour
  timeZone: "Etc/UTC"
  concurrencyPolicy: Forbid             # never two at once
  successfulJobsHistoryLimit: 3
  failedJobsHistoryLimit: 5
  jobTemplate:
    spec:
      backoffLimit: 2                   # at most two retries
      activeDeadlineSeconds: 3000       # stop a run that hangs, after 50 minutes
      template:
        spec:
          restartPolicy: Never
          securityContext:
            runAsNonRoot: true
            runAsUser: 1000
          containers:
            - name: load
              image: registry.example.local/cm-kit:0.26.0
              args: ["record", "load", "work-items"]
              env:
                - name: CM_WORKSPACE
                  value: /workspace
              envFrom:
                - secretRef: {name: cm-secrets}
              securityContext:
                readOnlyRootFilesystem: true
              volumeMounts:
                - {name: workspace, mountPath: /workspace}
                - {name: settings, mountPath: /workspace/settings.toml, subPath: settings.toml}
                - {name: settings, mountPath: /workspace/cm-local.toml, subPath: cm-local.toml}
                - {name: share, mountPath: /workspace/output, subPath: output}
                - {name: share, mountPath: /share/atc-evidence, subPath: atc-evidence}
          volumes:
            - {name: workspace, emptyDir: {}}
            - {name: settings, configMap: {name: cm-settings}}
            - {name: share, persistentVolumeClaim: {claimName: cm-share}}
```

**bash**
```bash
kubectl apply -f load-work-items.yaml
```

**PowerShell**
```powershell
kubectl apply -f load-work-items.yaml
```

**Check:** `kubectl get cronjobs` lists `load-work-items` with its schedule.

## Step 8: run a job now, and watch it

You don't have to wait for the schedule. Start a run by hand, follow its log, and look at what
it wrote on the share.

**bash**
```bash
kubectl create job load-now --from=cronjob/load-work-items
kubectl logs -f job/load-now
kubectl get jobs
```

**PowerShell**
```powershell
kubectl create job load-now --from=cronjob/load-work-items
kubectl logs -f job/load-now
kubectl get jobs
```

Everyday commands:

| To | bash and PowerShell, the same |
| --- | --- |
| See every scheduled job and its last run | `kubectl get cronjobs` |
| See the recent runs | `kubectl get jobs --sort-by=.metadata.creationTimestamp` |
| Read a run's log | `kubectl logs job/<name>` |
| Pause a job, such as during a database outage | `kubectl patch cronjob load-work-items -p '{"spec":{"suspend":true}}'` |
| Resume it | `kubectl patch cronjob load-work-items -p '{"spec":{"suspend":false}}'` |
| Remove a hand-started run | `kubectl delete job load-now` |

PowerShell treats single quotes around the JSON the same way bash does, so the `patch`
commands above work unchanged in both.

**Check:** the run's state is `Complete`, its log ends with the counts it loaded, and its
evidence file is in `output/` on the share.

## Step 9 (level 3): build agents that start per build

Install KEDA once per cluster:

**bash**
```bash
helm repo add kedacore https://kedacore.github.io/charts
helm install keda kedacore/keda --namespace keda --create-namespace
```

**PowerShell**
```powershell
helm repo add kedacore https://kedacore.github.io/charts
helm install keda kedacore/keda --namespace keda --create-namespace
```

Then a ScaledJob starts one agent for each build waiting in the pool, and none when the pool
is empty. The agent image is Microsoft's self-hosted agent image with `cm-kit` installed.
Save this as `agents.yaml`:

```yaml
apiVersion: keda.sh/v1alpha1
kind: ScaledJob
metadata:
  name: build-agents
spec:
  pollingInterval: 30
  maxReplicaCount: 5
  jobTargetRef:
    template:
      spec:
        restartPolicy: Never
        containers:
          - name: agent
            image: registry.example.local/azp-agent-cm:0.26.0
            env:
              - {name: AZP_URL, value: "https://dev.azure.com/example"}
              - {name: AZP_POOL, value: "cm-agents"}
              - name: AZP_TOKEN
                valueFrom: {secretKeyRef: {name: cm-secrets, key: CM_TOKEN}}
            volumeMounts:
              - {name: share, mountPath: /share/atc-evidence, subPath: atc-evidence}
        volumes:
          - {name: share, persistentVolumeClaim: {claimName: cm-share}}
  triggers:
    - type: azure-pipelines
      metadata:
        poolName: "cm-agents"
        organizationURLFromEnv: "AZP_URL"
        personalAccessTokenFromEnv: "AZP_TOKEN"
```

**bash**
```bash
kubectl apply -f agents.yaml
kubectl get scaledjobs
```

**PowerShell**
```powershell
kubectl apply -f agents.yaml
kubectl get scaledjobs
```

**Check:** queue a build in the `cm-agents` pool. A pod named `build-agents-...` starts, runs
the build, and is gone a minute after it finishes.

On Azure DevOps Server, check the KEDA scaler against your server's version before relying on
it. The examples in KEDA's documentation are for Azure DevOps Services.

---

# Part 3: what Phase 11 adds to the repository

| File | What |
| --- | --- |
| `deploy/container/Dockerfile` | step 4's image |
| `deploy/helm/cm-kit/` | a Helm chart: the database update as a pre-upgrade hook (step 6), one CronJob per row of 1.3 (step 7), the settings ConfigMap, and the share's volume (step 3), with values for names, schedules and the image |
| `deploy/keda/agents.yaml` | step 9's ScaledJob |
| CI | builds and scans the image, makes its software bill of materials, and installs the chart into a throwaway `kind` cluster with SQL Server, then runs one CronJob by hand and checks its result |
| The manual (Phase 6) | a how-to guide, "Run the kit on Kubernetes", from this document |

### The steps of Phase 11

1. **11.1 The image** from the wheels, built and checked in CI. **(done)**
   `deploy/container/Dockerfile`, and CI's `image` job: it builds the wheels and the image,
   and checks the image prints `cm <version>` and runs as user 1000. **Design calls:** the
   image needs no ODBC driver, as the kit's SQL Server driver, python-tds, is plain Python;
   a `.dockerignore` sends the build the wheels and the Dockerfile alone, so no `.venv` or
   workspace settings reach an image; the base image is a build argument, `BASE`, as a closed
   network pulls from its own registry, and CI pulls the official image from Amazon's public
   mirror of Docker Hub's library, as Docker Hub refused the runner a token. Scanning the
   image and its software bill of materials
   come with the chart's CI in 11.3.
2. **11.2 The chart**, from steps 3, 5, 6 and 7. **(done)** `deploy/helm/cm-kit/`: one
   CronJob for each row of 1.3 (the loads hourly, the warehouse and the settings check each
   night), and the database update as a `pre-install,pre-upgrade` hook. Every pod runs as
   user 1000 on a read-only root, with the settings ConfigMap, the share and the Secret the
   values name. CI lints and renders it, checks it with kubeconform against the Kubernetes
   schemas, and holds every job to 1.4's rules with `tools/check_chart.py`. **Design calls:**
   the chart makes neither the Secret nor the ConfigMap, which come from the secret store and
   the GitOps tool, so it never holds a secret; the update runs `cm cmdb start` before the
   CMDB's tables, as a job's workspace starts empty and the tables need the model, so this
   network's `cm-local.toml` carries the `[cmdb]` section; the warehouse's dimensions and
   facts are two CronJobs an hour apart, as a CronJob runs one command; the chart's version
   follows `VERSION`, written by `tools/bump_version.py` and held by the version test.
3. **11.3 The chart tested in CI** on `kind`, with SQL Server. **(done)** CI's `kind` job
   builds the image, makes a kind cluster, and runs SQL Server and the fake Azure DevOps of
   the manual's tests in it (`deploy/kind/`). It installs the chart, whose hook updates the
   database, then runs the hourly work-item load by hand and waits for it to complete. On a
   failure, the pods, each job's log and the chart's pods' events become an annotation.
   **Design calls:** the fake Azure DevOps runs alone as a server (`python ado_server.py
   <port>`), from a ConfigMap of the test's own file, so the cluster's test and the manual's
   read the same history; the image is loaded into the cluster and never pulled; the share is
   a claim on kind's own volumes, as the test has one node.

   ```mermaid
   flowchart LR
       ci["CI's kind job"] --> cluster["kind cluster"]
       cluster --> sql["SQL Server"]
       cluster --> fake["fake Azure DevOps"]
       cluster --> hook["the chart's update hook"]
       hook --> sql
       cluster --> load["load-work-items, run by hand"]
       load --> fake
       load --> sql
   ```
4. **11.4 The build agents** (step 9), as a separate, optional part of the chart. **(done)**
   `templates/agents.yaml`, on with `agents.enabled`: a KEDA ScaledJob that starts one agent
   per build waiting in the pool, capped by `maxReplicaCount`, each run timed and never
   restarted, which `tools/check_chart.py` holds it to. CI renders the chart with it, and
   checks it against KEDA's schema from the CRDs catalog. **Design calls:** the agents are a
   part of the chart, off by default, not a file of their own (`deploy/keda/agents.yaml` in
   Part 3), so they share its values, labels and version; the agent image is the program's,
   built by Microsoft's guide to a self-hosted agent in a container with the kit's wheels
   added, and the chart names it, as its user, tools and base are the program's to choose.
   As step 9 says, the scaler is to be checked against an Azure DevOps Server's version.
5. **11.5 The how-to guide** in the manual. **(done)** `docs/manual/how-to/run-on-kubernetes.md`:
   the namespace, the secrets, the settings, the image, the chart, a job run by hand, a new
   version, and the build agents, each command for bash and PowerShell. **Design call:** its
   commands are `kubectl`, `helm` and `docker`, not `cm`, so they're shown in `text` blocks and
   the manual's integration test skips the page, saying why; the chart itself is what CI runs,
   on kind. The secret's key is `CM_DATABASE_PASSWORD`, the settings' default, where this
   document's step 2 says `CM_SQL_PASSWORD`.

### How each is checked

| Check | What it proves |
| --- | --- |
| `docker run <image>` prints the version, and runs as user 1000 | The image starts, and isn't root |
| `helm lint`, and `helm template` checked against the Kubernetes schemas | The chart is well formed |
| In CI, on `kind`: the upgrade Job completes, then a CronJob run by hand completes against SQL Server | The pieces work together |
| The CronJobs' settings (`Forbid`, deadlines, retries) checked in the rendered chart | The safety rules can't be dropped by accident |

---

## Sources

- SQL Server on Kubernetes: [Availability groups on Kubernetes, SQL Server 2019 preview](https://www.microsoft.com/en-us/sql-server/blog/2018/12/10/availability-groups-on-kubernetes-in-sql-server-2019-preview/); [DH2i DxOperator on AKS (Microsoft Learn)](https://learn.microsoft.com/en-us/sql/linux/tutorial-sql-server-containers-kubernetes-dxoperator); [Always On availability groups for SQL Server containers](https://techcommunity.microsoft.com/t5/sql-server-blog/always-on-availability-groups-for-sql-server-containers-on/ba-p/4000994); [DxOperator certified for OpenShift (Red Hat)](https://www.redhat.com/fr/blog/dxoperator-dh2i-now-certified-red-hat-openshift-419)
- Jobs and CronJobs: [CronJob (Kubernetes documentation)](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/); [Kubernetes CronJob best practices](https://dev.to/drcloudycoder/kubernetes-cronjob-best-practices-4nlk); [Kubernetes in Action, chapter 18](https://www.manning.com/preview/kubernetes-in-action-second-edition/chapter-18)
- Migrations: [Init containers vs Jobs](https://dev.to/ahmeddrawy/database-schema-migration-to-kubernetes-initcontainers-vs-k8s-jobs-4a4f); [Jobs and init containers (Andrew Lock)](https://andrewlock.net/deploying-asp-net-core-applications-to-kubernetes-part-8-running-database-migrations-using-jobs-and-init-containers); [Migrations with Helm hooks](https://itnext.io/database-migrations-on-kubernetes-using-helm-hooks-fb80c0d97805)
- File share: [SMB CSI driver usage](https://www.github.com/kubernetes-csi/csi-driver-smb/blob/master/deploy/example/e2e_usage.md); [SMB CSI driver package](https://pkg.go.dev/github.com/kubernetes-csi/csi-driver-smb); [CIFS and OpenShift with CSI (Red Hat)](https://cloud.redhat.com/blog/cifs-and-openshift-using-the-container-storage-interface-1); [SMB CSI drivers (AWS)](https://docs.aws.amazon.com/filegateway/latest/files3/use-smb-csi.html); [Deploy an SMB CSI driver (CTERA)](https://kb.ctera.com/docs/deploy-a-smb-container-storage-interface-csi-driver)
- Secrets: [Good practices for Kubernetes Secrets](https://kubernetes.io/docs/concepts/security/secrets-good-practices); [Secrets Store CSI Driver best practices](https://secrets-store-csi-driver.sigs.k8s.io/topics/best-practices); [Data encryption and secrets management (Amazon EKS)](https://docs.aws.amazon.com/eks/latest/best-practices/data-encryption-and-secrets-management.html)
- Build agents: [Autoscaling Azure Pipelines agents with KEDA](https://keda.sh/blog/2021-05-27-azure-pipelines-scaler/); [KEDA azure-pipelines scaler](https://keda.sh/docs/scalers/azure-pipelines/); [KEDA with workload identity on AKS (Microsoft Learn)](https://learn.microsoft.com/azure/aks/keda-workload-identity)
- Closed networks: [Bootstrap an air-gapped cluster with kubeadm](https://kubernetes.io/blog/2023/10/12/bootstrap-an-air-gapped-cluster-with-kubeadm/); [Canonical Kubernetes in air-gapped environments](https://documentation.ubuntu.com/canonical-kubernetes/latest/snap/howto/install/offline/); [SUSE Private Registry air-gap install](https://documentation.suse.com/en-us/cloudnative/suse-private-registry/html/private-registry/pr-install-airgap.html)
