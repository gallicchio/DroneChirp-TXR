"""cw.py: a connection_width estimate (em env, shapely + scipy) on the merged copper of one net and layer near a point.
width(items, X, Y, R, extra_tracks=[], drop=lambda it: False) -> sorted [(w, p, q)]: boundary point pairs closer than
0.127 mm whose joining segment lies in the copper and that are far apart along the outline (> ARC) or on different
rings; points on the clip box's edge are ignored."""
import math, json, sys
import numpy as np
from scipy.spatial import cKDTree
from shapely.geometry import Polygon, Point, LineString, box as sbox
from shapely.ops import unary_union
ARC = 0.3
STEP = 0.004
MINW = 0.127


def track_poly(a, b, w):
    return LineString([a, b]).buffer(w / 2, quad_segs=32) if a != b else Point(a).buffer(w / 2, quad_segs=32)


def merged(items, X, Y, R, extra=(), drop=lambda it: False):
    clip = sbox(X - R, Y - R, X + R, Y + R)
    ps = []
    for it in items:
        if drop(it):
            continue
        for outer, holes in it["polys"]:
            if len(outer) < 3:
                continue
            p = Polygon(outer, [h for h in holes if len(h) >= 3]).buffer(0).intersection(clip)
            if not p.is_empty:
                ps.append(p)
    for a, b, w in extra:
        ps.append(track_poly(tuple(a), tuple(b), w).intersection(clip))
    return unary_union(ps), clip


def width(items, X, Y, R, extra=(), drop=lambda it: False, near=None):
    U, clip = merged(items, X, Y, R, extra, drop)
    edge = clip.exterior
    pts, ring_id, pos, ring_len = [], [], [], {}
    rid = 0
    for g in (U.geoms if hasattr(U, "geoms") else [U]):
        if g.geom_type != "Polygon":
            continue
        for ring in [g.exterior] + list(g.interiors):
            L = ring.length
            n = max(8, int(L / STEP))
            ring_len[rid] = L
            for i in range(n):
                p = ring.interpolate(i * L / n)
                if edge.distance(p) < 0.01:
                    continue
                pts.append((p.x, p.y)); ring_id.append(rid); pos.append(i * L / n)
            rid += 1
    P = np.array(pts); T = cKDTree(P)
    Ub = U.buffer(1e-4)
    out = []
    for i, j in T.query_pairs(MINW):
        if ring_id[i] == ring_id[j]:
            L = ring_len[ring_id[i]]; d = abs(pos[i] - pos[j]); d = min(d, L - d)
            if d < ARC:
                continue
        p, q = P[i], P[j]
        dd = float(np.hypot(*(p - q)))
        if dd < 1e-4:
            continue
        if near is not None and math.hypot((p[0] + q[0]) / 2 - near[0], (p[1] + q[1]) / 2 - near[1]) > near[2]:
            continue
        if not Ub.contains(LineString([tuple(p), tuple(q)])):
            continue
        out.append((dd, (round(p[0], 4), round(p[1], 4)), (round(q[0], 4), round(q[1], 4))))
    out.sort()
    res = []
    for o in out:
        if any(math.hypot(o[1][0] - r[1][0], o[1][1] - r[1][1]) < 0.05 for r in res):
            continue
        res.append(o)
    return res


if __name__ == "__main__":
    items = json.load(open(sys.argv[1])); X, Y, R = map(float, sys.argv[2:5])
    for w, p, q in width(items, X, Y, R)[:8]:
        print("  %.4f %s %s" % (w, p, q))
