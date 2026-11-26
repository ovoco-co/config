"""The workspace lock: an operating system file lock commands share and an upgrade takes alone."""

import sys
import time
from dataclasses import dataclass
from pathlib import Path
from types import TracebackType
from typing import IO

from kitcore.errors import Failure


class LockTimeout(Failure):
    """Another run kept the lock for longer than the wait; the message names the file."""


if sys.platform == "win32":  # pragma: no cover - proved on the Windows setup
    import ctypes
    import msvcrt
    from ctypes import wintypes

    class _Overlapped(ctypes.Structure):
        _fields_ = [
            ("Internal", ctypes.c_void_p),
            ("InternalHigh", ctypes.c_void_p),
            ("Offset", wintypes.DWORD),
            ("OffsetHigh", wintypes.DWORD),
            ("hEvent", wintypes.HANDLE),
        ]

    _KERNEL = ctypes.WinDLL("kernel32", use_last_error=True)
    _KERNEL.LockFileEx.argtypes = [
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.POINTER(_Overlapped),
    ]
    _KERNEL.LockFileEx.restype = wintypes.BOOL
    _KERNEL.UnlockFileEx.argtypes = [
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.POINTER(_Overlapped),
    ]
    _KERNEL.UnlockFileEx.restype = wintypes.BOOL
    _FAIL_IMMEDIATELY = 0x1
    _EXCLUSIVE = 0x2

    def _try(handle: IO[bytes], shared: bool, byte: int) -> bool:
        """Lock one byte of the file without waiting; return whether it was locked."""
        flags = _FAIL_IMMEDIATELY | (0 if shared else _EXCLUSIVE)
        overlapped = _Overlapped()
        overlapped.Offset = byte
        os_handle = msvcrt.get_osfhandle(handle.fileno())
        return bool(_KERNEL.LockFileEx(os_handle, flags, 0, 1, 0, ctypes.byref(overlapped)))

    def _free(handle: IO[bytes], byte: int) -> None:
        overlapped = _Overlapped()
        overlapped.Offset = byte
        os_handle = msvcrt.get_osfhandle(handle.fileno())
        _KERNEL.UnlockFileEx(os_handle, 0, 1, 0, ctypes.byref(overlapped))

else:
    import fcntl

    def _try(handle: IO[bytes], shared: bool, byte: int) -> bool:
        """Lock one byte of the file without waiting; return whether it was locked."""
        mode = fcntl.LOCK_SH if shared else fcntl.LOCK_EX
        try:
            fcntl.lockf(handle.fileno(), mode | fcntl.LOCK_NB, 1, byte)
        except OSError:
            return False
        return True

    def _free(handle: IO[bytes], byte: int) -> None:
        fcntl.lockf(handle.fileno(), fcntl.LOCK_UN, 1, byte)


# Byte 0 is the lock itself. Byte 1 is the queue: a run that waits for the lock alone locks it,
# so a shared run that starts after it waits behind it.
_LOCK = 0
_QUEUE = 1


@dataclass
class _Held:
    handle: IO[bytes]
    shared: bool
    count: int = 1


_HELD: dict[Path, _Held] = {}


class WorkspaceLock:
    """Lock the file while the block runs, waiting up to the timeout for another run.

    A shared lock lets other shared locks in; a lock taken alone keeps every other one out.
    """

    def __init__(
        self, path: Path, timeout: float = 30.0, poll: float = 0.1, shared: bool = False
    ) -> None:
        """Keep the lock file's path, the longest wait in seconds, the pause, and the mode."""
        self.path = path
        self.timeout = timeout
        self.poll = poll
        self.shared = shared

    def __enter__(self) -> "WorkspaceLock":
        """Take the lock, or count it once more where this run has it already.

        Outcomes: the lock taken; LockTimeout after the wait; RuntimeError where this run has
        the lock shared and asks for it alone.
        """
        key = self.path.resolve()
        held = _HELD.get(key)
        if held is not None:
            if held.shared and not self.shared:
                raise RuntimeError(f"{self.path} is shared by this run; it cannot be taken alone")
            held.count += 1
            return self
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle = self.path.open("a+b")
        ends = time.monotonic() + self.timeout
        try:
            self._wait(handle, _QUEUE, ends)
            try:
                self._wait(handle, _LOCK, ends)
            finally:
                _free(handle, _QUEUE)
        except LockTimeout:
            handle.close()
            raise
        _HELD[key] = _Held(handle, self.shared)
        return self

    def _wait(self, handle: IO[bytes], byte: int, ends: float) -> None:
        """Lock one byte in this run's mode, trying again until the time ends."""
        while not _try(handle, self.shared, byte):
            if time.monotonic() >= ends:
                raise LockTimeout(
                    f"{self.path} is in use by another run; wait for it to finish, then run the"
                    " command again"
                )
            time.sleep(self.poll)

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        """Free the lock when the outermost block that took it ends."""
        key = self.path.resolve()
        held = _HELD[key]
        held.count -= 1
        if held.count:
            return
        del _HELD[key]
        _free(held.handle, _LOCK)
        held.handle.close()
