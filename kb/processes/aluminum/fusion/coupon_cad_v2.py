"""Al_DialIn_Coupon_v2 - ONE-SIDED parametric CAD (no flip, no dowels).

Run inside Fusion via the MCP loader. Builds into the ACTIVE design, which must be empty.
Model frame: origin = blank front-left corner at the BOTTOM of the raw plate (spoilboard), +Z up.
Raw stock spans z = 0 .. stock_thk. Part top = stock_thk - face_depth (faced in one setup).
Hold-down: 4 low edge clamps on the front/back edges of the blank (CAM aux bodies), + tabs on the cutout.

Test features (part-local X 0..part_L, Y 0..part_W):
  Ladders A-D  adaptive CLOSED pockets 1.0 x 0.70 x 0.25 (0.12 front wall), feed ladder (recipe q.ladder_feeds)
               (closed on purpose: Fusion 2D adaptive treats an open notch edge as air and cut 0.22 into the v1 walls)
  Ladder  E    same pocket, NYC CNC shallow-wide adaptive (DOC 0.030, WOC 0.230, 48 ipm)
  Facing field rear band, zones F1-F4 (F1 50% climb, F2 20%, F3 50% zigzag, F4 4-direction passes)
  G            1/8in 274Z adaptive pocket 0.75 x 0.70 x 0.125
  K1/K2        full-width slot grooves 0.26 x 1.4 x 0.120: DOC 0.015 (C3D contour) vs DOC 0.030 (cutout)
  boss / recess / pocket / trochoidal slot / helical-bore row / position grid / tap-drill spots (as v1)
"""
import adsk.core
import adsk.fusion

app = adsk.core.Application.get()
design = adsk.fusion.Design.cast(app.activeDocument.products.itemByProductType("DesignProductType"))
root = design.rootComponent
um = design.unitsManager
VI = adsk.core.ValueInput
P3 = adsk.core.Point3D

PARAMS = [
    ("stock_thk", "0.375 in", "raw plate thickness - MEASURE your plate and set this before CAM"),
    ("face_depth", "0.015 in", "total removed from the top (0.010 pre-face + 0.005 zone finish)"),
    ("part_top", "stock_thk - face_depth", "finished part top Z"),
    ("part_L", "7.0 in", "finished coupon length (X)"),
    ("part_W", "5.0 in", "finished coupon width (Y)"),
    ("margin_x", "1.0 in", "waste margin left/right"),
    ("margin_y", "0.75 in", "waste margin front/back (edge clamps bear here)"),
    ("blank_L", "part_L + 2 * margin_x", "blank length"),
    ("blank_W", "part_W + 2 * margin_y", "blank width"),
    ("corner_r", "0.25 in", "external corner radius (>= 1/4in tool radius: facing leaves no corner nub)"),
    ("chan_w", "0.375 in", "cutout channel width = 1.5 x 1/4in tool"),
    ("face_ext", "0.20 in", "facing boundaries extend this far past the part (tool stays off the frame)"),
    ("band_y", "3.80 in", "facing-field band starts at this part-local Y"),
    ("ladder_w", "1.0 in", "ladder notch length (X)"),
    ("ladder_y0", "0.12 in", "front wall between the part edge and the closed ladder pockets"),
    ("ladder_d", "0.70 in", "ladder pocket size in Y"),
    ("ladder_depth", "0.25 in", "ladder notch depth (Z) from faced top"),
    ("ladder_pitch", "1.30 in", "ladder notch pitch (5 notches A-E)"),
    ("inner_r", "0.15 in", "internal corner radius (> 1/4in tool radius)"),
    ("boss_size", "1.000 in", "square boss"),
    ("boss_h", "0.25 in", "boss height"),
    ("recess_size", "1.8 in", "clearance recess around the boss"),
    ("pkt_size", "1.000 in", "square pocket"),
    ("pkt_depth", "0.25 in", "square pocket depth"),
    ("slot_w", "0.375 in", "trochoidal slot width (1.5 x 1/4in tool)"),
    ("slot_L", "2.0 in", "trochoidal slot overall length"),
    ("slot_depth", "0.10 in", "trochoidal slot depth"),
    ("g_L", "0.75 in", "1/8in adaptive pocket G length (X)"),
    ("g_W", "0.70 in", "1/8in adaptive pocket G width (Y)"),
    ("g_depth", "0.125 in", "pocket G depth"),
    ("g_r", "0.08 in", "pocket G corner radius (> 1/8in tool radius)"),
    ("k_w", "0.26 in", "full-slot groove width (1/4in tool + 0.010)"),
    ("k_L", "1.40 in", "groove overall length"),
    ("k_depth", "0.120 in", "groove depth"),
    ("grid_X", "4.000 in", "position-grid X spacing"),
    ("grid_Y", "2.500 in", "position-grid Y spacing"),
    ("cb_d", "8 mm", "counterbore dia (HDZ plate rail-block screws)"),
    ("cb_depth", "0.197 in", "counterbore depth"),
    ("chamfer_w", "0.015 in", "edge chamfer"),
    ("engrave_depth", "0.010 in", "label engrave depth"),
    ("txt_h", "0.10 in", "label text height"),
]

_JIT = [0]


def jit():
    """Tiny unique offset so the solver never sees two points created with identical coordinates
    (Fusion treats that as an implicit alignment and rejects the second dimension)."""
    _JIT[0] += 1
    return 0.0013 * _JIT[0]


def ev(expr):
    """Evaluate an expression to internal cm."""
    return um.evaluateExpression(expr, "in")


def add_params():
    ups = design.userParameters
    for name, expr, comment in PARAMS:
        if ups.itemByName(name):
            raise RuntimeError(f"parameter {name} already exists - design is not empty")
        unit = "in"
        ups.add(name, VI.createByString(expr), unit, comment)


def offset_plane(expr, name):
    planes = root.constructionPlanes
    inp = planes.createInput()
    inp.setByOffset(root.xYConstructionPlane, VI.createByString(expr))
    pl = planes.add(inp)
    pl.name = name
    return pl


def new_sketch(plane, name):
    sk = root.sketches.add(plane)
    sk.name = name
    sk.isComputeDeferred = True
    return sk


def dim_dist(sk, p_a, p_b, horizontal, expr, text_pt):
    o = (adsk.fusion.DimensionOrientations.HorizontalDimensionOrientation if horizontal
         else adsk.fusion.DimensionOrientations.VerticalDimensionOrientation)
    d = sk.sketchDimensions.addDistanceDimension(p_a, p_b, o, text_pt)
    d.parameter.expression = expr
    return d


def rect(sk, x, y, w, h):
    """Fully constrained rectangle; x,y = lower-left corner; all args are expressions."""
    j = jit()
    x0, y0, ww, hh = ev(x) + j, ev(y) + 0.7 * j, ev(w) + 0.3 * j, ev(h) + 0.4 * j
    lines = sk.sketchCurves.sketchLines.addTwoPointRectangle(P3.create(x0, y0, 0), P3.create(x0 + ww, y0 + hh, 0))
    l0, l1 = lines.item(0), lines.item(1)
    dim_dist(sk, l0.startSketchPoint, l0.endSketchPoint, True, w, P3.create(x0 + ww / 2, y0 - 0.3, 0))
    dim_dist(sk, l1.startSketchPoint, l1.endSketchPoint, False, h, P3.create(x0 + ww + 0.3, y0 + hh / 2, 0))
    corner = l0.startSketchPoint
    dim_dist(sk, sk.originPoint, corner, True, x, P3.create(x0 / 2, y0 - 0.6, 0))
    dim_dist(sk, sk.originPoint, corner, False, y, P3.create(x0 - 0.6, y0 / 2, 0))
    return lines


def circle(sk, cx, cy, d):
    j = jit()
    x, y, dd = ev(cx) + j, ev(cy) + 0.7 * j, ev(d)
    c = sk.sketchCurves.sketchCircles.addByCenterRadius(P3.create(x, y, 0), dd / 2)
    dm = sk.sketchDimensions.addDiameterDimension(c, P3.create(x + dd, y + dd, 0))
    dm.parameter.expression = d
    dim_dist(sk, sk.originPoint, c.centerSketchPoint, True, cx, P3.create(x / 2, y + 0.2, 0))
    dim_dist(sk, sk.originPoint, c.centerSketchPoint, False, cy, P3.create(x + 0.2, y / 2, 0))
    return c


def slot_x(sk, cx, cy, w, extra):
    """Obround along X: centre (cx,cy), width w, centre-to-centre length 'extra'."""
    rect(sk, f"{cx} - ({extra}) / 2", f"{cy} - ({w}) / 2", extra, w)
    circle(sk, f"{cx} - ({extra}) / 2", cy, w)
    circle(sk, f"{cx} + ({extra}) / 2", cy, w)


def slot_y(sk, cx, cy, w, extra):
    rect(sk, f"{cx} - ({w}) / 2", f"{cy} - ({extra}) / 2", w, extra)
    circle(sk, cx, f"{cy} - ({extra}) / 2", w)
    circle(sk, cx, f"{cy} + ({extra}) / 2", w)


def all_profiles(sk):
    oc = adsk.core.ObjectCollection.create()
    for p in sk.profiles:
        oc.add(p)
    return oc


def extrude(profiles, dist_expr, op, name, bodies=None, negative=False):
    ex = root.features.extrudeFeatures
    inp = ex.createInput(profiles, op)
    ext = adsk.fusion.DistanceExtentDefinition.create(VI.createByString(dist_expr))
    d = (adsk.fusion.ExtentDirections.NegativeExtentDirection if negative
         else adsk.fusion.ExtentDirections.PositiveExtentDirection)
    inp.setOneSideExtent(ext, d)
    if bodies:
        inp.participantBodies = bodies
    f = ex.add(inp)
    f.name = name
    return f


def vertical_edges_at(body, pts, tol=0.02):
    """Vertical (Z) linear edges whose XY passes within tol cm of any (x,y) in pts (cm)."""
    oc = adsk.core.ObjectCollection.create()
    for e in body.edges:
        g = e.geometry
        if not isinstance(g, adsk.core.Line3D):
            continue
        s, t = g.startPoint, g.endPoint
        if abs(s.x - t.x) > 1e-6 or abs(s.y - t.y) > 1e-6:
            continue
        for (x, y) in pts:
            if abs(s.x - x) < tol and abs(s.y - y) < tol:
                oc.add(e)
                break
    return oc


def fillet(edges, r_expr, name):
    if edges.count == 0:
        raise RuntimeError(f"fillet {name}: no edges found")
    fs = root.features.filletFeatures
    inp = fs.createInput()
    try:
        inp.edgeSetInputs.addConstantRadiusEdgeSet(edges, VI.createByString(r_expr), True)
    except AttributeError:
        inp.addConstantRadiusEdgeSet(edges, VI.createByString(r_expr), True)
    f = fs.add(inp)
    f.name = name
    return f


def ring_profile(sk):
    for p in sk.profiles:
        if p.profileLoops.count == 2:
            return p
    raise RuntimeError(f"{sk.name}: no ring profile")


def build():
    if root.bRepBodies.count or root.sketches.count or design.timeline.count:
        raise RuntimeError("Active design is not empty - refusing to modify it")
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.InchDistanceUnits
    add_params()

    pl_top = offset_plane("part_top", "PL_PartTop")
    pl_stock = offset_plane("stock_thk", "PL_StockTop")

    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
    mx, my, L, W = ev("margin_x"), ev("margin_y"), ev("part_L"), ev("part_W")

    def px(v):
        return f"margin_x + {v}"

    def py(v):
        return f"margin_y + {v}"

    # ---- finished coupon body -------------------------------------------------------------
    sk = new_sketch(root.xYConstructionPlane, "SK_PartOutline")
    rect(sk, "margin_x", "margin_y", "part_L", "part_W")
    sk.isComputeDeferred = False
    f = extrude(sk.profiles.item(0), "part_top", NEW, "EX_Coupon")
    coupon = f.bodies.item(0)
    coupon.name = "Coupon"
    fillet(vertical_edges_at(coupon, [(mx, my), (mx + L, my), (mx, my + W), (mx + L, my + W)]),
           "corner_r", "FL_CouponCorners")

    # ---- waste frame (raw height, clamped at the edges) -------------------------------------
    sk = new_sketch(root.xYConstructionPlane, "SK_Frame")
    rect(sk, "0 in", "0 in", "blank_L", "blank_W")
    rect(sk, "margin_x - chan_w", "margin_y - chan_w", "part_L + 2 * chan_w", "part_W + 2 * chan_w")
    sk.isComputeDeferred = False
    f = extrude(ring_profile(sk), "stock_thk", NEW, "EX_Frame")
    frame = f.bodies.item(0)
    frame.name = "Frame"
    c = ev("chan_w")
    fillet(vertical_edges_at(frame, [(mx - c, my - c), (mx + L + c, my - c), (mx - c, my + W + c),
                                     (mx + L + c, my + W + c)]), "corner_r + chan_w", "FL_ChannelCorners")

    # ---- facing boundaries (CAM only) --------------------------------------------------------
    sk = new_sketch(pl_top, "SK_FacePre")  # whole top, pre-face 0.010
    rect(sk, "margin_x - face_ext", "margin_y - face_ext", "part_L + 2 * face_ext", "part_W + 2 * face_ext")
    sk.isComputeDeferred = False
    sk = new_sketch(pl_top, "SK_FaceF0")  # general area (front + middle), finish at baseline F1 params
    rect(sk, "margin_x - face_ext", "margin_y - face_ext", "part_L + 2 * face_ext", "band_y + face_ext")
    sk.isComputeDeferred = False
    zx = ["margin_x - face_ext", "margin_x + part_L / 4", "margin_x + part_L / 2", "margin_x + 3 * part_L / 4",
          "margin_x + part_L + face_ext"]
    for i in range(4):
        sk = new_sketch(pl_top, f"SK_FaceF{i + 1}")
        rect(sk, zx[i], "margin_y + band_y", f"({zx[i + 1]}) - ({zx[i]})", "part_W - band_y + face_ext")
        sk.isComputeDeferred = False

    # ---- ladder A-E: closed pockets behind a 0.12 front wall ----------------------------------
    sk = new_sketch(pl_top, "SK_Ladder")
    for i in range(5):
        rect(sk, px(f"0.35 in + {i} * ladder_pitch"), py("ladder_y0"), "ladder_w", "ladder_d")
    sk.isComputeDeferred = False
    extrude(all_profiles(sk), "ladder_depth", CUT, "CUT_Ladder", [coupon], negative=True)
    pts = []
    for i in range(5):
        x0 = mx + ev("0.35 in") + i * ev("ladder_pitch")
        y0, y1 = my + ev("ladder_y0"), my + ev("ladder_y0 + ladder_d")
        pts += [(x0, y0), (x0 + ev("ladder_w"), y0), (x0, y1), (x0 + ev("ladder_w"), y1)]
    fillet(vertical_edges_at(coupon, pts), "inner_r", "FL_LadderCorners")

    # ---- boss in a clearance recess ------------------------------------------------------------
    sk = new_sketch(pl_top, "SK_BossRecess")
    rect(sk, px("1.3 in"), py("1.3 in"), "recess_size", "recess_size")
    rect(sk, px("1.3 in + (recess_size - boss_size) / 2"), py("1.3 in + (recess_size - boss_size) / 2"),
         "boss_size", "boss_size")
    sk.isComputeDeferred = False
    extrude(ring_profile(sk), "boss_h", CUT, "CUT_BossRecess", [coupon], negative=True)
    r0, rs = ev("1.3 in"), ev("recess_size")
    fillet(vertical_edges_at(coupon, [(mx + r0, my + r0), (mx + r0 + rs, my + r0), (mx + r0, my + r0 + rs),
                                      (mx + r0 + rs, my + r0 + rs)]), "inner_r", "FL_RecessCorners")

    # ---- square pocket -------------------------------------------------------------------------
    sk = new_sketch(pl_top, "SK_SquarePocket")
    rect(sk, px("3.9 in - pkt_size / 2"), py("2.2 in - pkt_size / 2"), "pkt_size", "pkt_size")
    sk.isComputeDeferred = False
    extrude(sk.profiles.item(0), "pkt_depth", CUT, "CUT_SquarePocket", [coupon], negative=True)
    c0x, c0y, ps = mx + ev("3.9 in"), my + ev("2.2 in"), ev("pkt_size") / 2
    fillet(vertical_edges_at(coupon, [(c0x - ps, c0y - ps), (c0x + ps, c0y - ps), (c0x - ps, c0y + ps),
                                      (c0x + ps, c0y + ps)]), "inner_r", "FL_PocketCorners")

    # ---- trochoidal slot (along Y) ---------------------------------------------------------------
    sk = new_sketch(pl_top, "SK_SlotTest")
    slot_y(sk, px("5.0 in"), py("2.25 in"), "slot_w", "slot_L - slot_w")
    sk.isComputeDeferred = False
    extrude(all_profiles(sk), "slot_depth", CUT, "CUT_SlotTest", [coupon], negative=True)

    # ---- G: 1/8in adaptive pocket ------------------------------------------------------------------
    sk = new_sketch(pl_top, "SK_PocketG")
    rect(sk, px("6.1 in"), py("1.0 in"), "g_L", "g_W")
    sk.isComputeDeferred = False
    extrude(sk.profiles.item(0), "g_depth", CUT, "CUT_PocketG", [coupon], negative=True)
    gx, gy, gl, gw = mx + ev("6.1 in"), my + ev("1.0 in"), ev("g_L"), ev("g_W")
    fillet(vertical_edges_at(coupon, [(gx, gy), (gx + gl, gy), (gx, gy + gw), (gx + gl, gy + gw)]),
           "g_r", "FL_PocketG")

    # ---- K1/K2 full-slot grooves (along Y) ---------------------------------------------------------
    sk = new_sketch(pl_top, "SK_GroovesK")
    for x in ("6.25 in", "6.70 in"):
        slot_y(sk, px(x), py("2.70 in"), "k_w", "k_L - k_w")
    sk.isComputeDeferred = False
    extrude(all_profiles(sk), "k_depth", CUT, "CUT_GroovesK", [coupon], negative=True)

    # ---- through holes: helical-bore row, position grid, #7 spots, tap-drill spots ------------------
    sk = new_sketch(pl_top, "SK_HolesThru")
    for x, d in [("1.55 in", "4.3 mm"), ("2.10 in", "5.3 mm"), ("2.65 in", "6.4 mm"), ("3.20 in", "8.0 mm"),
                 ("3.75 in", "4.3 mm")]:
        circle(sk, px(x), py("3.45 in"), d)
    for x, y in [("1.0 in", "1.15 in"), ("1.0 in + grid_X", "1.15 in"), ("1.0 in", "1.15 in + grid_Y"),
                 ("1.0 in + grid_X", "1.15 in + grid_Y")]:
        circle(sk, px(x), py(y), "4.3 mm")
    for y in ["1.25 in", "2.0 in", "2.75 in", "3.5 in"]:
        circle(sk, px("5.6 in"), py(y), "0.201 in")
    for y, d in [("1.5 in", "2.5 mm"), ("2.0 in", "3.3 mm"), ("2.5 in", "4.2 mm"), ("3.0 in", "6.8 mm")]:
        circle(sk, px("0.45 in"), py(y), d)
    sk.isComputeDeferred = False
    extrude(all_profiles(sk), "part_top", CUT, "CUT_HolesThru", [coupon], negative=True)

    sk = new_sketch(pl_top, "SK_CBore")
    circle(sk, px("3.75 in"), py("3.45 in"), "cb_d")
    sk.isComputeDeferred = False
    extrude(all_profiles(sk), "cb_depth", CUT, "CUT_CBore", [coupon], negative=True)

    # ---- edge chamfer on the top outer loop ---------------------------------------------------------
    top_face = None
    for fc in coupon.faces:
        g = fc.geometry
        if isinstance(g, adsk.core.Plane) and abs(fc.pointOnFace.z - ev("part_top")) < 1e-4:
            if top_face is None or fc.area > top_face.area:
                top_face = fc
    outer = [lp for lp in top_face.loops if lp.isOuter][0]
    edges = adsk.core.ObjectCollection.create()
    for e in outer.edges:
        edges.add(e)
    ch = root.features.chamferFeatures
    try:
        ci = ch.createInput2()
        ci.chamferEdgeSets.addEqualDistanceChamferEdgeSet(edges, VI.createByString("chamfer_w"), True)
    except AttributeError:
        ci = ch.createInput(edges, True)
        ci.setToEqualDistance(VI.createByString("chamfer_w"))
    cf = ch.add(ci)
    cf.name = "CH_TopEdge"

    # ---- engraved labels ----------------------------------------------------------------------------
    sk = new_sketch(pl_top, "SK_Labels")
    th = ev("txt_h")
    labels = []
    for i, t in enumerate("ABCDE"):
        x = mx + ev("0.35 in") + i * ev("ladder_pitch") + ev("ladder_w") / 2
        labels.append((t, x, my + ev("0.95 in")))
    for x, t in [("1.55 in", "4.3"), ("2.10 in", "5.3"), ("2.65 in", "6.4"), ("3.20 in", "8"), ("3.75 in", "CB")]:
        labels.append((t, mx + ev(x), my + ev("3.71 in")))
    for i in range(4):
        labels.append((f"F{i + 1}", mx + (i + 0.5) * L / 4, my + W - ev("0.14 in")))
    labels += [("G", mx + ev("6.475 in"), my + ev("1.82 in")),
               ("K1", mx + ev("6.25 in"), my + ev("3.55 in")), ("K2", mx + ev("6.70 in"), my + ev("3.55 in"))]
    texts = adsk.core.ObjectCollection.create()
    for t, x, y in labels:
        w = th * (0.75 * len(t) + 0.3)
        ti = sk.sketchTexts.createInput2(t, th)
        ti.setAsMultiLine(P3.create(x - w / 2, y - th * 0.6, 0), P3.create(x + w / 2, y + th * 0.6, 0),
                          adsk.core.HorizontalAlignments.CenterHorizontalAlignment,
                          adsk.core.VerticalAlignments.MiddleVerticalAlignment, 0)
        texts.add(sk.sketchTexts.add(ti))
    sk.isComputeDeferred = False
    extrude(texts, "engrave_depth", CUT, "EN_Labels", [coupon], negative=True)

    for b in (coupon, frame):
        bb = b.boundingBox
        print(f"{b.name}: vol {b.volume / 2.54 ** 3:.4f} in3, bbox ({bb.minPoint.x / 2.54:.3f},{bb.minPoint.y / 2.54:.3f},"
              f"{bb.minPoint.z / 2.54:.3f})-({bb.maxPoint.x / 2.54:.3f},{bb.maxPoint.y / 2.54:.3f},{bb.maxPoint.z / 2.54:.3f})")
    bad = [design.timeline.item(i) for i in range(design.timeline.count)
           if design.timeline.item(i).healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState]
    print("timeline items:", design.timeline.count, "unhealthy:", [(t.name, t.errorOrWarningMessage) for t in bad])


def main():
    build()
