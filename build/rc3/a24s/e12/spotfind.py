"""spotfind.py CU.json NET (E11, agent 23f; em python + shapely; page mm): where a via of NET fits by the router's measures
on the exported copper (cuexport.py): on every copper layer CLEAR (0.16) from every other net's copper (the via's land
taken on all layers), outside no-via rule areas, In2-line distance in2_via_need (8 layers: 0.89 for a 0.3 mm via, 0.94 for
0.45; other nets' In2 tracks of the 50 ohm width), and the B.Cu stub (0.2 mm, CLEAR) from each target pad straight to it."""
import sys, json, math
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
cu = json.load(open(sys.argv[1])); net = sys.argv[2]
CLEAR = 0.16
LAYERS = sorted({t["layer"] for t in cu["tracks"]} | {p["layer"] for p in cu["pads"]} | {l for v in cu["vias"] for l in v["r"]})
other = {L: [] for L in LAYERS}
for t in cu["tracks"]:
    if t["net"] != net:
        other[t["layer"]].append(LineString([t["a"], t["b"]]).buffer(t["hw"], 16) if t["a"] != t["b"] else Point(t["a"]).buffer(t["hw"], 16))
for v in cu["vias"]:
    if v["net"] != net:
        rr = max(list(v["r"].values()) + [v["drill"] / 2 + 0.1])
        for L in LAYERS:   # a via's hole stands on every layer: its land where it flashes, else its hole plus 0.1
            other[L].append(Point(v["x"], v["y"]).buffer(v["r"].get(L, v["drill"] / 2 + 0.1), 16))
for p in cu["pads"]:
    if p["net"] != net and len(p["pts"]) >= 3:
        other[p["layer"]].append(Polygon(p["pts"]).buffer(0))
U = {L: unary_union(g) for L, g in other.items()}
in2 = [LineString([t["a"], t["b"]]) for t in cu["tracks"] if t["layer"] == "In2.Cu" and t["net"] != net and abs(2 * t["hw"] - 0.17) < 0.011]
noviaz = [Polygon(a["pts"]) for a in cu["areas"] if a["no_vias"] and len(a["pts"]) >= 3]
targets = {"U1405.5": (76.25, 159.312), "U1405.7": (77.25, 159.312), "U1405.14": (77.25, 162.188), "C1437.1": (76.25, 155.69)}
def fits(x, y, r):
    p = Point(x, y)
    for L in LAYERS:
        if U[L].distance(p) < r + CLEAR - 1e-9:
            return False
    if any(z.buffer(r).contains(p) or z.distance(p) < r for z in noviaz):
        return False
    need = 0.595 + {0.15: 0.075, 0.225: 0.125}[r] + 0.2 + 0.02
    return all(l.distance(p) >= need for l in in2)
def stub(a, q):
    s = LineString([a, q]).buffer(0.1, 16)
    return U["B.Cu"].distance(LineString([a, q])) >= 0.1 + CLEAR - 1e-9
res = []
x0, y0, x1, y1 = 74.0, 154.0, 80.5, 165.0
for r in (0.15, 0.225):
    ix = 0
    for i in range(int((x1 - x0) / 0.05) + 1):
        for j in range(int((y1 - y0) / 0.05) + 1):
            x, y = round(x0 + i * 0.05, 3), round(y0 + j * 0.05, 3)
            if not fits(x, y, r):
                continue
            near = []
            for n, (tx, ty) in targets.items():
                d = math.hypot(x - tx, y - ty)
                if d <= 3.0:
                    near.append("%s %.2f%s" % (n, d, " stub" if stub((tx, ty), (x, y)) else ""))
            if near:
                res.append((r, x, y, near))
print("layers:", LAYERS, "; In2 50-ohm tracks:", len(in2), "; no-via areas:", len(noviaz))
for r in (0.15, 0.225):
    rows = [z for z in res if z[0] == r]
    print("via %.2f: %d spots within 3 mm of a target" % (2 * r, len(rows)))
    stubbed = [z for z in rows if any("stub" in s for s in z[3])]
    print("   with a clear straight B.Cu stub to a target: %d" % len(stubbed))
    for z in sorted(stubbed, key=lambda z: min(float(s.split()[1]) for s in z[3] if "stub" in s))[:25]:
        print("   (%.2f, %.2f)  %s" % (z[1], z[2], "; ".join(z[3])))

# --- per target, the nearest spots whose hole is off every pad (no via in pad), with a clear straight B.Cu stub
pads_all = [Polygon(p["pts"]).buffer(0) for p in cu["pads"] if len(p["pts"]) >= 3]
print("\nper target (hole off every pad):")
for n, (tx, ty) in targets.items():
    for r in (0.15, 0.225):
        drill = {0.15: 0.075, 0.225: 0.125}[r]
        rows = []
        for z in res:
            if z[0] != r:
                continue
            x, y = z[1], z[2]
            d = math.hypot(x - tx, y - ty)
            if d > 3.0 or not stub((tx, ty), (x, y)):
                continue
            if any(pp.distance(Point(x, y)) < drill for pp in pads_all):
                continue
            rows.append((d, x, y))
        rows.sort()
        print("  %-9s via %.2f: %3d spots; nearest %s" % (n, 2 * r, len(rows), ", ".join("(%.2f,%.2f) %.2f" % (x, y, d) for d, x, y in rows[:5])))
