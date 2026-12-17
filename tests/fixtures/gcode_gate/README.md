# G-code gate fixtures (#140)

| File | Source | Expected |
|---|---|---|
| `carbide_create_edge_lit_engrave.nc` | Carbide Create, edge-lit acrylic engrave (V-bit, `M0 ;T503`): the first two contours of a real file | pass |
| `carbide_create_edge_lit_cutout.nc` | Carbide Create cutout (`M0 ;T102`), three passes to Z0 (Z zero at the stock bottom), XY points subsampled 1:25 | pass |
| `carbide_create_edge_lit_all.nc` | Both in one file: engrave excerpt, `M0 ;T102` tool change, cutout subsampled | pass |
| `fusion_synth_v2_0{1,2}_*.nc` | Synthetic Fusion Personal style (inches, rapids as `G1 F100`): the Ø0.17 bore runs before its Ø0.3 c'bore, so the non-cutting descent to the c'bore floor goes through 0.212 in of solid | exactly one `plunge_into_stock` (file 1, line 11) |
| `fusion_synth_v3_0{1,2}_*.nc` | Same ops in the fixed order: the c'bore first, then the bore descends into the cleared c'bore (material carries over between files) | pass |
| `fusion_coupon_v{2,3}_NN_*.nc` | **TODO:** the real aluminum coupon posts, not provided yet. `test_real_fusion_coupon` skips until they are added | v2: exactly one flag at X4.0898 Y1.8414; v3: pass |

The Carbide Create excerpts are G-code only (no header paths or usernames to strip; Carbide
Create writes none). The Fusion files are synthetic stand-ins for the aluminum coupon v2/v3
posts (`kb/processes/aluminum/coupon_runbook.md`), which are not in git; they reproduce the v2
incident at the same XY.
