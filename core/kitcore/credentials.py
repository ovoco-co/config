"""The kits' secrets: a token or password from Windows Credential Manager, or a build's variable.

Each secret has a name, such as `CM_TOKEN`. On the lead's computer it is kept in Credential Manager
as a generic credential, `cm-kit/` and the name, and nowhere else. A pipeline build passes it as a
secret variable of that name instead. The variable is read first, so a build's value stands.
"""

import ctypes
import os
import sys
from collections.abc import Mapping
from ctypes import wintypes

TARGET = "cm-kit/{}"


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
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)  # type: ignore[attr-defined,unused-ignore]
    found = ctypes.POINTER(_Credential)()
    if not advapi.CredReadW(target, 1, 0, ctypes.byref(found)):
        return None
    try:
        blob = ctypes.string_at(found.contents.CredentialBlob, found.contents.CredentialBlobSize)
        return blob.decode("utf-16-le")
    finally:
        advapi.CredFree(found)


def secret(name: str, environ: Mapping[str, str] | None = None) -> str | None:
    """Return a secret by name: a build's variable, else Credential Manager's, or None."""
    found = (os.environ if environ is None else environ).get(name, "")
    return found or windows_credential(TARGET.format(name)) or None


def missing(name: str) -> str:
    """Return the message for a secret neither a variable nor Credential Manager has."""
    return f"{name} is not set, and Credential Manager has no {TARGET.format(name)}"
