"""Stamped build folders, workflow-agnostic.

A build lives in `<out_root>/<group…>/<YYYYMMDD-HHMMSS>-<gitsha>[-dirty]/`, with a `latest`
symlink beside it and a `resolved.toml` inside (what makes a folder a build). Workflows
choose the group folders (the lure uses `<family>/<variant>`) and what else to write.
"""

import os
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class GitInfo:
    sha: str
    dirty: bool


def git_info(cwd: Path) -> GitInfo:
    """Short HEAD sha and dirty flag; falls back to $LUREGEN_GIT_SHA / $LUREGEN_GIT_DIRTY
    (set in images built without .git), then to "nogit"."""

    def run(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=cwd, capture_output=True, text=True, check=True
        ).stdout.strip()

    try:
        sha = run("rev-parse", "--short=7", "HEAD")
        dirty = bool(run("status", "--porcelain", "--untracked-files=no"))
    except (subprocess.CalledProcessError, FileNotFoundError):
        sha = os.environ.get("LUREGEN_GIT_SHA", "").strip()[:7] or "nogit"
        dirty = os.environ.get("LUREGEN_GIT_DIRTY", "").strip().lower() in {"1", "true", "yes"}
        return GitInfo(sha=sha, dirty=dirty)
    return GitInfo(sha=sha, dirty=dirty)


def build_stamp(now: datetime, git: GitInfo) -> str:
    """`YYYYMMDD-HHMMSS-<sha>[-dirty]`, the name of a build folder."""
    return f"{now:%Y%m%d-%H%M%S}-{git.sha}" + ("-dirty" if git.dirty else "")


def link_latest(group_dir: Path, stamp: str) -> None:
    """Atomically point `<group_dir>/latest` at the build folder `stamp`."""
    latest = group_dir / "latest"
    tmp = group_dir / ".latest.tmp"
    tmp.unlink(missing_ok=True)
    tmp.symlink_to(stamp, target_is_directory=True)
    os.replace(tmp, latest)


def resolve_build_dir(path: Path) -> Path:
    """Accept a build folder, a `latest` link, or a variant folder (uses its `latest`)."""
    path = path.resolve()
    if (path / "resolved.toml").is_file():
        return path
    if (path / "latest" / "resolved.toml").is_file():
        return (path / "latest").resolve()
    raise FileNotFoundError(f"{path} is not a build folder (no resolved.toml)")
