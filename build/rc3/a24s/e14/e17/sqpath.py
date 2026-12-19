"""sqpath.py OUT.json DUMP.json... (E17 SQ_N corridor, agent 23f; system python + numpy, reads only).  A grid A* (0.05 mm) for
SQ_N from its U101 piece to R181.2 that clears every dump's copper of other nets at once (sqdump.py's items: tracks on their
layer, vias and THT pads on all layers, SMD pads on theirs, rule-area keep-outs), the items PUSH names excepted (env
PUSH="net@x,y;...": items of that net with an end within 0.3 mm of the point: laid in held stages).  Track 0.2 mm, CLEAR
0.16, via 0.45 mm through; layers F / In2 / B (In5 is the lanes', In4 the supplies').  The start is the first dump's SQ_N
copper and pads but R181.2.  Board frame.  Prints the path's segments and vias."""
import sys, os, json, math, heapq
import numpy as np
OUT, DUMPS = sys.argv[1], sys.argv[2:]
X0, Y0, X1, Y1 = float(os.environ.get("X0", 37.5)), float(os.environ.get("Y0", 79.5)), float(os.environ.get("X1", 48.5)), float(os.environ.get("Y1", 91.5))
P = 0.05; NX, NY = int(round((X1 - X0) / P)) + 1, int(round((Y1 - Y0) / P)) + 1
HW, CLEAR, VR = 0.10, 0.16, 0.225
VIA_COST = float(os.environ.get("VIA_COST", "1.5"))
LAY = ["F.Cu", "In2.Cu", "B.Cu"]
SIG = set(LAY + ["In4.Cu", "In5.Cu"])                      # In1/In3/In6 are ground fills: a via there is the fill's business
OWN = {"SQ_N"}
PUSH = [(kv.split("@")[0], tuple(map(float, kv.split("@")[1].split(",")))) for kv in os.environ.get("PUSH", "").split(";") if kv]
gx = X0 + np.arange(NX) * P; gy = Y0 + np.arange(NY) * P
GX, GY = np.meshgrid(gx, gy)                                # [j, i]
def segdist(a, b):
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    t = np.zeros_like(GX) if L == 0 else np.clip(((GX - ax) * dx + (GY - ay) * dy) / L, 0, 1)
    return np.hypot(GX - (ax + t * dx), GY - (ay + t * dy))
def boxdist(x0, y0, x1, y1):
    return np.hypot(np.maximum(np.maximum(x0 - GX, 0), GX - x1), np.maximum(np.maximum(y0 - GY, 0), GY - y1))
def inpoly(pts):
    xs = np.array([p[0] for p in pts]); ys = np.array([p[1] for p in pts]); ins = np.zeros_like(GX, bool)
    for k in range(len(pts)):
        x1_, y1_, x2_, y2_ = xs[k], ys[k], xs[k - 1], ys[k - 1]
        cond = ((y1_ > GY) != (y2_ > GY)) & (GX < (x2_ - x1_) * (GY - y1_) / ((y2_ - y1_) if y2_ != y1_ else 1e-12) + x1_)
        ins ^= cond
    return ins
trk = {L: np.zeros((NY, NX), bool) for L in LAY}
via = np.zeros((NY, NX), bool)
start = {L: np.zeros((NY, NX), bool) for L in LAY}; goal = np.zeros((NY, NX), bool)
pushed = []
def pushed_item(n, pts):
    return any(pn == n and any(math.hypot(px - x, py - y) <= 0.3 for px, py in pts) for pn, (x, y) in PUSH)
for f in DUMPS:
    first = f == DUMPS[0]; tag = os.path.basename(f)
    for it in json.load(open(f)):
        k = it["k"]; n = it.get("net")
        if k == "via":
            c = it["a"]; d = segdist(c, c) - it["r"]
            if n in OWN:
                if first:
                    for L in LAY: start[L] |= d <= 0
                continue
            if pushed_item(n, [c]): pushed.append("%s via (%.2f,%.2f) %s" % (n, c[0], c[1], tag)); continue
            for L in LAY: trk[L] |= d < HW + CLEAR
            via |= d < VR + CLEAR
        elif k == "track":
            a, c, L = it["a"], it["b"], it["L"]; d = segdist(a, c) - it["r"]
            if n in OWN:
                if first and L in LAY: start[L] |= d <= 0
                continue
            if pushed_item(n, [a, c]): pushed.append("%s track %s (%.2f,%.2f)-(%.2f,%.2f) %s" % (n, L, a[0], a[1], c[0], c[1], tag)); continue
            if L in LAY: trk[L] |= d < HW + CLEAR
            if L in SIG: via |= d < VR + CLEAR
        elif k == "pad":
            d = boxdist(*it["box"]); lays = it["lays"]
            if n in OWN:
                if first:
                    if it["ref"] == "R181.2": goal |= d <= 0
                    else:
                        for L in LAY:
                            if L in lays: start[L] |= d <= 0
                continue
            for L in LAY:
                if L in lays: trk[L] |= d < HW + CLEAR
            if it["tht"] or any(l in SIG for l in lays): via |= d < VR + CLEAR
        elif k == "rule":
            ins = inpoly(it["pts"])
            if it["notrack"]:
                for L in LAY:
                    if L in it["lays"]: trk[L] |= ins
            if it["novia"]: via |= ins
# goal on B only (R181 is a bottom part); its own cells are free
gl = LAY.index("B.Cu")
# A*
INF = 1e18; NL = len(LAY)
dist = np.full((NL, NY, NX), INF); prev = {}
gj, gi = np.nonzero(goal); gpts = list(zip(gx[gi], gy[gj]))
def h(i, j):
    return min(math.hypot(gx[i] - x, gy[j] - y) for x, y in gpts[::max(1, len(gpts) // 20)])
pq = []
for L in range(NL):
    for j, i in zip(*np.nonzero(start[LAY[L]])):
        dist[L, j, i] = 0; heapq.heappush(pq, (h(i, j), 0.0, L, j, i))
free = [~trk[L] for L in LAY]
for L in range(NL):
    free[L] |= start[LAY[L]]
free[gl] |= goal
steps = [(1, 0, P), (-1, 0, P), (0, 1, P), (0, -1, P), (1, 1, P * 1.4142), (1, -1, P * 1.4142), (-1, 1, P * 1.4142), (-1, -1, P * 1.4142)]
end = None
while pq:
    f_, g_, L, j, i = heapq.heappop(pq)
    if g_ > dist[L, j, i]: continue
    if L == gl and goal[j, i]: end = (L, j, i); break
    for di, dj, c in steps:
        ii, jj = i + di, j + dj
        if 0 <= ii < NX and 0 <= jj < NY and free[L][jj, ii] and g_ + c < dist[L, jj, ii]:
            dist[L, jj, ii] = g_ + c; prev[(L, jj, ii)] = (L, j, i); heapq.heappush(pq, (g_ + c + h(ii, jj), g_ + c, L, jj, ii))
    if not via[j, i] or start[LAY[L]][j, i]:
        for L2 in range(NL):
            if L2 != L and free[L2][j, i] and g_ + VIA_COST < dist[L2, j, i]:
                dist[L2, j, i] = g_ + VIA_COST; prev[(L2, j, i)] = (L, j, i); heapq.heappush(pq, (g_ + VIA_COST + h(i, j), g_ + VIA_COST, L2, j, i))
print("pushed (held-stage items set aside):", "; ".join(pushed) or "none")
if end is None:
    print("NO PATH"); json.dump({"path": None, "pushed": pushed}, open(OUT, "w")); sys.exit(0)
path = [end]
while path[-1] in prev: path.append(prev[path[-1]])
path = path[::-1]
# polyline per layer, simplified to direction changes
segs, vias = [], []; cur = [path[0]]
for a, c in zip(path, path[1:]):
    if a[0] != c[0]:
        segs.append(cur); vias.append((round(gx[a[2]], 3), round(gy[a[1]], 3))); cur = [c]
    else:
        cur.append(c)
segs.append(cur)
lines = []
for s in segs:
    pts = [(round(gx[i], 3), round(gy[j], 3)) for _, j, i in s]; L = LAY[s[0][0]]
    if len(pts) < 2: continue
    keep = [pts[0]]
    for k in range(1, len(pts) - 1):
        d1 = (pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]); d2 = (pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1])
        if abs(d1[0] * d2[1] - d1[1] * d2[0]) > 1e-9: keep.append(pts[k])
    keep.append(pts[-1])
    for a, c in zip(keep, keep[1:]):
        lines.append({"net": "SQ_N", "layer": L, "a": list(a), "b": list(c), "hw": HW})
length = sum(math.hypot(l["b"][0] - l["a"][0], l["b"][1] - l["a"][1]) for l in lines)
print("path: %.2f mm, %d vias at %s" % (length, len(vias), vias))
for l in lines:
    print("  %-6s (%.2f,%.2f)-(%.2f,%.2f)" % (l["layer"], l["a"][0], l["a"][1], l["b"][0], l["b"][1]))
json.dump({"path": lines, "vias": vias, "length": length, "pushed": pushed}, open(OUT, "w"), indent=1)
