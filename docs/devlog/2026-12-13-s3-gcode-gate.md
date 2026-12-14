# One G-code gate for every `.nc`

**Feature:** #140 (epic #136) · **Date:** 2026-12-13

Three tools write G-code for the Shapeoko: fabkit's own post, Fusion 360 (Personal licence)
and Carbide Create. Until now only fabkit's output was checked (`verify` inside `fab make`),
and the aluminum work had its own `nc_plunge_check.py`. `fab verify` is now one gate for all
of them.

```
uv run fab verify a.nc [b.nc …] [--machine shapeoko3_xxl] [--stock-top 0.125in]
                       [--tool 503=0.25in] [--strict-plunge] [--out DIR] [--json]
```

Files are one setup in run order. Exit 1 on any error. `--out` writes `report.json`,
`report.md` and `preview.png`.

## What changed

- **`fabcore.fab.router.gate`** wraps the existing `verify` (syntax, forbidden and unsupported
  codes from `post.toml`/`machine.toml`, rapids below safe Z, spindle off, travel, G53 limits,
  arc radii, runtime) and adds: units (G20/G21, mixed, unset), the source dialect, the stock
  (option, `(stockMin/stockMax)` header, or inferred from the Z zero), the router dial note for
  every S word (same quarter-step `rpm_to_dial` as the post's comment), tool changes (`M6 T<n>`
  and Carbide Create's `M0 ;T<n>`, both counted in the time estimate), the work area, and the
  plunge check.
- **`fabcore.fab.router.plunge`** is `nc_plunge_check.py` merged into fabcore. Material is a
  heightmap that every move below the stock top lowers, in order, across all files of the
  setup. A straight-down move ending below the material under the tool is a plunge into stock.
  New: a plunge is *deliberate* (allowed) when it is a feed move at ≤ 0.75 × the same tool's
  fastest other feed, or the tool only ever moves straight down (drilling). Fusion Personal
  writes rapids as `G1` at the high feed, so its non-cutting descents fail; Carbide Create's
  and fabkit's plunge-feed entries and V-bit spots pass. `--strict-plunge` restores the
  script's rule (every plunge into material is an error).
- **Carbide Create inches.** G20, Z zero at the stock bottom, `M0 ;T503` tool changes, no
  stock header. Without `--stock-top` the top is taken as the setup's highest horizontal cut,
  with a warning; unknown Carbide tool numbers get a 1 mm default and a `tool_unknown` warning
  (`--tool N=DIA`).
- **CI** runs `fab verify` over every file in `tests/golden/` (the split 3D setup as one run)
  after pytest; `tests/unit/test_gcode_gate.py` also gates them.
- Fixtures in `tests/fixtures/gcode_gate/`: Carbide Create edge-lit engrave/cutout/all excerpts
  (subsampled) and synthetic Fusion v2/v3 pairs.

![Gate preview of the synthetic Fusion v2 pair: the bore's G1 descent ends 5.4 mm inside solid](assets/2026-12-13-s3-gate-fusion-v2.png)

## Numbers

| Input | Result |
|---|---|
| 5 golden runs (3 post goldens, 3D single, 3D split) | pass, 0 warnings |
| Fusion synth v2 (bore before c'bore) | 1 error, line 11, 0.212 in into solid |
| Fusion synth v3 (c'bore first, 2 files) | pass; the bore file alone fails (material carries over) |
| Carbide Create edge-lit engrave + cutout (full files, 42 878 lines) | pass, 365 straight-down moves, 236 at plunge feed into material, 0 errors |
| Plunge pass on those files | 12.4 s with the per-sample disc stamping of `sim`, 2.7 s with an exact capsule sweep per move; whole gate ≈ 6.5 s |

## Gotchas

- `peck_drill.nc` failed the first rule (plunge feed vs the tool's fastest feed): a drill's
  only feed is its plunge. Hence the "only straight-down moves = drilling" exception.
- Carbide Create's files carry no stock thickness. The inferred top (highest cut) is the
  least material consistent with the file, so the check can't over-flag; pass the real
  thickness for a meaningful material model.
- The real Fusion coupon v2/v3 posts aren't in git or on this machine; the synthetic pair
  reproduces the v2 incident (same XY, same 0.212 in descent). Swap them in when available.
- Previews of the edge-lit files trace licensed art, so none is committed; the dev-log image is
  the synthetic Fusion pair.
