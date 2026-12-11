"""Al_DialIn_Coupon_v2 - CAM for the ONE-SIDED coupon (single setup, no flip, no dowels).

Run inside Fusion (MCP loader) in the Al_DialIn_Coupon_v2 document, after coupon_cad_v2.py.
Reuses helpers from coupon_cam_v1.py (exec'd, not modified). Feeds from analysis/recipe.json, except the
new v2 tests (ladder E, K1/K2, facing zones), whose numbers and math are in aluminum_recipe.md §9b.

WCS: X0 Y0 = FRONT-LEFT corner of the blank, Z0 = TOP of the raw plate. Single setup.
Stages: main('aux') -> Stock_Raw + clamp bodies + WCS point; 'tools'; 'cam'; 'generate'; 'post'.
Chain sides: through the API a chain's cut side comes from the first edge direction. REVERT below holds the
values proven on v1 (part outline and boss loop reversed); every contour is re-checked from the NC file.
"""
import json
import os

import adsk.cam
import adsk.core
import adsk.fusion

V1 = r"<SHAPEOKO_PARAMS>\cad\scripts\coupon_cam_v1.py"
_g = {"__name__": "coupon_cam_v1"}
exec(compile(open(V1).read(), V1, "exec"), _g)
IN, ev, body, set_p, inch, mmpm, feeds = (_g[k] for k in ("IN", "ev", "body", "set_p", "inch", "mmpm", "feeds"))
cyl_faces, planar_faces_at, loop_edges, inner_loops = (_g[k] for k in ("cyl_faces", "planar_faces_at", "loop_edges", "inner_loops"))
sketch_curves, pocket_param, faces_param, new_op = (_g[k] for k in ("sketch_curves", "pocket_param", "faces_param", "new_op"))
RECIPE, RPM, WSL = _g["RECIPE"], _g["RPM"], _g["WSL"]
app = adsk.core.Application.get()
doc = app.activeDocument
design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
root = design.rootComponent
P3 = adsk.core.Point3D

REVERT = {"part_outline": True, "boss_loop": True, "recess_loop": False, "pocket_loop": False}
OUT_TAG = "Coupon2_OneSided_post2"  # v1 re-posts already use Al_DialIn_Coupon_v#_inch
OUT_DIR = f"<FUSION_NC_DIR>/{OUT_TAG}"

# v2 test parameters (see aluminum_recipe.md §9b for the math)
FACE = {"pre": dict(feed=24, stepover=0.100, z=-0.010),  # recipe face rough feed/stepover, one 0.010 pass
        "fin": dict(feed=24, z=-0.015),                    # recipe face finish (cons) 24 ipm, DOC 0.005
        "F1": dict(stepover=0.125, direction="'climb'", desc="50% stepover, one-way climb, X passes"),
        "F2": dict(stepover=0.050, direction="'climb'", desc="20% stepover, one-way climb, X passes"),
        "F3": dict(stepover=0.125, direction="'both ways'", desc="50% stepover, zigzag (climb+conventional)"),
        "F4": [(0, -0.01125), (90, -0.0125), (45, -0.01375), (135, -0.015)]}
LADDER_E = dict(feed=48, doc=0.030, woc=0.230)   # NYC CNC shallow-wide: 0.003 x 1 x 16000 = 48 ipm
K = {"K1": dict(feed=16, doc=0.015), "K2": dict(feed=20, doc=0.030)}  # C3D contour DOC vs our cutout DOC
G = RECIPE["e"]["adaptive"]


def T():
    return ev("stock_thk") / IN


def PT():
    return ev("part_top") / IN


# =====================================================================================
def stage_aux():
    names = [b.name for b in root.bRepBodies]
    if "Stock_Raw" in names:
        print("aux exists:", names)
        return
    tb = adsk.fusion.TemporaryBRepManager.get()
    L, W, Tc = ev("blank_L"), ev("blank_W"), ev("stock_thk")

    def box(x0, y0, z0, x1, y1, z1):
        ob = adsk.core.OrientedBoundingBox3D.create(P3.create((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
                                                    adsk.core.Vector3D.create(1, 0, 0), adsk.core.Vector3D.create(0, 1, 0),
                                                    x1 - x0, y1 - y0, z1 - z0)
        return tb.createBox(ob)

    bf = root.features.baseFeatures.add()
    bf.name = "BF_CAM_Aux"
    bf.startEdit()
    newb = [("Stock_Raw", box(0, 0, 0, L, W, Tc))]
    i = 1
    for x0 in (1.5, 6.5):  # 4 low edge clamps (<= plate height), front and back edges
        for (y0, y1) in ((-0.6, 0.0), (W / IN, W / IN + 0.6)):
            newb.append((f"FX_Clamp{i}", box(x0 * IN, y0 * IN, 0, (x0 + 1.0) * IN, y1 * IN, Tc)))
            i += 1
    for n, b in newb:
        root.bRepBodies.add(b, bf)
    bf.finishEdit()
    for b, (n, _) in zip([b for b in root.bRepBodies if b.name not in ("Coupon", "Frame")], newb):
        b.name = n
        b.isLightBulbOn = False
    sk = root.sketches.add(root.constructionPlanes.itemByName("PL_StockTop"))
    sk.name = "SK_WCS"
    pt = sk.sketchPoints.add(P3.create(0, 0, 0))
    sk.geometricConstraints.addCoincident(pt, sk.originPoint)
    sk.isVisible = False
    print("bodies:", [b.name for b in root.bRepBodies])


def stage_tools():
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    lib = adsk.cam.ToolLibrary.createFromJson(open(os.path.join(WSL, "cad", "Shapeoko_Al_tools_v1.json")).read())
    dl = cam.documentToolLibrary
    have = {(json.loads(dl.item(i).toJson()).get("product-id"), json.loads(dl.item(i).toJson()).get("type"))
            for i in range(dl.count)}
    for i in range(lib.count):
        j = json.loads(lib.item(i).toJson())
        key = (j.get("product-id"), j.get("type"))
        if key[0] in ("278Z", "274Z", "V90") and key not in have:
            dl.add(lib.item(i))
    print("doc tools:", [(json.loads(dl.item(i).toJson())["post-process"]["number"],
                          json.loads(dl.item(i).toJson())["description"]) for i in range(dl.count)])


def chain(op, name, curve_lists, reverts=None):
    pv = op.parameters.itemByName(name).value
    cs = pv.getCurveSelections()
    cs.clear()
    for k, curves in enumerate(curve_lists):
        ch = cs.createNewChainSelection()
        ch.inputGeometry = curves
        if reverts and reverts[k]:
            ch.isReverted = True
    pv.applyCurveSelections(cs)


def adaptive(op, feed, doc_, woc, helix=None, stock=None, even=False):
    q = RECIPE["q"]["adaptive"]
    pp = op.parameters
    feeds(pp, feed, RECIPE["q"]["plunge"], q["ramp_feed"])
    set_p(pp, "optimalLoad", inch(woc))
    set_p(pp, "doMultipleDepths", "true")
    set_p(pp, "maximumStepdown", inch(doc_))
    if even:
        set_p(pp, "useEvenStepdowns", "true")
    if stock:
        set_p(pp, "useStockToLeave", "true")
        set_p(pp, "stockToLeave", inch(stock[0]))
        set_p(pp, "verticalStockToLeave", inch(stock[1]))
    else:
        set_p(pp, "useStockToLeave", "false")
    set_p(pp, "rampType", "'helix'")
    set_p(pp, "rampAngle", f"{q['ramp_angle']} deg")
    set_p(pp, "helicalRampDiameter", inch(helix if helix else q["helix_d"]))


def face_op(s, name, sketch, feed, stepover, direction, z, angle=0):
    op = new_op(s, "face", name, T14)
    pp = op.parameters
    feeds(pp, feed, RECIPE["q"]["plunge"], RECIPE["q"]["adaptive"]["ramp_feed"])
    set_p(pp, "useStockContours", "true")
    chain(op, "stockContours", [sketch_curves(sketch)])
    set_p(pp, "stepover", inch(stepover))
    set_p(pp, "direction", direction)
    set_p(pp, "passAngle", f"{angle} deg")
    set_p(pp, "passExtension", inch(0.01))
    set_p(pp, "topHeight_mode", "'from wcs'")
    set_p(pp, "topHeight_offset", inch(0.0))
    set_p(pp, "bottomHeight_mode", "'from wcs'")
    set_p(pp, "bottomHeight_offset", inch(z))
    return op


def stage_cam():
    global T14
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    if cam.setups.count:
        raise RuntimeError("setups already exist - refusing to rebuild (bump the version)")
    coupon, frame = body("Coupon"), body("Frame")
    q, e = RECIPE["q"], RECIPE["e"]
    T14, T18 = _g["doc_tool"]("278Z"), _g["doc_tool"]("274Z")
    TV, TVS = _g["doc_tool_type"]("V90", "chamfer mill"), _g["doc_tool_type"]("V90", "spot drill")
    mx, my = ev("margin_x") / IN, ev("margin_y") / IN
    pt, t = PT(), T()

    si = cam.setups.createInput(adsk.cam.OperationTypes.MillingOperation)
    si.models = [coupon, frame]
    s = cam.setups.add(si)
    s.name = "V2 one side (XY = blank front-left, Z0 = raw plate top)"
    p = s.parameters
    set_p(p, "job_stockMode", "'solid'")
    p.itemByName("job_stockSolid").value.value = [body("Stock_Raw")]
    set_p(p, "wcs_orientation_mode", "'modelOrientation'")
    set_p(p, "wcs_origin_mode", "'point'")
    sk = root.sketches.itemByName("SK_WCS")
    p.itemByName("wcs_origin_point").value.value = [[sp for sp in sk.sketchPoints if sp != sk.originPoint][0]]
    set_p(p, "job_programName", "'V2'")
    o = s.workCoordinateSystem.translation
    org = (o.x / 25.4, o.y / 25.4, o.z / 25.4)
    print("WCS origin (model in):", [round(v, 4) for v in org])
    if abs(org[0]) > 1e-3 or abs(org[1]) > 1e-3 or abs(org[2] - t) > 1e-3:
        raise RuntimeError("WCS not at the stock top front-left corner")
    p.itemByName("job_fixture").value.value = [b for b in root.bRepBodies if b.name.startswith("FX_")]
    set_p(p, "job_fixtureAttachment", "false")

    # ---- V2-01 facing ------------------------------------------------------------------------
    fp, ff = FACE["pre"], FACE["fin"]
    face_op(s, "V2-01a Pre-face whole top 0.010 (24 ipm, 0.100 stepover, zigzag)", "SK_FacePre",
            fp["feed"], fp["stepover"], "'both ways'", fp["z"])
    face_op(s, "V2-01b Face finish F0 general area (= F1 params)", "SK_FaceF0",
            ff["feed"], FACE["F1"]["stepover"], FACE["F1"]["direction"], ff["z"])
    for i, tag in enumerate(("F1", "F2", "F3")):
        z = FACE[tag]
        face_op(s, f"V2-01{'cde'[i]} Face zone {tag}: {z['desc']}, 24 ipm, DOC 0.005", f"SK_Face{tag}",
                ff["feed"], z["stepover"], z["direction"], ff["z"])
    for k, (ang, z) in enumerate(FACE["F4"]):
        face_op(s, f"V2-01f{k + 1} Face zone F4 pass {k + 1}/4 at {ang} deg to Z{z:+.5f} (RC 4-direction)", "SK_FaceF4",
                ff["feed"], FACE["F1"]["stepover"], "'climb'", z, ang)

    # ---- V2-02..08 milling with the 278Z --------------------------------------------------------
    z_floor = pt - ev("ladder_depth") / IN

    def ladder_floor(i):
        x0 = mx + 0.35 + i * ev("ladder_pitch") / IN
        return planar_faces_at(coupon, z_floor, (x0 - 0.05, my + 0.05, x0 + ev("ladder_w") / IN + 0.05, my + 0.9))

    for i, (tag, f_) in enumerate(zip("ABCD", q["ladder_feeds"])):
        op = new_op(s, "adaptive2d", f"V2-02 Ladder {tag}: {f_} ipm, DOC 0.125, WOC 0.030", T14)
        pocket_param(op, "pockets", ladder_floor(i))
        adaptive(op, f_, q["adaptive"]["doc"], q["adaptive"]["woc"])
        set_p(op.parameters, "direction", "'climb'")
    op = new_op(s, "adaptive2d", "V2-03 Ladder E: NYC shallow-wide 48 ipm, DOC 0.030, WOC 0.230", T14)
    pocket_param(op, "pockets", ladder_floor(4))
    set_p(op.parameters, "pockets_detectOpenPockets", "false")
    adaptive(op, LADDER_E["feed"], LADDER_E["doc"], LADDER_E["woc"], even=True)
    set_p(op.parameters, "direction", "'climb'")

    slot_floor = planar_faces_at(coupon, pt - ev("slot_depth") / IN, (mx + 4.7, my + 1.1, mx + 5.3, my + 3.4))
    op = new_op(s, "adaptive2d", "V2-04 Slot test 0.375 wide x 0.10 deep (adaptive/trochoidal)", T14)
    pocket_param(op, "pockets", slot_floor)
    adaptive(op, q["adaptive"]["feed"], q["adaptive"]["doc"], q["adaptive"]["woc"], helix=0.09)

    zk = pt - ev("k_depth") / IN
    for tag, x in (("K1", 6.25), ("K2", 6.70)):
        fl = planar_faces_at(coupon, zk, (mx + x - 0.2, my + 1.9, mx + x + 0.2, my + 3.5))
        k = K[tag]
        op = new_op(s, "pocket2d", f"V2-05 Groove {tag}: full slot, DOC {k['doc']:.3f} @ {k['feed']} ipm", T14)
        pp = op.parameters
        pocket_param(op, "pockets", fl)
        feeds(pp, k["feed"], q["plunge"], k["feed"] / 2)
        set_p(pp, "doMultipleDepths", "true")
        set_p(pp, "maximumStepdown", inch(k["doc"]))
        set_p(pp, "useEvenStepdowns", "true")
        set_p(pp, "useStockToLeave", "false")
        set_p(pp, "rampType", "'profile'")
        set_p(pp, "rampAngle", "2 deg")

    z_bp = pt - ev("boss_h") / IN
    recess_floor = planar_faces_at(coupon, z_bp, (mx + 1.2, my + 1.2, mx + 3.2, my + 3.2))
    pocket_floor = planar_faces_at(coupon, z_bp, (mx + 3.3, my + 1.6, mx + 4.5, my + 2.8))
    op = new_op(s, "adaptive2d", "V2-06 Boss + pocket rough (0.010 radial / 0.005 axial left)", T14)
    pocket_param(op, "pockets", recess_floor + pocket_floor)
    adaptive(op, q["adaptive"]["feed"], q["adaptive"]["doc"], q["adaptive"]["woc"],
             stock=(q["adaptive"]["stock_r"], q["adaptive"]["stock_a"]))

    op = new_op(s, "contour2d", "V2-07 Wall finish boss/recess/pocket (full depth, 0.010 radial, climb)", T14)
    pp = op.parameters
    chain(op, "contours", [loop_edges(recess_floor[0], True)] + inner_loops(recess_floor[0]) + [loop_edges(pocket_floor[0], True)],
          [REVERT["recess_loop"], REVERT["boss_loop"], REVERT["pocket_loop"]])
    feeds(pp, q["wall"]["feed"], q["plunge"], q["adaptive"]["ramp_feed"])
    set_p(pp, "doMultipleDepths", "false")
    set_p(pp, "bottomHeight_mode", "'from contour'")
    set_p(pp, "bottomHeight_offset", inch(q["adaptive"]["stock_a"] + 0.001))

    op = new_op(s, "pocket2d", "V2-08 Floor finish recess + pocket (0.005 axial)", T14)
    pp = op.parameters
    pocket_param(op, "pockets", recess_floor + pocket_floor)
    feeds(pp, q["floor"]["feed"], q["plunge"], q["adaptive"]["ramp_feed"])
    set_p(pp, "maximumStepover", inch(q["floor"]["stepover"]))
    set_p(pp, "doMultipleDepths", "false")
    set_p(pp, "useStockToLeave", "false")
    set_p(pp, "rampType", "'helix'")
    set_p(pp, "helicalRampDiameter", inch(0.15))

    # ---- V2-09/10 with the 274Z ------------------------------------------------------------------
    small = []
    for d in (4.3, 5.3, 6.4):
        small += cyl_faces(coupon, d / 25.4)
    big = cyl_faces(coupon, 8.0 / 25.4)
    for tag, faces_, multi in (("dia 4.3/5.3/6.4 (+grid)", small, False), ("dia 8 thru + 8mm c'bore", big, True)):
        for stage, stock, pitch, feed in (("rough", e["bore"]["stock_r"], e["bore"]["pitch"], e["bore"]["feed"]),
                                          ("finish", 0.0, e["bore"]["finish_pitch"], e["bore"]["finish_feed"])):
            op = new_op(s, "bore", f"V2-09 Helical bore {stage} {tag}", T18)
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
            set_p(pp, "bottomHeight_offset", inch(-0.010))
    gfl = planar_faces_at(coupon, pt - ev("g_depth") / IN, (mx + 6.1, my + 1.0, mx + 6.85, my + 1.7))
    op = new_op(s, "adaptive2d", "V2-10 Pocket G: 1/8in adaptive 18 ipm, DOC 0.0625, WOC 0.0125", T18)
    pocket_param(op, "pockets", gfl)
    adaptive(op, G["feed"], G["doc"], G["woc"], helix=0.09)
    feeds(op.parameters, G["feed"], e["plunge"], G["ramp_feed"])

    # ---- V2-11..13 V-bit --------------------------------------------------------------------------
    spot_pts = [(mx + 0.45, my + y) for y in (1.5, 2.0, 2.5, 3.0)] + [(mx + 5.6, my + y) for y in (1.25, 2.0, 2.75, 3.5)]
    spot_faces = []
    for d in (2.5 / 25.4, 3.3 / 25.4, 4.2 / 25.4, 6.8 / 25.4, 0.201):
        spot_faces += cyl_faces(coupon, d, spot_pts)
    op = new_op(s, "drill", "V2-11 Spot drill-press holes (tap drills + #7 row), 90deg 0.060 deep", TVS)
    pp = op.parameters
    faces_param(op, "holeFaces", spot_faces)
    set_p(pp, "tool_spindleSpeed", f"{RPM} rpm")
    set_p(pp, "tool_feedPlunge", mmpm(RECIPE["vbit"]["plunge"]))
    set_p(pp, "cycleType", "'drilling'")
    set_p(pp, "bottomHeight_mode", "'from hole top'")
    set_p(pp, "bottomHeight_offset", inch(-RECIPE["vbit"]["spot_depth"]))

    eng = []
    for f in planar_faces_at(coupon, pt - ev("engrave_depth") / IN):
        for lp in f.loops:
            eng.append([x for x in lp.edges])
    op = new_op(s, "trace", "V2-12 Engrave labels (V90 trace, 0.010 deep)", TV)
    chain(op, "curves", eng)
    feeds(op.parameters, RECIPE["vbit"]["feed"], RECIPE["vbit"]["plunge"], RECIPE["vbit"]["plunge"])
    # 2D chamfer gave "unexpected error" on the closed outline; a V90 trace centred on the chamfer's LOWER edge
    # (Z part_top - chamfer_w) cuts the same 0.015 x 45deg chamfer.
    zc = (ev("part_top") - ev("chamfer_w"))
    low = [x for x in coupon.edges if abs(x.boundingBox.minPoint.z - zc) < 1e-4 and abs(x.boundingBox.maxPoint.z - zc) < 1e-4]
    op = new_op(s, "trace", "V2-13 Chamfer part top edge 0.015 (V90 trace on the chamfer lower edge)", TV)
    chain(op, "curves", [low])
    feeds(op.parameters, RECIPE["vbit"]["feed"], RECIPE["vbit"]["plunge"], RECIPE["vbit"]["plunge"])

    # ---- V2-14/15 cutout (2D contour, sides proven on v1) -------------------------------------------
    outline = loop_edges(planar_faces_at(coupon, 0.0)[0], True)
    op = new_op(s, "contour2d", "V2-14 Cutout rough: 2 radial passes, DOC 0.030 @ 20 ipm, 0.010 radial, 0.010 onion skin", T14)
    pp = op.parameters
    chain(op, "contours", [outline], [REVERT["part_outline"]])
    feeds(pp, 20.0, 5.0, 20.0)
    set_p(pp, "doMultipleDepths", "true")
    set_p(pp, "maximumStepdown", inch(0.030))
    set_p(pp, "useEvenStepdowns", "true")
    set_p(pp, "doRoughingPasses", "true")
    set_p(pp, "maximumStepover", inch(0.110))
    set_p(pp, "maximumRoughingSteps", "1")
    set_p(pp, "useStockToLeave", "true")
    set_p(pp, "stockToLeave", inch(0.010))
    set_p(pp, "verticalStockToLeave", inch(0.0))
    set_p(pp, "bottomHeight_mode", "'from wcs'")
    set_p(pp, "bottomHeight_offset", inch(-(t - 0.010)))
    set_p(pp, "doLeadIn", "false")
    set_p(pp, "doLeadOut", "false")
    set_p(pp, "doRamp", "true")
    set_p(pp, "rampAngle", "2 deg")

    op = new_op(s, "contour2d", "V2-15 Cutout finish full depth +0.005 into MDF, 4 tabs 0.25 x 0.040", T14)
    pp = op.parameters
    chain(op, "contours", [outline], [REVERT["part_outline"]])
    feeds(pp, q["wall"]["feed"], q["plunge"], q["adaptive"]["ramp_feed"])
    set_p(pp, "doMultipleDepths", "false")
    set_p(pp, "bottomHeight_mode", "'from wcs'")
    set_p(pp, "bottomHeight_offset", inch(-(t + 0.005)))
    set_p(pp, "group_tabs", "true")
    set_p(pp, "tabShape", "'rectangular'")
    set_p(pp, "tabPositioning", "'tabCount'")
    set_p(pp, "tabsPerContour", "4")
    set_p(pp, "tabWidth", inch(0.25))
    set_p(pp, "tabHeight", inch(0.040))
    print("ops:", s.operations.count)


GROUPS = [  # file, op-name prefixes (run order = list order)
    ("V2_01_face_T2_278Z", ["V2-01"]),
    ("V2_02_mill_T2_278Z", ["V2-02", "V2-03", "V2-04", "V2-05", "V2-06", "V2-07", "V2-08"]),
    ("V2_03_bores_G_T1_274Z", ["V2-09", "V2-10"]),
    ("V2_04_spot_V90", ["V2-11"]),
    ("V2_05_engrave_chamfer_V90", ["V2-12", "V2-13"]),
    ("V2_06a_cutout_rough_T2_278Z", ["V2-14"]),
    ("V2_06b_cutout_finish_tabs_T2_278Z", ["V2-15"]),
]


def stage_post(only=None):
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    pl = adsk.cam.CAMManager.get().libraryManager.postLibrary
    pq = pl.createQuery(adsk.cam.LibraryLocations.Fusion360LibraryLocation)
    pq.vendor = "Carbide 3D"
    cfg = [c for c in pq.execute() if "Grbl" in c.description][0]
    s = cam.setups.item(0)
    for fname, prefixes in GROUPS:
        if only and fname not in only:
            continue
        ops = [o for o in s.allOperations if any(o.name.startswith(p) for p in prefixes) and not o.isSuppressed]
        tools = {json.loads(o.tool.toJson())["post-process"]["number"] for o in ops}
        if len(tools) != 1:
            raise RuntimeError(f"{fname}: {len(tools)} tools")
        for n in [n for n in cam.ncPrograms if n.name == fname]:
            n.deleteMe()
        ni = cam.ncPrograms.createInput()
        ni.displayName = fname
        pr = ni.parameters
        pr.itemByName("nc_program_filename").value.value = fname
        pr.itemByName("nc_program_name").value.value = fname
        pr.itemByName("nc_program_openInEditor").value.value = False
        pr.itemByName("nc_program_comment").value.value = fname
        ni.operations = ops
        ncp = cam.ncPrograms.add(ni)
        ncp.postConfiguration = cfg
        ncp.parameters.itemByName("nc_program_output_folder").expression = f"'{OUT_DIR}'"
        ncp.parameters.itemByName("nc_program_unit").expression = "'Inches'"
        ok = ncp.postProcess(adsk.cam.NCProgramPostProcessOptions.create())
        print(fname, ok, len(ops))


def main(stage="aux", **kw):
    {"aux": stage_aux, "tools": stage_tools, "cam": stage_cam, "generate": _g["stage_generate"],
     "post": stage_post}[stage](**kw)
