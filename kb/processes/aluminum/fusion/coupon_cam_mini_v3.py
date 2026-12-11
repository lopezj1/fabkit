"""Al_DialIn_Coupon_Mini_v3 - CAM (single setup, tape + CA, onion-skin cutout).

v3 changes vs coupon_cam_mini_v2.py (document Al_DialIn_Coupon_Mini_v3 = saveAs copy of Mini_v2, same CAD):
- ONE tool change: the T1 274Z bores (M-07) run FIRST, on the raw plate, then T2 278Z does face, mill and cutout.
- Bore top height = stock top (Z0) for every bore op, and the 8 mm c'bore is bored BEFORE the 4.3 hole under it.
  v2 bored the 4.3 first with top = 'from hole top' (= the c'bore floor, Z-0.212): the descent from the retract
  plane to that top is a non-cutting move, so the tool went straight down through 0.197 of solid metal
  (Fusion Simulate: "Rapid move into stock"; the Personal post writes it as G1 at feed, so the G0 check missed it).
- M-08 rest machining still sees every previous op (bores now come first in the setup).


v2 changes vs coupon_cam_mini_v1.py (document Al_DialIn_Coupon_Mini_v2 = saveAs copy of Mini_v1, same CAD):
- M-08 cutout rough: 3D adaptive with REST MACHINING from previous operations (in-process stock), contained
  in the channel (machining boundary = Frame inner edge, model avoidance keeps it off the part). It skips air
  where the facing and the open ladder notches already removed metal, and it never runs a full-width slot
  (optimal load 0.030 = ladder A conservative line). Replaces the 2D contour rough whose first ring was a
  full slot and which re-cut the whole channel from Z0.
- M-02/03/04: top height = the faced surface (Z -face_depth), not the raw stock top.
- M-06 floor finish: helix starts 0.010 above the floor, not at the stock top (was 0.265 of air ramp).
- M-07: the 8 mm counterbore is its own bore op with bottom = c'bore floor (v1 went 0.005 below it = gouge).
- stage 'reset' deletes the copied setup/NC programs (only in the guarded Mini document).
NOTE: build the CAM only in a document that has been SAVED at least once after saveAs. CAM built in the unsaved
saveAs copy (v0) lost every selection (WCS point, stock body, model, faces, chains) on its first save; rebuilding
after that save reproduced CouponMini2_post2 (5 coordinates differ by 0.0001) and the selections then survived v2.
Run in Fusion (MCP loader) in the Al_DialIn_Coupon_Mini_v3 document (saved once after saveAs).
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
if not doc.name.startswith("Al_DialIn_Coupon_Mini_v3"):
    raise RuntimeError(f"active document is {doc.name}, expected Al_DialIn_Coupon_Mini_v3")
P3 = adsk.core.Point3D

OUT_TAG = "CouponMini3_post1"  # Mini v3 CAM (Mini v2 posts: CouponMini2_post1/post2)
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

    # T1 274Z bores first, on the raw plate (one tool change for the whole coupon)
    small = []
    for d in (4.3, 5.3, 6.4):
        small += cyl_faces(coupon, d / 25.4)
    big = cyl_faces(coupon, 8.0 / 25.4)
    cb = [f for f in big if f.boundingBox.minPoint.z / IN > 0.05]  # blind c'bore: bottom well above Z(model)=0
    thru = [f for f in big if f not in cb]
    if len(cb) != 1 or len(thru) != 1:
        raise RuntimeError(f"8 mm faces: cbore {len(cb)}, thru {len(thru)}")
    # c'bore FIRST, so the 4.3 hole under it starts from cleared space; every bore starts at the stock top
    for tag, faces_, multi, below in (("8mm c'bore (to its floor)", cb, True, 0.0), ("dia 4.3/5.3/6.4", small, False, 0.005),
                                      ("dia 8 thru", thru, True, 0.005)):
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
            set_p(pp, "topHeight_mode", "'from stock top'")
            set_p(pp, "topHeight_offset", inch(0.0))
            set_p(pp, "bottomHeight_mode", "'from hole bottom'")
            set_p(pp, "bottomHeight_offset", inch(-below))  # thru: 0.005 into the tape; c'bore: exactly its floor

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
        set_p(pp, "topHeight_mode", "'from wcs'")
        set_p(pp, "topHeight_offset", inch(-fd))  # faced surface: no air level at the top

    z_bp = pt - ev("boss_h") / IN
    recess = planar_faces_at(coupon, z_bp, (m + 0.2, m + 0.9, m + 1.9, m + 2.6))
    if len(recess) != 1:
        raise RuntimeError(f"recess floor faces: {len(recess)}")
    op = new_op(s, "adaptive2d", "M-04 Boss recess rough (0.010 radial / 0.005 axial left)", T14)
    pocket_param(op, "pockets", recess)
    adaptive(op, q["adaptive"]["feed"], q["adaptive"]["doc"], q["adaptive"]["woc"],
             stock=(q["adaptive"]["stock_r"], q["adaptive"]["stock_a"]))
    set_p(op.parameters, "topHeight_mode", "'from wcs'")
    set_p(op.parameters, "topHeight_offset", inch(-fd))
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
    # the recess is already roughed to 0.005 above the floor: start the helix just above it, not at Z0
    set_p(pp, "topHeight_mode", "'from contour'")
    set_p(pp, "topHeight_offset", inch(0.010))
    set_p(pp, "rampClearanceHeight", inch(0.010))

    outline = loop_edges(planar_faces_at(coupon, 0.0)[0], True)
    ad = q["adaptive"]
    op = new_op(s, "adaptive", f"M-08 Cutout rough: 3D adaptive, REST from previous ops, {ad['feed']} ipm, even levels <= {ad['doc']:.3f}, "
                f"load {ad['woc']:.3f}, 0.010 radial, {SKIN:.3f} onion skin", T14)
    pp = op.parameters
    feeds(pp, ad["feed"], q["plunge"], ad["ramp_feed"])
    frame_bottom = planar_faces_at(frame, 0.0)
    if len(frame_bottom) != 1 or len(inner_loops(frame_bottom[0])) != 1:
        raise RuntimeError("frame bottom face / inner loop not found")
    # levels: from the pre-faced channel top (Z-0.010) to the skin in n EVEN levels <= the recipe DOC, so the last
    # level IS the bottom (with top = Z0 Fusion added a 4th, 0.008-thick level at the skin: +18 min, post1)
    top_c, bot_c = -0.010, -(t - SKIN)
    n_lv = -(-round((top_c - bot_c) / ad["doc"], 6) // 1)
    step_c = (top_c - bot_c) / n_lv + 0.0002
    set_p(pp, "boundaryMode", "'selection'")
    chain(op, "machiningBoundarySel", [inner_loops(frame_bottom[0])[0]])
    for k, v in (("boundaryContainment", "'inside'"), ("boundaryOffset", "0 in"),
                 ("defineStockBy", "'rest'"), ("restMaterialSource", "'previousOperations'"),
                 ("restMaterialPrevious", "true"), ("flatAreaMachining", "false"), ("useEvenStepdowns", "true"),
                 ("useStockToLeave", "true"), ("stockToLeave", inch(0.010)), ("verticalStockToLeave", inch(0.0)),
                 ("optimalLoad", inch(ad["woc"])), ("maximumStepdown", inch(round(step_c, 4))),
                 ("retractionPolicy", "'minimum'"),
                 ("rampType", "'helix'"), ("rampAngle", "2 deg"), ("helicalRampDiameter", inch(0.08)),
                 ("minimumRampDiameter", inch(0.05)),
                 ("topHeight_mode", "'from wcs'"), ("topHeight_offset", inch(top_c)),
                 ("bottomHeight_mode", "'from wcs'"), ("bottomHeight_offset", inch(bot_c))):
        set_p(pp, k, v)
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
    ("MINI3_01_bores_T1_274Z", ["M-07"]),
    ("MINI3_02_face_T2_278Z", ["M-01"]),
    ("MINI3_03_mill_T2_278Z", ["M-02", "M-03", "M-04", "M-05", "M-06"]),
    ("MINI3_04_cutout_T2_278Z", ["M-08", "M-09"]),
]


def stage_post():
    G["GROUPS"], G["OUT_DIR"] = GROUPS, OUT_DIR
    G["stage_post"]()


def stage_tools():
    G["stage_tools"]()


def stage_reset():
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    for n in list(cam.ncPrograms):
        n.deleteMe()
    for st in list(cam.setups):
        st.deleteMe()
    print("setups:", cam.setups.count, "nc programs:", cam.ncPrograms.count)


def main(stage="aux"):
    {"reset": stage_reset, "aux": stage_aux, "tools": stage_tools, "cam": stage_cam, "generate": _g["stage_generate"],
     "post": stage_post}[stage]()
