---
name: lure-design
description: Design, build and make a fishing lure with the fabkit lure workflow - side-profile photo to station table (`fab lure profile`), variant TOML to balanced CAD with a build report (`fab lure build`), DFM re-check (`fab lure check`), then print G-code for the Snapmaker U1 or CNC G-code for the Shapeoko (`fab make`). Use when someone wants a new glide bait or lure variant, to change a lure's weight, sink rate, size, material or hardware, or to print or carve one.
argument-hint: "[variant.toml | profile photo | build folder]"
---

# lure-design: today's lure workflow

The CLI does the work; this skill picks the inputs, runs the steps, reads the reports and
makes the judgement calls with the user. The first family is the two-section jointed **glide**.

Input: $ARGUMENTS

## 0. Where to run

`fab` reads `spec/` and writes `builds/` relative to the current folder, so it needs a fabkit
checkout as the working directory (a clone of `github.com/lopezj1/fabkit` with `uv sync`
done). If the current project isn't one (no `spec/designs/` and `packages/`), stop and ask
where the checkout is, or offer to clone it; don't build inside `${CLAUDE_PLUGIN_ROOT}`, which
is a read-only plugin cache. Run every command as `uv run fab …` from the checkout's root.
`uv run fab lure --help` and `uv run fab make --help` list the current options.

## 1. Pick or make the variant

- Variants are `spec/designs/glide/variants/*.toml`; each `extends` `../family.toml`, which
  layers on `spec/designs/_common.toml`. Read the family file for the knobs and their
  descriptions before changing anything.
- One-off changes go on the command line: `--set size.target_weight_oz=1.5`,
  `--set buoyancy.target_sink=suspend`, `--set process.method=cnc`. Use a new variant file
  (copy the nearest one, rename `name`) only for a design the user wants to keep.
- Settle with the user before building: target weight, sink behaviour (float / suspend /
  slow-sink, salt water), print or CNC (`process.method`), body material, rigging and hardware
  (ids in `spec/hardware/*.toml`), and whether there's a TPU tail fin.

## 2. Profile from a photo (optional)

```
uv run fab lure profile side.jpg -o profile.csv --scale paper [--paper letter|a4|<W>x<H>] [--nose right]
```

Check `profile_debug.png` (written next to the CSV) with the user before using it: the traced
outline must follow the body, not the shadow or the hooks. Photo tips (paper on a darker
surface, shot from directly above, ≥ 1 m away) are in the repo `README.md` under "Profile
photos". Point the variant at the result in its `[profile]` table: `source = "preset"` with
`preset = "<csv>"`, or `source = "image"` with `image = "<photo>"` to trace at build time.

## 3. Build and read the report

```
uv run fab lure build spec/designs/glide/variants/<variant>.toml [--set key=value …]
```

Output goes to `builds/glide/<variant>/<stamp>/` with a `latest` link. Read `report.md`
(and `report.json` for exact values) and tell the user, in this order:

1. **Verdict and DFM**: the report's "Verdict" line and any DFM errors or warnings. An error
   means don't make it yet. Explain each in plain words.
2. **Balance**: "Whole lure" mass (g and oz) against the target, the sink result across the
   hardware band ends ("Hardware band ends"), level hang, trim capacity left, and the
   solver's "Target feasibility" when it reports one.
3. **Sections and internals**: per-section mass and volume, joint, ballast and pockets.

Judgement calls belong to the user: trading length for weight, ballast vs wall thickness, a
sink target the hardware range can't meet. Offer one or two concrete `--set` changes and
rebuild; don't loop silently through many builds.

`uv run fab lure check builds/glide/<variant>/latest` re-runs the DFM rules on a build.

## 4. Make it

- Print (U1, OrcaSlicer): `uv run fab make builds/glide/<variant>/latest --format print [--parts fin]`
  Slicing needs the pinned OrcaSlicer; on Windows the portable zip is fetched on first use.
- CNC (Shapeoko): `uv run fab make builds/glide/<variant>/latest --format cnc`
  writes one `.nc` per tool, a setup sheet and a cut simulation. Then run the
  **gcode-review** skill on the `.nc` files **in run order** before anything goes to the
  machine.
- To look at the model and the toolpaths: `uv sync --group web && uv run fab serve`, then the
  browser at the printed address.

## Don't

- Don't edit `spec/hardware/`, `spec/materials.toml` or machine files to make a lure balance:
  those are measured shop data. Change the variant.
- Don't hand-edit files in `builds/`; rebuild.
- Don't commit build output or licensed character art.
