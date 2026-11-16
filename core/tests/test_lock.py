import subprocess
import sys
import time
from pathlib import Path

import pytest
from kitcore.lock import LockTimeout, WorkspaceLock

HOLDER = (
    "import sys\n"
    "from pathlib import Path\n"
    "from kitcore.lock import WorkspaceLock\n"
    "with WorkspaceLock(Path(sys.argv[1])):\n"
    "    print('held', flush=True)\n"
    "    sys.stdin.read()\n"
)


def _holder(path: Path) -> subprocess.Popen[str]:
    run = subprocess.Popen(
        [sys.executable, "-c", HOLDER, str(path)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    assert run.stdout is not None
    assert run.stdout.readline().strip() == "held"
    return run


def test_a_lock_another_run_holds_is_waited_for_then_refused_naming_the_file(
    tmp_path: Path,
) -> None:
    path = tmp_path / "cm.lock"
    run = _holder(path)
    try:
        started = time.monotonic()
        with pytest.raises(LockTimeout, match="cm.lock"), WorkspaceLock(path, timeout=0.5):
            pass
        assert time.monotonic() - started >= 0.5
    finally:
        run.communicate("")


def test_a_lock_freed_by_another_run_is_taken(tmp_path: Path) -> None:
    path = tmp_path / "cm.lock"
    run = _holder(path)
    run.communicate("")
    with WorkspaceLock(path, timeout=1) as lock:
        assert lock.path == path


def test_a_run_that_holds_the_lock_may_take_it_again(tmp_path: Path) -> None:
    path = tmp_path / "cm.lock"
    with WorkspaceLock(path, timeout=0.2), WorkspaceLock(path, timeout=0.2):
        pass
    run = _holder(path)
    run.communicate("")


def test_the_lock_file_is_made_with_its_folder(tmp_path: Path) -> None:
    path = tmp_path / "new" / "cm.lock"
    with WorkspaceLock(path):
        assert path.is_file()


SHARED_HOLDER = (
    "import os, sys\n"
    "from pathlib import Path\n"
    "from kitcore.lock import WorkspaceLock\n"
    "wait = float(os.environ.get('KIT_LOCK_WAIT', '30'))\n"
    "with WorkspaceLock(Path(sys.argv[1]), timeout=wait, shared=True):\n"
    "    print('held', flush=True)\n"
    "    sys.stdin.read()\n"
)


def _shared_holder(path: Path) -> subprocess.Popen[str]:
    run = subprocess.Popen(
        [sys.executable, "-c", SHARED_HOLDER, str(path)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    assert run.stdout is not None
    assert run.stdout.readline().strip() == "held"
    return run


def test_two_runs_may_hold_the_lock_shared_at_once(tmp_path: Path) -> None:
    path = tmp_path / "cm.lock"
    run = _shared_holder(path)
    try:
        with WorkspaceLock(path, timeout=0.5, shared=True):
            pass
    finally:
        run.communicate("")


def test_a_run_that_holds_the_lock_shared_keeps_out_one_that_wants_it_alone(
    tmp_path: Path,
) -> None:
    path = tmp_path / "cm.lock"
    run = _shared_holder(path)
    try:
        with pytest.raises(LockTimeout), WorkspaceLock(path, timeout=0.3):
            pass
    finally:
        run.communicate("")


def test_a_run_that_holds_the_lock_alone_keeps_out_one_that_wants_it_shared(
    tmp_path: Path,
) -> None:
    path = tmp_path / "cm.lock"
    run = _holder(path)
    try:
        with pytest.raises(LockTimeout), WorkspaceLock(path, timeout=0.3, shared=True):
            pass
    finally:
        run.communicate("")


def test_a_run_holding_the_lock_alone_may_take_it_shared_too(tmp_path: Path) -> None:
    path = tmp_path / "cm.lock"
    with WorkspaceLock(path), WorkspaceLock(path, shared=True):
        pass


def test_a_run_holding_the_lock_shared_is_refused_it_alone(tmp_path: Path) -> None:
    path = tmp_path / "cm.lock"
    with WorkspaceLock(path, shared=True), pytest.raises(RuntimeError, match="shared"):
        with WorkspaceLock(path):
            pass
    with WorkspaceLock(path, timeout=0.2):
        pass


def test_a_run_waiting_for_the_lock_alone_keeps_out_later_shared_runs(tmp_path: Path) -> None:
    import threading

    path = tmp_path / "cm.lock"
    first = _shared_holder(path)
    taken = threading.Event()

    def upgrade() -> None:
        with WorkspaceLock(path, timeout=10):
            taken.set()

    waiter = threading.Thread(target=upgrade)
    waiter.start()
    time.sleep(0.5)
    later = subprocess.run(
        [sys.executable, "-c", SHARED_HOLDER, str(path)],
        input="",
        capture_output=True,
        text=True,
        env={**__import__("os").environ, "KIT_LOCK_WAIT": "0.5"},
        timeout=20,
    )
    try:
        assert "LockTimeout" in later.stderr
        assert not taken.is_set()
    finally:
        first.communicate("")
    waiter.join(10)
    assert taken.is_set()
