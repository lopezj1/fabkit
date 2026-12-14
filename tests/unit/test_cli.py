import importlib
import sys
import types
from pathlib import Path

import pytest
import typer
from typer.testing import CliRunner

from luregen.cli import make_app, register_all, translate_lure_argv

TOP = {"make", "serve", "toolpath", "sync-profiles", "analyze-gcode", "verify", "lure"}
LURE = {"profile", "build", "check"}


def test_help_lists_commands_and_workflows():
    result = CliRunner().invoke(make_app(), ["--help"])
    assert result.exit_code == 0
    for name in TOP:
        assert name in result.output
    assert "Workflows" in result.output
    result = CliRunner().invoke(make_app(), ["lure", "--help"])
    assert result.exit_code == 0
    for name in LURE:
        assert name in result.output


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (["build", "v.toml", "--set", "a=1"], ["lure", "build", "v.toml", "--set", "a=1"]),
        (["check", "b"], ["lure", "check", "b"]),
        (["profile", "x.jpg", "-o", "x.csv"], ["lure", "profile", "x.jpg", "-o", "x.csv"]),
        (["fab", "b", "--format", "cnc"], ["make", "b", "--format", "cnc"]),
        (["--progress", "json", "build", "v"], ["--progress", "json", "lure", "build", "v"]),
        (["--progress", "json", "fab", "b"], ["--progress", "json", "make", "b"]),
        (["serve", "--port", "1"], ["serve", "--port", "1"]),
        (["toolpath", "a.nc"], ["toolpath", "a.nc"]),
        (["--help"], ["--help"]),
        ([], []),
    ],
)
def test_lure_shim_translates_old_commands(old, new):
    assert translate_lure_argv(old) == new


def test_lure_shim_warns_and_forwards(monkeypatch, capsys, tmp_path):
    from luregen import cli

    monkeypatch.setattr(sys, "argv", ["lure", "fab", str(tmp_path / "x"), "--format", "print"])
    with pytest.raises(SystemExit) as exc:
        cli.lure_main()
    assert exc.value.code == 1  # `fab make` ran and failed cleanly on the missing build
    err = capsys.readouterr().err
    assert "lure is deprecated" in err
    assert "fab make" in err
    assert "print error" in err


def test_new_command_module_is_discovered_without_editing_cli(tmp_path: Path, monkeypatch):
    pkg = tmp_path / "fakecmds"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("", encoding="utf-8", newline="\n")
    (pkg / "_private.py").write_text(
        "raise RuntimeError('private modules are skipped')\n", encoding="utf-8", newline="\n"
    )
    (pkg / "hello.py").write_text(
        "import typer\n\n"
        "def register(app):\n"
        "    @app.command('hello')\n"
        "    def hello():\n"
        "        typer.echo('hi')\n",
        encoding="utf-8",
        newline="\n",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    fakecmds = importlib.import_module("fakecmds")
    app = typer.Typer()

    @app.callback()
    def _root() -> None: ...

    assert register_all(app, fakecmds) == ["hello"]
    result = CliRunner().invoke(app, ["hello"])
    assert result.output.strip() == "hi"
    sys.modules.pop("fakecmds", None)
    assert isinstance(fakecmds, types.ModuleType)


def test_fab_print_without_a_build_fails_cleanly(tmp_path):
    result = CliRunner().invoke(make_app(), ["make", str(tmp_path / "x"), "--format", "print"])
    assert result.exit_code == 1
    assert "print error" in result.output
