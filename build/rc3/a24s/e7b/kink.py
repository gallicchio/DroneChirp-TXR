"""kink.py KPOLY.json [LIMIT_MM]  (E7b; em python): KiCad's connection_width search as its POLYGON_TEST::getKink reads
(KiCad 7+): for each vertex at a concave turn of a fractured chain, the nearest other vertex (index more than 1 away)
closer than LIMIT whose join lies locally inside the copper at both ends; reported as (distance, the two vertices, the
midpoint).  Only vertices inside the window count.  isSubstantial(): both ways round the chain between the two stray more than LIMIT in x and in y."""
import sys, json, math
g = json.load(open(sys.argv[1])); LIM = float(sys.argv[2]) if len(sys.argv) > 2 else 0.127
SGN = int(sys.argv[3]) if len(sys.argv) > 3 else 0
SUB = "--nosub" not in sys.argv     # isSubstantial both ways round (KiCad's getKink), unless --nosub     # 1 or -1: KiCad's area() as is, or reversed; 0 normalised
x0, y0, x1, y1 = g["window"]
S = 1e6
def area(p, q, r):
    return (q[1] - p[1]) * (r[0] - q[0]) - (q[0] - p[0]) * (r[1] - q[1])
hits = []
for ch in g["chains"]:
    n = len(ch)
    pts = [(x / S, y / S) for x, y in ch]
    # orientation: KiCad's area() sign convention follows the chain's winding; measure it
    A2 = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sgn = SGN if SGN else (1 if A2 > 0 else -1)    # --raw: KiCad's own area() sign, no normalising
    ar = lambda p, q, r: sgn * area(p, q, r)
    def li(i, bpt):
        a_, an, ap = pts[i], pts[(i + 1) % n], pts[(i - 1) % n]
        if ar(ap, a_, an) < 0:
            return ar(a_, bpt, an) >= 0 and ar(a_, ap, bpt) >= 0
        return ar(a_, bpt, ap) < 0 or ar(a_, an, bpt) < 0
    def subst(i, j):
        # isSubstantial(A, B): walking on from A to B, the outline strays more than LIM from A in x and in y
        xc = yc = False; k = (i + 1) % n
        while k != j and not (xc and yc):
            xc = xc or abs(pts[k][0] - pts[i][0]) > LIM; yc = yc or abs(pts[k][1] - pts[i][1]) > LIM
            k = (k + 1) % n
        return xc and yc
    for i in range(n):
        p = pts[i]
        if not (x0 <= p[0] <= x1 and y0 <= p[1] <= y1):
            continue
        prev_i, next_i = (i - 1) % n, (i + 1) % n
        if li(prev_i, pts[next_i]):          # KiCad: "the point needs to be at a concave surface"
            continue
        best = None
        for j in range(n):
            if abs(j - i) <= 1 or {i, j} == {0, n - 1}:
                continue
            q = pts[j]
            d = math.hypot(q[0] - p[0], q[1] - p[1])
            if 0 < d < LIM and (best is None or d < best[0]) and li(j, p) and (not SUB or (subst(i, j) and subst(j, i))):
                best = (d, j)
        if best:
            d, j = best
            hits.append((d, pts[i], pts[j], i, j))
hits.sort()
seen = set()
print("concave-vertex pairs under %.3f mm in the window: %d" % (LIM, len(hits)))
for d, p, q, i, j in hits:
    k = (min(i, j), max(i, j))
    if k in seen:
        continue
    seen.add(k)
    print("  %.4f mm  (%.4f, %.4f) #%d  -  (%.4f, %.4f) #%d   mid (%.3f, %.3f)" % (d, p[0], p[1], i, q[0], q[1], j, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2))
