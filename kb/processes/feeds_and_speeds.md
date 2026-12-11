# Feeds and speeds: the formulas

One place for the math behind `spec/machines/shapeoko3_xxl/feeds.toml` (wood, plastic) and `aluminum.toml` (6061). Code: `luregen.fab.router.feeds` today; `fabcore.feeds` after S2 (#139).

**Backs:** `feeds.toml` (`[chipload]`, `[doc_fraction]`, `[stepover_fraction]`, `[plunge_fraction]`, `[vbit]`, `[surfacing]`), `aluminum.toml` (`[chip]`, every `[ops.*]` line).

## Calculator formulas [CALC]

From the owner's calculator, <https://github.com/lopezj1/cnc-feeds-speeds-calculator> (`calculator.js` at cb0ad50), whose tables come from the Shapeoko A-to-Z feeds and speeds guide [GB-F]. Per mode (conservative | aggressive):

| Quantity | Formula | Table in `feeds.toml` |
|---|---|---|
| Feed (ipm) | chipload × flutes × rpm | `[chipload."<D in>"]` by material category |
| Depth of cut | doc_fraction × D (hard wood has its own row) | `[doc_fraction]` |
| Stepover | stepover_fraction × D | `[stepover_fraction]` |
| Plunge | plunge_fraction × feed | `[plunge_fraction]` |
| Chipload status | below / within / above the table's [min, max] at the actual feed and rpm | — |

- V-bits and surfacing cutters: chipload doesn't apply (cutting speed varies from tip to edge). The calculator gives fixed feed, DOC and plunge ranges: `[vbit.*]`, `[surfacing]`.
- The calculator's default speed is 18 000 rpm (`feeds.toml` `rpm.default`). Wood materials pick a DWP611 dial instead (`rpm.dial`), turned into rpm through `machine.toml` `spindle.dial_rpm`.
- The calculator has no metals. Aluminum uses the recipe math below.

## Chip thinning and the minimum chip [GB-F], [GB-M]

With radial engagement r = WOC / D below 0.5, the chip is thinner than the programmed chip load:

- Thinning factor TF = 2√(r(1 − r)); TF = 1 for r ≥ 0.5.
- Effective chip h_eff = f_z × TF; to hit a target chip, program f_z = h_target / TF.
- Rubbing floor: h_eff ≥ 0.001in for tools ≥ 1/4in, ≥ 0.0005in for tools ≤ 1/8in [GB-M] (`aluminum.toml` `chip.min_chip_in`; conflict C12 in [`../README.md`](../README.md)).

`tests/unit/test_spec_reconcile.py` applies this to every aluminum line.

## Load, power and force [GB-M]

- MRR = DOC × WOC × F (in³/min).
- Power P (hp) = MRR / K, with K = 3.34 in³/min/hp for 6061; W = hp × 745.7.
- Torque T = W × 84.5 / rpm (in·lbf); force F_c = T / tool radius.
- Keep F_c under the practical limit, `shop.toml` `limits.cutting_force_lbf` (18 lbf). On this machine deflection and chatter in belts and collet bind long before force or power [J].

## Helical boring: edge vs centre feed

CAM feeds are tool-centre feeds. Boring a hole of diameter D with a tool of diameter d, the edge moves D / (D − d) times faster than the centre, so the edge chip is larger than f_z. Choose the centre feed from the edge chip you want: centre feed = edge chip × rpm × (D − d) / D. Worked table: `aluminum/recipe.md` §6.

## Router speed

DWP611 dial → rpm: `machine.toml` `spindle.dial_rpm` (Carbide 3D chart: 16 500 … 27 000). Aluminum runs at dial 1; its feeds were computed at 16 000 (`aluminum.toml` `rpm.basis`, conflict C1). Changing the rpm without changing the feed changes the chip in proportion.
