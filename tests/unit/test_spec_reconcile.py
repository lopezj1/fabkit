"""spec/machines layout, the legacy path aliases, and the reconciled aluminum data (#138)."""

import math
import tomllib
from pathlib import Path

import pytest

from fabcore.config.machines import kind_of, machine_dir, machine_dirs
from luregen.api.formschema import MATERIAL_FIELDS
from luregen.fab.router.post_config import load_machine, load_tools, router_dir

REPO = Path(__file__).resolve().parents[2]
SPEC = REPO / "spec"
XXL = SPEC / "machines" / "shapeoko3_xxl"


def _toml(path: Path) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def test_machines_live_in_spec_machines():
    assert not (SPEC / "routers").exists() and not (SPEC / "printers").exists()
    assert list(machine_dirs(SPEC, "router")) == ["shapeoko3_xxl"]
    assert list(machine_dirs(SPEC, "printer")) == ["snapmaker_u1"]
    assert kind_of(XXL) == "router"
    assert kind_of(SPEC / "machines" / "snapmaker_u1") == "printer"
    assert router_dir(SPEC, "shapeoko3_xxl") == XXL


def test_legacy_paths_still_resolve(tmp_path):
    (tmp_path / "routers" / "old_router").mkdir(parents=True)
    (tmp_path / "printers" / "old_printer").mkdir(parents=True)
    new = tmp_path / "machines" / "new_router"
    new.mkdir(parents=True)
    (new / "post.toml").write_text("", encoding="utf-8", newline="\n")
    (new / "machine.toml").write_text("", encoding="utf-8", newline="\n")
    both = tmp_path / "machines" / "old_router"  # a name in both places: machines/ wins
    both.mkdir()
    (both / "post.toml").write_text("", encoding="utf-8", newline="\n")

    assert machine_dirs(tmp_path, "router") == {
        "new_router": new,
        "old_router": both,
    }
    assert machine_dirs(tmp_path, "printer") == {
        "old_printer": tmp_path / "printers" / "old_printer"
    }
    assert machine_dir(tmp_path, "printer", "old_printer") == tmp_path / "printers" / "old_printer"
    assert machine_dir(tmp_path, "router", "old_router") == both
    assert machine_dir(tmp_path, "router", "missing") == tmp_path / "machines" / "missing"


def test_lure_values_unchanged():
    """The reconciliation must not move numbers lure builds and golden G-code depend on."""
    spindle = load_machine(XXL / "machine.toml").spindle
    assert spindle.dial_rpm == [16500, 18000, 19800, 21500, 24200, 27000]
    assert spindle.min_rpm == 16500
    tools = load_tools(XXL / "tools.toml").tools
    assert {k: tools[k].number for k in ("flat_3.175", "flat_6.35", "ball_3.175")} == {
        "flat_3.175": 1,
        "flat_6.35": 2,
        "ball_3.175": 3,
    }


def test_tool_numbers_unique_across_tools_and_shop():
    numbers = {k: t.number for k, t in load_tools(XXL / "tools.toml").tools.items()}
    numbers |= {k: t["number"] for k, t in _toml(XXL / "shop.toml")["tools"].items()}
    assert len(set(numbers.values())) == len(numbers), numbers


def test_aluminum_tools_and_collets():
    tools = load_tools(XXL / "tools.toml").tools
    shop = _toml(XXL / "shop.toml")
    for key, dia in (("278Z", 6.35), ("274Z", 3.175)):
        t = tools[key]
        assert (t.diameter, t.flutes, t.shape) == (dia, 1, "flat")
        assert t.shank_diameter in shop["spindle"]["collets_mm"]
        assert key in shop["stickout"]
        assert t.flute_length > shop["stickout"][key]["mm"] / 2
    assert shop["tools"]["V90"]["shank_diameter"] in shop["spindle"]["collets_mm"]


def _thinning(woc: float, d: float) -> float:
    r = woc / d
    return 2 * math.sqrt(r * (1 - r)) if r < 0.5 else 1.0


def _levels():
    al = _toml(XXL / "aluminum.toml")
    tools = load_tools(XXL / "tools.toml").tools
    shop_tools = _toml(XXL / "shop.toml")["tools"]
    for tool, ops in al["ops"].items():
        t = tools.get(tool)
        d_in = (t.diameter if t else shop_tools[tool]["diameter"]) / 25.4
        flutes = t.flutes if t else shop_tools[tool]["flutes"]
        for op, levels in ops.items():
            for level, v in levels.items():
                if isinstance(v, dict) and "feed_ipm" in v:
                    yield al, tool, d_in, flutes, op, level, v


def test_aluminum_file_header():
    al = _toml(XXL / "aluminum.toml")
    assert al["units"] == "inch" and al["rpm"]["basis"] == 16000
    materials = _toml(SPEC / "materials.toml")["materials"]
    assert al["material"] in materials


@pytest.mark.parametrize("row", list(_levels()), ids=lambda r: f"{r[1]}-{r[4]}-{r[5]}")
def test_aluminum_chip_floor(row):
    """Every line makes a chip above the rubbing floor, or says it doesn't (conflict C9)."""
    al, tool, d_in, flutes, op, level, v = row
    if tool == "V90":
        return  # chipload doesn't apply to a V-bit
    fz = v["feed_ipm"] / (flutes * al["rpm"]["basis"])
    h_eff = fz * _thinning(v["woc_in"], d_in)
    h_eff *= al["ops"][tool][op].get("edge_factor_min", 1.0)  # helical bore: chip at the edge
    floor = al["chip"]["min_chip_in"]["0.25" if d_in >= 0.25 - 1e-9 else "0.125"]
    assert (h_eff < floor) == bool(v.get("below_min_chip")), (h_eff, floor)


def test_aluminum_recipe_lines():
    """Spot-check lines against the recipe's worked math (section 3, 9.0)."""
    al = _toml(XXL / "aluminum.toml")
    rpm = al["rpm"]["basis"]
    a = al["ops"]["278Z"]["adaptive"]["cons"]
    h = a["feed_ipm"] / rpm * _thinning(a["woc_in"], 0.25)
    assert h == pytest.approx(0.00122, abs=0.00001)
    e = al["ops"]["278Z"]["shallow_wide"]["candidate"]
    mrr = e["feed_ipm"] * e["doc_in"] * e["woc_in"]
    watts = mrr / al["chip"]["unit_power_in3_min_hp"] * 745.7
    force = watts * 84.5 / rpm / 0.125
    assert (mrr, round(watts), round(force, 1)) == (pytest.approx(0.331, abs=0.001), 74, 3.1)
    assert force < _toml(XXL / "shop.toml")["limits"]["cutting_force_lbf"]


def test_stock_materials_stay_out_of_lure_selects():
    materials = _toml(SPEC / "materials.toml")["materials"]
    lure_categories = {c for cats in MATERIAL_FIELDS.values() for c in cats}
    for name in ("6061", "cast_acrylic", "baltic_birch", "mdf"):
        assert materials[name]["density"] > 0
        assert materials[name]["category"] not in lure_categories
