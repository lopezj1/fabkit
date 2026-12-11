# Coupon NC files — run order

> **In fabkit (#138):** imported from `shapeoko_params/nc/README.md`. The NC files it lists are not in git (generated; see [`README.md`](README.md#kept-out-of-git)). Correction: the 274Z has a 1/8in shank, so "all tools have 1/4in shanks" below is wrong (conflict C4); `spec/` numbers the tools 274/278/301 where these files say T1/T2/T3 (C5).

Nothing in this folder has been sent to the machine.

**Run first: the MINI baseline coupon, files `MINI3_*.nc`.** `V2_*.nc` are optional diagnostics. The v1 flip-coupon files (`OP1_*`, `OP2_*`) are superseded. Earlier READMEs are in `archive/`.

All files are posted by Fusion with the Carbide 3D (Grbl) post, in inches (G20). Each has a header written by `analysis/nc_tools.py` with the router dial, tool and stickout, setup and WCS, and estimated time. One tool per file; every file starts with `M0` (manual tool change). All tools have 1/4" shanks.

## MINI baseline coupon (`Al_DialIn_Coupon_Mini_v3`, files `MINI3_*`)

Superseded stamped files are in `do_not_run/`: `SUPERSEDED_miniv1_*` and `SUPERSEDED_miniv2_*`. The previous README is `archive/nc_README_v4.md`.

- **Stock:** raw 3/8" 6061 plate, 5.0 × 3.75. Mic it first. If it isn't 0.375, set `stock_thk` in Fusion and re-post.
- **Workholding:** painter's tape on the MDF and on the plate, CA glue between them. No clamps. The cutout leaves a **0.010 onion skin** and has no tabs.
- **WCS:** X0 Y0 at the front-left plate corner, Z0 at the top of the raw plate. Zero X, Y and Z with T1 (the BitZero works with the 1/8" tool).
- **One tool change**, after file 1.
  - The top is still raw at that point, so re-zero Z for T2 anywhere on the plate away from the holes. A BitZero on the front-left corner is fine.
  - **Don't re-zero Z after file 2.** The faced top is 0.010–0.015 lower, and zeroing there would cut through the 0.010 onion skin.

| # | File | Tool | Stickout | Est. min [NC] | What it sets |
|---|---|---|---|---|---|
| 1 | MINI3_01_bores_T1_274Z.nc | T1 1/8" 274Z | 0.75 | 13 | Helical bores on the raw plate, all starting at Z0: 8 mm c'bore first (to its floor), then 4.3 / 5.3 / 6.4 / 8 thru |
| — | **tool change: T2, re-zero Z on the raw top** | | | | |
| 2 | MINI3_02_face_T2_278Z.nc | T2 1/4" 278Z | 0.75 | 32 | Facing: F1 50 % left half vs F2 20 % right half |
| — | **stop: mic, log F1/F2 (same tool, no re-zero)** | | | | |
| 3 | MINI3_03_mill_T2_278Z.nc | T2 | 0.75 | 23 | Open notches A 30 / B 50 ipm (2 levels of 0.125), E 48 ipm shallow-wide; boss recess, wall and floor finish |
| 4 | MINI3_04_cutout_T2_278Z.nc | T2 | 0.75 | 51 | Cutout: 3D adaptive rough with rest material, then wall finish; both stop at the 0.010 onion skin |

Total ≈ 119 min. Source posts: `raw/coupon_mini3_post1/`. CAM script: `cad/scripts/coupon_cam_mini_v3.py`. Procedure and math: `aluminum_recipe.md` §9.0. Log: `dialin_log.csv`.

**What changed from Mini v2, and why**

| Mini v2 problem | Mini v3 fix | Check |
|---|---|---|
| Fusion Simulate showed "Rapid move into stock" in M-07. The Ø4.3 hole under the c'bore was bored **before** the c'bore. Its top height was "from hole top", which is the c'bore floor at Z −0.212, and the descent to that top is a non-cutting move. So the tool went straight down through 0.197 of solid metal. My "no G0 below stock top" check missed it: the Personal post writes that rapid as a G1 at feed. | The c'bore is bored first. Every bore starts at the stock top (Z0). | New `analysis/nc_plunge_check.py`: it follows the material through the files in run order and flags any straight-down move that ends inside material. On v2 it flags exactly that move (X4.0898 Y1.8414, down to −0.1995). On v3 it finds 0 across all 4 files. |
| Two tool changes: T2 → T1 → T2. | T1 bores run first, on the raw plate. | The T2 face and mill files are identical to v2. The cutout was regenerated (617 of 96,749 lines differ) and still passes the clearance check. |

**What changed from Mini v1 to v2, and why** (still true in v3; CAM `coupon_cam_mini_v2.py`)

| Mini v1 problem | Mini v2 fix | Effect [NC] |
|---|---|---|
| The cutout rough was a 2D contour. Its first ring was a full-width slot (TF 1.0) in every 0.030 level, and it re-cut the whole channel from Z0. It knew nothing about the facing or the notch mouths, which were already cut. | M-08 is a **3D adaptive with rest machining from all previous operations**: Fusion's in-process stock. It holds a constant 0.030 load, so there is no full-width slotting, and it skips air. Runs at 30 ipm with 3 even levels of about 0.118, from the pre-faced Z −0.010 to the skin. | Rough 67 → 49 min |
| M-06 floor finish ramped from Z0 to the floor (0.265 of helix in air). | The helix starts 0.010 above the floor. | M-06 1.3 → 0.9 min |
| The ladder and recess adaptives started at the raw top, Z0. The first level cut 0.015 of air, and ladders A and B ran 0.125 + 0.125 + 0.015. | Top height is the faced surface, Z −0.015. A and B now cut exactly 2 × 0.125. | File 2: 31 → 23 min |
| M-07's last hole, the 8 mm c'bore, went 0.005 **below the c'bore floor**: Z −0.217, against a floor at −0.212. That's a gouge. | The c'bore is its own bore op, with bottom = its floor (−0.212). | No gouge |
| Wrong re-zero spot: X 0.25 Y 1.9 is on the pre-faced area. | v2: X 0.06 Y 1.9. v3: re-zero only once, on the raw top, before facing. | Onion skin kept |

**Why rest machining didn't happen before:** Fusion's 2D ops (2D contour, 2D pocket, face, bore) don't read the stock left by earlier operations. They assume solid metal from their own top height down. 2D adaptive's "rest machining" only means "what a bigger tool left", and it uses a tool diameter, not the stock model. Only the 3D strategies, such as 3D adaptive, can use "Source: previous operations". [Fusion parameter list, read via the API]

**Checks** (`nc_tools.py`, `nc_op_extents.py`, plus a clearance check against the notched part outline):
- No collisions and no G0 moves below the stock top. Stickout needed is 0.43 at most.
- **Notches A, B and E:** the tool centre stays 0.125 inside the side and back walls and reaches 0.025 past the open front. They are the same as Mini v1.
- **Recess wall** −0.125 ✓. **Boss** +0.125 ✓.
- **Bores:** thru holes go to Z −0.380 (0.005 into the tape). The c'bore stops at −0.212 ✓.
- **Cutout rough (3D adaptive):**
  - Tool centre is at least 0.1334 from any part material, against 0.135 nominal (0.125 radius + 0.010 stock). The 0.0016 difference is chord tolerance.
  - It does enter the open notch mouths above their floors, but that's air.
  - Outer edge 0.365 from the part. Bottom −0.365.
- **Cutout finish:** +0.125 ✓. Entry is at +0.150, inside the cleared channel.
- **Not done:** Fusion Simulate with the holder.

## Coupon v2 setup (optional diagnostics)

- **Stock:** raw 3/8" 6061 plate, 9.0 × 6.5. Mic it first. If it isn't 0.375, set `stock_thk` in Fusion and re-post.
- **Workholding:** 4 low edge clamps on the front and back edges at X 1.5–2.5 and 6.5–7.5, no taller than the plate. At the end, 4 tabs hold the part.
- **WCS:** X0 Y0 at the front-left plate corner. Z0 at the top of the raw plate.
- **Re-zero Z after every tool change** on the left or right margin (about X 0.3, Y 3.25). That area is never faced; the part top ends at Z −0.015.

| # | File | Tool | Stickout | Est. min [NC] | What it tests |
|---|---|---|---|---|---|
| 1 | V2_01_face_T2_278Z.nc | T2 1/4" 278Z | 0.75 | 70 | Pre-face 0.010, then facing zones F1 50 % climb, F2 20 %, F3 zigzag, F4 4-direction |
| — | **stop: mic, log F1–F4** | | | | |
| 2 | V2_02_mill_T2_278Z.nc | T2 (same tool) | 0.75 | 64 | Ladder A–D (30/37/44/50 ipm), ladder E (shallow-wide 48 ipm), slot, grooves K1/K2, boss/pocket |
| 3 | V2_03_bores_G_T1_274Z.nc | T1 1/8" 274Z | 0.75 | 29 | Helical bores, grid, c'bore, 1/8" adaptive pocket G |
| 4 | V2_04_spot_V90.nc | T3 V90 | 0.75 | 1 | Spots for drill-press holes |
| 5 | V2_05_engrave_chamfer_V90.nc | T3 (same tool) | 0.75 | 9 | Labels, 0.015 edge chamfer |
| 6 | V2_06a_cutout_rough_T2_278Z.nc | T2 | 0.75 | 118 | Cutout rough (contour, DOC 0.030, 2 radial passes, 0.010 onion skin) |
| 7 | V2_06b_cutout_finish_tabs_T2_278Z.nc | T2 (same tool, resume) | 0.75 | 1 | Finish to 0.005 into the MDF, 4 tabs |

Total ≈ 292 min. Source posts: `raw/coupon2_post2/`. Settings, math and what to log are in `aluminum_recipe.md` §9, and the log is `dialin_log.csv`.

### Checks done on the v2 files
- **Fixture collisions** (flute and collet nut against the clamp boxes): none. **G0 moves below the stock top:** none.
- **Every op's XY extent** was checked with `analysis/nc_op_extents.py`:
  - Ladders A–E, slot, K1/K2, G, boss and pocket: the tool centre stays exactly one tool radius inside each wall.
  - Chamfer trace: on the part edge, 0.015 below the top. Engrave: 0.010 deep.
- **Chain sides** (`analysis/nc_offset_check.py`):
  - Cutout finish +0.125 outside ✓. Cutout rough +0.135 / +0.160 ✓; the tool edge stays within 0.285 of the part, and the channel is 0.375.
  - Recess wall −0.125 ✓. Boss +0.125 ✓. Pocket −0.125 ✓.
- **Stickout needed:** 0.43 maximum (bores and cutout), so 0.75 is fine for all files.
- **Not done:** Fusion Simulate with the holder. Do that before cutting (Simulate, Tool = Holder, Stop on collision).
- **Known issue, not re-posted:** `V2_06b` uses the default finish lead, which plunges at +0.200 off the part (tool edge 0.325), while the rough clears only to 0.285. Before running v2, set the M-09-style short lead (entry/exit distance and vertical radius 0) on V2-15 and re-post.

### v2 files that must not be run
- `raw/coupon2_post1/` is the first v2 post. Its ladders were open notches, and the 2D adaptive treated the open edge as air: the tool centre ran 0.095" outside every notch wall and plunged into solid plate. Kept only as a record; never stamped into `nc/`.

## Coupon v1 (flip coupon): superseded

- **Do not run** `OP2_05_mill_1-4`. It had the same open-notch ladder gouge and was moved to `do_not_run/DO_NOT_RUN_v6_OP2_05_mill_LADDERS_GOUGE_WALLS.nc`.
- The other `OP1_*` / `OP2_*` files are left as a record. The v1 coupon is replaced by v2.

`do_not_run/` keeps every faulty file found by the NC checks. The list and the root causes are in `archive/nc_README_v1.md`. Briefly:
- The v1 cutout adaptive pocketed the part.
- Several chain contours were on the wrong side.
- The #7 drill's shank doesn't fit the collet.
- The contour ramp was slow.
- The ladders gouged their walls.

**Root cause of the side errors.** Through the Fusion API, a chain selection's cut side comes from the direction of its first edge. Open pocket edges count as air for the 2D adaptive. Both are now checked from the posted NC on every post.
