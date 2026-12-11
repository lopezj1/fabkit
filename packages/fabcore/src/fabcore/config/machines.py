"""Machine folders under `spec/` (#138).

Machines live in `spec/machines/<machine>/`. They used to live in `spec/routers/<machine>/`
and `spec/printers/<machine>/`; those paths still resolve, so a checkout or a data root with
the old layout keeps working. When a name exists in both places, `spec/machines/` wins.

A folder in `spec/machines/` is a router when it has a `post.toml`, else a printer when it has
a `machine.toml`.
"""

from pathlib import Path
from typing import Literal

Kind = Literal["router", "printer"]

MACHINES = "machines"
LEGACY = {"router": "routers", "printer": "printers"}


def kind_of(folder: Path) -> Kind | None:
    """The machine kind of a folder in `spec/machines/`, or None if it isn't a machine."""
    if (folder / "post.toml").is_file():
        return "router"
    if (folder / "machine.toml").is_file():
        return "printer"
    return None


def machine_dirs(spec: Path, kind: Kind) -> dict[str, Path]:
    """Every machine folder of `kind`, by name, sorted by name."""
    found: dict[str, Path] = {}
    legacy = spec / LEGACY[kind]
    if legacy.is_dir():
        found.update({p.name: p for p in legacy.iterdir() if p.is_dir()})
    machines = spec / MACHINES
    if machines.is_dir():
        found.update({p.name: p for p in machines.iterdir() if p.is_dir() and kind_of(p) == kind})
    return dict(sorted(found.items()))


def machine_dir(spec: Path, kind: Kind, name: str) -> Path:
    """The folder of machine `name`: `spec/machines/<name>`, else the legacy location.

    Returns the new location when neither exists, so callers report a path that names it.
    """
    new = spec / MACHINES / name
    if new.is_dir():
        return new
    old = spec / LEGACY[kind] / name
    return old if old.is_dir() else new
