"""The one error a command raises when it cannot run; the message names what was wrong.

It is kit-core's, so a refusal from kit-core's SQL Server layer is one too.
"""

from kitcore.errors import Failure

__all__ = ["Failure"]
