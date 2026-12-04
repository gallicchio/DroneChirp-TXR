"""cut_costs.py BOARD OUT.json -- (Pod layout agent 13, 2026-12-03) the cut-line capacity of the band north of y 70: for
E-W lines y = 10 ... 70 (full width) and N-S lines x = 30 ... 70 (over y 0-30, the J1 / U903 / U906 corner), on each
routing layer (F, In2, In3, B), the length blocked by each category of copper (0.225 mm round each item: a 0.15 mm track
and its 0.15 mm clearance), the free length, and the nets that must cross (pins on both sides).  Lengths / 0.3 mm =
tracks.  RX0/RX1's in3_keep is added as a virtual In3 band (gen/lanes.IN3_REACH round their In2 legs) and its via ban
(IN3_VIA_REACH) as a virtual band on every layer, where the board has those In2 legs.  KiCad's Python."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "gen"))
import pcbnew                 # noqa: E402
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
ob = b.GetBoardEdgesBoundingBox(); OX, OY = mm(ob.GetLeft()) + 0.05, mm(ob.GetTop()) + 0.05
X0, X1 = 0.0, 80.0
LAY = {pcbnew.F_Cu: "F", pcbnew.In2_Cu: "In2", pcbnew.In3_Cu: "In3", pcbnew.B_Cu: "B"}
C = 0.225
CAT = [("heater bus (RC3)", {"+3V3_HEAT", "+3V3_HTR", "+5V_HEAT", "HEAT_EN"}, {"U516", "U517", "NT401", "C538", "C539", "C540", "C541"}),
       ("+5V", {"+5V"}, set()),
       ("VIO", {"VIO"}, set()),
       ("ISNS lines", {"ISNS_RF", "ISNS_PLL", "ISNS_CML"}, set()),
       ("REFCLK lane", {"REFCLK_P", "REFCLK_N"}, set()),
       ("P2C lane", {"P2C_CLK_P", "P2C_CLK_N"}, set()),
       ("RX lanes", {"RX0_P", "RX0_N", "RX1_P", "RX1_N"}, set()),
       ("converters (RC3)", {"CML_SNS_A", "CML_SNS_B", "FF_NTC_A_P", "FF_NTC_A_N", "FF_NTC_B_P", "FF_NTC_B_N", "SNS_SCL",
                             "SNS_SDA", "Net-(U416-AIN3)", "Net-(U417-AIN3)", "SNS_CML"}, {"U416", "U417"}),
       ("REF_MON network", {"REF_MON_AC", "REF_MON_BIAS", "REF_OUT2P", "REF_OUT2N", "S_REF_MON"}, {"U105"}),
       ("GND", {"GND"}, set())]
def cat_of(net, ref=None):
    for name, nets, refs in CAT:
        if net in nets or (ref and ref in refs):
            return name
    return "other"
items = []        # (layer or None for all, cat, geometry): seg (ax, ay, bx, by, hw) or box (x0, y0, x1, y1)
for t in b.GetTracks():
    n = t.GetNetname().split("/")[-1]
    if t.GetClass() == "PCB_VIA":
        x, y = mm(t.GetPosition().x) - OX, mm(t.GetPosition().y) - OY
        r = mm(t.GetWidth(pcbnew.F_Cu)) / 2 + C
        items.append((None, cat_of(n), ("seg", x, y, x, y, r)))
    elif t.GetLayer() in LAY:
        items.append((LAY[t.GetLayer()], cat_of(n), ("seg", mm(t.GetStart().x) - OX, mm(t.GetStart().y) - OY,
                      mm(t.GetEnd().x) - OX, mm(t.GetEnd().y) - OY, mm(t.GetWidth()) / 2 + C)))
        if n in ("RX0_P", "RX0_N", "RX1_P", "RX1_N") and t.GetLayer() == pcbnew.In2_Cu:
            w = mm(t.GetWidth()); r3 = w / 2 + 3 * w + 0.3; rv = w / 2 + 3 * w + 0.425
            g = (mm(t.GetStart().x) - OX, mm(t.GetStart().y) - OY, mm(t.GetEnd().x) - OX, mm(t.GetEnd().y) - OY)
            items.append(("In3", "RX in3_keep", ("seg",) + g + (r3 + C - 0.075,)))
            for L in ("F", "In2", "In3", "B"):
                items.append((L, "RX in3_keep via ban", ("seg",) + g + (rv,)))
pin = {}
for fp in b.GetFootprints():
    ref = fp.GetReference()
    for p in fp.Pads():
        n = p.GetNetname().split("/")[-1]
        bb = p.GetBoundingBox()
        box = (mm(bb.GetLeft()) - OX - C, mm(bb.GetTop()) - OY - C, mm(bb.GetRight()) - OX + C, mm(bb.GetBottom()) - OY + C)
        for L, ln in LAY.items():
            if p.IsOnLayer(L):
                items.append((ln, cat_of(n, ref), ("box",) + box))
        if n and n != "GND" and not n.startswith("unconnected"):
            pin.setdefault(n, []).append(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2))
_ol = pcbnew.SHAPE_POLY_SET()                # the milled slots (the outline's holes): 0.3 mm edge rule + C round each
b.GetBoardPolygonOutlines(_ol, True)
for _i in range(_ol.OutlineCount()):
    for _h in range(_ol.HoleCount(_i)):
        _bb = _ol.Hole(_i, _h).BBox()
        _box = (mm(_bb.GetX()) - OX - 0.3 - C, mm(_bb.GetY()) - OY - 0.3 - C, mm(_bb.GetRight()) - OX + 0.3 + C,
                mm(_bb.GetBottom()) - OY + 0.3 + C)
        for _ln in LAY.values():
            items.append((_ln, "slots", ("box",) + _box))
ZONES = []        # (layer name, cat, SHAPE_POLY_SET outline)
for z in b.Zones():
    if z.GetIsRuleArea():
        if not z.GetDoNotAllowTracks():
            continue
        cat = "keep-out areas"
    else:
        n = z.GetNetname().split("/")[-1]
        if n == "GND" or not n:
            continue                       # a ground pour yields to a track
        cat = cat_of(n) if cat_of(n) != "other" else "supply pours"
    for L, ln in LAY.items():
        if z.IsOnLayer(L):
            ZONES.append((ln, cat, z.Outline()))

def cuts(geom, axis, c, lo, hi):
    """the interval geom blocks on the line (axis 'y': y = c, x in [lo, hi]; 'x': x = c, y in [lo, hi])"""
    if geom[0] == "box":
        x0, y0, x1, y1 = geom[1:]
        if axis == "x":
            x0, y0, x1, y1 = y0, x0, y1, x1
        return (max(lo, x0), min(hi, x1)) if y0 <= c <= y1 and x0 < hi and x1 > lo else None
    ax, ay, bx, by, r = geom[1:]
    if axis == "x":
        ax, ay, bx, by = ay, ax, by, bx
    if not (min(ay, by) - r <= c <= max(ay, by) + r):
        return None
    if abs(by - ay) < 1e-9:
        a, e = min(ax, bx) - r, max(ax, bx) + r
    else:
        import math
        u = max(0.0, min(1.0, (c - ay) / (by - ay))); x = ax + u * (bx - ax)
        L = math.hypot(bx - ax, by - ay); s = r * L / abs(by - ay) if abs(by - ay) > 1e-9 else r
        a, e = x - s, x + s
    a, e = max(lo, a), min(hi, e)
    return (a, e) if e > a else None

def union(iv):
    iv = sorted(iv); tot = 0.0; cur = None
    for a, e in iv:
        if cur is None or a > cur[1]:
            if cur: tot += cur[1] - cur[0]
            cur = [a, e]
        else:
            cur[1] = max(cur[1], e)
    return tot + (cur[1] - cur[0] if cur else 0.0)

lines = [("y", c, X0, X1) for c in (10, 15, 20, 25.5, 30, 40, 50, 55, 60, 65, 70)] + \
        [("x", c, 0.0, 30.0) for c in (30, 35, 40, 45, 50, 55, 60, 65, 70)]
STEP = 0.1
res = []
for axis, c, lo, hi in lines:
    n = int(round((hi - lo) / STEP))
    row = dict(line="%s=%g" % (axis, c), span=hi - lo, layers={})
    for L in ("F", "In2", "In3", "B"):
        sets = [set() for _ in range(n)]
        for lay, cat, g in items:
            if lay is not None and lay != L:
                continue
            v = cuts(g, axis, c, lo, hi)
            if v:
                for k in range(max(0, int((v[0] - lo) / STEP)), min(n, int((v[1] - lo) / STEP) + 1)):
                    sets[k].add(cat)
        for lay, cat, poly in ZONES:
            if lay != L:
                continue
            for k in range(n):
                t = lo + (k + 0.5) * STEP
                x, y = (t, c) if axis == "y" else (c, t)
                if cat not in sets[k] and poly.Contains(pcbnew.VECTOR2I(pcbnew.FromMM(x + OX), pcbnew.FromMM(y + OY))):
                    sets[k].add(cat)
        cats = sorted({x for s_ in sets for x in s_})
        hard = [s_ - {"RX in3_keep via ban"} if L != "In3" else s_ for s_ in sets]
        row["layers"][L] = dict(free=round(sum(1 for s_ in hard if not s_) * STEP, 1),
                                own={k: round(sum(1 for s_ in sets if k in s_) * STEP, 1) for k in cats},
                                only={k: round(sum(1 for s_ in sets if s_ == {k}) * STEP, 1) for k in cats})
    need = 0
    for nn, ps in pin.items():
        if axis == "y":
            if any(p[1] < c for p in ps) and any(p[1] > c for p in ps):
                need += 1
        else:
            band = [p for p in ps if lo <= p[1] <= hi]
            if any(p[0] < c for p in band) and any(p[0] > c for p in band):
                need += 1
    row["nets_crossing"] = need
    res.append(row)
json.dump(res, open(sys.argv[2], "w"), indent=1)
for r in res:
    print("%-6s nets %3d | " % (r["line"], r["nets_crossing"]) + " ".join("%s %5.1f" % (L, r["layers"][L]["free"]) for L in ("F", "In2", "In3", "B")) +
          " | free tracks %d" % sum(int(r["layers"][L]["free"] / 0.3) for L in ("F", "In2", "In3", "B")))
