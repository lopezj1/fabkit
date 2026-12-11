"""Al_DialIn_Coupon_v1 - CAM build (tool library, 2 setups, operations, NC programs).

Run inside Fusion via the MCP loader, AFTER coupon_cad_v1.py, in the Al_DialIn_Coupon_v1 document.
Reads ../../analysis/recipe.json for every feed (single source of truth).
Stages (call main(stage)):  'aux'  -> CAD helpers (WCS point, finish halves param, stock + fixture bodies)
                            'tools' -> Shapeoko_Al tool library (local library + document) + JSON copy
                            'cam'   -> setups + operations (+ generate)
                            'post'  -> NC programs, post to ./nc
"""
import json
import math
import os

import adsk.cam
import adsk.core
import adsk.fusion

WSL = r"<SHAPEOKO_PARAMS>"
RECIPE = json.load(open(os.path.join(WSL, "analysis", "recipe.json")))["fusion"]
RPM = RECIPE["rpm"]

app = adsk.core.Application.get()
doc = app.activeDocument
design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
root = design.rootComponent
um = design.unitsManager
VI = adsk.core.ValueInput
P3 = adsk.core.Point3D
IN = 2.54  # cm per inch


def ev(expr):
    return um.evaluateExpression(expr, "in")


def body(name):
    for b in root.bRepBodies:
        if b.name == name:
            return b
    raise RuntimeError(f"body {name} not found")


# =====================================================================================
# stage 'aux' : CAD helpers
# =====================================================================================
def stage_aux():
    ups = design.userParameters
    if not ups.itemByName("faceFin_ofs"):
        ups.add("faceFin_ofs", VI.createByString("0.20 in"), "in",
                "side-A finish-face halves extend this far past the part (tool stays off the frame wall)")
        sk = root.sketches.itemByName("SK_FaceA_Halves")
        for d in sk.sketchDimensions:
            try:
                e = d.parameter.expression
            except Exception:
                continue
            if "faceA_ofs" in e:
                d.parameter.expression = e.replace("faceA_ofs", "faceFin_ofs")
    if not root.sketches.itemByName("SK_WCS_Op2"):
        sk = root.sketches.add(root.xYConstructionPlane)
        sk.name = "SK_WCS_Op2"
        x, y = ev("dowel_inset"), ev("blank_W / 2")
        pt = sk.sketchPoints.add(P3.create(x + 0.01, y + 0.02, 0))
        h = adsk.fusion.DimensionOrientations.HorizontalDimensionOrientation
        v = adsk.fusion.DimensionOrientations.VerticalDimensionOrientation
        sk.sketchDimensions.addDistanceDimension(sk.originPoint, pt, h, P3.create(x / 2, y + 0.4, 0)).parameter.expression = "dowel_inset"
        sk.sketchDimensions.addDistanceDimension(sk.originPoint, pt, v, P3.create(x + 0.4, y / 2, 0)).parameter.expression = "blank_W / 2"
        sk.isLightBulbOn = False
    names = [b.name for b in root.bRepBodies]
    if "Stock_Raw" not in names:
        tb = adsk.fusion.TemporaryBRepManager.get()
        L, W, T, B = ev("blank_L"), ev("blank_W"), ev("stock_thk"), ev("sideB_face")

        def box(x0, y0, z0, x1, y1, z1):
            ob = adsk.core.OrientedBoundingBox3D.create(P3.create((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
                                                        adsk.core.Vector3D.create(1, 0, 0), adsk.core.Vector3D.create(0, 1, 0),
                                                        x1 - x0, y1 - y0, z1 - z0)
            return tb.createBox(ob)

        def cyl(x, y, z0, z1, d):
            return tb.createCylinderOrCone(P3.create(x, y, z0), d / 2, P3.create(x, y, z1), d / 2)

        bf = root.features.baseFeatures.add()
        bf.name = "BF_CAM_Aux"
        bf.startEdit()
        newb = []
        newb.append(("Stock_Raw", root.bRepBodies.add(box(0, 0, -B, L, W, T - B), bf)))
        i = 1
        zc0, zc1 = T - B - 0.375 * IN, T - B  # op1 edge clamps: 0.375in tall on the spoilboard (model z up = op1 down)
        for x0 in (1.5, 5.5):
            for (y0, y1) in ((-0.6, 0.0), (W / IN, W / IN + 0.6)):
                newb.append((f"FX_Op1_Clamp{i}", root.bRepBodies.add(box(x0 * IN, y0 * IN, zc0, (x0 + 1.0) * IN, y1 * IN, zc1), bf)))
                i += 1
        s = ev("screw_inset")
        for j, (x, y) in enumerate([(s, s), (L - s, s), (s, W - s), (L - s, W - s)], 1):
            newb.append((f"FX_Op2_ScrewHead{j}", root.bRepBodies.add(cyl(x, y, T - B, T - B + 0.13 * IN, 0.375 * IN), bf)))
        dx = ev("dowel_inset")
        for j, x in enumerate([dx, L - dx], 1):
            newb.append((f"FX_Op2_Dowel{j}", root.bRepBodies.add(cyl(x, W / 2, -0.30 * IN, 0.30 * IN, 0.25 * IN), bf)))
        bf.finishEdit()
        for n, b in newb:
            b.name = n
            b.isLightBulbOn = False
        # base-feature bodies may be re-created on finishEdit: rename by order
        for b, (n, _) in zip([b for b in root.bRepBodies if b.name not in ("Coupon", "Frame")], newb):
            b.name = n
            b.isLightBulbOn = False
    print("bodies:", [b.name for b in root.bRepBodies])


# =====================================================================================
# stage 'tools'
# =====================================================================================
HOLDER = {  # DeWalt DWP611 collet nut + lower router body (approximate, for collision checks)
    "description": "DeWalt DWP611 1/4in collet nut + router body (approx.)", "guid": "", "product-id": "DWP611",
    "product-link": "", "type": "holder", "unit": "inches", "vendor": "DeWalt", "gaugeLength": 1.6,
    "segments": [
        {"height": 0.15, "lower-diameter": 0.70, "upper-diameter": 0.87},
        {"height": 0.55, "lower-diameter": 0.87, "upper-diameter": 0.87},
        {"height": 0.30, "lower-diameter": 0.87, "upper-diameter": 0.87},
        {"height": 0.60, "lower-diameter": 1.20, "upper-diameter": 1.20},
        {"height": 2.00, "lower-diameter": 2.75, "upper-diameter": 2.75},
    ],
}


def ipm(v):
    return v  # json tool presets are in the tool's unit (inches -> ipm)


def preset(name, desc, feed, plunge, ramp, stepdown=None, stepover=None, ramp_angle=2.0, flutes=1):
    p = {"description": desc, "guid": "", "name": name, "n": RPM, "n_ramp": RPM, "ramp-angle": ramp_angle,
         "tool-coolant": "disabled", "f_z": feed / (flutes * RPM), "f_n": feed / RPM,
         "v_f": ipm(feed), "v_f_leadIn": ipm(feed), "v_f_leadOut": ipm(feed), "v_f_transition": ipm(feed),
         "v_f_plunge": ipm(plunge), "v_f_ramp": ipm(ramp), "v_f_retract": ipm(plunge * 2),
         "material": {"category": "metal", "query": "Aluminum", "use-hardness": False},
         "use-stepdown": stepdown is not None, "use-stepover": stepover is not None}
    if stepdown is not None:
        p["stepdown"] = stepdown
    if stepover is not None:
        p["stepover"] = stepover
    return p


def flat(num, desc, d, lcf, lb, oal, flutes, product, presets, re=0.0, sfdm=None):
    return {"type": "bull nose end mill" if re else "flat end mill", "unit": "inches", "description": desc,
            "vendor": "Carbide 3D" if product.endswith("Z") else "", "product-id": product, "product-link": "",
            "BMC": "carbide", "GRADE": "Mill Generic", "guid": "",
            "geometry": {"CSP": False, "DC": d, "HAND": True, "LB": lb, "LCF": lcf, "NOF": flutes, "NT": 1, "OAL": oal,
                         "RE": re, "SFDM": sfdm or d, "TA": 0, "TP": 0, "shoulder-length": lcf, "shoulder-diameter": d,
                         "tip-diameter": d, "tip-length": 0, "tip-offset": 0, "thread-profile-angle": 60},
            "holder": HOLDER,
            "post-process": {"number": num, "turret": 0, "diameter-offset": num, "length-offset": num, "live": True,
                             "break-control": False, "manual-tool-change": True, "comment": desc},
            "start-values": {"presets": presets}}


def build_tools():
    q, e = RECIPE["q"], RECIPE["e"]
    tools = []
    tools.append(flat(2, "1/4in 1FL ZrN 278Z (stickout 1.00in)", 0.25, 0.75, 1.0, 2.5, 1, "278Z", [
        preset("Al adaptive - conservative", "DOC 0.125 / WOC 0.030 / h_eff 0.0012", 30, 6, 15, 0.125, 0.030),
        preset("Al adaptive - target", "DOC 0.1875 / WOC 0.030 / h_eff 0.0020", 50, 8, 20, 0.1875, 0.030, 3.0),
        preset("Al wall finish", "0.010 radial full depth, climb", 35, 6, 15, None, 0.010),
        preset("Al floor/face finish", "40% stepover, 0.005 axial", 20, 6, 15, 0.005, 0.100),
        preset("Al facing rough", "40% stepover, 0.020 DOC", 24, 6, 15, 0.020, 0.100),
        preset("Al slot (avoid)", "full slot 0.020 DOC", 16, 5, 10, 0.020, 0.25),
    ]))
    tools.append(flat(1, "1/8in 1FL ZrN 274Z (stickout 0.75in)", 0.125, 0.5, 0.75, 1.5, 1, "274Z", [
        preset("Al adaptive - conservative", "DOC 0.0625 / WOC 0.0125", 18, 4, 10, 0.0625, 0.0125),
        preset("Al adaptive - target", "DOC 0.125 / WOC 0.015", 26, 5, 13, 0.125, 0.015, 3.0),
        preset("Al helical bore / slot", "pitch 0.010/rev", 10, 4, 10, 0.010, 0.125),
        preset("Al wall finish", "0.005 radial", 20, 4, 10, None, 0.005),
    ]))
    vb = {"type": "chamfer mill", "unit": "inches", "description": "90deg V-bit 1/4in (Carbide 3D #301-type)",
          "vendor": "", "product-id": "V90", "product-link": "", "BMC": "carbide", "GRADE": "Mill Generic", "guid": "",
          "geometry": {"CSP": False, "DC": 0.25, "HAND": True, "LB": 0.75, "LCF": 0.125, "NOF": 2, "NT": 1, "OAL": 2.0,
                       "RE": 0, "SFDM": 0.25, "TA": 45, "TP": 0, "shoulder-length": 0.125, "shoulder-diameter": 0.25,
                       "tip-diameter": 0.0, "tip-length": 0, "tip-offset": 0, "thread-profile-angle": 60},
          "holder": HOLDER,
          "post-process": {"number": 3, "turret": 0, "diameter-offset": 3, "length-offset": 3, "live": True,
                           "break-control": False, "manual-tool-change": True, "comment": "V90"},
          "start-values": {"presets": [preset("Al engrave/chamfer", "0.010 deep engrave", 12, 5, 8, flutes=2)]}}
    tools.append(vb)
    sp = json.loads(json.dumps(vb))
    sp.update({"type": "spot drill", "description": "90deg V-bit used as spot drill (same tool as T3)"})
    sp["geometry"].pop("TA", None)
    sp["geometry"]["SIG"] = 90
    tools.append(sp)

    def drill(num, desc, d, sig, lcf, oal, prod, ipr):
        return {"type": "drill", "unit": "inches", "description": desc, "vendor": "", "product-id": prod,
                "product-link": "", "BMC": "carbide", "GRADE": "generic", "guid": "",
                "geometry": {"CSP": False, "DC": d, "HAND": True, "LB": lcf + 0.15, "LCF": lcf, "NOF": 2, "NT": 1,
                             "OAL": oal, "RE": 0, "SFDM": d, "SIG": sig, "TP": 0, "shoulder-length": lcf,
                             "tip-diameter": 0, "tip-length": 0, "tip-offset": 0, "thread-profile-angle": 60},
                "holder": HOLDER,
                "post-process": {"number": num, "turret": 0, "diameter-offset": num, "length-offset": num,
                                 "live": True, "break-control": False, "manual-tool-change": True, "comment": desc},
                "start-values": {"presets": [
                    {"description": f"{ipr:.4f} in/rev carbide stub, peck", "guid": "", "name": "Al peck drill",
                     "n": RPM, "tool-coolant": "disabled", "use-feed-per-revolution": True, "f_n": ipr,
                     "v_f_plunge": ipr * RPM, "v_f_retract": 60, "v_f": 0,
                     "material": {"category": "metal", "query": "Aluminum", "use-hardness": False}}]}}

    tools.append(drill(4, "#7 (0.201in) carbide stub drill 135deg", 0.201, 135, 0.95, 2.25, "#7-stub", 0.002))
    sp18 = drill(5, "1/8in 90deg carbide spot drill", 0.125, 90, 0.25, 1.5, "spot-1/8", 0.001)
    sp18["type"] = "spot drill"
    tools.append(sp18)
    tools.append(flat(6, "OPTION: 3/8in 3FL ZrN 0.015R surfacing endmill (needs 3/8 collet)", 0.375, 0.5, 1.0, 2.0, 3,
                      "3/8-3FL-CR", [preset("Al surfacing - conservative", "60% stepover 0.020 DOC", 48, 8, 20, 0.020, 0.225, 2.0, 3),
                                     preset("Al surfacing - target", "60% stepover 0.025 DOC", 72, 10, 25, 0.025, 0.225, 2.0, 3)],
                      re=0.015))
    return tools


def stage_tools():
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    lib = adsk.cam.ToolLibrary.createEmpty()
    for tj in build_tools():
        lib.add(adsk.cam.Tool.createFromJson(json.dumps(tj)))
    # document library
    dl = cam.documentToolLibrary
    existing = {json.loads(dl.item(i).toJson()).get("product-id") for i in range(dl.count)}
    for i in range(lib.count):
        pid = json.loads(lib.item(i).toJson()).get("product-id")
        if pid not in existing:
            dl.add(lib.item(i))
    # local library (never overwrite an existing one)
    tl = adsk.cam.CAMManager.get().libraryManager.toolLibraries
    local = tl.urlByLocation(adsk.cam.LibraryLocations.LocalLibraryLocation)
    names = [u.leafName for u in tl.childAssetURLs(local)]
    name = "Shapeoko_Al"
    k = 1
    while name in names:
        k += 1
        name = f"Shapeoko_Al_v{k}"
    url = tl.importToolLibrary(lib, local, name)
    out = os.path.join(WSL, "cad", "Shapeoko_Al_tools_v1.json")
    if not os.path.exists(out):
        open(out, "w").write(lib.toJson())
    print("local library:", name, url.toString() if url else url, "doc tools:", dl.count)


def doc_tool(product):
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    dl = cam.documentToolLibrary
    for i in range(dl.count):
        t = dl.item(i)
        j = json.loads(t.toJson())
        if j.get("product-id") == product and (product != "V90" or j.get("type") == "chamfer mill"):
            return t
    raise RuntimeError(f"tool {product} missing")


def doc_tool_type(product, ttype):
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    dl = cam.documentToolLibrary
    for i in range(dl.count):
        t = dl.item(i)
        j = json.loads(t.toJson())
        if j.get("product-id") == product and j.get("type") == ttype:
            return t
    raise RuntimeError(f"tool {product}/{ttype} missing")


# =====================================================================================
# geometry pickers (model coordinates, inches)
# =====================================================================================
def cyl_faces(b, d_in, pts=None, tol=0.01):
    out = []
    for f in b.faces:
        g = f.geometry
        if isinstance(g, adsk.core.Cylinder) and abs(g.radius * 2 / IN - d_in) < 0.002:
            if abs(abs(g.axis.z) - 1) > 1e-6:
                continue
            x, y = g.origin.x / IN, g.origin.y / IN
            if pts is None or any(abs(x - px) < tol and abs(y - py) < tol for px, py in pts):
                out.append(f)
    return out


def planar_faces_at(b, z_in, inside=None):
    out = []
    for f in b.faces:
        g = f.geometry
        if isinstance(g, adsk.core.Plane) and abs(abs(g.normal.z) - 1) < 1e-6:
            if abs(f.pointOnFace.z / IN - z_in) < 1e-4:
                bb = f.boundingBox
                cx, cy = (bb.minPoint.x + bb.maxPoint.x) / 2 / IN, (bb.minPoint.y + bb.maxPoint.y) / 2 / IN
                if inside is None or (inside[0] <= cx <= inside[2] and inside[1] <= cy <= inside[3]):
                    out.append(f)
    return out


def loop_edges(face, outer=True):
    for lp in face.loops:
        if lp.isOuter == outer:
            return [e for e in lp.edges]
    return []


def inner_loops(face):
    return [[e for e in lp.edges] for lp in face.loops if not lp.isOuter]


def sketch_curves(name):
    sk = root.sketches.itemByName(name)
    return [c for c in sk.sketchCurves]


def set_p(params, name, expr):
    p = params.itemByName(name)
    if p is None:
        raise RuntimeError(f"no parameter {name}")
    p.expression = expr


def mmpm(ipm_):
    return f"{ipm_ * 25.4:.2f} mmpm"


def inch(v):
    return f"{v} in"


def feeds(params, cut, plunge=None, ramp=None, rpm=RPM):
    set_p(params, "tool_spindleSpeed", f"{rpm} rpm")
    set_p(params, "tool_rampSpindleSpeed", f"{rpm} rpm")
    set_p(params, "tool_feedCutting", mmpm(cut))
    set_p(params, "tool_feedEntry", mmpm(cut))
    set_p(params, "tool_feedExit", mmpm(cut))
    set_p(params, "tool_feedTransition", mmpm(cut))
    if plunge is not None:
        set_p(params, "tool_feedPlunge", mmpm(plunge))
        set_p(params, "tool_feedRetract", mmpm(max(plunge * 3, 30)))
    if ramp is not None:
        set_p(params, "tool_feedRamp", mmpm(ramp))
    try:
        set_p(params, "tool_coolant", "'disabled'")
    except Exception:
        pass


def chain_param(op, name, curve_lists, closed_ok=True):
    pv = op.parameters.itemByName(name).value
    cs = pv.getCurveSelections()
    cs.clear()
    for curves in curve_lists:
        ch = cs.createNewChainSelection()
        ch.inputGeometry = curves
        try:
            ch.isOpen = False
        except Exception:
            pass
    pv.applyCurveSelections(cs)


def pocket_param(op, name, faces):
    pv = op.parameters.itemByName(name).value
    cs = pv.getCurveSelections()
    cs.clear()
    for f in faces:
        ps = cs.createNewPocketSelection()
        ps.inputGeometry = [f]
    pv.applyCurveSelections(cs)


def faces_param(op, name, faces):
    op.parameters.itemByName(name).value.value = faces


# =====================================================================================
# stage 'cam'
# =====================================================================================
def new_op(setup, strategy, name, tool, notes=""):
    oi = setup.operations.createInput(strategy)
    oi.tool = tool
    oi.displayName = name
    try:
        oi.generationMode = adsk.cam.OperationGenerationModes.SkipGeneration
    except Exception:
        pass
    op = setup.operations.add(oi)
    if notes:
        try:
            op.notes = notes
        except Exception:
            pass
    return op


def stage_cam():
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    for s in [cam.setups.item(i) for i in range(cam.setups.count)]:
        if s.name.startswith("OP1") or s.name.startswith("OP2") or s.name.startswith("Setup"):
            s.deleteMe()
    coupon, frame = body("Coupon"), body("Frame")
    q, e = RECIPE["q"], RECIPE["e"]
    T14, T18 = doc_tool("278Z"), doc_tool("274Z")
    TV = doc_tool_type("V90", "chamfer mill")
    TVS = doc_tool_type("V90", "spot drill")
    TD7 = doc_tool("#7-stub")

    L, W = ev("blank_L") / IN, ev("blank_W") / IN
    mx, my = ev("margin_x") / IN, ev("margin_y") / IN
    ft = ev("final_thk") / IN
    ftop = (ev("stock_thk") - ev("sideB_face")) / IN

    # ------------------------------------------------------------------ OP1 (side B up)
    si = cam.setups.createInput(adsk.cam.OperationTypes.MillingOperation)
    si.models = [coupon, frame]
    s1 = cam.setups.add(si)
    s1.name = "OP1 side B up (WCS top-front-left of raw stock)"
    p = s1.parameters
    set_p(p, "job_stockMode", "'solid'")
    p.itemByName("job_stockSolid").value.value = [body("Stock_Raw")]
    # flip about model X: Z_wcs = -Z, X_wcs = +X, Y_wcs = -Y  -> origin at model (0, blank_W, -sideB_face)
    sr = body("Stock_Raw")
    top = max([f for f in sr.faces if isinstance(f.geometry, adsk.core.Plane)], key=lambda f: f.pointOnFace.z)
    xe = [ed for ed in sr.edges if abs(ed.geometry.startPoint.y - ed.geometry.endPoint.y) < 1e-6 and
          abs(ed.geometry.startPoint.z - ed.geometry.endPoint.z) < 1e-6 and
          abs(ed.geometry.startPoint.x - ed.geometry.endPoint.x) > 1][0]
    set_p(p, "wcs_orientation_mode", "'axesZX'")
    p.itemByName("wcs_orientation_axisZ").value.value = [top]
    p.itemByName("wcs_orientation_axisX").value.value = [xe]
    set_p(p, "wcs_orientation_flipZ", "true")
    set_p(p, "wcs_orientation_flipX", "true")
    set_p(p, "wcs_origin_mode", "'stockPoint'")
    set_p(p, "wcs_origin_boxPoint", "'top 1'")
    o, xa, ya, za = s1.workCoordinateSystem.getAsCoordinateSystem()  # matrix is in mm
    print("OP1 WCS origin (model in):", [round(v / 25.4, 3) for v in (o.x, o.y, o.z)],
          "X", [round(v, 2) for v in (xa.x, xa.y, xa.z)], "Z", [round(v, 2) for v in (za.x, za.y, za.z)])
    if abs(o.x) > 0.01 or abs(o.y / 25.4 - W) > 1e-3 or za.z > -0.99:
        raise RuntimeError("OP1 WCS not as expected")
    set_p(p, "job_programName", "'OP1'")
    try:
        p.itemByName("job_fixture").value.value = [b for b in root.bRepBodies if b.name.startswith("FX_Op1")]
        set_p(p, "job_fixtureAttachment", "false")
    except Exception as ex:
        print("fixture assign OP1:", ex)

    # face side B
    op = new_op(s1, "face", "OP1-01 Face side B (rough 0.020 + finish 0.005)", T14)
    pp = op.parameters
    feeds(pp, q["face_rough"]["feed"], q["plunge"], q["adaptive"]["ramp_feed"])
    set_p(pp, "stepover", inch(q["face_rough"]["stepover"]))
    set_p(pp, "doMultipleDepths", "true")
    set_p(pp, "maximumStepdown", inch(q["face_rough"]["doc"]))
    set_p(pp, "doFinishingStep", "true")
    set_p(pp, "finishingStepdown", inch(q["face_finish"]["doc"]))
    set_p(pp, "finishFeedrate", mmpm(q["face_finish"]["feed"]))
    set_p(pp, "direction", "'both ways'")
    set_p(pp, "passExtension", inch(0.15))

    # holes, all with the 1/8 tool
    dx, dyc = ev("dowel_inset") / IN, W / 2
    si_ = ev("screw_inset") / IN
    screw_pts = [(si_, si_), (L - si_, si_), (si_, W - si_), (L - si_, W - si_)]
    sb = ev("stock_thk") / IN - ev("sideB_face") / IN  # blank thickness after face B

    op = new_op(s1, "bore", "OP1-02 Screw pilots into MDF (dia 0.130, 0.40 deep in spoilboard)", T18)
    pp = op.parameters
    faces_param(op, "circularFaces", cyl_faces(frame, ev("screw_d") / IN, screw_pts))
    feeds(pp, e["bore"]["feed"], e["plunge"], e["bore"]["feed"])
    set_p(pp, "useAngle", "false")
    set_p(pp, "threadPitch", inch(e["bore"]["pitch"] * 2))  # MDF below the blank: coarser pitch is fine there
    set_p(pp, "useStockToLeave", "true")
    set_p(pp, "stockToLeave", inch(round((ev("screw_d") / IN - 0.130) / 2, 4)))
    set_p(pp, "bottomHeight_mode", "'from hole bottom'")
    set_p(pp, "bottomHeight_offset", inch(-0.40))

    op = new_op(s1, "bore", "OP1-03 Screw clearance bores (helical, thru +0.010)", T18)
    pp = op.parameters
    faces_param(op, "circularFaces", cyl_faces(frame, ev("screw_d") / IN, screw_pts))
    feeds(pp, e["bore"]["feed"], e["plunge"], e["bore"]["feed"])
    set_p(pp, "useAngle", "false")
    set_p(pp, "threadPitch", inch(e["bore"]["pitch"]))
    set_p(pp, "bottomHeight_mode", "'from hole bottom'")
    set_p(pp, "bottomHeight_offset", inch(-0.010))

    op = new_op(s1, "contour2d", "OP1-04 Spoilboard dowel press holes dia 0.245 x 0.30 deep (both pins)", T18)
    pp = op.parameters
    chain_param(op, "contours", [[c] for c in sketch_curves("SK_SpoilboardDowels")])
    feeds(pp, e["slot"]["feed"], e["plunge"], e["slot"]["feed"])
    set_p(pp, "compensation", "'left'")
    set_p(pp, "doMultipleDepths", "true")
    set_p(pp, "maximumStepdown", inch(0.020))
    set_p(pp, "bottomHeight_mode", "'from contour'")
    set_p(pp, "bottomHeight_offset", inch(-(sb + 0.30)))

    op = new_op(s1, "bore", "OP1-05 Round dowel hole dia 0.252 slip (helical, thru)", T18)
    pp = op.parameters
    faces_param(op, "circularFaces", cyl_faces(frame, ev("dowel_d") / IN, [(dx, dyc)]))
    feeds(pp, e["bore"]["feed"], e["plunge"], e["bore"]["feed"])
    set_p(pp, "useAngle", "false")
    set_p(pp, "threadPitch", inch(e["bore"]["pitch"]))
    set_p(pp, "bottomHeight_mode", "'from hole bottom'")
    set_p(pp, "bottomHeight_offset", inch(-0.010))

    op = new_op(s1, "contour2d", "OP1-06 Dowel slot 0.252 wide (anti-overconstraint)", T18)
    pp = op.parameters
    slot_edges = []
    for f in frame.faces:
        g = f.geometry
        bb = f.boundingBox
        if bb.minPoint.x / IN > L - dx - 0.25 and bb.maxPoint.x / IN < L - dx + 0.25 and \
           bb.minPoint.y / IN > dyc - 0.2 and bb.maxPoint.y / IN < dyc + 0.2 and not isinstance(g, adsk.core.Plane):
            for ed in f.edges:
                if abs(ed.boundingBox.maxPoint.z) < 1e-4 and abs(ed.boundingBox.minPoint.z) < 1e-4 and ed not in slot_edges:
                    slot_edges.append(ed)
    chain_param(op, "contours", [slot_edges])
    feeds(pp, e["slot"]["feed"], e["plunge"], e["slot"]["feed"])
    set_p(pp, "doMultipleDepths", "true")
    set_p(pp, "maximumStepdown", inch(0.020))
    set_p(pp, "bottomHeight_mode", "'from contour'")
    set_p(pp, "bottomHeight_offset", inch(-(sb + 0.010)))

    # ------------------------------------------------------------------ OP2 (side A up)
    si = cam.setups.createInput(adsk.cam.OperationTypes.MillingOperation)
    si.models = [coupon, frame]
    s2 = cam.setups.add(si)
    s2.name = "OP2 side A up (XY = round dowel pin, Z0 = spoilboard)"
    p = s2.parameters
    set_p(p, "job_stockMode", "'previoussetup'")
    set_p(p, "wcs_orientation_mode", "'modelOrientation'")
    set_p(p, "wcs_origin_mode", "'point'")
    wpt = root.sketches.itemByName("SK_WCS_Op2").sketchPoints
    pt = [sp for sp in wpt if sp != root.sketches.itemByName("SK_WCS_Op2").originPoint][0]
    p.itemByName("wcs_origin_point").value.value = [pt]
    set_p(p, "job_programName", "'OP2'")
    o = s2.workCoordinateSystem.translation
    print("OP2 WCS origin (model in):", round(o.x / 25.4, 4), round(o.y / 25.4, 4), round(o.z / 25.4, 4))
    try:
        p.itemByName("job_fixture").value.value = [b for b in root.bRepBodies if b.name.startswith("FX_Op2")]
        set_p(p, "job_fixtureAttachment", "false")
    except Exception as ex:
        print("fixture assign OP2:", ex)

    # face A rough (pocket inside the face boundary, to final + 0.005)
    op = new_op(s2, "pocket2d", "OP2-01a Face side A rough to final+0.005 (abs Z from spoilboard)", T14)
    pp = op.parameters
    chain_param(op, "pockets", [sketch_curves("SK_FaceA_Boundary")])
    feeds(pp, q["face_rough"]["feed"], q["plunge"], q["adaptive"]["ramp_feed"])
    set_p(pp, "maximumStepover", inch(q["face_rough"]["stepover"]))
    set_p(pp, "doMultipleDepths", "true")
    set_p(pp, "maximumStepdown", inch(q["face_rough"]["doc"]))
    set_p(pp, "useEvenStepdowns", "true")
    set_p(pp, "useStockToLeave", "true")
    set_p(pp, "stockToLeave", inch(0))
    set_p(pp, "verticalStockToLeave", inch(q["face_finish"]["doc"]))
    set_p(pp, "bottomHeight_mode", "'from wcs'")
    set_p(pp, "bottomHeight_offset", inch(ft))
    set_p(pp, "rampType", "'helix'")
    set_p(pp, "rampAngle", f"{q['adaptive']['ramp_angle']} deg")
    set_p(pp, "helicalRampDiameter", inch(q["adaptive"]["helix_d"]))

    halves = sketch_curves("SK_FaceA_Halves")
    left = [c for c in halves if (c.boundingBox.maxPoint.x / IN) <= mx + ev("part_L / 2") / IN + 1e-3]
    right = [c for c in halves if c not in left]
    for tag, curves, so, desc in (("F1", left, q["face_finish"]["stepover_coarse"], "50% stepover"),
                                  ("F2", right, q["face_finish"]["stepover_fine"], "20% stepover")):
        op = new_op(s2, "face", f"OP2-01b Face finish {tag} half ({desc}, climb, X passes) -> {ft:.3f}", T14)
        pp = op.parameters
        feeds(pp, q["face_finish"]["feed"], q["plunge"], q["adaptive"]["ramp_feed"])
        set_p(pp, "useStockContours", "true")
        chain_param(op, "stockContours", [curves])
        set_p(pp, "stepover", inch(so))
        set_p(pp, "direction", "'climb'")
        set_p(pp, "passExtension", inch(0.01))
        set_p(pp, "bottomHeight_mode", "'from wcs'")
        set_p(pp, "bottomHeight_offset", inch(ft))
        set_p(pp, "topHeight_mode", "'from wcs'")
        set_p(pp, "topHeight_offset", inch(ft + 0.01))

    # spot all drill-press holes + #7 row (V-bit as spot drill)
    spot_pts = [(mx + 0.45, my + y) for y in (1.5, 2.0, 2.5, 3.0)] + [(mx + 5.6, my + y) for y in (1.25, 2.0, 2.75, 3.5)]
    spot_faces = []
    for d in (2.5 / 25.4, 3.3 / 25.4, 4.2 / 25.4, 6.8 / 25.4, 0.201):
        spot_faces += cyl_faces(coupon, d, spot_pts)
    op = new_op(s2, "drill", "OP2-02 Spot tap-drill holes + #7 row (90deg, 0.060 deep = dia 0.120)", TVS)
    pp = op.parameters
    faces_param(op, "holeFaces", spot_faces)
    set_p(pp, "tool_spindleSpeed", f"{RPM} rpm")
    set_p(pp, "tool_feedPlunge", mmpm(RECIPE["vbit"]["plunge"]))
    set_p(pp, "cycleType", "'drilling'")
    set_p(pp, "bottomHeight_mode", "'from hole top'")
    set_p(pp, "bottomHeight_offset", inch(-RECIPE["vbit"]["spot_depth"]))

    # #7 test row: chip-breaking peck with the carbide stub
    d7 = RECIPE["drill7"]
    op = new_op(s2, "drill", "OP2-03 #7 test row - chip-breaking peck 0.050, 0.002 in/rev (TIME EACH HOLE)", TD7)
    pp = op.parameters
    faces_param(op, "holeFaces", cyl_faces(coupon, 0.201, [(mx + 5.6, my + y) for y in (1.25, 2.0, 2.75, 3.5)]))
    set_p(pp, "tool_spindleSpeed", f"{RPM} rpm")
    set_p(pp, "tool_feedPlunge", mmpm(d7["feed_per_rev_cons"] * RPM))
    set_p(pp, "tool_feedRetract", mmpm(60))
    set_p(pp, "cycleType", "'chip-breaking'")
    set_p(pp, "peckingDepth", inch(d7["peck"]))
    set_p(pp, "accumulatedPeckingDepth", inch(d7["retract_every"]))
    set_p(pp, "drillTipThroughBottom", "true")
    set_p(pp, "breakThroughDepth", inch(0.020))
    set_p(pp, "bottomHeight_mode", "'from hole bottom'")

    # 1/8 helical bores: rough (0.005 radial left) then finish
    small = []
    for d in (4.3, 5.3, 6.4):
        small += cyl_faces(coupon, d / 25.4)
    big = cyl_faces(coupon, 8.0 / 25.4)  # dia 8 thru + dia 8 counterbore (> 2 x tool -> multiple radial passes)
    for tag, faces_, multi in (("dia 4.3/5.3/6.4 (+grid)", small, False), ("dia 8 thru + 8mm c'bore", big, True)):
        for stage, stock, pitch, feed in (("rough", e["bore"]["stock_r"], e["bore"]["pitch"], e["bore"]["feed"]),
                                          ("finish", 0.0, e["bore"]["finish_pitch"], e["bore"]["finish_feed"])):
            op = new_op(s2, "bore", f"OP2-04 Helical bore {stage} {tag}", T18)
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

    # adaptive ladder A-D (fixed DOC/WOC, feed rising)
    z_floor = ft - ev("ladder_depth") / IN
    for i, (tag, f_) in enumerate(zip("ABCD", q["ladder_feeds"])):
        x0 = mx + 0.35 + i * ev("ladder_pitch") / IN
        fl = planar_faces_at(coupon, z_floor, (x0 - 0.05, my - 0.05, x0 + ev("ladder_w") / IN + 0.05, my + 0.8))
        op = new_op(s2, "adaptive2d", f"OP2-05 Ladder {tag}: {f_} ipm, DOC 0.125, WOC 0.030", T14)
        pp = op.parameters
        pocket_param(op, "pockets", fl)
        set_p(pp, "pockets_detectOpenPockets", "false")
        feeds(pp, f_, q["plunge"], q["adaptive"]["ramp_feed"])
        set_p(pp, "optimalLoad", inch(q["adaptive"]["woc"]))
        set_p(pp, "doMultipleDepths", "true")
        set_p(pp, "maximumStepdown", inch(q["adaptive"]["doc"]))
        set_p(pp, "useStockToLeave", "false")
        set_p(pp, "rampType", "'helix'")
        set_p(pp, "rampAngle", f"{q['adaptive']['ramp_angle']} deg")
        set_p(pp, "helicalRampDiameter", inch(q["adaptive"]["helix_d"]))
        set_p(pp, "direction", "'climb'")

    # trochoidal / adaptive slot test
    slot_floor = planar_faces_at(coupon, ft - ev("slot_depth") / IN, (mx + 4.7, my + 1.1, mx + 5.3, my + 3.4))
    op = new_op(s2, "adaptive2d", "OP2-06 Slot test 0.375 wide x 0.10 deep (adaptive/trochoidal)", T14)
    pp = op.parameters
    pocket_param(op, "pockets", slot_floor)
    feeds(pp, q["adaptive"]["feed"], q["plunge"], q["adaptive"]["ramp_feed"])
    set_p(pp, "optimalLoad", inch(q["adaptive"]["woc"]))
    set_p(pp, "useStockToLeave", "false")
    set_p(pp, "rampType", "'helix'")
    set_p(pp, "helicalRampDiameter", inch(0.09))  # helix + tool must fit the 0.375 slot (0.09 + 0.25 = 0.34)
    set_p(pp, "rampAngle", f"{q['adaptive']['ramp_angle']} deg")

    # boss / pocket rough
    z_bp = ft - ev("boss_h") / IN
    recess_floor = planar_faces_at(coupon, z_bp, (mx + 1.2, my + 1.2, mx + 3.2, my + 3.2))
    pocket_floor = planar_faces_at(coupon, z_bp, (mx + 3.3, my + 1.6, mx + 4.5, my + 2.8))
    op = new_op(s2, "adaptive2d", "OP2-07 Boss + pocket rough (0.010 radial / 0.005 axial left)", T14)
    pp = op.parameters
    pocket_param(op, "pockets", recess_floor + pocket_floor)
    feeds(pp, q["adaptive"]["feed"], q["plunge"], q["adaptive"]["ramp_feed"])
    set_p(pp, "optimalLoad", inch(q["adaptive"]["woc"]))
    set_p(pp, "doMultipleDepths", "true")
    set_p(pp, "maximumStepdown", inch(q["adaptive"]["doc"]))
    set_p(pp, "useStockToLeave", "true")
    set_p(pp, "stockToLeave", inch(q["adaptive"]["stock_r"]))
    set_p(pp, "verticalStockToLeave", inch(q["adaptive"]["stock_a"]))
    set_p(pp, "rampType", "'helix'")
    set_p(pp, "helicalRampDiameter", inch(q["adaptive"]["helix_d"]))
    set_p(pp, "rampAngle", f"{q['adaptive']['ramp_angle']} deg")

    # wall finish: boss outside, recess wall, pocket wall - full depth, 0.010 radial, climb
    wall_chains = [loop_edges(recess_floor[0], True)] + inner_loops(recess_floor[0]) + [loop_edges(pocket_floor[0], True)]
    for spring in (False, True):
        nm = "OP2-08 Wall finish boss/recess/pocket (full depth, climb)" if not spring else \
            "OP2-08s SPRING PASS (suppressed - enable if walls measure big)"
        op = new_op(s2, "contour2d", nm, T14)
        pp = op.parameters
        chain_param(op, "contours", wall_chains)
        feeds(pp, q["wall"]["feed"], q["plunge"], q["adaptive"]["ramp_feed"])
        set_p(pp, "doMultipleDepths", "false")
        set_p(pp, "bottomHeight_mode", "'from contour'")
        set_p(pp, "bottomHeight_offset", inch(q["adaptive"]["stock_a"] + 0.001))  # stay off the unfinished floor
        if spring:
            op.isSuppressed = True

    # floor finish
    op = new_op(s2, "pocket2d", "OP2-09 Floor finish recess + pocket (0.005 axial)", T14)
    pp = op.parameters
    pocket_param(op, "pockets", recess_floor + pocket_floor)
    feeds(pp, q["floor"]["feed"], q["plunge"], q["adaptive"]["ramp_feed"])
    set_p(pp, "maximumStepover", inch(q["floor"]["stepover"]))
    set_p(pp, "doMultipleDepths", "false")
    set_p(pp, "useStockToLeave", "false")
    set_p(pp, "rampType", "'helix'")
    set_p(pp, "helicalRampDiameter", inch(0.15))

    # cutout: adaptive between part outline and channel, onion skin 0.010
    cbot = planar_faces_at(coupon, 0.0)[0]
    part_outline = loop_edges(cbot, True)
    fbot = planar_faces_at(frame, 0.0)[0]
    channel = inner_loops(fbot)
    channel = [lp for lp in channel if max(e.boundingBox.maxPoint.x for e in lp) / IN > L - 1.2 and
               min(e.boundingBox.minPoint.x for e in lp) / IN < 1.2][0]
    op = new_op(s2, "adaptive2d", "OP2-10 Cutout adaptive (stock-contour channel, 0.010 onion skin, 0.010 radial)", T14)
    pp = op.parameters
    chain_param(op, "pockets", [part_outline])
    set_p(pp, "useStockContours", "true")
    chain_param(op, "stockContours", [channel])
    feeds(pp, q["adaptive"]["feed"], q["plunge"], q["adaptive"]["ramp_feed"])
    set_p(pp, "optimalLoad", inch(q["adaptive"]["woc"]))
    set_p(pp, "doMultipleDepths", "true")
    set_p(pp, "maximumStepdown", inch(q["adaptive"]["doc"]))
    set_p(pp, "useStockToLeave", "true")
    set_p(pp, "stockToLeave", inch(q["adaptive"]["stock_r"]))
    set_p(pp, "verticalStockToLeave", inch(0))
    set_p(pp, "bottomHeight_mode", "'from wcs'")
    set_p(pp, "bottomHeight_offset", inch(0.010))
    set_p(pp, "rampType", "'helix'")
    set_p(pp, "helicalRampDiameter", inch(q["adaptive"]["helix_d"]))
    set_p(pp, "rampAngle", f"{q['adaptive']['ramp_angle']} deg")

    op = new_op(s2, "contour2d", "OP2-11 Cutout finish full depth -0.005 with 4 tabs (0.25 x 0.040)", T14)
    pp = op.parameters
    chain_param(op, "contours", [part_outline])
    feeds(pp, q["wall"]["feed"], q["plunge"], q["adaptive"]["ramp_feed"])
    set_p(pp, "doMultipleDepths", "false")
    set_p(pp, "bottomHeight_mode", "'from wcs'")
    set_p(pp, "bottomHeight_offset", inch(-0.005))
    set_p(pp, "group_tabs", "true")
    set_p(pp, "tabShape", "'rectangular'")
    set_p(pp, "tabPositioning", "'tabCount'")
    set_p(pp, "tabsPerContour", "4")
    set_p(pp, "tabWidth", inch(0.25))
    set_p(pp, "tabHeight", inch(0.040))

    # engrave labels (trace the engraved floor edges with the V-bit)
    eng_faces = planar_faces_at(coupon, ft - ev("engrave_depth") / IN)
    eng_chains = []
    for f in eng_faces:
        for lp in f.loops:
            eng_chains.append([e_ for e_ in lp.edges])
    op = new_op(s2, "trace", "OP2-12 Engrave labels (V90 trace, 0.010 deep) - suppress if EN_Labels suppressed", TV)
    pp = op.parameters
    chain_param(op, "curves", eng_chains)
    feeds(pp, RECIPE["vbit"]["feed"], RECIPE["vbit"]["plunge"], RECIPE["vbit"]["plunge"])
    try:
        set_p(pp, "doChamfer", "false")
    except Exception:
        pass

    # chamfer the part top edge (model chamfer CH_TopEdge)
    top_outer = []
    tf = [f for f in planar_faces_at(coupon, ft)]
    tf.sort(key=lambda f: -f.area)
    top_outer = loop_edges(tf[0], True)
    op = new_op(s2, "chamfer2d", "OP2-13 Chamfer part top edge 0.015 (V90)", TV)
    pp = op.parameters
    chain_param(op, "contours", [top_outer])
    feeds(pp, RECIPE["vbit"]["feed"], RECIPE["vbit"]["plunge"], RECIPE["vbit"]["plunge"])
    set_p(pp, "chamferWidth", inch(0.0))
    set_p(pp, "chamferTipOffset", inch(0.010))

    print("ops:", s1.operations.count, s2.operations.count)


def stage_generate():
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    fut = cam.generateAllToolpaths(False)
    import time
    t0 = time.time()
    while not fut.isGenerationCompleted and time.time() - t0 < 900:
        adsk.doEvents()
        time.sleep(0.2)
    rep = []
    for s in cam.setups:
        for op in s.allOperations:
            st = "SUPPRESSED" if op.isSuppressed else ("OK" if op.hasToolpath and op.isToolpathValid else "NO TOOLPATH")
            msg = ""
            if op.hasError:
                msg += " ERROR: " + str(op.error)
            if op.hasWarning:
                msg += " WARN: " + str(op.warning)
            rep.append(f"{op.name} | {st}{msg}")
    print("\n".join(rep))


def main(stage="aux"):
    {"aux": stage_aux, "tools": stage_tools, "cam": stage_cam, "generate": stage_generate}[stage]()


# =====================================================================================
# stage 'post' : one tool per NC file (Fusion personal licence), Carbide 3D (Grbl) post
# =====================================================================================
GROUPS = [  # (file name, setup prefix, op-name prefixes)
    ("OP1_01_face_1-4", "OP1", ["OP1-01"]),
    ("OP1_02_holes_1-8", "OP1", ["OP1-02", "OP1-03", "OP1-04", "OP1-05", "OP1-06"]),
    ("OP2_01a_faceRough_1-4", "OP2", ["OP2-01a"]),
    ("OP2_01b_faceFinish_1-4", "OP2", ["OP2-01b"]),
    ("OP2_02_spot_V90", "OP2", ["OP2-02"]),
    ("OP2_03_drill_no7", "OP2", ["OP2-03"]),
    ("OP2_04_bores_1-8", "OP2", ["OP2-04"]),
    ("OP2_05_mill_1-4", "OP2", ["OP2-05", "OP2-06", "OP2-07", "OP2-08 ", "OP2-09"]),
    ("OP2_06_cutout_1-4", "OP2", ["OP2-10", "OP2-11"]),
    ("OP2_07_engrave_chamfer_V90", "OP2", ["OP2-12", "OP2-13"]),
]


def stage_post():
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    pl = adsk.cam.CAMManager.get().libraryManager.postLibrary
    pq = pl.createQuery(adsk.cam.LibraryLocations.Fusion360LibraryLocation)
    pq.vendor = "Carbide 3D"
    cfg = [c for c in pq.execute() if "Grbl" in c.description][0]
    out_dir = os.path.join(WSL, "nc")
    report = []
    for fname, sprefix, prefixes in GROUPS:
        if os.path.exists(os.path.join(out_dir, fname + ".nc")):
            raise RuntimeError(f"{fname}.nc exists - not overwriting (bump the version)")
        setup = [s for s in cam.setups if s.name.startswith(sprefix)][0]
        ops = [o for o in setup.allOperations if any(o.name.startswith(p) for p in prefixes) and not o.isSuppressed]
        tools = {json.loads(o.tool.toJson())["post-process"]["number"] for o in ops}
        if len(tools) != 1:
            raise RuntimeError(f"{fname}: {len(tools)} tools - personal licence allows one")
        old = [n for n in cam.ncPrograms if n.name == fname]
        for n in old:
            n.deleteMe()
        ni = cam.ncPrograms.createInput()
        ni.displayName = fname
        ni.parameters.itemByName("nc_program_filename").value.value = fname
        ni.parameters.itemByName("nc_program_name").value.value = fname
        ni.parameters.itemByName("nc_program_output_folder").value.value = out_dir
        ni.parameters.itemByName("nc_program_openInEditor").value.value = False
        ni.parameters.itemByName("nc_program_comment").value.value = fname
        ni.operations = ops
        ncp = cam.ncPrograms.add(ni)
        ncp.postConfiguration = cfg
        opts = adsk.cam.NCProgramPostProcessOptions.create()
        ok = ncp.postProcess(opts)
        report.append((fname, ok, [o.name for o in ops]))
    for r in report:
        print(r[0], r[1], len(r[2]))


def stage_times(rapid_ipm=200.0):
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    rows = []
    for fname, sprefix, prefixes in GROUPS:
        setup = [s for s in cam.setups if s.name.startswith(sprefix)][0]
        ops = [o for o in setup.allOperations if any(o.name.startswith(p) for p in prefixes) and not o.isSuppressed]
        for o in ops:
            mt = cam.getMachiningTime(o, 100, rapid_ipm * 2.54, 0)
            rows.append({"file": fname, "op": o.name, "machining_s": mt.machiningTime, "total_s": mt.totalMachiningTime,
                         "feed_dist_in": mt.totalFeedDistance / IN, "rapid_dist_in": mt.totalRapidDistance / IN})
    out = os.path.join(WSL, "cad", "fusion_cycle_times_v1.json")
    open(out, "w").write(json.dumps(rows, indent=1))
    for r in rows:
        print(f"{r['file']:28s} {r['total_s'] / 60:6.2f} min  feed {r['feed_dist_in']:7.1f} in  {r['op']}")


_STAGES = {"post": stage_post, "times": stage_times}
_old_main = main


def main(stage="aux"):  # noqa: F811
    if stage in _STAGES:
        return _STAGES[stage]()
    return _old_main(stage)
