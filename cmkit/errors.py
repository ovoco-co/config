"""The one error a command raises when it cannot run; the message names what was wrong."""


class Failure(Exception):
    """A command could not run; the message names what was wrong."""
