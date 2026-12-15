#!/usr/bin/env python3
"""gnss_clear.py BOARD_PI_JSON [PLAN_JSON] [--clear MM] [--rows ROWS_JSON] [--detail] -- (pod agent 24, 2026-12-15; the coordinator's GNSS
clearance rule, revision 10) every other net's copper on the same layer within CLEAR mm (default 1.0, edge to edge) of a
GNSS RF net's tracks: each lane's input and splitter (gen/routes.GNSS_RF and GNSS_VICTIMS: G?_JACK, N1, O1, P, O3, D, S0,
A0, SM1, SM2, SP, SU, UB), the rule gen/routing.py's DRONECHIRP_HALO_GNSS keeps for routed nets.  Planned rows are not
routed, so this checks them: each offending track or via is named by its plan entry (PLAN_JSON's rows, matched on the
board), else "router".  --rows: rows not on the board yet (a plan's new entries, {"entries": {name: {"net", "rows"}}}),
checked against the board's GNSS tracks too.  Ground and the GNSS nets themselves are not checked; pads are not (the
placement's).  A row within CLEAR only within 1.5 mm of one of its own net's pads that lies within CLEAR + 0.5 of the GNSS
copper is listed "at a pin" (as the halo's starts and goals, exempt).  Exit 1 if any planned row (or --rows row) is too
near and not at a pin.  Em python (shapely).
(15:1x, the coordinator's refined rule, DECISIONS) (a) RUNS: a plan entry's tracks on one layer within CLEAR (1.0) edge of
one GNSS net's tracks for more than RUN (1.0) mm of centreline in all -> RUN, out; (b) POINTS: any via, track end or short
run within POINT (0.5) edge of a GNSS track or a GNSS via -> POINT, out (GNSS vias are victims here, on every layer);
(c) rail-class nets (names starting "+", and the heater-string nodes Net-(R510-Pad2), Net-(R521-Pad2); --rail NET adds one)
are listed RAIL: allowed only if the lane's EM box has 6 dB margin, not counted in the exit code.  --old: the first rule
(every item within CLEAR is out)."""
import json, sys, collections, math
from shapely.geometry import LineString, Point, box, Polygon
from shapely.strtree import STRtree
args = sys.argv[1:]
O = 25.0
short = lambda n: n.split("/")[-1]
CLEAR = float(args[args.index("--clear") + 1]) if "--clear" in args else 1.0
RUN, POINT, OLD = 1.0, 0.5, "--old" in args
RAILX = {"Net-(R510-Pad2)", "Net-(R521-Pad2)"} | {args[i + 1] for i, a in enumerate(args) if a == "--rail"}
is_rail = lambda n: n.startswith("+") or n in RAILX
bd = json.load(open(args[0]))
plan = json.load(open(args[1]))["nets"] if len(args) > 1 and not args[1].startswith("--") else {}
NAMES = {"G%d_%s" % (l, n) for l in (0, 1) for n in ("JACK", "N1", "O1", "P", "O3", "D", "S0", "A0", "SM1", "SM2", "SP", "SU", "UB")}
LN = {0: "F.Cu", 1: "In2.Cu", 2: "B.Cu", 3: "In3.Cu"}
src = {}
for e, v in plan.items():
    for r in v["rows"]:
        if r[0] == "line":
            src[(r[1], LN[r[2]], tuple(sorted([tuple(round(c, 2) for c in r[3][0]), tuple(round(c, 2) for c in r[3][1])])))] = e
        else:
            src[(r[1], "via", tuple(round(c, 2) for c in r[2]))] = e
gn = collections.defaultdict(list)      # layer -> [(net, geom)]
for t in bd["tracks"]:
    if short(t[0]) in NAMES:
        a, b = (t[2] - O, t[3] - O), (t[4] - O, t[5] - O)
        gn[t[1]].append((short(t[0]), (LineString([a, b]) if a != b else Point(a)).buffer(t[6] / 2, 16)))
trees = {L: STRtree([g for _, g in gn[L]]) for L in gn}
gv = []                                 # GNSS vias: victims of (b) on every layer
for v in bd["vias"]:
    if short(v[0]) in NAMES: gv.append((short(v[0]), Point(v[1] - O, v[2] - O).buffer(v[4] / 2, 16)))
vtree = STRtree([g for _, g in gv]) if gv else None
def near_gv(g):
    best = None
    if vtree is None: return None
    for j in vtree.query(g.buffer(POINT)):
        n, h = gv[j]; d = g.distance(h)
        if d < POINT - 1e-6 and (best is None or d < best[0]): best = (d, n, h)
    return best
pads = collections.defaultdict(list)
for p in bd["pads"]:
    if p["net"] and p.get("poly"):
        pads[short(p["net"])].append((set(l for l in p["layers"]) , Polygon([(x - O, y - O) for x, y in p["poly"]])))
def near_gn(L, g):
    if L not in trees: return None
    best = None
    for j in trees[L].query(g.buffer(CLEAR)):
        n, h = gn[L][j]
        d = g.distance(h)
        if d < CLEAR - 1e-6 and (best is None or d < best[0]): best = (d, n, h)
    return best
def at_pin(net, L, g, h):
    for Ls, pg in pads.get(net, []):
        if (L in Ls or "*.Cu" in Ls) and pg.distance(h) < CLEAR + 0.5 and g.intersection(h.buffer(CLEAR)).distance(pg) < 1.5:
            return True
    return False
hits = []
def check(net, L, g, label, origin, cl=None, w=0.0):
    if net == "GND" or net in NAMES: return
    Ls = [L] if L != "*" else list(gn)
    for L_ in Ls:
        b = near_gn(L_, g)
        if b:
            d, n, h = b
            run = cl.intersection(h.buffer(CLEAR + w / 2)).length if cl is not None and cl.geom_type == "LineString" else 0.0
            hits.append((origin, net, L_, label, d, n, run, at_pin(net, L_, g, h)))
    b = near_gv(g)
    if b:
        d, n, h = b
        hits.append((origin, net, "via", label + " [to a GNSS via]", d, n + " via", 0.0, at_pin(net, L if L != "*" else "F.Cu", g, h)))
for t in bd["tracks"]:
    n = short(t[0]); a, b = (t[2] - O, t[3] - O), (t[4] - O, t[5] - O)
    k = (n, t[1], tuple(sorted([tuple(round(c, 2) for c in a), tuple(round(c, 2) for c in b)])))
    c = LineString([a, b]) if a != b else Point(a)
    check(n, t[1], c.buffer(t[6] / 2, 16), "%s (%.2f,%.2f)-(%.2f,%.2f) w%.2f" % (t[1], a[0], a[1], b[0], b[1], t[6]), src.get(k, "router"), c, t[6])
for v in bd["vias"]:
    n = short(v[0]); x, y = v[1] - O, v[2] - O
    check(n, "*", Point(x, y).buffer(v[4] / 2, 16), "via (%.2f,%.2f)" % (x, y), src.get((n, "via", (round(x, 2), round(y, 2))), "router"))
if "--rows" in args:
    for e, v in json.load(open(args[args.index("--rows") + 1]))["entries"].items():
        for r in v["rows"]:
            if r[0] == "via":
                check(r[1], "*", Point(*r[2]).buffer(0.225, 16), "via (%.2f,%.2f)" % tuple(r[2]), "new: " + e)
            else:
                (a, b), w = r[3], r[4]
                c = LineString([a, b]) if a != b else Point(a)
                check(r[1], LN[r[2]], c.buffer(w / 2, 16),
                      "%s (%.2f,%.2f)-(%.2f,%.2f) w%.2f" % (LN[r[2]], a[0], a[1], b[0], b[1], w), "new: " + e, c, w)
agg = collections.OrderedDict()
for origin, net, L, label, d, n, run, pin in sorted(hits, key=lambda h: (h[0] == "router", h[1], h[4])):
    k = (origin, net, pin)
    a = agg.setdefault(k, {"n": 0, "dmin": 9, "run": 0.0, "near": set(), "worst": ""})
    a["n"] += 1; a["run"] += run; a["near"].add(n)
    if d < a["dmin"]: a["dmin"] = d; a["worst"] = label
if "--detail" in args:
    for origin, net, L, label, d, n, run, pin in sorted(hits, key=lambda h: (h[0], h[1], h[4])):
        if origin != "router":
            print("  DETAIL %-20s %-30s %s %.3f mm from %s, %.1f mm within%s" % (net[:20], origin[:30], label, d, n, run, " (at a pin)" if pin else ""))
if not OLD:
    # (a) runs per (entry, net, layer, GNSS net); (b) points; (c) rails
    runs = collections.defaultdict(float); pts = collections.defaultdict(list)
    for origin, net, L, label, d, n, run, pin in hits:
        if pin: continue
        if L != "via": runs[(origin, net, L, n)] += run
        if d < POINT - 1e-6: pts[(origin, net)].append((d, label, n))
    bad = 0
    print("gnss_clear (refined rule): runs > %.1f mm within %.1f mm on a GNSS track's layer; points within %.1f mm of a GNSS track or via (%s)" % (RUN, CLEAR, POINT, args[0]))
    out = collections.OrderedDict()
    for (origin, net, L, n), r in sorted(runs.items(), key=lambda kv: (kv[0][0] == "router", kv[0][1])):
        if r > RUN: out.setdefault((origin, net), []).append("RUN %.1f mm within %.1f mm of %s on %s" % (r, CLEAR, n, L))
    for (origin, net), lst in sorted(pts.items(), key=lambda kv: (kv[0][0] == "router", kv[0][1])):
        d, label, n = min(lst)
        out.setdefault((origin, net), []).append("POINT %.3f mm from %s (%s)" % (d, n, label))
    for (origin, net), why in sorted(out.items(), key=lambda kv: (kv[0][0] == "router", is_rail(kv[0][1]), kv[0][1])):
        planned = origin != "router"
        flag = "RAIL(EM)" if is_rail(net) else ("OUT" if planned else "router")
        if planned and not is_rail(net): bad += 1
        print("  %-8s %-18s %-34s %s" % (flag, net[:18], origin[:34], "; ".join(why)))
    print("gnss_clear: %d planned signal entries out (rails listed, judged by the EM box); %d router items" % (bad, sum(1 for (o, _) in out if o == "router")))
    sys.exit(1 if bad else 0)
bad = 0
print("gnss_clear: copper within %.2f mm (edge to edge, same layer) of the GNSS RF nets' tracks (%s)" % (CLEAR, args[0]))
for (origin, net, pin), a in agg.items():
    planned = origin != "router"
    flag = "at a pin" if pin else ("TOO NEAR" if planned else "router")
    if planned and not pin: bad += 1
    print("  %-8s %-18s %-34s %3d items, min %.3f mm, %.1f mm within, beside %s; worst %s" % (
        flag, net[:18], origin[:34], a["n"], a["dmin"], a["run"], ",".join(sorted(a["near"])), a["worst"]))
print("gnss_clear: %d planned entries too near (not at a pin); %d router nets" % (bad, sum(1 for (o, _, _) in agg if o == "router")))
sys.exit(1 if bad else 0)
