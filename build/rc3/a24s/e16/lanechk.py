#!/usr/bin/env python3
"""lanechk.py BOARD LANE.json [BOXES.json|cfg.json] [--lanes LANES.json] (E16, pod agent 24, 2026-12-19; KiCad python,
reads only): what on BOARD stands in a fixed-geometry lane's way (lanegeom.py's "path").  Per lane track: every other
net's track on its layer, pad on its layer, and via (any layer) closer than CLEAR (0.16 mm, the planned lines' rule in
routes._clear_of) edge to edge; and, for a net of another fast group (e19/pairgap.py's list), closer than FAST (0.5 mm)
on the same layer.  Per lane via: every other net's copper on every layer closer than CLEAR (pads, tracks, vias) and
drills closer than HOLE (0.25 mm wall to wall).  Each item is marked: in a box (the cfg's "boxes", KiCad page mm, grown
by JOIN 0.3) or HELD (outside every box: the local plan keeps it), and LANE when its net is a lanes.json lane's (held
whole by the local plan).  Board frame = KiCad - (30, 97)."""
import sys, json, math, collections
import pcbnew
lanes_p = sys.argv[sys.argv.index("--lanes") + 1] if "--lanes" in sys.argv else None
corr_a = sys.argv[sys.argv.index("--corr") + 1] if "--corr" in sys.argv else None
args = [a for a in sys.argv[1:] if not a.startswith("--") and a not in (lanes_p, corr_a)]
board_p, lane_p = args[0], args[1]
cfg = json.load(open(args[2])) if len(args) > 2 else {}
CLEAR, FAST, HOLE, JOIN = 0.16, 0.5, 0.25, 0.3
boxes = [(b[0] - 30 - JOIN, b[1] - 97 - JOIN, b[2] - 30 + JOIN, b[3] - 97 + JOIN) for b in cfg.get("boxes", [])]
G = {"Q0": ["Net-(U103-Q0)", "Net-(U103-Q0_N)", "Net-(U201-CLK)", "Net-(U201-CLK_N)"],
     "Q2": ["Net-(U103-Q2)", "Net-(U103-Q2_N)", "Net-(U301-CLK)", "Net-(U301-CLK_N)"],
     "CLK_SM": ["CLK_SM_P", "CLK_SM_N", "SM_CK", "SM_CKB"],
     "DCLK": ["DCLK_AC", "DCLK_CRMS", "DCLK_DECL", "DCLK_DECLR", "DCLK_IN", "DCLK_T", "DCLK_VINM"],
     "REF_MON": ["REF_MON_P", "REF_MON_N", "SQ2_P", "SQ2_N"], "DLY_OUT": ["DLY_OUT_P", "DLY_OUT_N"],
     "OUT0/REFCLK": ["Net-(U104-OUT0_P)", "Net-(U104-OUT0_N)", "REFCLK_P", "REFCLK_N"],
     "OUT1/P2C_CLK": ["Net-(U104-OUT1_P)", "Net-(U104-OUT1_N)", "P2C_CLK_P", "P2C_CLK_N"],
     "OUT2": ["REFBUF_OUT2_P", "Net-(U104-OUT2_N)"],
     "OUT3/REFCLK1": ["Net-(U104-OUT3_P)", "Net-(U104-OUT3_N)", "REFCLK1_P", "REFCLK1_N"],
     "TX0": ["TX0_P", "TX0_N"], "TX1": ["TX1_P", "TX1_N"], "TX2": ["TX2_P", "TX2_N", "TX2_MMCX_P", "TX2_MMCX_N"],
     "RX0": ["G0_MUX_P", "G0_MUX_N", "RX0_P", "RX0_N"], "RX1": ["G1_MUX_P", "G1_MUX_N", "RX1_P", "RX1_N"],
     "RX2": ["SM_Q", "SM_QB", "RX2_P", "RX2_N"], "LOOP0": ["LOOP0_P", "LOOP0_N"], "LOOP1": ["LOOP1_P", "LOOP1_N"],
     "INJ0": ["INJ0_P", "INJ0_N", "G0_INJP", "G0_INJN"], "INJ1": ["INJ1_P", "INJ1_N", "G1_INJP", "G1_INJN"],
     "SQ": ["SQ_P", "SQ_N"]}
grp = {n: g for g, ns in G.items() for n in ns}
lane = json.load(open(lane_p))
own = set(lane.get("pair") or [lane["net"]])
own_g = {grp.get(n) for n in own}
lane_nets = set()
if lanes_p:
    for l in json.load(open(lanes_p))["lanes"]:
        lane_nets |= set(l.get("pair") or [l.get("net")])
b = pcbnew.LoadBoard(board_p)
mm = lambda p: (pcbnew.ToMM(p.x) - 30, pcbnew.ToMM(p.y) - 97)
short = lambda n: n.split("/")[-1]


def pseg(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def sseg(a, c, p, q):
    def s(o, x, y):
        return (x[0] - o[0]) * (y[1] - o[1]) - (x[1] - o[1]) * (y[0] - o[0])
    if s(a, c, p) * s(a, c, q) < 0 and s(p, q, a) * s(p, q, c) < 0:
        return 0.0
    return min(pseg(a, p, q), pseg(c, p, q), pseg(p, a, c), pseg(q, a, c))


items = []        # (net, layers set or 'all', kind, geom, hw, what, drill)
for t in b.GetTracks():
    n = short(t.GetNetname())
    if t.GetClass() == "PCB_VIA":
        p = mm(t.GetPosition())
        items.append((n, "all", "disc", (p, p), pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2, "via", pcbnew.ToMM(t.GetDrillValue()) / 2))
    else:
        items.append((n, {b.GetLayerName(t.GetLayer())}, "seg", (mm(t.GetStart()), mm(t.GetEnd())), pcbnew.ToMM(t.GetWidth()) / 2, "track", 0))
for fp in b.GetFootprints():
    for p in fp.Pads():
        n = short(p.GetNetname())
        ls = {b.GetLayerName(L) for L in p.GetLayerSet().CuStack()}
        bb = p.GetBoundingBox()
        x0, y0 = mm(pcbnew.VECTOR2I(bb.GetX(), bb.GetY())); x1, y1 = mm(pcbnew.VECTOR2I(bb.GetRight(), bb.GetBottom()))
        dr = pcbnew.ToMM(p.GetDrillSize().x) / 2 if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else 0
        items.append((n, ls, "rect", (x0, y0, x1, y1), 0.0, "%s.%s" % (fp.GetReference(), p.GetNumber()), dr))


def dist(kind, geom, hw, a, c):
    if kind == "disc":
        return sseg(a, c, geom[0], geom[0]) - hw
    if kind == "seg":
        return sseg(a, c, geom[0], geom[1]) - hw
    x0, y0, x1, y1 = geom
    if x0 <= a[0] <= x1 and y0 <= a[1] <= y1 or x0 <= c[0] <= x1 and y0 <= c[1] <= y1:
        return 0.0
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return min(sseg(a, c, pts[i - 1], pts[i]) for i in range(4))


def where(kind, geom):
    xs = [geom[0][0], geom[1][0]] if kind in ("seg", "disc") else [geom[0], geom[2]]
    ys = [geom[0][1], geom[1][1]] if kind in ("seg", "disc") else [geom[1], geom[3]]
    inside = all(any(B[0] <= x <= B[2] and B[1] <= y <= B[3] for B in boxes) for x, y in zip(xs, ys))
    part = any(any(B[0] <= x <= B[2] and B[1] <= y <= B[3] for B in boxes) for x, y in zip(xs, ys))
    return "in a box" if inside else ("CROSSES a box edge" if part else "HELD")


corr_p = sys.argv[sys.argv.index("--corr") + 1] if "--corr" in sys.argv else None
if corr_p:                         # other corridors' lines (timing_corridors.json), as items "CORRIDOR <name>"
    tab = json.load(open(corr_p))
    for c in tab["corridors"] + tab.get("crossings", []):
        if set(c.get("for") or c.get("nets") or [c.get("net", "")]) & own:
            continue
        for l in c["lines"]:
            a, e = tuple(l["a"]), tuple(l["b"])
            if l.get("via"):
                items.append((short(l["net"]), {l["layer"]}, "disc", (a, a), l["hw"], "CORRIDOR " + c["name"][:22], 0))
            else:
                items.append((short(l["net"]), {l["layer"]}, "seg", (a, e), l["hw"], "CORRIDOR " + c["name"][:22], 0))
hits = collections.OrderedDict()
for n, L, pts, w in lane["path"]["tracks"]:
    for a, c in zip(pts, pts[1:]):
        for it in items:
            m, ls, kind, geom, hw, what, dr = it
            if m in own or (ls != "all" and L not in ls):
                continue
            d = dist(kind, geom, hw, tuple(a), tuple(c)) - w / 2
            fast = grp.get(m) is not None and grp.get(m) not in own_g and kind != "rect"
            if d < CLEAR or (fast and d < FAST and ls != "all"):
                key = (m, what, kind, tuple(map(tuple, geom)) if kind != "rect" else geom)
                hits.setdefault(key, []).append((round(d, 3), L, short(n)[-4:]))
for n, x, y, size, drill in lane["path"]["vias"]:
    for it in items:
        m, ls, kind, geom, hw, what, dr = it
        if m in own:
            continue
        d = dist(kind, geom, hw, (x, y), (x, y)) - size / 2
        dh = 9
        if dr:
            c = geom[0] if kind == "disc" else ((geom[0] + geom[2]) / 2, (geom[1] + geom[3]) / 2)
            dh = math.hypot(c[0] - x, c[1] - y) - dr - drill / 2
        if d < CLEAR or dh < HOLE:
            key = (m, what, kind, tuple(map(tuple, geom)) if kind != "rect" else geom)
            hits.setdefault(key, []).append((round(min(d, dh), 3), "via (%.2f,%.2f)" % (x, y), short(n)[-4:]))
print("%s: lane %s (%d tracks pieces, %d vias): %d items of other nets in the way (CLEAR %.2f, FAST %.2f for other fast groups, HOLE %.2f)"
      % (board_p, lane["name"], sum(len(t[2]) - 1 for t in lane["path"]["tracks"]), len(lane["path"]["vias"]), len(hits), CLEAR, FAST, HOLE))
cnt = collections.Counter()
for (m, what, kind, geom), v in sorted(hits.items(), key=lambda kv: (where(kv[0][2], kv[0][3]), kv[0][0])):
    w_ = where(kind, geom)
    tag = w_ + (", LANE" if m in lane_nets else "") + (", FAST %s" % grp[m] if m in grp else "")
    cnt[w_ + (" LANE" if m in lane_nets else "")] += 1
    g = ("(%.2f,%.2f)-(%.2f,%.2f)" % (geom[0][0], geom[0][1], geom[1][0], geom[1][1])) if kind == "seg" else \
        ("(%.2f,%.2f)" % geom[0] if kind == "disc" else "[%.2f,%.2f,%.2f,%.2f]" % geom)
    print("  %-18s %-6s %-26s %-34s min %.3f on %s" % (m[:18], what if kind != "seg" or what.startswith("CORR") else "track", g,
                                                       tag, min(x[0] for x in v), "/".join(sorted({str(x[1])[:14] for x in v}))))
print("summary: " + ", ".join("%s %d" % kv for kv in sorted(cnt.items())))
