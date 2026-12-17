"""One G-code gate for every `.nc`, whatever produced it (#140).

`gate()` checks the files of one setup, in run order, against a router machine and its post:
the static checks of `verify` (syntax, forbidden and unsupported codes, rapids below safe Z,
cutting with the spindle off, travel, G53 limits, arc radii, runtime) plus

- units (G20/G21, mixed, unset) and the source dialect: fabkit/Carbide post, Carbide Create
  (inches, Z zero at the stock bottom, `M0 ;T<n>` tool changes) or Fusion;
- the stock: `--stock`, the `(stockMin/stockMax)` header, or inferred from the Z zero;
- the spindle dial note for every S word (a hand-set router ignores S);
- tool changes (`M6 T<n>` and Carbide Create's `M0 ;T<n>`), counted into the time estimate;
- the plunge-into-stock check across the files (`plunge.check_plunges`);
- the work area of the machine's workholding.

`GateReport.to_dict()` is the JSON report, `to_markdown()` the summary, `save_preview()` a
toolpath PNG (needs the `plot` extra).
"""

import hashlib
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from fabcore.fab.gcode import GcodeSyntaxError, Line, Motion, ToolChange, arc_points, interpret
from fabcore.fab.router.feeds import dial_to_rpm, rpm_to_dial
from fabcore.fab.router.plunge import (
    FilePlunges,
    Plunge,
    check_plunges,
    pause_tool_changes,
    program_scale,
)
from fabcore.fab.router.post_config import MachineConfig, PostConfig
from fabcore.fab.router.sim import ToolShape
from fabcore.fab.router.verify import Issue, Report, _parse, stock_from_header, verify

Vec3 = tuple[float, float, float]
ZZero = Literal["auto", "top", "bottom"]
_UNBOUNDED = 1e9


@dataclass(frozen=True)
class GateOptions:
    stock: tuple[Vec3, Vec3] | None = None  # mm
    stock_top: float | None = None  # mm, for Z-zero-at-bottom programs without a header
    z_zero: ZZero = "auto"
    tools: Mapping[int, ToolShape] = field(default_factory=dict)  # --tool overrides
    plunge_feed_ratio: float = 0.75
    strict_plunge: bool = False
    below_stock_mm: float = 0.5


@dataclass
class FileResult:
    name: str
    sha256: str
    lines: int
    dialect: str
    units: str  # "in" | "mm" | "mixed" | "unset"
    z_zero: str  # "top" | "bottom"
    stock: tuple[Vec3, Vec3]
    stock_source: str
    report: Report
    tool_changes: list[dict[str, Any]] = field(default_factory=list)
    spindle: list[dict[str, Any]] = field(default_factory=list)
    plunges: FilePlunges | None = None
    issues: list[Issue] = field(default_factory=list)  # verify's + the gate's
    runtime_s: float = 0.0
    scale: float = 1.0  # mm per program unit
    paths: list[tuple[str, list[Vec3]]] = field(default_factory=list)  # for the preview

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "warning"]


@dataclass
class GateReport:
    machine: str
    post: str
    files: list[FileResult]
    options: GateOptions

    @property
    def ok(self) -> bool:
        return not any(f.errors for f in self.files)

    @property
    def runtime_s(self) -> float:
        return sum(f.runtime_s for f in self.files)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "machine": self.machine,
            "post": self.post,
            "runtime_s": round(self.runtime_s, 1),
            "files": [_file_dict(f) for f in self.files],
        }

    def to_markdown(self) -> str:
        return _markdown(self)

    def save_preview(self, path: Path) -> Path:
        return _preview(self, path)


def _r(v: float, n: int = 3) -> float | None:
    return round(v, n) if math.isfinite(v) else None


def _vec(p: Vec3) -> list[float | None]:
    return [_r(c) for c in p]


def _plunge_dict(p: Plunge) -> dict[str, Any]:
    return {
        "line": p.line,
        "mode": p.mode,
        "feed_mm_min": _r(p.feed, 1) if p.feed else None,
        "xy": [_r(p.x), _r(p.y)],
        "z_from": _r(p.z_from),
        "z_to": _r(p.z_to),
        "material_top": _r(p.surface),
        "depth_mm": _r(p.depth),
        "tool": p.tool,
        "deliberate": p.deliberate,
    }


def _file_dict(f: FileResult) -> dict[str, Any]:
    env = f.report.envelope
    pl = f.plunges
    return {
        "name": f.name,
        "sha256": f.sha256,
        "lines": f.lines,
        "ok": not f.errors,
        "dialect": f.dialect,
        "units": f.units,
        "z_zero": f.z_zero,
        "stock_mm": {"min": _vec(f.stock[0]), "max": _vec(f.stock[1]), "source": f.stock_source},
        "envelope_mm": {"min": _vec(env[0]), "max": _vec(env[1])} if env else None,
        "runtime_s": round(f.runtime_s, 1),
        "tool_changes": f.tool_changes,
        "spindle": f.spindle,
        "tools": [
            {
                "number": t.number,
                "shape": t.shape.shape,
                "diameter_mm": t.shape.diameter,
                "source": t.source,
            }
            for t in (pl.tools.values() if pl else [])
        ],
        "plunges": {
            "straight_down": pl.checked if pl else 0,
            "into_material": [_plunge_dict(p) for p in pl.plunges] if pl else [],
        },
        "issues": [
            {"severity": i.severity, "code": i.code, "line": i.line, "message": i.message}
            for i in f.issues
        ],
    }


# --- detection ---------------------------------------------------------------------------


def detect_units(lines: Sequence[Line]) -> str:
    seen = {c for ln in lines for c in ("G20", "G21") if ln.has_code(c)}
    if seen == {"G20"}:
        return "in"
    if seen == {"G21"}:
        return "mm"
    return "mixed" if seen else "unset"


def detect_dialect(lines: Sequence[Line]) -> str:
    comments = [c for ln in lines[:200] for c in ln.comments]
    if stock_from_header(list(lines)) is not None or any(
        c.strip().upper().startswith("TOOL/MILL") for c in comments
    ):
        return "carbide_post"  # fabkit's post and Carbide Create's mm "Carbide" style
    if any(c.strip().lower().startswith(("fusion", "post", "t1 d=")) for c in comments) or any(
        "D=" in c and c.strip().upper().startswith("T") for c in comments
    ):
        return "fusion"
    if next(pause_tool_changes(lines), None) is not None:
        return "carbide_create"
    return "generic"


def _z_range(events) -> tuple[float, float, float]:
    """Lowest feed Z, highest Z of a horizontal feed move, highest Z overall (mm)."""
    zmin, zcut, zmax = math.inf, -math.inf, -math.inf
    for ev in events:
        if isinstance(ev, Motion) and not ev.machine and math.isfinite(ev.end[2]):
            zmax = max(zmax, ev.end[2])
            if ev.cutting:
                zmin = min(zmin, ev.end[2])
                if abs(ev.start[2] - ev.end[2]) < 1e-6 and ev.start[:2] != ev.end[:2]:
                    zcut = max(zcut, ev.end[2])
    return zmin, zcut, zmax


def _resolve_stock(lines, events, opts: GateOptions, scale, issues, inferred_top: float):
    """Stock box (mm), its source and the Z zero. `inferred_top`: the highest horizontal cut
    over all files of the setup, the top of a Z-zero-at-bottom stock nobody gave."""
    if opts.stock is not None:
        (_, _, z0), (_, _, z1) = opts.stock
        return opts.stock, "option", "bottom" if abs(z0) < 1e-6 and z1 > 0 else "top"
    header = stock_from_header(list(lines))
    if header is not None:
        z_zero = "bottom" if abs(header[0][2]) < 1e-6 and header[1][2] > 0 else "top"
        return header, "header", z_zero
    zmin, _, _ = _z_range(events)
    z_zero = opts.z_zero
    if z_zero == "auto":
        z_zero = "top" if math.isfinite(zmin) and zmin < -1e-3 else "bottom"
    lo_xy, hi_xy = (-_UNBOUNDED, -_UNBOUNDED), (_UNBOUNDED, _UNBOUNDED)
    if z_zero == "top":
        bottom = min(zmin, 0.0) if math.isfinite(zmin) else -1.0
        return ((*lo_xy, bottom), (*hi_xy, 0.0)), "inferred", "top"
    if opts.stock_top is not None:
        return ((*lo_xy, 0.0), (*hi_xy, opts.stock_top)), "option", "bottom"
    top = inferred_top if math.isfinite(inferred_top) and inferred_top > 0 else 1.0
    issues.append(
        Issue(
            "stock_inferred",
            None,
            f"Z zero at the stock bottom and no stock given: top taken as the highest cut, "
            f"Z{top / scale:.4f}{' in' if scale != 1 else ' mm'}; pass --stock-top for the "
            "real thickness",
            "warning",
        )
    )
    return ((*lo_xy, 0.0), (*hi_xy, top)), "inferred", "bottom"


def dial_for(rpm: float, machine: MachineConfig | None) -> dict[str, Any]:
    """The router dial setting for an S word, as the post's dial comment computes it."""
    entry: dict[str, Any] = {"rpm": rpm}
    sp = machine.spindle if machine else None
    if not sp or not sp.dial_rpm or rpm <= 0:
        return entry
    dial = rpm_to_dial(rpm, list(sp.dial_rpm))
    entry["dial"] = dial
    entry["dial_rpm"] = round(dial_to_rpm(dial, list(sp.dial_rpm)))
    entry["note"] = f"S{rpm:g}: set the router dial to {dial:g} (≈{entry['dial_rpm']:g} rpm)"
    return entry


def _spindle(lines, machine, issues: list[Issue]) -> list[dict[str, Any]]:
    out: dict[float, dict[str, Any]] = {}
    sp = machine.spindle if machine else None
    for ln in lines:
        s = ln.get("S")
        if s is None or s.value in out:
            continue
        entry = dial_for(s.value, machine)
        entry["line"] = ln.number
        out[s.value] = entry
        if sp and sp.max_rpm and s.value > 0 and not sp.min_rpm <= s.value <= sp.max_rpm:
            issues.append(
                Issue(
                    "spindle_range",
                    ln.number,
                    f"S{s.value:g} outside the router's {sp.min_rpm:g}-{sp.max_rpm:g} rpm",
                    "warning",
                )
            )
    return list(out.values())


def _paths(events) -> list[tuple[str, list[Vec3]]]:
    """Polylines per motion kind, for the preview."""
    out: list[tuple[str, list[Vec3]]] = []
    for ev in events:
        if not isinstance(ev, Motion) or ev.machine:
            continue
        if not all(map(math.isfinite, (*ev.start, *ev.end))):
            continue
        kind = "rapid" if ev.mode == "rapid" else "feed"
        pts = arc_points(ev, 0.05) if ev.is_arc else [ev.end]
        if out and out[-1][0] == kind and out[-1][1][-1] == ev.start:
            out[-1][1].extend(pts)
        else:
            out.append((kind, [ev.start, *pts]))
    return out


# --- the gate ----------------------------------------------------------------------------


def gate(
    files: Sequence[tuple[str, str]],
    post: PostConfig,
    machine: MachineConfig | None = None,
    library: Mapping[int, ToolShape] | None = None,
    options: GateOptions | None = None,
    machine_name: str = "",
) -> GateReport:
    """Check `files` ((name, text) pairs, one setup in run order)."""
    opts = options or GateOptions()
    results: list[FileResult] = []
    parsed = []
    tops: list[float] = []
    pre = []
    for name, text in files:
        issues: list[Issue] = []
        lines = _parse(text, Report(issues))
        try:
            events = list(interpret(lines))
        except GcodeSyntaxError:
            events = []  # verify reports it
        pre.append((name, text, issues, lines, events))
    inferred_top = max((_z_range(ev)[1] for *_, ev in pre), default=-math.inf)
    for name, text, issues, lines, events in pre:
        had_syntax = bool(issues)
        scale = program_scale(lines)
        units = detect_units(lines)
        if units == "unset":
            issues.append(Issue("units", None, "no G20/G21: the controller default applies"))
        elif units == "mixed":
            issues.append(Issue("units", None, "both G20 and G21 in one file", "warning"))
        stock, source, z_zero = _resolve_stock(lines, events, opts, scale, issues, inferred_top)
        rep = verify(
            text,
            post,
            machine,
            stock=stock,
            safe_z=None,
            below_stock_mm=opts.below_stock_mm,
        )
        # verify re-reports syntax errors already collected above.
        issues += [i for i in rep.issues if i.code != "syntax" or not had_syntax]
        changes = [
            {"line": ev.line, "tool": ev.tool, "kind": "M6"}
            for ev in events
            if isinstance(ev, ToolChange)
        ]
        pauses = [{"line": n, "tool": t, "kind": "M0 pause"} for n, t in pause_tool_changes(lines)]
        runtime = rep.runtime_s + (machine.tool_change_s if machine else 0.0) * len(pauses)
        res = FileResult(
            name=name,
            sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
            lines=len(lines),
            dialect=detect_dialect(lines),
            units=units,
            z_zero=z_zero,
            stock=stock,
            stock_source=source,
            report=rep,
            tool_changes=sorted(changes + pauses, key=lambda c: c["line"]),
            spindle=_spindle(lines, machine, issues),
            issues=issues,
            runtime_s=runtime,
            scale=scale,
            paths=_paths(events),
        )
        _check_work_area(res, machine)
        results.append(res)
        parsed.append((name, lines))
        tops.append(stock[1][2])
    if parsed and len(set(round(t, 4) for t in tops)) > 1:
        results[0].issues.append(
            Issue("stock_mismatch", None, f"files disagree on the stock top: {tops}", "warning")
        )
    if parsed:
        _plunge_pass(results, parsed, tops[0], library, opts)
    return GateReport(machine_name or (machine.name if machine else ""), post.name, results, opts)


def _check_work_area(res: FileResult, machine: MachineConfig | None) -> None:
    area = machine.workholding.work_area_mm if machine else None
    env = res.report.envelope
    if not area or not env:
        return
    for k, axis in enumerate("XY"):
        span = env[1][k] - env[0][k]
        if span > area[k] + 1e-6:
            res.issues.append(
                Issue(
                    "work_area",
                    None,
                    f"{axis} span {span:.1f} mm > the {area[k]:g} mm work area",
                    "warning",
                )
            )


def _plunge_pass(results, parsed, top, library, opts: GateOptions) -> None:
    if any(i.code == "syntax" for r in results for i in r.issues):
        results[0].issues.append(
            Issue("plunge_skipped", None, "syntax errors: plunge check not run", "warning")
        )
        return
    checks = check_plunges(
        parsed,
        top,
        library=library,
        overrides=opts.tools,
        plunge_feed_ratio=opts.plunge_feed_ratio,
        strict=opts.strict_plunge,
    )
    for res, fp in zip(results, checks, strict=True):
        res.plunges = fp
        for p in fp.errors:
            how = "G0" if p.mode == "rapid" else f"G1 at F{p.feed:g} mm/min"
            msg = (
                f"straight-down {how} to Z{p.z_to:.3f} at X{p.x:.3f} Y{p.y:.3f} ends "
                f"{p.depth:.3f} mm inside material (top there Z{p.surface:.3f})"
            )
            if res.scale != 1.0:
                k = res.scale
                msg += f"; in program units X{p.x / k:.4f} Y{p.y / k:.4f} Z{p.z_to / k:.4f}"
            res.issues.append(Issue("plunge_into_stock", p.line, msg))
        for t in fp.tools.values():
            if t.source == "default":
                res.issues.append(
                    Issue(
                        "tool_unknown",
                        None,
                        f"tool {t.number} diameter unknown: plunge check assumes "
                        f"{t.shape.diameter:g} mm (pass --tool {t.number}=<dia>)",
                        "warning",
                    )
                )


# --- outputs -----------------------------------------------------------------------------


def _hms(seconds: float) -> str:
    m, s = divmod(round(seconds), 60)
    return f"{m // 60}:{m % 60:02d}:{s:02d}"


def _fmt_box(box: tuple[Vec3, Vec3] | None) -> str:
    if not box:
        return "-"
    lo, hi = box
    parts = []
    for a, b in zip(lo, hi, strict=True):
        parts.append("∞" if abs(a) >= _UNBOUNDED or abs(b) >= _UNBOUNDED else f"{b - a:.1f}")
    return " × ".join(parts) + f" (Z {lo[2]:.2f}..{hi[2]:.2f})"


def _markdown(rep: GateReport) -> str:
    out = [
        f"# G-code gate: {'PASS' if rep.ok else 'FAIL'}",
        "",
        f"Machine: {rep.machine}; post: {rep.post}; est. runtime {_hms(rep.runtime_s)}.",
        "",
        "| File | Source | Units | Z zero | Stock mm (source) | Envelope mm | Tool changes "
        "| Est. time | Errors | Warnings |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for f in rep.files:
        tc = ", ".join(f"T{c['tool']}" for c in f.tool_changes) or "-"
        out.append(
            f"| {f.name} | {f.dialect} | {f.units} | {f.z_zero} | "
            f"{_fmt_box(f.stock)} ({f.stock_source}) | {_fmt_box(f.report.envelope)} | {tc} | "
            f"{_hms(f.runtime_s)} | {len(f.errors)} | {len(f.warnings)} |"
        )
    notes = []
    for f in rep.files:
        for s in f.spindle:
            if "note" in s:
                notes.append(f"{f.name}: {s['note']}")
        if f.plunges:
            d = f.plunges.deliberate
            line = f"{f.name}: {f.plunges.checked} straight-down moves, "
            line += f"{len(f.plunges.errors)} into material at rapid/cutting feed"
            if d:
                line += f", {len(d)} at plunge feed (max {max(p.depth for p in d):.2f} mm deep)"
            notes.append(line)
    if notes:
        out += ["", "## Notes", "", *(f"- {n}" for n in notes)]
    issues = [(f.name, i) for f in rep.files for i in f.issues]
    out += ["", "## Issues", ""]
    if not issues:
        out.append("None.")
    for name, i in issues:
        where = f"{name}:{i.line}" if i.line else name
        out.append(f"- **{i.severity}** `{i.code}` {where}: {i.message}")
    return "\n".join(out) + "\n"


def _preview(rep: GateReport, path: Path) -> Path:
    """Top (XY) and side (XZ) views of every file, plunges into material marked."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection

    colors = ["#2f6db5", "#3a8f5c", "#8a5cb5", "#b5872f", "#2f9fb5", "#6b6b6b"]
    fig, (ax_xy, ax_xz) = plt.subplots(
        1, 2, figsize=(12, 5.5), constrained_layout=True, gridspec_kw={"width_ratios": [3, 2]}
    )
    for k, f in enumerate(rep.files):
        c = colors[k % len(colors)]
        for kind, pts in f.paths:
            xy = [(p[0], p[1]) for p in pts]
            xz = [(p[0], p[2]) for p in pts]
            style = {"colors": "#c9c7c1", "linewidths": 0.4, "linestyles": "dashed"}
            if kind == "feed":
                style = {"colors": c, "linewidths": 0.6}
            ax_xy.add_collection(LineCollection([xy], **style))
            ax_xz.add_collection(LineCollection([xz], **style))
        ax_xy.plot([], [], color=c, label=f.name)
        if f.plunges:
            bad = f.plunges.errors
            if bad:
                ax_xy.plot([p.x for p in bad], [p.y for p in bad], "x", color="#c8402f", ms=9)
                ax_xz.plot([p.x for p in bad], [p.z_to for p in bad], "x", color="#c8402f", ms=9)
    if any(f.plunges and f.plunges.errors for f in rep.files):
        ax_xy.plot([], [], "x", color="#c8402f", label="plunge into stock")
    top = rep.files[0].stock[1][2] if rep.files else 0.0
    ax_xz.axhline(top, color="#8a8a8a", linewidth=0.8, linestyle=":")
    for ax, title, ylab in ((ax_xy, "Top (XY)", "Y (mm)"), (ax_xz, "Side (XZ)", "Z (mm)")):
        ax.autoscale()
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("X (mm)")
        ax.set_ylabel(ylab)
        ax.tick_params(labelsize=8)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    ax_xy.set_aspect("equal", adjustable="datalim")
    ax_xy.legend(fontsize=8, loc="best", frameon=False)
    fig.suptitle(f"G-code gate: {'PASS' if rep.ok else 'FAIL'} ({rep.machine})", fontsize=11)
    fig.savefig(path, dpi=110)
    plt.close(fig)
    return path
