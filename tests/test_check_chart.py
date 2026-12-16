"""The chart check holds every rendered job to the safety rules."""

import copy
import importlib.util
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

pytest.importorskip("yaml")

TOP = Path(__file__).resolve().parents[1]


def _tool() -> ModuleType:
    found = importlib.util.spec_from_file_location("check_chart", TOP / "tools/check_chart.py")
    assert found and found.loader
    module = importlib.util.module_from_spec(found)
    found.loader.exec_module(module)
    return module


POD: dict[str, Any] = {
    "securityContext": {"runAsNonRoot": True, "runAsUser": 1000},
    "containers": [
        {
            "name": "cm",
            "securityContext": {"allowPrivilegeEscalation": False, "readOnlyRootFilesystem": True},
        }
    ],
}
CRONJOB: dict[str, Any] = {
    "kind": "CronJob",
    "metadata": {"name": "load-code"},
    "spec": {
        "concurrencyPolicy": "Forbid",
        "successfulJobsHistoryLimit": 3,
        "failedJobsHistoryLimit": 5,
        "jobTemplate": {
            "spec": {
                "backoffLimit": 2,
                "activeDeadlineSeconds": 2400,
                "template": {"spec": POD},
            }
        },
    },
}


def test_a_job_keeping_every_rule_passes() -> None:
    assert _tool().faults_of([CRONJOB]) == []


def test_each_rule_dropped_is_named() -> None:
    loose = copy.deepcopy(CRONJOB)
    loose["spec"]["concurrencyPolicy"] = "Allow"
    run = loose["spec"]["jobTemplate"]["spec"]
    run["backoffLimit"] = 6
    del run["activeDeadlineSeconds"]
    run["template"]["spec"]["securityContext"] = {}
    found = _tool().faults_of([loose])
    assert found == [
        "CronJob load-code: two runs may go at once; concurrencyPolicy must be Forbid",
        "CronJob load-code: more than two retries",
        "CronJob load-code: no time limit on a run",
        "CronJob load-code: the pod may run as root",
    ]


def test_the_database_update_is_never_retried() -> None:
    upgrade = {
        "kind": "Job",
        "metadata": {"name": "cm-upgrade-0-25-21"},
        "spec": {"backoffLimit": 1, "template": {"spec": POD}},
    }
    assert _tool().faults_of([CRONJOB, upgrade]) == [
        "Job cm-upgrade-0-25-21: the database update is retried; backoffLimit must be 0"
    ]


def test_build_agents_are_capped_and_timed() -> None:
    agents = {
        "kind": "ScaledJob",
        "metadata": {"name": "build-agents"},
        "spec": {"jobTargetRef": {"template": {"spec": {"restartPolicy": "OnFailure"}}}},
    }
    assert _tool().faults_of([CRONJOB, agents]) == [
        "ScaledJob build-agents: no cap on the agents started at once",
        "ScaledJob build-agents: no time limit on an agent's run",
        "ScaledJob build-agents: an agent restarts; restartPolicy must be Never",
    ]
