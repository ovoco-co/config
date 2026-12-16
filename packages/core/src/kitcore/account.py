"""The account signed in to the operating system, which a recorded decision keeps."""

import os
from collections.abc import Mapping


def signed_in(environ: Mapping[str, str] = os.environ) -> str:
    """Return the signed-in account: the domain, a backslash, and the user, or the user alone."""
    domain = environ.get("USERDOMAIN", "")
    user = environ.get("USERNAME") or environ.get("USER") or ""
    return f"{domain}\\{user}" if domain and user else user
