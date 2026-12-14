"""The one G-code gate (#140): fabkit goldens, Carbide Create inches, Fusion G1 'rapids'."""

import json
from pathlib import Path

import numpy as np
import pytest
from typer.testing import CliRunner

from fabcore.fab.gcode import parse
from fabcore.fab.router.gate import GateOptions, dial_for, gate
from fabcore.fab.router.plunge import _sweep, check_plunges
from fabcore.fab.router.post_config import load_machine, load_post, load_tools
from fabcore.fab.router.sim import Heightmap, ToolShape
from luregen.cli import make_app
from luregen.commands.verify import parse_length, parse_stock, parse_tool
from router_jobs import GOLDEN

ROOT = Path(__file__).resolve().parents[2]
MACHINE = ROOT / "spec" / "machines" / "shapeoko3_xxl"
FIX = ROOT / "tests" / "fixtures" / "gcode_gate"
POST = load_post(MACHINE / "post.toml")
MACH = load_machine(MACHINE / "machine.toml")
LIB = {
    t.number: ToolShape(t.shape, t.diameter)
    for t in load_tools(MACHINE / "tools.toml").tools.values()
}

V2 = [FIX / "fusion_synth_v2_01_bore.nc", FIX / "fusion_synth_v2_02_cbore.nc"]
V3 = [FIX / "fusion_synth_v3_01_cbore.nc", FIX / "fusion_synth_v3_02_bore.nc"]
CC = [FIX / "carbide_create_edge_lit_engrave.nc", FIX / "carbide_create_edge_lit_cutout.nc"]
CC_ALL = FIX / "carbide_create_edge_lit_all.nc"


def run(paths, **opts):
    files = [(p.name, p.read_text(encoding="utf-8")) for p in paths]
    return gate(files, POST, MACH, LIB, GateOptions(**opts))


def codes(rep, severity="error"):
    return sorted(i.code for f in rep.files for i in f.issues if i.severity == severity)


def text_gate(body: str, **opts):
    return gate([("t.nc", body)], POST, MACH, LIB, GateOptions(**opts))


HEAD = "(stockMin:0.00mm, 0.00mm, -10.00mm)\n(stockMax:100.00mm, 100.00mm, 0.00mm)\nG90\nG21\n"
HEAD += "(TOOL/MILL,6.35, 0.00, 0.00, 0.00)\nM6T2\nM3S18000\n"


# --- goldens: the gate runs over tests/golden in CI ----------------------------------------

GOLDEN_SETS = [
    [p] for p in sorted(GOLDEN.glob("*.nc")) + sorted((GOLDEN / "cnc3d_single").glob("*.nc"))
] + [sorted((GOLDEN / "cnc3d_split").glob("*.nc"))]


@pytest.mark.parametrize("paths", GOLDEN_SETS, ids=lambda ps: ps[0].relative_to(GOLDEN).as_posix())
def test_goldens_pass_the_gate(paths):
    rep = run(paths)
    assert rep.ok, rep.to_markdown()
    assert codes(rep, "warning") == []
    for f in rep.files:
        assert (f.dialect, f.units, f.z_zero, f.stock_source) == (
            "carbide_post",
            "mm",
            "top",
            "header",
        )
        assert f.tool_changes and all(c["kind"] == "M6" for c in f.tool_changes)
        assert f.plunges is not None and not f.plunges.errors


def test_golden_tools_come_from_tool_mill_comments():
    rep = run([GOLDEN / "two_tool.nc"])
    tools = {t.number: (t.shape.diameter, t.source) for t in rep.files[0].plunges.tools.values()}
    assert tools == {2: (6.35, "comment"), 3: (3.17, "comment")}
    assert [s["dial"] for s in rep.files[0].spindle] == [2, 5]


# --- Fusion Personal: rapids written as G1 ---------------------------------------------------


def test_fusion_v2_flags_exactly_one_plunge():
    rep = run(V2)
    assert not rep.ok
    assert codes(rep) == ["plunge_into_stock"]
    (bad,) = [i for i in rep.files[0].issues if i.code == "plunge_into_stock"]
    assert bad.line == 11
    assert "Z-0.2120" in bad.message  # program units are reported too
    (p,) = rep.files[0].plunges.errors
    assert p.mode == "feed" and p.feed == pytest.approx(2540.0)
    assert p.depth == pytest.approx(0.212 * 25.4, abs=0.01)
    assert rep.files[1].plunges.plunges == []


def test_fusion_v3_passes_because_material_carries_over():
    rep = run(V3)
    assert rep.ok, rep.to_markdown()
    assert codes(rep, "warning") == []
    assert rep.files[1].plunges.checked == 1
    # The bore alone (no c'bore cut first) descends into solid stock.
    assert codes(run(V3[1:])) == ["plunge_into_stock"]


def test_fusion_dialect_units_and_header_tool():
    f = run(V3).files[0]
    assert (f.dialect, f.units, f.z_zero, f.stock_source) == ("fusion", "in", "top", "inferred")
    (tool,) = f.plunges.tools.values()
    assert (tool.shape.diameter, tool.source) == (pytest.approx(3.175), "header")


def test_strict_plunge_flags_deliberate_plunges():
    assert run(CC, stock_top=0.125 * 25.4).ok
    assert "plunge_into_stock" in codes(run(CC, stock_top=0.125 * 25.4, strict_plunge=True))


# --- Carbide Create: inches, Z zero at the stock bottom, M0 ;T<n> -----------------------------


def test_carbide_create_edge_lit_passes():
    rep = run(CC)
    assert rep.ok, rep.to_markdown()
    for f in rep.files:
        assert (f.dialect, f.units, f.z_zero) == ("carbide_create", "in", "bottom")
        assert f.stock[0][2] == 0.0
        assert f.stock[1][2] == pytest.approx(0.065 * 25.4)  # highest cut of the setup
        assert f.plunges.plunges and not f.plunges.errors  # plunges at the plunge feed
    assert codes(rep, "warning") == sorted(["stock_inferred"] * 2 + ["tool_unknown"] * 2)
    assert [c["tool"] for f in rep.files for c in f.tool_changes] == [503, 102]


def test_carbide_create_with_stock_top_and_tools():
    rep = run(
        CC,
        stock_top=0.125 * 25.4,
        tools={503: ToolShape("flat", 0.5), 102: ToolShape("flat", 3.175)},
    )
    assert rep.ok
    assert codes(rep, "warning") == []
    assert all(f.stock_source == "option" for f in rep.files)
    # The cutout's later passes plunge into the slot of the earlier ones, at the plunge feed.
    cut = rep.files[1].plunges
    assert cut.checked == 6 and len(cut.deliberate) == 6


def test_carbide_create_all_in_one_file():
    rep = run([CC_ALL], stock_top=0.125 * 25.4)
    assert rep.ok, rep.to_markdown()
    f = rep.files[0]
    assert [(c["tool"], c["kind"]) for c in f.tool_changes] == [
        (503, "M0 pause"),
        (102, "M0 pause"),
    ]
    assert f.runtime_s == pytest.approx(f.report.runtime_s + 2 * MACH.tool_change_s)
    assert [s["dial"] for s in f.spindle] == [2]


# --- the other checks -----------------------------------------------------------------------


def test_g0_into_stock_is_an_error_even_after_slow_feeds():
    body = HEAD + "G0X10Y10Z5\nG1Z-1F100\nX50F1000\nG0Z5\nX80\nG0Z-2\nG0Z5\nM5\nM30\n"
    rep = text_gate(body)
    assert codes(rep) == ["plunge_into_stock"]
    assert rep.files[0].plunges.errors[0].mode == "rapid"


def test_plunge_into_a_cleared_pocket_passes():
    body = HEAD + "G0X10Y10Z5\nG1Z-3F300\nX60F1200\nG0Z5\nX40\nG1Z-3F1200\nG0Z5\nM5\nM30\n"
    rep = text_gate(body)
    assert rep.ok, rep.to_markdown()


def test_units_forbidden_travel_safe_z_and_spindle():
    rep = text_gate(HEAD.replace("G21\n", "") + "G0X10Y10Z5\nG54\nM5\nM30\n")
    assert codes(rep) == ["forbidden", "units"]
    rep = text_gate(HEAD + "G0X0Y0Z5\nG0Y900\nZ-1\nX5\nM5\nM30\n", stock=((0, 0, -10), (5, 900, 0)))
    assert set(codes(rep)) >= {"travel", "rapid_low"}
    assert "work_area" in codes(rep, "warning")
    rep = text_gate(HEAD.replace("S18000", "S30000") + "G0X1Y1Z5\nM5\nM30\n")
    assert codes(rep, "warning") == ["spindle_range"]


def test_dial_note():
    assert dial_for(19800, MACH)["dial"] == 3
    assert dial_for(23000, MACH)["dial"] == 4.5
    assert dial_for(18000, MACH)["note"] == "S18000: set the router dial to 2 (≈18000 rpm)"


def test_sweep_matches_the_stamped_simulation():
    a = Heightmap.block((0, 0), (20, 20), 0.0, 0.1)
    b = Heightmap.block((0, 0), (20, 20), 0.0, 0.1)
    tool = ToolShape("flat", 3.0)
    moves = [((3, 4, -1), (15, 12, -2)), ((15, 12, -2), (15, 12, -4)), ((5, 15, 0), (5, 3, -3))]
    for p0, p1 in moves:
        _sweep(a, p0, p1, tool.radius)
        b.cut_segment(p0, p1, tool)
    # Stamping samples the move; the sweep is exact, so it may only cut a sliver deeper.
    diff = a.z - b.z
    assert diff.max() <= 1e-9
    assert np.mean(np.abs(diff) > 0.05) < 0.01


def test_check_plunges_direct_api():
    lines = parse(V2[0].read_text(encoding="utf-8"))
    (fp,) = check_plunges([("v2", lines)], top=0.0)
    assert len(fp.errors) == 1


# --- CLI ------------------------------------------------------------------------------------


def test_parsers():
    assert parse_length("0.125in") == pytest.approx(3.175)
    assert parse_length("3") == 3.0
    assert parse_stock("0,0,0:1,2,0.125in")[1] == pytest.approx((25.4, 50.8, 3.175))
    n, shape = parse_tool("T503=0.25in:ball")
    assert (n, shape.shape, shape.diameter) == (503, "ball", pytest.approx(6.35))


def test_cli_writes_reports_and_exits_on_errors(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    runner = CliRunner()
    out = tmp_path / "v2"
    res = runner.invoke(make_app(), ["verify", *map(str, V2), "--out", str(out)])
    assert res.exit_code == 1, res.output
    assert "FAIL" in res.output
    data = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert data["ok"] is False
    (bad,) = [p for p in data["files"][0]["plunges"]["into_material"] if not p["deliberate"]]
    assert bad["line"] == 11
    assert (out / "report.md").read_text(encoding="utf-8").startswith("# G-code gate: FAIL")
    assert (out / "preview.png").read_bytes()[:4] == b"\x89PNG"

    res = runner.invoke(
        make_app(),
        ["verify", *map(str, CC), "--stock-top", "0.125in", "--tool", "503=0.02in", "--json"],
    )
    assert res.exit_code == 0, res.output
    assert json.loads(res.output)["ok"] is True


# --- real Fusion coupon posts -----------------------------------------------------------------
# TODO(#140): the aluminum coupon v2/v3 posts (kb/processes/aluminum/coupon_runbook.md) are not
# in git or on the dev host yet. When found, sanitize them and add them as
# tests/fixtures/gcode_gate/fusion_coupon_v{2,3}_NN_*.nc (NN = run order); these tests then run
# instead of skipping. v2 must flag exactly one move (X4.0898 Y1.8414), v3 must pass.


@pytest.mark.parametrize("version", ["v2", "v3"])
def test_real_fusion_coupon(version):
    paths = sorted(FIX.glob(f"fusion_coupon_{version}_*.nc"))
    if not paths:
        pytest.skip(f"TODO(#140): real Fusion coupon {version} posts not provided yet")
    rep = run(paths)
    if version == "v3":
        assert rep.ok, rep.to_markdown()
        return
    bad = [p for f in rep.files for p in f.plunges.errors]
    assert len(bad) == 1, rep.to_markdown()
    assert (bad[0].x / 25.4, bad[0].y / 25.4) == pytest.approx((4.0898, 1.8414), abs=0.01)
