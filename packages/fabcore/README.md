# fabcore

The machine-independent fabrication core of this workspace: everything a workflow needs to
go from a toolpath to checked, machine-ready G-code, without a CAD kernel. Workflows (the
lure in `packages/workflows/lure`, later edge-lit and layered signs) depend on it; it
depends on no workflow.

**Dependencies:** `numpy`, `scipy`, `pydantic`, `tomli-w`. Extra `plot` adds `matplotlib`
for `sim.save_png`. No build123d/OCP, OpenCV, shapely, trimesh or slicer.
`tests/unit/test_fabcore_isolation.py` imports every module and fails if a workflow or a
heavy library gets pulled in.

```
uv sync --no-group lure          # workspace with fabcore only (+ dev tools)
uv sync --package fabcore        # just this package and its dependencies
```

## Modules

| Module | What |
|---|---|
| `fabcore.config` | TOML `extends` layering (`load_layered`), `--set a.b=c` overrides (`apply_overrides`), path-key absolutizing, `ConfigError`; `catalog`: `find_spec_root`, `materials.toml`, `hardware/*.toml` |
| `fabcore.units` | g ↔ oz, `parse_duration` ("1h 2m 3s" → s) |
| `fabcore.progress` | `@@progress` / `@@result` lines for job runners (no-ops unless `FABKIT_PROGRESS=1`) |
| `fabcore.env` | `get("NAME")`: `$FABKIT_NAME`, falling back to the old `$LUREGEN_NAME` for one release (#137) |
| `fabcore.fab.gcode` | G-code tokenizer and modal interpreter (GRBL 1.1 subset): `parse`, `interpret` → `Motion`/`Dwell`/`ToolChange`/…, arc helpers |
| `fabcore.fab.router.ir` | the router toolpath IR (below) |
| `fabcore.fab.router.post_config` | `PostConfig` (post.toml), `MachineConfig` (machine.toml), `ToolLibrary` (tools.toml) |
| `fabcore.fab.router.post` | `post_program(Program, PostConfig, MachineConfig) → str` |
| `fabcore.fab.router.feeds` | feeds table, chip load, dial ↔ rpm |
| `fabcore.fab.router.verify` | static checks of a G-code file against the post and machine (`verify → Report`) |
| `fabcore.fab.router.sim` | heightmap cut simulation (`simulate`, `simulate_fast`), `compare` with a target |
| `fabcore.fab.router.plunge` | plunge-into-stock check: material followed through files in run order (`check_plunges`) |
| `fabcore.fab.router.gate` | the one G-code gate behind `fab verify` (`gate → GateReport`: JSON, Markdown, preview PNG) |
| `fabcore.fab.router.heightmap` | grids, z-buffer rasterization, drop-cutter dilations, sweep |
| `fabcore.fab.router.analyze` | reverse-engineer a post from sample G-code (`analyze`, `propose`) |
| `fabcore.viewer` | G-code → segments (`toolpath`) → the viewer binary format (`binfmt`, see `docs/viewer-binary-format.md`) |
| `fabcore.report.build_dir` | stamped build folders: `git_info`, `build_stamp`, `link_latest`, `resolve_build_dir` |

The old `luregen.*` paths of these modules (`luregen.fab.router.post`, `luregen.viewer.binfmt`,
`luregen.progress`, …) are import aliases of the same module objects, kept so existing code
and scripts keep working; new code imports `fabcore`.

## Contracts

### Router toolpath IR (`fabcore.fab.router.ir`)

What CAM produces and every post consumes. Pydantic models, `extra="forbid"`, JSON
round-trip (`Program.to_json` / `from_json` / `save` / `load`).

- **`Program`** = one setup = one G-code file: `design`, `setup: Setup`,
  `tools: dict[str, Tool]` (key = `tool.id`), ordered `operations: list[Operation]`.
- **`Setup`**: `stock_min`, `stock_max` (work coordinates, mm, min < max on every axis),
  human `zero` description, `safe_z` (> stock top).
- **`Tool`**: `id`, controller `number` (`M6 T<n>`), `shape` `flat|ball`, `diameter`,
  optional `corner_radius` (defaults flat 0, ball d/2).
- **`Operation`**: `name`, `tool` (key into `tools`), `rpm`, `moves`. The post emits a tool
  change / spindle start whenever tool or rpm differs from the previous operation.
- **Moves** (discriminated on `kind`), absolute work coordinates in mm, `None` = axis
  unchanged: `Rapid`, `Feed(f)`, `Arc(plane xy|zx|yz, c*, cw, f)` (helical allowed),
  `Drill(x, y, r_z, bottom_z, peck?, dwell_s)` (canned; the post expands it for
  controllers without G81–83), `Dwell(seconds)`, `Comment(text)`, `Pause(message)` (M0).

Units: mm, mm/min, rpm, seconds. Machine specifics (dialect, decimals, tool-change and
spindle templates, forbidden codes) live in `spec/` TOML read by `post_config`, never in
the IR.

### `StationTable` (lure workflow: `luregen.profile.table`)

The F1 → F2 contract of the lure: nose and tail tip points `(x, z)` plus N interior
stations `x, center_z, v_radius, half_width` (elliptical cross-sections), mm, lure
coordinates (x from the nose tip toward the tail, z up, y lateral and symmetric). CSV v1:
a `# luregen-stations v1` header with `units`, `nose`, `tail`, `source` comments, then
`x,center_z,v_radius,half_width` rows. It stays in the lure workflow; the shared image →
outline step is S5 (`intake`).

### `LureConfig` (lure workflow: `luregen.config.LureConfig`)

The lure's resolved config: `spec/designs/_common.toml` ← `family.toml` ← variant ←
`--set`, layered by `fabcore.config.load_layered` with the lure's path keys
(`profile.image`, `profile.top_image`, `profile.preset`), then validated and resolved
against `fabcore.config.catalog` (materials densities, hardware masses). A resolved config is
self-contained: every build writes `resolved.toml`, and it reloads without the catalogs
(`luregen.config.load_resolved`). Other workflows define their own config model on the same
loader.
