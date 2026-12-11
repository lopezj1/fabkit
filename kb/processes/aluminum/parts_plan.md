# Parts plan — DanStory linear-rail plates (Project 1) + S3 Standard fixture-plate bed (Project 2)

> **In fabkit (#138):** imported from `shapeoko_params/parts_plan.md` v2.6. Tapping, acceptance and time-estimate numbers live in `spec/machines/shapeoko3_xxl/aluminum.toml`; `spec/` wins where this page differs (conflicts in [`../../README.md`](../../README.md)). The STEP files, the wasteboard PDF and the build photo are not in git; the STEP measurements are in `analysis/reports/`. Path map: [`README.md`](README.md).

Version 2.6, 2026-12-05. **v2.6: step 1 now lists V-wheels, fasteners and the router sock, and links the §9.0 checklist. Previous: `archive/parts_plan_v2.5.md`.** v2.5: MINI coupon v3 (≈ 119 min machine, one tool change). Previous: `archive/parts_plan_v2.4.md`.** v2.4: MINI coupon v2 (≈ 118 min machine; rest-machined adaptive cutout). v2.3: baseline = MINI coupon (≈ 145 min, tape + CA); row 2 and the total updated. v2.2: the dial-in coupon is now the one-sided v2 (7 NC files, ≈ 292 min); build-sequence row 2 updated. Previous: `archive/parts_plan_v2.1.md`.** v2.1: the DWP611 takes 1/4" shanks only, so there is no #7 carbide drill and no 3/8" tool. CNC holes are helical-bored with the 274Z; small or deep holes go to the drill press.** Version 1 is in `parts_plan_v1.md`. v2 adds the fixture-plate and stiffener-rail STEP files and the Thingiverse build photo.

**Citation tags.**

| Tag | Meaning |
|---|---|
| [STEP] | Measured from your STEP files (`analysis/step_features.py`, then `analysis/step_features_report.txt` and `analysis/step_json/`) |
| [S3SBB] | Carbide 3D drawing in `sources/s3_std_wasteboard.pdf` (render in `analysis/s3_std_wasteboard_p0.png`) |
| [DS] | DanStory build thread (`sources/web/build_thread_19515.txt`) |
| [NC] | Posted coupon NC analysis |
| [J] | My engineering judgement or inference |

Feeds and speeds are in `aluminum_recipe.md`.

**Added in v2:**
- `Shapeoko_3_Inch.step`: fixture plate, 1/4-20 grid. (All STEP files are in `step/`.)
- `Shapeoko_3_Metric.step`: the same plate with an M6 grid.
- `Shapeoko_3_Stiffener_Rail.step`.
- One build photo from Thingiverse.

These were parsed with `analysis/step_features.py`. Output is in `analysis/step_features_report_project2.txt` and `analysis/step_json/Shapeoko_3_*.json`. Tag: [STEP2]. The photo is tagged [PHOTO].

**Still missing:**
- Shapeoko **frame** model. The file named `Shapeoko_3_Inch.step` is the fixture plate, not the machine.
- `s3_xxl_wasteboard.pdf`
- the `.f3d` file

Anything that depends on the frame, such as clearance to the bench or to a centre support, is still **unverified**.

---

## 1. Project 1 — STEP verification (what you extracted vs what the files say)

**Y-Axis Extrusion Plate (+ Mirror), 5.250 × 4.000 × 0.375 [STEP]**
- Your counts are confirmed.
- **Correction:** the "rabbet" is a **0.375-wide × 0.1875-deep groove** running the full length. The carriage plate (0.375 thick) sits in it line-to-line.
  - Make the carriage plates first.
  - Then mill the groove to their **measured thickness + 0.0005 to 0.0015**. [J]
- 6 × Ø5.3 holes go through the groove floor. They are M5 clearance holes and line up with the carriage plate's 6 edge holes. [STEP]
- Relief pads at 0.3125 carry the Ø2.5 and Ø3.493 holes. [STEP]
- **Ø39.37 mm (1.550") through bore** at (−3.193, 2.70). Machine it with an adaptive or helical rough, then a contour finish with the 1/4" tool. Leave the bore for Op2 so it is concentric with the other side-A features. [STEP], [J]
- **Photo check [PHOTO]:**
  - Both L-assemblies in the photo are an extrusion plate (with the large bore) joined at 90° to a carriage plate.
  - The joint is a **row of 6 SHCS** through the groove holes into the carriage plate's edge. That confirms the Ø5.3 → Ø4.2 edge-hole reading above.
  - The carriage plate's rectangular window is visible under the vertical plate.

**Y-Axis Carriage Plate, 5.250 × 2.375 × 0.375 (×2) [STEP]**
- HG15 block pattern 26 × 26 mm, 2 blocks. [STEP]
- 6 edge holes: Ø4.2, 0.5" deep, centred in the 0.375 edge (M5 tap). Wall left on each side is 0.105". [STEP]
  - Use a **spiral-flute cut tap**, not a form tap. [J]
- **Correction:** the "4 × Ø1/8 holes" are the R1/16 inside corners of a **0.600 × 0.6625 through window** (belt clearance) at x −3.36..−2.76, z 0.375..1.0375. [STEP]
  - Those corners need the 1/8" tool exactly line-to-line, with no room for finish stock.
  - **Suggested CAD change: corner R 0.075.** [J]

**X-Axis HDZ Adapter Plate, 5.373 × 7.637 × 0.375 [STEP]**
- **Correction:** the "Ø12.7 / Ø6.35" features are outline arcs, not holes:
  - R0.25 S-curves
  - R0.125 inside corners, where tool radius equals corner radius. Add 0.005 to those corners in CAD, or accept a slight witness mark. [J]
- The R5.89 arc is concave. [STEP]
- Ø8 counterbores are 0.197 deep from the y = 0.375 face. **The rail-block mounting face is the opposite face (side B), so side B is the precision face.** Face it last, or face it in OP2. [STEP], [J]
- Ø10 holes clear the M8 idler holes of the motor mount (±0.512, 2.087). [STEP]

**X-Axis Motor Mount, 2.500 × 3.266 × 0.500 [STEP]**
- Confirmed:
  - 3 × Ø8 counterbore 0.25 deep over Ø4.3
  - 4 × Ø4.2 (M5)
  - 2 × Ø6.8 (M8)

**X-Axis Motor Spacer, 2.500 × 2.701 × 0.500 [STEP]**
- Confirmed: 4 × Ø9.5 and 3 × Ø4.3.
- The Y offsets in the STEP are exploded-view positions only.

**1/2" parts: skim or not?**
- **Spacer:** thickness is not critical within ±0.02, because the pulley adjusts axially.
- **Motor mount:** its 1/2" thickness only sets the motor position. Rolled tolerance (about ±0.004) is fine.
- So **don't face either of them.** Just deburr the mill scale and handling marks. [J]

## 2. Blanks, waste margins, operation order

Standard layout, the same as the coupon (`cad/scripts/coupon_cad_v1.py`):
- **Margins:** 1.0" waste in X at each end (screw + dowel) and 0.75" in Y.
- **Screw and dowel holes:**
  - #10 screw holes (Ø0.221) near the corners.
  - Ø0.252 round dowel hole, and a 0.10-long dowel slot on the opposite end. Both sit on the blank's centreline.
- **Cutout channel:** 0.375 wide, profile with 4 tabs, 0.010 onion skin. [J]

| Part | Qty | Stock | Blank (L × W) | Faces | Ops |
|---|---|---|---|---|---|
| X Motor Spacer | 1 | 1/2 | 4.50 × 4.25 | none | Op2 only (flip not needed). Edge-clamp or screw the corners. Bores, then 1/8" helical holes, then cutout. |
| X Motor Mount | 1 | 1/2 | 4.50 × 4.75 | none | Like the spacer. Counterbores via 1/8" helical (or the 1/4" for Ø8). Ø4.2 / Ø6.8 tap drills helical-bored with the 274Z. |
| Y Carriage Plate | 2 | 1/2, faced to 0.375 | 7.25 × 3.90 | B, then A | Op1 face B + frame holes. Op2 face A to 0.375 ±0.002, HG15 pattern, window, cutout. Then edge holes with the jig (§3). |
| Y Extrusion Plate + Mirror | 1 + 1 | 1/2, faced to 0.375 | 7.25 × 5.50 | B, then A | As above. **Groove last, to the carriage plates' measured thickness.** |
| X HDZ Adapter | 1 | 1/2, faced to 0.375 | 7.40 × 9.15 | A, then **B (precision)** | Op1 face A (counterbore side) + frame holes. Op2 face B and features. Or: counterbores in Op1 and outline in Op2. |
| Fixture plate (Project 2) | 2 | MIC-6 or ATP-5 1/2 (recommended) | finished **22.835 × 11.989** [STEP2]; blank 24.3 × 13.5 (or buy cut-to-size and machine the edges) | skim top in place | Op1 (underside up): 3 underside counterbores. Op2: 430 helical-bored Ø0.2015 holes (274Z, 6.3–12.1 h per plate, split into 3–4 files), 6 rail counterbores (Ø11.5 × 6 mm over Ø6.756), 6 counterbored mounting slots, outline. Tap by hand. See §6. |

You can fit 2 carriage plates on one 7.25 × 7.0 blank. That saves one face-and-flip cycle. [J]

**Machine-time estimate**, calibrated from the coupon NC files [NC], using conservative feeds:

| Item | Rate used |
|---|---|
| Facing | 1.7 in² per minute per pass with the 1/4" tool. One raw face plus one finish face ≈ **4.9 min per in² of blank** (both sides). |
| Adaptive roughing | 30 ipm at 0.125 DOC ≈ 0.11 in³/min |
| 1/8" helical holes | about 1 min per hole including finish |
| Cutout (contour slot + finish) | about 2.5 min per inch of perimeter per 0.375 depth at 20 ipm / 0.030 DOC. **Use the adaptive or target slot feeds once the coupon proves them.** |

The v1 flip coupon was ≈ 475 min of machine time, and facing was 45 % of that. That's why facing method is the biggest schedule lever (§4). The one-sided v2 coupon is ≈ 292 min: facing 70, milling 64, holes 29, V-bit 10, cutout 119. [NC]

## 3. Jigs

**A. Carriage-plate edge-hole drill jig (6 × Ø4.2 × 0.5 deep, in the 0.375 edge)**
- **Option 1, recommended:** a saddle jig. [J]
  - Material: 3/4" offcut, 6.0 × 1.5 × 0.75.
  - Mill a 0.3765 ±0.0005 slot 0.50 deep on the underside so the jig straddles the plate edge.
  - Helical-bore 6 guide holes Ø4.2 + 0.001 through the 0.25 top bridge. Use the 1/8" tool with the bore finish pass.
  - Put the holes at the same X positions as the extrusion plate's 6 × Ø5.3 holes, taken from the STEP with the same datum end.
  - Add an end stop pin to register the plate end.
  - Drill press, carbide or HSS jobber 4.2 mm with a depth stop at 0.5 + guide length. Peck every 0.1.
  - Tap: **M5 spiral flute**, blind, with a tap guide.
- **Option 2:** transfer the holes from the extrusion plate itself.
  - Clamp the carriage plate in the extrusion plate's groove, exactly as it assembles.
  - Spot through the 6 × Ø5.3 holes with a 5.3 mm transfer punch or a 5.2 drill, 0.03 deep.
  - Then drill 4.2 on the drill press, using the saddle or a V-block for perpendicularity.
  - Pros: guaranteed alignment. Cons: the drill is only guided by the spot, so it can wander in the 0.105 wall. [J]

**B. Rail drill jig (Project 2 under-bed stiffener rails)**
- Index jig: a 6–8" aluminum strip with 3 guide holes at the plate's hole pitch, plus a **registration pin** that drops into the previously drilled hole. Step along the 19" rail. [J]
- Guide holes are CNC-bored to the tap or clearance drill size (+0.001). Give the jig side fences that hug the rail width.
- Rail from [STEP2]:
  - Bar 19.000 × 0.950, 1.83" deep (1.98" at the two lower pads). Ends tapered with R0.5 arcs.
  - **6 blind holes Ø0.266 × 1.0 deep in 2 rows 0.600 apart** at x −9, 0, +9.
- **Problem:** the rail holes leave only **0.042"** of wall to the rail sides (0.475 − 0.300 − 0.133). Ø0.266 is not a tap-drill size either; it matches the plate's clearance hole.
  - Recommendation [J]: drill **5.0 mm and tap M6** to match the M6 SHCS counterbores in the plate. That leaves 0.077" of wall.
  - Alternative: #7 drill and tap 1/4-20 (also on the drill press).
  - The jig needs only 2 guide holes 0.600 apart, one per row, plus an index pin. Each rail needs 3 placements at the 9" pitch. With only 6 holes per rail, a full-length one-piece jig (19" strip) is simpler than an index jig.
- **Drill press, not CNC (v2.1).** A 5.0 mm × 1.0" deep hole can't be helical-bored: the 1/4" tool is bigger than the hole, and the 274Z has only 0.5" of flute. A 5.0 mm drill doesn't fit the 1/4" collet either.
  - Option: V-spot the 18 positions on the CNC so the rail jig isn't needed, then drill 5.0 mm on the press with a depth stop, pecking every 0.15".

## 4. Fixture-plate stock decision

| Option | Time for 2 plates | Flatness | Verdict |
|---|---|---|---|
| a) MIC-6 or ATP-5 1/2" cast plate | 0 h facing; 1 skim pass in place (about 2.2 h per plate with the 1/4" 278Z, 0.005 deep, 30 ipm × 0.100 stepover) | cast plate stays flat after machining (stress-relieved) [J] | **Recommended.** [DS] used ATP-5 for the remade adapter plate. |
| b) Face 3/4" rolled plate down to 1/2" with the 1/4" tool | about 19 h per plate per side (330 in² × 12 passes ÷ 3.5 in²/min) | rolled plate moves as stress is released | No |
| ~~c) 3/8" 3-flute surfacing cutter~~ | — | — | Dropped (v2.1): no 3/8" collet for the DWP611 |

**For the 3/8" Project 1 parts**, consider buying **3/8" MIC-6**. It removes both facing operations, about 7 h of machine time over 5 parts. [J]
- The carriage-to-groove fit is still handled by measuring and then milling the groove.
- MIC-6 thickness tolerance is not ±0.002. If 0.375 ±0.002 is a hard requirement, keep face–flip–face. [J]

## 5. Tapping plan (counts from STEP [STEP]; grid from your spec)

| Thread | Total holes (Project 1) | Where |
|---|---|---|
| M3 | 6 | from the STEP hole groups |
| M4 | 41 | includes the HG15 block holes on the carriage plates |
| M5 | 24 | includes the **12 blind edge holes** in the carriage plates (use a cut spiral-flute tap there) |
| M8 | 6 | motor mount and HDZ |
| 1/4-20 | **860** (430 per plate × 2) | fixture plates. **Verified [STEP2]:** Ø0.2015 = #7 through, 0.75 pitch, 29 × 15 grid minus 5 positions left out next to the mounting slots and rail counterbores |
| M6 (rail bolts) | 18 (3 rails × 6) or 12 actually used | stiffener rails: 1.0 deep blind. Tap all 18 so any rail can go in any position [J] |

The Project 1 totals were verified earlier in this session. **Build the per-part list from `analysis/step_features_report.txt` when you program each part.**

Tap types and drills are in `aluminum_recipe.md` §7:
- form taps: M3 2.8, M4 3.7, M5 4.6, M8 7.4
- cut taps in MIC-6

**Time:** about 1.5 h for Project 1. About 6–7 h for the 860 fixture-plate holes using a tapping arm. [J]

## 6. Project 2 — S3 Standard fixture-plate bed verification (v2, from the real STEP files)

**Fixture plate, `Shapeoko_3_Inch.step`, 22.835 × 11.989 × 0.500 [STEP2]. Two plates.**

| Feature | Plate-local position (in) | Count | Size |
|---|---|---|---|
| Grid, tap 1/4-20 | x −10.5..+10.5, y −4.879..+5.621, 0.75 pitch | 430 | Ø0.2015 (#7) through |
| Mounting slots (S3 bed bolts) | x ±10.87..±11.071 (slot along x, ±0.10 = ±2.56 mm), y −5.204 / −1.204 / +5.219 | 6 | Ø0.266 slot, Ø0.575 × 0.236 counterbore from the top |
| Rail-bolt holes | x −9 / 0 / +9, y −5.694 and +5.696 | 6 | Ø6.756 through + Ø11.5 × 6.0 mm counterbore from the top (M6 SHCS sits flush) [J] |
| Underside counterbores | (−4.5, −3.754), (−4.5, +3.746), (+4.5, −0.004) | 3 | Ø0.260 through + Ø0.400 × 0.35 deep from the **bottom** |

Metric alternative (`Shapeoko_3_Metric.step`): the same plate with 407 × Ø5.035 (M6 tap) on a 20 mm grid.

**Slot positions vs [S3SBB] — verified with the real geometry.**
- Plate-local **x runs along the drawing's Y**:
  - Slot centres are 2 × 10.97 = 21.94" = **557.3 mm** apart. That matches the drawing rows at y 11.34 / 568.66 (557.32).
  - The ±2.56 mm slot travel also reaches the y 10 / 570 rows: 278.66 ± 2.56 covers 280. ✓
- Plate-local **y runs along the drawing's X**, with plate 1 centred at X = 206.21 mm:
  - Slots land at **74.03 / 175.63 / 338.77**. Drawing: 74.03 / 175.63 / 338.78. ✓
- Plate 2 is **rotated 180°**, centred at X = 511.34 mm:
  - Slots land at **643.52 / 541.92 / 378.78**. ✓ (all three match exactly)
- Resulting seam gap between the plates: **0.63 mm**.

**Seam holes vs rail — correcting v1.**
- Seam rail-bolt holes: plate 1 at X 350.89, plate 2 at X 366.66. That is **15.77 mm apart vs the rail's 15.24 mm** (0.600"), a 0.265 mm error per side.
- The plates are **not** fixed across the seam. Each one can float in its mounting slots by ±0.88 mm (M5 bed bolt in the Ø6.76 slot) or ±0.38 mm (M6).
- So: **bolt the seam rail to both plates first, which pulls the seam gap from 0.63 to about 0.10 mm. Then drop the assembly onto the bed bolts.**
- **No CAD change is needed.** v1 recommended moving the rail rows to 0.62"; that is withdrawn.
- If you bolt the plates down first, the M6 bolts in Ø6.756 holes have 0.378 mm of radial clearance against the 0.265 needed. They still fit, but with only 0.11 mm to spare. [J]

**Rails [STEP2].**
- **3 rails** for 2 plates. Inferred from the hole pattern [J]: one rail under each outer long edge (one row used) and one under the seam (both rows).
- Outer rails must be turned so the unused row is **inboard**. The other way, half the rail hangs past the plate edge.
- Length 19.0. They end **1.92" short of each plate end**, and about 39 mm short of the front and rear bed supports (rows at y 10 / 570).
- So the plates still sit only on the front and rear rows. The rails stiffen the span; they do not carry load to the frame.

**Underside counterbores (3 per plate) [STEP2].**
- Ø0.260 through with a Ø0.400 × 0.35 counterbore **from the bottom**, in a 9" × 7.5" triangle.
- Mapped onto the bed they land at drawing X ≈ 110.9 / 206.1 / 301.4 mm, Y ≈ 175.7 / 290 / 404.3 mm. **None match a [S3SBB] hole.**
- **Purpose: unknown.** [J] Best guess: bolt heads from below to hold the plate to a sub-plate or a riser, or to fit levelling studs. They are not needed for the Shapeoko install. Machine them anyway (3 holes, about 10 min) to keep the plate true to the design.

**Possible centre support under the bed — FLAG [J].**
- [S3SBB] has hole rows at y 265 / 290 / 315 (x 37.91, 124.83, 338.78, 378.78, 592.72, 679.64). That implies a cross support at mid-depth.
- The fixture plate has **no holes there**.
- The rails run along drawing Y from about 49 to 531 mm, so they **cross y 290 and hang 1.83–1.98" below the plate**.
- If your S3 Standard has a centre support or cross-member, **the rails hit it**. Either remove it (the rails take over its job) or notch the rails.
- **Check under your machine** (frame model is not available).

**Bench / frame clearance — FLAG.**
- The rails hang 1.98" below the bottom of the plate.
- **Measure from the bottom of the old baseboard to the bench under the machine** before cutting rails.

**Beam sag (recomputed with real dimensions) [STEP2] + [J]**
- Assumptions:
  - Simply supported span **21.94"** (slot to slot).
  - Plate I = 11.989 × 0.5³/12 = **0.1249 in⁴**.
  - Rail section 0.95 × 1.83: I = **0.485 in⁴**, over the middle 19".
  - 1.5 rails per plate.
  - Density 0.0975 lb/in³ (aluminum): plate 12.6 lb, rail 3.2 lb each.
- Two bounds:
  - **Sum of I:** the bolts slip, so plate and rail bend separately.
  - **Full composite:** plate and rail act as one section. I = 2.44 in⁴ per rail with the plate; neutral axis 0.51" below the top.

| Case | Self-weight sag | 50 lb centre load |
|---|---|---|
| Plate only (no rails) | 0.0014" | 0.0088" |
| 1.5 rails, sum of I (lower bound on stiffness) | 0.0003" | 0.0013" |
| 1.5 rails, full composite (upper bound) | 0.0001" | 0.0003" |

- With rails, the plate sags **under 0.0015"** even with 50 lb pressed in the middle.
- Without rails, self-weight sag (0.0014") is within the ±0.002 flatness target. A hard clamp or a pry in the middle bends the plate about 0.009".

**Gantry / Z clearance** (corrected; v1's wording contradicted itself).
- Height change = **0.500 (new plate) − the stack you remove** (baseboard plus any MDF wasteboard). **Measure your stack**; its thickness isn't in any of the files.
  - **Positive:** the bed rises and you lose that much Z clearance under the gantry.
  - **Negative:** the bed drops. Use a spacer under the plates, or longer stickout and taller stock, to reach it.
- Either way, skim the plates in place afterwards so the top is coplanar with the gantry. [J]
- Check both ends of Z travel: the HDZ's lowest Z must reach the plate top with your shortest tool, and the tallest vise or fixture must still fit under the gantry.

## 7. Flatness / tram / acceptance

See `aluminum_recipe.md` §8. Part-specific additions [J]:
- **Carriage plates:** 0.375 ±0.002, parallel within 0.001 across the HG15 pads.
- **Extrusion plate groove:** carriage plate slides in by hand with no visible gap (+0.0005 to +0.0015).
- **HDZ side B** (rail-block face): flat within 0.001 over the block footprint.
- **Fixture plate after skim:** ±0.002 over 13.5 × 24.5, measured with the router-mounted indicator.

## 8. Build sequence (times in hours; machine + setup + measuring)

| # | Step | Low | Likely | High | Main risk |
|---|---|---|---|---|---|
| 1 | Fasteners, V-wheels (eccentric nuts: slight drag, no play), tram, square, belt tension (X/Y and Z), DWP611 tach check, router dust sock, spoilboard surfacing. Checklist: `aluminum_recipe.md` §9.0 "Before file 1" | 1 | 2 | 4 | belt stretch; dial ≠ 16k; a loose V-wheel |
| 2 | Dial-in MINI coupon v3 (4 NC files, one tool change, about 2.0 h machine) + MDF calibration cut + logging | 4 | 5 | 8 | chatter at ladder B; CA bond letting go on the cutout |
| 3 | Update recipe from `dialin_log.csv` | 0.5 | 1 | 2 | — |
| 4 | **X Motor Spacer** (first real part, step D) | 1.5 | 2.5 | 4 | low |
| 5 | X Motor Mount | 2 | 3 | 5 | counterbore depth |
| 6 | Y Carriage Plates ×2 (face–flip–face) | 6 | 9 | 14 | 0.375 ±0.002; window corners (CAD R fix) |
| 7 | Carriage edge-hole jig + drilling + tapping | 2 | 3 | 5 | drill wander in 0.105 wall |
| 8 | Y Extrusion Plate + Mirror (groove fitted to #6) | 6 | 9 | 14 | groove fit |
| 9 | X HDZ Adapter | 5 | 8 | 12 | side-B flatness; R0.125 corners |
| 10 | Tap Project 1 (77 holes: 6 M3 + 41 M4 + 24 M5 + 6 M8) + deburr | 1 | 1.5 | 3 | broken tap in blind M5 |
| 11 | Assemble, align rails, test cuts | 4 | 6 | 10 | rail parallelism |
| 12 | Project 2: check under the machine for a centre support; measure bench clearance (rails are 1.98" deep) | 0.5 | 1 | 2 | **interference** |
| 13 | Fixture plates ×2: helical-bore the 860 grid holes with the 274Z (6.3 h target to 12.1 h conservative per plate, unattended) + slots and counterbores + outline + skim | 15 | 20 | 28 | 274Z wear or breakage mid-file; chip packing in 0.5"-deep holes (air blast) |
| 14 | Tap about 860 1/4-20 | 6 | 8 | 12 | tap wear (have 3 or more taps) |
| 15 | 3 rails: drill 18 × 5.0 mm × 1.0 deep on the drill press (jig B, or V-spotted on the CNC), tap M6, bolt the seam rail to both plates **before** bolting to the bed | 2 | 3 | 5 | 0.042–0.077" wall at the rail holes; drill wander |
| 16 | Install bed, shim/skim, final tram | 2 | 3 | 5 | Z travel |
| | **Total** | **58.5** | **85** | **133** | |

## 9. Shopping list [J]

| Item | Qty | Notes |
|---|---|---|
| MIC-6 or ATP-5 1/2" plate, about 13.5 × 24.5 | 2 | Project 2 |
| (option) MIC-6 3/8" plate for the 5 Project 1 3/8" parts | about 24 × 12 | skips facing |
| 1/4" ground dowel pins × 1" | 4 | 2 in use + spares |
| #10 × 3/4" pan-head wood screws | 20 | blank hold-down into MDF |
| Low-profile edge clamps (≤ 0.375 tall) | 4 | OP1 |
| HSS jobber drills: #7 (backup for the grid / hand test), 5.0 mm (rails), 2.5 & 3.3 mm (M3 / M4 tap drills) | 2 each | drill press only [J] |
| 278Z / 274Z spares | 2 / **6** | the 274Z does all 860 grid holes: plan on 1–2 per plate plus the Project 1 holes [J] |
| Taps: M3 spiral point; M4 form + 3.7 mm drill; M5 spiral flute + spiral point; 4.2 & 4.6 mm drills; M8 spiral point + 6.8 mm drill; 1/4-20 spiral point ×3 | — | |
| Tap guide or tapping arm, tapping fluid | 1 | |
| 0–1" micrometer, pin gauges (0.061–0.250 set), dial indicator + tram arm, optical/laser tach | — | measuring |
| M5 SHCS + washers for the bed (count from [S3SBB]: 24 holes) | 30 | |
| Air-blast nozzle and regulator | 1 | coolant |
| Stiffener-rail stock 1.0 × 2.0 6061 bar (machine to 0.95 × 1.98 × 19.0) | 3 | [STEP2] |
| M6 × 1.0 SHCS, 25 mm long (head in the 6 mm counterbore, 6.7 mm through the plate, about 18 mm thread in the 25.4 mm deep rail hole) + 5.0 mm drill + M6 spiral-point tap | 12 (+ spares) | rail bolts [J] |
