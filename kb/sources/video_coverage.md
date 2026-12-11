# Video sources → coupon test parameters (Mini v3 baseline)

> **In fabkit (#138):** imported from `shapeoko_params/sources/video_coverage.md`. The transcripts it mentions are not in git; links and summaries are in [`README.md`](README.md). Section numbers refer to [`../processes/aluminum/recipe.md`](../processes/aluminum/recipe.md).

Every concrete parameter or tip in the three videos, and where it went: the recipe, a coupon test, or nowhere.
- The **"Mini v3"** column is the baseline coupon you run (`Al_DialIn_Coupon_Mini_v3`, files `nc/MINI3_*`, op names M-01 … M-09).
- The **"v2 diagnostic"** column is the optional coupon v2 (`nc/V2_*`). Run it, or just the features you need, only if the mini shows a problem.
- Transcripts are in `sources/videos/`. Times are transcript timestamps, or the video's chapter marks where a line had none.
- Previous versions: `archive/video_coverage_v3.md` (before the §9.0 checks were added), `archive/video_coverage_v2.md` (it still pointed at the v1 flip-coupon ops, `OP2-xx`) and `archive/video_coverage_v1.md`.
- Recipe section numbers refer to `aluminum_recipe.md` v1.7.

**Mini v3 features, for reference**

| Op | What it is | Parameters at 16,000 RPM, 1 flute |
|---|---|---|
| M-07 | Helical bores (274Z), file 1, on the raw plate | Ø4.3 / 5.3 / 6.4 / 8 thru + 8 mm c'bore. 10 ipm at the tool centre, 0.010 pitch; finish 15 ipm |
| M-01a | Pre-face | 24 ipm, 0.100 stepover, zigzag, 0.010 deep |
| M-01b / M-01c | Face F1 (left) / F2 (right) | 24 ipm, 0.005 deep, stepover 0.125 (50 %) / 0.050 (20 %), one-way climb |
| M-02 | Open notches **A / B** (2D adaptive) | 30 / 50 ipm, DOC 0.125 × 2, WOC 0.030 (h_eff 0.00122 / 0.00203); MRR 0.113 / 0.188 in³/min |
| M-03 | Open notch **E**, shallow-wide | 48 ipm = 0.003 × 1 × 16000, DOC 0.030, WOC 0.230 (no chip thinning); MRR 0.331 in³/min, 74 W, 3.1 lbf |
| M-04 | Recess rough around the 0.750 boss | Same as A: 30 ipm, 0.125, 0.030 |
| M-05 | Wall finish: boss (outside) + recess (inside) | 35 ipm, 0.010 radial, full depth (h_eff 0.00086) |
| M-06 | Floor finish | 20 ipm, 0.005 axial, 0.100 stepover |
| M-08 | Cutout rough: 3D adaptive, rest material | 30 ipm, load 0.030, 3 levels ≈ 0.118, no full-width slotting |
| M-09 | Cutout finish wall | 35 ipm, 0.010 radial, full depth 0.350, to the 0.010 onion skin |

**Status key** (for the Mini v3 baseline)
- **Tested**: a Mini v3 feature measures it.
- **v2 only**: only the optional v2 coupon tests it.
- **Recipe**: it shaped a recipe number or rule, but no feature tests it directly.
- **Procedure**: a shop or setup step, not a cut.
- **Gap**: relevant, but neither used nor tested.
- **N/A**: doesn't apply to this machine or tooling.

## [C3D-V] Carbide 3D / Winston, "Aluminum feeds and speeds" (RH4AXz_rtPo)

| # | What the video says | Time | Where it went | Mini v3 | v2 diagnostic | Status |
|---|---|---|---|---|---|---|
| 1 | 102Z 1/8" 2FL pocket: 10k RPM, 20 ipm, 0.012 DOC, 50 % stepover | 00:26 | recipe §2 (normalised h_eff 0.0010) | — (no 102Z) | — | Recipe |
| 2 | 102Z adaptive: 30 ipm, 0.012 optimal load, 0.030 DOC | 00:31 | recipe §2 → 1/8" 274Z adaptive line in §3 | none: the 274Z only bores | Pocket G (18 ipm, 0.0625 DOC, 0.0125 WOC) | **v2 only**. Low priority: no planned part needs a 1/8" adaptive [J] |
| 3 | 102Z contour: 20 ipm, 0.010 DOC, shallower than the pocket | 00:40 | not in the §3 table | Not applicable any more: the cutout rough is now adaptive (M-08), not a contour. Recipe §4 item 6 treats contour roughing as a full slot. | Grooves K1 / K2 | Superseded by design |
| 4 | DeWalt minimum 16k RPM: "spin 60 % faster, move 60 % faster" | 01:03 | recipe §2 ×1.6; every feed = f_z × flutes × 16000 | every op | every op | Recipe |
| 5 | "Make chips, not dust" | 01:20 | minimum chip rule | Lowest adaptive chip is ladder A, h_eff 0.00122. Bore **edge** chip is 0.00104–0.00239 (recipe §6, v1.5 correction). **Wall finish (M-05, M-09) is 0.00086, below the floor.** | same | Tested (see the wall-finish note under NYC #1) |
| 6 | 112Z 1/16" recipes | 01:57 | not recorded | — | — | N/A (no 1/16" tool) |
| 7 | 201Z 1/4" 3FL pocket: 48 ipm, 0.015 DOC, 50 % stepover (0.001 chip) | 02:44 | recipe §2; 50 % stepover | **F1** 50 % vs **F2** 20 % (M-01b/c), 24 ipm, 0.005 DOC; pre-face 0.100 stepover, 0.010 DOC | F0–F4 | Tested (stepover; the DOC is shallower than his) |
| 8 | 201Z contour = same as the pocket, 0.015 DOC | 02:57 | as #3 | Not applicable: adaptive cutout | K1 (0.015) | Superseded by design |
| 9 | 201Z adaptive: 96 ipm, 0.025 load, 0.075 DOC (0.002 chip) | 03:07 | recipe §3 1/4" adaptive, cons h_eff 0.00122 → target 0.00203 | **Ladder A 30 / B 50 ipm** (h_eff 0.00122 / 0.00203); the same conservative line in M-04 and M-08 | Ladder A–D (30/37/44/50) | **Tested** (endpoints only; v2 has the two middle steps) |
| 10 | Tool pulled out of the collet: use both wrenches | 03:25 | NC headers ("tighten with both wrenches") | §9.0 **collet pull-out check** (v1.7): both wrenches, a paint line across shank and nut, stickout re-measured after every file. Stop before the cutout if it changed by 0.002 or more. | paint mark per file | Procedure |
| 11 | Thin film of cutting oil on the flutes | 03:45 | coolant rule (§3): WD-40 for finishing only | finish passes M-05/06/09 | same | Recipe |
| 12 | "Don't forget your finishing passes" | 04:30 | 0.010 radial, 0.005 axial left | **M-05** boss + recess walls, **M-06** floor, **M-09** cutout wall, bore finish | same | **Tested** |

## [RC] Richard Cournoyer, Shapeoko aluminum (PWMIHLF6D6Y)

| # | What the video says | Time | Where it went | Mini v3 | v2 diagnostic | Status |
|---|---|---|---|---|---|---|
| 1 | Check fasteners, V-wheels and Z belt before aluminum | 00:31 | parts_plan §8 step 1 (tram, square, belts, tach); V-wheels not listed | §9.0 **"Before file 1"** (v1.7): fasteners, V-wheels (slight drag, no play), X/Y/Z belts, tram, tach; also parts_plan §8 step 1 | v2 §9.2 step 1 | Procedure |
| 2 | Use aluminum clamps, not plywood | 01:20 | was: low edge clamps | **Replaced:** painter's tape + CA, no clamps, 0.010 onion skin. The cutout (51 min) is the hold test. | edge clamps | Superseded by design |
| 3 | Coated cutters, or the aluminum galls in the flute | 01:48 | ZrN 278Z and 274Z | all ops | all ops | Recipe |
| 4 | Never put a standard-length drill in the router | 02:37 | no drill in the router (the 1/4" collet rules it out anyway) | holes are helical-bored (M-07) | same | Recipe |
| 5 | Drill holes with a Fusion full-retract peck cycle | 03:42 | superseded by helical boring | M-07 | — | N/A |
| 6 | WD-40 drip | 03:59 | coolant rule | — | — | Recipe |
| 7 | 16k RPM, start at 10–11 ipm, finish at 20 ipm (4FL) | 04:52 | numbers **rejected** for a 1FL tool (chip below the rubbing limit); kept "start slow, step up" | A (conservative) → B (target) | A–D | Recipe |
| 8 | DOC 0.020, "rapid small cuts" | 05:21 | face-rough DOC 0.020 (recipe §3) | **Not tested:** the mini faces only 0.010 + 0.005 | F0 / pre-face | Recipe (the 0.020 face-rough line is untested; only matters for thick facing) |
| 9 | **Final facing pass in 4 directions** (X, Y, ±45°) to average out deflection | 06:31 | not in the recipe | none | **F4** | **v2 only** |
| 10 | Sand on a granite tile to remove cutter marks | 07:37 | not used | — | — | Gap (optional post-process) |
| 11 | Sock over the router so it doesn't ingest aluminum chips | 08:56 | recipe §3 coolant rule | — | — | Recipe (done) |
| 12 | Homing switches, probe, G10 L20 offsets | 08:25–10:55 | NC headers require homing (G28); BitZero for XYZ | Z re-zeroed once, on the raw top | — | N/A (no parameters) |
| 13 | Description: "additional collets for the router" (Elaire Corp, DeWalt collets) | description | **Still not followed up.** The recipe says no 3/8" collet could be confirmed. | — | — | **Gap**. Check which sizes exist before ruling out a 3/8" surfacing tool. |

## [NYC] NYC CNC / Vince, "Shapeoko Feeds & Speeds" (b8CndwnfoCM)

| # | What the video says | Time | Where it went | Mini v3 | v2 diagnostic | Status |
|---|---|---|---|---|---|---|
| 1 | Minimum chip load 0.001 for 1/8–3/8 tools | 02:02 | h_eff floor in the recipe | Adaptives ≥ 0.00122. Facing 0.0012–0.0015. Bores: edge chip 0.00104–0.00239, so the old "0.00063, below the floor" note was wrong (v1.5 §6). **Wall finish (M-05, M-09) is 0.00086** (35 ipm, r = 0.04, TF = 2√(0.04 × 0.96) = 0.392), below his 0.001. The recipe target, 45 ipm, gives 0.0011. | same | Tested. **Flag:** the wall-finish conservative line breaks this rule; check M-05/M-09 for rubbing (shiny smear, squeal) |
| 2 | Single flute: best dry, full-width slotting OK | 04:12 | 1FL tools, air only | **No full slot on the mini, on purpose** (recipe §4 item 6). M-08 replaced the full-slot contour ring. | slot + K1/K2 grooves | Recipe (full slotting isn't used by any planned op) |
| 3 | Generic 1FL (Amana ZrN) is unbalanced: keep it under 20k RPM | 04:36 | 16k at dial 1 | all | all | Recipe |
| 4 | Most 1FL tools leave a poor floor finish | 05:00 | why facing gets its own test | **F1 vs F2** (M-01b/c), **M-06** floor finish | F0–F4 | **Tested** |
| 5 | Steel-core belts are about 20 % stiffer | 05:40 | not used | — | — | N/A (machine mod) |
| 6 | Fixture plate, stiffener rails, mod vises; tram the fixed jaw | 05:40 | Project 2 (parts_plan §6) | — | — | Recipe |
| 7 | Adaptive keeps the load constant; a pocket spikes in corners | 08:11 | recipe §4 | ladders A/B/E, M-04 recess, **M-08 cutout** (now adaptive) | ladders, pockets | **Tested** |
| 8 | Test part: 3 slots 1.5" wide × 0.25" deep, one strategy each | 09:06 | template for the ladder | **Three open notches** 1.0 wide × 0.70 deep × 0.25 deep: A, B, E, one strategy each. The closest match to his test. | ladder A–E closed pockets | **Tested** |
| 9 | **Shallow adaptive: 0.003 f_z, WOC 0.23, DOC 0.030, no chip thinning.** His winner. | 10:40 | recipe §2; §9.0 decision rule ("if E is as clean as B, use shallow-wide on open areas") | **Notch E** (M-03): 0.003 × 1 × 16000 = 48 ipm, DOC 0.030, WOC 0.230 | ladder E | **Tested** |
| 10 | Deep adaptive: 50 ipm, WOC 0.040, DOC 0.25: chatter | 15:31 | DOC capped at ½–¾ D | Ladders A/B at 0.125; cutout levels 0.118 | same | Recipe |
| 11 | Old recipe: DOC 0.100, WOC 0.040: half the MRR | 12:53 | recipe §2 | A/B (0.125 / 0.030) is close to it | A–D | Tested |
| 12 | **Shallow-wide beats deep-narrow at the same MRR** | 20:45 | recipe §2 note fixed in v1.3 | **E vs A/B**, but **not at equal MRR**: E removes 0.331 in³/min, B 0.188, A 0.113 (MRR = feed × DOC × WOC). The mini compares sound and finish at E's higher MRR, which favours deep-narrow. If E is still as clean as B, that's a stronger result than his. | same (E vs A–D) | Tested (not at equal MRR) |
| 13 | Shapeoko peak-force limit ≈ 18 lbf; ≈ 280 W measured | 22:30 | force/power math; every line < 3.1 lbf (E is the highest) | E 3.1 lbf, 74 W | same | Recipe |
| 14 | Prep: belts, V-wheels, tram, circle/square/diamond calibration cut, simulate first, start with low DOC | 20:45–23:03 | parts_plan §8 steps 1–2 (tram, belts, **MDF calibration cut**); Simulate is in `nc/README.md` | Mini has no grid holes. Steps/mm and hole position come from the MDF cut (§9.0 "not on the mini"). **Boss vs cutout** separates deflection from scale (0.750 vs 4.000 × 2.750). | grid holes | Procedure (partly). Prep and dry run are in §9.0 "Before file 1"; the calibration-cut shape isn't specified |
| 15 | At ≈ 100 % stepover, **conventional** would have been smoother than climb | 27:05 | not in the recipe | Pre-face M-01a runs zigzag (climb + conventional), but it isn't logged or compared | **F3** vs F1 | **v2 only** |
| 16 | Finish with inside and outside contours; part within 0.001 | 28:04 | wall finish 0.010 at full depth | **Boss** (outside, 0.750), **recess** (inside, 1.500), **cutout** (outside, 4.000 × 2.750) | boss/pocket, cutout | **Tested** |

## Summary for Mini v3

**Tested by the mini (12):** C3D-V #5, 7, 9, 12; NYC #1, 4, 7, 8, 9, 11, 12, 16. The NYC #12 comparison is not at equal MRR.

**Only in the optional v2 coupon (3):**
- RC #9: 4-direction final pass (F4).
- NYC #15: conventional vs climb (F3).
- C3D-V #2: 1/8" adaptive (pocket G).
- These matter only if the mini's facing shows ridges or taper, or if a part ever needs a 1/8" adaptive. [J]

**Superseded by the Mini v3 design (3):**
- C3D-V #3 and #8 (contour DOC): no contour roughing any more.
- RC #2 (aluminum clamps): tape + CA instead.

**Closed in recipe v1.7:** the collet pull-out check (C3D-V #10) and the pre-run machine checks (RC #1, NYC #14) are now in §9.0.

**Gaps still open:**

| Item | Why it matters | What would close it |
|---|---|---|
| **Wall-finish chip 0.00086 < 0.001** (NYC #1, C3D-V #5) | M-05 and M-09 run below the minimum-chip rule. Possible rubbing on the boss and on the cutout wall, which are the two features you'll measure. | Watch and log M-05/M-09 for a shiny smear or squeal. If they rub, use the recipe's target 45 ipm (0.00281 × 16000; h_eff 0.0011) [J] |
| **Elaire / DWP611 collet sizes** (RC #13) | It decides whether a 3/8" surfacing cutter is possible. | One search or a call to the supplier; no coupon test needed |
| **0.020 face-rough DOC** (RC #8) | The mini faces only 0.015 in total, so this recipe line is untested. It only matters for parts faced from 1/2" down to 0.375. | Test it when you first face a carriage plate, or run v2's F0 [J] |
| Granite-tile sanding (RC #10) | Cosmetic finish only | Optional |
