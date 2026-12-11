"""Stamped build folders, workflow-agnostic.

A build lives in `<out_root>/<group…>/<YYYYMMDD-HHMMSS>-<gitsha>[-dirty]/`, with a `latest`
link beside it and a `resolved.toml` inside (what makes a folder a build). Workflows
choose the group folders (the lure uses `<family>/<variant>`) and what else to write.

`latest` is a symlink where the OS allows one. Windows refuses symlinks without Developer
Mode (WinError 1314), so there it is a directory junction, and where neither works a plain
pointer file holding the build folder's name. Readers go through `latest_target` /
`follow_latest` so all three resolve.
"""

import os
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from fabcore import env


@dataclass(frozen=True)
class GitInfo:
    sha: str
    dirty: bool


def git_info(cwd: Path) -> GitInfo:
    """Short HEAD sha and dirty flag; falls back to $FABKIT_GIT_SHA / $FABKIT_GIT_DIRTY
    (set in images built without .git), then to "nogit"."""

    def run(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", check=True
        ).stdout.strip()

    try:
        sha = run("rev-parse", "--short=7", "HEAD")
        dirty = bool(run("status", "--porcelain", "--untracked-files=no"))
    except (subprocess.CalledProcessError, FileNotFoundError):
        sha = (env.get("GIT_SHA") or "").strip()[:7] or "nogit"
        dirty = (env.get("GIT_DIRTY") or "").strip().lower() in {"1", "true", "yes"}
        return GitInfo(sha=sha, dirty=dirty)
    return GitInfo(sha=sha, dirty=dirty)


def build_stamp(now: datetime, git: GitInfo) -> str:
    """`YYYYMMDD-HHMMSS-<sha>[-dirty]`, the name of a build folder."""
    return f"{now:%Y%m%d-%H%M%S}-{git.sha}" + ("-dirty" if git.dirty else "")


LATEST = "latest"


def _remove_link(path: Path) -> None:
    """Remove a symlink, junction or pointer file at `path` (never a real folder's contents)."""
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_junction():
        os.rmdir(path)  # removes the junction itself, not its target
    elif path.exists():
        raise FileExistsError(f"{path} is a real folder, not a `latest` link")


def _make_junction(link: Path, target: Path) -> None:
    import _winapi  # Windows only; junctions need no privilege, unlike symlinks

    _winapi.CreateJunction(str(target.resolve()), str(link))


def link_latest(group_dir: Path, stamp: str) -> str:
    """Point `<group_dir>/latest` at the build folder `stamp`; return the kind of link made
    (`symlink`, `junction` or `pointer`). The symlink swap is atomic; the fallbacks replace
    the old link in place."""
    latest = group_dir / LATEST
    tmp = group_dir / ".latest.tmp"
    _remove_link(tmp)
    try:
        tmp.symlink_to(stamp, target_is_directory=True)
    except OSError:
        pass
    else:
        try:
            os.replace(tmp, latest)
        except OSError:  # Windows can't replace a directory link in one step
            _remove_link(latest)
            os.replace(tmp, latest)
        return "symlink"
    _remove_link(latest)
    if os.name == "nt":
        try:
            _make_junction(latest, group_dir / stamp)
            return "junction"
        except OSError:
            pass
    latest.write_text(stamp + "\n", encoding="utf-8", newline="\n")
    return "pointer"


def latest_target(group_dir: Path) -> Path | None:
    """The build folder `<group_dir>/latest` points at, or None (no link, or a dangling one)."""
    latest = group_dir / LATEST
    if latest.is_file():
        name = latest.read_text(encoding="utf-8").strip()
        if not name or Path(name).name != name or name in (".", ".."):
            return None
        target = group_dir / name
        return target.resolve() if target.is_dir() else None
    if latest.is_dir():
        return latest.resolve()
    return None


def follow_latest(path: Path) -> Path:
    """`path`, or the build folder it names when it is a `latest` pointer file."""
    if path.name == LATEST and path.is_file():
        target = latest_target(path.parent)
        if target is not None:
            return target
    return path


def resolve_build_dir(path: Path) -> Path:
    """Accept a build folder, a `latest` link, or a variant folder (uses its `latest`)."""
    path = follow_latest(path.resolve())
    if (path / "resolved.toml").is_file():
        return path
    target = latest_target(path)
    if target is not None and (target / "resolved.toml").is_file():
        return target
    raise FileNotFoundError(f"{path} is not a build folder (no resolved.toml)")
