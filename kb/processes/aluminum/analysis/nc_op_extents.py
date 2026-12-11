"""Per-operation XY extent of the tool centre below a Z level, from Fusion op comments in a posted file.
python3 nc_op_extents.py FILE [zmax] [op_comment_prefix]   (prefix default '(V2-')"""
import re
import sys

p = sys.argv[1]
zmax = float(sys.argv[2]) if len(sys.argv) > 2 else -0.02
pre = sys.argv[3] if len(sys.argv) > 3 else "(V2-"
x = y = z = None
op = None
ext = {}
for line in open(p):
    if line.startswith(pre):
        op = line.strip()[1:-1][:60]
    s = re.sub(r"\(.*?\)", "", line)
    if "G28" in s:
        continue
    w = {k: float(v) for k, v in re.findall(r"([XYZ])(-?\d*\.?\d+)", s)}
    x, y, z = w.get("X", x), w.get("Y", y), w.get("Z", z)
    if None in (x, y, z) or z >= zmax or op is None:
        continue
    e = ext.setdefault(op, [9e9, 9e9, -9e9, -9e9, 9e9])
    e[0], e[1], e[2], e[3], e[4] = min(e[0], x), min(e[1], y), max(e[2], x), max(e[3], y), min(e[4], z)
for k, e in ext.items():
    print(f"{k:60s} x {e[0]:7.3f}..{e[2]:7.3f}  y {e[1]:7.3f}..{e[3]:7.3f}  zmin {e[4]:+.4f}")
