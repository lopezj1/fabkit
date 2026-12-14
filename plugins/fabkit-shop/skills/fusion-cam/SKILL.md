---
name: fusion-cam
description: CAM a 6061 aluminum part for the Shapeoko 3 XXL in Autodesk Fusion through the Fusion MCP connection - set up stock and WCS, pick tools and feeds from the shop's aluminum recipe (kb/processes/aluminum, spec aluminum.toml), build adaptive, finish, facing and helical-bore toolpaths with the Fusion API, post with the Carbide 3D (Grbl) post, then gate every posted file with gcode-review. Use when someone wants toolpaths or G-code for an aluminum plate part from a Fusion design.
argument-hint: "[Fusion document or part name]"
---

# fusion-cam: aluminum parts in Fusion, then the gate

Builds CAM in the user's open Fusion document with Python run through the Fusion MCP, using
only the shop's aluminum numbers, and hands every posted file to **gcode-review**. Part: $ARGUMENTS

## 0. Preconditions

- **The Fusion MCP is connected** (its tools are listed in this session and Fusion is running
  with the add-in). If it isn't, stop and say so: this skill can still plan the operations and
  feeds, but not build them.
- **Read the shop data first** (the user's fabkit checkout if the project is one, else the
  plugin's snapshot under `${CLAUDE_PLUGIN_ROOT}`, which has the same `kb/` and `spec/`):
  - `kb/processes/aluminum/README.md`: status, the reconciled corrections (collets C4, tool
    numbers C5, dial 1 C1) and the `do_not_run/` lessons.
  - `kb/processes/aluminum/recipe.md` §3–§6 (feeds, adaptive rules, facing, helical bores),
    §11 (what the Fusion MCP can and can't do).
  - `spec/machines/shapeoko3_xxl/aluminum.toml`: the numbers (`[ops.*]`, `[cam]`, `[holes]`),
    in inches and ipm. `shop.toml`: collets, stickout, tool numbers, `[excluded.*]` tools.
  - `kb/processes/aluminum/fusion/README.md` and `coupon_cam_mini_v3.py`: the working pattern
    (stages, helpers, fixes) that the coupon was built with.
- **The coupon comes first.** `kb/logs/dialin_log.csv` empty means the feeds are unproven:
  use the `cons` lines only, and tell the user a real part before the dial-in coupon is a risk.

## 1. Plan with the user (before touching Fusion)

Agree on, and write down in the reply:

- Stock (size, thickness), workholding (tape + CA, clamps, fixture plate) and **WCS**: the
  coupon convention is X0 Y0 at the blank's front-left corner, Z0 at the top of the raw plate.
- Tools: 278Z (1/4in 1FL) for facing, adaptive, finishing and cutout; 274Z (1/8in 1FL, **1/8in
  collet**) for small bores and features; V90 for spotting and engraving. Nothing from
  `shop.toml` `[excluded.*]` (no #7 stub drill, no 3/8in cutter). Stickout from `shop.toml`.
- Operation order: bores first on the raw plate when a tool change can be saved, then face,
  adaptive, finish, cutout with an onion skin (`[cam] onion_skin_in`). Holes are helical bores,
  never drilled in the router; taps are by hand (`[tapping.*]`).
- One tool per NC file: Fusion Personal posts each file with an M0 tool change at the start.

## 2. Build the CAM through the Fusion MCP

Use the MCP's script tool with the `adsk.core` / `adsk.fusion` / `adsk.cam` API, in small
stages the user can inspect (setup → tools → operations → generate → post), as the coupon
scripts do. Rules that came out of the coupon (each one cost a bad file):

- Feeds, DOC, WOC, ramp (`[cam] ramp_ipm`, `helix_d_in`, `ramp_angle_deg`), plunge and stock
  to leave come from `aluminum.toml`, never Fusion's defaults or the library presets (C10).
- Adaptive: optimal load `[cam] adaptive_optimal_load_frac` × D; channels ≥ `min_channel_width_x_d`
  × D; DOC within `max_doc_x_d` × D. Use rest machining so the cutout never runs a full slot.
- Contain toolpaths: closed chains or machining boundaries so an op can't wander outside its
  pocket or cut on the wrong side of a contour; open notches need a closed chain past the edge.
- Every bore op's top height = stock top, and a counterbore is bored before the hole under it.
  A top height "from hole top" makes a non-cutting descent through solid metal.
- Top heights after facing = the faced surface, not the raw top. Helix starts just above the
  floor, not at stock top, on finishing passes.
- Save the document after a `saveAs` before building CAM in it; selections are lost otherwise.
- Tool numbers in the posted file: use the `spec/` numbers (274, 278, 301) where the library
  allows it, and say which numbers the file carries (C5).

Generate, then post with the **Carbide 3D (Grbl)** post, in inches, to a folder the user picks
(outside the repo: posted G-code is not committed).

## 3. Check before anything runs

1. Ask the user to run **Fusion Simulate with the holder** on each setup (it can't be scripted)
   and report collisions or "rapid move into stock".
2. Run the **gcode-review** skill on all posted files **in run order** with the stock size,
   so the plunge check follows the remaining material across files.
3. Any **do not run** finding goes back to step 2; never hand-edit posted G-code.
4. Give the user the run sheet: file order, tool, collet, stickout, dial (16 500 rpm on dial 1
   by the chart; feeds assume 16 000, C1), workholding and the time estimate.

## Don't

- Don't overwrite `Shapeoko_Al_tools_v1.json` or the kb scripts; a new library version is
  `_v2` after the coupon.
- Don't commit `.f3d`, posted `.nc` or Fusion parameter dumps (see the aluminum README,
  "Kept out of git").
- Don't raise a feed above the `cons` line until its coupon result is logged.
