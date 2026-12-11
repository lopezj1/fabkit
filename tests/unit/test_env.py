"""FABKIT_* environment variables with LUREGEN_* aliases (#137)."""

from fabcore import env, progress


def test_new_name_wins_over_legacy(monkeypatch):
    monkeypatch.setenv("LUREGEN_SLICER", "old")
    monkeypatch.setenv("FABKIT_SLICER", "new")
    assert env.get("SLICER") == "new"


def test_legacy_name_still_works(monkeypatch):
    monkeypatch.delenv("FABKIT_SLICER", raising=False)
    monkeypatch.setenv("LUREGEN_SLICER", "old")
    assert env.get("SLICER") == "old"


def test_default_when_unset(monkeypatch):
    monkeypatch.delenv("FABKIT_SLICER", raising=False)
    monkeypatch.delenv("LUREGEN_SLICER", raising=False)
    assert env.get("SLICER") is None
    assert env.get("SLICER", "x") == "x"


def test_legacy_progress_flag_enables_progress(monkeypatch):
    monkeypatch.delenv("FABKIT_PROGRESS", raising=False)
    monkeypatch.setenv("LUREGEN_PROGRESS", "1")
    assert progress.enabled()
    assert progress.ENV == "FABKIT_PROGRESS"
