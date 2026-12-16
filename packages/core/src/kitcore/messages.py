"""The text an error shows in a message a kit prints."""


def message_of(error: Exception) -> str:
    """Return a file error's reason and its path as written, or another error's own text."""
    if isinstance(error, OSError) and error.filename:
        return f"{error.strerror}: {error.filename}"
    return str(error)
