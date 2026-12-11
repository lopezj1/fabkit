"""`fab` entry point, and the deprecated `lure` shim (#137).

`fab` has shop-level commands at the top (`make`, `serve`, `toolpath`, `analyze-gcode`,
`sync-profiles`) and one sub-app per workflow (`fab lure build|check|profile`).

Subcommands are discovered from `luregen.commands`: every non-private module there must
define `register(app: typer.Typer) -> None`. A module with `GROUP = "<workflow>"` registers
on that workflow's sub-app, otherwise on `fab` itself. Features add a module instead of
editing this file. Other workflow packages plug in a sub-app through the `fabkit.workflows`
entry-point group (`name = "pkg.module:register"`, called with the workflow's sub-app).
Keep heavy imports (build123d, OpenCV, …) inside command functions so `--help` is fast.
"""

import importlib
import os
import pkgutil
import sys
from enum import StrEnum
from importlib.metadata import entry_points
from types import ModuleType

import typer

from fabcore import env
from luregen import commands

ENTRY_POINT_GROUP = "fabkit.workflows"
WORKFLOW_PANEL = "Workflows"

# Workflows built into this package: name → help shown by `fab --help`.
WORKFLOWS = {
    "lure": "Fishing lures: profile image + TOML spec → balanced CAD → print/CNC build.",
}


def register_all(
    app: typer.Typer,
    package: ModuleType = commands,
    groups: dict[str, typer.Typer] | None = None,
) -> list[str]:
    """Import every public module in `package` and call its `register(app)`.

    A module with `GROUP = "x"` registers on `groups["x"]` instead of `app`.
    """
    groups = groups or {}
    registered = []
    for info in sorted(pkgutil.iter_modules(package.__path__), key=lambda m: m.name):
        if info.name.startswith("_"):
            continue
        module = importlib.import_module(f"{package.__name__}.{info.name}")
        group = getattr(module, "GROUP", None)
        if group is not None and group not in groups:
            raise RuntimeError(f"{module.__name__}: unknown workflow group {group!r}")
        module.register(groups[group] if group else app)
        registered.append(info.name)
    return registered


class ProgressFormat(StrEnum):
    json = "json"


def _root(
    progress: ProgressFormat | None = typer.Option(
        None, help="Emit @@progress/@@result lines on stderr (see fabcore.progress)."
    ),
) -> None:
    if progress is ProgressFormat.json:
        os.environ[env.name("PROGRESS")] = "1"


def _external_workflows(app: typer.Typer, taken: set[str]) -> None:
    """Workflows of other installed packages (entry-point group `fabkit.workflows`)."""
    for ep in entry_points(group=ENTRY_POINT_GROUP):
        if ep.name in taken:
            continue
        sub = typer.Typer(no_args_is_help=True)
        ep.load()(sub)
        app.add_typer(
            sub,
            name=ep.name,
            help=sub.info.help or f"{ep.name} workflow.",
            rich_help_panel=WORKFLOW_PANEL,
        )
        taken.add(ep.name)


def make_app() -> typer.Typer:
    app = typer.Typer(
        no_args_is_help=True,
        add_completion=False,
        help="fabkit: art and specs → machine-ready output for the shop's printer and router. "
        "Workflows are sub-commands (`fab lure …`); `fab make` turns a build into G-code.",
    )
    app.callback()(_root)
    groups = {name: typer.Typer(no_args_is_help=True, help=h) for name, h in WORKFLOWS.items()}
    register_all(app, groups=groups)
    for name, sub in groups.items():
        app.add_typer(sub, name=name, rich_help_panel=WORKFLOW_PANEL)
    _external_workflows(app, set(groups))
    return app


def _utf8_stdio() -> None:
    # Piped stdio uses the locale encoding (cp1252 on Windows), which can't encode "→" or
    # "°"; the web job runner decodes the child's output as UTF-8 (#148).
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def main() -> None:
    """`fab …`."""
    _utf8_stdio()
    make_app()(prog_name="fab")


# ---- deprecated `lure` shim (one release) ------------------------------------------------

_LURE_WORKFLOW = {"build", "check", "profile"}
_RENAMED = {"fab": "make"}


def translate_lure_argv(argv: list[str]) -> list[str]:
    """Old `lure …` arguments → `fab …` arguments.

    `lure build|check|profile` → `fab lure …`, `lure fab` → `fab make`; the rest (`serve`,
    `toolpath`, `analyze-gcode`, `sync-profiles`, `--help`) keeps its name. Root options
    before the command (`--progress json`) stay in front.
    """
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--progress":
            i += 2
        elif arg.startswith("-"):
            i += 1
        else:
            break
    if i >= len(argv):
        return list(argv)
    cmd = argv[i]
    if cmd in _LURE_WORKFLOW:
        return [*argv[:i], "lure", *argv[i:]]
    if cmd in _RENAMED:
        return [*argv[:i], _RENAMED[cmd], *argv[i + 1 :]]
    return list(argv)


def lure_main() -> None:
    """`lure …`: forwards to `fab` with a deprecation note on stderr."""
    _utf8_stdio()
    args = translate_lure_argv(sys.argv[1:])
    print(
        f"lure is deprecated and will be removed in the next release; use: fab {' '.join(args)}",
        file=sys.stderr,
    )
    make_app()(args=args, prog_name="fab")
