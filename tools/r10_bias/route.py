"""route.py DUMP LANE SPEC OUT.json [PNG] -- a small grid maze router for the revision-10 bias block.

SPEC (lane-0 frame, lane-0 names) defines:
  PLACE {ref: (x, y, rot, side) | None}; PLACE1 {ref: ...} lane-1 overrides in the LANE-1 frame (board mm, real refs)
  NETS  [(net, width, layers, [terminal, ...], via_cost)]   terminal: ("REF", "PIN") | ("via", (x, y))
        layers: subset of ("F.Cu", "In2.Cu", "B.Cu", "In3.Cu"); vias allowed anywhere free when len(layers) > 1
  AREA  [(x0, y0, x1, y1), ...] lane-0 frame: the router stays inside their union
  FIXED [("t", net, layer, pts, w) | ("v", net, (x, y))] lane-0 frame: copper laid first, kept as is
Writes OUT.json: {"sk": [...], "fail": [...]}, board mm of the lane, real net names."""
import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _M = _os.path.dirname(_os.path.dirname(_HERE))
import json, os, sys, math, heapq, runpy
import numpy as np
sys.path.insert(0, _HERE)
sys.path.insert(0, _os.path.join(_M, "gen"))
import geo
import rc3_split as S
import shapely
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union

dump, lane, spec, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
png = sys.argv[5] if len(sys.argv) > 5 else None
SP = runpy.run_path(spec, init_globals={"GEO": geo, "S": S, "LANE": lane})
G = json.load(open(dump))
LAY = ["F.Cu", "In2.Cu", "B.Cu", "In3.Cu"]
mxp = lambda p: tuple(p) if lane == 0 else (80.0 - p[0], p[1])
ln = lambda n: n if lane == 0 or not n.startswith("G0_") else "G1_" + n[3:]
CL = float(os.environ.get("ROUTE_CL", "0.18"))   # track/via to other copper (the plan's check: 0.16; and a grid's margin)
VIA = (0.45, 0.25)
H = 0.05                       # grid step


def lref(r):
    return S.lane_ref(r, lane) if r not in ("U508", "C513") else ({"U508": "U505", "C513": "C510"}[r] if lane else r)


PLACE, REMOVED = {}, set()
for r, v in SP["PLACE"].items():
    R = lref(r)
    if v is None:
        REMOVED.add(R)
        continue
    x, y, rot, s = v
    X, Y = mxp((x, y))
    PLACE[R] = (X, Y, (rot if lane == 0 else (180 - rot) % 360), s)
if lane == 1:
    for R, v in SP.get("PLACE1", {}).items():
        if v is None:
            PLACE.pop(R, None); REMOVED.add(R)
        else:
            PLACE[R] = tuple(v)
moved = set(PLACE) | REMOVED
HARDN = {ln(n) for n in ("G0_JACK", "G0_SM1", "G0_SM2", "G0_SP", "G0_SU", "G0_UB")} | \
        {"TX0_P", "TX0_N", "TX1_P", "TX1_N"}
SOFT_PLUS = set(SP.get("SOFT_PLUS", ("+3V3_PLL",)))
skel_nets = {ln(n[0]) for n in SP["NETS"]} | {ln(f[1]) for f in SP.get("FIXED", [])}

# ---- obstacles: (layers set, net, geometry)
obs = []
pad_geo = {}
# PLANDUMP (env): the planned board as revb_copper left it (DRONECHIRP_STOP_AFTER_PLAN, no skeleton), dumped: its pads
# replace the dump's, and its tracks and vias are hard (the plan's check refuses a skeleton item that meets them)
PD = json.load(open(os.environ["PLANDUMP"])) if os.environ.get("PLANDUMP") else None
for lays, poly, n, nm, d in (PD or G)["pads"]:
    if nm.split(".")[0] in moved or len(poly) < 3:
        continue
    g = box(*Polygon(poly).bounds)          # (the plan's check takes a pad as its bounding box)
    obs.append((set(lays) if d == 0 else set(LAY), n, g))
    pad_geo[tuple(nm.split("."))] = (set(lays) if d == 0 else set(LAY), n, g)
for R, (x, y, rot, s) in PLACE.items():
    for num, n, c, (x0, y0, x1, y1) in geo.pads_of(R, x, y, rot, s):
        g = box(x0, y0, x1, y1)
        lays = set(LAY) if geo.COMPS[R].startswith("SMA") else {s + ".Cu"}
        obs.append((lays, n, g))
        pad_geo[(R, num)] = (lays, n, g)
_xy = {k: (v[2].centroid.x, v[2].centroid.y) for k, v in pad_geo.items()}
_xy.setdefault(("C701", "1"), (30.0, 34.8)); _xy.setdefault(("C801", "1"), (50.0, 34.8))
S.SKELETON = "/nonexistent"
RFV = [c[2] for c in S.copper(lane, lambda r, n: _xy[(r, n)]) if c[0] == "via"]
for l_, a, b, w, n in G["tracks"]:
    if l_ not in LAY or n in skel_nets:
        continue
    hard = n in HARDN or (n.startswith("+") and n not in SOFT_PLUS)
    if not hard:
        continue
    g = LineString([a, b]).buffer(w / 2) if a != b else Point(a).buffer(w / 2)
    obs.append(({l_}, n, g))
for x, y, d, n in G["vias"]:
    if n in skel_nets:
        continue
    hard = (n in HARDN or (n.startswith("+") and n not in SOFT_PLUS) or (n == "GND" and (min(x, 80 - x) < 1.05 or
            any(abs(x - a) + abs(y - b) < 0.05 for a, b in RFV))))
    if hard:
        obs.append((set(LAY), n, Point(x, y).buffer(d / 2)))
if PD is not None:
    for l_, a, b, w, n in PD["tracks"]:
        if l_ in LAY and not (n in skel_nets and n[:3] in ("G0_", "G1_")):
            obs.append(({l_}, n, LineString([a, b]).buffer(w / 2) if a != b else Point(a).buffer(w / 2)))
    for x, y, d, n in PD["vias"]:
        if not (n in skel_nets and n[:3] in ("G0_", "G1_")):
            obs.append((set(LAY), n, Point(x, y).buffer(d / 2)))
JX = 5.4 if lane == 0 else 74.6
import rc3_split as _SP
JY = (_SP.PIN_ANT[1], _SP.PIN_UB[1])     # J701's and J703's pins (lane-0 frame)
LB = [b_ for cy in JY for b_ in geo.launch_boxes(JX, cy)]
LBU = unary_union([box(*b_) for b_ in LB] + [Point(JX, cy).buffer(3.61, 64) for cy in JY])
area = unary_union([box(*(mxp((a, b)) + mxp((c, d)))) if lane == 0 else
                    box(80 - c, b, 80 - a, d) for a, b, c, d in (SP.get("AREA1", SP["AREA"]) if lane == 1 else SP["AREA"])])

# fixed copper first
sk = []
for f in SP.get("FIXED", []):
    if f[0] == "t":
        sk.append(("t", ln(f[1]), f[2], [mxp(p) if not isinstance(p[0], str) else _xy[(lref(p[0]), p[1])] for p in f[3]], f[4]))
    else:
        p = f[2]
        sk.append(("v", ln(f[1]), mxp(p) if not isinstance(p[0], str) else _xy[(lref(p[0]), p[1])]))


def sk_geo(it):
    if it[0] == "t":
        return [({it[2]}, it[1], LineString(it[3]).buffer(it[4] / 2))]
    return [(set(LAY), it[1], Point(it[2]).buffer(VIA[0] / 2))]


for it in sk:
    obs.extend(sk_geo(it))

# ---- grid
bx0, by0, bx1, by1 = area.bounds
bx0 -= 0.5; by0 -= 0.5; bx1 += 0.5; by1 += 0.5
NX, NY = int((bx1 - bx0) / H) + 1, int((by1 - by0) / H) + 1
gx = bx0 + np.arange(NX) * H
gy = by0 + np.arange(NY) * H
XX, YY = np.meshgrid(gx, gy, indexing="ij")
inside = shapely.contains_xy(area, XX, YY)
nonroute = ~inside
LBmask = shapely.contains_xy(LBU.buffer(0.0), XX, YY)
LBOX = unary_union([box(*b_) for b_ in LB])                 # the router's launch boxes: no via of any net, ground too


def mask_of(geoms, grow):
    if not geoms:
        return np.zeros((NX, NY), bool)
    u = unary_union([g.buffer(grow, 8) for g in geoms])
    return shapely.contains_xy(u, XX, YY)


def blocked(net, w):
    """per layer: cells where a track of width w of `net` may not run; and where a via may not stand"""
    m = {}
    for L in LAY:
        gs = [g for lays, n, g in obs if L in lays and n != net]
        m[L] = mask_of(gs, CL + w / 2) | nonroute | (LBmask if net != "GND" else False)
    gsv = [g for lays, n, g in obs if n != net]
    mv = mask_of(gsv, CL + VIA[0] / 2) | nonroute | (mask_of([LBU], VIA[0] / 2) if net != "GND" else mask_of([LBOX], VIA[0] / 2))
    return m, mv


def cell(p):
    return (int(round((p[0] - bx0) / H)), int(round((p[1] - by0) / H)))


def pos(c):
    return (bx0 + c[0] * H, by0 + c[1] * H)


NB = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]


def astar(sources, targets, lays, m, mv, via_cost):
    """sources/targets: sets of (Li, i, j). Returns path list of (Li, i, j)."""
    Ls = [LAY.index(L) for L in lays]
    tgt = targets
    tl = np.array([[pos((i, j))[0], pos((i, j))[1]] for _, i, j in tgt])

    def hfun(L, i, j):
        p = pos((i, j))
        return float(np.min(np.hypot(tl[:, 0] - p[0], tl[:, 1] - p[1])))
    openh = []
    gbest = {}
    prev = {}
    for s in sources:
        gbest[s] = 0.0
        heapq.heappush(openh, (hfun(*s), 0.0, s, None))
    while openh:
        f, gc, cur, d = heapq.heappop(openh)
        if gc > gbest.get(cur, 1e18) + 1e-9:
            continue
        if cur in tgt:
            path = [cur]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            return path[::-1]
        L, i, j = cur
        Lname = LAY[L]
        for di, dj in NB:
            ni, nj = i + di, j + dj
            if not (0 <= ni < NX and 0 <= nj < NY) or m[Lname][ni, nj]:
                continue
            step = H * (1.4142 if di and dj else 1.0)
            turn = 0.0 if d is None or d == (di, dj) else 0.08
            nc = (L, ni, nj)
            ng = gc + step + turn
            if ng < gbest.get(nc, 1e18) - 1e-9:
                gbest[nc] = ng
                prev[nc] = cur
                heapq.heappush(openh, (ng + hfun(L, ni, nj), ng, nc, (di, dj)))
        if len(Ls) > 1 and not mv[i, j]:
            for L2 in Ls:
                if L2 == L:
                    continue
                nc = (L2, i, j)
                ng = gc + via_cost
                if not m[LAY[L2]][i, j] and ng < gbest.get(nc, 1e18) - 1e-9:
                    gbest[nc] = ng
                    prev[nc] = cur
                    heapq.heappush(openh, (ng + hfun(L2, i, j), ng, nc, None))
    return None


def term_cells(t, lays, net, m):
    """cells of a terminal on the allowed layers (inside its pad, or the via spot on every layer)"""
    if t[0] == "via":
        c = cell(mxp(t[1]))
        return {(LAY.index(L), c[0], c[1]) for L in lays}, ("via", mxp(t[1]))
    R, num = lref(t[0]), t[1]
    pl, n, g = pad_geo[(R, num)]
    out = set()
    x0, y0, x1, y1 = g.bounds
    for L in lays:
        if L not in pl:
            continue
        for i in range(max(0, int((x0 - bx0) / H) - 1), min(NX, int((x1 - bx0) / H) + 2)):
            for j in range(max(0, int((y0 - by0) / H) - 1), min(NY, int((y1 - by0) / H) + 2)):
                p = pos((i, j))
                if g.buffer(-0.02).contains(Point(p)):
                    out.add((LAY.index(L), i, j))
    c = g.centroid
    return out, ("pad", (c.x, c.y), pl)


def simplify(path):
    """cell path -> [(layer, [points])] runs, and via points"""
    runs, vias = [], []
    cur_L, pts = path[0][0], [pos(path[0][1:])]
    for k in range(1, len(path)):
        L, i, j = path[k]
        if L != cur_L:
            runs.append((cur_L, pts))
            vias.append(pos((i, j)))
            cur_L, pts = L, [pos((i, j))]
            continue
        pts.append(pos((i, j)))
    runs.append((cur_L, pts))
    out = []
    for L, pts in runs:
        q = [pts[0]]
        for k in range(1, len(pts) - 1):
            a, b, c = q[-1], pts[k], pts[k + 1]
            d1 = (round((b[0] - a[0]) / H), round((b[1] - a[1]) / H))
            d2 = (round((c[0] - b[0]) / H), round((c[1] - b[1]) / H))
            if d1[0] * d2[1] - d1[1] * d2[0] != 0:
                q.append(b)
        q.append(pts[-1])
        out.append((LAY[L], [(round(x, 3), round(y, 3)) for x, y in q]))
    return out, [(round(x, 3), round(y, 3)) for x, y in vias]


fails = []
for spec_net in (SP.get("NETS1", SP["NETS"]) if lane == 1 else SP["NETS"]):
    net0, w, lays, terms, via_cost = spec_net[:5]
    avoid = spec_net[5] if len(spec_net) > 5 else []
    net = ln(net0)
    m, mv = blocked(net, w)
    if avoid:
        am = mask_of([box(*(mxp((a, b)) + mxp((c, d)))) if lane == 0 else box(80 - c, b, 80 - a, d)
                      for a, b, c, d in avoid], 0.0)
        for L in LAY:
            m[L] = m[L] | am
        mv = mv | am
    gvia = [t for t in terms if t[0] == "gvia"]
    terms = [t for t in terms if t[0] != "gvia"]
    tcs = [term_cells(t, lays, net, m) for t in terms]
    for k, (cs, info) in enumerate(tcs):
        if not cs:
            fails.append("%s: terminal %s has no cell" % (net, terms[k]))
        for (L, i, j) in cs:            # a terminal's own cells are free for its net
            m[LAY[L]][i, j] = False
    tree = set(tcs[0][0])
    new_items = []
    if tcs[0][1][0] == "via":
        new_items.append(("v", net, tcs[0][1][1]))
    left = list(range(1, len(tcs)))
    ok = True
    while left:
        # nearest terminal to the tree first
        tl = np.array([[pos(c[1:])[0], pos(c[1:])[1]] for c in tree])
        left.sort(key=lambda k: float(np.min(np.hypot(tl[:, 0] - tcs[k][1][1][0], tl[:, 1] - tcs[k][1][1][1]))))
        k = left.pop(0)
        cs, info = tcs[k]
        if not cs:
            ok = False
            continue
        path = astar(tree, cs, lays, m, mv, via_cost)
        if path is None:
            fails.append("%s: no path to %s" % (net, terms[k]))
            ok = False
            continue
        runs, vias = simplify(path)
        # snap the ends to the pads' centres (a pad's own copper takes the stub)
        segs = []
        for ri, (L, pts) in enumerate(runs):
            if ri == len(runs) - 1 and info[0] == "pad":
                pts = pts + [tuple(round(v, 3) for v in info[1])]
            if ri == 0:
                c0 = pts[0]
                best = None
                for kk, (cs2, inf2) in enumerate(tcs):
                    if inf2[0] == "pad" and (LAY.index(L), ) and any(cc[1:] == cell(c0) for cc in cs2):
                        best = inf2[1]
                if best is not None:
                    pts = [tuple(round(v, 3) for v in best)] + pts
            if len(pts) >= 2:
                new_items.append(("t", net, L, pts, w))
        for v in vias:
            new_items.append(("v", net, v))
        if info[0] == "via":
            new_items.append(("v", net, info[1]))
        tree |= set(path) | cs
    if gvia and ok:
        # a ground via of the group's own: the nearest free spot (a via's room on every layer) from the group's copper
        L0g = LAY.index(lays[0])
        src = {c for c in tree if c[0] == L0g}
        tl = np.array([pos(c[1:]) for c in src])
        cand = set()
        cx, cy = tl.mean(axis=0)
        R_ = gvia[0][1] if len(gvia[0]) > 1 else 1.6
        for i in range(max(0, int((cx - R_ - bx0) / H)), min(NX, int((cx + R_ - bx0) / H))):
            for j in range(max(0, int((cy - R_ - by0) / H)), min(NY, int((cy + R_ - by0) / H))):
                if not mv[i, j] and not m[lays[0]][i, j]:
                    cand.add((L0g, i, j))
        path = astar(src, cand, (lays[0],), m, mv, via_cost) if cand else None
        if path is None:
            fails.append("%s: no ground via %s" % (net, terms)); ok = False
        else:
            runs, _ = simplify(path)
            for L, pts in runs:
                if len(pts) >= 2:
                    new_items.append(("t", net, L, pts, w))
            new_items.append(("v", net, pos(path[-1][1:])))
    # dedupe vias
    seen = set()
    for it in new_items:
        key = (it[0], it[1], it[2] if it[0] == "v" else (it[2], tuple(it[3])))
        if key in seen:
            continue
        seen.add(key)
        sk.append(it)
        obs.extend(sk_geo(it))
    print("%-10s %s" % (net, "ok" if ok else "FAILED"), flush=True)
json.dump({"lane": lane, "place": {r: list(v) for r, v in PLACE.items()}, "removed": sorted(REMOVED),
           "sk": [list(it) for it in sk], "fail": fails}, open(out, "w"), indent=0)
for f in fails:
    print("  " + f)
if png:
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MP, Circle, Rectangle
    lays_show = SP.get("LAYS", ("F.Cu", "In2.Cu"))
    fig, axs = plt.subplots(1, len(lays_show), figsize=(9 * len(lays_show), 9 * (by1 - by0) / (bx1 - bx0) + 1))
    col = {"F.Cu": "tab:red", "B.Cu": "tab:blue", "In2.Cu": "tab:orange", "In3.Cu": "tab:green"}
    for ax, lay in zip(np.atleast_1d(axs), lays_show):
        for l_, a, b, w, n in G["tracks"]:
            if l_ == lay and n not in skel_nets:
                g = LineString([a, b]).buffer(w / 2) if a != b else Point(a).buffer(w / 2)
                ax.add_patch(MP(list(g.exterior.coords), fc=col[l_], alpha=0.35 if (n in HARDN or n.startswith("+")) else 0.08))
        for x, y, d, n in G["vias"]:
            if n not in skel_nets:
                ax.add_patch(Circle((x, y), d / 2, fc="k" if n == "GND" else "0.5", alpha=0.5))
        for (R, num), (pl, n, g) in pad_geo.items():
            if lay in pl and g.geom_type == "Polygon":
                ax.add_patch(MP(list(g.exterior.coords), fc="0.35" if n == "GND" else ("orange" if R in moved else "gold"), alpha=0.75))
                c = g.centroid
                if bx0 < c.x < bx1 and by0 < c.y < by1:
                    ax.text(c.x, c.y, "%s.%s\n%s" % (R, num, n[-5:]), fontsize=4, ha="center", va="center")
        for it in sk:
            if it[0] == "t" and it[2] == lay:
                g = LineString(it[3]).buffer(it[4] / 2)
                ax.add_patch(MP(list(g.exterior.coords), fc="lime", ec="k", lw=0.3, alpha=0.85))
                ax.text(it[3][0][0], it[3][0][1], it[1][-4:], fontsize=4.5, color="darkgreen")
            elif it[0] == "v":
                ax.add_patch(Circle(it[2], VIA[0] / 2, fc="m", ec="k", lw=0.3))
                ax.text(it[2][0], it[2][1], it[1][-3:], fontsize=4, color="w", ha="center", va="center")
        for b_ in LB:
            ax.add_patch(Rectangle((b_[0], b_[1]), b_[2] - b_[0], b_[3] - b_[1], fill=False, ec="c", ls="--", lw=0.6))
        for p in SP.get("POUR", []):
            ax.add_patch(MP([mxp(q) for q in p], fill=False, ec="purple", lw=1.0))
        a_ = area if area.geom_type == "Polygon" else None
        for gg in (getattr(area, "geoms", [area])):
            ax.add_patch(MP(list(gg.exterior.coords), fill=False, ec="b", ls=":", lw=0.8))
        ax.set_xlim(bx0, bx1); ax.set_ylim(by1, by0); ax.set_aspect("equal"); ax.grid(True, lw=0.2); ax.set_title(lay)
        ax.set_xticks(np.arange(math.floor(bx0), math.ceil(bx1) + 1, 1.0))
    fig.tight_layout(); fig.savefig(png, dpi=120)
