"""close4.py GEOM.json OUT.json NET[=WIDTH][@x0,y0,x1,y1][~SOFT,SOFT][%x,y,r][!x0,y0,x1,y1[:L+L]|...][#opt=v,...] ... -- (Pod fix agent 5, 2026-11-27) a surgical post-pass for the nets a
finished pod board leaves in pieces: on close4_dump.py's copper of the routed board, a grid search (0.05 mm steps, 45
degree turns, 0.15 mm track, 0.45/0.25 mm through vias) joins each net's smallest piece to the rest, through free space
only.  Nothing else on the board moves.  The em env's python (numpy, scipy, shapely).

Rules, from the specs (docs/PARITY.md P27-P30, SIMULATION_PLAN.md 5) and the coordinator's freeze:
- clearance 0.15 mm to other copper (+0.025 margin), 0.40 mm to fast nets' copper (lanes, pairs, legs, taps, GNSS
  chain, rows, RF/DIFF classes), 0.30 mm to the board edge; never inside a rule area (antipads, fiducials);
- never inside a GNSS can's box + 2 mm (P29/P30) or bank B's box (x 48.4-79, y 68.5-108.3), nor within P29's 3 mm of
  a GNSS input line (outer layers and vias; an inner leg on its own layer) or 5 mm of a GNSS jack; the GNSS lane windows (x 18-38 / 42-62, y 26-60) cost 8x, so the search
  leaves them unless nothing else is free;
- layers: F, In2, In3, B (In1 is the solid ground; In4 is B's reference and nearly solid, so not used unless
  CLOSE4_IN4=1); In3 never within 3 widths (+ the fill's clearance) of an In2 line (the --in2 rule), and costs 1.6x
  (its fill is In2's return and, past y 27, the heated zone's spreader);
- vias cost 1.5 mm of track; non-GND pours are walls (their fill would be split), GND fills are not (the refill
  clears round the new copper).
OUT.json: {"NET": {"tracks": [[layer, x0, y0, x1, y1, w]], "vias": [[x, y]], "len": mm, "vias_n": n}} for close4_apply.py.
Env: CLOSE4_BOX="x0,y0,x1,y1" (search box; default the pieces' box + 12 mm), CLOSE4_W (A* weight, default 1.15).
Options added by Pod fix agent 6: #margin=MM (this spec's raster allowance, default CLOSE4_MARGIN or 0.02);
#relaysoft=NET/NET (the nets a ripped soft net's re-lay may rip in turn, re-laid hard) and #relaybox=x0/y0/x1/y1."""
import sys, os, json, math, heapq, re, time
import numpy as np
from scipy import ndimage
from matplotlib.path import Path
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree

RES = float(os.environ.get("CLOSE4_RES", "0.025"))    # raster (mm)
ST = int(os.environ.get("CLOSE4_STEP", "1"))          # the search's step, in raster cells
W = 0.15
VIA_D, VIA_DRILL = 0.45, 0.25
CLR, CLR_FAST, CLR_EDGE = 0.15, 0.40, 0.30
MARGIN = float(os.environ.get("CLOSE4_MARGIN", "0.02"))   # the raster's error (DRC is the exact check)
FAST_RE = re.compile(r"(^|/)(TX\d|RX\d|LOOP\d|REFCLK|P2C_CLK|INJ\d|CLK_|SQ_|REF_OUT|FFQ|G[01]_|ROW_|TAP|LO_|"
                     r"OUT_[AB]|BAL|Net-\(U10[2-4]-|Net-\(U[2-3]0\d-Q|Net-\(L2[0-9][0-9]-Pad2|Net-\(C[2-3]\d\d-Pad)")
CAN_BOX = {"S03-15100300": (15.0, 10.0)}
CAN_MARGIN = 2.0
BANK_B = (48.4, 68.5, 79.0, 108.3)
GNSS_IN = re.compile(r"(^|/)G[01]_(JACK|N1|S0|A0)$")     # tools/launch_check.GNSS_KEEPOUT's input_re
GNSS_JACKS = ("J701", "J801")
KEEP_IN, KEEP_JACK = 3.0, 5.0
WINDOWS = [(18.0, 26.0, 38.0, 60.0), (42.0, 26.0, 62.0, 60.0)]
LCOST = {"F.Cu": 1.1, "In2.Cu": 1.0, "In3.Cu": 1.6, "In4.Cu": 2.5, "B.Cu": 1.0}
VIA_COST = 1.5


def short(n):
    return n.split("/")[-1]


def item_geoms(D, net):
    """the net's copper as (kind, layer or None for every layer, shapely geometry, record)"""
    out = []
    for t in D["tracks"]:
        if t["net"] == net:
            out.append(("t", t["layer"], LineString([t["a"], t["b"]]).buffer(t["w"] / 2), t))
    for v in D["vias"]:
        if v["net"] == net:
            out.append(("v", None, Point(v["x"], v["y"]).buffer(v["d"] / 2), v))
    for p in D["pads"]:
        if p["net"] == net:
            for pl in p["polys"]:
                if len(pl["outer"]) >= 3:
                    out.append(("p", p["layer"], Polygon(pl["outer"]).buffer(0.001), p))
    return out


def pieces(items):
    n = len(items); par = list(range(n))

    def f(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    tree = STRtree([g for _, _, g, _ in items])
    for i, (k, L, g, _) in enumerate(items):
        for j in tree.query(g):
            j = int(j)
            if j <= i:
                continue
            L2 = items[j][1]
            if (L is None or L2 is None or L == L2) and g.intersects(items[j][2]):
                par[f(i)] = f(j)
    comp = {}
    for i in range(n):
        comp.setdefault(f(i), []).append(i)
    return sorted(comp.values(), key=len)


class Grid:
    def __init__(s, box, layers):
        s.x0, s.y0, s.x1, s.y1 = box
        s.nx = int(round((s.x1 - s.x0) / RES)) + 1
        s.ny = int(round((s.y1 - s.y0) / RES)) + 1
        s.layers = layers
        s.X = s.x0 + RES * np.arange(s.nx); s.Y = s.y0 + RES * np.arange(s.ny)

    def win(s, x0, y0, x1, y1):
        i0 = max(0, int(math.floor((x0 - s.x0) / RES))); i1 = min(s.nx, int(math.ceil((x1 - s.x0) / RES)) + 1)
        j0 = max(0, int(math.floor((y0 - s.y0) / RES))); j1 = min(s.ny, int(math.ceil((y1 - s.y0) / RES)) + 1)
        return i0, i1, j0, j1

    def capsule(s, A, a, b, r):
        i0, i1, j0, j1 = s.win(min(a[0], b[0]) - r, min(a[1], b[1]) - r, max(a[0], b[0]) + r, max(a[1], b[1]) + r)
        if i0 >= i1 or j0 >= j1:
            return
        xx, yy = np.meshgrid(s.X[i0:i1], s.Y[j0:j1])
        dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
        t = np.zeros_like(xx) if L2 == 0 else np.clip(((xx - a[0]) * dx + (yy - a[1]) * dy) / L2, 0, 1)
        d2 = (xx - a[0] - t * dx) ** 2 + (yy - a[1] - t * dy) ** 2
        A[j0:j1, i0:i1] |= d2 <= r * r

    def poly(s, A, outer, holes=(), grow=0.0):
        xs = [p[0] for p in outer]; ys = [p[1] for p in outer]
        i0, i1, j0, j1 = s.win(min(xs) - grow, min(ys) - grow, max(xs) + grow, max(ys) + grow)
        if i0 >= i1 or j0 >= j1:
            return
        xx, yy = np.meshgrid(s.X[i0:i1], s.Y[j0:j1]); pts = np.column_stack([xx.ravel(), yy.ravel()])
        m = Path(outer).contains_points(pts, radius=0)
        for h in holes:
            if len(h) >= 3:
                m &= ~Path(h).contains_points(pts)
        A[j0:j1, i0:i1] |= m.reshape(xx.shape)

    def box(s, A, x0, y0, x1, y1):
        i0, i1, j0, j1 = s.win(x0, y0, x1, y1)
        if i0 < i1 and j0 < j1:
            A[j0:j1, i0:i1] = True


def cans(D):
    out = []
    for fp in D["fps"]:
        for key, (cw, ch) in CAN_BOX.items():
            if key in fp["fp"]:
                w, h = (ch, cw) if round(fp["rot"]) % 180 == 90 else (cw, ch)
                out.append((fp["ref"], fp["x"] - w / 2, fp["y"] - h / 2, fp["x"] + w / 2, fp["y"] + h / 2))
    return out


def is_fast(D, net):
    return bool(FAST_RE.search(net)) or D["netclass"].get(net, "") in ("RF", "DIFF")


def route(D, net, box=None, log=print, W=W, ring=False, soft=(), wp=None, st=None, walls=(), heat=0.0, layers=None, heatin=None,
          heatsoft=0.0, heatpadsoft=False):
    ST = st or globals()["ST"]
    items = item_geoms(D, net)
    comps = pieces(items)
    if len(comps) < 2:
        log("%s: already whole" % short(net)); return None
    src = comps[0]; dst = [i for c in comps[1:] for i in c]
    log("%s: %d pieces; joining %s to the rest" % (short(net), len(comps), ", ".join(
        "%s %s.%s" % (items[i][0], items[i][3].get("ref", ""), items[i][3].get("num", "")) if items[i][0] == "p" else
        "%s(%.2f,%.2f)" % (items[i][0], items[i][2].centroid.x, items[i][2].centroid.y) for i in src[:4])))
    if box is None:
        bx = [items[i][2].bounds for i in range(len(items))]
        box = (min(b[0] for b in bx) - 12, min(b[1] for b in bx) - 12, max(b[2] for b in bx) + 12, max(b[3] for b in bx) + 12)
        ed = [p for e in D["edge"] for p in e["outer"]]
        if ed:
            box = (max(box[0], min(p[0] for p in ed)), max(box[1], min(p[1] for p in ed)),
                   min(box[2], max(p[0] for p in ed)), min(box[3], max(p[1] for p in ed)))
    box = (math.floor(box[0] * 10) / 10, math.floor(box[1] * 10) / 10, box[2], box[3])   # nodes on a 2-cell grid from a 0.1 mm origin
    PADB = 1.5      # the raster reaches past the search box, so copper just outside it is seen
    G = Grid((box[0] - PADB, box[1] - PADB, box[2] + PADB, box[3] + PADB), D["layers"]); NL = len(D["layers"]); LI = {n: k for k, n in enumerate(D["layers"])}
    pi0, pj0 = int(round(PADB / RES)), int(round(PADB / RES)); pi1, pj1 = G.nx - 1 - pi0, G.ny - 1 - pj0
    occ = np.zeros((NL, G.ny, G.nx), bool); fast = np.zeros((NL, G.ny, G.nx), bool); pour = np.zeros((NL, G.ny, G.nx), bool)
    sft = np.zeros((NL, G.ny, G.nx), bool)       # the soft nets' tracks and vias: crossed at a cost, then ripped and re-laid
    hal = np.zeros((NL, G.ny, G.nx), bool)       # heater tracks' halo when crossings are allowed (heatsoft): costly, not a wall
    hard_t = np.zeros((NL, G.ny, G.nx), bool); hard_v = np.zeros((G.ny, G.nx), bool)
    edge = np.zeros((G.ny, G.nx), bool)
    inb = lambda bb: not (bb[2] < G.x0 - 1 or bb[0] > G.x1 + 1 or bb[3] < G.y0 - 1 or bb[1] > G.y1 + 1)
    for t in D["tracks"]:
        if t["net"] == net:
            continue
        bb = (min(t["a"][0], t["b"][0]), min(t["a"][1], t["b"][1]), max(t["a"][0], t["b"][0]), max(t["a"][1], t["b"][1]))
        if not inb(bb):
            continue
        L = LI[t["layer"]]
        G.capsule(sft[L] if t["net"] in soft else fast[L] if is_fast(D, t["net"]) else occ[L], t["a"], t["b"], t["w"] / 2)
        if t["layer"] == "In2.Cu" and t["net"] != "GND" and "In3.Cu" in LI:   # the --in2 rule: In3 fill 3 widths each side
            G.capsule(hard_t[LI["In3.Cu"]], t["a"], t["b"], 3.5 * t["w"] + CLR + W / 2)
    for v in D["vias"]:
        if v["net"] == net or not inb((v["x"] - 1, v["y"] - 1, v["x"] + 1, v["y"] + 1)):
            continue
        tgt = sft if v["net"] in soft else fast if is_fast(D, v["net"]) else occ
        for L in range(NL):
            G.capsule(tgt[L], (v["x"], v["y"]), (v["x"], v["y"]), v["d"] / 2)
    for p in D["pads"]:
        if p["net"] == net and p["net"]:
            continue
        for pl in p["polys"]:
            xs = [q[0] for q in pl["outer"]]; ys = [q[1] for q in pl["outer"]]
            if len(xs) < 3 or not inb((min(xs), min(ys), max(xs), max(ys))):
                continue
            G.poly((fast if is_fast(D, p["net"]) else occ)[LI[p["layer"]]], pl["outer"])
        if p.get("drill"):
            for L in range(NL):
                G.capsule(occ[L], (p["x"], p["y"]), (p["x"], p["y"]), p["drill"] / 2 + 0.1)
    for z in D["zones"]:
        if z["net"] in ("GND", net):
            continue
        for pl in z["polys"]:
            G.poly(pour[LI[z["layer"]]], pl["outer"], pl["holes"])     # a wall for tracks; a via only punches a hole
    for (wx0, wy0, wx1, wy1), wl in walls:     # the spec's own walls: all layers and vias, or tracks on the listed layers
        for L in ([LI[x] for x in wl] if wl else range(NL)):
            G.box(hard_t[L], wx0, wy0, wx1, wy1)
        if not wl:
            G.box(hard_v, wx0, wy0, wx1, wy1)
    if heat:                                    # the heater strings and the +5V feed (gen/routes.net_kind's "heat")
        ex = lambda *pts: any(all(bx0 <= x <= bx1 and by0 <= y <= by1 for x, y in pts) for bx0, by0, bx1, by1 in HEATX)
        hfp = {f["ref"] for f in D["fps"] if f["fp"].startswith(HEAT_FP)}
        hr = lambda L: heat if (heatin is None or D["layers"][L] in ("F.Cu", "B.Cu")) else heatin   # inner tracks may keep less
        for t in D["tracks"]:
            if t["net"] in HEATN and not (t["net"] == "+5V" and ex(t["a"], t["b"])):
                for L in range(NL):     # on the heater's own layer the copper is a wall anyway (other-net copper)
                    G.capsule(hal[L] if heatsoft else hard_t[L], t["a"], t["b"], t["w"] / 2 + hr(L))
                G.capsule(hard_v, t["a"], t["b"], t["w"] / 2 + heat)
        for v in D["vias"]:
            if v["net"] in HEATN and not (v["net"] == "+5V" and ex((v["x"], v["y"]))):
                for L in range(NL):
                    G.capsule(hard_t[L], (v["x"], v["y"]), (v["x"], v["y"]), v["d"] / 2 + hr(L))
                G.capsule(hard_v, (v["x"], v["y"]), (v["x"], v["y"]), v["d"] / 2 + heat)
        for pd in D["pads"]:
            if (pd["net"] in HEATN and not (pd["net"] == "+5V" and ex((pd["x"], pd["y"])))) or pd["ref"] in hfp:
                for pl in pd["polys"]:
                    if len(pl["outer"]) >= 3:
                        for L in range(NL):     # the pad itself stays a wall on its own layer (other-net copper)
                            G.poly(hal[L] if (heatsoft and heatpadsoft) else hard_t[L], list(Polygon(pl["outer"]).buffer(hr(L), 8).exterior.coords))
                        G.poly(hard_v, list(Polygon(pl["outer"]).buffer(heat, 8).exterior.coords))
    for r in D["rules"]:
        for pl in r["polys"]:
            for ln in r["layers"]:
                G.poly(hard_t[LI[ln]], pl["outer"], grow=0)
            if r["no_vias"] or r["name"].startswith("ANTIPAD"):
                G.poly(hard_v, pl["outer"])
    for e in D["edge"]:
        G.poly(edge, e["outer"], e["holes"])
    for ref, a, b, c, d in cans(D):
        for L in range(NL):
            G.box(hard_t[L], a - CAN_MARGIN, b - CAN_MARGIN, c + CAN_MARGIN, d + CAN_MARGIN)
        G.box(hard_v, a - CAN_MARGIN, b - CAN_MARGIN, c + CAN_MARGIN, d + CAN_MARGIN)
    for L in range(NL):
        G.box(hard_t[L], *BANK_B)
    G.box(hard_v, *BANK_B)
    # P29's distances, kept for these slow lines too: 3 mm from GNSS input copper (jack to LNA) on the outer layers and
    # for every via; an inner input leg walls its own layer; the input's vias wall every layer; 5 mm from a jack
    OUTER = [LI[n] for n in ("F.Cu", "B.Cu") if n in LI]
    for t in D["tracks"]:
        if GNSS_IN.search(t["net"]):
            for L in (OUTER if t["layer"] in ("F.Cu", "B.Cu") else [LI[t["layer"]]]):
                G.capsule(hard_t[L], t["a"], t["b"], t["w"] / 2 + KEEP_IN + W / 2)
            G.capsule(hard_v, t["a"], t["b"], t["w"] / 2 + KEEP_IN + VIA_D / 2)
    for v in D["vias"]:
        if GNSS_IN.search(v["net"]):
            for L in range(NL):
                G.capsule(hard_t[L], (v["x"], v["y"]), (v["x"], v["y"]), v["d"] / 2 + KEEP_IN + W / 2)
            G.capsule(hard_v, (v["x"], v["y"]), (v["x"], v["y"]), v["d"] / 2 + KEEP_IN + VIA_D / 2)
    for p in D["pads"]:
        if GNSS_IN.search(p["net"] or "") and p["layer"] in ("F.Cu", "B.Cu"):
            for L in OUTER:
                G.capsule(hard_t[L], (p["x"], p["y"]), (p["x"], p["y"]), 0.5 + KEEP_IN + W / 2)
            G.capsule(hard_v, (p["x"], p["y"]), (p["x"], p["y"]), 0.5 + KEEP_IN + VIA_D / 2)
    for fp in D["fps"]:
        if fp["ref"] in GNSS_JACKS:
            for L in range(NL):
                G.capsule(hard_t[L], (fp["x"], fp["y"]), (fp["x"], fp["y"]), KEEP_JACK)
            G.capsule(hard_v, (fp["x"], fp["y"]), (fp["x"], fp["y"]), KEEP_JACK)
    # sources and goals: the pieces' own copper, on their layers
    srcm = np.zeros((NL, G.ny, G.nx), bool); dstm = np.zeros((NL, G.ny, G.nx), bool)
    for grp, M in ((src, srcm), (dst, dstm)):
        for i in grp:
            k, ln, g, rec = items[i]
            if k == "t":
                G.capsule(M[LI[ln]], rec["a"], rec["b"], max(0.01, rec["w"] / 2 - 0.03))
            elif k == "v":
                for L in range(NL):
                    G.capsule(M[L], (rec["x"], rec["y"]), (rec["x"], rec["y"]), rec["d"] / 2 - 0.08)
            else:
                outl = list(g.buffer(-0.04).exterior.coords) if not g.buffer(-0.04).is_empty else []
                if len(outl) >= 3:
                    G.poly(M[LI[ln]], outl)
    # distances (mm) to the nearest copper of each kind, layer by layer, kept only as the free maps
    use = [n for n in D["layers"] if n in LCOST and (n != "In4.Cu" or os.environ.get("CLOSE4_IN4") == "1") and (not layers or n in layers)]
    de = ndimage.distance_transform_edt(~edge).astype(np.float32) * RES
    trk = np.zeros((NL, G.ny, G.nx), bool); trs = np.zeros((NL, G.ny, G.nx), bool)
    via = ~hard_v & (de > CLR_EDGE + VIA_D / 2); vis = np.zeros((G.ny, G.nx), bool)
    probes = [tuple(map(float, pr.split(","))) for pr in filter(None, os.environ.get("CLOSE4_PROBE", "").split(";"))]
    pinfo = {pr: [] for pr in probes}
    for L in range(NL):
        dn = ndimage.distance_transform_edt(~occ[L]).astype(np.float32) * RES
        df = ndimage.distance_transform_edt(~fast[L]).astype(np.float32) * RES
        via &= (dn > CLR + VIA_D / 2 + MARGIN) & (df > CLR_FAST + VIA_D / 2 + MARGIN)
        if soft:
            ds = ndimage.distance_transform_edt(~sft[L]).astype(np.float32) * RES
            vis |= ds <= CLR + VIA_D / 2 + MARGIN
        if D["layers"][L] in use:
            dp = ndimage.distance_transform_edt(~pour[L]).astype(np.float32) * RES
            trk[L] = ((dn > CLR + W / 2 + MARGIN) & (dp > CLR + W / 2 + MARGIN) & (df > CLR_FAST + W / 2 + MARGIN)
                      & (de > CLR_EDGE + W / 2) & ~hard_t[L])
            del dp
            if soft:
                trs[L] = trk[L] & (ds <= CLR + W / 2 + MARGIN)
        for (px, py) in probes:
            i, j = int(round((px - G.x0) / RES)), int(round((py - G.y0) / RES))
            pinfo[(px, py)].append("%s dn %.3f df %.2f hard %d trk %d src %d dst %d" % (
                D["layers"][L][:3], dn[j, i], df[j, i], hard_t[L][j, i], trk[L][j, i], srcm[L][j, i], dstm[L][j, i]))
        del dn, df
    for (px, py), v in pinfo.items():
        i, j = int(round((px - G.x0) / RES)), int(round((py - G.y0) / RES))
        log("  probe (%.2f,%.2f): via %s; %s" % (px, py, via[j, i], "  ".join(v)))
    del occ, fast, pour
    # A* on the even cells (0.1 mm)
    nx, ny = G.nx, G.ny
    T = [(trk[L].astype(np.uint8) + trs[L].astype(np.uint8)).tobytes() for L in range(NL)]   # 0 wall, 1 free, 2 soft
    HB = [hal[L].tobytes() for L in range(NL)]
    V = (via.astype(np.uint8) + (via & vis).astype(np.uint8)).tobytes()
    SOFTC = float(os.environ.get("CLOSE4_SOFT_COST", "6"))
    if ring:        # an escape: the box's rim (3 cells deep) is a goal too
        for L in range(NL):
            rim = np.zeros((G.ny, G.nx), bool); rim[pj0:pj1 + 1, pi0:pi1 + 1] = True
            rim[pj0 + 3:pj1 - 2, pi0 + 3:pi1 - 2] = False
            dstm[L] |= rim & trk[L]
    if wp:          # a waypoint leg: any via-legal cell within r of (x, y) is a goal; a via is laid there
        wx, wy, wr = wp
        disc = np.zeros((G.ny, G.nx), bool); G.capsule(disc, (wx, wy), (wx, wy), wr)
        for L in range(NL):
            dstm[L] = disc & via & trk[L]
        dst = []
    goals = [(L, j, i) for L in range(NL) for j, i in zip(*np.nonzero(dstm[L])) if i % ST == 0 and j % ST == 0 and trk[L][j, i]]
    Q = [dstm[L].tobytes() for L in range(NL)]
    if not goals:
        log("  no goal cell is free"); return {"fail": True, "box": box}
    gj = np.array([g[1] for g in goals]); gi = np.array([g[2] for g in goals])
    starts = [(L, j, i) for L in range(NL) for j, i in zip(*np.nonzero(srcm[L])) if i % ST == 0 and j % ST == 0 and trk[L][j, i]]
    if not starts:
        log("  no start cell is free"); return {"fail": True, "box": box}
    # heuristic: octile distance to the nearest goal, coarsely (min over a subsample)
    sub = max(1, len(goals) // 400); GI, GJ = gi[::sub], gj[::sub]

    def h(j, i):
        dx = np.abs(GI - i); dy = np.abs(GJ - j)
        return float(np.min(np.maximum(dx, dy) + (math.sqrt(2) - 1) * np.minimum(dx, dy))) * RES
    wA = float(os.environ.get("CLOSE4_W", "1.15"))
    lc = [LCOST.get(n, 9.9) for n in D["layers"]]

    def region_cost(i, j):
        x, y = G.x0 + i * RES, G.y0 + j * RES
        return WINC if any(a <= x <= c and b <= y <= d for a, b, c, d in WINDOWS) else 1.0
    gsc = {}; par = {}; openh = []
    MAXEXP = int(float(os.environ.get("CLOSE4_MAXEXP", "6e6")))
    WINC = float(os.environ.get("CLOSE4_WINDOW_COST", "8"))
    for L, j, i in starts:
        k = (L, j, i); gsc[k] = 0.0; par[k] = None
        heapq.heappush(openh, (wA * h(j, i), 0.0, k))
    D8 = [(ST * a, ST * b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))]
    t0 = time.time(); n_exp = 0; end = None; hcache = {}
    while openh:
        f, g, k = heapq.heappop(openh)
        if g > gsc.get(k, 1e18) + 1e-9:
            continue
        L, j, i = k; n_exp += 1
        if Q[L][j * nx + i]:
            end = k; break
        if n_exp > MAXEXP:
            break
        rc = region_cost(i, j)
        for di, dj in D8:
            i2, j2 = i + di, j + dj
            if not (pi0 <= i2 <= pi1 and pj0 <= j2 <= pj1):
                continue
            t2 = T[L][j2 * nx + i2]; tm = T[L][(j + dj // 2) * nx + i + di // 2]
            if not (t2 and tm):
                continue
            step = (ST * RES if di == 0 or dj == 0 else 1.41421 * ST * RES) * lc[L] * rc * (SOFTC if (t2 == 2 or tm == 2) else 1.0)
            if heatsoft and HB[L][j2 * nx + i2]:
                step *= heatsoft
            k2 = (L, j2, i2); g2 = g + step
            if g2 < gsc.get(k2, 1e18) - 1e-9:
                gsc[k2] = g2; par[k2] = k
                hh = hcache.get((j2, i2))
                if hh is None:
                    hh = hcache[(j2, i2)] = h(j2, i2)
                heapq.heappush(openh, (g2 + wA * hh, g2, k2))
        if V[j * nx + i]:
            for L2 in range(NL):
                if L2 == L or not T[L2][j * nx + i]:
                    continue
                k2 = (L2, j, i); g2 = g + VIA_COST * (SOFTC if V[j * nx + i] == 2 else 1.0)
                if g2 < gsc.get(k2, 1e18) - 1e-9:
                    gsc[k2] = g2; par[k2] = k
                    heapq.heappush(openh, (g2 + wA * hcache.get((j, i), h(j, i)), g2, k2))
    log("  search: %d expansions, %.1f s" % (n_exp, time.time() - t0))
    if end is None and os.environ.get("CLOSE4_REACH_PNG"):
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        lays = [L for L in range(NL) if D["layers"][L] in use]
        fig, axs = plt.subplots(1, len(lays), figsize=(5 * len(lays), 5 * G.ny / G.nx + 0.5))
        for ax, L in zip(axs, lays):
            img = np.where(trk[L], 1.0, 0.35)
            rr = np.zeros((G.ny, G.nx), bool)
            for (L2, j, i) in gsc:
                if L2 == L:
                    rr[j, i] = True
            img = np.stack([img, img, img], -1); img[rr] = (0.9, 0.3, 0.2); img[dstm[L]] = (0.2, 0.4, 0.9)
            ax.imshow(img[::2, ::2], extent=(G.x0, G.x1, G.y1, G.y0), interpolation="nearest"); ax.set_title(D["layers"][L])
        fig.savefig(os.environ["CLOSE4_REACH_PNG"], dpi=110, bbox_inches="tight"); plt.close(fig)
    if end is None:
        log("  NO PATH"); return {"fail": True, "box": box,
                                  "reach": [[D["layers"][L], round(G.x0 + i * RES, 3), round(G.y0 + j * RES, 3)] for L, j, i in gsc]}
    path = []
    k = end
    while k is not None:
        path.append(k); k = par[k]
    path.reverse()
    pts = [(D["layers"][L], G.x0 + i * RES, G.y0 + j * RES) for L, j, i in path]
    # compress to segments and vias
    tracks, vias = [], []
    run = [pts[0]]
    for p in pts[1:]:
        if p[0] != run[-1][0]:
            vias.append((round(p[1], 3), round(p[2], 3)))
            tracks += _segs(run, W); run = [p]; continue
        run.append(p)
    tracks += _segs(run, W)
    # the ends: from the source pad's centre (or track) to the path's first point, and the last point onto the goal
    first, last = pts[0], pts[-1]
    i0 = _owner(items, src, first, D)
    i1 = _owner(items, dst, last, D) if not (ring or wp) else None
    if wp:
        vias.append((round(last[1], 4), round(last[2], 4)))
    for (pt, own) in ((first, i0), (last, i1)):
        if own is None:
            continue
        k_, ln_, g_, rec = items[own]
        if k_ == "p":
            tgt = (rec["x"], rec["y"])
        elif k_ == "v":
            tgt = (rec["x"], rec["y"])
        else:
            tgt = _proj(rec["a"], rec["b"], (pt[1], pt[2]))
        if math.hypot(tgt[0] - pt[1], tgt[1] - pt[2]) > 1e-3:
            tracks.append([pt[0], round(tgt[0], 4), round(tgt[1], 4), round(pt[1], 4), round(pt[2], 4), W])
    length = sum(math.hypot(t[3] - t[1], t[4] - t[2]) for t in tracks)
    crossings = []
    if heat and heatsoft:       # every piece of the new line inside a heater track's halo: layer, net, angle, length
        hx = lambda *pts: any(all(bx0 <= x <= bx1 and by0 <= y <= by1 for x, y in pts) for bx0, by0, bx1, by1 in HEATX)
        hts = [h for h in D["tracks"] if h["net"] in HEATN and not (h["net"] == "+5V" and hx(h["a"], h["b"]))]
        if heatpadsoft:         # a heater pad as a zero-length "track" through its centre (angle reported as 90: a blob)
            hfp2 = {f["ref"] for f in D["fps"] if f["fp"].startswith(HEAT_FP)}
            for pd in D["pads"]:
                if pd["ref"] in hfp2 or (pd["net"] in HEATN and not (pd["net"] == "+5V" and hx((pd["x"], pd["y"])))):
                    for pl in pd["polys"]:
                        if len(pl["outer"]) >= 3:
                            hts.append({"net": "%s.%s" % (pd["ref"], pd["num"]), "layer": pd["layer"], "a": (pd["x"], pd["y"]),
                                        "b": (pd["x"], pd["y"]), "w": 2 * max(math.dist((pd["x"], pd["y"]), q) for q in pl["outer"])})
        for t in tracks:
            seg = LineString([(t[1], t[2]), (t[3], t[4])])
            if seg.length < 1e-6:
                continue
            for h in hts:
                rad = h["w"] / 2 + (heat if (heatin is None or t[0] in ("F.Cu", "B.Cu")) else heatin) + t[5] / 2
                zone = LineString([h["a"], h["b"]]).buffer(rad)
                inside = seg.intersection(zone)
                if inside.is_empty or inside.length < 1e-3:
                    continue
                a1 = math.atan2(t[4] - t[2], t[3] - t[1]); a2 = math.atan2(h["b"][1] - h["a"][1], h["b"][0] - h["a"][0])
                ang = abs(math.degrees(a1 - a2)) % 180; ang = min(ang, 180 - ang)
                if math.hypot(h["b"][0] - h["a"][0], h["b"][1] - h["a"][1]) < 1e-6:
                    ang = 90.0
                crossings.append({"layer": t[0], "heater": short(h["net"]), "heater_layer": h["layer"], "angle": round(ang, 1),
                                  "len_in_halo": round(inside.length, 3), "at": [round(seg.interpolate(0.5, normalized=True).x, 2), round(seg.interpolate(0.5, normalized=True).y, 2)]})
        bad = [c for c in crossings if c["angle"] < 60.0]
        log("  heater crossings: %d pieces in halos, %.1f mm in all; %d under 60 deg%s" % (
            len(crossings), sum(c["len_in_halo"] for c in crossings), len(bad),
            (": " + "; ".join("%s %s %.0f deg %.2f mm at %s" % (c["layer"][:3], c["heater"], c["angle"], c["len_in_halo"], c["at"]) for c in bad[:6])) if bad else ""))
    rip = []
    if soft:        # the soft copper the new line meets: ripped, for the caller to re-lay
        byL = {}
        for t in tracks:
            byL.setdefault(t[0], []).append(LineString([(t[1], t[2]), (t[3], t[4])]).buffer(t[5] / 2))
        vg = [Point(x, y).buffer(VIA_D / 2) for x, y in vias]
        for t in D["tracks"]:
            if t["net"] in soft:
                g = LineString([t["a"], t["b"]]).buffer(t["w"] / 2)
                if any(g.distance(h) < CLR + 0.005 for h in byL.get(t["layer"], []) + vg):
                    rip.append({"k": "t", "net": t["net"], "layer": t["layer"], "a": list(t["a"]), "b": list(t["b"]), "w": t["w"]})
        for v in D["vias"]:
            if v["net"] in soft:
                g = Point(v["x"], v["y"]).buffer(v["d"] / 2)
                if any(g.distance(h) < CLR + 0.005 for hs in byL.values() for h in hs) or any(g.distance(h) < CLR + 0.005 for h in vg):
                    rip.append({"k": "v", "net": v["net"], "x": v["x"], "y": v["y"], "d": v["d"], "drill": v.get("drill", VIA_DRILL)})
        if rip:
            log("  rips %d items of %s" % (len(rip), ", ".join(sorted({short(r["net"]) for r in rip}))))
    lay = sorted({t[0] for t in tracks})
    log("  path: %.1f mm, %d vias, layers %s, %d segments" % (length, len(vias), ",".join(lay), len(tracks)))
    return {"tracks": tracks, "vias": [list(v) for v in vias], "len": length, "vias_n": len(vias), "box": box, "rip": rip,
            "crossings": crossings}


def _segs(run, W):
    out = []
    if len(run) < 2:
        return out
    a = run[0]; prev = run[0]; d0 = None
    for p in run[1:]:
        d = (round((p[1] - prev[1]) / RES), round((p[2] - prev[2]) / RES))
        if d0 is not None and d != d0:
            out.append([a[0], round(a[1], 4), round(a[2], 4), round(prev[1], 4), round(prev[2], 4), W]); a = prev
        d0 = d; prev = p
    out.append([a[0], round(a[1], 4), round(a[2], 4), round(prev[1], 4), round(prev[2], 4), W])
    return out


def _owner(items, grp, pt, D):
    best = None
    for i in grp:
        k, ln, g, rec = items[i]
        if ln is not None and ln != pt[0]:
            continue
        d = g.distance(Point(pt[1], pt[2]))
        if d <= 1e-6 and (best is None or k == "p"):
            best = i
    return best


def _proj(a, b, p):
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return (a[0] + t * dx, a[1] + t * dy)


def _same_t(a, t):
    return a["net"] == t["net"] and a["layer"] == t["layer"] and (
        (math.dist(a["a"], t["a"]) < 2e-3 and math.dist(a["b"], t["b"]) < 2e-3) or
        (math.dist(a["a"], t["b"]) < 2e-3 and math.dist(a["b"], t["a"]) < 2e-3))


def apply(D, net, r, rip=()):
    """D with r's copper added for net and the rip list's items taken out (a new dict; the lists copied)"""
    E = dict(D); E["tracks"] = [t for t in D["tracks"] if not any(x["k"] == "t" and _same_t(x, t) for x in rip)]
    E["vias"] = [v for v in D["vias"] if not any(x["k"] == "v" and x["net"] == v["net"] and math.dist((x["x"], x["y"]), (v["x"], v["y"])) < 2e-3 for x in rip)]
    E["tracks"] += [{"net": net, "layer": L, "a": (x0, y0), "b": (x1, y1), "w": w} for L, x0, y0, x1, y1, w in r["tracks"]]
    E["vias"] += [{"net": net, "x": x, "y": y, "d": VIA_D, "drill": VIA_DRILL} for x, y in r["vias"]]
    return E


def close(D, full, wd, box, soft, log=print, depth=0, wp=None, **kw):
    """join every piece of `full`; ripped soft nets are re-laid in turn (no soft of their own).  A ripped net that cannot
    be re-laid is held hard and the piece routed again (up to 3 times).  Returns (D', adds, rips) or None (nothing
    changed then)."""
    adds, rips = [], []
    soft = set(soft)
    box2 = kw.pop("box2", None)
    for it in range(6):
        for attempt in range(4):
            if wp and it == 0:
                r = route(D, full, box, log=log, W=wd, soft=soft, wp=wp, **kw)
            elif wp:
                r = route(D, full, box2, log=log, W=wd, soft=soft, st=int(os.environ.get("CLOSE4_STEP2", "2")), **kw)
            else:
                r = route(D, full, box, log=log, W=wd, soft=soft, **kw)
            if r is None:
                return D, adds, rips            # whole
            if r.get("fail"):
                return None
            D1 = apply(D, full, r, r["rip"]); a1 = [(full, r)]; r1 = list(r["rip"]); failed = None
            for rn in sorted({x["net"] for x in r["rip"]}):
                w2 = max([x["w"] for x in r["rip"] if x["net"] == rn and x["k"] == "t"] or [W])
                # a ripped net is re-laid with no soft nets of its own, unless the spec gave #relaysoft= (Pod fix agent 6:
                # then the first re-lay may rip those slow nets in turn; theirs are re-laid hard)
                rs = (RELAY["soft"] - {rn, full}) if depth == 0 else set()
                res = close(D1, rn, w2, RELAY["box"] if depth == 0 else None, rs, log, depth + 1)
                if res is None:
                    failed = rn
                    break
                D1, a2, rr2 = res; a1 += a2; r1 += rr2
            if failed is None:
                D = D1; adds += a1; rips += r1
                break
            log("  %s could not be re-laid: held hard, %s routed again" % (short(failed), short(full)))
            soft.discard(failed)
        else:
            return None
    return None


HEATN = set()
RELAY = {"soft": set(), "box": None}     # #relaysoft=NET/NET (and #relaybox=x0/y0/x1/y1) for the first re-lay
HEATX = []          # boxes whose +5V copper carries no heater current (the LDO branch); #heatx=x0/y0/x1/y1;...
HEAT_FP = ("R_2512", "SOT-223")      # gen/routes.HEAT_FP: the heaters and their transistors


def heat_nets(D):
    """gen/routes.net_kind's "heat" nets: +5V and every net on a 2512 heater resistor or a SOT-223 heater transistor
    (not its pin 1)"""
    fp = {f["ref"]: f["fp"] for f in D["fps"]}
    out = {"+5V"}
    for p in D["pads"]:
        f = fp.get(p["ref"], "")
        if p["net"] and p["net"] != "GND" and (f.startswith(HEAT_FP[0]) or (f.startswith(HEAT_FP[1]) and p["num"] != "1")):
            out.add(p["net"])
    return out


def strip(D, net, keep, r=1.6):
    """the net's tracks and vias not wholly within r of a kept point (the planned stubs and vias stay); returns
    (D', rip list)"""
    near = lambda x, y: any(math.hypot(x - kx, y - ky) <= r for kx, ky in keep)
    rip = [{"k": "t", "net": t["net"], "layer": t["layer"], "a": list(t["a"]), "b": list(t["b"]), "w": t["w"]}
           for t in D["tracks"] if t["net"] == net and not (near(*t["a"]) and near(*t["b"]))]
    rip += [{"k": "v", "net": v["net"], "x": v["x"], "y": v["y"], "d": v["d"], "drill": v.get("drill", VIA_DRILL)}
            for v in D["vias"] if v["net"] == net and not near(v["x"], v["y"])]
    return apply(D, net, {"tracks": [], "vias": []}, rip), rip


if __name__ == "__main__":
    D = json.load(open(sys.argv[1])); out = {"add": [], "rip": [], "fail": []}
    HEATN.update(heat_nets(D))
    names = {short(t["net"]): t["net"] for t in D["tracks"]}
    names.update({short(p["net"]): p["net"] for p in D["pads"] if p["net"]})
    box = tuple(map(float, os.environ["CLOSE4_BOX"].split(","))) if os.environ.get("CLOSE4_BOX") else None
    soft0 = {names.get(x, x) for x in filter(None, os.environ.get("CLOSE4_SOFT", "").split(","))}
    for arg in sys.argv[3:]:
        # NET[=WIDTH][@x0,y0,x1,y1][~SOFT,SOFT]: a wider line (a bias feed), its own search box, its own soft nets
        arg, _, opts = arg.partition("#"); arg, _, wl = arg.partition("!")
        arg, _, wpt = arg.partition("%"); arg, _, sf = arg.partition("~"); arg, _, bx = arg.partition("@"); n, _, w = arg.partition("=")
        kw = {}
        if wl:          # !x0,y0,x1,y1[:L+L]|... walls (all layers and vias; with layers listed, tracks there only)
            kw["walls"] = [(tuple(map(float, q.split(":")[0].split(","))), q.split(":")[1].split("+") if ":" in q else None)
                           for q in wl.split("|")]
        O = dict(o.split("=", 1) for o in opts.split(",") if o) if opts else {}
        saved = {k: os.environ.get(k) for k in ("CLOSE4_W", "CLOSE4_MAXEXP", "CLOSE4_WINDOW_COST", "CLOSE4_SOFT_COST")}
        saved_g = (CLR_FAST, dict(LCOST), ST, MARGIN)
        if "margin" in O:       # the raster's allowance for this spec (Pod fix agent 6: a pin pocket's corners, e.g. 0.04)
            MARGIN = float(O["margin"])
        RELAY["soft"] = {names.get(x, x) for x in O["relaysoft"].split("/")} if "relaysoft" in O else set()
        RELAY["box"] = tuple(map(float, O["relaybox"].split("/"))) if "relaybox" in O else None
        if "step" in O:         # the search step in raster cells (1: 0.025 mm, for pin pockets; 2: 0.05 mm)
            ST = int(O["step"])
        for k, e in (("w", "CLOSE4_W"), ("maxexp", "CLOSE4_MAXEXP"), ("wcost", "CLOSE4_WINDOW_COST"), ("softc", "CLOSE4_SOFT_COST")):
            if k in O:
                os.environ[e] = O[k]
        if "clrfast" in O:
            CLR_FAST = float(O["clrfast"])
        if "lcost" in O:        # lcost=In3.Cu:1/In2.Cu:1.2/F.Cu:6/B.Cu:6
            LCOST.update({x.split(":")[0]: float(x.split(":")[1]) for x in O["lcost"].split("/")})
        if "layers" in O:
            kw["layers"] = O["layers"].split("+")
        if "heat" in O:
            kw["heat"] = float(O["heat"])
        if "heatin" in O:       # the halo for inner-layer tracks (outer layers and vias keep "heat")
            kw["heatin"] = float(O["heatin"])
        if "heatsoft" in O:     # heater tracks' halos crossable at this cost factor (the coordinator: at 60 deg or more)
            kw["heatsoft"] = float(O["heatsoft"])
        if "heatpadsoft" in O:  # the heater parts' pads crossable too, on another layer (needs the coordinator's word)
            kw["heatpadsoft"] = O["heatpadsoft"] == "1"
        HEATX[:] = [tuple(map(float, q.split("/"))) for q in O["heatx"].split(";")] if "heatx" in O else []
        if "box2" in O:
            kw["box2"] = tuple(map(float, O["box2"].split("/")))
        if "keepfrom" in O:     # keepfrom=GEOM.json (a dump of the rework's imported.kicad_pcb): strip the net's copper
            #                     that board does not have (the general pass's lines), keeping the plan's stubs and vias
            R0 = json.load(open(O["keepfrom"])); full0 = names.get(n, n)
            kt = [t for t in R0["tracks"] if t["net"] == full0]; kv = [v for v in R0["vias"] if v["net"] == full0]
            rip0 = [{"k": "t", "net": t["net"], "layer": t["layer"], "a": list(t["a"]), "b": list(t["b"]), "w": t["w"]}
                    for t in D["tracks"] if t["net"] == full0 and not any(_same_t(t, u) for u in kt)]
            rip0 += [{"k": "v", "net": v["net"], "x": v["x"], "y": v["y"], "d": v["d"], "drill": v.get("drill", VIA_DRILL)}
                     for v in D["vias"] if v["net"] == full0 and not any(math.dist((v["x"], v["y"]), (u["x"], u["y"])) < 2e-3 for u in kv)]
            D = apply(D, full0, {"tracks": [], "vias": []}, rip0); out["rip"] += rip0
            print("%s: stripped %d items the plan did not lay (kept %d tracks, %d vias)" % (n, len(rip0), len(kt), len(kv)))
        if "keep" in O:         # keep=x/y;x/y;... : strip the net's router copper first, keeping what lies near these
            keep = [tuple(map(float, q.split("/"))) for q in O["keep"].split(";")]
            D, rip0 = strip(D, names.get(n, n), keep, float(O.get("keepr", "1.6")))
            out["rip"] += rip0
            print("%s: stripped %d items of router copper" % (n, len(rip0)))
        full = names.get(n, n)
        soft = {names.get(x, x) for x in sf.split(",") if x} if sf else soft0
        res = close(D, full, float(w) if w else W, tuple(map(float, bx.split(","))) if bx else box, soft - {full},
                    wp=tuple(map(float, wpt.split(","))) if wpt else None, **kw)
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        CLR_FAST = saved_g[0]; LCOST.clear(); LCOST.update(saved_g[1]); ST = saved_g[2]; MARGIN = saved_g[3]
        if res is None:
            out["fail"].append(full); print("%s: NOT CLOSED" % short(full)); continue
        D, adds, rips = res
        for nm, r in adds:
            out["add"].append({"net": nm, "tracks": r["tracks"], "vias": r["vias"], "len": r["len"], "crossings": r.get("crossings", [])})
        out["rip"] += rips
        print("%s: closed (%s)" % (short(full), "; ".join("%s %.1f mm %d vias" % (short(nm), r["len"], r["vias_n"]) for nm, r in adds) or "already whole"))
    json.dump(out, open(sys.argv[2], "w"), indent=1)
