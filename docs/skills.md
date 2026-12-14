# Claude Code skills

The fabkit repo is also a Claude Code plugin, `fabkit`, and its own marketplace. The skills
are thin: they ask what they need, run the `fab` CLI, read the report it writes and handle the
judgement calls with you. The numbers come from the repo's knowledge base (`kb/`) and data
(`spec/`), never from the model's general knowledge.

| Skill | Use it for | Runs |
|---|---|---|
| `shop-kb` | Machining questions: feeds for a material and tool, dial and rpm, collets, stickout, the aluminum recipe, the dial-in coupon, tapping, acceptance checks, the printer | reads `kb/` and `spec/` |
| `gcode-review` | Any `.nc` before it goes to the Shapeoko, from fabkit, Fusion or Carbide Create | `fab verify` (#140) |
| `lure-design` | A new lure or variant: weight, sink rate, size, material, hardware; print or carve it | `fab lure profile/build/check`, `fab make` |
| `fusion-cam` | Toolpaths and G-code for a 6061 plate part in Autodesk Fusion | Fusion MCP, then `gcode-review` |
| `cnc-engrave-cutout` | Line art to an engraved, cut-out piece (edge-lit acrylic night light): drag-engrave lines plus a cutout with a base nub | VectorCraft MCP, `scripts/svg_pt_to_cc.py`, `scripts/svg_engrave_optimize.py` |
| `layered-sign` | A stacked, layered wooden sign from flat-color art: size, number of layers, inlays, one cut file per layer | VectorCraft MCP, `scripts/svg_pt_to_cc.py` |

Claude picks a skill from what you ask ("what feed for the 278Z adaptive in 6061?", "is
MINI3_01.nc safe to run?"). You can also call one directly: `/fabkit:gcode-review path\to\job.nc`.

## Install

In Claude Code (CLI, desktop or IDE):

```
/plugin marketplace add lopezj1/fabkit
/plugin install fabkit@fabkit
```

Update later with `/plugin marketplace update fabkit`. A collaborator who only asks `shop-kb`
questions needs nothing else.

The skills that run `fab` (`gcode-review`, `lure-design`) need [uv](https://docs.astral.sh/uv/)
and a fabkit checkout:

```
git clone https://github.com/lopezj1/fabkit
cd fabkit
uv sync
```

Open Claude Code in that folder. `fab` reads `spec/` and writes `builds/` relative to the
current folder, so the skills run it from the checkout; `gcode-review` can fall back to the
plugin's own copy (`${CLAUDE_PLUGIN_ROOT}`) for a quick check of a file anywhere.

`fusion-cam` also needs Autodesk Fusion running with its MCP add-in connected to Claude Code.
Without it, the skill plans the operations and feeds but can't build them.

`cnc-engrave-cutout` and `layered-sign` need VectorCraft running with its MCP server connected to Claude Code, and
Python 3 for the SVG scripts they run after export.

### What gets installed

A marketplace install clones the repo into Claude Code's plugin cache, so the plugin is
everything tracked in git: `kb/`, `spec/`, `skills/` and the code. Gitignored output
(`builds/`, `web/node_modules/`, `web/dist/`, `uploads/`, `.venv/`) is never part of it, and
the skills don't need any of it. The skills read the plugin copy only when the current project
isn't a fabkit checkout; in a checkout they use its (possibly newer) files.

## The skills

### shop-kb

Starts at `kb/README.md` (index and the reconciled conflicts C1–C13), then the page for the
topic and the `spec/` key behind it. Answers give the number with its units as `spec/` stores
them (the feed tables are in inches and ipm), the file and key it came from, and what it rests
on (`cons` vs `target`, unverified values, open owner items such as the untached dial 1). If
the kb has no answer it says so and offers a labelled estimate from
`kb/processes/feeds_and_speeds.md`. It never edits `kb/` or `spec/`.

### gcode-review

Runs `fab verify` on one file or several **in run order** (the plunge check follows the stock
left from file to file, which matters for per-tool jobs and Fusion Personal's one-tool posts)
and gives a verdict: OK to run, run after a manual check, or do not run. Each finding comes
with where it is, why it matters on this machine (Carbide Motion's code set, travel, rapids
posted as G1, the hand-set router dial) and what to change in CAM. It never edits G-code. If
the checkout predates `fab verify`, it says so and runs the older scripts in
`kb/processes/aluminum/analysis/` as a labelled partial check.

### lure-design

Today's lure workflow (see the [README](../README.md#lure-workflow)): settle the targets with
you, optionally trace a profile photo (`fab lure profile`, then check the debug overlay),
build (`fab lure build`, with `--set` for one-off changes), read `report.md` (verdict and DFM
first, then mass, sink across the hardware band, hang and trim), then `fab make --format print`
or `--format cnc`. CNC output goes through `gcode-review` before the machine.

### fusion-cam

Reads the aluminum pages and `aluminum.toml`, plans stock, WCS, tools (278Z, 274Z in the 1/8in
collet, V90) and operation order with you, then builds the setup and toolpaths in your open
Fusion document through the MCP in small stages, with the shop's feeds only and the rules the
dial-in coupon taught (bore top at stock top, contained adaptives, rest machining for the
cutout). It posts with the Carbide 3D (Grbl) post, asks you to run Fusion Simulate with the
holder, and hands every file to `gcode-review`. Until the coupon is logged in
`kb/logs/dialin_log.csv` it uses the conservative lines only.

### cnc-engrave-cutout

Asks for the end mill, the offset from the art, and the nub's width and height. It traces a
bitmap to single centre lines (or uses vector art as it is), isolates the subject, keeps the
engraving lines open for a diamond drag engraver, builds a silhouette, fits it to a 6in box,
offsets it by the art offset plus the bit's clearance, adds the nub for an edge-lit LED base
and cleans every inside corner for the bit. The export is converted to 96 units per inch for
Carbide Create, and `svg_engrave_optimize.py` joins touching line fragments and reorders them,
which cuts the retract-and-plunge count (one traced coloring page: 1,726 → 679 paths).

### layered-sign

Asks for the outline (circle, rectangle or the art's own edge), its size (outside diameter
for a circle), the number of stacked layers and the end mill. It traces the art by color in
VectorCraft, agrees the depth order of the tones with you and builds one piece per level as
the union of every tone at that depth or nearer, clipped to a true outline fitted inside the
traced edge. A tone that should sit flush beside a layer (a river between two hills) becomes
a capped inlay cut from the same board, inset 0.005in for a slip fit. Every piece is smoothed
by the bit radius plus 0.0125in: open then close where an inlay mates, close only for pieces
on top, which are also clipped to the piece below. Each rule is then proven with VectorCraft's
own pathfinder (a re-smoothed copy minus the piece is empty, the inlay and its neighbour don't
intersect). It exports the whole sign plus one SVG per layer, converted to 96 units per inch
for Carbide Create, and a `settings.txt` to rebuild it.

## For maintainers

- Layout: `.claude-plugin/plugin.json` (the plugin), `.claude-plugin/marketplace.json` (one
  entry, `"source": "./"`: the repo root), `skills/<name>/SKILL.md` (plus `scripts/` where a skill ships a helper).
- `tests/unit/test_plugin.py` checks the manifests, the skill frontmatter, and that every
  `kb/`, `spec/` and `docs/` path a skill names exists, so moving a kb page fails CI until the
  skill is updated. With the Claude Code CLI installed, `claude plugin validate .` is the full
  check.
- To try local changes before pushing: `/plugin marketplace add .` from the checkout, then
  install `fabkit@fabkit`; or `claude --plugin-dir .`.
- Keep the skills thin: logic belongs in `fab` commands, numbers in `spec/`, explanations in
  `kb/`. A skill says where to look and how to weigh what it finds.
