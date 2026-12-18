"""Planned lanes for the differential pairs (Pod layout agent 9's lanes helper and RC3 lanes helper 2, 2026-12-01;
docs/RC3_PLAN.md D5, D6 and section 5 step 2; ported from DroneChirp-ECP5's gen/routes.planned_lanes, Layout agent 11).

RC3 only: nothing here acts unless gen/rev.py says RC3 (DRONECHIRP_REV=rc3), so RC2.1 builds as it did.

The long pairs are not left to the whole-board search: each gets a lane, a list of boxes per router layer (the table,
gen/rc3_lanes.json, board mm), and is laid inside it BEFORE every fan-out and every routed net (routes.plan_and_route
calls planned_lanes after launch_keepout).  A pair is laid by gen/pairs.py's coupled router with its centreline
confined to the lane (route_coupled(corridor=)), so the via pairs, the mitres and the fan-outs at the two ends are that
router's own and obey the same rules as any coupled pair.  What is laid is then fixed copper (not routed: neither the
repair nor a rip-up takes it back), unless the lane says "fixed": false.  A lane that cannot be laid is refused whole
and printed ("LANE REFUSED"); the pair is then left to the old flow (routes.autoroute's ROUTE_PAIRS).

With no table, without RC3, or with DRONECHIRP_LANES=0, planned_lanes does nothing and the build is what it was.

The table (JSON):
  {"_doc": "...",
   "key": {"REF.PIN": [x, y], ...},      pads the table was drawn for: if one stands elsewhere (0.02 mm) nothing is laid
   "in4": [[x0, y0, x1, y1], ...],        In4 GND patches laid with the lanes (RC3_PLAN item 5: the connector end's
                                         pairs over a plane on both sides; ground_fills' In4 covers the zone only)
   "w_layers": {"1": 0.15, "3": 0.15},   the legs' width by router layer (0 F.Cu, 1 In2.Cu, 2 B.Cu, 3 In3.Cu); a layer
                                         not named takes pairs.W (0.20).  The gap is pairs.GAP (0.15) everywhere.
   "lanes": [{"name": "TX0",
              "pair": ["TX0_P", "TX0_N"],           net names without their sheet path
              "layers": [2, 1, 0],                  the router layers the centreline may use
              "cost": {"1": 1.0, "0": 1.5},         a layer's cost per mm (default 1)
              "corridor": {"1": [[x0, y0, x1, y1], ...], ...}   the boxes the centreline stays in, by layer.  A layer
                                                    change needs both layers' boxes over the via pair's site, with
                                                    0.3 mm of run before it and 0.6 mm after.  The squares round the
                                                    pair's two ends (1.8 mm or more) are open on every one of "layers".
              "reserve": {"0": [[x0, y0, x1, y1], ...]},  kept free of every other net's copper and vias on that
                                                    layer once the lane is laid: the room tune.lane_match's trombone
                                                    takes after the route (D6)
              "close": {"0": [[x0, y0, x1, y1], ...]},   boxes shut to the centreline on that layer even inside the
                                                    end squares (where a via pair or a fan-out loop must not go)
              "cross": [[x0, y0, x1, y1], ...],     P29 crossing windows: the inner layers' 3 mm band round a GNSS
                                                    input is lifted there for this lane's two nets only (the jack's
                                                    5 mm disc, the via ban and the outer layers' band stay).  Draw it
                                                    0.25 mm wider than the corridor, where the lane meets the input at
                                                    60 degrees or more: tools/launch_check.py --gnss-keepout checks
                                                    the angle on the copper
              "fan_via": false,                     (default) no via inside a fan-out: every layer change is a via pair
              "end_grow": [0.0],                    (default) the end squares are not grown when no centreline is found
              "in3_clear": true,                    (RC3_PLAN item 12) under the lane's In2 runs, In3 is kept whole
                                                    ground: no In3 track within IN3_REACH of a leg and no other
                                                    net's via (its In3 antipad) within IN3_VIA_REACH, both for the
                                                    copper already laid (in3_close: shut to its centreline) and,
                                                    after it, for everything laid later (in3_clear: keep-outs)
              "in3_keep": true,                     (agent 12, 2026-12-02, S6's P30 rule 3 for RX0/RX1) in3_clear's
                                                    keep-outs for everything laid after the lane, without in3_close
                                                    (the planned copper already there stays; the lane is not shut by it)
              "w_layers": {...}, "pop": N, "tries": N, "fixed": true, "gnd_vias": true, "debug": false   per-lane
             }, ...]}

Each layer change is laid as a unit: the two signal vias across the line (pairs.VIA_AX) and a ground via outside
each, 0.9 mm out along the same line (where the centreline search had asked for the room), within 1.0 mm
(lane_gnd_vias); routes.grid_return_vias then serves a via whose outside spot is taken.

The lane server (DRONECHIRP_LANES_SERVER=<dir> on a planned build): the build parks before the lane pass; each
<dir>/NAME.json (a table) forks a copy that reloads gen/pairs.py and this module and lays the table on the planned
copper; NAME.log gets each lane's line and every laid item ("LANE ITEM ..."), and with "_save": true in the table the
board as it then stands is saved as <dir>/NAME.kicad_pcb (no fills: for sim/pair_skew.py and a look).  `touch
<dir>/stop` ends it.  A table costs seconds instead of a planned build.
"""
import json
import math
import os
import sys
import time

import rev as REV
import router as RR

HERE = os.path.dirname(os.path.abspath(__file__))
LANES_FILE = os.environ.get("DRONECHIRP_LANES_FILE", os.path.join(HERE, "rc3_lanes.json"))
LANES_ON = REV.RC3 and os.environ.get("DRONECHIRP_LANES", "1") != "0"
LANE_POP = int(os.environ.get("DRONECHIRP_LANE_POP", "1600000"))
KEY_TOL = 0.02                 # mm: a key pad further than this from where the table has it refuses the table
GND_OUT = (0.9, 0.95, 0.85, 1.0)    # mm: a lane's ground via outside its signal via, tried in order (pairs.RV_AX first)
GND_ALONG = (0.0, 0.1, -0.1, 0.2, -0.2, 0.3, -0.3)   # mm along the run
GND_REACH = 1.0                # the rule: a ground via within 1.0 mm of each signal via (routes.RETURN_REACH)
GND_MIN = 0.8                  # ... and outside the fast via's antipad (gen/stitch.py), so the fills join it
PAD_KEEP = 0.75                # mm: a ground via's centre from another net's pad (routes.grid_return_vias' rule)
# (RC3_PLAN item 12) In3 kept whole under a lane's In2 runs ("in3_clear"): the fill under the leg and 3 widths beyond
# each edge (tools/launch_check.py --in2, as routes.revb_copper keeps it under the GNSS chains' In2 crossings), plus the
# fill's 0.2 mm clearance and an In3 track's half width (0.1), or a via's In3 antipad (0.225)
IN3_REACH = lambda w: w / 2 + 3 * w + 0.2 + 0.1
IN3_VIA_REACH = lambda w: w / 2 + 3 * w + 0.2 + 0.225


def active():
    """Is there a lane table to lay?  (gen/tune.py asks before it matches the lanes.)"""
    return LANES_ON and os.path.exists(LANES_FILE)


def _short(n):
    return n.split("/")[-1]


def _box_cells(g, box):
    x0, y0, x1, y1 = box
    i0, j0 = g.cell(min(x0, x1), min(y0, y1))
    i1, j1 = g.cell(max(x0, x1), max(y0, y1))
    i0, j0, i1, j1 = max(0, i0), max(0, j0), min(g.nx - 1, i1), min(g.ny - 1, j1)
    out = set()
    for j in range(j0, j1 + 1):
        out.update(range(j * g.nx + i0, j * g.nx + i1 + 1))
    return out


def _cross_windows(R, nets, boxes):
    """P29's band lifted on In2 and In3 inside `boxes` for `nets` only: their own zones (Router.zone_keep, which the
    fan-outs' searches obey) and Router.gnss_cross (which pairs.centre_keep reads).  The jack's disc stays."""
    zk = getattr(R, "zone_keep", None) or {}
    g = R.g
    win = set()
    for b in boxes:
        win |= _box_cells(g, b)
    win -= (getattr(R, "gnss_parts", None) or {}).get("jack", set())
    if not win:
        return 0
    cross = getattr(R, "gnss_cross", None)
    if cross is None:
        cross = R.gnss_cross = {}
    n = 0
    for net in nets:
        z = zk.get(net)
        if not z:
            continue
        keep2 = {L: (c - win if L in (1, 3) else c) for L, c in z[0].items()}
        n = max(n, sum(len(z[0][L]) - len(keep2[L]) for L in (1, 3) if L in z[0]))
        R.zone_keep[net] = (keep2, z[1])
        cross[net] = cross.get(net, set()) | win
    return n


def in4_patches(R, boxes):
    """(RC3_PLAN item 5) In4 GND fill over each box (board mm): the connector end's pairs get a plane on their far side
    where ground_fills' In4 (the zone, held IN4_BELT off the slots) does not reach.  A fill, not a router item."""
    import pcbnew
    n = 0
    for x0, y0, x1, y1 in boxes:
        R.zone("GND", pcbnew.In4_Cu, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], priority=0, clearance=0.2, min_width=0.2,
               item=False, name="GND In4 patch", connect="solid")
        n += 1
    return n


def in4_polys(R, polys):
    """(pod agent 24, 2026-12-16; DECISIONS 90dfe32) In4 GND fill over each polygon (plan mm), as in4_patches' boxes:
    S_REF_MON's north run on B has no In4 under it north of the cold slot (build/rc3/a24s/rc11/in4strip)."""
    import pcbnew
    for pts in polys:
        R.zone("GND", pcbnew.In4_Cu, [tuple(p) for p in pts], priority=0, clearance=0.2, min_width=0.2, item=False,
               name="GND In4 strip", connect="solid")
    return len(polys)


def in2_keepouts(R, polys):
    """(pod agent 24, 2026-12-16; the coordinator 14:1x) no In2 fill over each polygon (plan mm): a rule area (gen/routing.
    Router.void: fills kept out, tracks, vias and pads allowed).  s509 / s510 (fr5j) have an In2-In4 mode at 7.696 GHz,
    within 3 % of the clocks' second harmonic, driven 0.66 by SQ_P's via (42.4, 96.8): a U-shaped pocket where In3 has
    no fill between PLL_MUXOUT's In3 row, REF_SQIN_N's and the +3V3_RF pocket's vias, under C503 and the +3V3_RF rail,
    with no room for a ground via on the plan.  Without In2 GND over its south block the pocket is gone (cav_one, s509:
    no flag 3-12.5 GHz; SQ_P's In1-In2 |Z| at 11.25 GHz 72 ohm with via A).  In2 there is only the upper reference of
    PLL_MUXOUT's slow In3 row (build/rc3/a24s/rc11/in2keep)."""
    import pcbnew
    for pts in polys:
        R.void(pcbnew.In2_Cu, [tuple(p) for p in pts], name="In2 keep-out SQ_P pocket")
    return len(polys)


def in2_keepout_via(plan=None, xy=(40.5, 97.5), tol=0.05):
    """(pod agent 24, 2026-12-16; the coordinator 16:4x, DECISIONS: the In2 SQ_P keep-out never ships without via A) the
    plan's entry carrying a GND via within TOL mm of XY (plan mm; via A, a24_fr5k_fix's "GND SQ_P island stitch"), or None.
    The keep-out alone raises SQ_P's In1-In2 |Z| at 11.25 GHz 76.7 -> 109 ohm on s509 (with via A 69.5 ohm;
    build/rc3/a24s/rc11/in2void).  PLAN: gen's rc3_slow.json (routes.SLOW_FILE, the file lay_slow lays); the entry's net as
    lay_slow reads it (rec["net"], else the entry's name), less DRONECHIRP_SLOW_SKIP's nets."""
    plan = plan or os.path.join(HERE, "rc3_slow.json")
    if not os.path.exists(plan):
        return None
    skip = set(n for n in os.environ.get("DRONECHIRP_SLOW_SKIP", "").split(",") if n)
    for name, rec in json.load(open(plan)).get("nets", {}).items():
        nm = rec.get("net", name)
        if nm != "GND" or nm in skip:
            continue
        for r in rec.get("rows", []):
            if r and r[0] == "via" and math.hypot(r[2][0] - xy[0], r[2][1] - xy[1]) <= tol:
                return name
    return None


def in3_close(R, nets, w, step=0.25):
    """(RC3_PLAN item 12, for a lane laid after other copper) The In2 cells where an "in3_clear" lane's centreline would
    put a leg over another net's In3 track or a via's In3 antipad: squares round every such via and along every such
    track, as boxes for the corridor's "close".  GND's vias and tracks join In3's fill and are left out."""
    off = (w + 0.151) / 2
    rv, rt = IN3_VIA_REACH(w) + off, IN3_REACH(w) + off
    out = []
    for net, ids in R.by_net.items():
        if net in nets or _short(net) == "GND":
            continue
        for i in ids:
            it = R.items[i]
            if it.what == "dead" or not it.seg:
                continue
            if it.seg[0] == "via":
                x, y = it.seg[1], it.seg[2]
                out.append([x - rv, y - rv, x + rv, y + rv])
            elif it.seg[0] == 3:
                L, a, b, wt = it.seg
                ln = math.hypot(b[0] - a[0], b[1] - a[1])
                k = max(1, int(math.ceil(ln / step)))
                r = rt + wt / 2 - 0.1
                for j in range(k + 1):
                    x, y = a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k
                    out.append([x - r, y - r, x + r, y + r])
    return out


def in3_clear(R, nets, step=0.25):
    """(RC3_PLAN item 12) No In3 track and no other net's via under the lanes' In2 legs from here on (small squares
    along each segment, so a diagonal run keeps no more than it needs).  Returns the squares kept."""
    n = 0
    for net in nets:
        for i in R.by_net.get(net, []):
            it = R.items[i]
            if it.what == "dead" or not it.seg or it.seg[0] == "via" or it.seg[0] != 1:
                continue
            L, a, b, w = it.seg
            ln = math.hypot(b[0] - a[0], b[1] - a[1])
            k = max(1, int(math.ceil(ln / step)))
            for j in range(k + 1):
                x, y = a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k
                m, mv = IN3_REACH(w), IN3_VIA_REACH(w)
                R.keepout(x - m, y - m, x + m, y + m, [3], via=False)
                R.keepout(x - mv, y - mv, x + mv, y + mv, [], via=True)
                n += 1
    return n


def lane_gnd_vias(R, nets, vias_xy, reach=None, outs=None, gmin=None):
    """A ground via outside each signal via of each via pair, on the line through the two (GND_OUT mm out, GND_ALONG
    along the run), then routes.grid_return_vias for a via still without one within GND_REACH.  Returns (laid outside,
    laid by the ring search, signal vias left without)."""
    import routes as RS
    # (Pod layout agent 12, 2026-12-02: a lane's "gnd" table entry, {"reach": mm, "out": [mm, ...], "min": mm}, for S6's
    # P30 rule 2: RX0/RX1 each via with a ground via within 0.85 mm, the pair's two set symmetrically outside it)
    GND_REACH_, GND_OUT_, GND_MIN_ = reach or GND_REACH, outs or GND_OUT, gmin or GND_MIN
    g = R.g
    padb = RS._pad_buckets(R)

    def near_pad(px, py):
        for i in range(int(px) - 2, int(px) + 3):
            for j in range(int(py) - 2, int(py) + 3):
                for (x, y), hw, hh, n in padb.get((i, j), ()):
                    if n not in nets and math.hypot(max(0.0, abs(px - x) - hw), max(0.0, abs(py - y) - hh)) < PAD_KEEP:
                        return True
        return False

    def gnd_xy():
        return [(R.items[i].seg[1], R.items[i].seg[2]) for i in R.by_net.get("GND", [])
                if R.items[i].what == "via" and R.items[i].seg]

    def served(x, y, gxy):
        return any(math.hypot(x - a, y - b) <= GND_REACH_ for a, b in gxy)
    out = 0
    gxy = gnd_xy()
    for vp, vn, u in vias_xy:
        for a, b in ((vp, vn), (vn, vp)):
            if served(a[0], a[1], gxy):
                continue
            d = math.hypot(a[0] - b[0], a[1] - b[1]) or 1.0
            ox, oy = (a[0] - b[0]) / d, (a[1] - b[1]) / d
            done = False
            for r in GND_OUT_:
                for t in GND_ALONG:
                    kk = g.k(a[0] + ox * r + u[0] * t, a[1] + oy * r + u[1] * t)
                    if not 0 <= kk < g.n:
                        continue
                    px, py = g.pos(kk)
                    dd = math.hypot(px - a[0], py - a[1])
                    if dd > GND_REACH_ or dd < GND_MIN_ or g.novia[kk] or near_pad(px, py) or \
                            any(g.g[(L, "via")][kk] for L in range(RR.NL)) or any(g.keep[L][kk] for L in range(RR.NL)):
                        continue
                    R.via("GND", px, py)
                    gxy.append((px, py))
                    out += 1
                    done = True
                    break
                if done:
                    break
    ring = sum(RS.grid_return_vias(R, n) for n in nets)
    gxy = gnd_xy()
    left = sum(1 for n in nets for i in R.by_net.get(n, []) if R.items[i].what == "via" and R.items[i].seg
               and not served(R.items[i].seg[1], R.items[i].seg[2], gxy))
    return out, ring, left


def _lane_server(R, pads, d):
    """(dev) DRONECHIRP_LANES_SERVER=<dir>: wait at the lane pass; each <dir>/NAME.json (a lane table) forks a copy
    that reloads gen/pairs.py and gen/lanes.py and lays that table on the planned copper, its log in <dir>/NAME.log
    with every laid track and via listed ("LANE ITEM ..."); "_save": true in the table saves the board as
    <dir>/NAME.kicad_pcb.  <dir>/stop ends it."""
    import glob, importlib, signal, traceback
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "parked"), "w") as f:
        f.write("%d\n" % os.getpid())
    print("router: lane server parked before the lane pass; tables in %s" % d, flush=True)
    signal.signal(signal.SIGCHLD, signal.SIG_DFL)
    while not os.path.exists(os.path.join(d, "stop")):
        for req in sorted(glob.glob(os.path.join(d, "*.json"))):
            name = os.path.basename(req)[:-5]
            if os.path.exists(os.path.join(d, name + ".log")):
                continue
            sys.stdout.flush(); sys.stderr.flush()
            pid = os.fork()
            if pid == 0:
                try:
                    fd = os.open(os.path.join(d, name + ".log"), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
                    os.dup2(fd, 1); os.dup2(fd, 2)
                    import pairs as PR
                    importlib.reload(PR)
                    me = importlib.reload(sys.modules[__name__])
                    n0 = len(R.items)
                    me.planned_lanes(R, pads, table=req, serving=True)
                    for it in R.items[n0:]:
                        if it.seg and it.what != "dead":
                            if it.seg[0] == "via":
                                print("LANE ITEM %s via (%.3f, %.3f)" % (_short(it.net), it.seg[1], it.seg[2]))
                            else:
                                L, a, b, w = it.seg
                                print("LANE ITEM %s %s (%.3f, %.3f)-(%.3f, %.3f) w %.2f" % (
                                    _short(it.net), RR.LAYERS[L], a[0], a[1], b[0], b[1], w))
                    sys.stdout.flush()
                    if json.load(open(req)).get("_save"):
                        R.board.Save(os.path.join(d, name + ".kicad_pcb"))
                        print("LANE BOARD %s" % os.path.join(d, name + ".kicad_pcb"))
                    print("LANE DONE")
                except BaseException:
                    traceback.print_exc()
                finally:
                    sys.stdout.flush(); sys.stderr.flush()
                    os._exit(0)
            print("router: lane trial %s forked (pid %d)" % (name, pid), flush=True)
        try:
            while os.waitpid(-1, os.WNOHANG)[0] > 0:
                pass
        except ChildProcessError:
            pass
        time.sleep(1)
    print("router: lane server stopped (%s/stop)" % d, flush=True)
    os._exit(0)


def _join_ends(R, nets, n0, tol):
    """(agent 23f) planned_lanes' "join_ends": moves each loose end of the lane's own tracks (items from n0) onto the
    nearest loose end of an earlier track of its net and layer within tol mm; returns a note per move."""
    import pcbnew

    def sd(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = dx * dx + dy * dy
        u = 0.0 if n == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n))
        return math.hypot(p[0] - a[0] - u * dx, p[1] - a[1] - u * dy)

    notes = []
    for net in nets:
        ids = [i for i in R.by_net.get(net, []) if R.items[i].what == "track" and R.items[i].seg
               and R.items[i].obj is not None]
        vias = [R.items[i].seg for i in R.by_net.get(net, []) if R.items[i].what != "dead" and R.items[i].seg
                and R.items[i].seg[0] == "via"]
        pads = [pd for fp in R.board.GetFootprints() for pd in fp.Pads() if pd.GetNetname() == net]

        def loose(i, p):
            L = R.items[i].seg[0]
            for j in ids:
                Lj, aj, bj, _w = R.items[j].seg
                if j == i or Lj != L:
                    continue
                if sd(p, aj, bj) < 1e-3:                 # (another track's end, or a T on it)
                    return False
            if any(math.hypot(v[1] - p[0], v[2] - p[1]) < v[3] / 2 for v in vias):
                return False
            q = R.P(*p)
            return not any(pd.IsOnLayer(R.board.GetLayerID(RR.LAYERS[L])) and pd.HitTest(q) for pd in pads)

        old = [(i, w, R.items[i].seg[1 + w]) for i in ids if i < n0 for w in (0, 1)]
        old = [(i, w, p) for i, w, p in old if loose(i, p)]
        for i in [i for i in ids if i >= n0]:
            for w in (0, 1):
                L, a, b, wd = R.items[i].seg
                p = (a, b)[w]
                if not loose(i, p):
                    continue
                c = [(math.hypot(e[0] - p[0], e[1] - p[1]), e) for j, _w2, e in old
                     if R.items[j].seg[0] == L and 1e-3 <= math.hypot(e[0] - p[0], e[1] - p[1]) <= tol]
                if not c:
                    continue
                d, e = min(c)
                it = R.items[i]
                na, nb = (e, b) if w == 0 else (a, e)
                R.g.sub(it.stamp)
                shape = ("seg", na[0], na[1], nb[0], nb[1], wd / 2)
                it.stamp = R.g.obstacle(shape, [L], RR.CLEAR)
                R.g.add(it.stamp)
                it.cells = {L: set(R.g.shape_cells(shape, 0.0))}
                it.inner = it.cells
                it.shape, it.seg = shape, (L, na, nb, wd)
                (it.obj.SetStart if w == 0 else it.obj.SetEnd)(R.P(*e))
                if hasattr(R, "_seg_at"):                 # (TRACK_NOSTACK's index of the stamped tracks)
                    for k_ in [k_ for k_, v_ in R._seg_at.items() if v_ == i]:
                        del R._seg_at[k_]
                    if os.environ.get("DRONECHIRP_TRACK_NOSTACK_NM") == "1":
                        pa, pb = R.P(*na), R.P(*nb)
                        k_ = (net, L, tuple(sorted(((pa.x, pa.y), (pb.x, pb.y)))), pcbnew.FromMM(wd))
                    else:
                        k_ = (net, L, tuple(sorted(((round(na[0], 3), round(na[1], 3)),
                                                    (round(nb[0], 3), round(nb[1], 3))))), round(wd, 3))
                    R._seg_at[k_] = i
                notes.append("%s %s (%.4f, %.4f) -> (%.4f, %.4f) %.4f mm" % (
                    _short(net), RR.LAYERS[L], p[0], p[1], e[0], e[1], d))
    return notes


def planned_lanes(R, pads, table=None, serving=False, stage=None):
    """Lay the table's lanes (gen/rc3_lanes.json, or `table`).  Returns (laid, [refused names]).
    stage (Pod layout agent 13): only the lanes whose "stage" key is this ("rails": laid by gen/routes.autoroute right
    after the rails, so the rails are routed before them; None: the plan's lanes, before every fan-out)."""
    if os.environ.get("DRONECHIRP_LANES_SERVER") and table is None and LANES_ON and stage is None:
        _lane_server(R, pads, os.environ["DRONECHIRP_LANES_SERVER"])
    table = table or LANES_FILE
    if not LANES_ON or not os.path.exists(table):
        return 0, []
    import pairs as PR
    import routes as RS
    spec = json.load(open(table))
    tname = os.path.basename(table)
    # (pod agent 24, 2026-12-11, RC3 netlist revision 10 on either line) a table's variant rows take the place of its
    # rows of the same name: "q501_9f" when Q501 stands at placement 9f's site (agent 23's lanes planned round it),
    # "r10" when the netlist has revision 10's UBLOX jack J703 (the lanes re-planned round the splitters)
    # (pod agent 24, 2026-12-16; the coordinator's ruling on fr5's CLK_Q2 drift) "pin" (DRONECHIRP_LANE_PIN=1, after
    # the others): lanes whose route other copper used to hold, with boxes that hold it themselves (off: as before)
    for key, on in (("q501_9f", pads.xy.get(("Q501", "2"), (99.0, 0.0))[0] < 65.0), ("r10", ("J703", "1") in pads.xy),
                    ("pin", os.environ.get("DRONECHIRP_LANE_PIN", "") == "1")):
        var = spec.get(key)
        if var and on:
            spec["lanes"] = [var.get(l["name"], l) for l in spec["lanes"]]
            print("copper: %s's %s lanes %s" % (tname, key, " ".join(sorted(k for k in var if not k.startswith("_")))),
                  flush=True)
    off = []
    for k, xy in spec.get("key", {}).items():
        rp = tuple(k.split(".", 1))
        if rp not in pads.xy:
            off.append("%s (no such pad)" % k)
        elif math.hypot(pads.xy[rp][0] - xy[0], pads.xy[rp][1] - xy[1]) > KEY_TOL:
            off.append("%s (%+.2f, %+.2f)" % (k, pads.xy[rp][0] - xy[0], pads.xy[rp][1] - xy[1]))
    if off:
        print("copper: PLANNED LANES NOT LAID: %s not where %s's key stands them (LANE REFUSED x %d)" % (
            ", ".join(off), tname, len(spec["lanes"])), flush=True)
        return 0, [l["name"] for l in spec["lanes"]]
    if stage is not None and not any(l.get("stage") == stage for l in spec["lanes"]):
        return 0, []
    if spec.get("in4") and stage is None:
        print("copper: %d In4 GND patches (%s)" % (in4_patches(R, spec["in4"]), tname), flush=True)
    # (pod agent 24, 2026-12-16; DECISIONS 90dfe32) DRONECHIRP_IN4_STRIP=1: rc3_lanes.json's "in4_polys" too
    if spec.get("in4_polys") and stage is None and os.environ.get("DRONECHIRP_IN4_STRIP") == "1":
        print("copper: %d In4 GND strips (%s)" % (in4_polys(R, spec["in4_polys"]), tname), flush=True)
    # (pod agent 24, 2026-12-16; the coordinator 14:1x) DRONECHIRP_IN2_KEEPOUT_SQP=1: rc3_lanes.json's "in2_keepouts"
    # (the coordinator 16:4x, DECISIONS) only if the plan carries via A (in2_keepout_via); otherwise skipped, said so
    if spec.get("in2_keepouts") and stage is None and os.environ.get("DRONECHIRP_IN2_KEEPOUT_SQP") == "1":
        via_a = in2_keepout_via()
        if via_a:
            print("copper: %d In2 fill keep-outs (%s; via A in the plan: %s)" % (in2_keepouts(R, spec["in2_keepouts"]), tname,
                                                                                via_a), flush=True)
        else:
            print("copper: In2 fill keep-outs SKIPPED (%s): the plan (%s) has no GND via within 0.05 mm of (40.5, 97.5) "
                  "(via A); the keep-out never ships without it (DECISIONS)" % (tname, os.path.join(HERE, "rc3_slow.json")),
                  flush=True)
    full = {}
    for n in R.by_net:
        full.setdefault(_short(n), n)
    only = set(x for x in os.environ.get("DRONECHIRP_LANES_ONLY", "").split(",") if x)
    w_table = {int(k): float(v) for k, v in spec.get("w_layers", {}).items()}
    laid, refused = 0, []
    t00 = time.time()
    for lane in spec["lanes"]:
        name = lane["name"]
        if only and name not in only:
            continue
        if lane.get("stage") != stage:
            continue
        if lane.get("skip"):
            print("   lane %s: skipped (%s)" % (name, lane["skip"]), flush=True)
            continue
        layers = tuple(int(L) for L in lane["layers"])
        cost = {int(k): float(v) for k, v in lane.get("cost", {}).items()} or None
        boxes = {int(k): [tuple(b) for b in v] for k, v in lane.get("corridor", {}).items()}
        if lane.get("close"):
            boxes["close"] = {int(k): [tuple(b) for b in v] for k, v in lane["close"].items()}
        if lane.get("in3_clear") and 1 in layers:
            boxes.setdefault("close", {}).setdefault(1, [])
            boxes["close"][1] += [tuple(b) for b in in3_close(R, (P_, N_), dict(w_table, **{int(k): float(v) for k, v in
                                                                         lane.get("w_layers", {}).items()}).get(1, 0.2))]
        nets = [full.get(x) for x in lane["pair"]]
        if None in nets:
            refused.append(name)
            print("   LANE REFUSED %s: no net %s on this board" % (name, " / ".join(lane["pair"])), flush=True)
            continue
        P_, N_ = nets
        if not (R.unrouted(P_) and R.unrouted(N_)):
            print("   lane %s: %s whole already (planned copper)" % (name, " and ".join(
                _short(x) for x in nets if not R.unrouted(x))), flush=True)
            continue
        t, n0, f0 = time.time(), len(R.items), len(R.failed)
        zk0 = {n: (getattr(R, "zone_keep", None) or {}).get(n) for n in nets}
        lifted = _cross_windows(R, nets, lane["cross"]) if lane.get("cross") else 0
        w_layers = dict(w_table)
        w_layers.update({int(k): float(v) for k, v in lane.get("w_layers", {}).items()})
        PR.DEBUG = bool(lane.get("debug"))       # (a trial's "debug": true: the coupled router's own log)
        if lane.get("diag") and serving:         # (a lane-server trial: where this lane's centre may run, by layer)
            kd0 = PR.centre_keep(R, (P_, N_))
            kd1 = PR.corridor_keep(R.g, kd0, boxes, [], [], layers)
            for L in layers:
                pg = R.g.g[(L, "pair")]
                with open("%s.%s.L%d.bin" % (table[:-5], name, L), "wb") as f_:
                    f_.write(bytes(1 if (kd1[L][k] or pg[k]) else 0 for k in range(R.g.n)))
            with open("%s.%s.vias.bin" % (table[:-5], name), "wb") as f_:
                f_.write(bytes(1 if (R.g.novia[k] or any(R.g.g[(LL, "via")][k] for LL in range(RR.NL))) else 0
                               for k in range(R.g.n)))
            print("   lane %s: diag masks written (%d x %d)" % (name, R.g.nx, R.g.ny), flush=True)
        res = PR.route_coupled(R, P_, N_, layers=layers, layer_cost=cost, max_pop=int(lane.get("pop", LANE_POP)),
                               tries=lane.get("tries"), w_layers=w_layers, corridor=boxes,
                               fan_via=bool(lane.get("fan_via", False)),
                               end_grow=tuple(lane.get("end_grow", (0.0,))))
        R.failed = R.failed[:f0]
        if not res["ok"]:
            R.rip(P_)
            R.rip(N_)
            for n in nets:                         # (the old flow routes it under the whole band again)
                if zk0[n] is not None:
                    R.zone_keep[n] = zk0[n]
                (getattr(R, "gnss_cross", None) or {}).pop(n, None)
            refused.append(name)
            print("   LANE REFUSED %s (%s / %s): %s (%.0f s)" % (name, lane["pair"][0], lane["pair"][1],
                                                              res["why"][:600], time.time() - t), flush=True)
            continue
        # (agent 23f, 2026-12-17) "ghost_vias": [[x, y], ...]: the via bans a lane's search leaves where it laid and
        # ripped trial vias (routing.Router._kill clears a via's ban only after freeze_vias()), set here on purpose for
        # a pin row whose search no longer lays them, so all that is planned after the lane (rc3_slow's rows, the
        # passives' fan-out) sees the grid it was planned on.  Same disc as Router.via's ban.  Inert without the field.
        if lane.get("ghost_vias"):
            import routing as _RT
            for gx, gy in lane["ghost_vias"]:
                R._novia(gx, gy, _RT.VIA[1] / 2 + _RT.VIA[1] / 2 + 0.25)
            print("   lane %s: %d ghost via bans (the planned search's ripped trial vias)" % (name, len(lane["ghost_vias"])), flush=True)
        gk = lane.get("gnd", {})
        gv = lane_gnd_vias(R, (P_, N_), res.get("vias_xy", []), gk.get("reach"), gk.get("out"), gk.get("min")) \
            if lane.get("gnd_vias", True) else (0, 0, 0)
        R.coupled_nets = getattr(R, "coupled_nets", set()) | {P_, N_}
        if lane.get("in3_clear") or lane.get("in3_keep"):
            in3_clear(R, (P_, N_))
        for L, bxs in lane.get("reserve", {}).items():     # (room kept for the lane match's trombone, gen/tune.py)
            for x0, y0, x1, y1 in bxs:
                R.keepout(x0, y0, x1, y1, [int(L)], via=True)
                # (pod agent 24, 2026-12-11) for gen/rework.py: SRC's copper in a re-routed lane's reserve goes
                R.lane_reserves = getattr(R, "lane_reserves", []) + [(name, tuple(lane["pair"]), int(L), (x0, y0, x1, y1))]
        if lane.get("fixed", True):
            for it in R.items[n0:]:
                if it.net in nets and it.routed:
                    it.routed = False              # fixed copper from here on
        (lpo, lpi, lpv), (lno, lni, lnv) = res["legs"]
        by_l = {}
        for it in R.items[n0:]:
            if it.net == P_ and it.seg and it.seg[0] != "via" and it.what != "dead":
                L, a, b, w = it.seg
                by_l[L] = by_l.get(L, 0.0) + math.hypot(b[0] - a[0], b[1] - a[1])
        print("   lane %s: coupled %s / %s: centreline %.1f mm (%s), %d via pairs%s, fan-outs %s; legs %.1f+%.1f / "
              "%.1f+%.1f mm (outer+inner); ground vias %d outside, %d by the ring, %d signal vias without%s (%.0f s)" % (
                  name, lane["pair"][0], lane["pair"][1], res["centre"],
                  ", ".join("%s %.1f" % (RR.LAYERS[L], v) for L, v in sorted(by_l.items())), res["vias"],
                  (" at " + " ".join("(%.2f, %.2f)" % ((v[0][0] + v[1][0]) / 2, (v[0][1] + v[1][1]) / 2)
                                     for v in res.get("vias_xy", []))) if res["vias"] else "",
                  " ".join(res["fan"]), lpo, lpi, lno, lni, gv[0], gv[1], gv[2],
                  "; P29 window %d cells" % lifted if lifted else "", time.time() - t), flush=True)
        # (agent 23f, 2026-12-17; the coordinator: fr5n's R720/R721 ground-via loss) "join_ends": mm.  A lane's fan-out
        # starts from a grid cell on a planned stub, not on the stub's end (LOOP0 at U712: P's diagonal from (18.50,
        # 75.20), the leg tie's end (18.48, 75.2862), 0.088 mm off; N's run 0.024 mm off): the copper overlaps, so KiCad
        # sees it joined, but tidy.snap_ends later moves whichever loose end comes first in the board's UUID order (fr5n
        # tilted P's planned stub 0.086 mm toward R720/R721's ground vias, which refill's drcfix then took out).  Here,
        # once the lane is laid and logged, each loose end of the lane's own copper within join_ends mm of a loose end
        # of its net's earlier copper on that layer is moved onto it (the planned end stays: fr5m's finished geometry),
        # board track and router item alike (re-stamped in place: no item, and no UUID, is added).  Inert without it.
        if lane.get("join_ends"):
            nj = _join_ends(R, nets, n0, float(lane["join_ends"]))
            print("   lane %s: %d fan-out end(s) joined onto planned ends (join_ends): %s" % (
                name, len(nj), "; ".join(nj) or "none"), flush=True)
        laid += 1
    print("copper: %d planned lanes laid, %d refused%s (%s, %.0f s)" % (
        laid, len(refused), (": " + " ".join(refused)) if refused else "", tname, time.time() - t00), flush=True)
    if os.environ.get("DRONECHIRP_LANES_STOP") and not serving:    # (dev: a lane trial ends here, its board saved)
        R.board.Save(os.environ["DRONECHIRP_LANES_STOP"])
        print("router: DRONECHIRP_LANES_STOP: board saved after the lane pass -> %s" %
              os.environ["DRONECHIRP_LANES_STOP"], flush=True)
        os._exit(0)
    return laid, refused
