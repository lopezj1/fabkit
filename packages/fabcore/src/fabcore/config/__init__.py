"""Workflow-agnostic config plumbing: TOML `extends` layering, `--set` overrides, catalogs."""

from fabcore.config.catalog import find_spec_root, load_hardware_catalog, load_materials
from fabcore.config.loader import (
    ConfigError,
    absolutize_paths,
    apply_overrides,
    deep_merge,
    load_layered,
    parse_value,
    relative_path,
    relativize_paths,
)

__all__ = [
    "ConfigError",
    "absolutize_paths",
    "apply_overrides",
    "deep_merge",
    "find_spec_root",
    "load_hardware_catalog",
    "load_layered",
    "load_materials",
    "parse_value",
    "relative_path",
    "relativize_paths",
]
