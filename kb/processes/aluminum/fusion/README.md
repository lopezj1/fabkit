# Fusion API scripts and tool library

Scripts Claude ran in Autodesk Fusion (Personal licence) through the Fusion MCP connection to build the dial-in coupons and their toolpaths, and to post them with the Carbide 3D (Grbl) post. They are records of how each coupon was made; the fusion-cam skill (S4, #141) will build on them.

**Before running one:** local paths were replaced by placeholders when they were imported. Set `<SHAPEOKO_PARAMS>` to the working folder (the scripts read `analysis/recipe.json` and import each other from it) and `<FUSION_NC_DIR>` to Fusion's NC output folder.

| Script | Coupon | Status |
|---|---|---|
| `coupon_cad_mini_v1.py` | Mini (the Mini v2 and v3 Fusion documents are copies of it) | **current CAD** |
| `coupon_cam_mini_v3.py` | Mini v3: bores first, one tool change (`MINI3_*`) | **current CAM**; reuses helpers from `coupon_cam_v2.py` |
| `coupon_cam_mini_v2.py`, `coupon_cam_mini_v1.py` | Mini v2, v1 | superseded |
| `coupon_cad_v2.py`, `coupon_cam_v2.py` | Coupon v2, one-sided diagnostics (`V2_*`) | optional |
| `coupon_cad_v1.py`, `coupon_cam_v1.py`, `coupon_cam_fix_v2.py`, `coupon_cam_relink_v3.py` | Coupon v1, flip coupon | superseded |

`Shapeoko_Al_tools_v1.json` is the Fusion tool library `Shapeoko_Al` (278Z, 274Z, V90, plus a #7 stub drill, a spot drill and a 3/8in surfacing cutter that can't be used: `shop.toml` `[excluded.*]`). Its presets match `spec/machines/shapeoko3_xxl/aluminum.toml`, except:
- tool numbers T1/T2/T3 (spec: 274/278/301, conflict C5);
- holder "1/4in collet" on the 274Z (it needs the 1/8in collet, C4);
- ramp feeds on the target and finish presets (spec keeps the posted 15/10 ipm, C10).

Fix those when saving `Shapeoko_Al_tools_v2.json` after the coupon; never overwrite v1.

Fusion Personal limits that shaped the scripts: one tool per NC file (the post starts each file with an M0 tool change), rapids posted as feed moves (so a "no G0 below stock" check can't see non-cutting plunges: use `../analysis/nc_plunge_check.py`), and Simulate can't be scripted.
