#!/usr/bin/env python3
"""corridor.py FIX.json MODEL_BOARD.json MODEL_PLAN.json FINISHED.json[,FINISHED.json] OUTDIR [--run]  (agent 23f, 2026-12-16;
the coordinator's standing check after VregIN: no fix may take another net's only corridor unseen)

For every row a fix adds (its "new" entries' rows and its "fix" adds): the copper of OTHER nets on each finished board
(pi/extract JSON, board + 25) that the row now occupies -- a track on the row's layer, or a via (any layer; a via row
against tracks on every layer), closer than the two half widths + CLR (0.16) -- and that is the router's: not on MODEL_BOARD
(the planned board with the fix applied: pads, gen copper, plan rows), compared segment by segment (0.02 mm).
For each such net, its router chain through the hit (the router copper joined to the hit item, end to end and through
vias) and the chain's ends on planned copper (MODEL_BOARD's copper of that net: pads, fan-outs, rows).  With --run, a
net_pocket pass A on MODEL (every wall hard, the fix's rows included) between the chain's first end and each other end,
in the chain's box + BOXM (12) mm (a 3 mm box missed VTUNE_MON's real detours: calibrate on the model without the fix): "free path" when it finds a link, "NO FREE PATH" otherwise (then the net needs planned copper
or the row must move).  A fix that moves parts also lists their pads in "moves": each is checked against MODEL_PLAN's
copper of other nets, PADCLR (0.25) mm at least, and with --plan-board EXTRACT.json against a planned board's copper as
well (see below), and with it the board-geometry check (outline, slots, holes, courtyards; see below).  Writes
OUTDIR/corridor.txt; em python."""
import json, math, os, re, sys, subprocess, collections
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree
FIX, MB, MP, FIN, OUT = sys.argv[1:6]; RUN = "--run" in sys.argv
PB = sys.argv[sys.argv.index("--plan-board") + 1] if "--plan-board" in sys.argv else None   # see the moved-pad check
CLR = float(os.environ.get("CLR", "0.16")); O = 25.0
LN = {0: "F.Cu", 1: "In2.Cu", 2: "B.Cu", 3: "In3.Cu"}; s = lambda n: (n or "").split("/")[-1]
H = os.path.dirname(os.path.abspath(__file__)); NP = os.path.join(H, "../../r10/moves/net_pocket.py"); OUTL = os.path.join(H, "../../r10/moves/outline_board.json")
EP = os.path.expanduser("~/.local/micromamba/envs/em/bin/python")
os.makedirs(OUT, exist_ok=True); log = open(os.path.join(OUT, "corridor.txt"), "w")
def say(*a):
    t = " ".join(str(x) for x in a); print(t, flush=True); log.write(t + "\n"); log.flush()
F = json.load(open(FIX))
rows = []
for e, v in F.get("new", {}).items():
    rows += [(e, r) for r in v["rows"]]
for e, v in F.get("fix", {}).items():
    rows += [(e, r) for r in v.get("add", [])]
M = json.load(open(MB))
mt = collections.defaultdict(list); mv = collections.defaultdict(list); mp = collections.defaultdict(list)
for t in M["tracks"]:
    mt[(s(t[0]), t[1])].append(((t[2] - O, t[3] - O), (t[4] - O, t[5] - O)))
for v in M["vias"]:
    mv[s(v[0])].append((v[1] - O, v[2] - O))
for p in M["pads"]:
    mp[s(p["net"])].append(p)
def seg_on(a, b, segs, tol=0.02):
    for (c, d) in segs:
        g = LineString([c, d]) if c != d else Point(c)
        if g.distance(Point(a)) <= tol and g.distance(Point(b)) <= tol: return True
    return False
def planned_track(net, L, a, b): return seg_on(a, b, mt[(net, L)])
def planned_via(net, x, y): return any(math.hypot(x - a, y - b) < 0.02 for a, b in mv[net])
def on_planned(net, x, y, L=None):   # a point on MODEL's copper of the net (any track on L, a via, a pad on L)
    if any(math.hypot(x - a, y - b) <= 0.24 for a, b in mv[net]): return True
    for k, segs in mt.items():
        if k[0] != net or (L and k[1] != L): continue
        for c, d in segs:
            if (LineString([c, d]) if c != d else Point(c)).distance(Point(x, y)) <= 0.05: return True
    for p in mp[net]:
        if L and L not in p["layers"]: continue
        xs = [q[0] - O for q in p["poly"]]; ys = [q[1] - O for q in p["poly"]]
        if min(xs) - 0.02 <= x <= max(xs) + 0.02 and min(ys) - 0.02 <= y <= max(ys) + 0.02: return True
    return False
# (2026-12-16 23:5x, the coordinator's standing rule after fr5m's silk moves: two moved parts' pads sat on planned vias
# that the router-copper check cannot see) a fix that moves parts lists their pads at the new spots in F["moves"]
# ({entry: {"pads": [[REF, PAD, NET, [layer ids], x0, y0, x1, y1], ...]}}, placement frame, the pad's box; padrows.py and
# mkfix.py write it); each is checked against MODEL_PLAN's copper of other nets -- its line rows on the pad's layers, its
# vias on any -- for PADCLR (0.25) mm at least.  A fix without "moves" is checked exactly as before.
MVP = [(e, q) for e, v in F.get("moves", {}).items() for q in v.get("pads", [])]
if MVP:
    from shapely.geometry import box
    PADCLR = float(os.environ.get("PADCLR", "0.25"))
    PR = [r for v in json.load(open(MP))["nets"].values() for r in v.get("rows", [])]
    say("== %d moved pads of %s against the plan's copper (%s; %.2f mm at least)" % (len(MVP), os.path.basename(FIX), os.path.basename(MP), PADCLR))
    nbad = 0
    for e, (ref, num, net, Ls, x0, y0, x1, y1) in MVP:
        g = box(x0, y0, x1, y1); near = []
        for r in PR:
            n = s(r[1])
            if n == net: continue
            if r[0] == "line" and r[2] in Ls:
                a, b = r[3]
                d = g.distance(LineString([a, b]) if a != b else Point(a)) - r[4] / 2
            elif r[0] == "via":
                d = g.distance(Point(r[2])) - r[3][0] / 2
            else:
                continue
            if d < PADCLR:
                near.append((round(max(d, 0.0), 3), n, r[0], LN.get(r[2]) if r[0] == "line" else "via", r[3] if r[0] == "line" else r[2]))
        if near:
            nbad += 1
            say("  %s.%s %-16s (%.2f,%.2f) TOO CLOSE: %s" % (ref, num, net, (x0 + x1) / 2, (y0 + y1) / 2, "; ".join(
                "%s %s %s %.3f mm %s" % (q[1], q[2], q[3], q[0], q[4]) for q in sorted(near)[:4])))
    say("  " + ("every moved pad is %.2f mm or more from the plan's copper of other nets" % PADCLR if not nbad else
                "%d moved pad(s) closer than %.2f mm to the plan's copper of other nets: the part or that copper must move" % (nbad, PADCLR)))
    # (2026-12-17 00:0x, the coordinator) --plan-board EXTRACT.json: a planned board (pi/extract.py of a plan test's
    # rails.kicad_pcb, board + 25), so the check also sees what rc3_slow.json lacks -- lane copper, fan-outs, tie vias,
    # other parts' pads.  Each moved pad against all of that board's copper of other nets: tracks on the pad's layers,
    # vias, and the pads of parts the fix does not move (a moved part's own pads and copper of its nets are skipped).
    # A board planned before the move still holds the moved part's old ties: such a hit says that copper must move with it.
    if PB:
        from shapely.geometry import Polygon
        Q = json.load(open(PB)); moved = {q[0] for e, q in MVP}
        BCLR = float(os.environ.get("BOARD_CLR", "0.15"))     # the board's copper clearance (Default / RF / DIFF classes)
        say("== %d moved pads of %s against the planned board's copper (%s; %.2f mm at least)" % (len(MVP), os.path.basename(FIX), os.path.basename(PB), PADCLR))
        qt = [(s(t[0]), t[1], (t[2] - O, t[3] - O), (t[4] - O, t[5] - O), t[6]) for t in Q["tracks"]]
        qv = [(s(v[0]), (v[1] - O, v[2] - O), v[4]) for v in Q["vias"]]
        qp = [(q["ref"], q["num"], s(q["net"]), set(q["layers"]), Polygon([(a - O, b - O) for a, b in q["poly"]]) if len(q["poly"]) >= 3 else Point(q["x"] - O, q["y"] - O))
              for q in Q["pads"] if q["ref"] not in moved]
        nbad = 0
        for e, (ref, num, net, Ls, x0, y0, x1, y1) in MVP:
            g = box(x0, y0, x1, y1); near = []
            names = {LN[i] for i in Ls} | ({"In1.Cu", "In4.Cu"} if len(Ls) == 4 else set())
            for (n, L, a, b, w) in qt:
                if n != net and L in names:
                    d = g.distance(LineString([a, b]) if a != b else Point(a)) - w / 2
                    if d < PADCLR: near.append((round(max(d, 0.0), 3), n, "track", L, [[round(a[0], 3), round(a[1], 3)], [round(b[0], 3), round(b[1], 3)]]))
            for (n, c, dv) in qv:
                if n != net:
                    d = g.distance(Point(c)) - dv / 2
                    if d < PADCLR: near.append((round(max(d, 0.0), 3), n, "via", "", [round(c[0], 3), round(c[1], 3)]))
            for (r2, n2, n, L2, pg) in qp:
                if n != net and L2 & names:
                    d = g.distance(pg)
                    if d < PADCLR: near.append((round(d, 3), n, "pad", r2 + "." + n2, ""))
            if near:
                nbad += 1
                say("  %s.%s %-16s (%.2f,%.2f) TOO CLOSE (%s): %s" % (ref, num, net, (x0 + x1) / 2, (y0 + y1) / 2,
                    "under the board's %.2f mm clearance" % BCLR if min(near)[0] < BCLR else "DRC-legal, under %.2f" % PADCLR, "; ".join(
                    "%s %s %s %.3f mm %s" % (q[1], q[2], q[3], q[0], q[4]) for q in sorted(near)[:4])))
        say("  " + ("every moved pad is %.2f mm or more from the planned board's copper of other nets" % PADCLR if not nbad else
                    "%d moved pad(s) closer than %.2f mm to the planned board's copper of other nets: the part or that copper must move" % (nbad, PADCLR)))
# (2026-12-17 02:0x, the coordinator's standing rule after R455's 1.2 mm east site fell in J301's slot: any proposed part
# site or via is checked against everything the board has, not copper alone) with --plan-board, every moved pad, every
# row of the fix (vias and tracks, any layer) and every moved part's courtyard against the planned board's outline
# (Edge.Cuts, its slots and cutouts as holes: inside it, EDGE_CLR from its edge, default the board's copper-to-edge
# clearance), its drilled holes without a net (mounting holes, NPTH, pegs: HOLE_CLR from the hole, default the board's
# hole clearance), the keep-outs (rule areas: a via in one that forbids vias, a pad or track in one that forbids them on its
# layers), and the courtyards of every part the fix does not move on the same face (no overlap).  A moved
# part's courtyard is its courtyard on the planned board carried by the rigid move of its pads to the fix's pads.
# Courtyards and clearances come from the planned board itself (crtyd_dump.py, KiCad py; cached in OUTDIR).
if PB:
    from shapely.geometry import Polygon, box as _box
    from shapely.ops import unary_union
    Q = json.load(open(PB))
    ROOT = os.path.abspath(os.path.join(H, "../../../../.."))
    pcbp = Q["pcb"] if os.path.isabs(Q["pcb"]) else os.path.join(ROOT, Q["pcb"])
    cache = os.path.join(OUT, "geom_%s.json" % os.path.basename(os.path.dirname(pcbp)))
    if not os.path.exists(cache) or os.path.getmtime(cache) < os.path.getmtime(pcbp):
        subprocess.run(["nice", "-n", "19", os.path.expanduser("~/.local/kicad10/AppDir/AppRun"), "python3.11", os.path.join(H, "crtyd_dump.py"), pcbp, cache],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    GM = json.load(open(cache))
    EC = float(os.environ.get("EDGE_CLR", GM["edge_clr"])); HC = float(os.environ.get("HOLE_CLR", GM["hole_clr"]))
    board = unary_union([Polygon([(a - O, b - O) for a, b in pg[0]], [[(a - O, b - O) for a, b in h] for h in pg[1:]]) for pg in Q["outline"]])
    holes = [("%s %s" % (q["ref"], q["num"] or "hole"), Point(q["x"] - O, q["y"] - O).buffer(max(q["drill"]) / 2))
             for q in Q["pads"] if not q["net"] and q.get("drill") and max(q["drill"]) > 0]
    KO = [dict(k, g=unary_union([Polygon(p) for p in k["polys"] if len(p) >= 3])) for k in GM.get("keepouts", [])]
    G_ = [("pad %s.%s (%s)" % (q[0], q[1], e), _box(*q[4:8]), q[2]) for e, q in MVP]
    KIND = {}                                          # label -> (kind, copper layers) for the keep-out test
    for e, q in MVP:
        KIND["pad %s.%s (%s)" % (q[0], q[1], e)] = ("pad", {LN[i] for i in q[3]} | ({"In1.Cu", "In4.Cu"} if len(q[3]) == 4 else set()))
    for e, r in rows:
        if r[0] == "line":
            G_.append(("%s %s row %s (%s)" % (s(r[1]), LN[r[2]], [[round(c, 3) for c in pt] for pt in r[3]], e), LineString(r[3]).buffer(r[4] / 2) if len(r[3]) > 1 else Point(r[3][0]).buffer(r[4] / 2), s(r[1])))
            KIND[G_[-1][0]] = ("track", {LN[r[2]]})
        else:
            G_.append(("%s via %s (%s)" % (s(r[1]), [round(c, 3) for c in r[2]], e), Point(r[2]).buffer(r[3][0] / 2), s(r[1])))
            KIND[G_[-1][0]] = ("via", set(LN.values()) | {"In1.Cu", "In4.Cu"})
    # (2026-12-17 02:5x, the coordinator after a24s_m1pt: R455.2's fan-out via landed on S_TRIG's rows) a moved part brings
    # its fan-out: the vias the planned board joins to its pads (via in the pad, or at the end of the pad's own net's tracks
    # within FAN_REACH mm of track from the pad).  Read from the planned board itself (pass the test's own rails board):
    # each such via joins the geometry check below and is checked against the planned board's copper of other nets
    # (tracks on any layer, vias, pads; the board's clearance BOARD_CLR, PADCLR noted) and against MODEL_PLAN's rows of
    # other nets (a row the router refused is not on the board).
    FAN_REACH = float(os.environ.get("FAN_REACH", "3.0")); FAN = []
    BCLR_ = float(os.environ.get("BOARD_CLR", "0.15")); PADCLR_ = float(os.environ.get("PADCLR", "0.25"))
    _qt = [(s(t[0]), t[1], (t[2] - O, t[3] - O), (t[4] - O, t[5] - O), t[6]) for t in Q["tracks"]]
    _qv = [(s(v[0]), (v[1] - O, v[2] - O), v[4], v[3]) for v in Q["vias"]]
    for ref in sorted({q[0] for e, q in MVP}):
        fixp = {q[1]: ((q[4] + q[6]) / 2, (q[5] + q[7]) / 2) for e, q in MVP if q[0] == ref}
        bp = [q for q in Q["pads"] if q["ref"] == ref]
        off = [q["num"] for q in bp if q["num"] in fixp and math.dist((q["x"] - O, q["y"] - O), fixp[q["num"]]) > 0.05]
        if not bp or off:
            FAN.append((ref, None, None, "the planned board has %s %s: fan-out NOT CHECKED (pass the test's own rails board)" % (
                ref, "nowhere" if not bp else "at another spot (pads %s)" % ",".join(off)))); continue
        for q in bp:
            net = s(q["net"]); pg = Polygon([(a - O, b - O) for a, b in q["poly"]]) if len(q["poly"]) >= 3 else Point(q["x"] - O, q["y"] - O).buffer(0.1)
            seen, front, reach = set(), [], {}
            for i, (n, L, a, b, w) in enumerate(_qt):
                if n == net and L in q["layers"] and (pg.distance(Point(a)) <= 0.01 or pg.distance(Point(b)) <= 0.01):
                    front.append((i, 0.0))
            pts = {(round(q["x"] - O, 3), round(q["y"] - O, 3)): 0.0}
            while front:
                i, d0 = front.pop()
                if i in seen: continue
                seen.add(i); n, L, a, b, w = _qt[i]; d1 = d0 + math.dist(a, b)
                for p in (a, b):
                    k = (round(p[0], 3), round(p[1], 3))
                    if pts.get(k, 1e9) > d1: pts[k] = min(d1, pts.get(k, 1e9))
                if d1 > FAN_REACH: continue
                for j, (n2, L2, a2, b2, w2) in enumerate(_qt):
                    if j not in seen and n2 == net and L2 == L and (math.dist(a2, a) < 0.01 or math.dist(a2, b) < 0.01 or math.dist(b2, a) < 0.01 or math.dist(b2, b) < 0.01):
                        front.append((j, d1))
            for (n, c, dv, dr) in _qv:
                if n != net: continue
                inpad = pg.distance(Point(c)) <= 0.01
                ends = [d for k, d in pts.items() if math.dist(k, c) < 0.02]
                if inpad or (ends and min(ends) <= FAN_REACH):
                    FAN.append((ref, q["num"], (n, c, dv), "%s" % ("in the pad" if inpad else "%.2f mm of track from the pad" % min(ends))))
    for ref, num, v, how in FAN:
        if v is None: continue
        n, c, dv = v
        lab = "fan-out via %s.%s %s %s (%s)" % (ref, num, n, [round(c[0], 3), round(c[1], 3)], how)
        G_.append((lab, Point(c).buffer(dv / 2), n)); KIND[lab] = ("via", set(LN.values()) | {"In1.Cu", "In4.Cu"})
    lab_kind = lambda lab: KIND[lab][0]; lab_layers = lambda lab: KIND[lab][1]
    say("== board geometry of %s on %s: %d pads and rows against the outline (slots and cutouts; %.2f mm), %d holes without a net (%.2f mm), %d keep-outs%s" % (
        os.path.basename(FIX), os.path.basename(pcbp), len(G_), EC, len(holes), HC, len(KO), ", and the moved parts' courtyards" if MVP else ""))
    nb = 0
    for lab, g, net in G_:
        why = []
        if not board.contains(g):
            why.append("OFF THE BOARD / IN A SLOT OR CUTOUT (%.4f mm2 outside)" % g.difference(board).area)
        elif g.distance(board.boundary) < EC:
            why.append("%.3f mm from the board's edge or a slot (copper-to-edge %.2f)" % (g.distance(board.boundary), EC))
        for hr, hg in holes:
            if g.distance(hg) < HC:
                why.append("%.3f mm from %s's hole (hole clearance %.2f)" % (g.distance(hg), hr, HC))
        for k in KO:
            if g.intersects(k["g"]) and g.intersection(k["g"]).area > 1e-6:
                lays = set(k["layers"])
                if lab_kind(lab) == "via" and k["novia"]:
                    why.append("in keep-out %s (no vias)" % k["name"])
                elif lab_kind(lab) == "pad" and (k["nopad"] or k["nofp"]) and lays & lab_layers(lab):
                    why.append("in keep-out %s (no pads/footprints on %s)" % (k["name"], ",".join(sorted(lays & lab_layers(lab)))))
                elif lab_kind(lab) == "track" and k["notrack"] and lays & lab_layers(lab):
                    why.append("in keep-out %s (no tracks on %s)" % (k["name"], ",".join(sorted(lays & lab_layers(lab)))))
        if why:
            nb += 1; say("  %s: %s" % (lab, "; ".join(why)))
    mref = sorted({q[0] for e, q in MVP})
    others = {r: unary_union([Polygon(p) for p in v["crtyd"] if len(p) >= 3]) for r, v in GM["fps"].items() if r not in mref and v["crtyd"]}
    for ref in mref:
        fp = GM["fps"].get(ref)
        if not fp or not fp["crtyd"]:
            nb += 1; say("  %s: no courtyard on %s, NOT CHECKED" % (ref, os.path.basename(pcbp))); continue
        new = {q[1]: ((q[4] + q[6]) / 2, (q[5] + q[7]) / 2) for e, q in MVP if q[0] == ref}
        com = [n for n in new if n in fp["pads"]]
        if not com:
            nb += 1; say("  %s: no pad of the fix's on the planned board, courtyard NOT CHECKED" % ref); continue
        pr = max(((a, b) for a in com for b in com if a != b), key=lambda ab: math.dist(fp["pads"][ab[0]], fp["pads"][ab[1]]), default=(com[0], com[0]))
        o0, o1, n0, n1 = fp["pads"][pr[0]], fp["pads"][pr[1]], new[pr[0]], new[pr[1]]
        th = (math.atan2(n1[1] - n0[1], n1[0] - n0[0]) - math.atan2(o1[1] - o0[1], o1[0] - o0[0])) if pr[0] != pr[1] else 0.0
        c_, s_ = math.cos(th), math.sin(th)
        mv_ = lambda p: (n0[0] + c_ * (p[0] - o0[0]) - s_ * (p[1] - o0[1]), n0[1] + s_ * (p[0] - o0[0]) + c_ * (p[1] - o0[1]))
        cg = unary_union([Polygon([mv_(p) for p in poly]) for poly in fp["crtyd"] if len(poly) >= 3])
        why = []
        if not board.contains(cg):
            why.append("courtyard OFF THE BOARD / OVER A SLOT OR CUTOUT (%.4f mm2 outside)" % cg.difference(board).area)
        for r2, og in sorted(others.items()):
            if GM["fps"][r2]["side"] == fp["side"] and cg.intersects(og) and cg.intersection(og).area > 1e-4:
                why.append("courtyard overlaps %s's (%.4f mm2)" % (r2, cg.intersection(og).area))
        b_ = cg.bounds
        say("  %s courtyard at (%.2f,%.2f)-(%.2f,%.2f), %s face (moved %.1f deg): %s" % (ref, b_[0], b_[1], b_[2], b_[3], fp["side"], math.degrees(th), "; ".join(why) if why else "clear"))
        nb += bool(why)
    say("  " + ("every pad, row and courtyard clears the outline, the slots, the holes, the keep-outs and the other courtyards" if not nb else
                "%d item(s) fail the board-geometry check: the part, the via or the row must move" % nb))
    if MVP:
        say("== the moved parts' fan-out vias on %s (FAN_REACH %.1f mm): %d via(s); against its copper of other nets (%.2f mm, the board's clearance; %.2f noted) and %s's rows of other nets" % (
            os.path.basename(pcbp), FAN_REACH, sum(1 for f in FAN if f[2]), BCLR_, PADCLR_, os.path.basename(MP)))
        _qp = [(q["ref"], q["num"], s(q["net"]), Polygon([(a - O, b - O) for a, b in q["poly"]]) if len(q["poly"]) >= 3 else Point(q["x"] - O, q["y"] - O))
               for q in Q["pads"]]
        _pr = [r for v in json.load(open(MP))["nets"].values() for r in v.get("rows", [])]
        nf = 0
        for ref, num, v, how in FAN:
            if v is None:
                nf += 1; say("  %s: %s" % (ref, how)); continue
            n, c, dv = v; g = Point(c).buffer(dv / 2); near = []
            for (n2, L, a, b, w) in _qt:
                if n2 != n:
                    d = g.distance(LineString([a, b]) if a != b else Point(a)) - w / 2
                    if d < PADCLR_: near.append((round(max(d, 0.0), 3), n2, "track " + L, [[round(a[0], 2), round(a[1], 2)], [round(b[0], 2), round(b[1], 2)]]))
            for (n2, c2, d2, _) in _qv:
                if n2 != n:
                    d = g.distance(Point(c2)) - d2 / 2
                    if d < PADCLR_: near.append((round(max(d, 0.0), 3), n2, "via", [round(c2[0], 2), round(c2[1], 2)]))
            for (r2, k2, n2, pg2) in _qp:
                if n2 != n and n2:
                    d = g.distance(pg2)
                    if d < PADCLR_: near.append((round(max(d, 0.0), 3), n2, "pad " + r2 + "." + k2, ""))
            for r in _pr:
                n2 = s(r[1])
                if n2 == n: continue
                if r[0] == "line":
                    a, b = r[3][0], r[3][-1]
                    d = g.distance(LineString(r[3]) if len(r[3]) > 1 else Point(r[3][0])) - r[4] / 2
                    if d < BCLR_: near.append((round(max(d, 0.0), 3), n2, "PLANNED row " + LN.get(r[2], str(r[2])), [[round(p[0], 2), round(p[1], 2)] for p in r[3]]))
                elif r[0] == "via":
                    d = g.distance(Point(r[2])) - r[3][0] / 2
                    if d < BCLR_: near.append((round(max(d, 0.0), 3), n2, "PLANNED via", [round(r[2][0], 2), round(r[2][1], 2)]))
            bad = [x for x in near if x[0] < BCLR_]
            nf += bool(bad)
            say("  %s.%s %-14s via (%.2f,%.2f) d %.2f, %s: %s" % (ref, num, n, c[0], c[1], dv, how, "clear" if not near else
                ("UNDER %.2f: " % BCLR_ if bad else "DRC-legal, under %.2f: " % PADCLR_) + "; ".join("%s %s %.3f mm %s" % (x[1], x[2], x[0], x[3]) for x in sorted(near)[:4])))
        say("  " + ("every fan-out via the moved parts bring clears the planned board's and the plan's copper of other nets" if not nf else
                    "%d fan-out via(s) or part(s) fail or were not checked: see above" % nf))
jobs = []
for fin in FIN.split(","):
    D = json.load(open(fin)); tag = os.path.basename(fin).replace(".json", "")
    say("== %s: %d rows of %s against the router's copper (CLR %.2f)" % (tag, len(rows), os.path.basename(FIX), CLR))
    T = [(s(t[0]), t[1], (t[2] - O, t[3] - O), (t[4] - O, t[5] - O), t[6]) for t in D["tracks"]]
    V = [(s(v[0]), (v[1] - O, v[2] - O), v[4]) for v in D["vias"]]
    hits = collections.defaultdict(list)
    for e, r in rows:
        net = s(r[1])
        if r[0] == "line":
            L = LN[r[2]]; g = LineString(r[3]); w = r[4]
            for (n, L2, a, b, w2) in T:
                if n == net or n == "GND" and False or L2 != L: continue
                if g.distance(LineString([a, b]) if a != b else Point(a)) < w / 2 + w2 / 2 + CLR and not planned_track(n, L2, a, b):
                    hits[n].append(("track", L2, a, b, e))
            for (n, c, d) in V:
                if n != net and g.distance(Point(c)) < w / 2 + d / 2 + CLR and not planned_via(n, *c):
                    hits[n].append(("via", None, c, c, e))
        else:
            g = Point(r[2]); d0 = r[3][0]
            for (n, L2, a, b, w2) in T:
                if n != net and g.distance(LineString([a, b]) if a != b else Point(a)) < d0 / 2 + w2 / 2 + CLR and not planned_track(n, L2, a, b):
                    hits[n].append(("track", L2, a, b, e))
            for (n, c, d) in V:
                if n != net and g.distance(Point(c)) < d0 / 2 + d / 2 + CLR and not planned_via(n, *c):
                    hits[n].append(("via", None, c, c, e))
    if not hits:
        say("  no router copper of another net is occupied"); continue
    # each hit net: its router chain through the hits, and the chain's ends on MODEL's planned copper
    for n, hs in sorted(hits.items()):
        rt = [(L2, a, b) for (nn, L2, a, b, w2) in T if nn == n and not planned_track(n, L2, a, b)]
        rv = [c for (nn, c, d) in V if nn == n and not planned_via(n, *c)]
        items = [("t", L2, a, b) for L2, a, b in rt] + [("v", None, c, c) for c in rv]
        def touch(i, j):
            A, B = items[i], items[j]
            if A[0] == "t" and B[0] == "t":
                return A[1] == B[1] and min(math.dist(p, q) for p in A[2:] for q in B[2:]) < 0.02
            if A[0] == "v" and B[0] == "v": return math.dist(A[2], B[2]) < 0.02
            t_, v_ = (A, B) if A[0] == "t" else (B, A)
            return min(math.dist(p, v_[2]) for p in t_[2:]) < 0.24
        seed = [i for i, it in enumerate(items) if any((h[0] == "track" and it[0] == "t" and it[1] == h[1] and {it[2], it[3]} == {h[2], h[3]}) or (h[0] == "via" and it[0] == "v" and math.dist(it[2], h[2]) < 0.02) for h in hs)]
        seen = set(seed); todo = list(seed)
        while todo:
            i = todo.pop()
            for j in range(len(items)):
                if j not in seen and touch(i, j): seen.add(j); todo.append(j)
        ends = []
        for i in seen:
            it = items[i]
            for p in it[2:]:
                if on_planned(n, p[0], p[1], it[1]) and not any(math.dist(p, q) < 0.3 for q in ends): ends.append(p)
        xs = [p[0] for i in seen for p in items[i][2:]]; ys = [p[1] for i in seen for p in items[i][2:]]
        ln = sum(math.dist(items[i][2], items[i][3]) for i in seen)
        say("  %-22s %d hit(s) by %s; router chain %d items %.1f mm in (%.1f,%.1f)-(%.1f,%.1f); ends on planned copper %s" % (
            n, len(hs), sorted({h[4] for h in hs}), len(seen), ln, min(xs), min(ys), max(xs), max(ys), [(round(p[0], 2), round(p[1], 2)) for p in ends]))
        bm = float(os.environ.get("BOXM", "12"))
        bx = "%.1f,%.1f,%.1f,%.1f" % (min(xs) - bm, min(ys) - bm, max(xs) + bm, max(ys) + bm)
        nm = n.replace("(", "_").replace(")", "_").replace("/", "_")
        if len(ends) >= 2:
            for k, g in enumerate(ends[1:]):
                jobs.append((tag, n, ends[0], g, bx, "%s_%s_%d" % (tag, nm, k)))
        elif ends:
            say("    (one end on planned copper: the free-path check runs from it to every other piece of the net, GOALPT=REST)")
            jobs.append((tag, n, ends[0], "REST", bx, "%s_%s_r" % (tag, nm)))
        else:
            say("    (no end on planned copper: check by hand)")
if RUN and jobs:
    # CALIB=board.json,plan.json: the same check on the model without the fix, so a NO FREE PATH can be told from a check too tight
    models = [("fix", MB, MP)] + ([("nofix",) + tuple(os.environ["CALIB"].split(","))] if os.environ.get("CALIB") else [])
    say("== pass A free-path checks (%d) on %s" % (len(jobs), ", ".join(m[0] for m in models)))
    procs = []; MAXJ = int(os.environ.get("MAXJ", "4"))   # at most MAXJ searches at once (the caller checked cores_ok for MAXJ)
    for tag, n, a, g, bx, pre in jobs:
        for mt_, mb_, mp_ in models:
            while sum(1 for q in procs if q[-1].poll() is None) >= MAXJ:
                import time; time.sleep(5)
            env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", GRIDH="0.05", HW="0.15", CLR="0.16", FASTX="0.14",
                       GNSSCLR="1.0", GNSSVCLR="0.5", LAYS="F.Cu,In2.Cu,B.Cu,In3.Cu", MODES="A", SOFTHARD="1", FASTHARD="1", NET=n, BOX=bx,
                       STARTPT="%.3f,%.3f" % a, GOALPT=("%.3f,%.3f" % g) if g != "REST" else "REST", NOVIAPAD="1", POURX="0.07", POURVIA="0.50")
            env.pop("ADDROWS", None)
            o = open(os.path.join(OUT, "lg_%s_%s.txt" % (pre, mt_)), "w")
            procs.append((tag, n, a, g, pre + "_" + mt_, mt_, subprocess.Popen(["nice", "-n", "19", "timeout", "3000", EP, NP, mb_, mp_, os.environ["BANS"], os.path.join(OUT, pre + "_" + mt_), OUTL], env=env, stdout=o, stderr=subprocess.STDOUT)))
    for tag, n, a, g, pre, mt_, p in procs:
        p.wait()
        res = [l for l in open(os.path.join(OUT, pre + ".txt")) if l.startswith("pass A")]
        ok = res and "no link" not in res[0]
        # (2026-12-17 03:0x) GOALPT=REST with no other piece of the net left (net_pocket: "goal 0 cells"): the fix's (or the
        # model's) planned copper already joins the whole net, so no router link is wanted -- not a NO FREE PATH
        lgt = open(os.path.join(OUT, "lg_%s.txt" % pre)).read() if os.path.exists(os.path.join(OUT, "lg_%s.txt" % pre)) else ""
        none_left = g == "REST" and re.search(r"pieces: .*goal 0 cells", lgt) is not None
        say("  %s %-22s %-5s (%.2f,%.2f) -> %s: %s  [%s]" % (tag, n, mt_, a[0], a[1], g if g == "REST" else "(%.2f,%.2f)" % g,
            "NOTHING TO JOIN (goal 0 cells: the rest of the net is joined already; no router link wanted)" if none_left else
            "free path" if ok else "NO FREE PATH", res[0].strip()[:90] if res else "no pass A line"))
