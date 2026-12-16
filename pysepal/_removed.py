"""The error an app gets for a name that pysepal 5 removed."""

MIGRATION_GUIDE = (
    "https://github.com/openforis/pysepal/blob/main/docs/guides/migrating-to-pysepal-5.md"
)


def removed_name_error(module: str, name: str, instead: str) -> ImportError:
    """Build the error for ``module.name``, which pysepal 5.0 removed.

    An ``ImportError``, not an ``AttributeError``: ``from module import name``
    replaces an ``AttributeError`` with a bare "cannot import name" and drops
    the message.

    Args:
        module: the module that held the name.
        name: the removed name.
        instead: what to use instead, said after "use".
    """
    return ImportError(
        f"{module}.{name} was removed in pysepal 5.0; use {instead}, "
        f'or pin "pysepal<5". See {MIGRATION_GUIDE}',
        name=module,
    )
