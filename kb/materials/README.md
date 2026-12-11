# Materials

Densities live in `spec/materials.toml` (g/cm³). Lure materials (water, plastics, resin, woods, ballast, hardware metals) are documented in that file's comments. Shop stock added in #138:

| Material | `spec/materials.toml` key | Density | Used for | Machining data |
|---|---|---|---|---|
| 6061-T6 aluminum plate | `"6061"` | 2.70 | linear-rail plates, fixture plates, jigs | `machines/shapeoko3_xxl/aluminum.toml`; [`../processes/aluminum/`](../processes/aluminum/README.md) |
| Cast acrylic (PMMA) | `cast_acrylic` | 1.19 | edge-lit signs (S6, #143) | none yet |
| Baltic birch plywood | `baltic_birch` | 0.68 (0.60–0.75) | layered signs (S8, #145), jigs | none yet |
| MDF | `mdf` | 0.75 (0.65–0.80) | spoilboard, calibration cuts | none yet |

- Densities are typical published values; weigh the stock when the mass matters.
- Their categories start with `stock_` so the lure editor's material lists don't offer them.
- 6061 machining constants (unit power K = 3.34 in³/min/hp, minimum chip) are in `aluminum.toml` `[chip]`.
- Cast tooling plate (MIC-6 / ATP-5) is recommended for the fixture plates (`processes/aluminum/parts_plan.md` §4) but has no entry: no density was sourced.
- Feeds for acrylic, plywood and MDF: `feeds.toml` has no mapping for them yet (the calculator's categories are soft plastic, soft wood and hard wood). Pick them with the workflows that cut them.
