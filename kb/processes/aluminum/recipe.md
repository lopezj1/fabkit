# 6061-T6 recipe — Shapeoko 3 XXL (belts X/Y, HDZ Z) + DeWalt DWP611

> **In fabkit (#138):** imported from `shapeoko_params/aluminum_recipe.md` v1.7. The numbers now live in `spec/machines/shapeoko3_xxl/aluminum.toml`, `tools.toml` (`274Z`, `278Z`) and `shop.toml`; `spec/` wins where this page differs. Corrections: the 274Z has a 1/8in shank and runs in a 1/8in collet (C4); tool numbers are 274/278/301 in `spec/` (C5); dial 1 is 16 500 rpm on the machine's chart, and these feeds were computed at 16 000 (C1). Paths below are relative to the working folder; the map and the conflict list are in [`README.md`](README.md) and [`../../README.md`](../../README.md). Local copies of sources are not in git: see [`../../sources/README.md`](../../sources/README.md).

Version 1.7, 2026-12-05. **v1.7: §9.0 gains a pre-run machine check and a collet pull-out check after every file (from the video-coverage gaps). Previous: `archive/aluminum_recipe_v1.6.md`.** v1.6: MINI coupon v3 (`Al_DialIn_Coupon_Mini_v3`, files `nc/MINI3_*`, ≈ 119 min): bores first on the raw plate, so there is one tool change; bores start at Z0 with the c'bore before the hole under it (v2 plunged through 0.197 of stock). Previous: `archive/aluminum_recipe_v1.5.md`.** v1.5: MINI coupon v2 (`Al_DialIn_Coupon_Mini_v2`, files `nc/MINI2_*`, ≈ 118 min): cutout rough is a rest-machined 3D adaptive (no full slot), M-06 ramp and c'bore depth fixed, **Z re-zero spot corrected to X 0.06 Y 1.9**. New §4 item 6 (rest machining). §6 edge-feed correction for helical bores. Previous: `archive/aluminum_recipe_v1.4.md`.** v1.4: baseline = the MINI coupon (`Al_DialIn_Coupon_Mini_v1`, files `nc/MINI_*`, painter's tape + CA, onion-skin cutout). Run it first; §9.0 is its procedure. Coupon v2 (§9) is now optional diagnostics.** Previous: `archive/aluminum_recipe_v1.3.md`. v1.3: one-sided coupon v2 (`Al_DialIn_Coupon_v2`, files `nc/V2_*`) replaces the flip coupon. §9 is the new procedure. The v1 ladder file gouged its walls and is retired.** Previous version: `archive/aluminum_recipe_v1.2.md`. v1.2: no #7 carbide drill and no 3/8" tool, because the DWP611 collet is 1/4" only. Grid holes are helical-bored with the 274Z.** Previous version in `aluminum_recipe_v1.md`. This is a starting point: the dial-in coupon (`nc/`) and `dialin_log.csv` exist to replace the guesses in this file with your own measurements.

**Citation keys.** Every number below carries one of these tags:

| Key | Source | Local copy |
|---|---|---|
| **[C3D-V]** | Carbide 3D / Winston, "Aluminum speeds and feeds" (YouTube RH4AXz_rtPo, 2019) | `sources/videos/RH4AXz_rtPo_*` |
| **[NYC]** | NYC CNC, "Shapeoko Feeds & Speeds and Machining Tips!" (YouTube b8CndwnfoCM, 2020-12-30) | `sources/videos/b8CndwnfoCM_*` |
| **[RC]** | Richard Cournoyer, Shapeoko aluminum video (YouTube PWMIHLF6D6Y, 2016) | `sources/videos/PWMIHLF6D6Y_*` |
| **[GB-M]** | Shapeoko CNC A-to-Z GitBook, "Cutting metal" — https://shapeokoenthusiasts.gitbook.io/shapeoko-cnc-a-to-z/cutting-metal | `sources/web/gitbook_cutting_metal.md` |
| **[GB-F]** | Same GitBook, "Feeds and speeds basics" | `sources/web/gitbook_feeds_speeds_basics.md` |
| **[C3D-T]** | Carbide 3D shop JSON for 278Z and 274Z (geometry only) | `sources/web/c3d_27*.json` |
| **[DS]** | DanStory linear-rail build thread, community.carbide3d.com/t/19515 (37 posts) | `sources/web/build_thread_19515.txt` |
| **[NC]** | Measured from the posted NC files by `analysis/nc_tools.py` | `analysis/nc_report.json` |
| **[J]** | My own engineering judgement or inference, not taken from a source. Treat it as a hypothesis and verify it with the coupon. | — |

**Sources that could not be fetched or used**
- Thingiverse pages and API returned HTTP 403. Saved as `sources/web/thingiverse_*`; nothing could be extracted.
- Winston's 278Z single-flute video mentioned in [DS] was not found.

## 1. Math used everywhere

- Feed: **F = f_z × flutes × RPM**.
- RPM is 16,000 throughout. That is DWP611 dial 1, the lowest setting [GB-M], [C3D-V].
- Radial chip thinning, used when r = WOC/D < 0.5: **h_eff = f_z × 2·√(r·(1−r))** [GB-F].
  - The thinning factor is TF = 2√(r(1−r)), so h_eff = f_z × TF.
  - Programmed chip load needed for a target chip: f_z = h_target / TF.
- Minimum chip load before the tool rubs: **0.001" for tools ≥ 1/4"**, **0.0005" for tools ≤ 1/8"** [GB-M].
- Material removal rate: **MRR = DOC × WOC × F** (in³/min).
- Cutting power: **P = MRR / K** with **K = 3.34 in³/min/hp** for 6061 [GB-M]. Watts = hp × 745.7.
- Cutting force:
  - Torque: T = W × 84.5 / RPM, in in·lbf.
  - Force: F_c = T / tool radius.
- Force limits:
  - Shapeoko practical limit is about 20 lbf [GB-M] or about 18 lbf [NYC].
  - Every recipe line below stays under 3 lbf. The real limit on this machine is deflection and chatter in the belts and collet, not force or power. [J]
- DWP611 dial to RPM: 1 ≈ 16,000, 2 ≈ 18,200, 3 ≈ 20,400, 4 ≈ 22,600, 5 ≈ 24,800, 6 ≈ 27,000.
  - This is linear interpolation between DeWalt's published 16k–27k range. It is **unverified**. [J]
  - Check with a tachometer and record it in `dialin_log.csv`.

## 2. What each source says (normalised)

All rows were converted to the same quantities: chip load, thinning factor, effective chip, MRR, watts and force. The script is `analysis/recipe_calc.py` and its output is `analysis/recipe.json`.

| Source | Tool / op | D | Fl | RPM | F ipm | DOC | WOC | f_z | TF | h_eff | MRR | W | lbf |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [C3D-V] | 102Z 1/8 2FL pocket | .125 | 2 | 10k | 20 | .012 | .0625 | .0010 | 1.00 | .0010 | .015 | 3 | 0.5 |
| [C3D-V] | 102Z adaptive | .125 | 2 | 10k | 30 | .030 | .012 | .0015 | .589 | .00088 | .011 | 2 | 0.3 |
| [C3D-V] | 102Z adaptive ×1.6 for DWP611 ("move 60 % faster") | .125 | 2 | 16k | 48 | .030 | .012 | .0015 | .589 | .00088 | .017 | 4 | 0.3 |
| [C3D-V] | 201Z 1/4 3FL pocket | .25 | 3 | 16k | 48 | .015 | .125 | .0010 | 1.00 | .0010 | .090 | 20 | 0.8 |
| [C3D-V] | 201Z adaptive ("tool pulled out of collet") | .25 | 3 | 16k | 96 | .075 | .025 | .0020 | .60 | .0012 | .180 | 40 | 1.7 |
| [NYC] | 6 mm 1FL shallow adaptive | .236 | 1 | 25k | 75 | .030 | .23 | .0030 | 1.00 | .0030 | .517 | 116 | 3.3 |
| [NYC] | 6 mm 1FL deep adaptive (chatter) | .236 | 1 | 25k | 50 | .25 | .040 | .0020 | .75 | .0015 | .500 | 112 | 3.2 |
| [NYC] | 6 mm 1FL his old adaptive | .236 | 1 | 25k | 50 | .10 | .040 | .0020 | .75 | .0015 | .200 | 45 | 1.3 |
| [RC] | 4FL coated, start | .25 | 4 | 16k | 10.5 | .020 | n/s | .00016 | 1 | .00016 | .052 | 12 | 0.5 |
| [RC] | 4FL coated, final | .25 | 4 | 16k | 20 | .020 | n/s | .00031 | 1 | .00031 | .10 | 22 | 0.9 |
| [GB-M] | 102Z profile slot (start) | .125 | 2 | 12k | 12 | .012 | .125 | .0005 | 1 | .0005 | .018 | 4 | 0.5 |
| [GB-M] | 102Z adaptive | .125 | 2 | 10k | 34 | .16 | .012 | .0017 | .589 | .0010 | .065 | 15 | 2.0 |

Notes on the comparison
- [RC]'s 4-flute chip loads are below the rubbing limit in [GB-M]. Do not copy them for a single-flute tool. [J]
- [NYC]'s main lesson: **shallow DOC with a wide WOC removed the same material as a deep DOC with a narrow WOC, without chatter**, on a Shapeoko-class machine. ~~That is why the facing and ladder tests vary DOC and WOC separately~~ (v1.2 said this wrongly; the v1 ladder only varied feed). **Coupon v2 now tests it directly:** ladder E runs his shallow-wide strategy in the same pocket as ladders A–D. [NYC]
- The 278Z and 274Z are single-flute ZrN tools. Geometry from [C3D-T]:
  - 278Z: D 0.250, LOC 0.75, OAL 2.5.
  - 274Z: D 0.125, LOC 0.50, OAL 1.5.

## 3. Recipe at 16,000 RPM (dial 1). Conservative → target

Start each new operation at the conservative value. Move to the target only after the matching ladder or coupon result is logged.

| Op | Level | Feed | DOC | WOC | Math | h_eff | MRR | W | lbf |
|---|---|---|---|---|---|---|---|---|---|
| 1/4" 278Z adaptive | cons | **30** | 0.125 | 0.030 (12 %) | 0.00187×1×16000 = 30; TF 0.65 | 0.00122 | 0.112 | 25 | 1.1 |
| | target | **50** | 0.1875 | 0.030 | 0.00313×1×16000 = 50; TF 0.65 | 0.00203 | 0.281 | 63 | 2.7 |
| 1/4" wall finish | cons | 35 | full | 0.010 | 0.00219×16000; TF 0.392 | 0.00086 | — | — | — |
| | target | 45 | full | 0.010 | 0.00281×16000; TF 0.392 | 0.00110 | — | — | — |
| 1/4" floor finish | cons | 20 | 0.005 | 0.100 | 0.00125×16000; TF 0.98 | 0.00122 | — | — | — |
| | target | 30 | 0.005 | 0.100 | 0.00187×16000 | 0.00184 | — | — | — |
| 1/4" full slot | cons | 16 | 0.020 | 0.250 | 0.0010×16000; TF 1 | 0.0010 | 0.080 | 18 | 0.8 |
| | target | 22 | 0.035 | 0.250 | 0.00137×16000 | 0.00137 | 0.193 | 43 | 1.8 |
| 1/4" face rough | cons | 24 | 0.020 | 0.100 (40 %) | 0.0015×16000; TF 0.98 | 0.00147 | 0.048 | 11 | 0.5 |
| | target | 40 | 0.020 | 0.125 | 0.0025×16000; TF 1.0 | 0.0025 | 0.100 | 22 | 0.9 |
| 1/4" face finish | cons/target | 24/30 | 0.005 | 0.100 | as above | 0.0015/0.0018 | — | — | — |
| 1/8" 274Z adaptive | cons | 18 | 0.0625 | 0.0125 (10 %) | 0.00112×16000; TF 0.60 | 0.00067 | 0.014 | 3 | 0.3 |
| | target | 26 | 0.125 | 0.015 | 0.00162×16000; TF 0.65 | 0.00106 | 0.049 | 11 | 0.9 |
| 1/8" wall finish | cons/target | 20/26 | full | 0.005 | TF 0.392 | 0.0005/0.00064 | — | — | — |
| 1/8" floor finish | cons/target | 12/16 | 0.005 | 0.050 | TF 0.98 | 0.00073/0.00098 | — | — | — |
| 1/8" slot / helical bore | cons | 10 | 0.010 pitch | full | 0.000625×16000 | 0.00063 | — | — | — |
| | target | 13 | 0.0156 pitch | full | 0.00081×16000 | 0.00081 | — | — | — |
| ~~3/8" 3FL surfacing~~ (**dropped**: no 3/8" DWP611 collet) | cons | 48 | 0.020 | 0.19 (51 %) | 0.0010×3×16000 = 48 | 0.0010 | 0.182 | 41 | 1.1 |
| | target | 72 | 0.025 | 0.225 | 0.0015×3×16000 = 72 | 0.0015 | 0.405 | 90 | 2.5 |

Where these values come from
- 1/4" adaptive cons/target:
  - The h_eff of 0.0012–0.0020 brackets the [C3D-V] 201Z adaptive (0.0012) and the [NYC] deep adaptive (0.0015).
  - DOC 0.125–0.1875 is ½–¾ D. It is kept shallower than [NYC]'s 1×D because belts plus a 1.0" stickout chatter. [J]
- Slot chip loads sit at the [GB-M] minimum (0.001), plus 37 % for the target. [GB-M] + [J]
- 1/8" values are about 0.6× the 1/4" h_eff (deflection ∝ L³/D⁴). They stay above the 0.0005 minimum. [GB-M] + [J]
- 3/8" 3-flute line: **dropped (v1.2).**
  - The DWP611 takes fixed-size collets, 1/4" as supplied. A 3/8" shank won't fit, and I couldn't confirm that a 3/8" collet exists for it. [J]
  - Kept for reference only. Its chip load matches [C3D-V] 201Z at 1 thou per tooth.

**Ramps.** Helical everywhere. Ramp angle 2°, helix Ø 0.15 (1/4" tool) and 0.09 (1/8" tool). Ramp feed 50 % of cut feed. No straight plunges except the drill. [J], consistent with [GB-M]

**Plunge.** 5 ipm vertical, used only for V-bit spotting. All other holes are helical. [J]

**Coolant.**
- Air blast always [GB-M], [NYC].
- WD-40 mist only for finishing passes and deep slots. ZrN coating plus 6061 is fine dry with air. [GB-M], [J]
- Clean the MDF afterwards; WD-40 swells it. [J]
- Put a dust sock or filter over the router's air intake. Aluminum chips are conductive and get pulled into the motor. [RC]

**Stickout.** As short as the deepest feature allows.
- 278Z: 1.00" set in the CAM. The NC check shows 0.38–0.51" is enough for Op2. **Use 0.75" for all Op2 files.** That gives (1.0/0.75)³ = 2.4× less deflection. [NC], [J]
- 274Z: 0.75". **OP1_02 needs 1.00"** because it drills 0.40" into the MDF through the 0.5" blank. [NC]

## 4. Trochoidal / adaptive guidance

1. Use adaptive for anything wider than 1.5×D. Keep the optimal load at 10–12 % of D. Use **stock contours or an island** so the tool cuts only the channel it needs. [J], [NYC]
   - Note from this job: the v1 cutout adaptive was given the part outline as its pocket and cleared the inside of the part. The NC check caught it. Always check the toolpath footprint. [NC]
   - **Second note (v1.3):** a 2D adaptive on a pocket floor with an **open edge** (the v1 ladder notches were open at the part's front edge) treats that edge as air. It cleared from the outside in, with the tool centre 0.095" outside every notch wall (0.22" of tool edge into the part), and plunged straight in where the plate was still solid. Use closed pockets, or give the adaptive a stock contour that matches the real remaining stock. Check every op's footprint with `analysis/nc_op_extents.py`. [NC]
2. Use full-depth adaptive (DOC = part thickness) only once the ladder passes at 0.1875. Until then, use multiple depths. [J]
3. Leave 0.010 radial and 0.005 axial. Finish walls in one full-depth spring-free pass at 0.010 WOC (TF 0.392). [J]
4. Size slots and channels at **≥ 1.5×D** (0.375 for the 1/4" tool) so adaptive can trochoid. A 1×D slot forces full engagement (TF 1.0). [J], [GB-M]
5. Pause or stop at the first sign of chip welding: a shiny smear in the corners or a squeal. Add air, raise the feed (a thicker chip), or reduce DOC. **Don't slow down.** [GB-M], [NYC]
6. **Rest machining (v1.5).**
   - Fusion's 2D ops (contour, pocket, face, bore) don't see the stock left by earlier ops. Each one cuts as if the metal is solid from its own top height down.
   - 2D adaptive's "rest machining" only means "what a larger tool left"; it uses a tool diameter, not the stock model. Only 3D strategies offer "Source: previous operations". [Fusion API parameter list]
   - So:
     - (a) Set each 2D op's **top height** to the surface that is really there, e.g. the faced top.
     - (b) Start finishing-op ramps just above the floor.
     - (c) Use a **3D adaptive with rest from previous operations** for cutout channels and other areas that earlier ops partly cleared.
   - **Set the 3D adaptive's levels to land on its bottom:** top height = the real top, and max stepdown = depth ÷ n. Otherwise Fusion adds a thin extra level at the bottom. On the mini coupon that was a 0.008 level costing 18 min. [NC]
   - **Order holes so that no op's top height sits below uncut stock.** A bore's descent to its top is a non-cutting move, so the parent hole (e.g. a c'bore) must be cut first, or the bore's top height set to the stock top. The Personal post writes that move as G1 at feed, so only Fusion Simulate or `analysis/nc_plunge_check.py` will catch it. [NC]
   - **A contour "roughing" ring is a full-width slot** (TF 1.0) on its first pass at every level. Use it only at the full-slot line in §3, or replace it with adaptive. [NC], [J]

## 5. Facing

| Method | Area rate per pass | 8×5.5 blank, remove 0.050 (3 passes) | Notes |
|---|---|---|---|
| 1/4" 278Z, cons 24 ipm × 0.100 | theoretical 2.4 in²/min; **measured from NC 1.7 in²/min** [NC] | **~92 min** (OP1_01) | linking and pass extension cost about 30 % |
| 1/4" 278Z, target 40 ipm × 0.125 | 5.0 theoretical, about 3.5 expected [J] | ~40 min | |
| ~~3/8" 3FL~~ | — | — | dropped: no 3/8" collet for the DWP611 [J] |

**Fixture plate (22.835 × 11.989 finished, 274 in²)**

| Option | What it involves | Assessment |
|---|---|---|
| a) **MIC-6 / ATP-5 cast plate** | Flat within about 0.005 over the plate, from the cast-plate mill spec | **Recommended.** [J], [DS] (Dan used ATP-5 for the remade adapter plate) |
| b) Face 3/4" rolled plate down to 1/2" with the 1/4" tool | 0.25 removal = about 12 passes at 0.020 × 330 in² ÷ 3.5 in²/min | about 1,130 min per side ≈ **19 h**. Not sensible. The earlier "12.6 h" assumed 5 in²/min. [J] |
| c) Skim the MIC-6 in place with the 1/4" 278Z: one 0.005 pass at the target 30 ipm × 0.100 stepover, 274 in² per plate | 274 ÷ (30 × 0.100 × 0.7 efficiency) ≈ **2.2 h per plate** | **Do this after bolting the plates down**, so the top is coplanar with your gantry. A surfacing cutter would be faster but needs a 3/8" or larger shank. [J] |

[DS]: the original designer faced his plates with a flycutter on a manual mini mill, not on the Shapeoko.

**Facing side A only vs both sides.**
- Facing only side A, with side B left as rolled:
  - Rolled 6061 plate is typically flat to 0.004–0.010 per foot, and the clamp-down distorts that. The faced top then follows the bottom's twist when unclamped. [J]
  - This is acceptable for the motor spacer and motor mount.
- **Face both sides for the 3/8" carriage plates, the extrusion plates and the HDZ adapter.** Side B is the rail-block datum on the HDZ adapter. [J]

## 6. Hole making (v1.2: helical bore, no drill in the router)

**Why no drill in the router.**
- A carbide #7 stub drill has a 0.201" shank, the same as its cutting diameter, and the DWP611's 1/4" collet can't grip it.
- So every hole the CNC makes is **helically bored with the 1/8" 274Z**: `bore` op, helical, the 1/8" slot/bore line in §3.
- Holes too small for a helix (M3 tap drill 2.5 mm, M4 tap drill 3.3 mm; both under 2 × 1/8" tool plus room for a helix) are **V-spotted on the CNC and drilled on the drill press.** [J]

**Grid hole, Ø0.2015 (1/4-20 tap drill) × 0.51 deep, 1/8" tool.** Math:
- Helix path diameter = 0.2015 − 0.125 = 0.0765. Circumference = π × 0.0765 = **0.240 in per turn**.
- Radial engagement is a full slot (TF 1.0), so h_eff = f_z.

| Level | Feed | Pitch | Turns (0.61 incl. 0.10 entry) | Helix length | Cut time | Links* | **Per hole** | **430 holes** |
|---|---|---|---|---|---|---|---|---|
| cons | 10 ipm (0.000625 × 1 × 16000) | 0.010 | 61 | 14.7 in | 1.47 min | 0.20 min | **1.7 min** | **12.1 h** |
| target | 13 ipm (0.00081 × 1 × 16000) | 0.0156 | 39 | 9.4 in | 0.72 min | 0.15 min | **0.9 min** | **6.3 h** |

\*Links: about 2 in of retract, traverse and approach per hole, run at cutting feed because the Fusion Personal post slows rapids to the cut feed.

**Making it practical** [J]
- It runs unattended. Split each plate into 3–4 NC files of about 110–145 holes each (1.5–3 h) so a broken tool or a long day doesn't cost a whole plate.
- Use the target values only after the coupon's `OP2_04` bores come out clean at 10 ipm. Then try a single 13 ipm / 0.0156-pitch test hole.
- Air blast is mandatory. The hole is 0.5 deep, which equals the 274Z's 0.50 flute length, so chips must clear upward.
- Expect to use about 1–2 274Z per plate. Watch for a rising pitch in the sound or burrs on the exit side, and change the tool then.
- One roughing pass only. A tap drill doesn't need a finish pass: ±0.002 on diameter is fine for tapping.

**Correction (v1.5): edge feed in a helical bore.**
- Fusion's feed is the **tool-centre** feed. In a hole of diameter D cut by a tool of diameter d, the tool's edge travels D / (D − d) times faster than its centre.
- That ratio is the standard circular-interpolation correction (e.g. Sandvik Coromant's "internal circular milling" formula: v_f,centre = v_f,edge × (D − d) / D). I didn't fetch it for this project, so treat the citation as [J].
- So the chip at the edge is larger than the table's "h_eff = f_z" says.
- Each turn only deepens the hole by the pitch (0.010), so the power stays tiny: MRR = π/4 · D² · pitch · turns/min. [J], math below.

| Hole (274Z, centre feed 10 ipm, pitch 0.010) | D | Path Ø (D − 0.125) | Edge factor D/(D − d) | Edge feed | Edge chip (÷ 16000) | MRR in³/min | W (MRR ÷ 3.34 × 745.7) |
|---|---|---|---|---|---|---|---|
| Grid 1/4-20 tap drill | 0.2015 | 0.0765 | 2.63 | 26.3 ipm | 0.00165 | 0.0133 | 3.0 |
| Ø4.3 | 0.1693 | 0.0443 | 3.82 | 38.2 ipm | 0.00239 | 0.0162 | 3.6 |
| Ø5.3 | 0.2087 | 0.0837 | 2.49 | 24.9 ipm | 0.00156 | 0.0130 | 2.9 |
| Ø6.4 | 0.2520 | 0.1270 | 1.98 | 19.8 ipm | 0.00124 | 0.0125 | 2.8 |
| Ø8 | 0.3150 | 0.1900 | 1.66 | 16.6 ipm | 0.00104 | 0.0131 | 2.9 |

- Every edge chip is at or above the 0.001 minimum, so "make chips, not dust" is met. Every power figure is under 4 W. [J]
- What changes: **don't** raise the centre feed of small holes (Ø4.3) on the assumption that the chip is only 0.00063. It is already 0.0024.
- For a new hole size, choose the centre feed from the edge chip you want: centre feed = edge chip × 16000 × (D − d) / D.
- The MINI coupon's bore results (pin gauge, finish) are the check on this.

| Method | Per hole | 430-hole plate | Verdict |
|---|---|---|---|
| **1/8" 274Z helical bore** | 0.9–1.7 min | **6.3–12.1 h, unattended** | **Chosen (v1.2)** |
| V-spot on CNC + #7 HSS jobber on the drill press | about 25 s by hand | 15 min CNC + about 3 h by hand | Backup if the helix is too slow or breaks tools |
| ~~Carbide #7 stub drill in the router~~ | — | — | Not possible: 0.201" shank, 1/4" collet |

**V-bit spot.** 90°, 5 ipm plunge, 0.060 deep (Ø0.120 spot, smaller than the drill so it centres the point). [J]

## 7. Tapping plan (counts from the STEP files; see parts_plan.md)

| Thread | Count | Tap drill: cut tap | Tap drill: form tap | Recommendation |
|---|---|---|---|---|
| M3 | 6 | 2.5 | 2.8 | spiral point by hand [J] |
| M4 | 41 | 3.3 | 3.7 | **form tap** (stronger in 6061, no chips) [J] |
| M5 | 24, of which 12 are blind edge holes in the carriage plates | 4.2 | 4.6 | **Spiral-flute cut tap with Ø4.2 for the 12 edge holes.** A form tap displaces metal, and the walls are only 0.105" thick per side. Form tap elsewhere. [J] |
| M8 | 6 | 6.8 | 7.4 | spiral point [J] |
| M6 (stiffener rails) | 18 blind, 1.0 deep | 5.0 | 5.5 | **Cut tap.** The rail CAD shows Ø0.266 (clearance size), so drill 5.0 instead. Wall to the rail side is 0.077". [J] |
| 1/4-20 (fixture grid) | **860** (430 per plate, verified from `Shapeoko_3_Inch.step`) | #7 = 0.201 | 0.228 (5.8 mm) | **Cut tap (spiral point) in MIC-6.** Cast plate has low elongation and form taps tend to tear it. [J] |

**Method and time.**
- Use a drill press with a spring-loaded tap guide, or a hand tapping arm. Tapping fluid is required for forming. [J]
- Through holes with a spiral-point tap in a tapping arm take about 20–30 s each. 860 holes ≈ **6–7 h**, so plan it over several sessions. [J]
- Do not tap on the Shapeoko. Grbl has no rigid tapping and the router can't reverse. [J]

## 8. Flatness, tram and acceptance targets

| Check | Target | Tool |
|---|---|---|
| Tram (router perpendicular to bed) | ≤ 0.002 over a 4" circle sweep, both X and Y | dial indicator on a sweep arm [J] |
| Faced thickness, 3/8" parts | 0.375 ± 0.002 at 9 points (3×3 grid) | 0–1" micrometer |
| Flatness of faced side | ≤ 0.002 TIR when unclamped, plate on a granite or glass reference | feeler gauge or indicator [J] |
| Step between facing passes | ≤ 0.0005 (fingernail test plus indicator) | [J] |
| Hole position (coupon grid) | ± 0.003 relative to the dowel | calipers across the hole pairs |
| Bore size | Ø ±0.001 for 8 mm bearing and counterbore, ±0.003 for clearance holes | pin gauges [J] |
| Groove in Y extrusion plate | measured carriage-plate thickness + 0.0005 to 0.0015 | [J] |
| Steps/mm | ≤ 0.002 error over 5" in X and Y | coupon grid holes 4.0" apart in X, 2.5" apart in Y; adjust $100/$101 by actual/expected [J] |

## 9.0 Baseline procedure: MINI coupon v3 (files `nc/MINI3_*`, ≈ 119 min)

**Why a mini coupon.** v2 tested every gap in the sources. Most of those tests are diagnostics you only need if the baseline shows a problem. The mini coupon keeps the tests that set the numbers the parts depend on, on a 5.0 × 3.75 × 3/8 blank: 7.0 in³, about 0.7 lb, against 2.1 lb for v2. [J]

**Setup.**
- **Workholding:** painter's tape on the MDF and on the plate, CA glue between them, pressed for about 1 min. No clamps.
- **WCS:** X0 Y0 at the front-left plate corner, Z0 on the raw top.
- **One tool change (T1 → T2), after file 1, while the top is still raw.** Re-zero Z for T2 anywhere on the raw top away from the holes.
  - Never re-zero after facing. M-01a pre-faces everything right of X 0.165 and behind Y 0.15 by 0.010.
  - Zeroing there sets Z 0.010 low, and the cutout would go through the 0.010 onion skin.
  - v1.4 said X 0.25, which was wrong. [NC]
- **Plate thickness:** mic it. If it isn't 0.375, set `stock_thk` in Fusion and re-post.

**Before file 1: machine check** (the details are `parts_plan.md` §8 step 1):
1. **Fasteners, V-wheels and belts.** [RC], [NYC]
   - Snug the gantry and carriage fasteners.
   - Each V-wheel should turn by hand with slight drag and have no play. If a wheel spins freely or rocks, adjust its eccentric nut.
   - Tension the X/Y belts and the Z belt.
2. **Tram ≤ 0.002 over a 4" circle sweep, both X and Y** (§8 table), then square the gantry. [NYC], [J]
3. **Tach the router at dial 1:** about 16,000 RPM. Every feed on the coupon assumes it. [C3D-V], [J]
4. **Chip and air prep.** [RC], [NYC]
   - Dust sock or filter on the router's air intake (§3 Coolant).
   - Air blast aimed at the cutter.
   - Home the machine; every file uses G28.
5. Dry-run file 1 one inch above the plate. [NYC]

**Collet pull-out check, after every file.** [C3D-V] #10, [J]
- **Setting a tool:**
  - Set the stickout to 0.75 with calipers.
  - Tighten the collet with **both wrenches**.
  - Draw a paint or Sharpie line across the shank and the collet nut.
- **After each file:**
  - Check that the line is unbroken and re-measure the stickout.
  - **Before file 4 (the cutout), any change of 0.002 or more means stop.** Re-seat the tool and re-zero Z on a spot you know the height of: the raw strip at X 0.06, Y 1.9 (the plate top, Z0), or the boss top (Z −0.015). If you zero on the boss top, set Z to −0.015, not 0.
- **Why:** a tool that creeps out of the collet cuts deeper than programmed. The only margin under the cutout is the 0.010 onion skin.
- Log the stickout for each file in the `notes` column of `dialin_log.csv`.

| # | File | Tool | Est. min [NC] | What it sets |
|---|---|---|---|---|
| 1 | MINI3_01_bores_T1_274Z | 274Z, 0.75 | 13 | Helical-bore fit on the raw plate, all from Z0: 8 mm c'bore first (to its floor), then Ø4.3, 5.3, 6.4, 8 thru |
| 2 | MINI3_02_face_T2_278Z | 278Z, 0.75 stickout | 32 | Facing stepover: F1 50 % (left half) vs F2 20 % (right half), both 24 ipm, DOC 0.005 after a 0.010 pre-face |
| 3 | MINI3_03_mill_T2_278Z | 278Z (same tool) | 23 | Adaptive feed: open notches A 30 ipm and B 50 ipm (DOC 0.125, WOC 0.030), and E 48 ipm shallow-wide (DOC 0.030, WOC 0.230). Wall finish and deflection on a 0.750 boss in a 1.500 recess |
| 4 | MINI3_04_cutout_T2_278Z | 278Z, 0.75 | 51 | Cutout rough: 3D adaptive, rest from previous ops, 30 ipm = 0.00187 × 1 × 16000, load 0.030 (r = 0.12 → TF = 2√(0.12 × 0.88) = 0.65 → h_eff 0.00122), 3 even levels ≈ 0.118. Finish wall 35 ipm, 0.010. Both stop 0.010 above the tape (onion skin) |

Feed math is the same as §9.1:
- A: h_eff 0.00122, 25 W.
- B: 0.00203, 42 W.
- E: 0.0030 × 1 × 16000 = 48 ipm. With r = 0.92 there is no chip thinning. 0.331 in³/min, 74 W, 3.1 lbf.

**Open notches without gouging.** Each notch is cut by an adaptive whose boundary is the notch's closed sketch profile. That profile runs 0.10 past the part's front edge. The posted tool centre stays exactly 0.125 inside the side and back walls, and reaches 0.025 past the front edge. [NC]

**Log and decide** (`dialin_log.csv`):
1. After file 2 (face): mic 6 points. Compare F1 and F2 finish and the step at their border.
   - If F1 shows no measurable scallop, use 50 % for all facing; it's 2.5× faster than 20 %.
2. After file 3 (mill): rate sound (1–5), chips, and wall and floor finish for A, B and E.
   - Adaptive target = B if it's clean, otherwise A.
   - If E is as clean as B or better, use shallow-wide on open areas.
   - Boss: (measured − 0.750) / 2 = deflection plus runout. Enter it as the wall-finish correction.
3. Bores (file 1): pin-gauge them after file 4, once the part is released (or right after file 1, before facing). If they're undersize, add the error to the bore stock-to-leave.
4. After file 4 (cutout): release the part (heat gun, or acetone on the tape edge), then knife or file the 0.010 skin. Measure 4.000 × 2.750.
5. Only if something is off (chatter, ridges, poor floor), run the v2 diagnostics below, or just their features.

**Not on the mini coupon:**
- Steps/mm, tram and hole position: check them with a cut in MDF.
- Tapping: test on any offcut on the drill press.
- Engraving and chamfer: mark with a Sharpie and deburr by hand.

## 9. Optional diagnostics: coupon v2, one-sided (files `nc/V2_*`)

**Setup.**
- Raw 3/8" plate, 9.0 × 6.5. **Mic it first.** If it isn't 0.375, set `stock_thk` in the Fusion design and re-post.
- Long edge along machine X. Hold it with 4 low edge clamps at X 1.5–2.5 and 6.5–7.5 on the front and back edges. The clamps must be no taller than the plate.
- WCS: X0 Y0 at the front-left plate corner, Z0 at the top of the raw plate.
- **Re-zero Z after every tool change on the left or right margin (around X 0.3, Y 3.25).** That area is never faced. Everything else ends 0.015 lower.

**Run order.** There are three tool changes: T2 → T1 → T3 → T2.

| # | File | Tool, stickout | Est. min [NC] |
|---|---|---|---|
| 1 | V2_01_face_T2_278Z | 278Z, 0.75 | 70 |
| 2 | V2_02_mill_T2_278Z | 278Z (same tool) | 64 |
| 3 | V2_03_bores_G_T1_274Z | 274Z, 0.75 | 29 |
| 4 | V2_04_spot_V90 | V90 | 1 |
| 5 | V2_05_engrave_chamfer_V90 | V90 (same tool) | 9 |
| 6 | V2_06a_cutout_rough_T2_278Z | 278Z | 118 |
| 7 | V2_06b_cutout_finish_tabs_T2_278Z | 278Z (same tool) | 1 |
| | **Total** | | **≈ 292** (v1 flip coupon: 475) |

### 9.1 What each v2 test feature runs (16,000 RPM, 1 flute; math as in §1)

| Feature | Feed | DOC | WOC | f_z = F/(1×16000) | TF | h_eff | MRR in³/min | W | lbf | Source | Est. min |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Pre-face, whole top | 24 | 0.010 | 0.100 (40 %) | 0.00150 | 0.98 | 0.00147 | 0.024 | 5 | 0.2 | §3 face rough | 20 |
| F0 general / **F1** | 24 | 0.005 | 0.125 (50 %), one-way climb, X | 0.00150 | 1.00 | 0.00150 | 0.015 | 3 | 0.1 | §3 face finish cons | 25 / 3 |
| **F2** | 24 | 0.005 | 0.050 (20 %), one-way climb | 0.00150 | 0.80 | 0.00120 | 0.006 | 1 | 0.1 | §3 fine stepover | 7 |
| **F3** | 24 | 0.005 | 0.125, **zigzag** (climb + conventional) | 0.00150 | 1.00 | 0.00150 | 0.015 | 3 | 0.1 | [NYC] conventional tip | 1 |
| **F4** | 24 | 4 × 0.00125 | 0.125, passes at 0°, 90°, 45°, 135° | 0.00150 | 1.00 | 0.00150 | — | — | — | [RC] 4-direction final pass | 14 |
| Ladder A / B / C / D | 30 / 37 / 44 / 50 | 0.125 | 0.030 (12 %) | 0.00187 … 0.00313 | 0.65 | 0.00122 … 0.00203 | 0.113 … 0.188 | 25 … 42 | 1.1 … 1.8 | §3 cons → target | 5.0 / 4.3 / 3.9 / 3.6 |
| **Ladder E** | **48** | **0.030** | **0.230 (92 %)** | 0.00300 | 1.00 (r > 0.5, no thinning) | **0.00300** | 0.331 | 74 | **3.1** | [NYC] shallow-wide at 16k | 4.2 |
| Slot test | 30 | 0.10 | 0.030 | 0.00187 | 0.65 | 0.00122 | — | — | — | §3 | 2.5 |
| **K1** groove | 16 | **0.015** | 0.25 full slot | 0.00100 | 1.00 | 0.00100 | 0.060 | 13 | 0.6 | [C3D-V] contour DOC, §3 slot | 6.8 |
| **K2** groove | 20 | **0.030** | 0.25 full slot | 0.00125 | 1.00 | 0.00125 | 0.150 | 33 | 1.4 | the cutout-rough recipe | 2.8 |
| **G** pocket (274Z) | 18 | 0.0625 | 0.0125 (10 %) | 0.001125 | 0.60 | 0.00068 | 0.014 | 3 | 0.3 | §3 1/8" cons; [C3D-V] 102Z | 11.5 |

How the less obvious entries are worked out:
- Ladder E MRR = 0.030 × 0.230 × 48 = 0.331.
- Its power is 0.331 / 3.34 = 0.099 hp, which is 74 W.
- Its force is (74 × 84.5 / 16000) / 0.125 = 3.1 lbf. That is the highest radial load on the coupon and the only line over 3 lbf. Its axial load is the lowest, because the DOC is only 0.030. [J]
- Ladders A–D and E clear the same 1.0 × 0.70 × 0.25 pocket. Their times and finishes compare directly.
- The time estimate does **not** favour E in a pocket this small: 4.2 min, against 3.6 for D. Judge E on sound, chatter marks and wall and floor finish. Its rate advantage shows up on big open areas. [NC], [J]

### 9.2 Procedure and what to log
1. Tram, then square the gantry, then tighten belts. Tach the router at dial 1. Paint-mark each tool shank at the collet nut, and check the mark after every file. [C3D-V] pull-out
2. **V2_01 face.** Afterwards:
   - Mic the 7 edge points in the log block (a 0–1" mic only reaches about 1" in from an edge).
   - In each F zone, log finish by fingernail (1–5), any visible step between passes (indicator, ≤ 0.0005 target), and the edge steps F1|F2|F3|F4.
   - **F3:** ridges that alternate between climb and conventional passes mean deflection or tram. Re-tram if they exceed 0.0005.
   - **F4 vs F1:** if F4 is measurably flatter or smoother, the deflection [RC] described is present. Use a 2-direction final pass on parts that need it.
   - **F2 vs F1:** the scallop difference tells you whether 20 % stepover is worth 2.3× the time.
3. **V2_02 mill.**
   - Ladders A–E: log sound (1–5), chips, wall Ra and floor Ra.
   - K1 and K2: log sound, wall finish and time. If K2 is as clean as K1, keep DOC 0.030 for the cutout. If not, use 0.015 (cutout time about ×2).
   - Boss and pocket: measure them. The error ÷ 2 is the deflection plus runout.
4. **V2_03 bores + G.** Time the file and pin-gauge each hole. Check that pocket G is 0.750 × 0.700.
5. **V2_04 spot, V2_05 engrave/chamfer.** Drill and tap the spotted holes on the drill press as a hand test.
6. **V2_06a then V2_06b** (same tool, resume at the M0). Snap the tabs. Measure 7.000 × 5.000. Measure the grid hole spacing for steps/mm: 4.000 in X, 2.500 in Y.
7. Decide:
   - 1/4" adaptive target = the highest clean ladder step.
   - If E is the cleanest, use shallow-wide (0.030 DOC, ≥ 50 % WOC, 48 ipm) for open areas and facing-like roughing.
   - Facing stepover and direction from F1–F4.

## 9a. Coupon v1 procedure (SUPERSEDED: kept for the record, do not run the v1 files)

~~9. Dial-in procedure (run the coupon, files in nc/)~~

1. Tram, then square the gantry, then tighten belts. Check the router RPM at dial 1 with a tach.
2. **OP1** (raw 8×5.5×0.5, side B up):
   - Edge clamps at X 1.5–2.5 and 5.5–6.5.
   - Z0 is the top of the stock.
   - Run OP1_01 (face). Then run OP1_02 (holes) with the 274Z at **1.00" stickout**. OP1_02 drills the dowel holes into the spoilboard.
   - Do not move the spoilboard afterwards.
3. **OP2**:
   - Flip the part front-to-back. Press the dowels in. Round hole goes on the left pin, slot on the right. Fit 4 screws.
   - XY zero on the centre of the left dowel. **Z0 on the spoilboard.**
4. Run OP2_01a.
   - **Mic the thickness at 9 points.** It should read 0.380.
   - If it's off, edit the Z0 offset by the difference before running 01b. That edit is how you calibrate the absolute-Z facing.
5. Run OP2_01b and mic again for the 0.375 target. Log the two halves:
   - F1: 50 % stepover.
   - F2: 20 % stepover.
   - Compare the scallop and step between the halves.
6. Spot (V90). **Skip `OP2_03_drill_no7`**: moved to `nc/do_not_run/`, because the #7 drill's shank doesn't fit the 1/4" collet.
   - The 4 spotted #7 positions can be drilled on the drill press as a hand test.
   - Then run the bores (`OP2_04`): **time the whole file** and pin-gauge each hole. The Ø5.3 hole is the closest stand-in for the 1/4-20 grid hole.
7. Ladder A–D (30/37/44/50 ipm). Listen and log:
   - Sound: 1 = chatter, 5 = smooth.
   - Chip colour and shape.
   - Wall finish Ra by feel or comparator.
   - The highest clean step becomes your adaptive target.
8. Slot test, then boss and pocket. Measure the 1.000 boss and pocket. The error divided by 2 is the effective tool deflection plus runout. Enter it as the wall-finish stock-to-leave correction.
9. Cutout:
   - Run `OP2_06a_cutout_rough`, then `OP2_06b_cutout_finish_tabs`. Same tool; just resume at the M0.
   - **Never run the `DO_NOT_RUN_*` files** (in `nc/do_not_run/`). See `nc/README.md`.
10. Engrave and chamfer. Measure the grid hole spacing to check steps/mm.
11. Write every measurement into `dialin_log.csv`.
12. Then update this file:
    - If ladder step N was clean, set the 1/4" adaptive cons value to N and the target to N+1.
    - If a facing half left a step over 0.0005, keep the 20 % stepover.
    - If bores come out undersize, add the error to the wall-finish radial offset.

## 10. Updating the tool library and time estimates from `dialin_log.csv`

**Tool library "Shapeoko_Al"** (Fusion Manage, then Tool Library, then Local; JSON copy in `cad/Shapeoko_Al_tools_v1.json`)
1. **278Z "Adaptive" preset:**
   - Set feed to the highest ladder step that scored sound ≥ 4 with a clean wall and no welded chips.
   - Keep DOC 0.125 and WOC 0.030.
   - If step D (50 ipm) was clean, run a second ladder at DOC 0.1875.
2. **Finish presets:**
   - Take the boss and pocket error: (measured − 1.000)/2.
     - If the boss is oversize, add that to the wall-finish *stock to leave* as a **negative** radial offset.
     - Alternatively, enable the OP2-08s spring pass.
   - If the bores are undersize by the same amount, the cause is deflection, not CAM.
3. **Facing preset:**
   - If F2 (20 % stepover) shows no step and F1 (50 %) does, keep the 20 % stepover for finishing.
   - If neither shows a step, use 50 %. It's 2.5× faster.
4. **1/8" helical bore preset:**
   - If the `OP2_04` bores were clean (no squeal, no welded chips in the hole, size within 0.001), raise the preset to the target: 13 ipm at 0.0156 pitch.
   - If the holes came out undersize or tapered, the tool is deflecting. Keep 10 ipm at 0.010 pitch, or add a 0.0005 radial finish.
5. Save the library as **Shapeoko_Al_v2**, and save a new JSON copy as `cad/Shapeoko_Al_tools_v2.json`. Never overwrite v1.

**Time estimates in `parts_plan.md` §2 / §8**
- **Facing rate (in²/min per pass)** = blank area × passes ÷ `actual_time` of OP1-01.
  - Predicted: 1.7.
  - If the real value is higher, scale the facing hours in §8 down by the same ratio.
- **Per hole:**
  - 1/8" helical bores: OP2-04 time ÷ the 13 features. Scale by helix length to get the grid hole time, then × 430 per plate.
  - Then multiply by the hole counts for each part.
- **Adaptive rate (min per inch of path):** ladder time ÷ ladder path length. Path lengths come from `analysis/nc_report.json` (`feed_len_in`).
- **Machine factor:** actual ÷ estimated, per file, for all 10 files you run.
  - If it is consistently above 1.15, raise `ACCEL_ALLOW` in `analysis/nc_tools.py`.
  - Machine acceleration matters most on short adaptive segments.

## 11. Fusion MCP — what it can do here

- **Read**: API docs, licensing (Personal), screenshot, document search/open/recent, projects, active command.
- **Execute**:
  - Python scripts using the full `adsk.core`, `adsk.fusion` and `adsk.cam` API, including CAM setups, toolpath generation and post.
  - Document open, close and save.
  - Purchase, editImage, generatePowerpoint, previewImage.
- **Update**: undo and redo.
- **Not possible**:
  - Simulation and collision checking cannot be scripted. The Simulate command must be run manually; `analysis/nc_tools.py` approximates it.
  - A script cannot run while a command dialog (such as Simulate) is open.
- **Personal licence limits**:
  - One tool per NC file; the post adds an M0 manual tool change at the start.
  - Rapids are posted as feed moves.
  - Carbide 3D (Grbl) post.
