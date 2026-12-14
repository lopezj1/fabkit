# Claude Code skills

The fabkit repo is a Claude Code marketplace with two plugins, split by what each needs and who
it's for:

| Plugin | Skills | For | Needs |
|---|---|---|---|
| `vectorcraft-workflows` | `acrylic-engrave`, `layered-sign` | Anyone with a CNC router: nothing in it is tied to this shop | VectorCraft with its MCP server, Python 3 |
| `fabkit-shop` | `shop-kb`, `gcode-review`, `fusion-cam` | This shop (a Shapeoko 3 XXL and a Snapmaker U1): the numbers are its measured values, so they're wrong for another machine | A snapshot of `kb/` and `spec/` ships with it; `gcode-review` also needs a fabkit checkout, `fusion-cam` the Fusion MCP |

A third skill, `lure-design`, is a project skill in `.claude/skills/`: it drives the `fab lure`
code, so it only makes sense in a fabkit checkout, and Claude Code loads it whenever it runs in
one. It isn't in any plugin.

The skills are thin: they ask what they need, run a tool (the `fab` CLI, an MCP), read what it
writes and handle the judgement calls with you. The shop skills take their numbers from the
knowledge base (`kb/`) and data (`spec/`), never from the model's general knowledge.

| Skill | Use it for | Runs |
|---|---|---|
| `acrylic-engrave` | Line art to an engraved, cut-out piece (edge-lit acrylic night light): drag-engrave lines plus a cutout with a base nub | VectorCraft MCP, the plugin's `scripts/svg_pt_to_cc.py` and `scripts/svg_engrave_optimize.py` |
| `layered-sign` | A stacked, layered wooden sign from flat-color art: size, number of layers, inlays, one cut file per layer | VectorCraft MCP, the plugin's `scripts/svg_pt_to_cc.py` |
| `shop-kb` | Machining questions: feeds for a material and tool, dial and rpm, collets, stickout, the aluminum recipe, the dial-in coupon, tapping, acceptance checks, the printer | reads `kb/` and `spec/` |
| `gcode-review` | Any `.nc` before it goes to the Shapeoko, from fabkit, Fusion or Carbide Create | `fab verify` (#140) |
| `fusion-cam` | Toolpaths and G-code for a 6061 plate part in Autodesk Fusion | Fusion MCP, then `gcode-review` |
| `lure-design` (project skill) | A new lure or variant: weight, sink rate, size, material, hardware; print or carve it | `fab lure profile/build/check`, `fab make` |

Claude picks a skill from what you ask ("what feed for the 278Z adaptive in 6061?", "is
MINI3_01.nc safe to run?"). You can also call one directly, namespaced by its plugin:
`/fabkit-shop:gcode-review path\to\job.nc`, `/vectorcraft-workflows:layered-sign art.png`.

## Install

In Claude Code (CLI, desktop or IDE), add the marketplace once, then install the plugins you
want:

```
/plugin marketplace add lopezj1/fabkit
/plugin install vectorcraft-workflows@fabkit
/plugin install fabkit-shop@fabkit
```

Update later with `/plugin marketplace update fabkit`. Neither plugin sets a `version`, so an
update follows the latest commit.

`vectorcraft-workflows` needs VectorCraft running with its MCP server connected to Claude
Code, and Python 3 for the SVG scripts it runs after export. The exports are 96 units per inch,
which Carbide Create and any CAM that imports SVG at 96 DPI read at true size.

In `fabkit-shop`, `shop-kb` needs nothing else. `gcode-review` runs `fab`, which needs
[uv](https://docs.astral.sh/uv/) and a fabkit checkout:

```
git clone https://github.com/lopezj1/fabkit
cd fabkit
uv sync
```

`fab` reads `spec/` and writes `builds/` relative to the current folder, so open Claude Code in
that folder (that's also where `lure-design` is available). Without a checkout, `gcode-review`
falls back to the kb's analysis scripts as a labelled partial check. `fusion-cam` also needs
Autodesk Fusion running with its MCP add-in connected to Claude Code. Without it, the skill
plans the operations and feeds but can't build them.

### What gets installed

Claude Code clones the marketplace repo, then copies only each plugin's own folder into its
plugin cache. None of the monorepo (`packages/`, `web/`, `tests/`, `docker/`) reaches either
plugin.

- `vectorcraft-workflows`: its manifest, two `SKILL.md` files and two scripts.
- `fabkit-shop`: its manifest, three `SKILL.md` files, and `kb/` and `spec/`. In the repo those
  two are symlinks to the root folders; Claude Code copies a symlink's target into the cache
  when it points elsewhere in the same marketplace, so the installed plugin has a snapshot of
  both (about 1.2 MB). In a fabkit checkout the skills read the checkout's files instead, which
  may be newer.

**Windows:** the symlinks need git to check out symlinks (Developer Mode on, `core.symlinks`
true; Git for Windows asks at install). Without them the clone holds two small text files
instead, the installed `fabkit-shop` has no kb snapshot, and its skills only work inside a
checkout. `vectorcraft-workflows` has no symlinks and isn't affected.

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

### lure-design (project skill)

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

### acrylic-engrave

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

- Layout:
  - `.claude-plugin/marketplace.json`: the marketplace, one entry per plugin with a
    `./plugins/<name>` source. The repo root is not a plugin.
  - `plugins/<name>/.claude-plugin/plugin.json`, `plugins/<name>/skills/<skill>/SKILL.md`, and
    `plugins/vectorcraft-workflows/scripts/` for the shared SVG scripts (skills call them as
    `${CLAUDE_PLUGIN_ROOT}/scripts/…`).
  - `plugins/fabkit-shop/kb` and `spec`: relative symlinks to `../../kb` and `../../spec`.
    Don't replace them with copies.
  - `.claude/skills/lure-design/SKILL.md`: the project skill.
- Where a new skill goes: if it works on any machine and needs no shop data, put it in a
  general plugin (`vectorcraft-workflows`, or a new one named after the tool it needs). If it
  reads this shop's numbers, put it in `fabkit-shop`. If it runs the `fab` code, make it a
  project skill. A general skill takes the machine and the bit from the user and never names
  `spec/` paths; the tests enforce that for `vectorcraft-workflows`.
- `tests/unit/test_plugin.py` checks the marketplace and manifests, the skill frontmatter, the
  symlinks, and that every path a skill names exists in what it can reach once installed: repo
  `kb/`, `spec/` and `docs/` paths for the shop skills, `${CLAUDE_PLUGIN_ROOT}/…` files for
  the plugin's own. Moving a kb page fails CI until the skill is updated. With the Claude Code
  CLI installed, `claude plugin validate .` is the full check.
- To try local changes before pushing: `/plugin marketplace add .` from the checkout (plugins
  then load in place, at every session start), or `claude --plugin-dir plugins/<name>`.
- Keep the skills thin: logic belongs in `fab` commands, numbers in `spec/`, explanations in
  `kb/`. A skill says where to look and how to weigh what it finds.
