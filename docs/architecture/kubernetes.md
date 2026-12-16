# Running the kit on Kubernetes, tier by tier

Status: the architect's design, 2026-12-15, proposed as **Phase 11**, after the manual. It
assumes the shape the restructure leads to: SQL Server as the system of record (ADR 0001),
no `record.db`, the split settings layout (Phase 7), and Entra ID or token sign-in to Azure
DevOps (Phase 8). The research behind it is in the "Sources" section at the end, and
`research-2026-12-15.md` covers the rest.

## What runs, and what doesn't

**cm-kit is a command-line tool, not a service.** Nothing in it listens on a port or runs all
the time. So on Kubernetes it isn't a Deployment. It's **Jobs and CronJobs**: a container
that runs one `cm` command and exits.

**Everything that holds data stays outside the cluster** (decided 2026-12-15). That's SQL
Server, Azure DevOps, and a file store. The cluster holds no state of its own: a pod can be
thrown away at any time and nothing is lost, and each of the three is backed up and run by
the team that owns it.

People keep running `cm` on their own computers for the work that's theirs: decisions,
acceptances, transfers and reviews. Those records name the person who made them, and a shared
pod's service account would name no one. The cluster runs the **unattended** work: loads,
the warehouse, scheduled reports and checks, and the build agents.

## The tiers

```mermaid
flowchart TB
    subgraph t0["Tier 0: platform"]
        reg["Private registry<br/>(Harbor on closed networks)"]
        sec["Secrets: Key Vault or Vault<br/>through External Secrets or the CSI driver"]
        git["GitOps: Argo CD or Flux<br/>manifests and settings from Git"]
        ns["A namespace per network,<br/>RBAC, NetworkPolicy, quotas"]
    end
    subgraph t1["Tier 1: outside the cluster"]
        sql[("SQL Server: the CM database<br/>records, cm, wh")]
        share[("File store: an SMB share<br/>output, evidence, media, transfers")]
    end
    subgraph t2["Tier 2: schema"]
        mig["Job: cm database upgrade<br/>and cm cmdb tables apply<br/>once per release"]
    end
    subgraph t3["Tier 3: scheduled work"]
        load["CronJobs: record loads"]
        wh["CronJobs: warehouse dimensions and facts"]
        rep["CronJobs: status reports, settings check"]
    end
    subgraph t4["Tier 4: builds"]
        agents["Azure Pipelines agents<br/>KEDA ScaledJob: cm pipeline gate"]
    end
    subgraph t5["Tier 5: people"]
        people(["cm on each person's computer:<br/>decisions, transfers, reviews"])
    end
    reg --> mig & load & wh & rep & agents
    sec --> mig & load & wh & rep & agents
    git --> mig & load & wh & rep
    mig --> sql
    load --> sql
    wh --> sql
    rep --> sql
    load & wh & rep --> share
    agents --> share
    people --> sql & share
    agents -. "reads the decisions file,<br/>not the database" .-> git
```

### Tier 0: the platform
| Piece | Choice | Why |
| --- | --- | --- |
| Namespaces | One per network, such as `cm-unclass` and `cm-secret`; on networks kept apart, one cluster each | Each network has its own SQL Server (ADR 0001), and its own records |
| Images | One image, `cm-kit`, built from the four wheels on `python:3.13-slim`, running as non-root with a read-only root file system. A private registry: Harbor on closed networks, with images mirrored by a tool (regsync or Hauler) | Every guide on closed networks names registry mirroring as the first thing that fails. The kit already installs from its own wheels |
| Secrets | Tokens and SQL passwords in Azure Key Vault or HashiCorp Vault, brought in by the External Secrets Operator or the Secrets Store CSI Driver, with etcd encryption at rest turned on | Kubernetes keeps Secrets unencrypted in etcd by default. The kit already reads secrets only from variables, so a Secret mounted as an environment variable fits as it is |
| Configuration | The settings repository's `settings.toml` and each network's `cm-local.toml` as ConfigMaps, made by the GitOps tool from Git | The settings are already reviewed in Git. The cluster only receives them |
| Access | One service account per kind of job, each with the least it needs; NetworkPolicy allowing only SQL Server and Azure DevOps | Least privilege, per the Kubernetes guidance on Secrets |

### Tier 1: the systems outside the cluster

```mermaid
flowchart LR
    subgraph cluster["The cluster: no state of its own"]
        jobs["Jobs and CronJobs<br/>cm-kit"]
        agents["Build agents"]
    end
    subgraph outside["Outside the cluster: owned, backed up and run by their teams"]
        sql[("SQL Server<br/>the CM database")]
        ado["Azure DevOps<br/>work items, Git, pipelines"]
        share[("File store<br/>an SMB share")]
    end
    jobs -- "TDS, encrypted" --> sql
    jobs -- "REST, Entra ID or token" --> ado
    jobs -- "SMB volume" --> share
    agents -- "REST" --> ado
    agents -- "SMB volume:<br/>ATC evidence" --> share
    people(["People, on their computers"]) --> sql & ado & share
```

#### SQL Server
**Outside the cluster:** the existing SQL Server, run by the database team, which takes its
backups and patches it. The cluster reaches it over TDS, encrypted with the authority's
certificate (Phase 5's rule).
- For development and test only, SQL Server 2022 can run in the cluster as a StatefulSet, as
  CI does.
- If high availability ever has to be in the cluster, the DH2i DxOperator is the supported
  route. Microsoft's own operator never left preview.

#### Azure DevOps
**Outside the cluster:** Azure DevOps Server, or Azure DevOps Services, whichever each
collection is. The cluster reaches it over HTTPS with an Entra ID token, or a scoped token on
Azure DevOps Server (Phase 8), and backs off as Microsoft asks.

#### The file store
**Outside the cluster:** an SMB share on a Windows file server or a NAS, backed up by its
owners. It holds everything the kit writes as files:

| Folder on the share | What | Setting | Written by | Read by |
| --- | --- | --- | --- | --- |
| `output/` | Reports, each run's evidence, SVDs, delivery bundles, exports | `output.folder` | every command that leaves a record of a run | people, auditors |
| `atc-evidence/` | ATC's test evidence from the builds | `atc.evidence_store` | the build agents | `cm pipeline collect` |
| `media/` | Release media | the path given to `cm release media` and `verify` | the release team | the kit, which checks hashes |
| `transfers/` | Items moving between networks, with their manifests | the folders given to `cm transfer` | people | the kit, which checks hashes |
| `wheels/` | The kit's wheels, for installs on closed networks | `kit.wheels` in `cm-local.toml` | each release | installs |

- **How the cluster sees it:** through the Kubernetes project's SMB CSI driver
  (`smb.csi.k8s.io`), as a static `PersistentVolume` with `ReadWriteMany` access and the
  `Retain` reclaim policy. The driver doesn't support `Delete`, which suits a share that
  outlives the cluster.
- **Credentials:** the share's sign-in comes from the secrets store, like every other secret.
- **Mount options:** `noserverino`, which the driver's certified users name as required to
  keep files intact.
- **People** open the same share from Windows, so a report a CronJob writes is where they
  already look.
- **Access:** the jobs' account may write `output/` and `atc-evidence/`, and only read the
  rest. The release team writes `media/`, and the CM lead writes `transfers/`. The share's own
  permissions enforce that, not the kit.
- **Why a file share, and not object storage:** the kit writes ordinary files, so a share needs
  no code change and stays readable by people with no new tool. Object storage, such as S3 or
  Azure Blob, would need the kit to speak its API. That's a later choice, if a network has no
  file server.
- **SQL Server's own backups** go wherever the database team keeps them, not necessarily this
  share. `cm cmdb backup` writes to the CMDB's `backup_folder`, which must be a path SQL
  Server itself can reach.

### Tier 2: schema, once per release
A **Job**, run once for each release as a Helm `pre-install` and `pre-upgrade` hook, runs
`cm database upgrade` (the records schema's numbered migrations) and `cm cmdb tables apply`
(the CMDB's state-based changes).
- **Its own SQL login with DDL rights.** The scheduled jobs use a login that can only read and
  write rows.
- **Not an init container.** An init container runs in every pod, so pods starting together
  would run the migrations at the same time. The guides agree on a Job once per release.
- **Each migration is a transaction** (Phase 9's framework), so a failed Job leaves the schema
  as it was, and the release stops there.

### Tier 3: scheduled work
| CronJob | Command | When |
| --- | --- | --- |
| `load-work-items` | `cm record load work-items` | every hour |
| `load-code` | `cm record load code` | every hour |
| `load-tags` | `cm record load tags` | every hour |
| `warehouse` | `cm warehouse dimensions`, then `cm warehouse facts` | every night |
| `settings-check` | `cm settings check` | every night |
| `reports` | the `cm status` reports the program reads | as the program's calendar sets |

Every CronJob is set the same way, as the Kubernetes documentation and practitioners advise:
- `concurrencyPolicy: Forbid`: a load never overlaps the one before it;
- `activeDeadlineSeconds`: a hung run is stopped, not left to block the next;
- `backoffLimit: 2`: a failing run retries twice, not six times;
- `successfulJobsHistoryLimit: 3` and `failedJobsHistoryLimit: 5`;
- `timeZone`: set explicitly.

Output, such as reports and evidence, goes to a persistent volume or object storage, which the
`output.folder` line names. Phase 8's backoff and `Retry-After` handling matter most here,
since an hourly load is exactly the pattern Azure DevOps throttles.

### Tier 4: builds
Azure Pipelines **self-hosted agents in the cluster**, scaled by **KEDA's `azure-pipelines`
scaler as a ScaledJob**: one agent pod per queued job, scaled to zero when the queue is empty.
KEDA documents ScaledJob as the preferred way for these agents. The agent image carries
`cm-kit`, so `cm pipeline gate` and `cm pipeline release-check` run in the build. The gate
reads the **decisions file** from the integration branch, not the database (Phase 9: "What
stays a file"), so build agents need no SQL Server access. KEDA signs in to Azure DevOps with a
Microsoft Entra ID token, which can come from workload identity on AKS.

### Tier 5: people
People run `cm` where they work, signed in as themselves:
- to SQL Server, with Windows sign-in or their own SQL login, over an encrypted connection;
- to Azure DevOps, with Entra ID through `az login` (Phase 8), or a scoped, short-lived token
  on Azure DevOps Server.

Their decisions carry their name and account. The temporal tables keep every earlier version.

## How a release reaches the cluster

```mermaid
sequenceDiagram
    participant Dev as main, tagged v0.26.0
    participant CI as CI
    participant Reg as Registry
    participant Ops as GitOps (Argo CD or Flux)
    participant K8s as The network's namespace
    participant SQL as CM database
    Dev->>CI: tag
    CI->>CI: the gate: tests, SQL Server, wheels
    CI->>Reg: push cm-kit:0.26.0, signed, with its SBOM
    Ops->>K8s: the chart at 0.26.0, settings ConfigMaps
    K8s->>SQL: pre-upgrade Job: cm database upgrade, cm cmdb tables apply
    alt the Job fails
        K8s-->>Ops: release stopped, schema unchanged
    else the Job succeeds
        K8s->>K8s: CronJobs move to cm-kit:0.26.0
    end
```

On a closed network, the image, the chart and the wheels cross by the kit's own transfer
process (`cm transfer`), with their hashes. A mirrored registry and the GitOps tool then take
them from there.

## Levels of adoption

| Level | What runs where | For |
| --- | --- | --- |
| **1. Workstations only** | `cm` on people's computers; SQL Server as it is; loads run by Windows Task Scheduler | a small program; today's shape |
| **2. Scheduled work in the cluster** | Tiers 0, 2 and 3 in the cluster; SQL Server, Azure DevOps and the file share outside it | most programs: the unattended work becomes reliable and visible |
| **3. Builds in the cluster** | Level 2 plus tier 4, KEDA-scaled agents | programs that run their own agents |
| **4. SQL Server in the cluster too** | Level 3 plus SQL Server in the cluster with DxOperator | only where no SQL Server outside the cluster is allowed; not this program's choice |

## What the repository gains (Phase 11)
- `deploy/container/Dockerfile`: the image from the wheels, non-root, read-only root, with a
  health check that runs `cm --version`.
- `deploy/helm/cm-kit/`: the chart, with the schema Job, one CronJob per row of tier 3, the
  ConfigMaps, and values for the namespace, schedules, logins and output volume.
- `deploy/keda/`: the ScaledJob for build agents.
- `deploy/storage/`: the SMB `PersistentVolume` and claim, with the share named in values.
- CI builds and scans the image, makes its SBOM, and runs the chart against a kind cluster
  with SQL Server, so a manifest can't break unnoticed.
- A how-to guide in the manual (Phase 6): "Run the kit on Kubernetes", for each level.

## Sources
- SQL Server on Kubernetes: [Availability groups on Kubernetes, SQL Server 2019 preview](https://www.microsoft.com/en-us/sql-server/blog/2018/12/10/availability-groups-on-kubernetes-in-sql-server-2019-preview/); [Deploy availability groups with DH2i DxOperator on AKS (Microsoft Learn)](https://learn.microsoft.com/en-us/sql/linux/tutorial-sql-server-containers-kubernetes-dxoperator); [Always On availability groups for SQL Server containers (Microsoft Tech Community)](https://techcommunity.microsoft.com/t5/sql-server-blog/always-on-availability-groups-for-sql-server-containers-on/ba-p/4000994); [DxOperator certified for OpenShift 4.19 (Red Hat)](https://www.redhat.com/fr/blog/dxoperator-dh2i-now-certified-red-hat-openshift-419); [SQL Server on Amazon EKS with DxOperator (AWS)](https://aws.amazon.com/blogs/modernizing-with-aws/containerize-sql-server-workloads-with-amazon-eks-and-dxoperator-for-kubernetes); [Always On support on Kubernetes (Microsoft Q&A)](https://learn.microsoft.com/en-us/answers/questions/375821/sql-server-always-on-ag-support-on-kubernetes)
- CronJobs: [CronJob (Kubernetes documentation)](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/); [Kubernetes CronJob best practices](https://dev.to/drcloudycoder/kubernetes-cronjob-best-practices-4nlk); [Kubernetes in Action, chapter 18](https://www.manning.com/preview/kubernetes-in-action-second-edition/chapter-18); [Kubernetes CronJob: a practical guide](https://pulsetic.com/blog/kubernetes-cronjob/)
- Build agents: [Autoscaling Azure Pipelines agents with KEDA](https://keda.sh/blog/2021-05-27-azure-pipelines-scaler/); [KEDA azure-pipelines scaler](https://keda.sh/docs/scalers/azure-pipelines/); [Autoscaling Azure DevOps agents with KEDA (Xebia)](https://xebia.com/blog/autoscaling-azure-devops-pipelines-agents-with-keda/); [KEDA with workload identity on AKS (Microsoft Learn)](https://learn.microsoft.com/azure/aks/keda-workload-identity); [Self-hosted agents on AKS scaled by KEDA](https://dev.to/lakkimartin/deploy-azure-devops-self-hosted-build-agents-on-kubernetes-aks-and-scale-them-using-keda-dkc)
- Secrets: [Good practices for Kubernetes Secrets (Kubernetes documentation)](https://kubernetes.io/docs/concepts/security/secrets-good-practices); [Secrets Store CSI Driver best practices](https://secrets-store-csi-driver.sigs.k8s.io/topics/best-practices); [Data encryption and secrets management (Amazon EKS)](https://docs.aws.amazon.com/eks/latest/best-practices/data-encryption-and-secrets-management.html); [Kubernetes secrets management (The New Stack)](https://thenewstack.io/kubernetes-secrets-management-3-approaches-9-best-practices/)
- Migrations: [Init containers vs Jobs for migrations](https://dev.to/ahmeddrawy/database-schema-migration-to-kubernetes-initcontainers-vs-k8s-jobs-4a4f); [Running migrations with Jobs and init containers (Andrew Lock)](https://andrewlock.net/deploying-asp-net-core-applications-to-kubernetes-part-8-running-database-migrations-using-jobs-and-init-containers); [Migrations with Helm hooks (ITNEXT)](https://itnext.io/database-migrations-on-kubernetes-using-helm-hooks-fb80c0d97805); [How to run database migrations in Kubernetes (freeCodeCamp)](https://www.freecodecamp.org/news/how-to-run-database-migrations-in-kubernetes/)
- File storage: [SMB CSI driver usage](https://www.github.com/kubernetes-csi/csi-driver-smb/blob/master/deploy/example/e2e_usage.md); [SMB CSI driver package](https://pkg.go.dev/github.com/kubernetes-csi/csi-driver-smb); [CIFS and OpenShift with CSI (Red Hat)](https://cloud.redhat.com/blog/cifs-and-openshift-using-the-container-storage-interface-1); [SMB CSI on OKD](https://docs.okd.io/4.18/storage/container_storage_interface/persistent-storage-csi-smb-cifs.html); [SMB CSI drivers (AWS Storage Gateway)](https://docs.aws.amazon.com/filegateway/latest/files3/use-smb-csi.html); [Deploy an SMB CSI driver (CTERA)](https://kb.ctera.com/docs/deploy-a-smb-container-storage-interface-csi-driver); [Kubernetes PVC on Windows shared folders (DZone)](https://dzone.com/articles/kubernetes-pvc-windows-shared-folders-smb)
- Closed networks: [Bootstrap an air-gapped cluster with kubeadm (Kubernetes blog)](https://kubernetes.io/blog/2023/10/12/bootstrap-an-air-gapped-cluster-with-kubeadm/); [Canonical Kubernetes in air-gapped environments](https://documentation.ubuntu.com/canonical-kubernetes/latest/snap/howto/install/offline/); [SUSE Private Registry air-gap install](https://documentation.suse.com/en-us/cloudnative/suse-private-registry/html/private-registry/pr-install-airgap.html); [Registry mirroring (NVIDIA Mission Control)](https://docs.nvidia.com/mission-control/docs/nmc-software-installation-guide/2.3.1/airgapped-installation/registry-mirroring.html); [Kubernetes in air-gapped environments (OneUptime)](https://oneuptime.com/blog/post/2026-01-19-kubernetes-airgapped-installation/view)
