"""Check the rendered cm-kit chart keeps the safety rules every job must keep.

    helm template cm-kit deploy/helm/cm-kit > rendered.yaml
    python tools/check_chart.py rendered.yaml

The rules (Phase 11, design 1.4): never two runs of a job at once, at most two retries, a time
limit on every run, the history kept, and no container as root or able to gain more. A value
file can change a schedule or an image, but not drop a rule; this check, in CI, fails where
the rendered chart lets one go. It prints each fault and exits 1 where there's one.
"""

import sys
from pathlib import Path
from typing import Any

import yaml

Doc = dict[str, Any]


def _pod_faults(name: str, pod: Doc) -> list[str]:
    """Return the faults of a pod's spec: a container that could run as root or gain more."""
    faults = []
    context = pod.get("securityContext") or {}
    if context.get("runAsNonRoot") is not True or context.get("runAsUser") in (None, 0):
        faults.append(f"{name}: the pod may run as root")
    for container in pod.get("containers") or []:
        own = container.get("securityContext") or {}
        if own.get("allowPrivilegeEscalation") is not False:
            faults.append(f"{name}: container {container.get('name')} may gain privileges")
        if own.get("readOnlyRootFilesystem") is not True:
            faults.append(f"{name}: container {container.get('name')} may write its root")
    return faults


def faults_of(docs: list[Doc]) -> list[str]:
    """Return each fault of the rendered chart's CronJobs and Jobs, by the object's name.

    Outcomes: a CronJob that allows two runs at once, retries more than twice, has no time
    limit, or keeps no history; a ScaledJob of build agents with no cap, no time limit, or
    agents that restart; a Job that retries; a pod that may run as root, gain privileges or
    write its root; and no CronJob at all, which renders nothing to check. The agents' pods
    run Microsoft's agent image, whose user is the program's to choose, so their user isn't
    checked.
    """
    faults = []
    cronjobs = [d for d in docs if d.get("kind") == "CronJob"]
    if not cronjobs:
        faults.append("the chart renders no CronJob")
    for job in cronjobs:
        name = f"CronJob {job['metadata']['name']}"
        spec = job["spec"]
        run = spec["jobTemplate"]["spec"]
        if spec.get("concurrencyPolicy") != "Forbid":
            faults.append(f"{name}: two runs may go at once; concurrencyPolicy must be Forbid")
        if run.get("backoffLimit") is None or run["backoffLimit"] > 2:
            faults.append(f"{name}: more than two retries")
        if not run.get("activeDeadlineSeconds"):
            faults.append(f"{name}: no time limit on a run")
        if not spec.get("successfulJobsHistoryLimit") or not spec.get("failedJobsHistoryLimit"):
            faults.append(f"{name}: no history kept")
        faults += _pod_faults(name, run["template"]["spec"])
    for agents in (d for d in docs if d.get("kind") == "ScaledJob"):
        name = f"ScaledJob {agents['metadata']['name']}"
        target = agents["spec"]["jobTargetRef"]
        if not agents["spec"].get("maxReplicaCount"):
            faults.append(f"{name}: no cap on the agents started at once")
        if not target.get("activeDeadlineSeconds"):
            faults.append(f"{name}: no time limit on an agent's run")
        if target["template"]["spec"].get("restartPolicy") != "Never":
            faults.append(f"{name}: an agent restarts; restartPolicy must be Never")
    for job in (d for d in docs if d.get("kind") == "Job"):
        name = f"Job {job['metadata']['name']}"
        if job["spec"].get("backoffLimit") != 0:
            faults.append(f"{name}: the database update is retried; backoffLimit must be 0")
        faults += _pod_faults(name, job["spec"]["template"]["spec"])
    return faults


def main(argv: list[str]) -> int:
    """Check the rendered chart the argument names; print each fault, or that it's ok."""
    if len(argv) != 1:
        print("usage: python tools/check_chart.py <rendered.yaml>", file=sys.stderr)
        return 2
    text = Path(argv[0]).read_text(encoding="utf-8")
    docs = [d for d in yaml.safe_load_all(text) if isinstance(d, dict)]
    faults = faults_of(docs)
    print("\n".join(faults) if faults else f"chart ok: {len(docs)} objects")
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
