"""Shared `spec/` catalogs: the spec root, materials and measured hardware masses."""

import tomllib
from pathlib import Path
from typing import Any

from fabcore.config.loader import ConfigError


def find_spec_root(start: Path) -> Path:
    """Nearest ancestor directory named `spec` that holds materials.toml."""
    for parent in [start.resolve(), *start.resolve().parents]:
        if parent.name == "spec" and (parent / "materials.toml").is_file():
            return parent
    raise ConfigError(f"no spec/ root (with materials.toml) above {start}")


def load_materials(spec_root: Path) -> dict[str, dict[str, Any]]:
    data = tomllib.loads((spec_root / "materials.toml").read_text(encoding="utf-8"))
    return data["materials"]


def load_hardware_catalog(spec_root: Path) -> dict[str, dict[str, Any]]:
    catalog: dict[str, dict[str, Any]] = {}
    for file in sorted((spec_root / "hardware").glob("*.toml")):
        for item_id, item in tomllib.loads(file.read_text(encoding="utf-8")).items():
            if item_id in catalog:
                raise ConfigError(f"duplicate hardware id {item_id!r} in {file.name}")
            catalog[item_id] = item
    return catalog
