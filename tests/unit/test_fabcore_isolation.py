"""fabcore stays light: importing all of it pulls in no workflow and no heavy library (#139)."""

import subprocess
import sys

import fabcore.fab.router.post
import luregen.fab.router.post

HEAVY = ("luregen", "build123d", "OCP", "cv2", "skimage", "shapely", "trimesh", "typer")

PROBE = f"""
import importlib, pkgutil, sys
import fabcore
for info in pkgutil.walk_packages(fabcore.__path__, "fabcore."):
    importlib.import_module(info.name)
bad = sorted(m for m in sys.modules if m.split(".")[0] in {HEAVY!r} or m == "matplotlib")
print(",".join(bad))
"""


def test_fabcore_imports_no_workflow_or_heavy_dependency():
    out = subprocess.run(
        [sys.executable, "-c", PROBE], capture_output=True, text=True, encoding="utf-8", check=True
    ).stdout.strip()
    assert out == "", f"fabcore imported: {out}"


def test_luregen_aliases_are_the_fabcore_modules():
    assert luregen.fab.router.post is fabcore.fab.router.post
