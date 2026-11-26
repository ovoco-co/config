from cmkit.pipeline import ready

PASSED = {"id": 7, "buildNumber": "20261124.1", "result": "succeeded", "finishTime": "T1"}
FAILED = {"id": 8, "buildNumber": "20261114.1", "result": "failed", "finishTime": "T2"}
TIMELINE = [
    {"type": "Task", "order": 15, "name": "Post the gate outcome", "result": "succeeded"},
    {"type": "Task", "order": 16, "name": ready.GATE_STEP, "result": "failed", "log": {"id": 19}},
    {"type": "Job", "order": 1, "name": "Job", "result": "failed"},
]
OTHER = [
    {
        "type": "Task",
        "order": 6,
        "name": "Install ATC and the additions package",
        "result": "failed",
    },
    {"type": "Task", "order": 16, "name": ready.GATE_STEP, "result": "skipped"},
]
LOG = """2026-11-14T22:08:36.5706793Z Commit    Author  Status
2026-11-14T22:08:36.5707319Z 9e6b669f  Author  authorized
2026-11-14T22:08:36.5707508Z Flagged commits beneath it:
2026-11-14T22:08:36.5707784Z Commit    Author       Status
2026-11-14T22:08:36.5708027Z 0133b572  Author       unlinked
2026-11-14T22:08:36.5708972Z 8693c58d  Author       bypassed
2026-11-14T22:08:36.5711474Z Decisions: cm-decisions.json
2026-11-14T22:08:37.2881443Z ##[error]PowerShell exited with code '1'.
"""


def test_passed_build_is_ready() -> None:
    found = ready.readiness("App", "DevMaster", PASSED, [], "", None, "Approved")
    assert found.ready() and found.failed_step is None and found.flagged == []


def test_gate_log_lines_become_commits() -> None:
    found = ready.readiness("App", "DevMaster", FAILED, TIMELINE, LOG, None, "Approved")
    assert found.failed_step == ready.GATE_STEP
    assert found.flagged == [
        {"commit": "0133b572", "status": "unlinked"},
        {"commit": "8693c58d", "status": "bypassed"},
    ]
    assert not found.ready()


def test_other_failed_step_has_no_commits() -> None:
    found = ready.readiness("App", "DevMaster", FAILED, OTHER, LOG, None, "Approved")
    assert found.failed_step == "Install ATC and the additions package"
    assert found.flagged == []


def test_no_build_is_not_ready() -> None:
    found = ready.readiness("App", "DevMaster", None, [], "", None, "Approved")
    assert not found.ready() and found.build is None


def test_feature_approved_is_ready() -> None:
    feature = {"id": 5695, "state": "Approved"}
    assert ready.readiness("App", "DevMaster", PASSED, [], "", feature, "Approved").ready()


def test_feature_not_approved_is_not_ready() -> None:
    feature = {"id": 5695, "state": "New"}
    assert not ready.readiness("App", "DevMaster", PASSED, [], "", feature, "Approved").ready()


def test_a_log_with_no_flagged_heading_has_no_commits() -> None:
    assert ready.flagged_commits("2026-11-14T22:08:36Z Evidence: x\n") == []


def test_the_lines_follow_the_contract() -> None:
    feature = {"id": 5695, "state": "New"}
    found = ready.readiness("App", "DevMaster", FAILED, TIMELINE, LOG, feature, "Approved")
    assert ready.text(found).splitlines() == [
        "Repository           App",
        "Integration branch   DevMaster",
        "Last build           20261114.1, failed, T2",
        f"Failed step          {ready.GATE_STEP}",
        "Flagged commits      2",
        "  0133b572  unlinked",
        "  8693c58d  bypassed",
        "Feature              5695, New",
        "Ready                no",
    ]
