"""Lure config loading: `fabcore.config.loader` bound to the lure's path-valued keys.

Precedence (low → high): `_common.toml` ← `family.toml` ← variant ← `--set`; see
`fabcore.config.loader` for `extends` and override semantics.
"""

from pathlib import Path
from typing import Any

from fabcore.config import loader as _core
from fabcore.config.loader import (
    ConfigError,
    apply_overrides,
    deep_merge,
    parse_value,
    relative_path,
)

__all__ = [
    "PATH_KEYS",
    "ConfigError",
    "absolutize_paths",
    "apply_overrides",
    "deep_merge",
    "load_layered",
    "parse_value",
    "relative_path",
    "relativize_paths",
]

# Keys holding file paths; made absolute relative to the file that set them.
PATH_KEYS: frozenset[tuple[str, str]] = frozenset(
    {("profile", "image"), ("profile", "top_image"), ("profile", "preset")}
)


def load_layered(path: Path) -> dict[str, Any]:
    """Load `path` and every ancestor named by `extends`, merged child-over-parent."""
    return _core.load_layered(path, PATH_KEYS)


def absolutize_paths(data: dict[str, Any], base: Path) -> dict[str, Any]:
    """Make the `PATH_KEYS` values of `data` absolute (relative ones are taken from `base`).

    Mutates and returns `data`.
    """
    return _core.absolutize_paths(data, base, PATH_KEYS)


def relativize_paths(data: dict[str, Any], base: Path) -> dict[str, Any]:
    """Write the `PATH_KEYS` values of `data` relative to `base` (POSIX separators).

    The inverse of `absolutize_paths`; paths outside `base` get `..` segments. Mutates and
    returns `data`.
    """
    return _core.relativize_paths(data, base, PATH_KEYS)
