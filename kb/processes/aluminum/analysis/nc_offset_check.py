"""Signed offset of the tool centre from a rectangle (part outline) for cutting moves below zmax.
python3 nc_offset_check.py FILE x0 y0 x1 y1 [zmax]   -> histogram of offsets (+ = outside)."""
import collections, re, sys
p = sys.argv[1]; x0, y0, x1, y1 = map(float, sys.argv[2:6]); zmax = float(sys.argv[6]) if len(sys.argv) > 6 else 0.3
x = y = z = None; h = collections.Counter()
for line in open(p):
    s = re.sub(r"\(.*?\)", "", line)
    if "G28" in s: continue
    w = {k: float(v) for k, v in re.findall(r"([XYZ])(-?\d*\.?\d+)", s)}
    x, y, z = w.get("X", x), w.get("Y", y), w.get("Z", z)
    if None in (x, y, z) or z >= zmax: continue
    dx = max(x0 - x, 0, x - x1); dy = max(y0 - y, 0, y - y1)
    if dx or dy: d = (dx * dx + dy * dy) ** .5
    else: d = -min(x - x0, x1 - x, y - y0, y1 - y)
    h[round(d, 3)] += 1
for k in sorted(h): print(f"{k:+.3f}  {h[k]}")
