"""laycheck.py BOARD_PI_JSON PLAN_JSON [--entries NAME,...|--all] [--rows ROWS_JSON] -- (agent 23, 2026-12-12) gen/routes.lay_slow's
own refusal test, emulated on a pi-extract board (board mm + 25) that already holds the rows: each plan row checked against
every other net's copper on its layer the way lay_slow does it (routes.local_copper with round_pads=True: a pad as its
axis-aligned bounding box, a circular pad as its disc; tracks as segments; vias as discs on every layer), a line needing
w/2 + 0.1499 mm from its centre line, a via VIA/2 + router.CLEAR = 0.225 + 0.16 mm from its centre.  It is stricter than
lay_slow only in checking against all the copper, not just what was down before the row.  The sealed-pad gate's strict
model uses pad outlines, so a via 0.43 mm from a rounded pad corner passes it while lay_slow, measuring to the pad's box,
refuses it (pb32: REF_MON_AC's via at (37.6, 96.8) by R537.2, ESC R440.2's via at (30.1, 117.7) by C420.2).
--bans BANS_NPZ (the plan test's routes.ban_dump): each row also against the router's own masks: a line over keep-out
cells of its layer or within w/2 + 0.16 of another net's pour (a zone item: the In2 pours), a via on a no-via cell (as
they stood before the plan's main stage, less the vias' own hole-to-hole marks) or a keep-out cell of any layer, or
within 0.385 of another net's pour.  Prints each refused or banned row; exit 1 if any.  An entry whose net (its "net" key,
else its name) is no net on the board is refused whole, as lay_slow refuses it (pod agent 24, 2026-12-13).  The checked rows
are also tested against each other (other nets, shared layers, the same clearances): "CROSSED" lines (pod agent 24,
2026-12-15).
(agent 23f, 2026-12-16; the coordinator's ruling after fr5c's KiCad conflicts by J1's peg and the west edge) the release's
own hole and edge rules too, which the copper model above leaves out: each row keeps min_hole_clearance (0.20 mm) from
every NPTH hole (J1's pegs, the mounting holes: a pad with no net and a drill, its copper ring if any still checked as
copper), min_copper_edge_clearance (0.30 mm) from the board outline (and lies inside it), and each row via keeps
min_hole_to_hole (0.25 mm, hole edge to hole edge) from every other hole on the board and in the checked rows, its own
net's included (same-net vias under 0.10 mm apart are skipped: tidy merges them).  "HOLE" / "EDGE" / "HOLE2HOLE" reasons;
--holes-off leaves these checks out.  Confirm a plan with tools/rc3/plan_drc.py (KiCad's DRC) on a board built from it."""
import json, sys, math
from shapely.geometry import Point, LineString, box, Polygon
OFF = 25.0
VIA_D, CLEAR = 0.45, 0.16
LN = {0: "F.Cu", 1: "In2.Cu", 2: "B.Cu", 3: "In3.Cu"}
bd = json.load(open(sys.argv[1]))
plan = json.load(open(sys.argv[2]))
args = sys.argv[3:]
short = lambda n: n.split("/")[-1]
geo = {L: [] for L in LN.values()}           # layer -> [(net, geom, what)]
HOLE_CLR, EDGE_CLR, H2H, MERGE, VIA_DRILL = 0.20, 0.30, 0.25, 0.10, 0.25   # (23f) the release's .kicad_pro rules
HOLESCHK = "--holes-off" not in sys.argv
NPTH = []                                    # (x, y, r, label): unplated holes, every layer
HOLES = []                                   # (x, y, r, net, label): every drilled hole on the board (pads, vias)
for p in bd["pads"]:
    pts = p["poly"]
    cx, cy = p["x"], p["y"]
    _dr = min(p.get("drill") or [0, 0])
    if _dr > 0 and not p.get("smd"):
        HOLES.append((cx, cy, _dr / 2, short(p["net"] or ""), "%s.%s hole" % (p["ref"], p["num"])))
        if not p["net"]:
            NPTH.append((cx, cy, _dr / 2, "NPTH %s" % p["ref"]))
            _rp = max(math.hypot(x - cx, y - cy) for x, y in pts) if pts else 0
            if _rp <= _dr / 2 + 0.01:        # a bare hole: no copper ring to check as copper
                continue
    rr = [math.hypot(x - cx, y - cy) for x, y in pts]
    if len(pts) >= 12 and max(rr) - min(rr) < 0.01 * max(rr) + 1e-4:
        g = Point(cx, cy).buffer(max(rr), 32)
    else:
        xs, ys = [x for x, _ in pts], [y for _, y in pts]
        g = box(min(xs), min(ys), max(xs), max(ys))
    for L in p["layers"]:
        if L in geo:
            geo[L].append((short(p["net"]), g, "%s.%s" % (p["ref"], p["num"])))
for t in bd["tracks"]:
    if t[1] in geo:
        geo[t[1]].append((short(t[0]), LineString([(t[2], t[3]), (t[4], t[5])]).buffer(t[6] / 2, 8) if (t[2], t[3]) != (t[4], t[5])
                          else Point(t[2], t[3]).buffer(t[6] / 2, 8), "track"))
for v in bd["vias"]:
    for L in geo:
        geo[L].append((short(v[0]), Point(v[1], v[2]).buffer(v[4] / 2, 16), "via"))
    HOLES.append((v[1], v[2], v[3] / 2, short(v[0]), "via"))
from shapely.strtree import STRtree
from shapely.ops import unary_union
_bpoly = []
for _pl in bd.get("outline", []):
    try:
        _bpoly.append(Polygon(_pl[0], _pl[1:]).buffer(0))
    except Exception:
        pass
BOARD = unary_union(_bpoly) if _bpoly else None
EDGE = BOARD.boundary if BOARD is not None else None
_hx = STRtree([Point(h[0], h[1]) for h in HOLES]) if HOLES else None
def holes_edge(r, g, hw, rows_vias=()):
    """(23f) the reasons a row breaks the hole / edge / hole-to-hole rules: g its centre line or via centre (board + 25),
    hw its half width (a via: VIA_D / 2)."""
    out = []
    if not HOLESCHK:
        return out
    for (hx, hy, hr, lab) in NPTH:
        d = g.distance(Point(hx, hy)) - hr
        if d < hw + HOLE_CLR - 1e-6:
            out.append("HOLE %s at (%.2f,%.2f) %.3f < %.3f" % (lab, hx - OFF, hy - OFF, d, hw + HOLE_CLR))
    if EDGE is not None:
        d = g.distance(EDGE)
        if not BOARD.contains(g) or d < hw + EDGE_CLR - 1e-6:
            out.append("EDGE outline %.3f < %.3f" % (d if BOARD.contains(g) else -d, hw + EDGE_CLR))
    if r[0] == "via" and _hx is not None:
        for i in _hx.query(g.buffer(VIA_DRILL / 2 + H2H + 1.0)):
            hx, hy, hr, hn, lab = HOLES[i]
            cd = g.distance(Point(hx, hy))
            if cd >= MERGE and cd - hr - VIA_DRILL / 2 < H2H - 1e-6:
                out.append("HOLE2HOLE %s %s at (%.2f,%.2f) %.3f < %.3f" % (lab, hn, hx - OFF, hy - OFF, cd - hr - VIA_DRILL / 2, H2H))
        for (vx, vy) in rows_vias:
            cd = g.distance(Point(vx, vy))
            if cd >= MERGE and cd - VIA_DRILL < H2H - 1e-6:
                out.append("HOLE2HOLE row via at (%.2f,%.2f) %.3f < %.3f" % (vx - OFF, vy - OFF, cd - VIA_DRILL, H2H))
    return out
trees = {L: STRtree([g for _, g, _ in geo[L]]) for L in geo}

if "--rows" in args:
    R_ = json.load(open(args[args.index("--rows") + 1]))
    ents = {k: v for k, v in R_["entries"].items()}
elif "--entries" in args:
    names = args[args.index("--entries") + 1].split(",")
    ents = {k: plan["nets"][k] for k in names}
else:
    ents = plan["nets"]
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
if "--bans" in args:                   # the plan test's routes.ban_dump: the router's keep-outs, no-via cells and pours
    import numpy as np
    _b = np.load(args[args.index("--bans") + 1])
    _ny, _nx, _p = int(_b["ny"]), int(_b["nx"]), float(_b["pitch"])
    _lays = [str(x) for x in _b["layers"]]
    _keep = _b["keep"].reshape(-1, _ny, _nx).astype(bool)
    _nov = (_b["novia_pre"].astype(bool) & ~_b["vianovia_pre"].astype(bool)).reshape(_ny, _nx)
    _zone = _b["zone_net"].reshape(-1, _ny, _nx)
    _zn = [short(str(x)) for x in _b["zone_nets"]]
    # (2026-12-13) a pour bans another net's via only if it blocks vias (routing._poly_item, block_vias): the supply pours
    # (routes.supply_pours, IN2_POURS) let them through, the small entry pours (power_entry) do not.  ban_dump's zone_bv
    # marks the blocking pours' cells; in an older dump, every pour but the four supply nets'.
    _bv = _b["zone_bv"].reshape(-1, _ny, _nx).astype(bool) if "zone_bv" in _b.files else None
    _SUP = {"+3V3", "+2V5_CML", "+3V3_PLL", "+3V3_RF"}
    _blocks = lambda L, jj, ii: bool(_bv[L][jj, ii]) if _bv is not None else _zn[_zone[L][jj, ii]] not in _SUP
    cell = lambda x, y: (min(max(int(round(y / _p)), 0), _ny - 1), min(max(int(round(x / _p)), 0), _nx - 1))
    _kx = keep_except(_b, bd, short)

    def bans_of(r, net):
        out = []
        if r[0] == "via":
            x, y = r[2]
            j, i = cell(x, y)
            if _nov[j, i]: out.append("no-via cell")
            kl = [L for L in range(len(_lays)) if _keep[L][j, i]]
            if kl: out.append("keep-out " + ",".join(_lays[L] for L in kl))
            zs = {_zn[_zone[L][jj, ii]] for L in range(len(_lays)) for jj in range(j - 5, j + 6) for ii in range(i - 5, i + 6)
                  if 0 <= jj < _ny and 0 <= ii < _nx and _zone[L][jj, ii] and _blocks(L, jj, ii) and math.hypot(jj - j, ii - i) * _p <= VIA_D / 2 + CLEAR + _p / 2}
            zs.discard(net)
            if zs: out.append("pour " + ",".join(sorted(zs)))
        else:
            (p, q), w, L = r[3], r[4], LN[r[2]]
            Lr = _lays.index(L)
            n = max(2, int(math.hypot(q[0] - p[0], q[1] - p[1]) / (_p * 0.5)) + 1)
            kk, zs = 0, set()
            rr = int(math.ceil((w / 2 + CLEAR) / _p)) + 1
            for t in range(n):
                x, y = p[0] + (q[0] - p[0]) * t / (n - 1), p[1] + (q[1] - p[1]) * t / (n - 1)
                j, i = cell(x, y)
                kk += bool(_keep[Lr][j, i]) and (j * _nx + i) not in _kx.get(net, {}).get(r[2], ())
                for jj in range(j - rr, j + rr + 1):
                    for ii in range(i - rr, i + rr + 1):
                        if 0 <= jj < _ny and 0 <= ii < _nx and _zone[Lr][jj, ii] and math.hypot(jj * _p - y, ii * _p - x) <= w / 2 + CLEAR + _p / 2:
                            zs.add(_zn[_zone[Lr][jj, ii]])
            zs.discard(net)
            if kk: out.append("keep-out %s (%d of %d points)" % (L, kk, n))
            if zs: out.append("pour " + ",".join(sorted(zs)))
        return out
bad = 0
nban = 0
nrow = 0
_rowvias = [(r[2][0] + OFF, r[2][1] + OFF) for _rec in ents.values() for r in _rec["rows"] if r[0] == "via"]
# (pod agent 24, 2026-12-13; the coordinator 07:0x) an entry whose net is neither its "net" key nor its name as a net on this
# board is refused whole, as lay_slow refuses it ("SLOW ROW REFUSED: no net ..."): hx1's "HEAT1_I crossing r10" had no
# "net" key and its plan test ran 30 minutes with the crossing never laid
board_nets = {short(p["net"]) for p in bd["pads"] if p["net"]} | {short(t[0]) for t in bd["tracks"]} | {short(v[0]) for v in bd["vias"]}
for name, rec in ents.items():
    net = short(rec.get("net", name))
    if net not in board_nets:
        bad += 1
        nrow += len(rec["rows"])
        print("REFUSED %-22s (whole entry, %d rows): no net %s on this board; lay_slow refuses it as 'no net' (give the "
              "entry a \"net\" key)" % (name, len(rec["rows"]), net))
        continue
    for r in rec["rows"]:
        nrow += 1
        if r[0] == "via":
            x, y = r[2][0] + OFF, r[2][1] + OFF
            g, need, Ls = Point(x, y), VIA_D / 2 + CLEAR, list(geo)
        else:
            (p, q), w = r[3], r[4]
            g = LineString([(p[0] + OFF, p[1] + OFF), (q[0] + OFF, q[1] + OFF)]) if p != q else Point(p[0] + OFF, p[1] + OFF)
            need, Ls = w / 2 + 0.1499, [LN[r[2]]]
        why = holes_edge(r, g, VIA_D / 2 if r[0] == "via" else r[4] / 2, _rowvias)
        for L in Ls:
            for i in trees[L].query(g.buffer(need + 0.01)):
                n_, h, what = geo[L][i]
                if n_ == net:
                    continue
                d = g.distance(h)
                if d < need - 1e-6:
                    why.append("%s %s %s %.3f < %.3f" % (L, what, n_, d, need))
        if why:
            bad += 1
            print("REFUSED %-22s %s: %s" % (name, json.dumps(r), "; ".join(sorted(set(why))[:4])))
        if BANS is not None or "--bans" in args:
            b_ = bans_of(r, net)
            if b_:
                nban += 1
                print("BANNED  %-22s %s: %s" % (name, json.dumps(r), "; ".join(b_)))
# (pod agent 24, 2026-12-15; the coordinator's Tuesday item 1) the rows checked against EACH OTHER: each row against
# every other checked row of another net on a shared layer, by the same test as against the board's copper (a line
# w/2 + 0.1499 mm from its centre line, a via VIA/2 + CLEAR from its centre, to the other row's copper: a line's
# w/2 buffer, a via's disc).  The board test alone missed two new entries drawn into each other (hx2p's v5: the PLL
# link's In2 end 0.100 mm edge to edge from the reshaped U750 feed).  Rows already on the board (a plan checked
# against its own plan test's board) meet themselves here again: harmless, the same test.
_rr = []
for name, rec in ents.items():
    net = short(rec.get("net", name))
    for r in rec["rows"]:
        if r[0] == "via":
            c = Point(r[2][0] + OFF, r[2][1] + OFF)
            _rr.append((name, net, set(LN.values()), c, c.buffer(VIA_D / 2, 16), VIA_D / 2 + CLEAR, r))
        else:
            (p, q), w = r[3], r[4]
            c = LineString([(p[0] + OFF, p[1] + OFF), (q[0] + OFF, q[1] + OFF)]) if p != q else Point(p[0] + OFF, p[1] + OFF)
            _rr.append((name, net, {LN[r[2]]}, c, c.buffer(w / 2, 8), w / 2 + 0.1499, r))
_rt = STRtree([x[4] for x in _rr])
nx_ = 0
for i, (name, net, Ls, c, sh, need, r) in enumerate(_rr):
    why = []
    for j in _rt.query(c.buffer(need + 0.01)):
        name2, net2, Ls2, _, sh2, _, r2 = _rr[j]
        if j == i or net2 == net or not (Ls & Ls2):
            continue
        d = c.distance(sh2)
        if d < need - 1e-6:
            why.append("row %s (%s) %s %.3f < %.3f (edge to edge %.3f)" % (name2, net2, json.dumps(r2[3] if r2[0] == "line" else r2[2]),
                                                                           d, need, sh.distance(sh2)))
    if why:
        nx_ += 1
        print("CROSSED %-22s %s: %s" % (name, json.dumps(r), "; ".join(sorted(set(why))[:3])))
if nx_:
    bad += nx_
print("laycheck: rows against each other: %d of %d rows too near another checked row of another net" % (nx_, len(_rr)))
print("laycheck: %d of %d rows would be refused%s" % (bad, nrow, ("; %d on the router's bans (keep-outs, no-via cells before "
      "the plan's main stage, other nets' pours)" % nban) if "--bans" in args else ""))
sys.exit(1 if bad or nban else 0)
