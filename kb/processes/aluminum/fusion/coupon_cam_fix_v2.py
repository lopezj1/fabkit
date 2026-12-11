"""v2 fix for Al_DialIn_Coupon_v1 CAM: OP2-10 cutout adaptive was pocketing INSIDE the part outline.

Fix: pocket chains = [channel outer boundary (frame inner loop), part outline]  -> part becomes an island,
no stock contours. Regenerates OP2-10/OP2-11 and re-posts ONLY the cutout NC program to a new _v2 folder.
Load from Fusion with exec(); main(stage) with stage in ("fix", "post").
"""
import os
import re

import adsk.cam
import adsk.core
import adsk.fusion

V1 = r"<SHAPEOKO_PARAMS>\cad\scripts\coupon_cam_v1.py"
_g = {"__name__": "coupon_cam_v1"}
exec(compile(open(V1).read(), V1, "exec"), _g)

app = adsk.core.Application.get()


def _cam():
    return adsk.cam.CAM.cast(app.activeDocument.products.itemByProductType("CAMProductType"))


def _op(prefix):
    for s in _cam().setups:
        for o in s.allOperations:
            if o.name.startswith(prefix):
                return o
    raise RuntimeError(prefix + " not found")


def stage_fix():
    coupon, frame = _g["body"]("Coupon"), _g["body"]("Frame")
    L = _g["ev"]("margin_x * 2 + part_L") / _g["IN"]
    part_outline = _g["loop_edges"](_g["planar_faces_at"](coupon, 0.0)[0], True)
    fbot = _g["planar_faces_at"](frame, 0.0)[0]
    channel = [lp for lp in _g["inner_loops"](fbot)
               if max(e.boundingBox.maxPoint.x for e in lp) / _g["IN"] > L - 1.2
               and min(e.boundingBox.minPoint.x for e in lp) / _g["IN"] < 1.2][0]
    op = _op("OP2-10")
    op.name = "OP2-10 Cutout adaptive (part outline REVERSED = machine outside, channel stock contour) v3"
    _g["set_p"](op.parameters, "useStockContours", "true")
    _g["chain_param"](op, "stockContours", [channel])
    pv = op.parameters.itemByName("pockets").value
    cs = pv.getCurveSelections()
    cs.clear()
    ch = cs.createNewChainSelection()
    ch.inputGeometry = part_outline
    ch.isReverted = REVERT
    pv.applyCurveSelections(cs)
    print("part chain isReverted =", REVERT)
    fut = _cam().generateToolpath(adsk.core.ObjectCollection.createWithArray([op, _op("OP2-11")]))
    while not fut.isGenerationCompleted:
        adsk.doEvents()
    for o in (op, _op("OP2-11")):
        print(o.name, "valid" if o.hasToolpath and o.isToolpathValid else "NO TOOLPATH", o.generatingMessage if hasattr(o, "generatingMessage") else "")


REVERT = True
OUT_TAG = "Al_DialIn_Coupon_v4_inch"
ROUGH_NAME = "OP2-10c Cutout rough: 2D contour slot+widen 2 radial passes, DOC 0.030 @ 20 ipm, 0.010 radial, 0.010 onion skin (v4)"


def stage_contour():
    """v4: replace the adaptive (Fusion lets it run outside the stock contour into the solid frame) with a
    2D contour: roughing pass at 0.135 + 0.110 offset and a pass at 0.135 (tool edge max 0.370 < 0.375 channel)."""
    coupon = _g["body"]("Coupon")
    part_outline = _g["loop_edges"](_g["planar_faces_at"](coupon, 0.0)[0], True)
    fin = _op("OP2-11")
    ada = _op("OP2-10 ")
    s2 = fin.parentSetup
    old = [o for o in s2.allOperations if o.name.startswith("OP2-10c")]
    for o in old:
        o.deleteMe()
    op = _g["new_op"](s2, "contour2d", ROUGH_NAME, fin.tool)
    op.moveBefore(fin)
    # same chain + direction as the (correct, outside) finish contour
    src = fin.parameters.itemByName("contours").value.getCurveSelections()
    pv = op.parameters.itemByName("contours").value
    cs = pv.getCurveSelections()
    cs.clear()
    ch = cs.createNewChainSelection()
    ch.inputGeometry = part_outline
    ch.isReverted = src.item(0).isReverted
    pv.applyCurveSelections(cs)
    pp = op.parameters
    sp, ip = _g["set_p"], _g["inch"]
    _g["feeds"](pp, 20.0, 5.0, 10.0)
    sp(pp, "doMultipleDepths", "true")
    sp(pp, "maximumStepdown", ip(0.030))
    sp(pp, "useEvenStepdowns", "true")
    sp(pp, "doRoughingPasses", "true")
    sp(pp, "maximumStepover", ip(0.110))
    sp(pp, "maximumRoughingSteps", "1")
    sp(pp, "useStockToLeave", "true")
    sp(pp, "stockToLeave", ip(0.010))
    sp(pp, "verticalStockToLeave", ip(0.0))
    sp(pp, "bottomHeight_mode", "'from wcs'")
    sp(pp, "bottomHeight_offset", ip(0.010))
    sp(pp, "doLeadIn", "false")
    sp(pp, "doLeadOut", "false")
    sp(pp, "doRamp", "true")
    sp(pp, "rampAngle", "2 deg")
    ada.isSuppressed = True
    fut = _cam().generateToolpath(adsk.core.ObjectCollection.createWithArray([op]))
    while not fut.isGenerationCompleted:
        adsk.doEvents()
    print(op.name, "valid" if op.hasToolpath and op.isToolpathValid else "NO TOOLPATH",
          "| adaptive suppressed:", ada.isSuppressed, "| order:", [o.name[:7] for o in s2.allOperations if o.name.startswith("OP2-1")])
    ncp = [n for n in _cam().ncPrograms if n.name == "OP2_06_cutout_1-4"][0]
    ncp.operations = [op, fin]
    print("ncp ops:", [o.name[:7] for o in ncp.filteredOperations])


def stage_post():
    cam = _cam()
    ncp = [n for n in cam.ncPrograms if n.name == "OP2_06_cutout_1-4"][0]
    folder = ncp.parameters.itemByName("nc_program_output_folder")
    old = folder.expression
    new = re.sub(r"Al_DialIn_Coupon_v\d+_inch", OUT_TAG, old)
    if new == old:
        raise RuntimeError("unexpected output folder " + old)
    folder.expression = new
    path = new.strip("'\"")
    if os.path.exists(os.path.join(path, "OP2_06_cutout_1-4.nc")):
        raise RuntimeError("v2 file exists - not overwriting")
    ok = ncp.postProcess(adsk.cam.NCProgramPostProcessOptions.create())
    print("posted", ok, path, ncp.parameters.itemByName("nc_program_unit").expression)


def main(stage="fix", revert=True):
    global REVERT
    REVERT = revert
    {"fix": stage_fix, "post": stage_post, "contour": stage_contour}[stage]()
