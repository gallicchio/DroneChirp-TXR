"""neck_search.py GEO.json [MIN] [SKIP ...]  (E7b; em python, shapely): the union of geo.py's polygons (window-clipped),
then every pair of boundary points closer than MIN (0.127) whose straight join lies in the copper and whose way round
the boundary is long (a neck, not a corner); the narrowest few by place, and which items' outlines carry each end.
SKIP: item kinds or descs (substring) to leave out of the union."""
import sys, json, numpy as np
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
g = json.load(open(sys.argv[1])); MIN = float(sys.argv[2]) if len(sys.argv) > 2 else 0.127
skip = sys.argv[3:]
items = [i for i in g["items"] if not any(s == i["kind"] or s in i.get("desc", i.get("name", "")) for s in skip)]
shapes = []
for i in items:
    ps = [Polygon(p["ring"], p["holes"]).buffer(0) for p in i["polys"]]
    shapes.append((i.get("desc", i.get("name")), unary_union(ps)))
U = unary_union([s for _, s in shapes])
x0, y0, x1, y1 = g["window"]
inner = Polygon([(x0 + 0.15, y0 + 0.15), (x1 - 0.15, y0 + 0.15), (x1 - 0.15, y1 - 0.15), (x0 + 0.15, y1 - 0.15)])
geoms = list(U.geoms) if hasattr(U, "geoms") else [U]
found = []
for G in geoms:
    for ring in [G.exterior] + list(G.interiors):
        L = ring.length; n = int(L / 0.004) + 1
        s = np.linspace(0, L, n, endpoint=False)
        P = np.array([ring.interpolate(v).coords[0] for v in s])
        for a in range(n):
            if not inner.contains(Point(P[a])):
                continue
            d = np.hypot(P[:, 0] - P[a, 0], P[:, 1] - P[a, 1])
            arc = np.minimum(np.abs(s - s[a]), L - np.abs(s - s[a]))
            cand = np.where((d < MIN) & (arc > 2.5 * d + 0.06))[0]
            for c in cand:
                if c <= a:
                    continue
                seg = LineString([P[a], P[c]])
                if U.buffer(1e-4).contains(seg):
                    found.append((d[c], tuple(P[a]), tuple(P[c])))
found.sort()
print("union: %d part(s); boundary pairs under %.3f mm across copper: %d" % (len(geoms), MIN, len(found)))
seen = []
for d, p, q in found:
    m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    if any(np.hypot(m[0] - s[0], m[1] - s[1]) < 0.05 for s in seen):
        continue
    seen.append(m)
    own = lambda pt: [nm for nm, sh in shapes if sh.exterior.distance(Point(pt)) < 2e-3 if hasattr(sh, "exterior")] or \
        [nm for nm, sh in shapes if sh.boundary.distance(Point(pt)) < 2e-3]
    print("  %.4f mm at (%.3f, %.3f): ends (%.3f, %.3f) on %s / (%.3f, %.3f) on %s" % (d, m[0], m[1], p[0], p[1], own(p), q[0], q[1], own(q)))
    if len(seen) >= 8:
        break
