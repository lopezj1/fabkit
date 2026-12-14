"""`fab verify`: the one G-code gate for every `.nc` (#140). Logic: `fabcore.fab.router.gate`."""

import json
import re
from pathlib import Path

import typer

_LENGTH = re.compile(r"^\s*([-+]?(?:\d+\.?\d*|\.\d+))\s*(mm|in)?\s*$", re.I)


def parse_length(text: str, unit: str | None = None) -> float:
    """`0.125in`, `3.2mm` or `3.2` (mm unless `unit` says otherwise) → mm."""
    m = _LENGTH.match(text)
    if not m:
        raise typer.BadParameter(f"not a length: {text!r} (e.g. 0.125in or 3.2mm)")
    u = (m[2] or unit or "mm").lower()
    return float(m[1]) * (25.4 if u == "in" else 1.0)


def parse_stock(text: str):
    """`x0,y0,z0:x1,y1,z1[in|mm]` → ((x0, y0, z0), (x1, y1, z1)) in mm."""
    m = re.match(r"^(.*?)(mm|in)?\s*$", text.strip(), re.I)
    body, unit = m[1], m[2]
    try:
        lo, hi = body.split(":")
        a = [parse_length(v, unit) for v in lo.split(",")]
        b = [parse_length(v, unit) for v in hi.split(",")]
    except (ValueError, typer.BadParameter) as exc:
        raise typer.BadParameter(f"--stock wants x0,y0,z0:x1,y1,z1[in|mm], got {text!r}") from exc
    if len(a) != 3 or len(b) != 3:
        raise typer.BadParameter(f"--stock wants three numbers per corner, got {text!r}")
    return (a[0], a[1], a[2]), (b[0], b[1], b[2])


def parse_tool(text: str):
    """`503=0.25in` or `102=3.175` (optionally `:ball`) → (number, ToolShape)."""
    from fabcore.fab.router.sim import ToolShape

    m = re.match(r"^\s*T?(\d+)\s*=\s*([^:]+?)\s*(?::\s*(flat|ball))?\s*$", text, re.I)
    if not m:
        raise typer.BadParameter(f"--tool wants N=DIA[in|mm][:flat|ball], got {text!r}")
    return int(m[1]), ToolShape((m[3] or "flat").lower(), parse_length(m[2]))


def register(app: typer.Typer) -> None:
    @app.command("verify")
    def verify_cmd(
        files: list[Path] = typer.Argument(
            ..., help="G-code files of one setup, in run order.", exists=True, dir_okay=False
        ),
        machine: str | None = typer.Option(
            None, help="Router under spec/machines; defaults to the only one with a post."
        ),
        spec: Path = typer.Option(Path("spec"), help="Spec root."),
        stock: str | None = typer.Option(
            None, help="Stock box x0,y0,z0:x1,y1,z1 with an optional in/mm suffix (default mm)."
        ),
        stock_top: str | None = typer.Option(
            None, help="Stock top Z for Z-zero-at-bottom files (e.g. 0.125in)."
        ),
        z_zero: str = typer.Option("auto", help="auto | top | bottom, when no stock is given."),
        tool: list[str] = typer.Option(
            [], help="Tool diameter N=DIA[in|mm][:flat|ball], repeatable (e.g. 503=0.25in)."
        ),
        plunge_feed_ratio: float = typer.Option(
            0.75, help="A plunge at ≤ this × the tool's fastest feed is deliberate."
        ),
        strict_plunge: bool = typer.Option(
            False, help="Every straight-down move into material is an error."
        ),
        out: Path | None = typer.Option(
            None, help="Write report.json, report.md and preview.png into this folder."
        ),
        as_json: bool = typer.Option(False, "--json", help="Print the JSON report."),
    ) -> None:
        """Check G-code from any source (fabkit, Fusion, Carbide Create) before it runs.

        Travel and work area, safe Z, forbidden and unsupported codes, units, spindle dial,
        tool changes, runtime, and straight-down moves into material across the files in
        order. Exits 1 on any error.
        """
        from fabcore import progress
        from fabcore.fab.router.gate import GateOptions, gate
        from fabcore.fab.router.post_config import load_machine, load_post, load_tools
        from fabcore.fab.router.sim import ToolShape

        if z_zero not in ("auto", "top", "bottom"):
            raise typer.BadParameter("--z-zero is auto, top or bottom")
        mdir = _machine_dir(spec, machine)
        post = load_post(mdir / "post.toml")
        mach = load_machine(mdir / "machine.toml")
        library: dict[int, ToolShape] = {}
        if (mdir / "tools.toml").is_file():
            for t in load_tools(mdir / "tools.toml").tools.values():
                library.setdefault(t.number, ToolShape(t.shape, t.diameter))
        opts = GateOptions(
            stock=parse_stock(stock) if stock else None,
            stock_top=parse_length(stock_top) if stock_top else None,
            z_zero=z_zero,  # type: ignore[arg-type]
            tools=dict(parse_tool(t) for t in tool),
            plunge_feed_ratio=plunge_feed_ratio,
            strict_plunge=strict_plunge,
        )
        progress.emit("verify", 0.0, f"checking {len(files)} file(s)")
        texts = [(f.name, f.read_text(encoding="utf-8", errors="replace")) for f in files]
        rep = gate(texts, post, mach, library, opts, machine_name=f"{mach.name} ({mdir.name})")
        data = rep.to_dict()
        if out is not None:
            out.mkdir(parents=True, exist_ok=True)
            (out / "report.json").write_text(
                json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n"
            )
            (out / "report.md").write_text(rep.to_markdown(), encoding="utf-8", newline="\n")
            try:
                rep.save_preview(out / "preview.png")
            except ImportError:
                typer.echo("preview.png skipped: matplotlib is not installed", err=True)
        typer.echo(json.dumps(data, indent=1) if as_json else rep.to_markdown())
        progress.result(ok=rep.ok, out=str(out) if out else None)
        if not rep.ok:
            raise typer.Exit(code=1)


def _machine_dir(spec: Path, machine: str | None) -> Path:
    from fabcore.config.machines import machine_dir, machine_dirs

    if machine is None:
        found = [p for p in machine_dirs(spec, "router").values() if (p / "post.toml").is_file()]
        if len(found) != 1:
            raise typer.BadParameter("several or no routers in the spec: pass --machine")
        return found[0]
    path = machine_dir(spec, "router", machine)
    if not (path / "post.toml").is_file():
        raise typer.BadParameter(f"no post.toml at {path}")
    return path
