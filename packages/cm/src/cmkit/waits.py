"""The waits the server asked of this run, for the command to tell a person (Phase 8.1).

The client records each wait it makes here; `cm` tells them once, as the command ends, and
clears them. It's its own module so the command line can read it without reaching the server.
"""

# Every wait of this run, with its reason.
WAITED: list[tuple[str, float]] = []


def waits_text(waits: list[tuple[str, float]]) -> str:
    """Return the line that tells a person the server slowed the kit, or "" for no wait."""
    if not waits:
        return ""
    total = sum(seconds for _, seconds in waits)
    shown = f"{round(total / 60, 1)} min" if total >= 60 else f"{round(total)} s"
    return f"The server slowed the kit: {len(waits)} waits, {shown} in all"
