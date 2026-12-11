# Shapeoko 3 XXL

Carbide 3D Shapeoko 3 XXL: belt-driven X/Y, HDZ heavy-duty Z, BitSetter, DeWalt DWP611 trim router set by hand from its dial, Carbide Motion (GRBL 1.1 fork). Data: `spec/machines/shapeoko3_xxl/` (see its `README.md`).

| Topic | Value | `spec/` key | Source |
|---|---|---|---|
| Travel | 845 × 850 × 150 mm | `machine.toml` `[travel]` | GRBL $130–$132 |
| Rapids, acceleration | 15 000 / 15 000 / 1 300 mm/min; 1 000 / 1 000 / 100 mm/s² | `machine.toml` `rapid_mm_min`, `accel_mm_s2` | GRBL $110–$122 |
| Router dial → rpm | 16 500, 18 000, 19 800, 21 500, 24 200, 27 000 (dial 1–6) | `machine.toml` `spindle.dial_rpm` | Carbide 3D chart; dial 1 not yet tached (C1) |
| Collets | 1/8in and 1/4in (to confirm) | `shop.toml` `spindle.collets_mm` | C4 |
| Collet nut | Ø 22.1 mm (0.87in, approx.) | `shop.toml` `spindle.collet_nut_diameter_mm` | aluminum collision checks |
| Practical cutting force | 18 lbf | `shop.toml` `limits.cutting_force_lbf` | [NYC] (C8) |
| Tools | wood/plastic end mills T1–T5, T13; aluminum 274Z, 278Z; V90 | `tools.toml`, `shop.toml` `[tools.V90]` | owner's Fusion libraries, [C3D-T] (C5) |
| Stickout | 0.75in for the aluminum tools | `shop.toml` `[stickout.*]` | recipe §3, §9.0 (C6, C7) |
| Feeds: wood and plastic | calculator tables + owner presets | `feeds.toml` | [CALC], #27, #28 |
| Feeds: 6061 | recipe lines, conservative → target | `aluminum.toml` | `processes/aluminum/recipe.md` |
| Post / dialect | Carbide Motion: no G80–G83, no G10/G92, M6 Tn, mm | `post.toml` | `CLAUDE.md` pitfalls |
| Workholding | 1/2in spoilboard, edge clamps; aluminum: tape + CA on MDF | `machine.toml` `[workholding]`; `aluminum.toml` `cam.onion_skin_in` | #28; recipe §9.0 |

Before cutting aluminum, run the machine check in `processes/aluminum/recipe.md` §9.0 ("Before file 1"): fasteners and V-wheels, belts, tram ≤ 0.002in over a 4in sweep (`aluminum.toml` `acceptance.tram_in`), square the gantry, tach dial 1, dust sock and air blast.
