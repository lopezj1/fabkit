# Aluminum analysis scripts

Standalone scripts from the aluminum work. They are kept as they ran (not part of the `luregen` package, not linted). The plunge check is merged into the one G-code gate (#140): run `fab verify FILE … [--strict-plunge]` (files in run order), logic in `fabcore.fab.router.plunge`. `--strict-plunge` matches this script exactly (every straight-down move into material is an error); without it, plunges at a plunge feed are allowed.

| Script | What it does | Run |
|---|---|---|
| `nc_plunge_check.py` | Follows the material through files in run order and flags any straight-down move that ends inside material still there. Catches the non-cutting descents a Fusion Personal post writes as G1 at feed. | `python3 nc_plunge_check.py [--top=Z] FILE …` |
| `nc_offset_check.py` | Histogram of the tool centre's signed offset from a rectangle (part outline) for cutting moves below a Z: shows which side a chain cut on. | `python3 nc_offset_check.py FILE x0 y0 x1 y1 [zmax]` |
| `nc_op_extents.py` | Per-operation XY extent of the tool centre below a Z, split on Fusion op comments: catches an op that clears outside its pocket. | `python3 nc_op_extents.py FILE [zmax] [op_prefix]` |
| `step_features.py` | Bounding box, volume, planar levels and cylindrical features (holes, bores) from STEP parts, in inches. Needs OCP. | `python -I step_features.py OUT_DIR part.step …` |
| `recipe_calc.py` | Normalises every source's numbers and computes the recipe; writes `recipe.json` (read by the Fusion scripts) and `recipe_tables.md` in the current folder. | `python3 recipe_calc.py` |

`reports/` holds their outputs: `nc_report*.json` (per-file measurements of the posted coupons, the [NC] citations) and `step_features_report*.txt` (the [STEP] / [STEP2] measurements in the parts plan).

The G-code inputs are not in git; see "Kept out of git" in [`../README.md`](../README.md).
