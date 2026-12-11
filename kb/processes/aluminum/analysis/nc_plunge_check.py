"""python3 nc_plunge_check.py [--top=Z] FILE [FILE ...]   (files in run order; material carries over between them)
Flags straight-down moves (no XY change) that end below the material still there at that XY.
Material model: flat stock top (default Z0) minus every region the tool has already swept below it in THIS file
(tool radius from the '(T.. D=..' header). Catches non-cutting descents that a Personal-licence post writes as G1
at feed (so a 'no G0 below stock top' check cannot see them)."""
import math, re, sys
top = 0.0
files = []
for a in sys.argv[1:]:
    if a.startswith("--top="): top = float(a.split("=", 1)[1])
    else: files.append(a)
cells = {}  # 0.01 grid -> lowest Z swept
h = 0.01
def sweep(x, y, z):
    n = int(R / h) + 1
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            if (i * h) ** 2 + (j * h) ** 2 <= R * R:
                k = (round((x + i * h) / h), round((y + j * h) / h))
                if z < cells.get(k, top):
                    cells[k] = z
def surface(x, y):  # highest material under the tool footprint
    n = int(R / h); hi = -9
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            if (i * h) ** 2 + (j * h) ** 2 <= (R - h) ** 2:
                hi = max(hi, cells.get((round((x + i * h) / h), round((y + j * h) / h)), top))
    return hi
for f in files:
    txt = open(f).read()
    R = float(re.search(r"\(T\d+ D=([\d.]+)", txt).group(1)) / 2
    x = y = z = None; op = None; bad = []; nvert = 0
    for ln in txt.splitlines():
        if ln.startswith("("):
            if re.match(r"\(M-|\(V2-", ln): op = ln.strip("()")[:50]
            continue
        nx, ny, nz = x, y, z
        for k, v in re.findall(r"([XYZ])(-?[\d.]+)", ln):
            if k == "X": nx = float(v)
            elif k == "Y": ny = float(v)
            else: nz = float(v)
        if None not in (x, y, z, nx, ny, nz):
            if abs(nx - x) < 1e-6 and abs(ny - y) < 1e-6 and nz < z - 1e-6:
                nvert += 1
                s = surface(nx, ny)
                if nz < s - 0.002:
                    bad.append((op, nx, ny, z, nz, s))
            if nz < top:  # sample the move (arcs approximated by their end points; dense enough for posted arcs/lines)
                steps = max(1, int(math.dist((x, y), (nx, ny)) / 0.01))
                for t in range(1, steps + 1):
                    sweep(x + (nx - x) * t / steps, y + (ny - y) * t / steps, z + (nz - z) * t / steps)
        x, y, z = nx, ny, nz
    print(f"{f.split('/')[-1]}: {nvert} straight-down moves checked, {len(bad)} end inside material")
    for b in bad[:10]:
        print("  %s  at X%.4f Y%.4f  Z%.4f -> %.4f, material top %.4f" % b)
