"""Al_DialIn_Coupon_Mini_v1 - CAM (single setup, tape + CA, onion-skin cutout).

Run in Fusion (MCP loader) in the Al_DialIn_Coupon_Mini_v1 document, after coupon_cad_mini_v1.py.
Reuses helpers from coupon_cam_v2.py / coupon_cam_v1.py (exec'd, not modified).
WCS: X0 Y0 = FRONT-LEFT corner of the blank, Z0 = TOP of the raw plate.
Ladder notches: adaptive with a CLOSED CHAIN (SK_Ladder profile, which runs 0.10 past the part's front edge),
not the floor face - the tool cannot leave the notch, and the front of the notch stays open on the part.
Stages: main('aux'|'tools'|'cam'|'generate'|'post').
"""
import json
import os

import adsk.cam
import adsk.core
import adsk.fusion

V2 = r"<SHAPEOKO_PARAMS>\cad\scripts\coupon_cam_v2.py"
G = {"__name__": "coupon_cam_v2"}
exec(compile(open(V2).read(), V2, "exec"), G)
_g = G["_g"]
IN, ev, body, set_p, inch, feeds = (_g[k] for k in ("IN", "ev", "body", "set_p", "inch", "feeds"))
cyl_faces, planar_faces_at, loop_edges, inner_loops = (_g[k] for k in ("cyl_faces", "planar_faces_at", "loop_edges", "inner_loops"))
sketch_curves, pocket_param, faces_param, new_op = (_g[k] for k in ("sketch_curves", "pocket_param", "faces_param", "new_op"))
chain, adaptive, face_op = G["chain"], G["adaptive"], G["face_op"]
RECIPE, WSL = _g["RECIPE"], _g["WSL"]
app = adsk.core.Application.get()
doc = app.activeDocument
design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
root = design.rootComponent
P3 = adsk.core.Point3D

OUT_TAG = "CouponMini_post2"  # post1: cutout-finish lead plunged into uncleared stock
OUT_DIR = f"<FUSION_NC_DIR>/{OUT_TAG}"
LADDER = [("A", 30, 0.125, 0.030, False), ("B", 50, 0.125, 0.030, False), ("E", 48, 0.030, 0.230, True)]
SKIN = 0.010


def stage_aux():
    if "Stock_Raw" in [b.name for b in root.bRepBodies]:
        return
    tb = adsk.fusion.TemporaryBRepManager.get()
    L, W, T = ev("blank_L"), ev("blank_W"), ev("stock_thk")
    ob = adsk.core.OrientedBoundingBox3D.create(P3.create(L / 2, W / 2, T / 2), adsk.core.Vector3D.create(1, 0, 0),
                                                adsk.core.Vector3D.create(0, 1, 0), L, W, T)
    bf = root.features.baseFeatures.add()
    bf.name = "BF_CAM_Stock"
    bf.startEdit()
    root.bRepBodies.add(tb.createBox(ob), bf)
    bf.finishEdit()
    b = [b for b in root.bRepBodies if b.name not in ("Coupon", "Frame")][0]
    b.name, b.isLightBulbOn = "Stock_Raw", False
    sk = root.sketches.add(root.constructionPlanes.itemByName("PL_StockTop"))
    sk.name = "SK_WCS"
    pt = sk.sketchPoints.add(P3.create(0, 0, 0))
    sk.geometricConstraints.addCoincident(pt, sk.originPoint)
    sk.isVisible = False
    print("bodies:", [b.name for b in root.bRepBodies])


def stage_cam():
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    if cam.setups.count:
        raise RuntimeError("setups already exist - refusing to rebuild")
    coupon, frame = body("Coupon"), body("Frame")
    q, e = RECIPE["q"], RECIPE["e"]
    T14, T18 = _g["doc_tool"]("278Z"), _g["doc_tool"]("274Z")
    G["T14"] = T14  # face_op uses the module-level T14
    m = ev("margin") / IN
    t, pt = ev("stock_thk") / IN, ev("part_top") / IN
    fd = ev("face_depth") / IN

    si = cam.setups.createInput(adsk.cam.OperationTypes.MillingOperation)
    si.models = [coupon, frame]
    s = cam.setups.add(si)
    s.name = "MINI one side, tape + CA (XY = blank front-left, Z0 = raw plate top)"
    p = s.parameters
    set_p(p, "job_stockMode", "'solid'")
    p.itemByName("job_stockSolid").value.value = [body("Stock_Raw")]
    set_p(p, "wcs_orientation_mode", "'modelOrientation'")
    set_p(p, "wcs_origin_mode", "'point'")
    sk = root.sketches.itemByName("SK_WCS")
    p.itemByName("wcs_origin_point").value.value = [[sp for sp in sk.sketchPoints if sp != sk.originPoint][0]]
    set_p(p, "job_programName", "'MINI'")
    o = s.workCoordinateSystem.translation
    if abs(o.x) > 1e-3 or abs(o.y) > 1e-3 or abs(o.z / 25.4 - t) > 1e-3:
        raise RuntimeError("WCS not at the stock top front-left corner")

    # facing: pre-face whole top 0.010, then F1 (50 %) / F2 (20 %) halves to -face_depth
    face_op(s, "M-01a Pre-face whole top 0.010 (24 ipm, 0.100 stepover, zigzag)", "SK_FacePre", 24, 0.100, "'both ways'", -0.010)
    face_op(s, "M-01b Face F1 left half: 50% stepover, one-way climb, 24 ipm, DOC 0.005", "SK_FaceF1", 24, 0.125, "'climb'", -fd)
    face_op(s, "M-01c Face F2 right half: 20% stepover, one-way climb, 24 ipm, DOC 0.005", "SK_FaceF2", 24, 0.050, "'climb'", -fd)

    # ladder: adaptive inside each closed notch profile
    lad = sketch_curves("SK_Ladder")
    for i, (tag, f_, doc_, woc, even) in enumerate(LADDER):
        x0 = m + ev("ladder_x0") / IN + i * ev("ladder_pitch") / IN
        cur = [c for c in lad if x0 - 1e-3 <= c.boundingBox.minPoint.x / IN and c.boundingBox.maxPoint.x / IN <= x0 + ev("ladder_w") / IN + 1e-3]
        if len(cur) != 6:
            raise RuntimeError(f"ladder {tag}: {len(cur)} curves")
        nm = (f"M-02 Ladder {tag}: {f_} ipm, DOC {doc_:.3f}, WOC {woc:.3f}" if not even else
              f"M-03 Ladder {tag}: NYC shallow-wide {f_} ipm, DOC {doc_:.3f}, WOC {woc:.3f}")
        op = new_op(s, "adaptive2d", nm, T14)
        chain(op, "pockets", [cur])
        adaptive(op, f_, doc_, woc, even=even)
        pp = op.parameters
        set_p(pp, "direction", "'climb'")
        set_p(pp, "bottomHeight_mode", "'from wcs'")
        set_p(pp, "bottomHeight_offset", inch(-(fd + ev("ladder_depth") / IN)))

    z_bp = pt - ev("boss_h") / IN
    recess = planar_faces_at(coupon, z_bp, (m + 0.2, m + 0.9, m + 1.9, m + 2.6))
    if len(recess) != 1:
        raise RuntimeError(f"recess floor faces: {len(recess)}")
    op = new_op(s, "adaptive2d", "M-04 Boss recess rough (0.010 radial / 0.005 axial left)", T14)
    pocket_param(op, "pockets", recess)
    adaptive(op, q["adaptive"]["feed"], q["adaptive"]["doc"], q["adaptive"]["woc"],
             stock=(q["adaptive"]["stock_r"], q["adaptive"]["stock_a"]))
    op = new_op(s, "contour2d", "M-05 Wall finish recess + boss (full depth, 0.010 radial, climb)", T14)
    chain(op, "contours", [loop_edges(recess[0], True)] + inner_loops(recess[0]), [False, True])
    pp = op.parameters
    feeds(pp, q["wall"]["feed"], q["plunge"], q["adaptive"]["ramp_feed"])
    set_p(pp, "doMultipleDepths", "false")
    set_p(pp, "bottomHeight_mode", "'from contour'")
    set_p(pp, "bottomHeight_offset", inch(q["adaptive"]["stock_a"] + 0.001))
    op = new_op(s, "pocket2d", "M-06 Floor finish recess (0.005 axial)", T14)
    pp = op.parameters
    pocket_param(op, "pockets", recess)
    feeds(pp, q["floor"]["feed"], q["plunge"], q["adaptive"]["ramp_feed"])
    set_p(pp, "maximumStepover", inch(q["floor"]["stepover"]))
    set_p(pp, "doMultipleDepths", "false")
    set_p(pp, "useStockToLeave", "false")
    set_p(pp, "rampType", "'helix'")
    set_p(pp, "helicalRampDiameter", inch(0.15))

    small = []
    for d in (4.3, 5.3, 6.4):
        small += cyl_faces(coupon, d / 25.4)
    big = cyl_faces(coupon, 8.0 / 25.4)
    for tag, faces_, multi in (("dia 4.3/5.3/6.4", small, False), ("dia 8 thru + 8mm c'bore", big, True)):
        for stage, stock, pitch, feed in (("rough", e["bore"]["stock_r"], e["bore"]["pitch"], e["bore"]["feed"]),
                                          ("finish", 0.0, e["bore"]["finish_pitch"], e["bore"]["finish_feed"])):
            op = new_op(s, "bore", f"M-07 Helical bore {stage} {tag}", T18)
            pp = op.parameters
            faces_param(op, "circularFaces", faces_)
            feeds(pp, feed, e["plunge"], feed)
            set_p(pp, "useAngle", "false")
            set_p(pp, "threadPitch", inch(pitch))
            set_p(pp, "useStockToLeave", "true" if stock else "false")
            if stock:
                set_p(pp, "stockToLeave", inch(stock))
            if multi and stage == "rough":
                set_p(pp, "doMultiplePasses", "true")
                set_p(pp, "numberOfStepovers", "2")
                set_p(pp, "stepover", inch(0.045))
            set_p(pp, "bottomHeight_mode", "'from hole bottom'")
            set_p(pp, "bottomHeight_offset", inch(-0.005))  # 0.005 into the tape/MDF

    outline = loop_edges(planar_faces_at(coupon, 0.0)[0], True)
    op = new_op(s, "contour2d", f"M-08 Cutout rough: 2 radial passes, DOC 0.030 @ 20 ipm, 0.010 radial, {SKIN:.3f} onion skin", T14)
    pp = op.parameters
    chain(op, "contours", [outline], [True])
    feeds(pp, 20.0, 5.0, 20.0)
    for k, v in (("doMultipleDepths", "true"), ("useEvenStepdowns", "true"), ("doRoughingPasses", "true"),
                 ("maximumRoughingSteps", "1"), ("useStockToLeave", "true"), ("doLeadIn", "false"),
                 ("doLeadOut", "false"), ("doRamp", "true"), ("rampAngle", "2 deg"), ("bottomHeight_mode", "'from wcs'")):
        set_p(pp, k, v)
    set_p(pp, "maximumStepdown", inch(0.030))
    set_p(pp, "maximumStepover", inch(0.110))
    set_p(pp, "stockToLeave", inch(0.010))
    set_p(pp, "verticalStockToLeave", inch(0.0))
    set_p(pp, "bottomHeight_offset", inch(-(t - SKIN)))
    op = new_op(s, "contour2d", f"M-09 Cutout finish wall to the onion skin ({SKIN:.3f} left, no tabs)", T14)
    pp = op.parameters
    chain(op, "contours", [outline], [True])
    feeds(pp, q["wall"]["feed"], q["plunge"], q["adaptive"]["ramp_feed"])
    set_p(pp, "doMultipleDepths", "false")
    set_p(pp, "bottomHeight_mode", "'from wcs'")
    set_p(pp, "bottomHeight_offset", inch(-(t - SKIN)))
    # short lead: default lead plunged at 0.200 off the part (tool edge 0.325) but the rough only clears to 0.285
    for k in ("entry_distance", "entry_verticalRadius", "exit_distance", "exit_verticalRadius"):
        set_p(pp, k, "0 in")
    print("ops:", s.operations.count)


GROUPS = [
    ("MINI_01_face_T2_278Z", ["M-01"]),
    ("MINI_02_mill_T2_278Z", ["M-02", "M-03", "M-04", "M-05", "M-06"]),
    ("MINI_03_bores_T1_274Z", ["M-07"]),
    ("MINI_04_cutout_T2_278Z", ["M-08", "M-09"]),
]


def stage_post():
    G["GROUPS"], G["OUT_DIR"] = GROUPS, OUT_DIR
    G["stage_post"]()


def stage_tools():
    G["stage_tools"]()


def main(stage="aux"):
    {"aux": stage_aux, "tools": stage_tools, "cam": stage_cam, "generate": _g["stage_generate"],
     "post": stage_post}[stage]()
