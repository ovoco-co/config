"""The joined settings of one repository, each line with the file it came from."""

import json
from dataclasses import asdict

from cmkit import settings as settings_module
from cmkit import table


class NotListed(Exception):
    """The settings list no such repository."""


def text(found: settings_module.Settings, repository: str, as_json: bool = False) -> str:
    """Return a repository's settings lines and branch policies, as text or as JSON.

    Outcomes: the joined layout's lines with their files and the repository's policies; the
    single file's lines, each from the settings file; NotListed for a repository the settings
    do not list.
    """
    wanted = settings_module.folded(repository)
    names = [name for name, _ in found.repositories()]
    name = next((n for n in names if settings_module.folded(n) == wanted), None)
    if name is None:
        raise NotListed(f"The settings list no repository {repository}")
    joined = found.layout == "joined"
    lines = found.shown.get(name if joined else "*", ())
    policies = found.branch_policies.get(name, {}) if joined else {}
    if as_json:
        return json.dumps(
            {
                "repository": name,
                "layout": found.layout,
                "lines": [asdict(line) for line in lines],
                "branch_policies": {p: asdict(v) for p, v in policies.items()},
            },
            indent=2,
        )
    parts = [
        f"Repository: {name}",
        "Layout: joined" if joined else "Layout: single file",
        "",
        table.render([{"Line": s.line, "Value": s.value, "File": s.file} for s in lines]),
    ]
    if joined and not policies:
        parts += [
            "",
            f"Branch policies: none; the repository has no {settings_module.REPOSITORY_FILE}",
        ]
    elif joined:
        parts += ["", "Branch policies:"]
        for branch, policy in policies.items():
            parts += [
                f"  {branch}",
                f"    Work: {policy.work}",
                f"    Changes: {policy.changes}",
                f"    Owner: {policy.owner}",
                f"    Takes from: {', '.join(policy.takes_from)}",
                f"    Sends to: {', '.join(policy.sends_to)}",
                f"    Retires: {policy.retires}",
            ]
    return "\n".join(parts)
