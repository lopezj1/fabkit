"""Extract bounding box, volume, planar levels and cylindrical features from STEP parts.

Usage: python -I step_features.py OUT_DIR file1.step [file2.step ...]
Requires OCP (pip install cadquery-ocp). All output in inches (STEP files are inch-modeled;
OCP reads them in mm and we convert).
"""
import json
import math
import sys
from collections import defaultdict

from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepGProp import BRepGProp
from OCP.Bnd import Bnd_Box
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane, GeomAbs_Cone
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

MM = 25.4


def load(path):
    r = STEPControl_Reader()
    if r.ReadFile(path) != IFSelect_RetDone:
        raise RuntimeError(f"cannot read {path}")
    r.TransferRoots()
    return r.OneShape()


def _lims(b):
    mn, mx = b.CornerMin(), b.CornerMax()
    return [v / MM for v in (mn.X(), mn.Y(), mn.Z(), mx.X(), mx.Y(), mx.Z())]


def bbox(shape):
    b = Bnd_Box()
    BRepBndLib.Add_s(shape, b)
    return _lims(b)


def face_bbox(face):
    b = Bnd_Box()
    BRepBndLib.Add_s(face, b)
    return _lims(b)


def analyse(path):
    shape = load(path)
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    vol = props.Mass() / MM ** 3
    bb = bbox(shape)
    cyl = []
    planes = defaultdict(float)
    cones = []
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    while exp.More():
        f = TopoDS.Face(exp.Current())
        s = BRepAdaptor_Surface(f)
        fb = face_bbox(f)
        fp = GProp_GProps()
        BRepGProp.SurfaceProperties_s(f, fp)
        area = fp.Mass() / MM ** 2
        t = s.GetType()
        if t == GeomAbs_Cylinder:
            c = s.Cylinder()
            ax = c.Axis()
            d = ax.Direction()
            loc = ax.Location()
            # internal (hole) if face normal points toward the axis: for a cylinder the
            # natural normal points outward; a REVERSED face therefore is a hole wall.
            internal = f.Orientation() == TopAbs_REVERSED
            span = s.LastUParameter() - s.FirstUParameter()
            cyl.append({
                "r_in": c.Radius() / MM,
                "d_mm": 2 * c.Radius(),
                "axis": [round(d.X(), 4), round(d.Y(), 4), round(d.Z(), 4)],
                "loc": [loc.X() / MM, loc.Y() / MM, loc.Z() / MM],
                "bbox": fb,
                "internal": internal,
                "arc_deg": math.degrees(span),
                "area": area,
            })
        elif t == GeomAbs_Plane:
            p = s.Plane()
            n = p.Axis().Direction()
            key = None
            if abs(abs(n.Z()) - 1) < 1e-6:
                key = ("Z", round(fb[2], 4))
            elif abs(abs(n.X()) - 1) < 1e-6:
                key = ("X", round(fb[0], 4))
            elif abs(abs(n.Y()) - 1) < 1e-6:
                key = ("Y", round(fb[1], 4))
            if key:
                planes[key] += area
        elif t == GeomAbs_Cone:
            co = s.Cone()
            cones.append({"semi_angle_deg": math.degrees(co.SemiAngle()),
                          "ref_r_mm": co.RefRadius(), "bbox": fb})
        exp.Next()
    return {"file": path, "bbox_in": bb, "size_in": [bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]],
            "volume_in3": vol, "cylinders": cyl,
            "planes": [{"normal": k[0], "level_in": k[1], "area_in2": v} for k, v in sorted(planes.items())],
            "cones": cones}


def group_holes(res):
    """Merge cylinder faces (often split in two half-faces) into features keyed by axis, centre and radius."""
    feats = {}
    for c in res["cylinders"]:
        ax = tuple(c["axis"])
        major = max(range(3), key=lambda i: abs(ax[i]))
        others = [i for i in range(3) if i != major]
        centre = tuple(round(c["loc"][i], 3) for i in others)
        k = (major, centre, round(c["d_mm"], 3), c["internal"])
        lo, hi = c["bbox"][major], c["bbox"][major + 3]
        if k in feats:
            f = feats[k]
            f["lo"], f["hi"] = min(f["lo"], lo), max(f["hi"], hi)
            f["arc_deg"] += c["arc_deg"]
        else:
            feats[k] = {"axis": "XYZ"[major], "centre": centre, "d_mm": round(c["d_mm"], 3),
                        "d_in": round(c["d_mm"] / MM, 4), "internal": c["internal"], "lo": lo, "hi": hi,
                        "arc_deg": c["arc_deg"]}
    return sorted(feats.values(), key=lambda f: (f["axis"], -f["d_mm"], f["centre"]))


def main():
    out_dir = sys.argv[1]
    summary = {}
    for p in sys.argv[2:]:
        res = analyse(p)
        res["features"] = group_holes(res)
        name = p.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        with open(f"{out_dir}/{name}.json", "w") as fh:
            json.dump(res, fh, indent=1)
        summary[name] = res
        sx, sy, sz = res["size_in"]
        print(f"\n=== {name}: {sx:.4f} x {sy:.4f} x {sz:.4f} in, vol {res['volume_in3']:.3f} in^3, "
              f"bbox min ({res['bbox_in'][0]:.3f},{res['bbox_in'][1]:.3f},{res['bbox_in'][2]:.3f})")
        print("  Z planes (level: area):", ", ".join(f"{q['level_in']:.4f}:{q['area_in2']:.2f}"
                                                for q in res["planes"] if q["normal"] == "Z"))
        full = [f for f in res["features"] if f["internal"] and f["arc_deg"] > 300]
        part = [f for f in res["features"] if not (f["internal"] and f["arc_deg"] > 300)]
        cnt = defaultdict(list)
        for f in full:
            cnt[(f["axis"], f["d_mm"], round(f["lo"], 4), round(f["hi"], 4))].append(f["centre"])
        print("  Full holes (axis, dia mm, dia in, z/axis range in, count):")
        for (a, d, lo, hi), cs in sorted(cnt.items(), key=lambda kv: (kv[0][0], -kv[0][1])):
            print(f"    {a} Ø{d:.3f} mm ({d / MM:.4f}\") {lo:.4f}..{hi:.4f}  x{len(cs)}  "
                  + " ".join(f"({c[0]:.3f},{c[1]:.3f})" for c in sorted(cs)))
        pr = defaultdict(int)
        for f in part:
            pr[(f["axis"], round(f["d_mm"] / MM / 2, 4), "int" if f["internal"] else "ext")] += 1
        print("  Partial arcs / external cylinders (axis, R in, type: count):",
              dict(sorted(pr.items())))
        if res["cones"]:
            cc = defaultdict(int)
            for c in res["cones"]:
                cc[round(c["semi_angle_deg"], 1)] += 1
            print("  Cones (semi-angle: count):", dict(cc))


if __name__ == "__main__":
    main()
