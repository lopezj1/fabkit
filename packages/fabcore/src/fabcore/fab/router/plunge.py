"""Plunge-into-stock check: follow the material through files in run order (#140).

Merged from `kb/processes/aluminum/analysis/nc_plunge_check.py`. The stock starts as a flat
top at `top` over an unbounded plate. Every move below the top lowers a heightmap under the
tool (a flat disc of the tool radius), in order, across all files of one setup. A straight-
down move (no XY change) whose end lies below the material still under the tool is a plunge
into stock. That catches the non-cutting descents a Fusion Personal post writes as `G1` at
the high feed, which a "no G0 below the stock top" rule cannot see.

A plunge is *deliberate* when it is a feed move at no more than `plunge_feed_ratio` of the
fastest feed of the same tool's other (not straight-down) moves in that file: Carbide Create
and fabkit plunge at a plunge feed, V-bit spotting runs at 5 ipm while Fusion Personal writes
its rapids at the high feed. A tool with no other feed move is drilling, so its feed plunges
are deliberate. Anything else, a `G0` or a `G1` at the cutting or high feed, is an error.
`strict=True` makes every plunge into material an error (the original script).
"""

import math
import re
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field

import numpy as np

from fabcore.fab.gcode import Comment, Line, Motion, ToolChange, arc_points, interpret
from fabcore.fab.router.sim import Heightmap, ToolShape, tool_from_comment

_FUSION_TOOL = re.compile(r"^\s*T(\d+)\s+D\s*=\s*([\d.]+)", re.I)
_PAUSE_TOOL = re.compile(r"^\s*T(\d+)\s*$")
_EPS = 1e-6
DEFAULT_TOOL = ToolShape("flat", 1.0)


@dataclass(frozen=True)
class ToolInfo:
    number: int | None
    shape: ToolShape
    source: str  # "comment" | "header" | "library" | "option" | "default"


@dataclass(frozen=True)
class Plunge:
    file: str
    line: int
    mode: str  # "rapid" | "feed"
    feed: float | None  # mm/min
    x: float
    y: float
    z_from: float
    z_to: float
    surface: float  # highest material under the tool before the move
    tool: int | None
    deliberate: bool

    @property
    def depth(self) -> float:
        return self.surface - self.z_to


@dataclass
class FilePlunges:
    name: str
    checked: int = 0  # straight-down moves
    plunges: list[Plunge] = field(default_factory=list)  # those that end in material
    tools: dict[int | None, ToolInfo] = field(default_factory=dict)

    @property
    def errors(self) -> list[Plunge]:
        return [p for p in self.plunges if not p.deliberate]

    @property
    def deliberate(self) -> list[Plunge]:
        return [p for p in self.plunges if p.deliberate]


def program_scale(lines: Sequence[Line]) -> float:
    """mm per program unit at the first G20/G21 (1.0 when neither appears)."""
    for ln in lines:
        if ln.has_code("G20"):
            return 25.4
        if ln.has_code("G21"):
            return 1.0
    return 1.0


def pause_tool_changes(lines: Sequence[Line]) -> Iterator[tuple[int, int]]:
    """`M0 ;T503`: Carbide Create's tool change, a pause with the tool number in a comment."""
    for ln in lines:
        if ln.has_code("M0") or ln.has_code("M1"):
            for c in ln.comments:
                if m := _PAUSE_TOOL.match(c):
                    yield ln.number, int(m[1])


def header_tools(lines: Sequence[Line], scale: float) -> dict[int, ToolShape]:
    """Fusion-style tool table comments, `(T1 D=0.125 CR=0. …)`, in program units."""
    out: dict[int, ToolShape] = {}
    for ln in lines:
        for c in ln.comments:
            if m := _FUSION_TOOL.match(c):
                shape = "ball" if re.search(r"\bball\b", c, re.I) else "flat"
                out.setdefault(int(m[1]), ToolShape(shape, float(m[2]) * scale))
    return out


class _Tools:
    """Current tool shape, from (in order) a `TOOL/MILL` comment since the last change, the
    `--tool` options, the file's tool table, the machine's tool library, the only tool in the
    table, a 1 mm default."""

    def __init__(self, lines, scale, library, overrides):
        self.header = header_tools(lines, scale)
        self.library = dict(library)
        self.overrides = dict(overrides)
        self.pauses = dict(pause_tool_changes(lines))
        self.number: int | None = None
        self.comment: ToolShape | None = None
        self.used: dict[int | None, ToolInfo] = {}

    def on_comment(self, text: str) -> None:
        if shape := tool_from_comment(text):
            self.comment = shape

    def change(self, number: int | None) -> None:
        self.number = number

    def current(self) -> ToolInfo:
        n = self.number
        if self.comment is not None:
            info = ToolInfo(n, self.comment, "comment")
        elif n is not None and n in self.overrides:
            info = ToolInfo(n, self.overrides[n], "option")
        elif n is not None and n in self.header:
            info = ToolInfo(n, self.header[n], "header")
        elif n is not None and n in self.library:
            info = ToolInfo(n, self.library[n], "library")
        elif n is None and len(self.header) == 1:
            (k, shape), *_ = self.header.items()
            info = ToolInfo(k, shape, "header")
        else:
            info = ToolInfo(n, DEFAULT_TOOL, "default")
        self.used.setdefault(n, info)
        return info


def _bounds(programs, radius: float) -> tuple[tuple[float, float], tuple[float, float]]:
    lo, hi = [math.inf, math.inf], [-math.inf, -math.inf]
    for _, events in programs:
        for ev in events:
            if isinstance(ev, Motion) and not ev.machine:
                for p in (ev.start, ev.end):
                    for k in range(2):
                        if math.isfinite(p[k]):
                            lo[k], hi[k] = min(lo[k], p[k]), max(hi[k], p[k])
    if not math.isfinite(lo[0]):
        return (0.0, 0.0), (1.0, 1.0)
    pad = radius + 1.0
    return (lo[0] - pad, lo[1] - pad), (hi[0] + pad, hi[1] + pad)


def _surface(hm: Heightmap, x: float, y: float, r: float) -> float:
    """Highest material under a tool of radius `r` at (x, y), one cell inside its edge."""
    rr = max(r - hm.res, hm.res / 2)
    i0 = max(0, math.floor((x - rr - hm.x0) / hm.res))
    i1 = min(hm.z.shape[1], math.ceil((x + rr - hm.x0) / hm.res) + 1)
    j0 = max(0, math.floor((y - rr - hm.y0) / hm.res))
    j1 = min(hm.z.shape[0], math.ceil((y + rr - hm.y0) / hm.res) + 1)
    dx = hm.x0 + (np.arange(i0, i1) + 0.5) * hm.res - x
    dy = hm.y0 + (np.arange(j0, j1) + 0.5) * hm.res - y
    inside = dy[:, None] ** 2 + dx[None, :] ** 2 <= rr * rr
    if not inside.any():
        i = min(max(0, int((x - hm.x0) / hm.res)), hm.z.shape[1] - 1)
        j = min(max(0, int((y - hm.y0) / hm.res)), hm.z.shape[0] - 1)
        return float(hm.z[j, i])
    return float(hm.z[j0:j1, i0:i1][inside].max())


def _sweep(hm: Heightmap, p0, p1, r: float) -> None:
    """Lower the heightmap under a flat tool of radius `r` moving straight from p0 to p1.

    Exact for a linear move: a cell is cut where the tool axis passes within `r` of it, to the
    lowest tip Z on that stretch (an end of the stretch, since Z is linear along the move).
    """
    x_lo, x_hi = min(p0[0], p1[0]) - r, max(p0[0], p1[0]) + r
    y_lo, y_hi = min(p0[1], p1[1]) - r, max(p0[1], p1[1]) + r
    i0 = max(0, math.floor((x_lo - hm.x0) / hm.res))
    i1 = min(hm.z.shape[1], math.ceil((x_hi - hm.x0) / hm.res) + 1)
    j0 = max(0, math.floor((y_lo - hm.y0) / hm.res))
    j1 = min(hm.z.shape[0], math.ceil((y_hi - hm.y0) / hm.res) + 1)
    if i0 >= i1 or j0 >= j1:
        return
    fx = p0[0] - (hm.x0 + (np.arange(i0, i1) + 0.5) * hm.res)  # p0 − cell center
    fy = p0[1] - (hm.y0 + (np.arange(j0, j1) + 0.5) * hm.res)
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    cc = fy[:, None] ** 2 + fx[None, :] ** 2 - r * r
    a = dx * dx + dy * dy
    if a < 1e-12:
        cut = np.where(cc <= 0, min(p0[2], p1[2]), np.inf)
    else:
        b = fy[:, None] * dy + fx[None, :] * dx
        disc = b * b - a * cc
        ok = disc >= 0
        root = np.sqrt(np.where(ok, disc, 0.0))
        ta = np.clip((-b - root) / a, 0.0, 1.0)
        tb = np.clip((-b + root) / a, 0.0, 1.0)
        ok &= (-b + root) / a >= 0
        ok &= (-b - root) / a <= 1
        t = tb if dz < 0 else ta
        cut = np.where(ok, p0[2] + dz * t, np.inf)
    view = hm.z[j0:j1, i0:i1]
    np.minimum(view, cut, out=view)


def check_plunges(
    programs: Sequence[tuple[str, Sequence[Line]]],
    top: float,
    library: Mapping[int, ToolShape] | None = None,
    overrides: Mapping[int, ToolShape] | None = None,
    plunge_feed_ratio: float = 0.75,
    strict: bool = False,
    tol: float = 0.05,
    max_cells: int = 6_000_000,
) -> list[FilePlunges]:
    """Check files of one setup, in run order, against a stock top at Z `top` (mm)."""
    library, overrides = library or {}, overrides or {}
    parsed = [(name, lines, list(interpret(lines))) for name, lines in programs]
    radii = [t.radius for t in (*library.values(), *overrides.values(), DEFAULT_TOOL)]
    lo, hi = _bounds([(n, ev) for n, _, ev in parsed], max(radii))
    area = (hi[0] - lo[0]) * (hi[1] - lo[1])
    res = max(0.05, math.sqrt(area / max_cells))
    hm = Heightmap.block(lo, hi, top, res)
    results = []
    for name, lines, events in parsed:
        tools = _Tools(lines, program_scale(lines), library, overrides)
        fp = FilePlunges(name)
        found: list[tuple[Motion, ToolInfo, float]] = []
        max_feed: dict[int | None, float] = {}
        for ev in events:
            if isinstance(ev, Comment):
                tools.on_comment(ev.text)
                if ev.line in tools.pauses:
                    tools.change(tools.pauses[ev.line])
                    tools.comment = None
                continue
            if isinstance(ev, ToolChange):
                tools.change(ev.tool)
                continue
            if not isinstance(ev, Motion) or ev.machine:
                continue
            if not all(map(math.isfinite, (*ev.start, *ev.end))):
                continue
            info = tools.current()
            straight = (
                not ev.is_arc
                and abs(ev.end[0] - ev.start[0]) < _EPS
                and abs(ev.end[1] - ev.start[1]) < _EPS
                and ev.end[2] < ev.start[2] - _EPS
            )
            if ev.cutting and ev.feed and not straight:
                max_feed[info.number] = max(max_feed.get(info.number, 0.0), ev.feed)
            if straight:
                fp.checked += 1
                s = _surface(hm, ev.end[0], ev.end[1], info.shape.radius)
                if ev.end[2] < s - tol:
                    found.append((ev, info, s))
            if min(ev.start[2], ev.end[2]) < top:
                pts = [ev.start, *(arc_points(ev, hm.res / 4) if ev.is_arc else [ev.end])]
                for p0, p1 in zip(pts, pts[1:], strict=False):
                    if min(p0[2], p1[2]) < top:
                        _sweep(hm, p0, p1, info.shape.radius)
        for ev, info, s in found:
            # A tool whose only feed moves are straight down is drilling.
            fast = max_feed.get(info.number)
            deliberate = (
                not strict
                and ev.mode == "feed"
                and ev.feed is not None
                and (fast is None or ev.feed <= plunge_feed_ratio * fast + _EPS)
            )
            fp.plunges.append(
                Plunge(
                    name,
                    ev.line,
                    "rapid" if ev.mode == "rapid" else "feed",
                    ev.feed,
                    ev.end[0],
                    ev.end[1],
                    ev.start[2],
                    ev.end[2],
                    s,
                    info.number,
                    deliberate,
                )
            )
        fp.tools = tools.used
        results.append(fp)
    return results
