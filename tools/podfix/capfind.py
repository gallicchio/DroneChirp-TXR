"""capfind.py JSON TARGETS OUT (pod power helper; tracked 2026-11-27 for RC2's recipe): for each target pad,
spots for its 100 nF and 100 pF (0402, B.Cu, or F.Cu), the supply pad within
1 mm of the target pad (edge to edge), joined to the target's net through a via the pin shares (an existing one, or a
new one on an F.Cu stub), the ground pad to a ground via (existing or new).  Prints board-frame (PCB - 25) geometry for
gen/decap_plan.py, offsets from the target pad's centre.  Hard: every other net's copper (pads, tracks, vias), the
courtyards and placement's keep-outs.  (pw4's version counted non-GND signal and heater tracks as soft: it laid C380
on HEAT1_I's run and C736 on heater link R532's, and their re-routes failed.)  JSON is sim/pi/extract.py's board
(PCB frame); TARGETS is [[ref, num, [part refs], side, {fp: "R", onet, net, maxd, rad}], ...].  Run with the em env's
python (shapely)."""
import json, sys, math, os, itertools
from shapely.geometry import LineString, Point, Polygon, box
from shapely.strtree import STRtree
from shapely.affinity import rotate, translate

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "gen"))
import placement as PLM
FPS = PLM.load_footprints()
O = 25.0
d = json.load(open(sys.argv[1]))
targets = json.loads(sys.argv[2])            # [[ref, num, [cap refs...], side], ...]
EXTRA_HARD = []                              # (layer, geom) of copper laid by earlier targets in this run
CL = 0.16
FAST = ("INJ", "LOOP", "REFCLK", "P2C_CLK", "TX0_", "TX1_", "RX0_", "RX1_", "CLK_Q", "U103-Q", "U201-CLK", "U301-CLK", "_MQ",
        "G0_Q", "G1_Q", "CLK_S", "FFQ", "G0_CK", "G1_CK", "C208-Pad2", "C210-Pad2", "C308-Pad2", "C310-Pad2",
        "T201-Secondary", "T301-Secondary", "U102-OSCin", "U102-RFout", "U103-CLK", "U104-IN", "U104-OUT", "U201-D",
        "U301-D", "REF_OUT", "SQ_")
short = lambda n: n.split("/")[-1]
hard_net = lambda n: True      # (pw5: every other net hard: pw4 laid C380 on HEAT1_I and C736 on R532's link)
LAYERS = ["F.Cu", "In2.Cu", "In3.Cu", "B.Cu"]
obs = {L: [] for L in LAYERS}                # (geom, net, hard, what)
for p in d["pads"]:
    g = Polygon(p["poly"]) if len(p["poly"]) >= 3 else Point(p["x"], p["y"]).buffer(0.2)
    for L in p["layers"]:
        if L in obs:
            obs[L].append((g, short(p["net"]), True, "pad %s.%s" % (p["ref"], p["num"])))
    if p["drill"] and max(p["drill"]) > 0:
        for L in obs:
            if L not in p["layers"]:
                obs[L].append((Point(p["x"], p["y"]).buffer(max(p["drill"]) / 2 + 0.1), short(p["net"]), True, "hole"))
for t in d["tracks"]:
    if t[1] in obs:
        n = short(t[0])
        obs[t[1]].append((LineString([(t[2], t[3]), (t[4], t[5])]).buffer(t[6] / 2), n, hard_net(n), "trk " + n))
vias = []
for v in d["vias"]:
    n = short(v[0])
    vias.append((v[1], v[2], n))
    for L in obs:
        obs[L].append((Point(v[1], v[2]).buffer(v[4] / 2), n, hard_net(n), "via " + n))
court = {"F": [], "B": []}
for f in d["fps"]:
    fp = FPS.get(f["fpid"])
    if not fp:
        continue
    x0, y0, x1, y1 = fp["court"]
    g = box(x0, y0, x1, y1)
    if f["side"] == "B":
        g = Polygon([(-x, y) for x, y in g.exterior.coords])
    g = rotate(g, -f["rot"], origin=(0, 0))       # KiCad's angle is counter-clockwise on screen, y down
    court[f["side"]].append((translate(g, f["x"], f["y"]), f["ref"]))
# keep-outs (board frame + O): the cans' insides (no via, no F.Cu), the banks' rows (no via, no F.Cu)
import outline as OL
keep = [box(x0 + O, y0 + O, x1 + O, y1 + O) for (x0, y0, x1, y1) in OL.FRAMES.values()] + \
       [box(x0 + O, y0 + O, x1 + O, y1 + O) for (x0, y0, x1, y1) in PLM.BANK_KEEP]
trees = {L: STRtree([g for g, *_ in obs[L]]) for L in obs}
ctrees = {s: STRtree([g for g, _ in court[s]]) for s in court}
pads_by = {(p["ref"], p["num"]): p for p in d["pads"]}
C0402 = FPS["C_0402_1005Metric"]


def hits(L, g, net, extra=()):
    """(hard, soft) of other nets' copper within CL of g on layer L."""
    gb = g.buffer(CL - 1e-3)
    hard, soft = [], []
    for i in trees[L].query(gb):
        og, n, h, what = obs[L][i]
        if n == net or not og.intersects(gb):
            continue
        (hard if h else soft).append(what)
    for (LL, eg, en) in list(EXTRA_HARD) + list(extra):
        if LL == L and en != net and eg.intersects(gb):
            hard.append("new " + en)
    return hard, soft


PKEEP = [box(a + O, b + O, c + O, e + O) for (a, b, c, e) in PLM.KEEPOUTS]
CAN_KEEP = PKEEP


def court_ok(side, g, extra=()):
    gb = g.buffer(0.04)
    for i in ctrees[side].query(gb):
        if court[side][i][0].intersects(gb):
            return False
    if any(k.intersects(g) for k in PKEEP):
        return False
    return not any(e.intersects(gb) for e in extra)


def via_ok(x, y, net, extra_vias=(), extra=()):
    if any(k.contains(Point(x, y)) for k in keep):
        return None
    for (vx, vy, n) in vias + list(extra_vias):
        dd = math.hypot(vx - x, vy - y)
        if dd < 1e-6 and n == net:
            continue
        if dd < 0.6:
            return None
    soft = []
    for L in LAYERS:
        h, s = hits(L, Point(x, y).buffer(0.225), net, extra)
        if h:
            return None
        soft += s
    return soft


def track_ok(L, a, b, w, net, extra=()):
    h, s = hits(L, LineString([a, b]).buffer(w / 2) if math.hypot(b[0] - a[0], b[1] - a[1]) > 1e-6 else Point(a).buffer(w / 2), net, extra)
    return None if h else s


def cap_geom(c, ang, FP=None):
    """pad polygons (supply, gnd) and courtyard of an 0402 at c, pad 1 (supply) toward angle ang."""
    FP = FP or C0402
    out = []
    for num in ("1", "2"):
        px, py, w, h = FP["pads"][num]
        g = box(px - w / 2, py - h / 2, px + w / 2, py + h / 2)
        g = translate(rotate(g, ang + 180, origin=(0, 0)), c[0], c[1])
        out.append(g)
    x0, y0, x1, y1 = FP["court"]
    cg = translate(rotate(box(x0, y0, x1, y1), ang + 180, origin=(0, 0)), c[0], c[1])
    return out[0], out[1], cg


def find(tref, tnum, side, net, taken, extra_vias, maxd=1.0, FP=None, onet="GND", rad=1.6):
    tp = pads_by[(tref, tnum)]
    tg = Polygon(tp["poly"])
    tx, ty = tp["x"], tp["y"]
    L = "B.Cu" if side == "B" else "F.Cu"
    tr = [(t[0], t[1], t[2]) for t in taken if t[0] in LAYERS]
    cx_ = [t[1] for t in taken if t[0] == "court" + side]
    # new via spots (0.1 grid, 2.6 mm round the pin), for the net and for ground
    spots = {net: [], onet: []}
    for i in range(-26, 27):
        for j in range(-26, 27):
            x, y = round(tx + 0.1 * i, 3), round(ty + 0.1 * j, 3)
            if tg.buffer(0.3).contains(Point(x, y)):
                continue
            for nn in (net, onet):
                if nn == net and math.hypot(x - tx, y - ty) > 1.1:
                    continue
                s = via_ok(x, y, nn, extra_vias, tr)
                if s is not None:
                    spots[nn].append((x, y, len(s)))
    pv = [(vx, vy, 0, "existing") for (vx, vy, n) in vias + list(extra_vias) if n == net and math.hypot(vx - tx, vy - ty) < 1.5]
    if side == "B":
        for (x, y, s) in spots[net]:
            st = track_ok("F.Cu", (tx, ty), (x, y), 0.25, net, tr)
            if st is not None:
                pv.append((x, y, s + len(st), "new"))
    gv_all = [(gx, gy, 0, "existing") for (gx, gy, n) in vias + list(extra_vias) if n == onet
              and not any(k.contains(Point(gx, gy)) for k in CAN_KEEP)] + \
             [(x, y, s, "new") for (x, y, s) in spots[onet]]
    near_vias = [(vx, vy, n) for (vx, vy, n) in vias + list(extra_vias) if math.hypot(vx - tx, vy - ty) < 3.5]
    best = []
    NR = int(round(rad / 0.05))
    for i in range(-NR, NR + 1):
        for j in range(-NR, NR + 1):
            c = (tx + 0.05 * i, ty + 0.05 * j)
            for ang in (0, 90, 180, 270):
                sp, gp, cg = cap_geom(c, ang, FP)
                dist = sp.distance(tg)
                if dist > maxd or not court_ok(side, cg, cx_):
                    continue
                if any(k.intersects(cg) for k in keep) and side == "F":
                    continue
                soft, bad = 0, False
                for g_, nn in ((sp, net), (gp, onet)):
                    h, s = hits(L, g_, nn, tr)
                    if h:
                        bad = True
                        break
                    soft += len(s)
                if bad:
                    continue
                if any(Point(vx, vy).buffer(0.225).distance(sp) < 0.1 or Point(vx, vy).buffer(0.225).distance(gp) < 0.1
                       for (vx, vy, _n) in near_vias):
                    continue
                spc, gpc = sp.centroid, gp.centroid
                padz = sp.union(gp).buffer(0.325)
                if side == "B":
                    link = None
                    for (vx, vy, vs, vk) in pv:
                        ln = math.hypot(vx - spc.x, vy - spc.y)
                        if ln > 1.6 or padz.contains(Point(vx, vy)):
                            continue
                        s = track_ok(L, (vx, vy), (spc.x, spc.y), 0.3, net, tr)
                        if s is None:
                            continue
                        sc = 5 * (vs + len(s)) + ln + (0 if vk == "existing" else 1.0)
                        if link is None or sc < link[0]:
                            link = (sc, vx, vy, vk)
                    if link is None:
                        continue
                else:
                    s = track_ok(L, (tx, ty), (spc.x, spc.y), 0.3, net, tr)
                    if s is None:
                        continue
                    link = (5 * len(s) + math.hypot(tx - spc.x, ty - spc.y), tx, ty, "pad")
                glink = None
                for (gx, gy, gs, gk) in gv_all:
                    dd = math.hypot(gx - gpc.x, gy - gpc.y)
                    if dd > (1.0 if gk == "existing" else 0.9) or (gk == "new" and dd < 0.5):
                        continue
                    if gk == "new" and math.hypot(gx - link[1], gy - link[2]) < 0.6:
                        continue
                    if padz.contains(Point(gx, gy)):
                        continue
                    s = track_ok(L, (gpc.x, gpc.y), (gx, gy), 0.25, onet, tr)
                    if s is None:
                        continue
                    sc = 5 * (gs + len(s)) + dd + (0 if gk == "existing" else 1.0)
                    if glink is None or sc < glink[0]:
                        glink = (sc, gx, gy, gk)
                if glink is None:
                    continue
                score = 5 * soft + link[0] + glink[0] + 2 * dist
                best.append((score, c, ang, (link[1], link[2], link[3]), (glink[1], glink[2], glink[3]), soft, dist))
    best.sort(key=lambda r: r[0])
    return best


out = {}
R0402 = FPS["R_0402_1005Metric"]
for tg_ in targets:
    tref, tnum, caps, side = tg_[:4]
    opt = tg_[4] if len(tg_) > 4 else {}
    FP = R0402 if opt.get("fp") == "R" else C0402
    onet = opt.get("onet", "GND")
    tp = pads_by[(tref, tnum)]
    net = opt.get("net", short(tp["net"]))
    taken, extra_vias = [], []
    res = []
    for cref in caps:
        b = []
        for maxd in opt.get("maxd", (1.0, 1.6, 2.2)):
            b = find(tref, tnum, side, net, taken, extra_vias, maxd, FP, onet, opt.get("rad", 1.6))
            if b:
                break
        if not b:
            print("%s.%s %s: NO SPOT" % (tref, tnum, cref), flush=True)
            continue
        score, c, ang, pv, gv, soft, dist = b[0]
        sp, gp, cg = cap_geom(c, ang, FP)
        L = "B.Cu" if side == "B" else "F.Cu"
        taken += [("court" + side, cg, ""), (L, sp, net), (L, gp, onet)]
        if side == "B":
            taken.append((L, LineString([(pv[0], pv[1]), (sp.centroid.x, sp.centroid.y)]).buffer(0.15), net))
        taken.append((L, LineString([(gp.centroid.x, gp.centroid.y), (gv[0], gv[1])]).buffer(0.125), onet))
        if pv[2] == "new":
            extra_vias.append((pv[0], pv[1], net))
            for LL in LAYERS:
                taken.append((LL, Point(pv[0], pv[1]).buffer(0.225), net))
            taken.append(("F.Cu", LineString([(tp["x"], tp["y"]), (pv[0], pv[1])]).buffer(0.125), net))
        if gv[2] == "new":
            extra_vias.append((gv[0], gv[1], onet))
            for LL in LAYERS:
                taken.append((LL, Point(gv[0], gv[1]).buffer(0.225), onet))
        EXTRA_HARD.extend([(t[0], t[1], t[2]) for t in taken if t[0] in LAYERS])
        for ev in extra_vias:
            if ev not in vias:
                vias.append(ev)
        r = dict(cap=cref, target="%s.%s" % (tref, tnum), side=side, net=net, onet=onet,
                 sup=[round(sp.centroid.x - O, 3), round(sp.centroid.y - O, 3)],
                 gnd=[round(gp.centroid.x - O, 3), round(gp.centroid.y - O, 3)],
                 pin_via=[round(pv[0] - O, 3), round(pv[1] - O, 3), pv[2]], gnd_via=[round(gv[0] - O, 3), round(gv[1] - O, 3), gv[2]],
                 soft=soft, edge_mm=round(dist, 3), pin=[round(tp["x"] - O, 3), round(tp["y"] - O, 3)])
        res.append(r)
        print(json.dumps(r), flush=True)
    out["%s.%s" % (tref, tnum)] = res
json.dump(out, open(sys.argv[3], "w"), indent=1)
