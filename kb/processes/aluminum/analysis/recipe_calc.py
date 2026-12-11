"""Single source of truth for the aluminium recipe and the source comparison.

python3 recipe_calc.py  -> writes recipe.json (read by the Fusion CAM/tool-library scripts) and
                           recipe_tables.md (pasted into aluminum_recipe.md)

Formulas
  feed (ipm)            = f_z x flutes x RPM
  radial chip thinning  : for ae/D < 0.5, h_eff = f_z * 2*sqrt(r - r^2), r = ae/D  (r >= 0.5 -> h_eff = f_z)
                          (GitBook "Feeds & speeds", chip-thinning formula, inverted)
  MRR                   = WOC x DOC x feed
  power (hp)            = MRR / K, K(6061-T6) = 3.34 in^3/min/hp  (GitBook)
  torque (lbf.in)       = W x 84.5 / RPM ; tangential force = torque / radius (GitBook)
"""
import json
import math

K_6061 = 3.34  # in^3/min per hp (GitBook feeds & speeds page)
RPM = 16000     # DeWalt DWP611 dial 1


def thin(r):
    """effective chip / programmed chip for radial engagement r = ae/D"""
    if r >= 0.5:
        return 1.0
    return 2 * math.sqrt(r - r * r)


def h_eff(fz, woc, d):
    return fz * thin(woc / d)


def row(name, d, flutes, rpm, feed, doc, woc, note=""):
    fz = feed / (flutes * rpm)
    he = h_eff(fz, woc, d) if woc else fz
    mrr = (woc or d) * doc * feed
    hp = mrr / K_6061
    w = hp * 745.7
    force = (w * 84.5 / rpm) / (d / 2) if rpm else float("nan")
    return {"name": name, "D": d, "flutes": flutes, "rpm": rpm, "feed_ipm": round(feed, 1),
            "fz": round(fz, 5), "woc": woc, "woc_pct": round(100 * (woc or d) / d), "doc": doc,
            "thinning_factor": round(thin((woc or d) / d), 3), "h_eff": round(he, 5),
            "mrr": round(mrr, 3), "watts": round(w), "force_lbf": round(force, 1), "note": note}


# --------------------------------------------------------------------------------------------
# Source comparison (normalised). Each entry: the source's numbers as stated, then normalised.
# --------------------------------------------------------------------------------------------
SOURCES = [
    # Carbide 3D #MaterialMonday (RH4AXz_rtPo) - 6061-T6
    ("C3D video", "102Z 1/8in 2FL pocket", 0.125, 2, 10000, 20, 0.012, 0.0625, "Makita/Nomad 10k; 50% stepover"),
    ("C3D video", "102Z 1/8in 2FL adaptive", 0.125, 2, 10000, 30, 0.030, 0.012, "optimal load 0.012"),
    ("C3D video", "102Z 1/8in 2FL contour", 0.125, 2, 10000, 20, 0.010, 0.125, "contour = slot when cutting out"),
    ("C3D video", "102Z adaptive scaled x1.6 to 16k", 0.125, 2, 16000, 48, 0.030, 0.012, "video: 'move 60% faster' for DeWalt"),
    ("C3D video", "112Z 1/16in 2FL pocket/contour", 0.0625, 2, 10000, 14, 0.008, 0.03125, "50% +/-10% stepover"),
    ("C3D video", "112Z 1/16in 2FL adaptive", 0.0625, 2, 10000, 20, 0.020, 0.009, "optimal load 0.009"),
    ("C3D video", "201Z 1/4in 3FL pocket", 0.25, 3, 16000, 48, 0.015, 0.125, "'chip load of 1 thou', 50%"),
    ("C3D video", "201Z 1/4in 3FL adaptive", 0.25, 3, 16000, 96, 0.075, 0.025, "'2 thou chip load'; tool pulled out of collet"),
    # NYC CNC (b8CndwnfoCM)
    ("NYC CNC", "Datron 6mm 1FL shallow adaptive", 0.236, 1, 25000, 75, 0.030, 0.23, "Makita/VESC; ~100% WOC"),
    ("NYC CNC", "Datron 6mm 1FL deep adaptive", 0.236, 1, 25000, 50, 0.250, 0.040, "chatter; same MRR as shallow"),
    ("NYC CNC", "Datron 6mm 1FL 'old' adaptive", 0.236, 1, 25000, 50, 0.100, 0.040, "his old recipe; < half the MRR"),
    ("NYC CNC", "Datron 6mm 1FL manifold adaptive", 0.236, 1, 30000, 150, 0.030, 0.23, "5 thou/tooth, ~280 W measured"),
    # Richard Cournoyer (PWMIHLF6D6Y) - diameter not stated; 1/4in assumed for normalisation
    ("Cournoyer", "4FL coated carbide (dia not stated)", 0.25, 4, 16000, 20, 0.020, None, "start 10-11 ipm; WOC not stated"),
    ("Cournoyer", "same, starting feed", 0.25, 4, 16000, 10.5, 0.020, None, "recommended start"),
    # GitBook (shapeokoenthusiasts) - 2017-T6, 102Z
    ("GitBook", "102Z profile slot (start)", 0.125, 2, 12000, 12, 0.012, 0.125, "full slot, 0.0005 target"),
    ("GitBook", "102Z profile slot (by ear)", 0.125, 2, 12000, 18, 0.012, 0.125, "+50% override sounded right"),
    ("GitBook", "102Z adaptive", 0.125, 2, 10000, 34, 0.160, 0.012, "0.02 stock to leave, air blast"),
]


def source_table():
    out = []
    for src, tool, d, fl, rpm, feed, doc, woc, note in SOURCES:
        r = row(tool, d, fl, rpm, feed, doc, woc, note)
        r["source"] = src
        r["woc_stated"] = woc is not None
        out.append(r)
    return out


# --------------------------------------------------------------------------------------------
# My recipe at 16,000 RPM, single-flute ZrN (274Z / 278Z). conservative / target.
# --------------------------------------------------------------------------------------------
def recipe():
    R = {}
    q = 0.25
    e = 0.125
    R["1/4 adaptive rough"] = (row("1/4 adaptive (cons)", q, 1, RPM, 30, 0.125, 0.030),
                               row("1/4 adaptive (target)", q, 1, RPM, 50, 0.1875, 0.030))
    R["1/4 wall finish"] = (row("1/4 wall finish (cons)", q, 1, RPM, 35, 0.375, 0.010),
                            row("1/4 wall finish (target)", q, 1, RPM, 45, 0.375, 0.010))
    R["1/4 floor finish"] = (row("1/4 floor finish (cons)", q, 1, RPM, 20, 0.005, 0.100),
                             row("1/4 floor finish (target)", q, 1, RPM, 30, 0.005, 0.100))
    R["1/4 slot"] = (row("1/4 full slot (cons)", q, 1, RPM, 16, 0.020, 0.25),
                     row("1/4 full slot (target)", q, 1, RPM, 22, 0.035, 0.25))
    R["1/4 face rough"] = (row("1/4 facing rough (cons)", q, 1, RPM, 24, 0.020, 0.100),
                           row("1/4 facing rough (target)", q, 1, RPM, 40, 0.020, 0.125))
    R["1/4 face finish"] = (row("1/4 facing finish (cons)", q, 1, RPM, 24, 0.005, 0.100),
                            row("1/4 facing finish (target)", q, 1, RPM, 30, 0.005, 0.100))
    R["1/8 adaptive rough"] = (row("1/8 adaptive (cons)", e, 1, RPM, 18, 0.0625, 0.0125),
                               row("1/8 adaptive (target)", e, 1, RPM, 26, 0.125, 0.015))
    R["1/8 wall finish"] = (row("1/8 wall finish (cons)", e, 1, RPM, 20, 0.375, 0.005),
                            row("1/8 wall finish (target)", e, 1, RPM, 26, 0.375, 0.005))
    R["1/8 floor finish"] = (row("1/8 floor finish (cons)", e, 1, RPM, 12, 0.005, 0.050),
                             row("1/8 floor finish (target)", e, 1, RPM, 16, 0.005, 0.050))
    R["1/8 slot / helical bore"] = (row("1/8 slot (cons)", e, 1, RPM, 10, 0.010, 0.125),
                                    row("1/8 slot (target)", e, 1, RPM, 13, 0.0156, 0.125))
    R["3/8 3FL surfacing (option)"] = (row("3/8 3FL face (cons)", 0.375, 3, RPM, 48, 0.020, 0.19),
                                       row("3/8 3FL face (target)", 0.375, 3, RPM, 72, 0.025, 0.225))
    return R


LADDER = [("A", 30), ("B", 37), ("C", 44), ("D", 50)]  # 1/4 adaptive, DOC 0.125, WOC 0.030


def ladder():
    return [dict(row(f"Ladder {k}", 0.25, 1, RPM, f, 0.125, 0.030), step=k) for k, f in LADDER]


# Fusion-facing numbers (inch, ipm) used by coupon_cam_v1.py
FUSION = {
    "rpm": RPM,
    "q": {  # 1/4 278Z
        "adaptive": {"feed": 30, "doc": 0.125, "woc": 0.030, "ramp_feed": 15, "ramp_angle": 2.0, "helix_d": 0.20,
                     "stock_r": 0.010, "stock_a": 0.005},
        "ladder_feeds": [f for _, f in LADDER],
        "wall": {"feed": 35, "radial": 0.010},
        "floor": {"feed": 20, "stepover": 0.100, "axial": 0.005},
        "slot": {"feed": 16, "doc": 0.020},
        "face_rough": {"feed": 24, "stepover": 0.100, "doc": 0.020},
        "face_finish": {"feed": 24, "stepover_coarse": 0.125, "stepover_fine": 0.050, "doc": 0.005},
        "plunge": 6, "lead_feed": 20,
    },
    "e": {  # 1/8 274Z
        "adaptive": {"feed": 18, "doc": 0.0625, "woc": 0.0125, "ramp_feed": 10, "ramp_angle": 2.0},
        "bore": {"feed": 10, "pitch": 0.010, "finish_feed": 15, "finish_pitch": 0.040, "stock_r": 0.005},
        "slot": {"feed": 10, "doc": 0.010},
        "plunge": 4,
    },
    "drill7": {"feed_per_rev_cons": 0.002, "feed_per_rev_target": 0.003, "peck": 0.050, "retract_every": 0.200},
    "vbit": {"plunge": 5, "feed": 12, "spot_depth": 0.060, "engrave_depth": 0.010, "chamfer_w": 0.015},
}


def md_table(rows, cols, hdr):
    s = "| " + " | ".join(hdr) + " |\n|" + "---|" * len(hdr) + "\n"
    for r in rows:
        s += "| " + " | ".join(str(r.get(c, "")) for c in cols) + " |\n"
    return s


def main():
    src = source_table()
    rec = recipe()
    lad = ladder()
    data = {"sources": src, "recipe": {k: list(v) for k, v in rec.items()}, "ladder": lad, "fusion": FUSION}
    with open("recipe.json", "w") as fh:
        json.dump(data, fh, indent=1)
    cols = ["source", "name", "D", "flutes", "rpm", "feed_ipm", "doc", "woc", "fz", "thinning_factor", "h_eff",
            "mrr", "watts", "force_lbf", "note"]
    hdr = ["Source", "Tool / op", "D in", "Fl", "RPM", "Feed ipm", "DOC", "WOC", "f_z prog", "thin.", "h_eff",
           "MRR in3/min", "W", "F lbf", "Notes"]
    md = "### Source comparison (normalised)\n\n" + md_table(src, cols, hdr)
    rrows = []
    for k, (c, t) in rec.items():
        for tag, r in (("cons", c), ("target", t)):
            r2 = dict(r)
            r2["op"] = k
            r2["level"] = tag
            r2["math"] = (f"{r['fz']:.5f} x {r['flutes']} x {r['rpm']} = {r['feed_ipm']} ipm; "
                          f"h = {r['fz']:.5f} x {r['thinning_factor']} = {r['h_eff']:.5f}")
            rrows.append(r2)
    md += "\n### Recipe\n\n" + md_table(rrows, ["op", "level", "feed_ipm", "doc", "woc", "woc_pct", "fz", "thinning_factor",
                                                 "h_eff", "mrr", "watts", "force_lbf", "math"],
                                        ["Op", "Level", "Feed ipm", "DOC", "WOC", "WOC %", "f_z", "thin.", "h_eff",
                                         "MRR", "W", "F lbf", "Math"])
    md += "\n### Ladder\n\n" + md_table(lad, ["step", "feed_ipm", "doc", "woc", "fz", "thinning_factor", "h_eff", "mrr"],
                                        ["Step", "Feed", "DOC", "WOC", "f_z", "thin.", "h_eff", "MRR"])
    with open("recipe_tables.md", "w") as fh:
        fh.write(md)
    print(md)


if __name__ == "__main__":
    main()
