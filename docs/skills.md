# Claude Code skills

The fabkit repo is a Claude Code marketplace with one plugin, `fabkit-shop`: the skills for
this shop (a Shapeoko 3 XXL and a Snapmaker U1). Its numbers are the shop's measured values, so
they're wrong for another machine. A snapshot of `kb/` and `spec/` ships with it;
`gcode-review` also needs a fabkit checkout, `fusion-cam` the Fusion MCP.

The general skills that turn artwork into cut files with VectorCraft (`acrylic-engrave`,
`layered-sign`) work on any router, so they're a separate plugin in their own repo:
[`lopezj1/art-to-cnc`](https://github.com/lopezj1/art-to-cnc).

A fourth skill, `lure-design`, is a project skill in `.claude/skills/`: it drives the `fab lure`
code, so it only makes sense in a fabkit checkout, and Claude Code loads it whenever it runs in
one. It isn't in any plugin.

The skills are thin: they ask what they need, run a tool (the `fab` CLI, an MCP), read what it
writes and handle the judgement calls with you. The shop skills take their numbers from the
knowledge base (`kb/`) and data (`spec/`), never from the model's general knowledge.

| Skill | Use it for | Runs |
|---|---|---|
| `shop-kb` | Machining questions: feeds for a material and tool, dial and rpm, collets, stickout, the aluminum recipe, the dial-in coupon, tapping, acceptance checks, the printer | reads `kb/` and `spec/` |
| `gcode-review` | Any `.nc` before it goes to the Shapeoko, from fabkit, Fusion or Carbide Create | `fab verify` (#140) |
| `fusion-cam` | Toolpaths and G-code for a 6061 plate part in Autodesk Fusion | Fusion MCP, then `gcode-review` |
| `lure-design` (project skill) | A new lure or variant: weight, sink rate, size, material, hardware; print or carve it | `fab lure profile/build/check`, `fab make` |

Claude picks a skill from what you ask ("what feed for the 278Z adaptive in 6061?", "is
MINI3_01.nc safe to run?"). You can also call one directly, namespaced by its plugin:
`/fabkit-shop:gcode-review path\to\job.nc`.

## Install

In Claude Code (CLI, desktop or IDE):

```
/plugin marketplace add lopezj1/fabkit
/plugin install fabkit-shop@fabkit
```

Update later with `/plugin marketplace update fabkit`. The plugin sets no `version`, so an
update follows the latest commit. For `art-to-cnc`, see its README.

`shop-kb` needs nothing else. `gcode-review` runs `fab`, which needs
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
plugin cache. None of the monorepo (`packages/`, `web/`, `tests/`, `docker/`) reaches the
plugin.

- `fabkit-shop`: its manifest, three `SKILL.md` files, and `kb/` and `spec/`. In the repo those
  two are symlinks to the root folders; Claude Code copies a symlink's target into the cache
  when it points elsewhere in the same marketplace, so the installed plugin has a snapshot of
  both (about 1.2 MB). In a fabkit checkout the skills read the checkout's files instead, which
  may be newer.

**Windows:** the symlinks need git to check out symlinks (Developer Mode on, `core.symlinks`
true; Git for Windows asks at install). Without them the clone holds two small text files
instead, the installed `fabkit-shop` has no kb snapshot, and its skills only work inside a
checkout.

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

## For maintainers

- Layout:
  - `.claude-plugin/marketplace.json`: the marketplace, one entry per plugin with a
    `./plugins/<name>` source. The repo root is not a plugin.
  - `plugins/<name>/.claude-plugin/plugin.json`, `plugins/<name>/skills/<skill>/SKILL.md`.
  - `plugins/fabkit-shop/kb` and `spec`: relative symlinks to `../../kb` and `../../spec`.
    Don't replace them with copies.
  - `.claude/skills/lure-design/SKILL.md`: the project skill.
- Where a new skill goes: if it works on any machine and needs no shop data, it belongs in a
  general plugin in its own repo, like `art-to-cnc`, where it takes the machine and the bit
  from the user. If it reads this shop's numbers, put it in `fabkit-shop`. If it runs the
  `fab` code, make it a project skill.
- `tests/unit/test_plugin.py` checks the marketplace and manifests, the skill frontmatter, the
  symlinks, and that every path a skill names exists in what it can reach once installed: repo
  `kb/`, `spec/` and `docs/` paths, and any `${CLAUDE_PLUGIN_ROOT}/…` file. Moving a kb page fails CI until the skill is updated. With the Claude Code
  CLI installed, `claude plugin validate .` is the full check.
- To try local changes before pushing: `/plugin marketplace add .` from the checkout (plugins
  then load in place, at every session start), or `claude --plugin-dir plugins/<name>`.
- Keep the skills thin: logic belongs in `fab` commands, numbers in `spec/`, explanations in
  `kb/`. A skill says where to look and how to weigh what it finds.
