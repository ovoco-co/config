"""How the kit signs in to Azure DevOps: a personal access token, Entra ID, or the pipeline's.

The settings' `work_tracking.auth` names it (Phase 8.4):
- `pat`, the default: a personal access token from `token_variable`, sent as Basic. It's the
  only choice on Azure DevOps Server.
- `entra`: a Microsoft Entra ID access token for Azure DevOps, from the Azure CLI, sent as
  Bearer. People sign in with `az login`; scheduled runs and pipelines as a service principal
  or a managed identity. No Python package is added, so the kit installs from its own wheels.
- `pipeline`: the run's `System.AccessToken`, sent as Bearer, inside an Azure Pipelines run.
"""

import base64
import os
import subprocess
from collections.abc import Callable, Mapping

from kitcore import credentials

PAT, ENTRA, PIPELINE = "pat", "entra", "pipeline"
AUTHS = (PAT, ENTRA, PIPELINE)
# The Azure DevOps resource an Entra ID token is asked for.
RESOURCE = "499b84ac-1321-427f-aa17-267ca6975798"
PIPELINE_VARIABLE = "SYSTEM_ACCESSTOKEN"

Run = Callable[[list[str]], str | None]


def _az(arguments: list[str]) -> str | None:
    """Return what the Azure CLI prints, or None where it isn't there or fails."""
    try:
        done = subprocess.run(
            ["az", *arguments], capture_output=True, text=True, timeout=60, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


_ENTRA: dict[str, str] = {}


def token(
    auth: str,
    variable: str,
    environ: Mapping[str, str] | None = None,
    run: Run = _az,
) -> str | None:
    """Return the token to send for the way the settings sign in, or None where there's none.

    An Entra ID token is asked of the Azure CLI once for the run, and kept.
    """
    if auth == PIPELINE:
        return (os.environ if environ is None else environ).get(PIPELINE_VARIABLE) or None
    if auth == ENTRA:
        if "token" not in _ENTRA:
            found = run(
                [
                    "account",
                    "get-access-token",
                    "--resource",
                    RESOURCE,
                    "--query",
                    "accessToken",
                    "--output",
                    "tsv",
                ]
            )
            if not found:
                return None
            _ENTRA["token"] = found
        return _ENTRA["token"]
    return credentials.secret(variable, environ)


def bearer(auth: str) -> bool:
    """Return whether the token is sent as Bearer: an Entra ID or a pipeline's is."""
    return auth in (ENTRA, PIPELINE)


def missing(auth: str, variable: str) -> str:
    """Return what to do where the way the settings sign in gives no token."""
    if auth == ENTRA:
        return (
            "The Azure CLI gave no Entra ID token for Azure DevOps; run az login, or as a service"
            " principal or managed identity, then try again"
        )
    if auth == PIPELINE:
        return f"{PIPELINE_VARIABLE} is not set; map System.AccessToken into the step's environment"
    return credentials.missing(variable)


def git_header(auth: str, token: str) -> str:
    """Return the header git sends to the server with the token, Bearer or Basic."""
    if bearer(auth):
        return f"Authorization: Bearer {token}"
    return "Authorization: Basic " + base64.b64encode(f":{token}".encode()).decode()
