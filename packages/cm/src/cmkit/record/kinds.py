"""The release type of a tag, from the forms the settings file states."""

import re

from cmkit.errors import Failure


class BadForm(Failure):
    """A form in the settings file is not a valid pattern."""


def kind(tag: str, forms: dict[str, str]) -> str:
    """Return the first type whose pattern matches the whole tag name, or blank for none."""
    for name, pattern in forms.items():
        try:
            if re.fullmatch(pattern, tag):
                return name
        except re.error as error:
            raise BadForm(
                f"Settings file release.types.{name} is not a valid pattern: {error}"
            ) from error
    return ""
