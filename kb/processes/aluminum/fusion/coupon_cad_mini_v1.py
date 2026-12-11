"""Al_DialIn_Coupon_Mini_v1 - baseline dial-in coupon, one-sided, painter's tape + CA glue workholding.

Run inside Fusion via the MCP loader. Builds into the ACTIVE design, which must be empty.
Model frame: origin = blank front-left corner at the BOTTOM of the raw plate, +Z up. Raw stock z = 0 .. stock_thk.
Part top = stock_thk - face_depth. Cutout leaves an onion skin (no tabs, no clamps).

Features (part-local X 0..part_L, Y 0..part_W):
  Facing   F1 left half 50% stepover / F2 right half 20% stepover
  Ladder   A 30 ipm, B 50 ipm (DOC 0.125, WOC 0.030), E 48 ipm shallow-wide (DOC 0.030, WOC 0.230)
           OPEN notches at the front edge. Each notch is cut from SK_Ladder, a closed profile that runs
           ladder_ext past the part edge; CAM uses the same closed profile as the adaptive boundary, so the
           tool can never leave the notch (v1/v2 used the floor face and Fusion treated the open edge as air).
  Boss     0.750 square in a 1.500 recess, 0.25 deep (wall finish + deflection, inside and outside walls)
  Holes    helical bores 4.3 / 5.3 / 6.4 / 8.0 mm thru + 8 mm counterbore on a 4.3 hole
"""
import math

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
    ("face_depth", "0.015 in", "total removed from the top (0.010 pre-face + 0.005 finish)"),
    ("part_top", "stock_thk - face_depth", "finished part top Z"),
    ("part_L", "4.0 in", "coupon length (X)"),
    ("part_W", "2.75 in", "coupon width (Y)"),
    ("margin", "0.5 in", "waste margin all round (tape + CA, no clamps)"),
    ("blank_L", "part_L + 2 * margin", "blank length"),
    ("blank_W", "part_W + 2 * margin", "blank width"),
    ("corner_r", "0.25 in", "external corner radius (>= 1/4in tool radius)"),
    ("chan_w", "0.375 in", "cutout channel width = 1.5 x 1/4in tool"),
    ("face_ext", "0.20 in", "facing boundaries extend this far past the part"),
    ("ladder_w", "1.0 in", "ladder notch length (X)"),
    ("ladder_d", "0.70 in", "ladder notch depth into the part (Y), open at the front edge"),
    ("ladder_depth", "0.25 in", "ladder notch depth (Z) from the faced top"),
    ("ladder_pitch", "1.20 in", "ladder notch pitch"),
    ("ladder_x0", "0.30 in", "first notch from the part's left edge"),
    ("ladder_ext", "0.10 in", "notch boundary runs this far past the part's front edge (into the channel)"),
    ("inner_r", "0.15 in", "notch back-corner radius (> 1/4in tool radius)"),
    ("boss_size", "0.750 in", "square boss (0-1in mic)"),
    ("boss_h", "0.25 in", "boss height"),
    ("recess_size", "1.5 in", "recess around the boss (gap 0.375 = 1.5 x tool)"),
    ("cb_d", "8 mm", "counterbore dia"),
    ("cb_depth", "0.197 in", "counterbore depth"),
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


def notch_profile(sk, x0, y_front, w, d, ext, r):
    """Closed notch boundary in cm: front edge 'ext' past the part edge, back corners radius r."""
    lines, arcs = sk.sketchCurves.sketchLines, sk.sketchCurves.sketchArcs
    x1, ya, yb = x0 + w, y_front - ext, y_front + d
    lab = lines.addByTwoPoints(P3.create(x0, ya, 0), P3.create(x1, ya, 0))
    lbc = lines.addByTwoPoints(lab.endSketchPoint, P3.create(x1, yb - r, 0))
    a1 = arcs.addByCenterStartSweep(P3.create(x1 - r, yb - r, 0), lbc.endSketchPoint, math.pi / 2)
    lde = lines.addByTwoPoints(a1.endSketchPoint, P3.create(x0 + r, yb, 0))
    a2 = arcs.addByCenterStartSweep(P3.create(x0 + r, yb - r, 0), lde.endSketchPoint, math.pi / 2)
    lines.addByTwoPoints(a2.endSketchPoint, lab.startSketchPoint)


def build():
    if root.bRepBodies.count or root.sketches.count or design.timeline.count:
        raise RuntimeError("Active design is not empty - refusing to modify it")
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.InchDistanceUnits
    add_params()
    pl_top = offset_plane("part_top", "PL_PartTop")
    offset_plane("stock_thk", "PL_StockTop")
    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
    m, L, W = ev("margin"), ev("part_L"), ev("part_W")

    def px(v):
        return f"margin + {v}"

    def py(v):
        return f"margin + {v}"

    sk = new_sketch(root.xYConstructionPlane, "SK_PartOutline")
    rect(sk, "margin", "margin", "part_L", "part_W")
    sk.isComputeDeferred = False
    coupon = extrude(sk.profiles.item(0), "part_top", NEW, "EX_Coupon").bodies.item(0)
    coupon.name = "Coupon"
    fillet(vertical_edges_at(coupon, [(m, m), (m + L, m), (m, m + W), (m + L, m + W)]), "corner_r", "FL_CouponCorners")

    sk = new_sketch(root.xYConstructionPlane, "SK_Frame")
    rect(sk, "0 in", "0 in", "blank_L", "blank_W")
    rect(sk, "margin - chan_w", "margin - chan_w", "part_L + 2 * chan_w", "part_W + 2 * chan_w")
    sk.isComputeDeferred = False
    frame = extrude(ring_profile(sk), "stock_thk", NEW, "EX_Frame").bodies.item(0)
    frame.name = "Frame"
    c = ev("chan_w")
    fillet(vertical_edges_at(frame, [(m - c, m - c), (m + L + c, m - c), (m - c, m + W + c), (m + L + c, m + W + c)]),
           "corner_r + chan_w", "FL_ChannelCorners")

    sk = new_sketch(pl_top, "SK_FacePre")
    rect(sk, "margin - face_ext", "margin - face_ext", "part_L + 2 * face_ext", "part_W + 2 * face_ext")
    sk.isComputeDeferred = False
    sk = new_sketch(pl_top, "SK_FaceF1")
    rect(sk, "margin - face_ext", "margin - face_ext", "part_L / 2 + face_ext", "part_W + 2 * face_ext")
    sk.isComputeDeferred = False
    sk = new_sketch(pl_top, "SK_FaceF2")
    rect(sk, "margin + part_L / 2", "margin - face_ext", "part_L / 2 + face_ext", "part_W + 2 * face_ext")
    sk.isComputeDeferred = False

    # open ladder notches: closed boundary (also the CAM adaptive boundary)
    sk = new_sketch(pl_top, "SK_Ladder")
    for i in range(3):
        notch_profile(sk, m + ev("ladder_x0") + i * ev("ladder_pitch"), m, ev("ladder_w"), ev("ladder_d"),
                      ev("ladder_ext"), ev("inner_r"))
    sk.isComputeDeferred = False
    extrude(all_profiles(sk), "ladder_depth", CUT, "CUT_Ladder", [coupon], negative=True)

    sk = new_sketch(pl_top, "SK_BossRecess")
    rect(sk, px("0.3 in"), py("1.0 in"), "recess_size", "recess_size")
    rect(sk, px("0.3 in + (recess_size - boss_size) / 2"), py("1.0 in + (recess_size - boss_size) / 2"),
         "boss_size", "boss_size")
    sk.isComputeDeferred = False
    extrude(ring_profile(sk), "boss_h", CUT, "CUT_BossRecess", [coupon], negative=True)
    r0, r1, rs = ev("0.3 in"), ev("1.0 in"), ev("recess_size")
    fillet(vertical_edges_at(coupon, [(m + r0, m + r1), (m + r0 + rs, m + r1), (m + r0, m + r1 + rs),
                                      (m + r0 + rs, m + r1 + rs)]), "inner_r", "FL_RecessCorners")

    sk = new_sketch(pl_top, "SK_HolesThru")
    for x, d in [("2.20 in", "4.3 mm"), ("2.65 in", "5.3 mm"), ("3.10 in", "6.4 mm"), ("3.60 in", "8.0 mm")]:
        circle(sk, px(x), py("2.20 in"), d)
    circle(sk, px("3.60 in"), py("1.35 in"), "4.3 mm")
    sk.isComputeDeferred = False
    extrude(all_profiles(sk), "part_top", CUT, "CUT_HolesThru", [coupon], negative=True)
    sk = new_sketch(pl_top, "SK_CBore")
    circle(sk, px("3.60 in"), py("1.35 in"), "cb_d")
    sk.isComputeDeferred = False
    extrude(all_profiles(sk), "cb_depth", CUT, "CUT_CBore", [coupon], negative=True)

    for b in (coupon, frame):
        bb = b.boundingBox
        print(f"{b.name}: vol {b.volume / 2.54 ** 3:.4f} in3, bbox ({bb.minPoint.x / 2.54:.3f},{bb.minPoint.y / 2.54:.3f},"
              f"{bb.minPoint.z / 2.54:.3f})-({bb.maxPoint.x / 2.54:.3f},{bb.maxPoint.y / 2.54:.3f},{bb.maxPoint.z / 2.54:.3f})")
    bad = [design.timeline.item(i) for i in range(design.timeline.count)
           if design.timeline.item(i).healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState]
    print("timeline items:", design.timeline.count, "unhealthy:", [(t.name, t.errorOrWarningMessage) for t in bad])


def main():
    build()
