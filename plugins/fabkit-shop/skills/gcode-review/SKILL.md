---
name: gcode-review
description: Review any CNC G-code file (.nc, .gcode, .tap) for the Shapeoko 3 XXL before it goes to the machine - runs the fabkit G-code gate (`fab verify`) and explains each finding - travel and soft limits, safe Z, codes Carbide Motion rejects, units, spindle dial, tool changes, plunges into remaining stock (including rapids posted as G1 by Fusion Personal), time estimate. Use for G-code from fabkit, Fusion 360 or Carbide Create, or when someone asks "is this safe to run", "check my toolpath", "review this .nc".
argument-hint: "<file.nc> [more files in run order]"
---

# gcode-review: one gate before the machine

Every `.nc` goes through `fab verify` before it runs, whatever made it (fabkit's post, Fusion,
Carbide Create). This skill runs the gate, then explains the findings in shop terms and says
plainly whether the file is fit to run. It never edits the G-code.

Files to review: $ARGUMENTS

## 1. Collect the inputs

- **Files, in run order.** A job split per tool (fabkit's BitSetter jobs, Fusion Personal's
  one-tool-per-file posts, the coupon `MINI3_*` files) must be checked together and in the
  order they run: the plunge check follows the stock that is left from file to file. Ask for
  the order if the names don't make it obvious.
- **Machine:** `shapeoko3_xxl` unless the user says otherwise (`spec/machines/`).
- **Stock** (size and top Z, or Z zero at the stock bottom as Carbide Create's edge-lit jobs
  do), if the gate asks for it and the file or the user doesn't say.

## 2. Run the gate

`fab` reads `spec/` relative to the current folder, so run it from a fabkit checkout:

- In a fabkit checkout (the project has `spec/machines/` and `packages/fabcore/`):
  `uv run fab verify …`
- Otherwise, run it in the user's fabkit checkout with absolute file paths:
  `cd "<checkout>" && uv run fab verify …`. Ask where the checkout is, or offer to clone
  `github.com/lopezj1/fabkit` and run `uv sync`. The plugin carries the shop data
  (`${CLAUDE_PLUGIN_ROOT}/kb/`, `${CLAUDE_PLUGIN_ROOT}/spec/`) but not the `fab` code.

Read `fab verify --help` first and use the flags it lists; the gate's interface is
`fab verify <file.nc> … [--machine shapeoko3_xxl] [--stock …]` (feature #140), and it writes a
JSON report, a Markdown summary and a toolpath preview PNG. Show the preview image to the user
when it exists.

**If `fab verify` can't run** (no checkout, or one from before #140), say so and fall back,
clearly labelled as a partial check. `<root>` is the checkout, or `${CLAUDE_PLUGIN_ROOT}`
without one (the analysis scripts are part of the plugin's kb snapshot):

- plunge into stock: `python -I "<root>/kb/processes/aluminum/analysis/nc_plunge_check.py" [--top=Z] FILE …`
  (files in run order). It takes the tool radius from a Fusion `(T<n> D=…)` header comment
  and stock top at Z0 (or `--top`), in the file's units; files without that header (fabkit
  posts, Carbide Create) can't use it;
- per-op extents and chain side for Fusion files: `nc_op_extents.py`, `nc_offset_check.py` in
  the same folder (usage in its `README.md`);
- forbidden codes by reading the file against `spec/machines/shapeoko3_xxl/machine.toml`
  `[controller]` and `post.toml`.

## 3. Explain the findings

Lead with the verdict: **OK to run**, **run after a manual check** or **do not run**. Then one
line per finding: where (file, line or op comment, X/Y/Z), what, why it matters on this
machine, and what to change in CAM. Group repeats.

How to weigh them:

| Finding | Weight | Why |
|---|---|---|
| Straight-down move ending in remaining material, rapid or G1 | **do not run** | Fusion Personal posts rapids as G1 at feed; a plunge into stock breaks a 1/8in tool. The `do_not_run/` record in `kb/processes/aluminum/README.md` is full of these. |
| Outside travel / soft limits, below the spoilboard | **do not run** | `machine.toml` `[travel]` |
| A code outside `machine.toml` `[controller] supported` (G80–G83 canned cycles, G10/G92, G54–G59 …) | **do not run** | Carbide Motion rejects or ignores them; drilling must be expanded into pecks, work offsets come from the controller's zero. |
| Mixed or unexpected units (G20 vs G21) | manual check | Fusion aluminum jobs post in inches; fabkit posts in mm. Both are fine if consistent. |
| Arc endpoint precision | manual check | GRBL error 33 on unsnapped arcs. |
| Spindle speed vs router dial | note | The DWP611 is set by hand: give the dial from `machine.toml` `spindle.dial_rpm` (dial 1 = 16 500 by the chart; aluminum feeds assume 16 000, conflict C1 in `kb/README.md`). |
| Tool change (`M6 Tn`) | note | Carbide Motion prompts and runs the BitSetter; name the tool from `tools.toml` / `shop.toml` and its collet and stickout (`shop.toml`). |
| Feeds above the shop's numbers for that tool and material | manual check | Compare with `aluminum.toml` / `feeds.toml` through the `shop-kb` skill. |
| Time estimate | note | Report it; the coupon budget is in `kb/processes/aluminum/recipe.md` §9.0. |

Anything the gate can't see still needs a person: workholding clearance, clamps in the path,
Fusion Simulate with the holder (it can't be scripted).

## Don't

- Don't modify, re-post or "fix" the G-code here; changes go back to CAM (or `fab make`).
- Don't call a file safe when a check was skipped or failed to run: say which checks ran.
- Don't paste whole G-code files back to the user; quote the offending lines only.
