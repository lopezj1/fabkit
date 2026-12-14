---
name: shop-kb
description: Answer shop machining questions from the fabkit knowledge base (kb/) and its spec data (spec/) - feeds and speeds for a material and tool on the Shapeoko 3 XXL, the 6061 aluminum recipe, dial/rpm, collets, stickout, tool numbers, the dial-in coupon procedure, tapping, acceptance checks, printer (Snapmaker U1) settings. Use when someone asks "what feed for…", "which tool/dial…", "how do I run the coupon", or any question about the shop's machines, materials or processes.
---

# shop-kb: answer from the shop's knowledge base

Answer with the shop's own numbers, cited to the file they come from. Never answer a machine,
tool, feed or material number from general knowledge when the kb or `spec/` has one.

## Where the data is

Use the user's fabkit checkout when the current project is one (it has `kb/README.md` and
`spec/machines/`): it may be newer than the plugin. Otherwise read the plugin's copy, a
snapshot of the repo's `kb/` and `spec/` taken when the plugin was installed or updated:

- Knowledge base: `${CLAUDE_PLUGIN_ROOT}/kb/`
- Data: `${CLAUDE_PLUGIN_ROOT}/spec/`

Start at `kb/README.md`: its index says which page backs which `spec/` keys, and its
"Reconciled conflicts" table (C1–C13) records every number that had two values and which one
won. **When a page and `spec/` disagree, `spec/` wins.**

| Question about | Read first | Numbers in |
|---|---|---|
| The router: travel, limits, dial chart, collets | `kb/machines/shapeoko3_xxl.md` | `spec/machines/shapeoko3_xxl/machine.toml`, `shop.toml` |
| Tools (geometry, T numbers, shank) | `kb/machines/shapeoko3_xxl.md` | `spec/machines/shapeoko3_xxl/tools.toml`, `shop.toml` `[tools.*]`, `[excluded.*]` |
| Wood/plastic feeds, chipload, V-bits, surfacing | `kb/processes/feeds_and_speeds.md` | `spec/machines/shapeoko3_xxl/feeds.toml` |
| 6061 aluminum: feeds per op, ramps, helix, chip floor | `kb/processes/aluminum/recipe.md` (§3–§6) | `spec/machines/shapeoko3_xxl/aluminum.toml` |
| Dial-in coupon: run order, setup, checks | `kb/processes/aluminum/coupon_runbook.md`, `recipe.md` §9.0 | `aluminum.toml`, `shop.toml` `[stickout.*]` |
| Tapping, flatness, acceptance, time estimates | `kb/processes/aluminum/parts_plan.md`, `recipe.md` §7–§8 | `aluminum.toml` `[tapping.*]`, `[acceptance]`, `[estimates]` |
| Formulas (chip thinning, MRR, power, force) | `kb/processes/feeds_and_speeds.md` | `aluminum.toml` `[chip]` |
| Stock materials and densities | `kb/materials/README.md` | `spec/materials.toml` |
| G-code post rules (supported codes, arcs, units) | `spec/machines/shapeoko3_xxl/README.md` | `spec/machines/shapeoko3_xxl/post.toml`, `machine.toml` `[controller]` |
| The printer | `kb/machines/snapmaker_u1.md` | `spec/machines/snapmaker_u1/` |
| Where a claim came from | `kb/sources/README.md` (citation keys like [GB-M], [NYC]) | — |

Search rather than read everything: grep `kb/` and `spec/` for the tool (`278Z`, `274Z`, `V90`,
`flat_3.175`), the material (`6061`, `acrylic`, `MDF`) or the operation (`adaptive`, `helical`,
`face`).

## How to answer

1. Give the number with its units as `spec/` states them: `feeds.toml` and `aluminum.toml`
   are in inches and ipm (their `units = "inch"`), tools, machine and materials in mm. Give the
   metric equivalent next to an inch value when the user works in mm.
2. Cite the file and key, e.g. `spec/machines/shapeoko3_xxl/aluminum.toml` `[ops."278Z".adaptive]`.
3. Say what the number rests on when it matters: a `cons` (conservative) vs `target` line,
   `verified = false`, `below_min_chip = true`, or an open owner item (C1 dial 1 not tached,
   C4 collet set not confirmed). Aluminum feeds are computed at 16 000 rpm; the dial chart
   says 16 500 (C1).
4. If the kb has no answer, say so plainly, then offer a worked estimate with the formulas in
   `kb/processes/feeds_and_speeds.md`, labelled as an estimate, not shop data.
5. If a question implies running something (a file, a coupon), point to the procedure page and
   to the `gcode-review` skill for any `.nc`.

## Don't

- Don't edit `kb/` or `spec/` while answering. A wrong or missing number is a finding to report;
  changing it is a kb change with a provenance comment and a PR.
- Don't quote the out-of-git material (transcripts, vendor drawings): the kb has summaries and
  citation keys only.
