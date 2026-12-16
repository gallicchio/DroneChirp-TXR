"""sealed_pads.py PLAN_PI_JSON PLAN_JSON [--procs N] [--json OUT] [--net NET,...] -- (agent 23, 2026-12-12; the coordinator,
21:3x: the sealed-pad gate) on a plan test's board (its rails.kicad_pcb through sim/pi/extract.py; frame board + 25 mm),
every pad of every net the plan has not joined whole: is there a way out of the pad's planned piece, for a 0.15 mm track at
the router's clearance on F / In2 / In3 / B with 0.45/0.25 vias, past every other net's copper that is on the board at the
plan stage (planned rows, lanes, fan-outs, ground and rail vias, the rails router's copper, pads)?

Left out: GND, nets of one pad, and nets whose pads all sit in one piece of copper (fully planned).  A net with planned
copper in several pieces, or none, has every pad tried (the pad's own piece of copper is its start).
A way out: the reached free space meets another piece of the net's copper (another pad's piece), or reaches a cell
ESC mm (3.0) or more from the pad.  The search window is the pad +- (ESC + 1.0) mm.
The model: walls are other nets' tracks, vias and pads grown by W/2 + CLR (0.075 + 0.16), +FASTX (0.15) from a fast net
(gen/routes.FAST_NAMES); a via spot must clear 0.225 + CLR (+FASTX) on all four signal layers, and no via stands
on or within 0.225 + CLR of any pad, the net's own included (the router's rule), measured as gen/routes.lay_slow measures
(a circular pad's disc, any other pad's axis-aligned box: the gate never passes a via lay_slow refuses); the outline less 0.3 mm.
No via bans, halo or layer limits per net (the router has them): a pad this calls sealed is sealed for the router too; a
pad it calls open may still be walled by those rules.
For a sealed pad: the wall, the items the reached region's border meets, each marked as a planned row's item (rc3_slow.json
entry named), a pad, or plan-test copper (lanes, fan-outs, rails router copper).
Planned escapes (plan entries named "ESC REF.NUM", the coordinator's 21:4x ruling): each checked whole on the board, one piece
with its pad, and reaching free space from its via (check_escapes); a failing escape fails the gate as a sealed pad does.
--bans BANS_NPZ (the coordinator, 23:3x: the gate was blind to the router's keep-outs and pours): the plan test's own
routes.ban_dump (DRONECHIRP_BANDUMP): a keep-out cell of a layer walls that layer and bans vias; a no-via cell (less the
cells the vias themselves mark, the hole-to-hole rule, which the strict model covers) bans vias; another net's pour (the
router's zone items) walls its layer within W/2 + CLR and bans vias within 0.225 + CLR.  With it, a pad the gate calls
open has a way out under the strict model and the router's own masks, and so do the escapes.
Exit 1 if any pad is sealed or an escape fails (for a plan gate), 0 if none, 2 on an error.  The em Python (shapely, scipy)."""
import json, sys, math, os, argparse, collections
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.strtree import STRtree
from scipy import ndimage

ap = argparse.ArgumentParser()
ap.add_argument("pi"); ap.add_argument("plan")
ap.add_argument("--procs", type=int, default=1)
ap.add_argument("--json")
ap.add_argument("--net", default="")
ap.add_argument("--esc", type=float, default=3.0)
ap.add_argument("--h", type=float, default=0.05)
ap.add_argument("--bans", default="", help="the plan test's bans.npz (routes.ban_dump): the router's keep-outs, no-via cells and pours")
a = ap.parse_args()
O = 25.0
CLR, FASTX, W, VD = float(os.environ.get("CLR", 0.16)), float(os.environ.get("FASTX", 0.15)), 0.15, 0.45
R_T, R_V = W / 2 + CLR, VD / 2 + CLR
SIG = ["F.Cu", "In2.Cu", "In3.Cu", "B.Cu"]
FAST = ("INJ", "LOOP", "REFCLK", "P2C_CLK", "TX0_", "TX1_", "RX0_", "RX1_", "CLK_Q", "U103-Q", "U201-CLK", "U301-CLK", "_MQ",
        "G0_Q", "G1_Q", "CLK_S", "FFQ", "G0_CK", "G1_CK", "C208-Pad2", "C210-Pad2", "C308-Pad2", "C310-Pad2", "T201-Secondary",
        "T301-Secondary", "U102-OSCin", "U102-RFout", "U103-CLK", "U104-IN", "U104-OUT", "U201-D", "U301-D", "REF_OUT", "SQ_")
short = lambda n: n.split("/")[-1]
fast = lambda n: any(f in n for f in FAST)
h = a.h

d = json.load(open(a.pi))
LI = {l: i for i, l in enumerate(d["layers"])}


def vl(l0, l1):
    i0, i1 = sorted((LI[l0], LI[l1]))
    return [l for l in SIG if i0 <= LI[l] <= i1]


ITEMS = []      # (kind, net, layers, geom, info)
for t in d["tracks"]:
    if t[1] not in SIG: continue
    a_, b_ = (t[2] - O, t[3] - O), (t[4] - O, t[5] - O)
    g = LineString([a_, b_]).buffer(t[6] / 2) if a_ != b_ else Point(a_).buffer(t[6] / 2)
    ITEMS.append(("t", short(t[0]), [t[1]], g, (t[1], a_, b_)))
for v in d["vias"]:
    at = (v[1] - O, v[2] - O)
    ITEMS.append(("v", short(v[0]), vl(v[5], v[6]), Point(at).buffer(v[4] / 2), at))
def keep_except(_b, board, short):
    """(agent 23, 2026-12-13) the cells a keep-out holds for every net but some (routing.Router.keep_except: gen/edge_plan.
    sma_keep leaves each SMA's legs' circle on F.Cu open to the jack's own net and GND; the router lifts them for that
    net's searches): {net: {router layer: set of cells k = j * nx + i}}.  From the dump's kx_* arrays (routes.ban_dump
    since 2026-12-13); in an older dump rebuilt from the board: every SMA footprint (fpid with "SMA"), its centre pin and
    GND legs (through hole), the cells whose centre lies within r + 0.45 (edge_plan.SMA_HALF) of the pin, r the nearest
    leg; for the pin's net and GND, on F.Cu (router layer 0).  (pb32e's dump: J402.1 read as sealed without it.)"""
    nx_, ny_, p_ = int(_b["nx"]), int(_b["ny"]), float(_b["pitch"])
    out = {}
    if "kx_cell" in _b.files:
        names = [short(str(x)) for x in _b["kx_nets"]]
        for n_, L_, k_ in zip(_b["kx_net"], _b["kx_layer"], _b["kx_cell"]):
            out.setdefault(names[int(n_)], {}).setdefault(int(L_), set()).add(int(k_))
        return out
    smas = {f["ref"] for f in board["fps"] if "SMA" in str(f.get("fpid", "")).upper()}
    O_ = 25.0
    for ref in sorted(smas):
        th = [q for q in board["pads"] if q["ref"] == ref and not q["smd"]]
        sig = [q for q in th if short(q["net"]) != "GND"]
        legs = [q for q in th if short(q["net"]) == "GND"]
        if not sig or not legs:
            continue
        sx, sy = sig[0]["x"] - O_, sig[0]["y"] - O_
        rad = min(math.hypot(q["x"] - O_ - sx, q["y"] - O_ - sy) for q in legs) + 0.45
        cells = set()
        for j in range(max(0, int((sy - rad) / p_) - 1), min(ny_ - 1, int((sy + rad) / p_) + 1) + 1):
            for i in range(max(0, int((sx - rad) / p_) - 1), min(nx_ - 1, int((sx + rad) / p_) + 1) + 1):
                if math.hypot(i * p_ - sx, j * p_ - sy) <= rad:
                    cells.add(j * nx_ + i)
        for n_ in (short(sig[0]["net"]), "GND"):
            out.setdefault(n_, {}).setdefault(0, set()).update(cells)
    return out


BANS = None
if a.bans:
    _b = np.load(a.bans)
    _ny, _nx = int(_b["ny"]), int(_b["nx"])
    BANS = dict(pitch=float(_b["pitch"]), nx=_nx, ny=_ny, lays=[str(x) for x in _b["layers"]],
                keep=_b["keep"].reshape(-1, _ny, _nx).astype(bool),
                novia=(_b["novia"].astype(bool) & ~_b["vianovia"].astype(bool)).reshape(_ny, _nx),
                zone=_b["zone_net"].reshape(-1, _ny, _nx), zn=[short(str(x)) for x in _b["zone_nets"]])
    # (2026-12-13) the pours that ban other nets' vias (routing._poly_item block_vias; supply pours do not): zone_bv, or
    # in an older dump every pour but the four supply nets'
    if "zone_bv" in _b.files:
        BANS["bv"] = _b["zone_bv"].reshape(-1, _ny, _nx).astype(bool)
    else:
        _sup = [i for i, n_ in enumerate(BANS["zn"]) if n_ in ("+3V3", "+2V5_CML", "+3V3_PLL", "+3V3_RF")]
        BANS["bv"] = (BANS["zone"] > 0) & ~np.isin(BANS["zone"], _sup)
    BANS["kx"] = {}                                      # net -> {SIG layer name: (ny, nx) mask of keep cells open to it}
    for n_, per in keep_except(_b, d, short).items():
        for L_, cells in per.items():
            m_ = np.zeros(_ny * _nx, bool); m_[list(cells)] = True
            BANS["kx"].setdefault(n_, {})[BANS["lays"][L_]] = m_.reshape(_ny, _nx)
PADS = []
VBOX = {}       # pad item -> its box, for the via rule (lay_slow's)
vgeom = lambda q: VBOX.get(q, ITEMS[q][3])
for p in d["pads"]:
    if not p.get("poly"): continue
    ls = SIG if not p["smd"] else [l for l in p["layers"] if l in SIG]
    if not ls: continue
    g = Polygon([(q[0] - O, q[1] - O) for q in p["poly"]])
    PADS.append(len(ITEMS))
    # the via rule measures to what gen/routes.lay_slow measures to (local_copper, round_pads=True): a circular pad's disc,
    # any other pad's axis-aligned bounding box (the coordinator, 22:5x: one geometry model; pb32's two refused vias)
    rr = [math.hypot(q[0] - p["x"], q[1] - p["y"]) for q in p["poly"]]
    if not (len(rr) >= 12 and max(rr) - min(rr) < 0.01 * max(rr) + 1e-4):
        VBOX[len(ITEMS)] = box(*g.bounds)
    ITEMS.append(("p", short(p["net"]), ls, g, (p["ref"], p["num"])))
TREE = STRtree([it[3] for it in ITEMS])
OUTLINE = shapely.unary_union([Polygon([(q[0] - O, q[1] - O) for q in r[0]], [[(q[0] - O, q[1] - O) for q in hh] for hh in r[1:]]) for r in d["outline"]]).buffer(-0.3 - W / 2)

# planned rows (board mm), to name a wall's planned items
P = json.load(open(a.plan))
RL = {0: "F.Cu", 1: "In2.Cu", 2: "B.Cu", 3: "In3.Cu"}
ROWKEY = {}
for name, rec in P["nets"].items():
    for r in rec["rows"]:
        if r[0] == "line":
            k = (r[1], RL.get(r[2], r[2]), tuple(sorted([tuple(round(x, 2) for x in r[3][0]), tuple(round(x, 2) for x in r[3][1])])))
        else:
            k = (r[1], "via", tuple(round(x, 2) for x in r[2]))
        ROWKEY[k] = name


def planned(it):
    kind, net, ls, g, info = it
    if kind == "t":
        return ROWKEY.get((net, info[0], tuple(sorted([tuple(round(x, 2) for x in info[1]), tuple(round(x, 2) for x in info[2])]))))
    if kind == "v":
        return ROWKEY.get((net, "via", tuple(round(x, 2) for x in info)))
    return None


def label(it):
    kind, net, ls, g, info = it
    if kind == "p": return "%s pad %s.%s" % (net, info[0], info[1])
    pl = planned(it)
    tag = (" [row %s]" % pl) if pl else " [plan-test copper]"
    if kind == "v": return "%s via (%.2f,%.2f)%s" % (net, info[0], info[1], tag)
    return "%s track %s (%.2f,%.2f)-(%.2f,%.2f)%s" % (net, info[0][:-3], info[1][0], info[1][1], info[2][0], info[2][1], tag)


# each net's pieces (pads, tracks, vias meeting on a shared layer)
BYNET = collections.defaultdict(list)
for i, it in enumerate(ITEMS):
    BYNET[it[1]].append(i)


def net_pieces(net):
    ids = BYNET[net]
    gs = [ITEMS[i][3].buffer(0.001) for i in ids]
    tr = STRtree(gs)
    par = list(range(len(ids)))

    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    for x, g in enumerate(gs):
        for y in tr.query(g):
            y = int(y)
            if y <= x: continue
            if set(ITEMS[ids[x]][2]) & set(ITEMS[ids[y]][2]) and gs[x].intersects(gs[y]):
                par[f(x)] = f(y)
    return {ids[x]: f(x) for x in range(len(ids))}


def raster(G, geoms, m):
    x0, y0, XX, YY = G
    ny, nx = XX.shape
    for g in geoms:
        if g.is_empty: continue
        a_, b_, c_, e_ = g.bounds
        i0, i1 = max(0, int((b_ - y0) / h) - 1), min(ny, int((e_ - y0) / h) + 2)
        j0, j1 = max(0, int((a_ - x0) / h) - 1), min(nx, int((c_ - x0) / h) + 2)
        if i0 >= i1 or j0 >= j1: continue
        m[i0:i1, j0:j1] |= shapely.contains_xy(g, XX[i0:i1, j0:j1], YY[i0:i1, j0:j1])
    return m


def check_pad(args):
    pi, net, piece_of = args[:3]
    start = args[3] if len(args) > 3 else None          # escape mode: the planned escape's via (x, y)
    kind, _, pls, pg, (ref, num) = ITEMS[pi]
    c = pg.centroid
    R = a.esc + 1.0
    x0, y0, x1, y1 = c.x - R, c.y - R, c.x + R, c.y + R
    xs = x0 + (np.arange(int((x1 - x0) / h)) + 0.5) * h; ys = y0 + (np.arange(int((y1 - y0) / h)) + 0.5) * h
    XX, YY = np.meshgrid(xs, ys); G = (x0, y0, XX, YY)
    win = box(x0 - 1, y0 - 1, x1 + 1, y1 + 1)
    near = [int(q) for q in TREE.query(win)]
    mypiece = piece_of[pi]
    walls = [q for q in near if ITEMS[q][1] != net]
    own_s = [q for q in near if ITEMS[q][1] == net and piece_of.get(q) == mypiece]
    own_t = [q for q in near if ITEMS[q][1] == net and piece_of.get(q) != mypiece]
    inside = raster(G, [OUTLINE.intersection(win)], np.zeros(XX.shape, bool))
    blk, sm, tm = [], [], []
    vblk = ~inside
    for L in SIG:
        m = ~inside.copy()
        raster(G, [ITEMS[q][3].buffer(R_T + (FASTX if fast(ITEMS[q][1]) else 0)) for q in walls if L in ITEMS[q][2]], m)
        s_ = raster(G, [ITEMS[q][3] for q in own_s if L in ITEMS[q][2]] if start is None else
                    ([Point(start[:2]).buffer(VD / 2)] if len(start) == 2 else [Point(start[:2]).buffer(W / 2)] if start[2] == L else []),
                    np.zeros(XX.shape, bool))
        t_ = raster(G, [ITEMS[q][3] for q in own_t if L in ITEMS[q][2]], np.zeros(XX.shape, bool))
        if start is not None:                            # the piece's own copper is no wall in escape mode
            m &= ~raster(G, [ITEMS[q][3] for q in own_s if L in ITEMS[q][2]], np.zeros(XX.shape, bool))
        m &= ~(s_ | t_)
        blk.append(m); sm.append(s_); tm.append(t_)
    raster(G, [vgeom(q).buffer(R_V + (FASTX if fast(ITEMS[q][1]) else 0)) for q in walls], vblk)
    # the router: "no vias inside any other pad (SMD or through hole), nor touching it" -- the net's own pads too
    raster(G, [vgeom(q).buffer(R_V) for q in own_s + own_t if ITEMS[q][0] == "p"], vblk)
    if BANS is not None:                                 # the router's own keep-outs, no-via cells and pours (--bans)
        ci = np.clip(np.rint(XX / BANS["pitch"]).astype(int), 0, BANS["nx"] - 1)
        cj = np.clip(np.rint(YY / BANS["pitch"]).astype(int), 0, BANS["ny"] - 1)
        own_z = [i for i, n_ in enumerate(BANS["zn"]) if i and n_ == net]
        zv = np.zeros(XX.shape, bool)
        for k, L in enumerate(SIG):
            Lr = BANS["lays"].index(L)
            wall = BANS["keep"][Lr][cj, ci].copy()
            if L in BANS["kx"].get(net, {}):                  # the keep-out's cells open to this net (Router.keep_except)
                wall &= ~BANS["kx"][net][L][cj, ci]
            zc = BANS["zone"][Lr][cj, ci]
            zo = (zc > 0) & ~np.isin(zc, own_z)
            if zo.any():
                dz = ndimage.distance_transform_edt(~zo) * h
                wall |= dz <= R_T + BANS["pitch"] / 2
                zb = zo & BANS["bv"][Lr][cj, ci]                # only a pour that blocks vias bans them
                if zb.any():
                    zv |= ndimage.distance_transform_edt(~zb) * h <= R_V + BANS["pitch"] / 2
            wall &= ~(sm[k] | tm[k])
            blk[k] |= wall
            vblk |= BANS["keep"][Lr][cj, ci]
        vblk |= BANS["novia"][cj, ci] | zv
    free = [~b for b in blk]
    st8 = np.ones((3, 3), bool)
    labs, off = [], 0
    for k in range(4):
        lab, n = ndimage.label(free[k], structure=st8)
        lab[lab > 0] += off; off += n; labs.append(lab)
    par = np.arange(off + 1)

    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    vok = ~vblk & free[0] & free[1] & free[2] & free[3]
    if vok.any():
        for row in np.unique(np.stack([labs[k][vok] for k in range(4)], 1), axis=0):
            r0 = f(int(row[0]))
            for q in row[1:]:
                par[f(int(q))] = r0
    # start: the pad's own cells (and its piece's copper in the window)
    padm = raster(G, [pg], np.zeros(XX.shape, bool))
    s_l = {f(int(x)) for k in range(4) for x in np.unique(labs[k][sm[k] & free[k]]) if x}
    t_l = {f(int(x)) for k in range(4) for x in np.unique(labs[k][tm[k] & free[k]]) if x}
    if s_l & t_l:
        return None if start is None else dict(ok=True, how="meets another piece of the net")
    dist = ndimage.distance_transform_edt(~padm) * h
    far = dist >= a.esc
    fm = np.vectorize(f)
    reached = [np.isin(fm(labs[k]) if labs[k].max() else labs[k], list(s_l)) & (labs[k] > 0) for k in range(4)]
    if start is not None:
        mx = {L[:-3]: round(float(dist[reached[k]].max()), 2) if reached[k].any() else 0.0 for k, L in enumerate(SIG)}
        return dict(ok=any((reached[k] & far).any() for k in range(4)), how="free space from %s reaches %s mm" % ("the via" if len(start) == 2 else "the row's end", mx))
    if any((reached[k] & far).any() for k in range(4)):
        return None
    # sealed: name the wall
    wt = STRtree([ITEMS[q][3] for q in walls]) if walls else None
    hits = collections.Counter()
    for k, L in enumerate(SIG):
        border = reached[k] & ~ndimage.binary_erosion(reached[k], structure=st8)
        if not reached[k].any():
            border = padm & free[k]
        ii, jj = np.nonzero(border)
        for i, j in list(zip(ii, jj))[::2]:
            p = Point(xs[j], ys[i])
            for q in wt.query(p.buffer(R_T + FASTX + 2 * h)) if wt else []:
                it = ITEMS[walls[int(q)]]
                if L in it[2] and it[3].distance(p) <= R_T + (FASTX if fast(it[1]) else 0) + 2 * h:
                    hits[label(it)] += 1
    reach = {L[:-3]: int(reached[k].sum()) for k, L in enumerate(SIG)}
    return dict(net=net, pad="%s.%s" % (ref, num), at=(round(c.x, 2), round(c.y, 2)), reached=reach,
                maxdist=round(float(max((dist[reached[k]].max() if reached[k].any() else 0.0) for k in range(4))), 2),
                walls=[w for w, n in hits.most_common(10)])


def main():
    nets = [n for n in BYNET if n and n != "GND" and not n.startswith("unconnected-")]
    if a.net:
        nets = [n for n in nets if n in a.net.split(",")]
    jobs, skipped_whole, skipped_one = [], 0, 0
    for net in nets:
        pads = [i for i in BYNET[net] if ITEMS[i][0] == "p"]
        if len(pads) < 2:
            skipped_one += 1; continue
        pc = net_pieces(net)
        if len({pc[i] for i in pads}) == 1:
            skipped_whole += 1; continue
        for i in pads:
            jobs.append((i, net, pc))
    print("sealed_pads: %d nets with a pad to try (%d whole on the plan, %d of one pad, GND left out); %d pads" % (
        len({j[1] for j in jobs}), skipped_whole, skipped_one, len(jobs)), flush=True)
    if a.procs > 1:
        import multiprocessing as mp
        with mp.get_context("fork").Pool(a.procs) as pool:
            res = pool.map(check_pad, jobs, chunksize=8)
    else:
        res = [check_pad(j) for j in jobs]
    sealed = [r for r in res if r]
    print("sealed_pads: %d sealed pad(s)%s" % (len(sealed), ":" if sealed else ""))
    for r in sorted(sealed, key=lambda r: (r["at"][1], r["at"][0])):
        print("  SEALED %-24s %-9s at (%.2f,%.2f) board mm; reached %s, at most %.2f mm from the pad" % (
            r["net"], r["pad"], r["at"][0], r["at"][1], " ".join("%s %d" % kv for kv in r["reached"].items() if kv[1]) or "nothing", r["maxdist"]))
        for w in r["walls"]:
            print("      wall: %s" % w)
    bad_esc = check_escapes()
    if a.json:
        json.dump(sealed, open(a.json, "w"), indent=1)
    sys.exit(1 if sealed or bad_esc else 0)


def check_escapes():
    """(the coordinator, 21:4x: a gate mode for the planned escapes) every plan entry named "ESC REF.NUM" (its "net" the
    pad's net): its rows all on the board (lay_slow refused none), one piece with the pad, and from its last via (or a row-only escape's far end) the free
    space (the same model, the piece's own copper no wall) reaching ESC mm from the pad on some layer, or meeting another
    piece of the net.  Returns how many fail."""
    # (pod agent 24, 2026-12-16) an escape entry whose rows a later fix dropped whole (fr5's ESC TH201.1/.2 r10, the band
    # design's; ESC D403.2) has nothing to check: left out and named, not a crash on its last row
    empty = sorted(name for name, rec in P["nets"].items() if name.startswith("ESC ") and not rec.get("rows"))
    if empty:
        print("sealed_pads: %d planned escape entries with no rows left out: %s" % (len(empty), ", ".join(empty)))
    esc = [(name, rec) for name, rec in P["nets"].items() if name.startswith("ESC ") and rec.get("rows")]
    if not esc:
        return 0
    have = {}
    for i, it in enumerate(ITEMS):
        if it[0] == "t":
            have[(it[1], it[4][0], tuple(sorted([tuple(round(x, 2) for x in it[4][1]), tuple(round(x, 2) for x in it[4][2])])))] = i
        elif it[0] == "v":
            have[(it[1], "via", tuple(round(x, 2) for x in it[4]))] = i
    padat = {"%s.%s" % ITEMS[i][4]: i for i in PADS}
    bad = 0
    print("sealed_pads: %d planned escapes (plan entries ESC REF.NUM)" % len(esc))
    for name, rec in sorted(esc):
        pad = name.split()[1]
        net = rec.get("net")
        why = []
        ids = []
        for r in rec["rows"]:
            if r[0] == "line":
                k = (r[1], RL.get(r[2], r[2]), tuple(sorted([tuple(round(x, 2) for x in r[3][0]), tuple(round(x, 2) for x in r[3][1])])))
            else:
                k = (r[1], "via", tuple(round(x, 2) for x in r[2]))
            if k in have: ids.append(have[k])
            else: why.append("row not on the board: %s" % (r,))
        pi = padat.get(pad)
        vias = [r[2] for r in rec["rows"] if r[0] == "via"]
        end = None
        if pi is None or ITEMS[pi][1] != net:
            why.append("no pad %s on net %s" % (pad, net))
        elif not why:
            pc = net_pieces(net)
            if len({pc[pi]} | {pc[i] for i in ids}) != 1:
                why.append("the escape is not one piece with the pad")
            else:
                # from its via, or (a row out, no via) from its last row's far end
                end = tuple(vias[-1]) if vias else tuple(rec["rows"][-1][3][1]) + (RL[rec["rows"][-1][2]],)
                r_ = check_pad((pi, net, pc, end))
                if not r_["ok"]: why.append("walled: " + r_["how"])
                else: ok_how = r_["how"]
        if why:
            bad += 1
            print("  ESCAPE FAIL %-24s %-9s %s" % (net, pad, "; ".join(why)))
        else:
            print("  escape ok   %-24s %-9s %s (%.2f,%.2f): %s" % (net, pad, "via" if vias else "row end", end[0], end[1], ok_how))
    print("sealed_pads: %d of %d planned escapes fail" % (bad, len(esc)))
    return bad


if __name__ == "__main__":
    main()
