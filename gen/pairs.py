"""Coupled differential pairs (pod fix agent 3, 2026-11-26): P29's "every fast lane routed as a coupled, delay-matched
pair" (docs/SIMULATION_PLAN.md 5).  The old way (gen/routes.py's pair pass: the first leg alone, the second held to a
band beside it) let the second leg be walled in at its own end pad by the first, so the legs parted (TX0 51 mm, TX1
43 mm in the final rework's first runs).

route_coupled(R, P, N) lays a pair as one corridor:
  1. the ends: the two nets' pieces in two clusters (end A, end B); at each end an anchor per leg, the piece's point
     nearest the other end (a pad, a planned stub's free end, an escape via);
  2. fan-out fields: from each anchor's piece, the cost of reaching each cell nearby as a single leg (a small
     Dijkstra in the leg's class, its own net lifted, its partner's copper in place);
  3. the centreline: an A* in the router's "pair" class (router.CLASSES: (2w + gap) / 2 and a margin, so both legs fit
     wherever the centre may go), with the direction in the state.  Turns are 45 degrees and every segment is at
     least 3 cells, so each leg's mitred corners stay inside the corridor; a layer change is a pair of vias side by
     side across the line (0.4 mm either side, 0.42 on a diagonal) with 6 cells straight after it.  Which leg runs on
     which side is fixed at the start and checked at the goal (a pair twisted between its ends cannot be laid coupled:
     its fan-outs would cross; it is reported, the caller falls back);
  4. the legs: the centreline offset by +-(w + gap) / 2 with mitred corners, jogged out to their vias at each layer
     change;
  5. the fan-outs: each leg's two ends joined to its anchors' pieces by short single-leg routes, then any other piece
     of the net (a termination beside the end) by the router's own route_net.
The centreline obeys the nets' own keep-out zones (Router.zone_keep, gen/routes.gnss_keepouts, P29), widened by a
leg's offset; on In2/In3 it may cross a GNSS band only along a channel (Router.gnss_parts["chan_ext"]).

Portable (the ECP5 board's router is the same family): it needs router.Grid (cells, keep, novia and the classes "pair",
"via", "mid", "thin") and a Router with items, by_net, groups(), lift()/drop(), track(), via(), rip(), fit_cells(),
own_via_guard()/restore_novia(), lay(), route_net(); the zones are optional.

Planned lanes (Pod layout agent 9's lanes helper, 2026-12-01; docs/RC3_PLAN.md D5; ported back from DroneChirp-ECP5's
gen/pairs.py, Layout agent 11): route_coupled's corridor=, w_layers= and fan_via=, used by gen/lanes.py only.
  corridor   {router layer: [(x0, y0, x1, y1), ...]}: the centreline stays inside these boxes (corridor_keep), and
             BRIDGE_IN from every slot piece's side;
  w_layers   {router layer: leg width}: the inner legs 0.15 mm beside the outer 0.20 (wl(), offl());
  fan_via    False: a leg's fan-out takes no via of its own, so every layer change is the centreline's via pair;
  a lane's "cross" windows reach centre_keep through Router.gnss_cross (gen/lanes.py sets it).
Without them every search is what it was (RC2.1's rework path).
"""
import heapq
import math
import os
import time
from array import array

import router as RR

W = 0.20                       # the legs (sim/rf_lines.DIFF_W)
GAP = 0.151                    # the gap (rf_lines.DIFF_GAP 0.15, and 1 um so nm rounding never makes 0.1499)
OFF = (W + GAP) / 2.0          # a leg's centre from the pair's centreline
# (RC3 lanes) per-layer leg widths, set for one route_coupled call (w_layers=) and cleared after it: the inner legs
# 0.15 / 0.15 (95 ohm on In2/In3, sim/em_lib/stacks.py's pour table) beside the outer 0.20 / 0.15; a layer not named
# takes W.  The "pair" class (0.29) is the wide pair's, so a narrow pair keeps 0.025 mm more than it needs.
W_L = {}


def wl(L):
    return W_L.get(L, W)


def offl(L):
    """A leg's centre from the centreline on router layer L."""
    return (wl(L) + GAP) / 2.0


VIA_AX = 4                     # cells: a pair via's centre from the centreline on an axis run (0.40 mm; 0.8 pitch)
VIA_DG = 3                     # ... on a diagonal run, (3, 3) cells (0.42 mm)
RV_AX = 9                      # cells: a pair via's ground via outside it (0.9 mm: outside the fast via's 0.8/0.9 mm
#                                antipads by its pad, gen/stitch.py, so the fills join it; routes.grid_return_vias' ring)
RV_DG = 6                      # ... diagonal runs, (6, 6) cells (0.85 mm)
TURN_MIN = 3                   # cells straight after every turn (1 was tried: worse paths on the synthetic board;
#                                _offset still mitres across two turns whose inner offset would reverse)
START_RUN = 3                  # cells straight at the start (its direction sets the polarity)
VIA_PRE = 3                    # cells straight on the old layer before a layer change (each leg's jog to its via)
VIA_RUN = 6                    # cells straight after a layer change (the next via of each net 0.6 mm or more away)
TURN_COST = 2.0
VIA_COST = 60.0                # a pair of vias: half as dear again as one (router.VIA_COST 40)
END_GROW = (0.0, 2.0, 4.5)     # mm added to an end's radius for its centre cells, a try at a time (walled-in ends)
SOFT_COST = 4.0                # a cell through copper that may be ripped up (route_coupled's rip_ok), on top of its 1
DEAR_SOFT = 2                  # (2026-12-10) a Grid.dear cell: twice a soft cell (router.DEAR_MULT's like)
SOFT_VIA = 40.0                # ... a pair via's site there
TRIES = 5                      # route_coupled's tries, each keeping the centre further from an end whose fan-outs failed
HEUR_W = float(os.environ.get("DRONECHIRP_COUPLED_HEUR", "1.35"))   # the heuristic's weight (1: optimal A*; more is
#                              faster and a little longer: a 50 mm pair through soft walls ran out of 1.6 M steps at 1)
FAN_VIA = 4.0                  # mm: a fan-out's own via (router.VIA_COST's 40 cells)
FAN_MAX = 8.0                  # mm: the four fan-outs together may exceed the coupled run only up to this
FAN_W = 1.0                    # a leg's fan-out mm against a centreline mm (which carries both legs)
DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
KEEP_GROW = 0.21               # mm: the keep-outs grown for the centreline (a leg's centre is OFF from it)
BRIDGE_IN = 1.2                # mm: a planned lane's centre from a slot piece's side, where it crosses a bridge
#                                (corridor_keep; the ECP5's: In1, the bridge's one plane, ends 0.3 mm inside the edge,
#                                and the pair wants three gaps of plane beyond its outer leg)
DEBUG = os.environ.get("DRONECHIRP_COUPLED_DEBUG", "0") == "1"
TRACE2 = [0] if os.environ.get("DRONECHIRP_COUPLED_TRACE2") else None
assert abs(RR.CLASSES["pair"] - (OFF + W / 2 + 0.0145)) < 0.002, "router.CLASSES['pair'] must fit both legs"


def _log(msg):
    if DEBUG:
        print("      coupled: " + msg, flush=True)


# ---- geometry helpers -------------------------------------------------------------------------------------------
def _cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def _side(u, s, tol=0.3):
    """+1 / -1: which side of the travel direction u the P end of s = aP - aN lies; 0 when they are nearly in line
    (a leg would have to pass its partner's end: neither polarity is taken there)."""
    nu, ns = math.hypot(*u), math.hypot(*s)
    if ns < 1e-6:
        return 0
    c = _cross(u, s) / (nu * ns)
    return 0 if abs(c) < tol else (1 if c > 0 else -1)


def _offset(pts, d):
    """The polyline pts offset by d to its left (n = (-uy, ux)), mitred; where two corners are so close that the
    offset segment between them would run backwards (the inside of a turn made of two 45 degree steps), the two
    mitres become one, at the crossing of the offset lines either side."""
    out = _offset_raw(pts, d)
    segs = [((b[0] - a[0]), (b[1] - a[1])) for a, b in zip(pts, pts[1:])]
    changed = True
    while changed and len(out) > 2:
        changed = False
        for i in range(1, len(out) - 2):
            a, b = out[i], out[i + 1]
            u = segs[i]
            if (b[0] - a[0]) * u[0] + (b[1] - a[1]) * u[1] <= 1e-9:
                # the lines through out[i-1]->out[i] and out[i+1]->out[i+2]: their crossing replaces both
                p0, p1, q0, q1 = out[i - 1], out[i], out[i + 1], out[i + 2]
                r = (p1[0] - p0[0], p1[1] - p0[1])
                s_ = (q1[0] - q0[0], q1[1] - q0[1])
                den = _cross(r, s_)
                if abs(den) < 1e-12:
                    continue
                t = _cross((q0[0] - p0[0], q0[1] - p0[1]), s_) / den
                x = (p0[0] + t * r[0], p0[1] + t * r[1])
                out[i:i + 2] = [x]
                segs[i - 1:i + 2] = [segs[i - 1], segs[i + 1]] if i + 1 < len(segs) else [segs[i - 1]]
                changed = True
                break
    return out


def _offset_raw(pts, d):
    segs = []
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        segs.append(((b[0] - a[0]) / L, (b[1] - a[1]) / L))
    out = []
    for i, p in enumerate(pts):
        if i == 0:
            u = segs[0]
            n = (-u[1], u[0])
            out.append((p[0] + d * n[0], p[1] + d * n[1]))
        elif i == len(pts) - 1:
            u = segs[-1]
            n = (-u[1], u[0])
            out.append((p[0] + d * n[0], p[1] + d * n[1]))
        else:
            u0, u1 = segs[i - 1], segs[i]
            n0, n1 = (-u0[1], u0[0]), (-u1[1], u1[0])
            k = 1.0 + n0[0] * n1[0] + n0[1] * n1[1]
            out.append((p[0] + d * (n0[0] + n1[0]) / k, p[1] + d * (n0[1] + n1[1]) / k))
    return out


def _simplify(pts):
    out = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) < 1e-9:
            continue
        if len(out) >= 2:
            a, b = out[-2], out[-1]
            if abs(_cross((b[0] - a[0], b[1] - a[1]), (p[0] - b[0], p[1] - b[1]))) < 1e-9 and \
                    (b[0] - a[0]) * (p[0] - b[0]) + (b[1] - a[1]) * (p[1] - b[1]) > 0:
                out[-1] = p
                continue
        out.append(p)
    return out


def _dilate(g, cells, r):
    """bytearray of the cells within r of any of `cells` (only the border cells are grown)."""
    out = bytearray(g.n)
    nx, ny = g.nx, g.ny
    m = int(math.ceil(r / RR.PITCH))
    offs = [(di, dj) for di in range(-m, m + 1) for dj in range(-m, m + 1)
            if (di * di + dj * dj) * RR.PITCH * RR.PITCH <= r * r + 1e-9]
    cs = cells if isinstance(cells, (set, frozenset)) else set(cells)
    for k in cs:
        out[k] = 1
    for k in cs:
        if (k + 1 in cs and k - 1 in cs and k + nx in cs and k - nx in cs):
            continue
        i, j = k % nx, k // nx
        for di, dj in offs:
            ii, jj = i + di, j + dj
            if 0 <= ii < nx and 0 <= jj < ny:
                out[jj * nx + ii] = 1
    return out


def _bytes_cells(arr):
    return {k for k, v in enumerate(arr) if v}


_KD_CACHE = {}


def centre_keep(R, nets):
    """{L: bytearray}: where the pair's centreline may not go: the grid's keep-outs and the nets' own zones, grown by a
    leg's offset (KEEP_GROW); on In2/In3 a GNSS band's crossing channels stay open (gnss_parts['chan_ext'])."""
    g = R.g
    zk = getattr(R, "zone_keep", {}) or {}
    zones = [zk.get(n) for n in nets if zk.get(n)]
    key = (id(zones[0][0]) if zones else None, sum(sum(g.keep[L][::97]) for L in range(RR.NL)))
    # (RC3 lanes) a lane's crossing windows (gen/lanes.py, Router.gnss_cross[net]): cells where the inner layers' band
    # is lifted for these nets; the jack's disc stays
    win = set()
    for n in nets:
        win |= (getattr(R, "gnss_cross", None) or {}).get(n, set())
    if win:
        key += (len(win), sum(win))
    if key in _KD_CACHE:
        return _KD_CACHE[key]
    t0 = time.time()
    out = {}
    parts = getattr(R, "gnss_parts", None)
    for L in range(RR.NL):
        base = _bytes_cells(g.keep[L])
        kd = _dilate(g, base, KEEP_GROW) if base else bytearray(g.n)
        if zones:
            if L in (0, 2) or parts is None:
                zc = set()
                for z in zones:
                    zc |= z[0].get(L, set())
                if zc:
                    zd = _dilate(g, zc, KEEP_GROW)
                    kd = bytearray(a | b for a, b in zip(kd, zd))
            else:
                inner = _dilate(g, (parts["inner"] - win) if win else parts["inner"], KEEP_GROW)
                for k in parts["chan_ext"]:
                    inner[k] = 0
                jack = _dilate(g, parts["jack"], KEEP_GROW)
                kd = bytearray(a | b | c for a, b, c in zip(kd, inner, jack))
        out[L] = kd
    _KD_CACHE.clear()
    _KD_CACHE[key] = out
    _log("centre keep-outs built in %.1f s" % (time.time() - t0))
    return out


def _gbox(g, x0, y0, x1, y1):
    """The cell box (i0, j0, i1, j1) of a board-mm box, inside the grid (i1 < i0 when it lies outside)."""
    i0, j0 = g.cell(min(x0, x1), min(y0, y1))
    i1, j1 = g.cell(max(x0, x1), max(y0, y1))
    return max(0, i0), max(0, j0), min(g.nx - 1, i1), min(g.ny - 1, j1)


def corridor_keep(g, kd, corridor, ends, rads, layers=(), bridge_in=BRIDGE_IN):
    """(Planned lanes; from DroneChirp-ECP5's gen/pairs.py, Layout agent 11, 2026-12-01.)  kd with every cell outside
    a lane closed to the centreline.  corridor: {router layer: [(x0, y0, x1, y1), ...]} in board mm, the boxes the
    pair's centre may run in on that layer; a layer not named is closed.  The squares round the pair's two ends (where
    its fan-outs start; `ends` their middles, `rads` their radii) stay as kd has them on every one of the pair's
    `layers`, so the fan-outs at a pin are the pair router's own.  And the centre stays bridge_in from every slot
    piece's side (a bridge's one plane is In1, which ends short of the bridge's edge).  corridor["close"]: {router
    layer: [boxes]} shut to the centre even inside the end squares (a lane's "close": where its via pair must not stand)."""
    nx = g.nx
    strips = []
    if bridge_in:
        try:
            import outline as _O
            for (x0, y0, x1, y1) in _O.SLOTS:
                strips += [(x0 - bridge_in, y0 - 0.3, x0, y1 + 0.3), (x1, y0 - 0.3, x1 + bridge_in, y1 + 0.3)]
        except ImportError:
            pass
    out = {}
    for L in kd:
        m = bytearray(b"\x01") * g.n
        boxes = [tuple(b) for b in corridor.get(L, corridor.get(str(L), ()))]
        if boxes or L in layers:
            boxes += [(mx - r, my - r, mx + r, my + r) for (mx, my), r in zip(ends, rads)]
        for x0, y0, x1, y1 in boxes:
            i0, j0, i1, j1 = _gbox(g, x0, y0, x1, y1)
            if i1 < i0:
                continue
            z = bytes(i1 - i0 + 1)
            for j in range(j0, j1 + 1):
                m[j * nx + i0:j * nx + i1 + 1] = z
        for x0, y0, x1, y1 in strips + [tuple(b) for b in corridor.get("close", {}).get(L, ())]:
            i0, j0, i1, j1 = _gbox(g, x0, y0, x1, y1)
            if i1 < i0:
                continue
            one = b"\x01" * (i1 - i0 + 1)
            for j in range(j0, j1 + 1):
                m[j * nx + i0:j * nx + i1 + 1] = one
        out[L] = bytearray((int.from_bytes(kd[L], "little") | int.from_bytes(m, "little")).to_bytes(g.n, "little"))
    return out


# ---- the ends ---------------------------------------------------------------------------------------------------
def _points(R, ids):
    """[(x, y, layers, item id)] of a piece: pad centres, via centres, track ends."""
    out = []
    for i in ids:
        it = R.items[i]
        if it.what == "dead":
            continue
        Ls = tuple(sorted(it.cells.keys()))
        if it.seg and it.seg[0] == "via":
            out.append((it.seg[1], it.seg[2], Ls, i))
        elif it.seg:
            L, a, b, w = it.seg
            out.append((a[0], a[1], (L,), i))
            out.append((b[0], b[1], (L,), i))
        elif "." in it.what and getattr(R, "pads", None) is not None:
            ref, num = it.what.rsplit(".", 1)
            xy = R.pads.xy.get((ref, num))
            if xy is not None:
                out.append((xy[0], xy[1], Ls, i))
        elif it.shape is not None and it.shape[0] in ("disc", "rect"):
            out.append((it.shape[1], it.shape[2], Ls, i))
    return out


def _centroid(pts):
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def ends(R, P, N):
    """The pair's two ends: [(end A), (end B)], each {net: (anchor (x, y), layers, piece ids, other pieces)}, or None
    with a reason."""
    pieces = []
    for net in (P, N):
        for grp in R.groups(net):
            pts = _points(R, grp)
            if pts:
                pieces.append((net, grp, pts, _centroid(pts)))
    if sum(1 for p in pieces if p[0] == P) < 2 or sum(1 for p in pieces if p[0] == N) < 2:
        return None, "a leg is already whole"
    # two clusters: seeded by the two pieces farthest apart, each piece to the nearer seed
    best = (-1, None, None)
    for a in range(len(pieces)):
        for b in range(a + 1, len(pieces)):
            d = math.hypot(pieces[a][3][0] - pieces[b][3][0], pieces[a][3][1] - pieces[b][3][1])
            if d > best[0]:
                best = (d, a, b)
    ca, cb = pieces[best[1]][3], pieces[best[2]][3]
    cl = ([], [])
    for p in pieces:
        da = math.hypot(p[3][0] - ca[0], p[3][1] - ca[1])
        db = math.hypot(p[3][0] - cb[0], p[3][1] - cb[1])
        cl[0 if da <= db else 1].append(p)
    out = []
    for e in (0, 1):
        other = _centroid([q for p in cl[1 - e] for q in p[2]])
        end = {}
        for net in (P, N):
            mine = [p for p in cl[e] if p[0] == net]
            if not mine:
                return None, "end %s has no piece of %s" % ("AB"[e], net.split("/")[-1])
            # the anchor: an escape via if the piece has one (the line goes on from it on any layer), else a track's
            # free end (a planned stub's), else a pad; of those, the one nearest the other end
            def rank(q):
                it = R.items[q[3]]
                if it.seg and it.seg[0] == "via":
                    return 0
                return 1 if it.seg else 2
            cand = [(rank(q), math.hypot(q[0] - other[0], q[1] - other[1]), q, p) for p in mine for q in p[2]]
            _, _, q, p = min(cand, key=lambda t: (t[0], t[1]))
            end[net] = ((q[0], q[1]), q[2], p[1], [m[1] for m in mine if m is not p])
        out.append(end)
    return out, ""


# ---- searches ---------------------------------------------------------------------------------------------------
def _field(R, net, ids, layers, radius, centre, cls="mid", via=True):
    """{(L, k): cost (mm)} of reaching each cell within `radius` of `centre` from the piece `ids` as a single leg of
    class `cls` on `layers`, with a via of its own where one fits (FAN_VIA mm; none with via=False: a planned lane's
    layer changes are the centreline's via pairs) (the net lifted; its own zones applied)."""
    g = R.g
    nx = g.nx
    R.lift(net)
    guard = R.own_via_guard(net)
    try:
        src = R.fit_cells(ids, layers, cls)
        cx, cy = centre
        r2 = radius * radius
        dist = {}
        pq = []
        for (L, k) in src:
            dist[(L, k)] = 0.0
            pq.append((0.0, L, k))
        heapq.heapify(pq)
        while pq:
            d, L, k = heapq.heappop(pq)
            if dist.get((L, k), 1e18) < d - 1e-9:
                continue
            gl, kl = g.g[(L, cls)], g.keep[L]
            i, j = k % nx, k // nx
            for di, dj in DIRS:
                ii, jj = i + di, j + dj
                if not (0 <= ii < nx and 0 <= jj < g.ny):
                    continue
                x, y = (ii + g.i0) * RR.PITCH, jj * RR.PITCH
                if (x - cx) ** 2 + (y - cy) ** 2 > r2:
                    continue
                kk = jj * nx + ii
                if gl[kk] or kl[kk]:
                    continue
                if di and dj and (gl[k + di] or gl[k + dj * nx]):
                    continue
                nd = d + (0.1414 if di and dj else 0.1)
                if nd < dist.get((L, kk), 1e18) - 1e-9:
                    dist[(L, kk)] = nd
                    heapq.heappush(pq, (nd, L, kk))
            if via and len(layers) > 1 and not g.novia[k] and not any(g.g[(LL, "via")][k] for LL in range(RR.NL)):
                nd = d + FAN_VIA
                for LL in layers:
                    if LL != L and not g.g[(LL, cls)][k] and not g.keep[LL][k] and \
                            nd < dist.get((LL, k), 1e18) - 1e-9:
                        dist[(LL, k)] = nd
                        heapq.heappush(pq, (nd, LL, k))
    finally:
        R.restore_novia(guard)
        R.drop(net)
    return dist


def _centreline(R, eA, eB, layers, layer_cost, kd, nv, lam, bbox, max_pop, via_cost=VIA_COST, need_rv=True,
                hard=None):
    """The A* over (layer, cell, direction).  eA / eB: the ends ({"cells": the centre cells, "fP"/"fN": the legs'
    fan-out fields, "s": P's anchor less N's}); a start or goal costs its two legs' fan-outs, each read at the leg's
    own end (OFF beside the centre, on its side for polarity lam).  Returns (path, total) with path a list of (L, k)
    states (the start cell first; consecutive states on two layers at one cell are a via), or (None, why).
    hard: {"pair": {L: grid}, "via": [grid per layer]} without the copper that may be ripped up: the search may then
    cross that copper at SOFT_COST a cell (SOFT_VIA a via site); route_coupled rips the nets it crossed."""
    g = R.g
    tc0 = time.time()
    sA, sB = eA["s"], eB["s"]

    def fan(e, L, k, d):
        u = DIRS[d]
        ln = math.hypot(u[0], u[1])
        ox, oy = -u[1] / ln * offl(L) * lam, u[0] / ln * offl(L) * lam
        x, y = g.pos(k)
        a = e["fP"].get((L, g.k(x + ox, y + oy)))
        b = e["fN"].get((L, g.k(x - ox, y - oy)))
        return None if a is None or b is None else FAN_W * (a + b) / RR.PITCH
    goals = eB["cells"]
    nx = g.nx
    i0, j0, i1, j1 = bbox
    NXB, NYB = i1 - i0 + 1, j1 - j0 + 1
    use = list(layers)
    li = {L: t for t, L in enumerate(use)}
    N = len(use) * NXB * NYB * 8
    INF = 3.0e38
    best = array("d", [INF]) * N                 # (float32 here made states at g ~150 look stale: 1e-5 ulp)
    par = array("i", [-1]) * N
    full_pg = {L: g.g[(L, "pair")] for L in use}
    full_vg = [g.g[(L, "via")] for L in range(RR.NL)]
    pg = hard["pair"] if hard else full_pg
    vg = hard["via"] if hard else full_vg
    keep = g.keep
    cost = {}
    for L in use:
        ph, pv = RR.DIR_PENALTY[L]
        lc = (layer_cost or {}).get(L, 1.0)
        cost[L] = [(ph if dj == 0 else pv if di == 0 else 1.414 * (ph + pv) / 2.0) * lc for di, dj in DIRS]
    cmin = min(min(cost[L][0], cost[L][2], cost[L][1] / 1.414) for L in use)     # the cheapest step per cell
    dk = [dj * nx + di for di, dj in DIRS]

    def sid(L, k, d):
        return ((li[L] * NYB + (k // nx - j0)) * NXB + (k % nx - i0)) * 8 + d

    def unsid(s):
        d = s % 8
        c = s // 8
        i = c % NXB
        c //= NXB
        j = c % NYB
        return use[c // NYB], (j + j0) * nx + (i + i0), d

    edge = [0]
    # one lookup per cell: the pair class or the grown keep-outs, and the box's edge (cells outside it blocked)
    blk = {}
    for L in use:
        b = bytearray(b"\x01") * g.n              # (outside the box: blocked)
        gl, kl = pg[L], kd[L]
        for j in range(j0, j1 + 1):
            r0 = j * nx + i0
            r1 = r0 + NXB
            b[r0:r1] = bytes(1 if (x or y) else 0 for x, y in zip(gl[r0:r1], kl[r0:r1]))
        blk[L] = b
    soft = {}
    for L in use:
        sb = bytearray(g.n)
        if hard:
            fl, gl = full_pg[L], pg[L]
            for j in range(j0, j1 + 1):
                r0 = j * nx + i0
                r1 = r0 + NXB
                sb[r0:r1] = bytes(1 if (x and not y) else 0 for x, y in zip(fl[r0:r1], gl[r0:r1]))
        soft[L] = sb
    # (2026-12-10) the split cost: Grid.dear's cells (gen/routes.split_dear) cost DEAR_SOFT soft cells each while
    # Grid.dear_on (route_coupled sets it for a fast pair)
    dear = g.dear if getattr(g, "dear_on", False) and getattr(g, "dear", None) else None
    if dear:
        for L in use:
            dl = dear.get(L)
            if dl is None:
                continue
            sb = soft[L]
            for j in range(j0, j1 + 1):
                r0 = j * nx + i0
                r1 = r0 + NXB
                seg = dl[r0:r1]
                if any(seg):
                    sb[r0:r1] = bytes(max(a, DEAR_SOFT) if b else a for a, b in zip(sb[r0:r1], seg))
    inbox = bytearray(g.n)
    for j in range(j0, j1 + 1):
        inbox[j * nx + i0: j * nx + i1 + 1] = b"\x01" * NXB
    diag = [(DIRS[d][0], DIRS[d][1] * nx) if d % 2 else None for d in range(8)]

    def free(L, k, d):
        """the step into cell k on L along direction d (from k - dk[d]) is legal"""
        b = blk[L]
        if b[k]:
            if not inbox[k]:
                edge[0] += 1
            return False
        dd = diag[d]
        if dd:
            kp = k - dk[d]
            if b[kp + dd[0]] or b[kp + dd[1]]:
                return False
        return True

    def run(L, k, d, m):
        """k moved m cells along d on L, each step legal: (the end cell, or -1; the cost of the soft cells crossed)"""
        sb = soft[L]
        n = 0
        for _ in range(m):
            k = k + dk[d]
            if not free(L, k, d):
                return -1, 0
            n += sb[k]
        return k, n * SOFT_COST

    gnv = g.novia

    vmemo = {}

    def via_ok(c, bans):
        """a through via at cell c: free on every layer, no keep-out, not banned (bans: nv for the pair's own, the
        grid's novia for a ground via)"""
        key = (c, bans is gnv)
        v = vmemo.get(key)
        if v is None:
            v = 0 <= c < g.n and not bans[c] and not any(vv[c] for vv in vg) and \
                not any(keep[LL][c] for LL in range(RR.NL))
            if v and hard and any(vv[c] for vv in full_vg):
                v = 2                               # (free once the copper there is ripped up)
            vmemo[key] = v
        return v

    def rv_room(k, p, m, sgn, d):
        """a free spot for a ground via outside the sgn side's signal via, within RETURN_REACH of it"""
        out = m + (RV_AX if d % 2 == 0 else RV_DG)
        step = p[1] * nx + p[0]
        for a in (0, 1, -1, 2, -2):
            if via_ok(k + sgn * out * step + a * dk[d], gnv):
                return True
        return False

    # the heuristic: the cost to go from each cell to the goal, by a Dijkstra back from the goal cells over the same
    # cells and costs but without the turn and via rules (so never more than the real cost); cells it cannot reach
    # are never entered.  Its weight HEUR_W trades length for speed.
    t1 = time.time()
    pvmemo = {}

    def pv_ok(k):
        """a pair's vias fit at centre cell k across some direction (the search's via rule, any orientation)"""
        v = pvmemo.get(k)
        if v is None:
            v = False
            for d in range(4):
                p = DIRS[(d + 2) % 8]
                m = VIA_AX if d % 2 == 0 else VIA_DG
                st_ = p[1] * nx + p[0]
                if via_ok(k + m * st_, nv) and via_ok(k - m * st_, nv) and \
                        (not need_rv or (rv_room(k, p, m, +1, d) and rv_room(k, p, m, -1, d))):
                    v = True
                    break
            pvmemo[k] = v
        return v
    INFF = 3.0e38
    togo = {L: array("d", [INFF]) * g.n for L in use}
    q = []
    for (L, k) in goals:
        if L in togo and not blk[L][k]:
            # (the goal's own cost: its legs' fan-outs, the cheapest arrival of this polarity)
            fc = [fan(eB, L, k, d) for d in range(8) if _side(DIRS[d], sB) == lam]
            fc = [c for c in fc if c is not None]
            if fc:
                togo[L][k] = min(fc)
                q.append((min(fc), L, k))
    heapq.heapify(q)
    while q:
        dcur, L, k = heapq.heappop(q)
        tl = togo[L]
        if dcur > tl[k]:
            continue
        b_, sb, cl = blk[L], soft[L], cost[L]
        enter = dcur + SOFT_COST * sb[k]
        for d in range(8):
            kk = k - dk[d]                          # (a step from kk into k along d)
            if b_[kk]:
                continue
            dd = diag[d]
            if dd and (b_[kk + dd[0]] or b_[kk + dd[1]]):
                continue
            nd = enter + cl[d]
            if nd < tl[kk]:
                tl[kk] = nd
                heapq.heappush(q, (nd, L, kk))
        if not pv_ok(k):
            continue
        for LL in use:
            if LL != L and not blk[LL][k] and dcur + via_cost < togo[LL][k]:
                togo[LL][k] = dcur + via_cost
                heapq.heappush(q, (dcur + via_cost, LL, k))
    hw = HEUR_W

    def h(L, k):
        v = togo[L][k]
        return v * hw if v < INFF else None

    _log("cost-to-go field in %.1f s (grids %.1f s before it)" % (time.time() - t1, t1 - tc0))
    if os.environ.get("DRONECHIRP_COUPLED_TRACE"):          # (debug: a column of the field and the blocks)
        ci = int(float(os.environ["DRONECHIRP_COUPLED_TRACE"]) / RR.PITCH)
        for L in use:
            print("      trace L%d x %.1f togo: %s" % (L, ci * RR.PITCH, "".join(
                "#" if blk[L][j * nx + ci] else ("." if togo[L][j * nx + ci] < INFF else "x") for j in range(j0, j1 + 1))))

    pq = []
    start_of = {}
    for (L, k) in eA["cells"]:
        if L not in li:
            continue
        for d in range(8):
            if _side(DIRS[d], sA) != lam:
                continue
            c0 = fan(eA, L, k, d)
            if c0 is None:
                continue
            k2, sc = run(L, k, d, START_RUN)
            if k2 < 0:
                continue
            gc = c0 + START_RUN * cost[L][d] + sc
            s = sid(L, k2, d)
            if gc < best[s]:
                best[s] = gc
                par[s] = -2
                start_of[s] = (L, k)
                hv_ = h(L, k2)
                if hv_ is not None:
                    heapq.heappush(pq, (gc + hv_, -gc, s))
    found, total, pops = -1, INF, 0
    first_goal = None
    h0 = min(pq)[0] if pq else -1
    while pq:
        f, gc, s = heapq.heappop(pq)
        gc = -gc                                   # (ties go deepest first)
        if s < 0:                                  # a goal reached, its fan-outs' cost added: the first is the best
            found, total = -s - 1, gc
            break
        if gc > best[s] + 1e-6:
            continue
        pops += 1
        if pops > max_pop:
            break
        L, k, d = unsid(s)
        if TRACE2 and L == 3 and TRACE2[0] < 6 and k // nx < 78:
            TRACE2[0] += 1
            k2_ = k + dk[d]
            print("      pop L%d (%.1f, %.1f) d%d g %.1f f %.1f; straight: free %s h %s best %.1f sid %d->%s" % (
                L, (k % nx) * 0.1, (k // nx) * 0.1, d, gc, f, free(L, k2_, d), h(L, k2_), best[sid(L, k2_, d)],
                sid(L, k2_, d), unsid(sid(L, k2_, d))))
        if (L, k) in goals and _side(DIRS[d], sB) == lam:
            gk = fan(eB, L, k, d)
            if gk is not None and gc + gk < total:
                if first_goal is None:
                    first_goal = (pops, gc + gk, f)
                total = gc + gk
                heapq.heappush(pq, (total, -total, -s - 1))
        moves = []
        k2 = k + dk[d]
        if free(L, k2, d):
            moves.append((L, k2, d, cost[L][d] + SOFT_COST * soft[L][k2]))
        for d2 in ((d + 1) % 8, (d - 1) % 8):
            k2, sc = run(L, k, d2, TURN_MIN)
            if k2 >= 0:
                moves.append((L, k2, d2, TURN_MIN * cost[L][d2] + TURN_COST + sc))
        # a layer change: VIA_PRE cells straight, two vias across the line there, then VIA_RUN cells straight on the
        # new layer
        kv, sc0 = run(L, k, d, VIA_PRE)
        if kv >= 0:
            p = DIRS[(d + 2) % 8]
            m = VIA_AX if d % 2 == 0 else VIA_DG
            va, vb = kv + m * (p[1] * nx + p[0]), kv - m * (p[1] * nx + p[0])
            oa, ob = via_ok(va, nv), via_ok(vb, nv)
            if oa and ob and (not need_rv or (rv_room(kv, p, m, +1, d) and rv_room(kv, p, m, -1, d))):
                vs = SOFT_VIA * ((oa == 2) + (ob == 2))
                for LL in use:
                    if LL == L or blk[LL][kv]:
                        continue
                    k2, sc = run(LL, kv, d, VIA_RUN)
                    if k2 >= 0:
                        moves.append((LL, k2, d, via_cost + (VIA_PRE * cost[L][d] + sc0) + VIA_RUN * cost[LL][d] + sc
                                      + vs))
        for (L2, k2, d2, c) in moves:
            s2 = sid(L2, k2, d2)
            ng = gc + c
            if ng < best[s2] - 1e-6:
                hv_ = h(L2, k2)
                if hv_ is None:
                    continue
                best[s2] = ng
                par[s2] = s
                heapq.heappush(pq, (ng + hv_, -ng, s2))
    _log("search: %d steps in %.1f s (first f %.1f; first goal at step %s; %d left in the heap)" % (
        pops, time.time() - tc0, h0, first_goal, len(pq)))
    if found < 0 and os.environ.get("DRONECHIRP_COUPLED_DUMP"):
        # (a postage stamp of the failed search: the cells it reached, the ends, and what blocked round them)
        import json
        seen = set()
        for s_ in range(N):
            if best[s_] < INF:
                c = s_ // 8
                seen.add((use[c // (NXB * NYB)], (c % (NXB * NYB)) // NXB + j0, c % NXB + i0))
        path_ = os.path.join(os.environ["DRONECHIRP_COUPLED_DUMP"], "stamp_%s_%d_%d_%d.json" % (
            eA.get("name", "pair"), os.getpid(), lam, int(need_rv)))
        si = [t[2] for t in seen] or [i0]
        sj = [t[1] for t in seen] or [j0]
        a0, a1, b0, b1 = max(i0, min(si) - 15), min(i1, max(si) + 15), max(j0, min(sj) - 15), min(j1, max(sj) + 15)
        json.dump(dict(seen=sorted(seen), bbox=bbox, lam=lam, need_rv=need_rv,
                       starts=[(L, k // nx, k % nx) for L, k in eA["cells"]],
                       goals=[(L, k // nx, k % nx) for L, k in eB["cells"]],
                       blk={L: [(j, i) for j in range(b0, b1 + 1) for i in range(a0, a1 + 1) if blk[L][j * nx + i]]
                            for L in use}),
                  open(path_, "w"))
    if found < 0:
        return None, "no centreline (%d steps%s%s)" % (pops, ", budget" if pops > max_pop else "",
                                                        ", met the search box" if edge[0] else "")
    # the states back to the start, then the cells between them (each move is straight)
    chain = []
    s = found
    while s >= 0:
        chain.append(s)
        s = par[s]
    chain.reverse()
    L0, k0 = start_of[chain[0]]
    path = [(L0, k0)]
    for s in chain:
        L, k, d = unsid(s)
        Lp, kp = path[-1]
        if L != Lp:                                 # (a layer change: VIA_PRE cells on, then the vias)
            for _ in range(VIA_PRE):
                kp += dk[d]
                path.append((Lp, kp))
            path.append((L, kp))
        # the straight cells from kp to k along d
        while kp != k:
            kp += dk[d]
            path.append((L, kp))
            if len(path) > 200000:
                return None, "path reconstruction ran away"
    return path, total


# ---- laying -----------------------------------------------------------------------------------------------------
def _geometry(R, path, lam):
    """From the centreline's cells: {net side: [(layer, [points])]} and the vias [(x, y) of the +side, (x, y) of the
    -side].  +side is the leg on the centreline's left (n = (-uy, ux)); lam says which net that is."""
    g = R.g
    runs = []                                    # [(L, [cells])]
    for (L, k) in path:
        if runs and runs[-1][0] == L:
            runs[-1][1].append(k)
        else:
            runs.append((L, [k]))
    legs = {+1: [], -1: []}
    vias = []
    for r, (L, cells) in enumerate(runs):
        pts = _simplify([g.pos(k) for k in cells])
        for sgn in (+1, -1):
            o = _offset(pts, sgn * offl(L))
            # jog to this run's vias: at its start (from the previous run) and its end (to the next)
            if r > 0:
                vx, vy = vias[r - 1][0 if sgn > 0 else 1]
                u = _unit(pts[0], pts[1])
                dlt = math.hypot(vx - pts[0][0], vy - pts[0][1]) - offl(L)
                o[0] = (o[0][0] + u[0] * dlt, o[0][1] + u[1] * dlt)
                o.insert(0, (vx, vy))
            if r < len(runs) - 1:
                if sgn > 0:
                    u = _unit(pts[-2], pts[-1])
                    n = (-u[1], u[0])
                    m = VIA_AX if abs(u[0]) < 1e-6 or abs(u[1]) < 1e-6 else VIA_DG
                    c = pts[-1]
                    if m == VIA_AX:
                        va = (c[0] + n[0] * m * RR.PITCH, c[1] + n[1] * m * RR.PITCH)
                        vb = (c[0] - n[0] * m * RR.PITCH, c[1] - n[1] * m * RR.PITCH)
                    else:
                        sx, sy = (1 if n[0] > 0 else -1), (1 if n[1] > 0 else -1)
                        va = (c[0] + sx * m * RR.PITCH, c[1] + sy * m * RR.PITCH)
                        vb = (c[0] - sx * m * RR.PITCH, c[1] - sy * m * RR.PITCH)
                    vias.append((va, vb, u))
                vx, vy = vias[r][0 if sgn > 0 else 1]
                u = _unit(pts[-2], pts[-1])
                dlt = math.hypot(vx - pts[-1][0], vy - pts[-1][1]) - offl(L)
                o[-1] = (o[-1][0] - u[0] * dlt, o[-1][1] - u[1] * dlt)
                o.append((vx, vy))
            legs[sgn].append((L, o))
    return legs, vias


def _self_conflict(R, path, lam):
    """The laid pair's legs and vias against each other (Pod fix agent 4, 2026-11-26): a centreline that comes back
    over itself on another layer laid fin19's TX1 via pairs 0.1 mm apart, P's via on N's (23 shorts).  Returns why, or
    None when the two legs keep their gap and every via its pitch."""
    legs, vias = _geometry(R, path, lam)
    pts = [(p, s) for v in vias for p, s in zip(v[:2], (+1, -1))]
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            (a, sa), (b, sb) = pts[i], pts[j]
            if math.hypot(a[0] - b[0], a[1] - b[1]) < 0.55:
                return "vias %.2f mm apart at (%.2f, %.2f)" % (math.hypot(a[0] - b[0], a[1] - b[1]), a[0], a[1])
    segs = {sd: [(L, a, b) for L, ps in legs[sd] for a, b in zip(ps, ps[1:])] for sd in (+1, -1)}
    for (L1, a1, b1) in segs[+1]:
        for (L2, a2, b2) in segs[-1]:
            if L1 == L2 and _seg_dist(a1, b1, a2, b2) < wl(L1) + 0.13:
                return "legs %.2f mm apart on layer %d at (%.2f, %.2f)" % (_seg_dist(a1, b1, a2, b2), L1, a1[0], a1[1])
    for (p, sd) in pts:
        for (L, a, b) in segs[-sd]:
            if _seg_dist(p, p, a, b) < 0.225 + wl(L) / 2 + 0.13:
                return "a via %.2f mm from the other leg at (%.2f, %.2f)" % (_seg_dist(p, p, a, b), p[0], p[1])
    return None


def _unit(a, b):
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    return ((b[0] - a[0]) / L, (b[1] - a[1]) / L)


def _lay_leg(R, net, runs, vias_of_net):
    n0 = len(R.items)
    for L, pts in runs:
        R.polyline(net, L, pts, wl(L))
    for (x, y) in vias_of_net:
        R.via(net, x, y)
    for it in R.items[n0:]:
        it.routed = True
    return list(range(n0, len(R.items)))


def _seg_dist(p, q, a, b):
    """distance between segments pq and ab"""
    def pt(c, u, v):
        dx, dy = v[0] - u[0], v[1] - u[1]
        L2 = dx * dx + dy * dy
        t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((c[0] - u[0]) * dx + (c[1] - u[1]) * dy) / L2))
        return math.hypot(c[0] - u[0] - t * dx, c[1] - u[1] - t * dy)
    d1, d2 = _cross((q[0] - p[0], q[1] - p[1]), (a[0] - p[0], a[1] - p[1])), \
        _cross((q[0] - p[0], q[1] - p[1]), (b[0] - p[0], b[1] - p[1]))
    d3, d4 = _cross((b[0] - a[0], b[1] - a[1]), (p[0] - a[0], p[1] - a[1])), \
        _cross((b[0] - a[0], b[1] - a[1]), (q[0] - a[0], q[1] - a[1]))
    if d1 * d2 < 0 and d3 * d4 < 0:
        return 0.0
    return min(pt(p, a, b), pt(q, a, b), pt(a, p, q), pt(b, p, q))


def _fanout(R, net, piece, end_pt, L, partner_segs, margin=1.5, layers=None):
    """Join the piece (its item ids) to the leg's end at end_pt on layer L: a short single-leg route at the legs'
    width (else 0.15 mm) to a free cell within 0.25 mm of the end, then a straight piece onto the end itself, kept a
    gap from the partner's leg (partner_segs: its segments on L near this end).  True if laid."""
    g = R.g
    for cls, w in ((("mid", W), ("thin", 0.15)) if wl(L) == W else (("thin", 0.15),)):
        R.lift(net)
        guard = R.own_via_guard(net)
        try:
            starts = R.fit_cells(piece, layers or [L], cls)
            gl, kl = g.g[(L, cls)], g.keep[L]
            goals = set()
            for k in g._disc(end_pt[0], end_pt[1], 0.25):
                if gl[k] or kl[k]:
                    continue
                q = g.pos(k)
                if all(_seg_dist(q, end_pt, a, b) >= wl(L) / 2 + w / 2 + GAP - 1e-4 for a, b in partner_segs):
                    goals.add((L, k))
            path = None
            if starts and goals:
                pts = [g.pos(k) for _, k in list(starts) + list(goals)]
                bbox = (max(0, int((min(p[0] for p in pts) - margin) / RR.PITCH) - g.i0),
                        max(0, int((min(p[1] for p in pts) - margin) / RR.PITCH)),
                        min(g.nx - 1, int((max(p[0] for p in pts) + margin) / RR.PITCH) - g.i0),
                        min(g.ny - 1, int((max(p[1] for p in pts) + margin) / RR.PITCH)))
                path = g.route(starts, goals, cls, layers=layers or [L], allow_via=bool(layers and len(layers) > 1),
                               max_pop=120000, bbox=bbox)
        finally:
            R.restore_novia(guard)
            R.drop(net)
        if path:
            n0 = len(R.items)
            R.lay(net, path, w)
            q = g.pos(path[-1][1])
            if math.hypot(q[0] - end_pt[0], q[1] - end_pt[1]) > 1e-6:
                R.track(net, L, q, end_pt, w)
            for it in R.items[n0:]:
                it.routed = True
            return True
    return False


def _length(R, net, ids):
    o = i = v = 0.0
    for t in ids:
        it = R.items[t]
        if it.what == "dead" or not it.seg:
            continue
        if it.seg[0] == "via":
            v += 1
            continue
        L, a, b, w = it.seg
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        if L in (0, 2):
            o += d
        else:
            i += d
    return o, i, v


def _hard_grids(R, P, N, layers, rip_ok):
    """The pair and via classes' grids without the router copper of the nets rip_ok allows to be ripped up, and those
    items (route_coupled's soft walls)."""
    g = R.g
    hp = {L: array("H", g.g[(L, "pair")]) for L in layers}
    hv = [array("H", g.g[(L, "via")]) for L in range(RR.NL)]
    owners = []
    for net, ids in R.by_net.items():
        if net in (P, N) or not rip_ok(net):
            continue
        for i in ids:
            it = R.items[i]
            if not it.routed or it.what == "dead" or not it.stamp:
                continue
            owners.append(i)
            for (L, c), cells in it.stamp.items():
                a = hp.get(L) if c == "pair" else hv[L] if c == "via" else None
                if a is None:
                    continue
                for k in cells:
                    if a[k]:
                        a[k] -= 1
    return {"pair": hp, "via": hv}, owners


def _crossed(R, path, vias, hard, owners):
    """The nets whose router copper the laid pair would cross: its centreline's cells in the pair class, its vias' in
    the via class (every layer)."""
    g = R.g
    cells = {(L, k) for (L, k) in path if g.g[(L, "pair")][k] > hard["pair"][L][k]}
    vk = set()
    for va, vb in [v[:2] for v in vias]:
        for (x, y) in (va, vb):
            k = g.k(x, y)
            if any(g.g[(L, "via")][k] > hard["via"][L][k] for L in range(RR.NL)):
                vk.add(k)
    nets = set()
    for i in owners:
        it = R.items[i]
        if it.net in nets:
            continue
        for (L, c), ks in it.stamp.items():
            if (c == "pair" and cells and any((L, k) in cells for k in ks)) or (c == "via" and vk and
                                                                               any(k in vk for k in ks)):
                nets.add(it.net)
                break
    return nets


def default_rip_ok(R):
    """Copper the coupled pass may rip up (DRONECHIRP_COUPLED_RIP=1 without the caller's rule): any net's router copper
    but the ground, a rail's or a fast pair's (Router.zone_keep holds the fast pairs' legs)."""
    zk = getattr(R, "zone_keep", {}) or {}
    return lambda n: n != "GND" and not n.split("/")[-1].startswith("+") and n not in zk


def _route_coupled(R, P, N, layers=(0, 2, 3), layer_cost=None, max_pop=3000000, margins=(8.0, 20.0), rip_ok=None,
                  tries=None, w_layers=None, corridor=None, fan_via=True, end_grow=None):
    """route_coupled_once, and again with the centre kept 1 mm further from an end whose fan-outs could not be laid
    (up to `tries` times).  The nets ripped up on the way are all listed.
    Planned lanes (gen/lanes.py): w_layers {layer: leg width}, corridor {layer: [boxes]}, fan_via=False (no via in a
    fan-out), end_grow (the tries' additions to an end's radius; a lane's ends stay small)."""
    exclude, ripped = [], []
    res = None
    W_L.clear()
    W_L.update(w_layers or {})
    try:
        for t in range(tries or TRIES):
            res = route_coupled_once(R, P, N, layers, layer_cost, max_pop, margins, rip_ok, exclude,
                                     corridor=corridor, fan_via=fan_via, end_grow=end_grow)
            ripped += [n for n in res.get("ripped", []) if n not in ripped]
            if res["ok"] or res.get("fail_end") is None:
                break
            exclude.append((res["fail_end"], res["fail_pt"], 1.0 + 0.5 * t))
            if t >= 2:                                  # (then the ends' search radius grows too)
                exclude.append((res["fail_end"], res["fail_pt"], 2.0 + 0.5 * t))
            _log("%s: fan-outs failed at end %s; again with the centre 1 mm off (%.2f, %.2f)" % (
                P.split("/")[-1], "AB"[res["fail_end"]], res["fail_pt"][0], res["fail_pt"][1]))
    finally:
        W_L.clear()
    res["ripped"] = ripped
    res["tries"] = t + 1
    return res


def route_coupled_once(R, P, N, layers=(0, 2, 3), layer_cost=None, max_pop=3000000, margins=(8.0, 20.0),
                       rip_ok=None, exclude=(), corridor=None, fan_via=True, end_grow=None):
    """Lay the pair P / N coupled (see the module's notes).  Returns a dict: ok, why, and on success the centreline's
    length, the legs' fan-outs, the vias and the polarity.  On failure nothing of it is left on the board.
    rip_ok(net): the router copper of such nets is a soft wall (crossed at SOFT_COST); the nets the pair crosses are
    ripped up before it is laid and listed in the result's "ripped" (the caller routes them again)."""
    t0 = time.time()
    g = R.g
    E, why = ends(R, P, N)
    if E is None:
        return dict(ok=False, why=why)
    kd0 = kd = centre_keep(R, (P, N))
    if os.environ.get("DRONECHIRP_COUPLED_PROBE"):          # (debug: what blocks the pair's centre at these cells)
        for spec_ in os.environ["DRONECHIRP_COUPLED_PROBE"].split(";"):
            x, y, L = spec_.split(",")
            x, y, L = float(x), float(y), int(L)
            k = g.k(x, y)
            who = sorted({"%s:%s%s" % (R.items[i].net.split("/")[-1], R.items[i].what, "*" if R.items[i].routed else "")
                          for i in range(len(R.items)) if R.items[i].stamp and k in set(R.items[i].stamp.get((L, "pair"), ()))})
            print("      probe (%.2f, %.2f) L%d: pair grid %d, keep %d, grown keep %d, novia %d; %s" % (
                x, y, L, g.g[(L, "pair")][k], g.keep[L][k], kd[L][k], g.novia[k], " ".join(who[:12])), flush=True)
        os.environ.pop("DRONECHIRP_COUPLED_PROBE")
    if rip_ok is None and os.environ.get("DRONECHIRP_COUPLED_RIP", "0") == "1":
        rip_ok = default_rip_ok(R)
    hard = owners = None
    if rip_ok is not None:
        t1 = time.time()
        hard, owners = _hard_grids(R, P, N, layers, rip_ok)
        _log("soft walls: %d router items may be ripped up (%.1f s)" % (len(owners), time.time() - t1))
    # the vias' bans: the grid's, each net's own vias and zones
    nv = bytearray(g.novia)
    for net in (P, N):
        saved = R.own_via_guard(net)
        for arr, k, _v in saved:
            if arr is g.novia:
                nv[k] = 1
        R.restore_novia(saved)
    best = None
    tried = []
    twisted = False
    for grow in (END_GROW if end_grow is None else end_grow):
        # the ends' centre cells, within rad (+ grow, when the last try was walled in near an end) of the anchors
        ep = []
        if corridor:
            # (a planned lane: the centre stays inside its boxes and the squares round its two ends)
            mids = [((e[P][0][0] + e[N][0][0]) / 2, (e[P][0][1] + e[N][0][1]) / 2) for e in E]
            rads = [max(1.8, math.hypot(e[P][0][0] - e[N][0][0], e[P][0][1] - e[N][0][1]) / 2 + 1.6) + grow for e in E]
            kd = corridor_keep(g, kd0, corridor, mids, rads, layers)
        for e in E:
            (aP, LP, idsP, _), (aN, LN, idsN, _) = e[P], e[N]
            Ls = list(layers)                   # (a leg's fan-out may take a via of its own to the centre's layer)
            m = ((aP[0] + aN[0]) / 2, (aP[1] + aN[1]) / 2)
            s = (aP[0] - aN[0], aP[1] - aN[1])
            rad = max(1.8, math.hypot(*s) / 2 + 1.6) + grow
            fP = _field(R, P, idsP, Ls, rad + 0.6, m, via=fan_via)
            fN = _field(R, N, idsN, Ls, rad + 0.6, m, via=fan_via)
            cells = set()
            ex = [(pt, rr) for (ei, pt, rr) in exclude if ei == len(ep)]
            for (L, k), dp in fP.items():
                if (L, k) not in fN or g.g[(L, "pair")][k] or kd[L][k]:
                    continue
                x, y = g.pos(k)
                if math.hypot(x - m[0], y - m[1]) <= rad and \
                        not any(math.hypot(x - pt[0], y - pt[1]) < rr for pt, rr in ex):
                    cells.add((L, k))
            ep.append(dict(m=m, s=s, cells=cells, Ls=Ls, fP=fP, fN=fN, name=P.split("/")[-1]))
            _log("%s end (%.2f, %.2f) on %s, radius %.1f: %d centre cells (P field %d, N field %d)" % (
                P.split("/")[-1], m[0], m[1], Ls, rad, len(cells), len(fP), len(fN)))
        if not ep[0]["cells"] or not ep[1]["cells"]:
            tried.append("ends grown %.1f mm: no room for the pair's centre at end %s" % (
                grow, "A" if not ep[0]["cells"] else "B"))
            continue
        xs = [g.pos(k)[0] for e in ep for (_, k) in e["cells"]]
        ys = [g.pos(k)[1] for e in ep for (_, k) in e["cells"]]
        # the polarity the straight line from end to end gives at both ends: tried first (alone if it is laid)
        ab = (ep[1]["m"][0] - ep[0]["m"][0], ep[1]["m"][1] - ep[0]["m"][1])
        la, lb = _side(ab, ep[0]["s"]), _side(ab, ep[1]["s"])
        lams = (la, -la) if la and la == lb else (lb, -lb) if lb and not la else (+1, -1)
        twisted = bool(la and lb and la != lb)
        for mg in margins:
            bbox = (max(1, int((min(xs) - mg) / RR.PITCH) - g.i0), max(1, int((min(ys) - mg) / RR.PITCH)),
                    min(g.nx - 2, int((max(xs) + mg) / RR.PITCH) - g.i0), min(g.ny - 2, int((max(ys) + mg) / RR.PITCH)))
            n0 = len(tried)
            for need_rv in (True, False):
                for t, lam in enumerate(lams):
                    if t and best and not twisted:
                        break
                    path, tot = _centreline(R, ep[0], ep[1], layers, layer_cost, kd, nv, lam, bbox, max_pop,
                                            need_rv=need_rv, hard=hard)
                    sc = _self_conflict(R, path, lam) if path else None
                    if sc:
                        path, tot = None, "the legs meet themselves: " + sc
                    tried.append("ends +%.1f, margin %.0f, polarity %+d%s: %s" % (
                        grow, mg, lam, "" if need_rv else " (no ground-via room)", "%.1f" % tot if path else tot))
                    if path and (best is None or tot < best[1]):
                        best = (path, tot, lam)
                if best:
                    break
            if best or not any("met the search box" in t for t in tried[n0:]):
                break                               # (a larger box would not help)
        if best or any("budget" in t for t in tried):
            break                                   # (larger ends would not help a search that ran out of steps)
    _log("%s: %s (%.1f s)" % (P.split("/")[-1], "; ".join(tried), time.time() - t0))
    if best is None:
        return dict(ok=False, why="no centreline: " + "; ".join(tried))
    path, tot, lam = best
    legs, vias = _geometry(R, path, lam)
    ripped = []
    if hard:
        ripped = sorted(_crossed(R, path, vias, hard, owners))
        for net in ripped:
            R.rip(net)
        if ripped:
            _log("%s: ripped up %s" % (P.split("/")[-1], " ".join(n.split("/")[-1] for n in ripped)))
    # +side is the leg on the left; lam = +1: P there
    sideP = +1 if lam > 0 else -1
    vP = [v[0 if sideP > 0 else 1] for v in vias]
    vN = [v[1 if sideP > 0 else 0] for v in vias]
    idsP = _lay_leg(R, P, legs[sideP], vP)
    idsN = _lay_leg(R, N, legs[-sideP], vN)
    # the fan-outs: P's leg starts at end A (the path's start) and ends at end B; at each end P's first, then N's,
    # and if the second is walled in by the first, both again the other way round
    ok = True
    fan = []
    legs_of = {P: (legs[sideP], legs[-sideP]), N: (legs[-sideP], legs[sideP])}
    failed_end = None
    fan_len = [0.0]
    for e, (iA, which) in zip(E, ((0, "first"), (-1, "last"))):
        for order in ((P, N), (N, P)):
            laid, notes, ok = [], [], True
            for net in order:
                runs, other = legs_of[net]
                L, pts = runs[iA]
                pt = pts[iA]
                ops = other[iA][1]
                psegs = [(u, v) for u, v in zip(ops, ops[1:])
                         if min(math.hypot(u[0] - pt[0], u[1] - pt[1]), math.hypot(v[0] - pt[0], v[1] - pt[1])) < 3.0
                         or _seg_dist(pt, pt, u, v) < 1.0]
                n0 = len(R.items)
                if not _fanout(R, net, e[net][2], pt, L, psegs, layers=list(layers) if fan_via else None):
                    ok = False
                    notes.append("%s %s end: FAILED" % (net.split("/")[-1], which))
                    break
                laid += list(range(n0, len(R.items)))
                o, i, v = _length(R, net, range(n0, len(R.items)))
                notes.append("%s %.2f" % (net.split("/")[-1], o + i))
                fan_len[0] += o + i
            if ok:
                break
            for i in laid:
                if R.items[i].what != "dead":
                    R._kill(i)
        fan += notes
        if not ok:
            failed_end = which
            break
    if not ok:
        R.rip(P)
        R.rip(N)
        fe = 0 if failed_end == "first" else 1
        return dict(ok=False, why="fan-out: " + ", ".join(fan), total=tot, ripped=ripped, fail_end=fe,
                    fail_pt=g.pos(path[0][1] if fe == 0 else path[-1][1]))
    centre_len = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for L, pts in legs[+1] for a, b in zip(pts, pts[1:]))
    if fan_len[0] > max(FAN_MAX, centre_len):
        # (fin8's LOOP1: a 1.8 mm "pair" between 7-15 mm fan-outs is two legs, not a pair: the old pass does better)
        R.rip(P)
        R.rip(N)
        return dict(ok=False, why="fan-outs %.1f mm against a coupled run of %.1f mm" % (fan_len[0], centre_len),
                    total=tot, ripped=ripped)
    # any other piece of either net (a termination beside an end)
    for net in (P, N):
        if R.unrouted(net):
            R.route_net(net, W, layers=tuple(layers), layer_cost=layer_cost, max_pop=200000)
            if R.unrouted(net) and corridor:    # (a lane's third pad, a termination on the other face: thin, any layer)
                n0 = len(R.failed)
                R.route_net(net, 0.15, layers=tuple(range(RR.NL)), layer_cost=layer_cost, max_pop=200000)
                R.failed = R.failed[:n0]
    left = R.unrouted(P) + R.unrouted(N)
    lp, ln = _length(R, P, R.by_net.get(P, [])), _length(R, N, R.by_net.get(N, []))
    return dict(ok=not left, why="" if not left else "%d pieces left" % left, total=tot, polarity=lam, twisted=twisted,
                ripped=ripped,
                vias=len(vias), centre=sum(math.hypot(b[0] - a[0], b[1] - a[1]) for L, pts in legs[+1]
                                           for a, b in zip(pts, pts[1:])),
                vias_xy=[(v[0 if sideP > 0 else 1], v[1 if sideP > 0 else 0], v[2]) for v in vias],
                fan_mm=fan_len[0], legs=(lp, ln), fan=fan, secs=time.time() - t0)


def route_coupled(R, P, N, *a, **kw):
    """_route_coupled with Grid.dear_on set for a fast pair (Grid.dear_fast(P); gen/routes.split_dear): the split cost"""
    g = R.g
    old = getattr(g, "dear_on", False)
    g.dear_on = bool(getattr(g, "dear", None)) and bool(getattr(g, "dear_fast", lambda n: False)(P))
    try:
        return _route_coupled(R, P, N, *a, **kw)
    finally:
        g.dear_on = old
