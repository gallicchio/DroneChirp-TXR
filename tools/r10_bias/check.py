"""design.py DUMP LANE SPEC.py [PNG] -- check a bias-block placement + planned skeleton (lane 0 frame in SPEC; lane 1
mirrored) against a planned board's dump.  SPEC defines PLACE {ref: (x, y, rot, side)} and SK [("t", net, L, pts, w) |
("v", net, (x, y))] in lane-0 frame with lane-0 net names (G0_*)."""
import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _M = _os.path.dirname(_os.path.dirname(_HERE))
import json, sys, math, runpy
sys.path.insert(0, _HERE)
sys.path.insert(0, _os.path.join(_M, "gen"))
import geo
import rc3_split as S
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union

dump, lane, spec = sys.argv[1], int(sys.argv[2]), sys.argv[3]
png = sys.argv[4] if len(sys.argv) > 4 else None
SP = runpy.run_path(spec, init_globals={"GEO": geo, "S": S})
G = json.load(open(dump))
LAY = ["F.Cu", "In2.Cu", "B.Cu", "In3.Cu"]
mxp = lambda p: p if lane == 0 else (80.0 - p[0], p[1])
ln = lambda n: n if lane == 0 or not n.startswith("G0_") else "G1_" + n[3:]
PLACE = {}
REMOVED = set()
for r, v in SP["PLACE"].items():
    if v is None:
        REMOVED.add(S.lane_ref(r, lane) if r not in ("U508", "C513") else ({"U508": "U505", "C513": "C510"}[r] if lane else r))
        continue
    x, y, rot, s = v
    R = S.lane_ref(r, lane) if r not in ("U508", "C513") else ({"U508": "U505", "C513": "C510"}[r] if lane else r)
    X, Y = mxp((x, y))
    PLACE[R] = (X, Y, (rot if lane == 0 else (180 - rot) % 360) if not R.startswith("J") else rot, s)
if lane == 1:
    for R, v in SP.get("PLACE1", {}).items():
        if v is None:
            PLACE.pop(R, None); REMOVED.add(R)
        else:
            PLACE[R] = tuple(v)
VIA = SP.get("VIA", (0.45, 0.25))
def _lref(r):
    return S.lane_ref(r, lane) if r not in ("U508", "C513") else ({"U508": "U505", "C513": "C510"}[r] if lane else r)


def _pt(p):
    if isinstance(p[0], str):
        R_ = _lref(p[0])
        if R_ in PLACE:
            x, y, rot, s = PLACE[R_]
            return next(c for num, n, c, b in geo.pads_of(R_, x, y, rot, s) if num == p[1])
        return _xy0[(R_, p[1])]
    return mxp(p)


_xy0 = {}
for lays, poly, n, nm, d in G["pads"]:
    r_, p_ = nm.split(".")
    _xy0[(r_, p_)] = (sum(q[0] for q in poly) / len(poly), sum(q[1] for q in poly) / len(poly))
SK = []
if SP.get("SKJSON"):                      # a router's output: board mm of this lane, real net names
    _d = json.load(open(SP["SKJSON"]))
    for it in _d["sk"]:
        SK.append(("t", it[1], it[2], [tuple(p) for p in it[3]], it[4]) if it[0] == "t" else ("v", it[1], tuple(it[2])))
for it in SP.get("SK", []):
    if it[0] == "t":
        SK.append(("t", ln(it[1]), it[2], [_pt(p) for p in it[3]], it[4]))
    else:
        SK.append(("v", ln(it[1]), _pt(it[2])))
HARD = {ln(n) for n in ("G0_JACK", "G0_SM1", "G0_SM2", "G0_SP", "G0_SU", "G0_UB")} | {"GND"} | \
       ({"TX0_P", "TX0_N"} if lane == 0 else {"TX1_P", "TX1_N"})
moved = set(PLACE) | REMOVED
bias = {r for r in moved}
# obstacles
pads = []          # (layers, net, name, poly)
import os as _os
PD = json.load(open(_os.environ["PLANDUMP"])) if _os.environ.get("PLANDUMP") else None
for lays, poly, n, nm, d in (PD or G)["pads"]:
    if nm.split(".")[0] in moved or len(poly) < 3:
        continue
    pads.append((set(lays) if d == 0 else set(LAY), n, nm, box(*Polygon(poly).bounds)))   # (the plan's check: boxes)
for r, (x, y, rot, s) in PLACE.items():
    for num, n, c, (x0, y0, x1, y1) in geo.pads_of(r, x, y, rot, s):
        lays = set(LAY) if geo.COMPS[r].startswith("SMA") else {s + ".Cu"}
        pads.append((lays, n, "%s.%s" % (r, num), box(x0, y0, x1, y1)))
newpad_names = {p[2] for p in pads if p[2].split(".")[0] in moved}
tr_hard, tr_soft = [], []
skel_nets = {it[1] for it in SK}
for l_, a, b, w, n in G["tracks"]:
    if l_ not in LAY or n in skel_nets:
        continue
    g = LineString([a, b]).buffer(w / 2) if a != b else Point(a).buffer(w / 2)
    (tr_hard if n in HARD and n != "GND" else tr_soft).append((l_, n, g))
_xy = {}
for lays, poly, n, nm, d in G["pads"]:
    r_, p_ = nm.split(".")
    _xy[(r_, p_)] = (sum(q[0] for q in poly) / len(poly), sum(q[1] for q in poly) / len(poly))
_xy.setdefault(("C701", "1"), (30.0, 34.8)); _xy.setdefault(("C801", "1"), (50.0, 34.8))
S.SKELETON = "/nonexistent"
RFV = [c[2] for c in S.copper(lane, lambda r, n: _xy[(r, n)]) if c[0] == "via"]
if PD is not None:                         # the plan's own copper (before the skeleton): hard
    for l_, a, b, w, n in PD["tracks"]:
        if l_ in LAY and not (n in skel_nets and n[:3] in ("G0_", "G1_")):
            HARD.add(n)
            tr_hard.append((l_, n, LineString([a, b]).buffer(w / 2) if a != b else Point(a).buffer(w / 2)))
vi_hard, vi_soft = [], []
if PD is not None:
    for x, y, d, n in PD["vias"]:
        if not (n in skel_nets and n[:3] in ("G0_", "G1_")):
            vi_hard.append((n, Point(x, y).buffer(d / 2), (x, y)))
for x, y, d, n in G["vias"]:
    if n in skel_nets:
        continue
    hard = n in HARD and (n != "GND" or min(x, 80 - x) < 1.05 or any(abs(x - a) + abs(y - b) < 0.05 for a, b in RFV))
    (vi_hard if hard else vi_soft).append((n, Point(x, y).buffer(d / 2), (x, y)))
JX = 5.4 if lane == 0 else 74.6
import rc3_split as _SP
JY = (_SP.PIN_ANT[1], _SP.PIN_UB[1])     # J701's and J703's pins (lane-0 frame)
LB = [b_ for cy in JY for b_ in geo.launch_boxes(JX, cy)]
LBU = unary_union([box(*b_) for b_ in LB] + [Point(JX, cy).buffer(3.61, 64) for cy in JY])
probs = []
CL = 0.15


def chk(geom, layer, net, what, cl=CL, soft=True):
    for lays, n, nm, poly in pads:
        if layer in lays and n != net and geom.distance(poly) < cl - 1e-6:
            probs.append("%s: pad %s (%s) %.3f" % (what, nm, n, geom.distance(poly)))
    for l_, n, g in tr_hard + (tr_soft if soft else []):
        if l_ == layer and n != net and geom.distance(g) < cl - 1e-6:
            probs.append("%s: %s track %s %.3f%s" % (what, l_, n, geom.distance(g), "" if n in HARD else " (soft)"))
    for n, g, xy in vi_hard + (vi_soft if soft else []):
        if n != net and geom.distance(g) < cl - 1e-6:
            probs.append("%s: via %s at (%.2f, %.2f) %.3f%s" % (what, n, xy[0], xy[1], geom.distance(g), "" if n in HARD else " (soft)"))


# moved pads: launch boxes, other pads (0.2), hard tracks/vias
for lays, n, nm, poly in pads:
    if nm not in newpad_names or nm.startswith("J"):
        continue
    if n != "GND" and poly.intersects(LBU):
        probs.append("pad %s (%s) touches the launch keep-out" % (nm, n))
    for L in lays:
        for lays2, n2, nm2, poly2 in pads:
            if nm2 != nm and L in lays2 and n2 != n and poly.distance(poly2) < 0.2 - 1e-6 and (nm2 not in newpad_names or nm < nm2):
                probs.append("pad %s (%s) to pad %s (%s) %.3f" % (nm, n, nm2, n2, poly.distance(poly2)))
        chk(poly, L, n, "pad %s" % nm, soft=False)
# courtyards (same side)
crt = {}
for r, (x, y, rot, s) in PLACE.items():
    if r.startswith("J"):
        continue
    crt[r] = (s, box(*geo.court(r, x, y, rot, s)))
for fr, s, x, y, poly in G["fps"]:
    if fr in moved or not poly:
        continue
    crt[fr] = (s, Polygon(poly).buffer(0))
for r in PLACE:
    if r not in crt:
        continue
    s, c = crt[r]
    for r2, (s2, c2) in crt.items():
        if r2 != r and s2 == s and c.intersection(c2).area > 0.02 and (r2 not in PLACE or r < r2):
            probs.append("courtyard %s overlaps %s (%.2f mm2)" % (r, r2, c.intersection(c2).area))
# skeleton
skg = []
for it in SK:
    if it[0] == "t":
        _, n, L, pts, w = it
        g = LineString(pts).buffer(w / 2)
        if n != "GND" and g.intersects(LBU):
            probs.append("skeleton %s on %s touches the launch keep-out" % (n, L))
        chk(g, L, n, "track %s %s %s" % (n, L, pts[0]))
        skg.append((L, n, g))
    else:
        _, n, (x, y) = it
        g = Point(x, y).buffer(VIA[0] / 2)
        if n != "GND" and Point(x, y).buffer(VIA[0] / 2).intersects(LBU):
            probs.append("skeleton via %s at (%.2f, %.2f) touches the launch keep-out" % (n, x, y))
        for L in LAY:
            chk(g, L, n, "via %s (%.2f, %.2f) %s" % (n, x, y, L))
        skg.append(("*", n, g))
for i, (L, n, g) in enumerate(skg):
    for L2, n2, g2 in skg[i + 1:]:
        if n2 != n and (L == L2 or L == "*" or L2 == "*") and g.distance(g2) < CL - 1e-6:
            probs.append("skeleton %s/%s vs %s/%s %.3f" % (n, L, n2, L2, g.distance(g2)))
# connectivity of each skeleton net: pads + skeleton pieces
for net in sorted(skel_nets - {"GND"}):
    items = [("pad", nm, lays, poly) for lays, n, nm, poly in pads if n == net]
    items += [("sk", L, {L} if L != "*" else set(LAY), g) for L, n, g in skg if n == net]
    par = list(range(len(items)))

    def f(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if items[i][2] & items[j][2] and items[i][3].distance(items[j][3]) < 1e-3:
                par[f(i)] = f(j)
    groups = {}
    for i, it in enumerate(items):
        groups.setdefault(f(i), []).append(it[1] if it[0] == "pad" else "sk")
    gp = [sorted(set(v) - {"sk"}) for v in groups.values()]
    gp = [g for g in gp if g]
    print("net %-8s %d piece(s): %s" % (net, len(gp), " | ".join(",".join(g) for g in gp)))
print("%d problems" % len(probs))
for p in probs:
    print("  " + p)
if png:
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MP, Circle, Rectangle
    xs = SP.get("VIEW", (0, 38, 16, 60))
    x0, y0, x1, y1 = xs if lane == 0 else (80 - xs[2], xs[1], 80 - xs[0], xs[3])
    NL = len(SP.get("LAYS", "abc")); fig, axs = plt.subplots(1, NL, figsize=(8 * NL, 8 * (x1 - x0) and 8 * (y1 - y0) / (x1 - x0) + 1))
    col = {"F.Cu": "tab:red", "B.Cu": "tab:blue", "In2.Cu": "tab:orange", "In3.Cu": "tab:green"}
    for ax, lay in zip(axs, SP.get("LAYS", ("F.Cu", "B.Cu", "In2.Cu"))):
        for l_, n, g in tr_hard + tr_soft:
            if l_ == lay:
                ax.add_patch(MP(list(g.exterior.coords), fc=col[l_], alpha=0.35 if n in HARD else 0.12))
        for n, g, xy in vi_hard + vi_soft:
            ax.add_patch(Circle(xy, 0.225, fc="k" if n == "GND" else "0.6", alpha=0.7 if n in HARD else 0.3))
        for lays, n, nm, poly in pads:
            if lay in lays and poly.geom_type == "Polygon":
                ax.add_patch(MP(list(poly.exterior.coords), fc="0.35" if n == "GND" else ("orange" if nm in newpad_names else "gold"), alpha=0.75))
                c = poly.centroid
                if x0 < c.x < x1 and y0 < c.y < y1:
                    ax.text(c.x, c.y, "%s\n%s" % (nm, n[-6:]), fontsize=4.5, ha="center", va="center")
        for L, n, g in skg:
            if L == lay or L == "*":
                ax.add_patch(MP(list(g.exterior.coords), fc="m" if L == "*" else "lime", ec="k", lw=0.3, alpha=0.9))
                c = g.centroid
                ax.text(c.x, c.y, n[-3:], fontsize=5, color="k")
        [ax.add_patch(Circle((JX, cy), 3.61, fill=False, ec="c", ls=":", lw=0.7)) for cy in JY]
        for b_ in LB:
            ax.add_patch(Rectangle((b_[0], b_[1]), b_[2] - b_[0], b_[3] - b_[1], fill=False, ec="c", ls="--", lw=0.7))
        for p in SP.get("POUR", []):
            pts = [mxp(q) for q in p]
            ax.add_patch(MP(pts, fill=False, ec="purple", lw=1.0))
        ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect("equal"); ax.grid(True, lw=0.2); ax.set_title(lay)
        ax.set_xticks([x0 + i for i in range(int(x1 - x0) + 1)])
    fig.tight_layout(); fig.savefig(png, dpi=110)
