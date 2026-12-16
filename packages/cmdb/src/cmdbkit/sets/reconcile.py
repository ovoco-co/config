"""Each type's count in a working set and in the database, compared."""


def differences(
    set_counts: dict[str, int], held_counts: dict[str, int]
) -> list[tuple[str, int, int]]:
    """Return each type whose counts differ, with the working set's count and the database's."""
    return [
        (type_name, count, held_counts.get(type_name, 0))
        for type_name, count in set_counts.items()
        if count != held_counts.get(type_name, 0)
    ]
