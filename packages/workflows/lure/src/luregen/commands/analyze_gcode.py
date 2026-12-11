from pathlib import Path

import typer


def register(app: typer.Typer) -> None:
    @app.command("analyze-gcode")
    def analyze_gcode(
        gcode: Path = typer.Argument(..., help="Reference G-code file.", exists=True),
        machine: str | None = typer.Option(
            None, help="Router under spec/machines to diff against; defaults to the only one."
        ),
        spec: Path = typer.Option(Path("spec"), help="Spec root."),
        out: Path | None = typer.Option(None, help="Also write the proposed post.toml here."),
    ) -> None:
        """Infer post-processor settings from a reference G-code file."""
        from fabcore.fab.router.analyze import analyze, diff, propose, summary, to_toml
        from fabcore.fab.router.post_config import load_post

        current = None
        current_path = _current_post(spec, machine)
        if current_path is not None:
            current = load_post(current_path)
        result = analyze(gcode.read_text(errors="replace", encoding="utf-8"))
        proposed = propose(result, current)
        typer.echo(f"# Inferred from {gcode.name}\n{summary(result)}\n")
        typer.echo("# Proposed post.toml\n" + to_toml(proposed))
        if current_path is not None:
            d = diff(current, proposed)
            typer.echo(f"# Diff against {current_path}\n" + (d or "(no changes)\n"))
        if out is not None:
            out.write_text(to_toml(proposed), encoding="utf-8", newline="\n")
            typer.echo(f"wrote {out}")


def _current_post(spec: Path, machine: str | None) -> Path | None:
    from fabcore.config.machines import machine_dir, machine_dirs

    if machine is None:
        found = [p for p in machine_dirs(spec, "router").values() if (p / "post.toml").is_file()]
        if len(found) != 1:
            return None
        return found[0] / "post.toml"
    path = machine_dir(spec, "router", machine) / "post.toml"
    if not path.is_file():
        raise typer.BadParameter(f"no post.toml at {path}")
    return path
