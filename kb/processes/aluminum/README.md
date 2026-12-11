# Aluminum (6061) on the Shapeoko 3 XXL

Plan, recipe and dial-in coupon for cutting 6061 plate parts on the belt-driven Shapeoko with the HDZ and a DeWalt DWP611, imported from the `shapeoko_params` working folder on the dev host (2026-12-11, recipe v1.7, parts plan v2.6). Every number in these pages has one value in `spec/`; where the pages and `spec/` disagree, `spec/` wins and the conflict is listed in [`../../README.md`](../../README.md).

**Status:** the coupon G-code is generated and checked, but **nothing has been sent to the machine yet**. `../../logs/dialin_log.csv` is empty.

![The mini dial-in coupon in Fusion](images/mini_coupon_v1_iso.png)

## Pages

| Page | What it is | Backs these `spec/` keys |
|---|---|---|
| [`recipe.md`](recipe.md) | Feeds and speeds for the 278Z and 274Z with every source and calculation; §9.0 is the coupon procedure | `machines/shapeoko3_xxl/aluminum.toml` (all), `tools.toml` `278Z`/`274Z`, `shop.toml` `[spindle]`, `[limits]`, `[stickout.*]`, `[tools.V90]`, `[excluded.*]` |
| [`coupon_runbook.md`](coupon_runbook.md) | Coupon NC run order, setup, stickouts, the checks run on each post, and why each faulty file was retired (`do_not_run/`) | `aluminum.toml` `[cam]` (`onion_skin_in`), `shop.toml` `[stickout.*]` |
| [`parts_plan.md`](parts_plan.md) | Per-part plans (linear-rail plates, fixture-plate bed), jigs, tapping, time estimates, build sequence, shopping list | `aluminum.toml` `[tapping.*]`, `[acceptance]`, `[estimates]`; `materials.toml` `6061` |
| [`../feeds_and_speeds.md`](../feeds_and_speeds.md) | The formulas (chip thinning, MRR, power, force, helical edge feed) | `aluminum.toml` `[chip]` |
| [`../../sources/video_coverage.md`](../../sources/video_coverage.md) | Every video tip, and which coupon feature tests it | — |
| [`../../logs/dialin_log.csv`](../../logs/dialin_log.csv) | Fill in while running the coupon | its results replace `aluminum.toml` `cons`/`target` lines and `machine.toml` `spindle.dial_rpm[0]` (tach) |
| [`fusion/`](fusion/README.md) | Fusion API scripts (coupon CAD + CAM) and the `Shapeoko_Al` tool library | the library mirrors `tools.toml`/`shop.toml` (numbers differ: C5) |
| [`analysis/`](analysis/README.md) | G-code checks (plunge into stock, chain side, per-op extents), STEP feature extractor, recipe calculator | — |

## Reading these pages

- They were written in the working folder. Paths like `nc/…`, `cad/…`, `analysis/…`, `sources/…`, `archive/…` and `step/…` are relative to `shapeoko_params/`; here they map to:

  | Working folder | In this repo |
  |---|---|
  | `aluminum_recipe.md`, `parts_plan.md`, `nc/README.md` | `recipe.md`, `parts_plan.md`, `coupon_runbook.md` |
  | `dialin_log.csv` | `kb/logs/dialin_log.csv` |
  | `cad/scripts/`, `cad/Shapeoko_Al_tools_v1.json` | `fusion/` |
  | `analysis/*.py`, `recipe.json`, `recipe_tables.md` | `analysis/` (the four G-code/STEP checks and the recipe calculator only) |
  | `analysis/*report*` | `analysis/reports/` |
  | `sources/` | `kb/sources/README.md` (links and summaries only) |
  | `nc/`, `step/`, `cad/*.f3d`, `archive/` | not in git (below) |

- Citation keys ([C3D-V], [NYC], [GB-M], [J] …) are defined in [`../../sources/README.md`](../../sources/README.md).
- Corrections made while reconciling (they apply wherever the pages say otherwise):
  - **Collets (C4):** the pages say the DWP611 takes 1/4in shanks only and that every tool has a 1/4in shank. The 274Z has a 0.125in shank, so it runs in a **1/8in collet**; `shop.toml` lists both. The #7 stub drill (0.201in shank) and 3/8in tools still don't fit.
  - **Tool numbers (C5):** `spec/` numbers the tools 274 (274Z), 278 (278Z) and 301 (V90). The Fusion library and the posted files say T1/T2/T3.
  - **Dial 1 (C1):** the pages assume 16 000 rpm; the machine's chart says 16 500. Feeds stay as listed (computed at 16 000); tach the router before the coupon.

## Kept out of git

All on the dev host under `~/shapeoko_params/` (a plain folder, not a repo):

| What | Where | Why not here |
|---|---|---|
| Posted coupon G-code: `MINI3_*` (run these), `V2_*`, superseded `OP1_*`/`OP2_*`, and every raw Fusion post | `nc/`, `nc/raw/<post>/` | Generated output (~30 MB). Regenerate from `fusion/`. |
| Faulty G-code kept as a record | `nc/do_not_run/` | **Never run these.** Each one failed an NC check: a cutout adaptive that pocketed the part, chain contours on the wrong side, ladder notches whose open edge the 2D adaptive treated as air (gouged the walls), a slow contour ramp, a #7 drill that doesn't fit the collet, and a bore that plunged through 0.197in of stock. Root causes: `coupon_runbook.md` and `archive/nc_README_v1.md`. Lesson: check every post with `analysis/nc_plunge_check.py`, `nc_op_extents.py` and `nc_offset_check.py`, and run Fusion Simulate with the holder. |
| Fusion design export | `cad/Al_DialIn_Coupon_v1_cad.f3d` | Binary design file |
| Fusion API parameter dumps | `cad/scripts/fusion_cam_params.json`, `fusion_tool_templates.json` | Generated from Autodesk's software |
| Carbide 3D STEP models (plates, fixture plate, rails) | `step/`, `analysis/step_json/` | Third-party CAD |
| Source copies (transcripts, web pages, PDF, its render) | `sources/`, `analysis/s3_std_wasteboard_p0.png` | Copyrighted |
| Earlier versions of every page and log | `archive/` | History; the pages here are the current versions |
| Other analysis scripts (`nc_tools.py` header stamper and time estimator, `nc_footprint.py`) | `analysis/` | They work on `nc/raw/`; `nc_tools.py`'s acceleration allowance is in `shop.toml` `[estimates]` |

## Open gaps

- Tach DWP611 dial 1 and log it (C1); confirm the collet set (C4). Both are owner input.
- Which DWP611 collet sizes exist (Elaire / DeWalt, [RC] #13): decides whether a 3/8in surfacing cutter is possible.
- Wall-finish lines run below the minimum chip (C9): watch M-05/M-09 for rubbing.
- Run the coupon, fill in `dialin_log.csv`, then update `aluminum.toml` (`cons` → measured, `target` → next step) and bump the Fusion library to `Shapeoko_Al_tools_v2.json` with the `spec/` tool numbers.
