"""pocket_exit.py GEOM.json NET LAYER AY X0:X1 BX0:BX1 BY0:BY1 CX,CY [W] -- (Pod fix agent 6, 2026-11-27) an exact two-segment
exit from a pin pocket, for close4.sh's PRE --track: A = (ax, AY) on the pad with ax in X0..X1, a bend B in the box
BX0..BX1 x BY0..BY1, and the fixed end C outside the pocket.  Every other net's copper on LAYER (pads, tracks, non-GND
pours) and every other net's via within 2 mm is measured exactly (shapely), and the exit with the largest least
clearance is printed with that clearance and the two --track arguments.  close4's raster (0.025 mm, 0.02 mm allowance)
can come out 0.01 mm short at a pad corner (S_FC_CTS at J1.27 on pw5: 0.139 mm from J1.25), so a tight pocket is laid
exactly first and close4 joins from C.  The em env's python.

e.g. S_FC_CTS at J1.27: pocket_exit.py geom.json S_FC_CTS B.Cu 9.6 42.15:42.36 41.98:42.12 9.05:9.35 42.025,8.475"""
import sys, json
import numpy as np
from shapely.geometry import LineString, Polygon, Point

D = json.load(open(sys.argv[1])); NET, LAYER, AY = sys.argv[2], sys.argv[3], float(sys.argv[4])
rng = lambda s: tuple(map(float, s.split(":")))
X, BX, BY = rng(sys.argv[5]), rng(sys.argv[6]), rng(sys.argv[7])
C = tuple(map(float, sys.argv[8].split(","))); W = float(sys.argv[9]) if len(sys.argv) > 9 else 0.15
own = lambda n: n.split("/")[-1] == NET
x0, x1 = min(X[0], BX[0], C[0]) - 2, max(X[1], BX[1], C[0]) + 2
y0, y1 = min(AY, BY[0], C[1]) - 2, max(AY, BY[1], C[1]) + 2
inb = lambda x, y: x0 <= x <= x1 and y0 <= y <= y1
area = Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
obs = []
for p in D["pads"]:
    if p["layer"] == LAYER and not own(p["net"]) and inb(p["x"], p["y"]):
        obs += [("pad %s.%s" % (p["ref"], p["num"]), Polygon(pl["outer"])) for pl in p["polys"] if len(pl["outer"]) >= 3]
for t in D["tracks"]:
    if t["layer"] == LAYER and not own(t["net"]) and (inb(*t["a"]) or inb(*t["b"])):
        obs.append(("track " + t["net"].split("/")[-1], LineString([t["a"], t["b"]]).buffer(t["w"] / 2)))
for v in D["vias"]:
    if not own(v["net"]) and inb(v["x"], v["y"]):
        obs.append(("via %s (%.3f, %.3f)" % (v["net"].split("/")[-1], v["x"], v["y"]), Point(v["x"], v["y"]).buffer(v["d"] / 2)))
for z in D["zones"]:
    if z["layer"] == LAYER and z["net"] != "GND" and not own(z["net"]):
        for pl in z["polys"]:
            g = Polygon(pl["outer"], pl["holes"])
            if g.intersects(area):
                obs.append(("pour " + z["net"].split("/")[-1], g))


def least(pts):
    g = LineString(pts).buffer(W / 2)
    return min((g.distance(o), n) for n, o in obs)


best = None
for ax in np.arange(X[0], X[1] + 1e-9, 0.01):
    for bx in np.arange(BX[0], BX[1] + 1e-9, 0.005):
        for by in np.arange(BY[0], BY[1] + 1e-9, 0.01):
            pts = [(round(ax, 3), AY), (round(bx, 3), round(by, 3)), C]
            d, n = least(pts)
            if best is None or d > best[0]:
                best = (d, n, pts)
d, n, (A, B, C) = best
print("%s: %d obstacles; best exit (%.3f, %.3f) -> (%.3f, %.3f) -> (%.3f, %.3f): least clearance %.4f mm (%s)" % (
    NET, len(obs), A[0], A[1], B[0], B[1], C[0], C[1], d, n))
print("PRE: --track %s:%g,%g,%g,%g:%g:%s --track %s:%g,%g,%g,%g:%g:%s" % (
    LAYER, A[0], A[1], B[0], B[1], W, NET, LAYER, B[0], B[1], C[0], C[1], W, NET))
sys.exit(0 if d >= 0.155 else 1)
