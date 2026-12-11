"""v3 repair: re-link setup bodies and face selections after the Coupon/Frame bodies were recomputed
(face IDs changed -> setups lost job_model, OP1 lost job_stockSolid, face-selected ops errored).
Re-selects faces with the same rules as coupon_cam_v1.stage_cam. Non-destructive: no op is created or deleted.
Load from Fusion with exec(); main().
"""
import adsk.cam
import adsk.core

V1 = r"<SHAPEOKO_PARAMS>\cad\scripts\coupon_cam_v1.py"
_g = {"__name__": "coupon_cam_v1"}
exec(compile(open(V1).read(), V1, "exec"), _g)
IN, ev, cyl, planar = _g["IN"], _g["ev"], _g["cyl_faces"], _g["planar_faces_at"]


def main():
    app = adsk.core.Application.get()
    cam = adsk.cam.CAM.cast(app.activeDocument.products.itemByProductType("CAMProductType"))
    coupon, frame = _g["body"]("Coupon"), _g["body"]("Frame")
    L, W = ev("blank_L") / IN, ev("blank_W") / IN
    mx, my = ev("margin_x") / IN, ev("margin_y") / IN
    ft = ev("final_thk") / IN
    si_ = ev("screw_inset") / IN
    screw_pts = [(si_, si_), (L - si_, si_), (si_, W - si_), (L - si_, W - si_)]
    spot_pts = [(mx + 0.45, my + y) for y in (1.5, 2.0, 2.5, 3.0)] + [(mx + 5.6, my + y) for y in (1.25, 2.0, 2.75, 3.5)]
    spot = []
    for d in (2.5 / 25.4, 3.3 / 25.4, 4.2 / 25.4, 6.8 / 25.4, 0.201):
        spot += cyl(coupon, d, spot_pts)
    small = []
    for d in (4.3, 5.3, 6.4):
        small += cyl(coupon, d / 25.4)
    big = cyl(coupon, 8.0 / 25.4)
    z_floor = ft - ev("ladder_depth") / IN
    z_bp = ft - ev("boss_h") / IN
    recess = planar(coupon, z_bp, (mx + 1.2, my + 1.2, mx + 3.2, my + 3.2))
    pocket = planar(coupon, z_bp, (mx + 3.3, my + 1.6, mx + 4.5, my + 2.8))
    slot = planar(coupon, ft - ev("slot_depth") / IN, (mx + 4.7, my + 1.1, mx + 5.3, my + 3.4))

    def ladder(i):
        x0 = mx + 0.35 + i * ev("ladder_pitch") / IN
        return planar(coupon, z_floor, (x0 - 0.05, my - 0.05, x0 + ev("ladder_w") / IN + 0.05, my + 0.8))

    face_ops = {  # prefix -> (param, faces, kind, expected count)
        "OP1-02": ("circularFaces", cyl(frame, ev("screw_d") / IN, screw_pts), "faces", 4),
        "OP1-03": ("circularFaces", cyl(frame, ev("screw_d") / IN, screw_pts), "faces", 4),
        "OP1-05": ("circularFaces", cyl(frame, ev("dowel_d") / IN, [(ev("dowel_inset") / IN, W / 2)]), "faces", 1),
        "OP2-02": ("holeFaces", spot, "faces", 8),
        "OP2-03": ("holeFaces", cyl(coupon, 0.201, [(mx + 5.6, my + y) for y in (1.25, 2.0, 2.75, 3.5)]), "faces", 4),
        "OP2-04 Helical bore rough dia 4": ("circularFaces", small, "faces", None),
        "OP2-04 Helical bore finish dia 4": ("circularFaces", small, "faces", None),
        "OP2-04 Helical bore rough dia 8": ("circularFaces", big, "faces", None),
        "OP2-04 Helical bore finish dia 8": ("circularFaces", big, "faces", None),
        "OP2-05 Ladder A": ("pockets", ladder(0), "pocket", 1),
        "OP2-05 Ladder B": ("pockets", ladder(1), "pocket", 1),
        "OP2-05 Ladder C": ("pockets", ladder(2), "pocket", 1),
        "OP2-05 Ladder D": ("pockets", ladder(3), "pocket", 1),
        "OP2-06": ("pockets", slot, "pocket", 1),
        "OP2-07": ("pockets", recess + pocket, "pocket", 2),
        "OP2-09": ("pockets", recess + pocket, "pocket", 2),
    }
    bodies = {b.name: b for b in _g["root"].bRepBodies} if "root" in _g else None
    for s in cam.setups:
        s.parameters.itemByName("job_model").value.value = [coupon, frame]
        if s.name.startswith("OP1"):
            s.parameters.itemByName("job_stockSolid").value.value = [_g["body"]("Stock_Raw")]
    fixed = []
    for s in cam.setups:
        for o in s.allOperations:
            for pre, (pname, faces, kind, n) in face_ops.items():
                if o.name.startswith(pre):
                    if not faces or (n is not None and len(faces) != n):
                        raise RuntimeError(f"{o.name}: found {len(faces)} faces, expected {n}")
                    if kind == "faces":
                        _g["faces_param"](o, pname, faces)
                    else:
                        _g["pocket_param"](o, pname, faces)
                    fixed.append((o.name[:32], len(faces)))
                    break
    print("re-selected:", fixed)
    fut = cam.generateAllToolpaths(False)
    while not fut.isGenerationCompleted:
        adsk.doEvents()
    bad = [(o.name[:40], o.hasToolpath, o.isToolpathValid, o.hasError) for s in cam.setups for o in s.allOperations
           if not o.isSuppressed and (o.hasError or not (o.hasToolpath and o.isToolpathValid))]
    n = sum(1 for s in cam.setups for o in s.allOperations if not o.isSuppressed)
    print("ops", n, "still bad", bad)
