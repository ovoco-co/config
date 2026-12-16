"""The fields of a work item type on the server, with their reference names."""

from typing import Any

from cmkit import settings as settings_module
from cmkit import signin, table
from cmkit.ado import Client, CredentialRefused, NoWorkItemType, ServerError, Unreachable
from cmkit.errors import Failure

COLUMNS = ["Field", "Reference name", "Allowed values"]


def rows(found: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return each field's name, reference name, and the values a picklist allows, by name."""
    triples = sorted(
        (
            str(f.get("name", "")),
            str(f.get("referenceName", "")),
            "; ".join(str(v) for v in f.get("allowedValues") or []),
        )
        for f in found
    )
    return [dict(zip(COLUMNS, triple, strict=True)) for triple in triples]


def command(settings: settings_module.Settings, kind: str, as_json: bool) -> tuple[int, str]:
    """Print the fields of a work item type as the server names them."""
    try:
        collection, project = settings.require_work_tracking()
    except settings_module.SettingMissing as error:
        raise Failure(str(error)) from error
    token = signin.token(settings.auth, settings.token_variable)
    if not token:
        raise Failure(signin.missing(settings.auth, settings.token_variable))
    try:
        found = Client(collection, token, bearer=signin.bearer(settings.auth)).type_fields(
            project, kind
        )
    except (CredentialRefused, Unreachable, NoWorkItemType, ServerError) as error:
        raise Failure(str(error)) from error
    return 0, table.render(rows(found), as_json=as_json)
