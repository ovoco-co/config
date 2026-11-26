"""The secrets the integration tests need: from Windows Credential Manager or the environment."""

import ctypes
import sys
from collections.abc import Callable, Mapping
from ctypes import wintypes

TARGET = "kits-gate/{}"


class _Credential(ctypes.Structure):
    """The CREDENTIALW structure CredReadW returns."""

    _fields_ = [
        ("Flags", wintypes.DWORD),
        ("Type", wintypes.DWORD),
        ("TargetName", wintypes.LPWSTR),
        ("Comment", wintypes.LPWSTR),
        ("LastWritten", wintypes.FILETIME),
        ("CredentialBlobSize", wintypes.DWORD),
        ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
        ("Persist", wintypes.DWORD),
        ("AttributeCount", wintypes.DWORD),
        ("Attributes", ctypes.c_void_p),
        ("TargetAlias", wintypes.LPWSTR),
        ("UserName", wintypes.LPWSTR),
    ]


def windows_credential(target: str) -> str | None:
    """Return the password of the Windows user's generic credential with this target, or None."""
    if sys.platform != "win32":
        return None
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    found = ctypes.POINTER(_Credential)()
    if not advapi.CredReadW(target, 1, 0, ctypes.byref(found)):
        return None
    try:
        blob = ctypes.string_at(found.contents.CredentialBlob, found.contents.CredentialBlobSize)
        return blob.decode("utf-16-le")
    finally:
        advapi.CredFree(found)


def gather(
    names: tuple[str, ...],
    environ: Mapping[str, str],
    credential: Callable[[str], str | None] = windows_credential,
    job: bool = False,
) -> tuple[dict[str, str], str]:
    """Return the value of each named secret, or the one-line reason one cannot be had."""
    values: dict[str, str] = {}
    for name in names:
        # the pipeline job passes its secrets as secret variables, in the environment only
        stored = None if job else credential(TARGET.format(name))
        value = stored or environ.get(name, "")
        if not value:
            return {}, f"secret {name} is not set"
        values[name] = value
    return values, ""
