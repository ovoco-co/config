import io

from kitcore.gate.job import push_job


def test_running_pushes() -> None:
    pushed: list[list[str]] = []
    out = io.StringIO()
    code = push_job(lambda: "Running", pushed.append, out)
    assert (code, pushed) == (0, [["push", "ado", "source"]])


def test_stopped_no_push() -> None:
    pushed: list[list[str]] = []
    out = io.StringIO()
    assert push_job(lambda: "Stopped", pushed.append, out) == 3
    assert pushed == []
    assert out.getvalue() == (
        "TFSJobAgent is stopped, so the job would not be queued; start it with "
        "Start-Service TFSJobAgent, then run push-job again\n"
    )


def test_unreadable_no_push() -> None:
    pushed: list[list[str]] = []
    out = io.StringIO()
    assert push_job(lambda: "", pushed.append, out) == 3
    assert pushed == []
    assert out.getvalue() == (
        "TFSJobAgent cannot be checked on this system, so the job is not queued from here\n"
    )


def test_dry_run() -> None:
    pushed: list[list[str]] = []
    out = io.StringIO()
    assert push_job(lambda: "Running", pushed.append, out, dry_run=True) == 0
    assert pushed == []
    assert out.getvalue() == "dry run: would run git push ado source, which queues the job\n"
