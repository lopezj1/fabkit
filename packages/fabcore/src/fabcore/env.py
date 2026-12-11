"""Environment variables: `FABKIT_<NAME>`, with the old `LUREGEN_<NAME>` as an alias (#137).

The project was renamed lure-generator → fabkit. Every variable reads `FABKIT_<NAME>` first
and falls back to `LUREGEN_<NAME>` for one release, so existing shells, compose files and CI
settings keep working. New code reads variables through `get` and documents the FABKIT name.
"""

import os

PREFIX = "FABKIT_"
LEGACY_PREFIX = "LUREGEN_"


def name(key: str) -> str:
    """The current variable name for `key` (e.g. `"PROGRESS"` → `"FABKIT_PROGRESS"`)."""
    return PREFIX + key


def get(key: str, default: str | None = None) -> str | None:
    """`$FABKIT_<key>`, else `$LUREGEN_<key>`, else `default`. Empty values count as set."""
    for prefix in (PREFIX, LEGACY_PREFIX):
        value = os.environ.get(prefix + key)
        if value is not None:
            return value
    return default
