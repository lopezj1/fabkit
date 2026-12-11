"""Links in test fixtures that work on Windows without Developer Mode (#148).

`latest` links go through `link_latest` (symlink, else junction, else pointer file), like real
builds. Escape tests need a link to a folder outside the data root: a symlink, else a
directory junction on Windows. A link to a single file has no unprivileged Windows
equivalent, so those tests skip there.
"""

import os
from pathlib import Path

import pytest


def link_dir(link: Path, target: Path) -> None:
    """`link` → the folder `target` (absolute): a symlink, or a junction on Windows."""
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        if os.name != "nt":
            raise
        import _winapi

        _winapi.CreateJunction(str(Path(target).resolve()), str(link))


def link_file(link: Path, target: Path, *, skip: bool = True) -> bool:
    """`link` → the file `target`. Where symlinks need privileges, skip the test, or with
    `skip=False` return False so the test can drop just that case."""
    try:
        link.symlink_to(target)
    except OSError as exc:
        if skip:
            pytest.skip(f"file symlinks unavailable here ({exc})")
        return False
    return True
