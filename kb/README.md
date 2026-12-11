# Knowledge base

What we know about the shop's machines, materials and processes, in Markdown. `spec/` holds the numbers: **every machine, tool, feed or material number in these pages has exactly one value in `spec/`**, with a provenance comment there. When a page and `spec/` disagree, `spec/` wins; the reconciled conflicts are listed below.

## Index

| Page | What it is | Backs these `spec/` keys |
|---|---|---|
| [`machines/shapeoko3_xxl.md`](machines/shapeoko3_xxl.md) | The router: travel, dial chart, collets, tools, limits | `machines/shapeoko3_xxl/machine.toml`, `tools.toml`, `shop.toml` |
| [`machines/snapmaker_u1.md`](machines/snapmaker_u1.md) | The printer (pointer) | `machines/snapmaker_u1/` |
| [`materials/README.md`](materials/README.md) | Shop stock: 6061, cast acrylic, baltic birch, MDF | `materials.toml` |
| [`processes/feeds_and_speeds.md`](processes/feeds_and_speeds.md) | Formulas: calculator, chip thinning, minimum chip, MRR, power, force, helical edge feed | `feeds.toml`, `aluminum.toml` `[chip]` |
| [`processes/aluminum/README.md`](processes/aluminum/README.md) | 6061 on the Shapeoko: recipe, dial-in coupon, parts plan, Fusion scripts, NC checks | `machines/shapeoko3_xxl/aluminum.toml`, `tools.toml` `274Z`/`278Z`, `shop.toml` |
| ↳ [`recipe.md`](processes/aluminum/recipe.md), [`coupon_runbook.md`](processes/aluminum/coupon_runbook.md), [`parts_plan.md`](processes/aluminum/parts_plan.md), [`fusion/`](processes/aluminum/fusion/README.md), [`analysis/`](processes/aluminum/analysis/README.md) | | see the aluminum README |
| [`sources/README.md`](sources/README.md) | Citation keys, links and summaries; what stays off git | — |
| [`sources/video_coverage.md`](sources/video_coverage.md) | Every tip from the three aluminum videos and where it went | — |
| [`logs/dialin_log.csv`](logs/dialin_log.csv) | Aluminum dial-in coupon log (empty until the coupon runs) | its results update `aluminum.toml` and `machine.toml` `spindle.dial_rpm[0]` |

Machine folders moved to `spec/machines/<machine>/` in #138 (they were `spec/routers/` and `spec/printers/`); the loader still accepts the old paths (`fabcore.config.machines`).

## Reconciled conflicts (#138)

Every number in the aluminum pages was checked against `spec/`. Where two values existed, `spec/` now holds one. Values are as the sources state them (in, ipm, rpm); `spec/` keys are under `spec/machines/shapeoko3_xxl/` unless noted. No value that lure builds use changed (`tests/unit/test_spec_reconcile.py::test_lure_values_unchanged`; golden G-code unchanged).

| # | Item | Values found | Chosen (`spec/` key) | Why |
|---|---|---|---|---|
| C1 | DWP611 dial 1 rpm | `machine.toml`: 16 500 (Carbide 3D chart, `verified = true`). Recipe: 16 000 ("DeWalt's 16k–27k range", "tach ≈ 16 000"; never tached) | **16 500** in `machine.toml` `spindle.dial_rpm[0]`; aluminum feeds keep their **16 000** basis in `aluminum.toml` `rpm.basis` | The chart is a published measurement; the recipe's figure is an assumption. Lure feeds and golden G-code depend on the chart. At 16 500 the aluminum chips are 3 % thinner than listed; adaptives stay above the floor. Tach dial 1 and log it (owner). |
| C2 | Dial 2–6 rpm | Chart: 18 000 / 19 800 / 21 500 / 24 200 / 27 000. Recipe: 18 200 / 20 400 / 22 600 / 24 800 / 27 000 (linear interpolation, [J]) | **Chart**, `machine.toml` `spindle.dial_rpm` | Measured chart beats a labelled guess; aluminum only uses dial 1. |
| C3 | Router minimum rpm | `machine.toml` `min_rpm` 16 500; recipe "about 16 000" | **16 500** | Same as C1. |
| C4 | Collets / shank sizes | Recipe, runbook, Fusion library: "DWP611 takes 1/4in only", "all tools have 1/4in shanks". [C3D-T]: 274Z shank 0.125in. `tools.toml`: four 1/8in-shank tools that ran in the owner's jobs (#27, #28) | **1/8in and 1/4in**, `shop.toml` `spindle.collets_mm = [3.175, 6.35]` (`collets_verified = false`); `tools.toml` `274Z.shank_diameter = 3.175` | The 274Z can't be held in a 1/4in collet, and 1/8in-shank tools already ran on this router. The #7 stub drill (0.201in shank) and 3/8in tools still fit neither: `shop.toml` `[excluded.*]`. Owner to confirm. |
| C5 | Tool numbers | Fusion `Shapeoko_Al` library and posted files: T1 = 274Z, T2 = 278Z, T3 = V90. `tools.toml`: T1 = 1/8in flat, T2 = 1/4in flat, T3 = 1/8in ball (owner-verified) | **274Z = 274, 278Z = 278, V90 = 301** (`tools.toml`, `shop.toml` `[tools.V90]`); wood numbers unchanged | One library, unique numbers; the wood numbers are owner-verified and in golden G-code. Carbide 3D catalog numbers are unambiguous. Fusion library v2 should adopt them. |
| C6 | 278Z stickout | Fusion library body length 1.00in. Recipe §3 / §9.0 and runbook: 0.75in for every file (deepest feature needs 0.43in) | **0.75in** at the machine, `shop.toml` `stickout."278Z".mm = 19.05`; CAM length 1.00in kept as `cam_body_length_mm` | Shorter stickout deflects 2.4× less; CAM checking a longer tool is the safe side. |
| C7 | 274Z stickout | 0.75in (recipe, runbook, Fusion library) vs 1.00in (superseded v1 file OP1_02, drilled into the spoilboard) | **0.75in**, `shop.toml` `stickout."274Z".mm = 19.05` | The 1.00in case belongs to a retired file. |
| C8 | Practical cutting-force limit | ~20 lbf [GB-M] vs ~18 lbf [NYC] | **18 lbf**, `shop.toml` `limits.cutting_force_lbf` | The lower of two estimates; every recipe line is under 3.1 lbf anyway. |
| C9 | Wall-finish chip vs minimum chip | Recipe cons lines: 278Z 35 ipm at 0.010 WOC → h_eff 0.00086 (< 0.001); 274Z 20 ipm at 0.005 → 0.00049 (< 0.0005). The recipe's own rule says ≥ floor | **Keep the cons lines**, flagged `below_min_chip = true` in `aluminum.toml` | They are what the coupon runs (M-05, M-09); the coupon decides. If they rub, use the target line (45 / 26 ipm), which clears the floor. The test fails if a line drops below the floor without the flag. |
| C10 | Ramp feed | Recipe §3: 50 % of the cut feed. Posted coupon ops (`recipe.json`): 15 ipm (278Z), 10 ipm (274Z) on every op. Fusion library presets: 15 / 20 / 10 / 13 mixed | **15 / 10 ipm**, `aluminum.toml` `cam.ramp_ipm` | What the coupon actually runs and tests; equals 50 % on the conservative adaptive. Revisit after the coupon. |
| C11 | Helix ramp diameter | Recipe §3: 0.15in (1/4in tool), 0.09in (1/8in). CAM scripts posted 0.20in (278Z adaptives) and 0.08in (274Z bores) | **0.15 / 0.09in**, `aluminum.toml` `cam.helix_d_in` | Fits the 1.5×D channels with margin; not a coupon variable. |
| C12 | Minimum chip for 1/8in tools | 0.0005in [GB-M] vs 0.001in for 1/8–3/8in [NYC] | **0.0005in** (≤ 1/8in), 0.001in (≥ 1/4in), `aluminum.toml` `chip.min_chip_in` | The recipe's basis; a 1/8in single flute deflects too much to run 0.001in at these depths. |
| C13 | Facing area rate | 2.4 in²/min theoretical (24 ipm × 0.100) vs 1.7 in²/min measured from the posted file | **1.7**, `aluminum.toml` `estimates.facing_in2_per_min` | Measured includes linking and pass extension. |

Values that matched and needed no choice: 278Z and 274Z geometry (`tools.toml` = [C3D-T] = Fusion library), 278Z flute length = `flat_6.35`'s 0.75in, every recipe §3 feed = f_z × flutes × 16 000 (checked by the test), V-bit plunge 5 ipm.

## Out of git

Generated G-code (`.nc`, including the `do_not_run/` record), Fusion `.f3d` files, Carbide 3D STEP models, source copies (transcripts, web pages, PDF) and the `archive/` of earlier page versions stay in `~/shapeoko_params/` on the dev host. The list, and the `do_not_run/` lesson, are in [`processes/aluminum/README.md`](processes/aluminum/README.md#kept-out-of-git).

## Adding to the kb

- A page says which `spec/` keys it backs. A number that a tool or a machine needs goes in `spec/` (with its source), and the page refers to it.
- Cite with the keys in `sources/README.md`; add a key there with a link and a summary in our own words. Never commit transcripts, page copies, vendor drawings or licensed art.
- Strip local paths and usernames from scripts and G-code before committing.
