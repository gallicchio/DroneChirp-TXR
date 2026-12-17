"""The last copper pass (Response 14): KiCad's own connectivity, not the router's grid, decides what
touches.  Every track end KiCad calls dangling is either a near miss (copper of the same net within
REACH on the same layer: joined by a short segment to it) or a dead stub (removed when short); a via
KiCad calls dangling is removed.  Builds 9-14 left five to seven of these: the router's cells said
two pieces met where their copper stopped 0.05-0.2 mm apart, or a stub ended just outside a pad's
corner.  Run it after the zones are filled (a stub that ends in a pour is not dangling) and fill
them again after it.
"""
import math
import os
import pcbnew

_KEEP = []          # every item taken off the board, kept referenced: once a removed item's Python proxy is collected,
                    # KiCad 10's SWIG wrappers break (the next GetTracks() fails, "'SwigPyObject' object is not iterable")


_PROTECT = set()    # (agent 18) uuids of items a removal put back because taking them out split their net


_KEEP_NET = []      # (agent 18) each removed item's net code, kept beside it (a removed item no longer knows its net)


# (pod agent 24, 2026-12-16; the coordinator's ruling, DECISIONS 143451c) DRONECHIRP_TIDY_HARD=1: the planned copper is
# hard.  A track both of whose ends lie on a row of gen/rc3_slow.json (same net and layer, within HARD_TOL: a row the
# router split at a join counts piece by piece) and a via on a planned via are neither moved nor removed: snap_ends moved
# planned ends up to 0.15 mm onto a neighbour's (+3V3's In2 diagonal 0.20 mm from RX1_P, +3V3_RF's corner against
# U303.8, ISNS_3V3's In2 end against +5V_SZG's via) and the trims cut planned corners (rail_cover's corner bits).
# Off (the default): nothing here runs and tidy is as before.
TIDY_HARD = os.environ.get("DRONECHIRP_TIDY_HARD", "") == "1"
# (pod agent 24, 2026-12-16) DRONECHIRP_TIDY_DEDUP=1: merge_close_vias makes exact twins one (one net, size, drill and
# layer span, centres TWIN_TOL or less apart: two drill hits in one place), TIDY_HARD or not.  Under TIDY_HARD both twins
# of a planned via are hard and neither was removed (s504's finished board kept 26 co-located holes); the twin that
# goes is the one neither protected nor hard when its pair differs, and no copper moves (the kept twin is the same via).
# (10:5x) dedupe likewise: an exact doubled track whose kept twin is hard goes even when it is hard itself (s504's
# finished board kept 161 doubled-track spots).
TIDY_DEDUP = os.environ.get("DRONECHIRP_TIDY_DEDUP", "") == "1"
TWIN_TOL = 0.001                                  # mm
# (pod agent 24, 2026-12-17; the coordinator's ruling) DRONECHIRP_SNAP_GEOM=1: snap_ends chooses which of two loose
# ends moves by geometry, not by the board's track order.  That order is the saved file's UUID order (refill_only loads
# the board from file), so it changed with nothing but the number of items gen made before a pair: fr5n's pin v8 row
# put LOOP0_P's 3.46 mm straight B.Cu leg first, its end moved 0.086 mm onto the diagonal's (48.50, 90.20), and refill's
# drcfix then took R720.2's and R721.2's GND vias (fr5m, the same plan gap, moved the 0.85 mm diagonal instead).  On:
# a move is allowed only when the moved track's copper meets no other net's track, via or pad inside their clearance
# that it was clear of before (a clearance it already broke does not block it); of two allowed moves the shorter
# track's end moves, then the end at the lower (x, y); with no allowed move neither end moves (the gap stays for the
# finish) and the refusal is logged.  A loose end snapped onto a joined end (the second pass) is held to the same test.
# Pairs go nearest first, ties by position, nets by name: no step reads the track order.  TIDY_HARD's rules stand (two
# planned ends both stay; the unplanned end is the only one that may move).  Off (the default): snap_ends is as before.
# DRONECHIRP_SNAP_GEOM_AUDIT=1, the flag off: nothing on the board changes; each choice the flag would make differently
# is logged ("tidy: snap_ends audit: ...") and counted.
SNAP_GEOM = os.environ.get("DRONECHIRP_SNAP_GEOM", "") == "1"
SNAP_AUDIT = os.environ.get("DRONECHIRP_SNAP_GEOM_AUDIT", "") == "1" and not SNAP_GEOM
HARD_TOL = 0.005                                  # mm
_HARD = set()                                     # uuids of the hard items, refreshed by _hard_refresh
_HARD_ROWS = None                                 # {(net, layer name): [segments]}, {net: [via points]} (board mm)


def _hard_rows():
    global _HARD_ROWS
    if _HARD_ROWS is None:
        import json
        import board_info
        ox, oy = board_info.ORIGIN
        segs, vias = {}, {}
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rc3_slow.json")
        names = {0: "F.Cu", 1: "In2.Cu", 2: "B.Cu", 3: "In3.Cu"}
        if os.path.exists(f):
            for name, rec in json.load(open(f)).get("nets", {}).items():
                net = rec.get("net", name)
                for r in rec.get("rows", []):
                    if r[0] == "via":
                        vias.setdefault(net, []).append((r[2][0] + ox, r[2][1] + oy))
                    elif r[0] == "line" and r[2] in names:
                        pts = [(x + ox, y + oy) for x, y in r[3]]
                        for a, b in zip(pts, pts[1:]):
                            segs.setdefault((net, names[r[2]]), []).append((a, b))
        _HARD_ROWS = (segs, vias)
    return _HARD_ROWS


def _hard_refresh(board):
    """(TIDY_HARD) _HARD as the board stands now; off: empty."""
    _HARD.clear()
    if not TIDY_HARD:
        return
    segs, vias = _hard_rows()
    for t in board.GetTracks():
        net = t.GetNetname().split("/")[-1]
        if t.GetClass() == "PCB_VIA":
            p = _mm(t.GetPosition())
            if any(math.hypot(p[0] - q[0], p[1] - q[1]) <= HARD_TOL for q in vias.get(net, ())):
                _HARD.add(_id(t))
            continue
        a, b = _mm(t.GetStart()), _mm(t.GetEnd())
        for s0, s1 in segs.get((net, board.GetLayerName(t.GetLayer())), ()):
            if _seg_near(a, s0, s1)[0] <= HARD_TOL and _seg_near(b, s0, s1)[0] <= HARD_TOL:
                _HARD.add(_id(t))
                break


def _remove(board, item):
    if _id(item) in _PROTECT or _id(item) in _HARD:
        return False
    _KEEP_NET.append((len(_KEEP), item.GetNetCode()))
    _KEEP.append(item)
    board.Remove(item)
    return True


def pad_pieces(board, skip=("GND",)):
    """(Pod layout agent 18, 2026-12-09) {net code: how many of KiCad's connected pieces of the net hold a pad}, by
    KiCad's own connectivity (zones as filled now): the count the board is made by, which tidy must not raise."""
    board.BuildConnectivity()
    conn = board.GetConnectivity()
    pads = {}
    for fp in board.GetFootprints():
        for pd in fp.Pads():
            if pd.GetNetCode() > 0 and pd.GetNetname() not in skip:
                pads.setdefault(pd.GetNetCode(), []).append(pd)
    out = {}
    for net, ps in pads.items():
        seen, n = set(), 0
        for pd in ps:
            if _id(pd) in seen:
                continue
            n += 1
            todo = [pd]
            seen.add(_id(pd))
            while todo:
                it = todo.pop()
                for q in conn.GetConnectedItems(it):
                    k = _id(q)
                    if k not in seen:
                        seen.add(k)
                        todo.append(q)
        out[net] = n
    return out


def _clusters(board, net):
    """{uuid: piece number} for every track, via, pad and zone of `net` (KiCad's connectivity, built by the caller)."""
    conn = board.GetConnectivity()
    its = [t for t in board.GetTracks() if t.GetNetCode() == net]
    its += [pd for fp in board.GetFootprints() for pd in fp.Pads() if pd.GetNetCode() == net]
    cid, n = {}, 0
    for i in its:
        if _id(i) in cid:
            continue
        todo = [i]
        cid[_id(i)] = n
        while todo:
            it = todo.pop()
            for q in conn.GetConnectedItems(it):
                k = _id(q)
                if k not in cid:
                    cid[k] = n
                    todo.append(q)
        n += 1
    return its, cid


def _depth(item, layer, x, y):
    """How far (mm) the point lies inside the item's copper on `layer` (negative: outside); pads by their shape, to
    within 0.015 mm."""
    if item.GetClass() == "PCB_VIA":
        cx, cy = _mm(item.GetPosition())
        return pcbnew.ToMM(item.GetWidth(layer)) / 2.0 - math.hypot(x - cx, y - cy)
    if item.GetClass() == "PCB_TRACK":
        d, _ = _seg_near((x, y), _mm(item.GetStart()), _mm(item.GetEnd()))
        return pcbnew.ToMM(item.GetWidth()) / 2.0 - d
    shp = item.GetEffectiveShape(layer)
    if not shp.Collide(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)), 0):
        return -1.0
    for d in (0.075, 0.06, 0.045, 0.03, 0.015):
        if all(shp.Collide(pcbnew.VECTOR2I(pcbnew.FromMM(x + d * u), pcbnew.FromMM(y + d * v)), 0)
               for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1), (0.7, 0.7), (-0.7, 0.7), (0.7, -0.7), (-0.7, -0.7))):
            return d
    return 0.0


JOIN_W = (0.3, 0.25, 0.2, 0.15)    # mm: a join's widths tried, never above the narrower item's, never under 0.15


def _width(item, layer):
    if item.GetClass() == "PCB_VIA":
        return pcbnew.ToMM(item.GetWidth(layer))
    if item.GetClass() == "PCB_TRACK":
        return pcbnew.ToMM(item.GetWidth())
    sz = item.GetSize(layer)
    return min(pcbnew.ToMM(sz.x), pcbnew.ToMM(sz.y))


def _anchor(item, toward):
    """The point of the item's axis (a track's centre line, a via's or pad's centre) nearest `toward` (mm)."""
    if item.GetClass() == "PCB_TRACK":
        return _seg_near(toward, _mm(item.GetStart()), _mm(item.GetEnd()))[1]
    return _mm(item.GetPosition())


def _seg_seg(a0, a1, b0, b1):
    """Nearest points (pa, pb) of two segments (mm), by sampling ends and projections (exact for these cases)."""
    best = None
    for p, (c0, c1), first in ((a0, (b0, b1), True), (a1, (b0, b1), True), (b0, (a0, a1), False), (b1, (a0, a1), False)):
        d, q = _seg_near(p, c0, c1)
        if best is None or d < best[0]:
            best = (d, p, q) if first else (d, q, p)
    # crossing axes: where the two lines meet, when it lies on both
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = a0, a1, b0, b1
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(den) > 1e-12:
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
        u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / den
        if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0:
            p = (x1 + t * (x2 - x1), y1 + t * (y2 - y1))
            return p, p
    return best[1], best[2]


def _inside(A, B, L, a, b, w):
    """Does a segment a-b of width w lie wholly inside A's and B's copper together?  Sampled every 0.01 mm along its
    centre line and both edges, and round both end caps."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n_ = math.hypot(dx, dy)
    ux, uy = (dx / n_, dy / n_) if n_ > 1e-9 else (1.0, 0.0)
    px, py = -uy, ux
    steps = max(2, int(n_ / 0.01) + 1)
    pts = []
    for k in range(steps + 1):
        f = k / float(steps)
        cx, cy = a[0] + dx * f, a[1] + dy * f
        for off in (-w / 2.0, 0.0, w / 2.0):
            pts.append((cx + px * off, cy + py * off))
    for (cx, cy), sg in ((a, -1.0), (b, 1.0)):
        for k in range(9):
            ang = math.pi * k / 8.0
            ex, ey = math.cos(ang), math.sin(ang)
            vx, vy = sg * (ux * ey) + px * ex, sg * (uy * ey) + py * ex
            pts.append((cx + vx * w / 2.0, cy + vy * w / 2.0))
    return all(_depth(A, L, x, y) >= -1e-4 or _depth(B, L, x, y) >= -1e-4 for x, y in pts)


def _join(board, A, B, L, net, log):
    """(agent 18, the coordinator's rule for joins) KiCad's join between two overlapping items of one net: where two
    track axes cross, the first track is split there (a real end on the other's axis, no new copper); else a track from
    an anchor inside one (a via's or pad's centre, a point of a track's axis) to the nearest point of the other's axis,
    the widest of JOIN_W up to the narrower item's width that lies wholly inside their copper.  True if made."""
    if A.GetClass() == "PCB_TRACK" and B.GetClass() == "PCB_TRACK":
        a, b = _seg_seg(_mm(A.GetStart()), _mm(A.GetEnd()), _mm(B.GetStart()), _mm(B.GetEnd()))
    elif A.GetClass() == "PCB_TRACK":
        b = _anchor(B, (0, 0))
        a = _anchor(A, b)
    else:
        a = _anchor(A, (0, 0))
        b = _anchor(B, a)
    if math.hypot(a[0] - b[0], a[1] - b[1]) < 1e-3:
        for T in (A, B):
            if T.GetClass() == "PCB_TRACK":
                s0, s1 = _mm(T.GetStart()), _mm(T.GetEnd())
                if min(math.hypot(a[0] - s0[0], a[1] - s0[1]), math.hypot(a[0] - s1[0], a[1] - s1[1])) < 0.005:
                    continue
                t2 = pcbnew.PCB_TRACK(board)
                t2.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(a[0]), pcbnew.FromMM(a[1])))
                t2.SetEnd(T.GetEnd())
                t2.SetWidth(T.GetWidth())
                t2.SetLayer(T.GetLayer())
                t2.SetNetCode(net)
                T.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(a[0]), pcbnew.FromMM(a[1])))
                board.Add(t2)
                log("   tidy: overlap of %s joined at (%.2f, %.2f) %s: a track split where the axes cross" % (
                    A.GetNetname(), a[0], a[1], board.GetLayerName(L)))
                return True
        return False
    top = min(_width(A, L), _width(B, L))
    for w in [top] + [x for x in JOIN_W if x < top]:
        if w < 0.15 - 1e-9:
            break
        if not _inside(A, B, L, a, b, w):
            continue
        s_ = pcbnew.PCB_TRACK(board)
        s_.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(a[0]), pcbnew.FromMM(a[1])))
        s_.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(b[0]), pcbnew.FromMM(b[1])))
        s_.SetWidth(pcbnew.FromMM(w))
        s_.SetLayer(L)
        s_.SetNetCode(net)
        board.Add(s_)
        log("   tidy: overlap of %s joined (%.2f, %.2f)-(%.2f, %.2f) %s at %.2f mm, inside both (%s over %s)" % (
            A.GetNetname(), a[0], a[1], b[0], b[1], board.GetLayerName(L), w, A.GetClass(), B.GetClass()))
        return True
    log("   tidy: overlap of %s at (%.2f, %.2f) %s NOT joined: no join of 0.15 mm or more fits inside both" % (
        A.GetNetname(), a[0], a[1], board.GetLayerName(L)))
    return False



def join_overlaps(board, log=print, skip=("GND",)):
    """(Pod layout agent 18, 2026-12-09) Every net whose pads lie in more than one of KiCad's pieces: where copper of
    two of its pieces overlaps on a layer (the router's grid called them joined: they share a cell), a 0.01 mm track is
    laid at the deepest point of the overlap, inside both, so KiCad joins them too.  c13: a repair re-laid +3V3_RF and
    +2V5_CML at 0.8 mm over their own vias and decap pads without ending on them; the router counted both rails whole,
    KiCad did not, and drop_covered_stubs then took the wide stubs away.  Returns how many it made."""
    made = 0
    pp = pad_pieces(board, skip)
    for net, n in sorted(pp.items()):
        if n < 2:
            continue
        for _round in range(20):
            board.BuildConnectivity()
            its, cid = _clusters(board, net)
            pads_in = {cid[_id(i)] for i in its if i.GetClass() == "PAD"}
            if len(pads_in) < 2:
                break
            joined = False
            for a in range(len(its)):
                A = its[a]
                for b in range(a + 1, len(its)):
                    B = its[b]
                    if cid[_id(A)] == cid[_id(B)] or not A.GetBoundingBox().Intersects(B.GetBoundingBox()):
                        continue
                    for L in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu):
                        if not (A.IsOnLayer(L) and B.IsOnLayer(L)):
                            continue
                        if not A.GetEffectiveShape(L).Collide(B.GetEffectiveShape(L), 0):
                            continue
                        r_ = _join(board, A, B, L, net, log)
                        if r_:
                            made += 1
                            joined = True
                        break
                    if joined:
                        break
                if joined:
                    break
            if not joined:
                joined = _join_fills(board, net, its, cid, log)
                made += joined
            if not joined:
                break
    return made


def _join_fills(board, net, its, cid, log):
    """(agent 18) A track of one piece whose centre line runs into a fill island of the net's own zone held by another
    piece (KiCad joins a track to a fill at the track's ends only): the track is split at the point of its centre line
    deepest inside that island, so a real end lands there; no copper is added.  c14_s6: +5V_HEAT's F.Cu link ran into
    U516's VOUT pour without ending in it, and tidy's trim then cut it back.  Returns 1 if it split one."""
    conn = board.GetConnectivity()
    zones = [z for z in board.Zones() if z.GetNetCode() == net and not z.GetIsRuleArea()]
    for t in its:
        if t.GetClass() != "PCB_TRACK":
            continue
        L = t.GetLayer()
        a, b = _mm(t.GetStart()), _mm(t.GetEnd())
        n_ = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.02))
        hw = pcbnew.ToMM(t.GetWidth()) / 2.0
        for z in zones:
            if not z.IsOnLayer(L):
                continue
            fill = z.GetFilledPolysList(L)
            for k in range(fill.OutlineCount()):
                best = None
                for i in range(1, n_):
                    f = i / float(n_)
                    x, y = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
                    p = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
                    if not fill.Contains(p, k):
                        continue
                    d = min(math.hypot(x - a[0], y - a[1]), math.hypot(x - b[0], y - b[1]))
                    ins = all(fill.Contains(p + pcbnew.VECTOR2I(pcbnew.FromMM(dx), pcbnew.FromMM(dy)), k)
                              for dx, dy in ((hw, 0), (-hw, 0), (0, hw), (0, -hw)))
                    if ins and d > 0.02 and (best is None or d > best[0]):
                        best = (d, x, y)
                if best is None:
                    continue
                # is that island already in the track's own piece?  (any item of the track's piece touching the island)
                island_items = [q for q in its if cid[_id(q)] != cid[_id(t)] and q.IsOnLayer(L) and
                                fill.Contains(q.GetPosition(), k)]
                if not island_items:
                    continue
                _, x, y = best
                t2 = pcbnew.PCB_TRACK(board)
                t2.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
                t2.SetEnd(t.GetEnd())
                t2.SetWidth(t.GetWidth())
                t2.SetLayer(L)
                t2.SetNetCode(net)
                t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
                board.Add(t2)
                log("   tidy: %s's track split at (%.2f, %.2f) %s, inside its own fill (a real end there)" % (
                    t.GetNetname(), x, y, board.GetLayerName(L)))
                return 1
    return 0


def _undo_splits(board, base, k0, log, what, trims=()):
    """(agent 18; the coordinator: a step that strips copper must not leave a net in pieces) every item removed since
    _KEEP[k0], and every track trimmed (trims: (track, net, start, end) before), whose net now has more pieces holding a
    pad than `base` goes back as it was, and is protected from removal and trimming."""
    now = pad_pieces(board)
    worse = {n for n, c in now.items() if c > base.get(n, c)}
    if not worse:
        return 0
    nt = 0
    for t, net, a, b in trims:
        if net in worse:
            t.SetStart(a)
            t.SetEnd(b)
            _PROTECT.add(_id(t))
            nt += 1
    nets = dict(_KEEP_NET)
    back = [(_KEEP[i], nets[i]) for i in range(k0, len(_KEEP)) if nets.get(i) in worse and _id(_KEEP[i]) not in _PROTECT]
    for it, net in back:
        board.Add(it)
        it.SetNetCode(net)
        _PROTECT.add(_id(it))
    names = {board.GetNetInfo().GetNetItem(n).GetNetname().split("/")[-1] for n in worse}
    log("   tidy: %s would split %s: %d items put back, %d trims undone" % (what, " ".join(sorted(names)), len(back),
                                                                           nt))
    return len(back)


REACH = 0.45        # mm: how far a dangling end may be joined
STUB = 3.0          # mm: a dangling track shorter than this with nothing in reach is removed


def _id(item):
    # KiCad's own identity: GetTracks() hands back fresh Python wrappers each time, so `is` never matches
    return item.m_Uuid.AsString()


def _mm(p):
    return (pcbnew.ToMM(p.x), pcbnew.ToMM(p.y))


def _seg_near(p, a, b):
    """distance from p to segment ab and the nearest point on it (mm)"""
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    q = (ax + t * dx, ay + t * dy)
    return math.hypot(p[0] - q[0], p[1] - q[1]), q


def _touches(board, item, p, layer, net, pads, zones, r=0.0):
    """does same-net copper other than `item` touch the point p (mm) on `layer`?  r: the radius of copper round p that
    counts (agent 18, 2026-12-09, the coordinator: judge a stub by its full width, as the router did; tidy passes the
    stub's half width, so a stub whose body, not its end, reaches a pad or a fill is not called dangling or trimmed)"""
    vp = pcbnew.VECTOR2I(pcbnew.FromMM(p[0]), pcbnew.FromMM(p[1]))
    for pad in pads.get(net, []):
        if pad.IsOnLayer(layer) and pad.HitTest(vp, pcbnew.FromMM(0.001 + r)):
            return True
    for t in board.GetTracks():
        if t.GetNetCode() != net or _id(t) == _id(item):
            continue
        if t.GetClass() == "PCB_VIA":
            if t.IsOnLayer(layer) and math.hypot(*(a - b for a, b in zip(_mm(t.GetPosition()), p))) <= pcbnew.ToMM(t.GetWidth(layer)) / 2.0 + 0.001 + r:
                return True
        elif t.GetLayer() == layer:
            d, _ = _seg_near(p, _mm(t.GetStart()), _mm(t.GetEnd()))
            if d <= pcbnew.ToMM(t.GetWidth()) / 2.0 + 0.001 + r:
                return True
    for z in zones.get(net, []):
        if z.IsOnLayer(layer) and z.HitTestFilledArea(layer, vp, pcbnew.FromMM(r)):
            return True
    return False


def _pad_entry(pad, layer, p, c):
    """(Pod layout agent 15, 2026-12-08) where a straight line from p toward the pad's centre c first meets the pad's
    copper on `layer`, carried 0.03 mm on into the pad (or to c when that is nearer): the end a join to this pad should
    have.  None when the line meets the pad nowhere short of its centre."""
    L = math.hypot(c[0] - p[0], c[1] - p[1])
    if L < 1e-6:
        return c
    n = max(1, int(L / 0.01))
    for k in range(n + 1):
        f = k / float(n)
        q = (p[0] + (c[0] - p[0]) * f, p[1] + (c[1] - p[1]) * f)
        if pad.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(q[0]), pcbnew.FromMM(q[1])), 0):
            g = min(1.0, f + 0.03 / L)
            return (p[0] + (c[0] - p[0]) * g, p[1] + (c[1] - p[1]) * g)
    return None


def _nearest(board, item, p, layer, net, pads):
    """the nearest same-net copper point within REACH on `layer` (mm), or None.  (agent 15: a pad's point is where the
    line toward its centre enters its copper, and the join's own length must be within REACH: the pad's centre had
    been the target whenever the end came within REACH of the pad's bounding box, and c7_s3's refill joined a GND end
    6.6 mm across RX0_P/RX0_N to a large ground pad's centre)"""
    best = None
    for pad in pads.get(net, []):
        if not pad.IsOnLayer(layer):
            continue
        c = _mm(pad.GetPosition())
        bb = pad.GetBoundingBox()
        half = max(pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())) / 2.0
        if math.hypot(p[0] - c[0], p[1] - c[1]) - half > REACH:
            continue
        q = _pad_entry(pad, layer, p, c)
        if q is None:
            continue
        d = math.hypot(p[0] - q[0], p[1] - q[1])
        if d <= REACH and (best is None or d < best[0]):
            best = (d, q)
    for t in board.GetTracks():
        if t.GetNetCode() != net or _id(t) == _id(item):
            continue
        if t.GetClass() == "PCB_VIA":
            if t.IsOnLayer(layer):
                c = _mm(t.GetPosition())
                d = math.hypot(p[0] - c[0], p[1] - c[1])
                if d <= REACH and (best is None or d < best[0]):
                    best = (d, c)
        elif t.GetLayer() == layer:
            d, q = _seg_near(p, _mm(t.GetStart()), _mm(t.GetEnd()))
            if d <= REACH and (best is None or d < best[0]):
                best = (d, q)
    return None if best is None else best[1]


CLEAR = 0.15        # mm: the board's track clearance; a join must keep it from every other net's track, via and pad


def join_clear(board, seg, layer, net):
    """(Pod layout agent 15, 2026-12-08) True when a new joining segment `seg` (net code `net`, on `layer`) keeps CLEAR
    from every other net's track, via and pad on that layer.  Every join tidy adds is tested before it is kept (the
    6.6 mm GND join across RX0 that c7_s3's refill laid had been tested against nothing)."""
    cl = pcbnew.FromMM(CLEAR) - 1000
    shp = seg.GetEffectiveShape(layer)
    bb = seg.GetBoundingBox()
    bb.Inflate(pcbnew.FromMM(1.0))
    for t in board.GetTracks():
        if t.GetNetCode() == net or not t.IsOnLayer(layer) or not bb.Intersects(t.GetBoundingBox()):
            continue
        if shp.Collide(t.GetEffectiveShape(layer), cl):
            return False
    for fp in board.GetFootprints():
        if not bb.Intersects(fp.GetBoundingBox(False)):
            continue
        for pd in fp.Pads():
            if pd.GetNetCode() == net or not pd.IsOnLayer(layer):
                continue
            if shp.Collide(pd.GetEffectiveShape(layer), cl):
                return False
    return True


def _r(p):
    return (round(p[0], 4), round(p[1], 4))


def _seg_key(t):
    return (t.GetNetCode(), t.GetLayer(), tuple(sorted([_r(_mm(t.GetStart())), _r(_mm(t.GetEnd()))])))


def dedupe(board, log=print):
    """Remove every track that repeats another of its net on its layer end for end, keeping the
    widest (snap_to_vias added its joining segment again on every pass until build 18, and the
    router laid some twice: build 17 carried 90).  Returns how many it removed."""
    best = {}
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            continue
        k = _seg_key(t)
        if k not in best or (_id(t) in _HARD) > (_id(best[k]) in _HARD) or (
                (_id(t) in _HARD) == (_id(best[k]) in _HARD) and t.GetWidth() > best[k].GetWidth()):
            best[k] = t
    gone = [t for t in board.GetTracks() if t.GetClass() != "PCB_VIA"
            and t.m_Uuid.AsString() != best[_seg_key(t)].m_Uuid.AsString()]
    for t in gone:
        if TIDY_DEDUP and _id(t) in _HARD and _id(t) not in _PROTECT and _id(best[_seg_key(t)]) in _HARD \
                and t.GetWidth() == best[_seg_key(t)].GetWidth():
            # (pod agent 24, 2026-12-16) an exact twin of a hard track: the copper stays (its twin), one drawn
            _KEEP_NET.append((len(_KEEP), t.GetNetCode()))
            _KEEP.append(t)
            board.Remove(t)
            continue
        _remove(board, t)
    if gone:
        log("   tidy: %d duplicate track segments removed" % len(gone))
    return len(gone)


def snap_to_vias(board, log=print):
    """Join every track end that lies inside a via of its own net, but off its centre, to the centre by
    a short segment.  The planned fan-out vias stand at exact, off-grid places and the router ends its
    tracks on the 0.1 mm grid inside them, up to 0.2 mm off; KiCad does not count such an end on an
    inner layer as joined, so the track and the via were each "dangling", and the pass below removed
    a via that carried ERR (Response 15).  The segment lies inside the via's own pad, so it cannot
    come near anything; moving the track's end instead dragged it at an angle into its neighbours
    (18 clearance errors) and collapsed short tracks to nothing.  Returns how many it added."""
    vias = {}
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            vias.setdefault(t.GetNetCode(), []).append((_mm(t.GetPosition()), pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2.0))
    added = 0
    have = {_seg_key(t) for t in board.GetTracks() if t.GetClass() != "PCB_VIA"}
    for t in list(board.GetTracks()):
        if t.GetClass() == "PCB_VIA":
            continue
        for p in (_mm(t.GetStart()), _mm(t.GetEnd())):
            for c, r in vias.get(t.GetNetCode(), []):
                d = math.hypot(p[0] - c[0], p[1] - c[1])
                key = (t.GetNetCode(), t.GetLayer(), tuple(sorted([_r(p), _r(c)])))
                if 0.005 < d <= r + 0.001 and key in have:
                    break                     # joined by an earlier pass (tidy runs again after the refill)
                if 0.005 < d <= r + 0.001:
                    have.add(key)
                    s_ = pcbnew.PCB_TRACK(board)
                    s_.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(p[0]), pcbnew.FromMM(p[1])))
                    s_.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(c[0]), pcbnew.FromMM(c[1])))
                    # no wider than 0.15 mm: a rail's 0.5 mm segment stood out of the via's 0.45 mm pad
                    s_.SetWidth(min(t.GetWidth(), pcbnew.FromMM(0.15)))
                    s_.SetLayer(t.GetLayer())
                    s_.SetNetCode(t.GetNetCode())
                    board.Add(s_)
                    added += 1
                    break
    if added:
        log("   tidy: %d track ends joined to their vias' centres" % added)
    return added


def join_isolated_pads(board, log=print):
    """Join every SMD pad that no copper of its net reaches (no track end, via or filled zone inside it) to
    the nearest same-net track on its layer, when one passes within REACH of the pad's edge, by a segment
    from the pad's centre (KiCad's connectivity says which pads are isolated).  The router's cells can count a track that runs past a pad as joined to it while
    KiCad, which wants a track's end inside the pad, does not: TX_EN's line passed R227's pad 1 0.05 mm
    clear of it and the DRC said "unconnected" (Response 15).  The dangling-end pass below never sees this:
    the track's own ends are anchored elsewhere.  Returns how many it joined."""
    board.BuildConnectivity()
    conn = board.GetConnectivity()
    tracks_by_net = {}
    for t in board.GetTracks():
        tracks_by_net.setdefault(t.GetNetCode(), []).append(t)
    members = {}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            members[pad.GetNetCode()] = members.get(pad.GetNetCode(), 0) + 1
    joined = 0
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            net = pad.GetNetCode()
            if net <= 0 or pad.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or members.get(net, 0) < 2:
                continue
            # KiCad's own connectivity decides (a track over a pad counts; the pad's exact shape decides near a
            # corner): isolated means nothing but pads joined to it
            if any(i.GetClass() != "PAD" for i in conn.GetConnectedItems(pad)):
                continue
            layer = pcbnew.F_Cu if pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
            c = _mm(pad.GetPosition())
            bb = pad.GetBoundingBox()
            half = min(pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())) / 2.0
            best = None
            for t in tracks_by_net.get(net, []):
                if t.GetClass() == "PCB_VIA" or t.GetLayer() != layer:
                    continue
                d, q = _seg_near(c, _mm(t.GetStart()), _mm(t.GetEnd()))
                if d - half <= REACH and (best is None or d < best[0]):
                    best = (d, q, t)
            if best is None:
                continue
            d, q, t = best
            seg = pcbnew.PCB_TRACK(board)
            seg.SetStart(pad.GetPosition())
            seg.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(q[0]), pcbnew.FromMM(q[1])))
            seg.SetWidth(t.GetWidth())
            seg.SetLayer(layer)
            seg.SetNetCode(net)
            if not join_clear(board, seg, layer, net):
                log("   tidy: NOT joined %s pad %s (%s) to its line %.2f mm away: another net within %.2f mm" % (
                    fp.GetReference(), pad.GetNumber(), pad.GetNetname(), d, CLEAR))
                continue
            board.Add(seg)
            tracks_by_net[net].append(seg)
            joined += 1
            log("   tidy: joined %s pad %s (%s) to its line %.2f mm away" % (fp.GetReference(), pad.GetNumber(), pad.GetNetname(), d))
    return joined


def drop_covered_stubs(board, log=print):
    """A dangling track no longer than it is wide is removed: it lies inside its neighbours' copper, so tidy's own reach
    test calls its end joined, but KiCad calls it dangling (the widening's leftovers, 0.1-0.2 mm, 2026-11-24).  Its
    other end is the only one joined, so nothing comes apart.  Returns how many it removed."""
    n = 0
    for _ in range(6):                            # a removed step can leave the one behind it dangling: again
        board.BuildConnectivity()
        conn = board.GetConnectivity()
        out = []
        for t in board.GetTracks():
            if t.GetClass() == "PCB_VIA" or not conn.TestTrackEndpointDangling(t, False):
                continue
            a, b = _mm(t.GetStart()), _mm(t.GetEnd())
            if math.hypot(b[0] - a[0], b[1] - a[1]) <= pcbnew.ToMM(t.GetWidth()) + 1e-6 and _id(t) not in _HARD:
                out.append(t)
        for t in out:
            log("   tidy: removed a %.2f mm stub of %s inside its neighbours' copper" % (
                math.hypot(_mm(t.GetEnd())[0] - _mm(t.GetStart())[0], _mm(t.GetEnd())[1] - _mm(t.GetStart())[1]),
                t.GetNetname()))
            _remove(board, t)
        n += len(out)
        if not out:
            break
    return n


def snap_ends(board, tol=0.15, log=print):
    """A track end that meets no other end, via or pad of its net but lies within `tol` mm of another end of the same
    net and layer is moved onto it (Pod fix agent 4, 2026-11-26: fin8's SQ_P had an end 0.1 mm off its neighbour's;
    the copper overlapped, so KiCad saw it joined, but sim/pair_skew.py's walker, which joins ends, reported R106.1 and
    R136.1 UNJOINED and failed the squarer row).  Returns how many ends moved."""
    _hard_refresh(board)
    tracks = [t for t in board.GetTracks() if t.GetClass() != "PCB_VIA"]
    vias = [v for v in board.GetTracks() if v.GetClass() == "PCB_VIA"]
    ends = {}
    for t in tracks:
        for q in (t.GetStart(), t.GetEnd()):
            ends.setdefault((t.GetNetCode(), t.GetLayer()), []).append((q.x, q.y))
    vxy = {}
    for v in vias:
        vxy.setdefault(v.GetNetCode(), []).append((v.GetPosition().x, v.GetPosition().y, v.GetWidth(pcbnew.F_Cu) / 2))
    segs = {}
    for t in tracks:
        segs.setdefault((t.GetNetCode(), t.GetLayer()), []).append(t)
    pads = {}
    for fp in board.GetFootprints():
        for pd in fp.Pads():
            pads.setdefault(pd.GetNetCode(), []).append(pd)
    T = int(tol * 1e6)
    loose = {}                                    # (net, layer) -> [(track, which, (x, y))]: ends joined by nothing exact
    for t in tracks:
        key = (t.GetNetCode(), t.GetLayer())
        for which in (0, 1):
            q = t.GetStart() if which == 0 else t.GetEnd()
            p = (q.x, q.y)
            if sum(1 for e in ends[key] if math.hypot(e[0] - p[0], e[1] - p[1]) < 1000) > 1:
                continue                          # (its own end and at least one other: joined)
            if any(math.hypot(e[0] - p[0], e[1] - p[1]) < e[2] for e in vxy.get(key[0], [])):
                continue                          # (in a via's pad: joined there)
            if any(pd.IsOnLayer(key[1]) and pd.HitTest(q) for pd in pads.get(key[0], [])):
                continue
            if any(o is not t and _seg_near(_mm(q), _mm(o.GetStart()), _mm(o.GetEnd()))[0] < 0.001
                   for o in segs[key]):
                continue                          # (on another track: a T)
            loose.setdefault(key, []).append((t, which, p))
    if SNAP_GEOM:
        return _snap_geom(board, loose, ends, T, tol, log)
    audit = _SnapCopper(board) if SNAP_AUDIT else None
    n_audit = 0
    moved = 0
    for key, L in loose.items():
        # two loose ends of different tracks, within tol of each other: the first moved onto the second
        used = set()
        pairs_ = sorted(((math.hypot(a[2][0] - b[2][0], a[2][1] - b[2][1]), i, j) for i, a in enumerate(L)
                         for j, b in enumerate(L) if i < j and a[0] is not b[0]), key=lambda x: x[0])
        for d, i, j in pairs_:
            if d > T or i in used or j in used:
                continue
            if _id(L[i][0]) in _HARD:
                if _id(L[j][0]) in _HARD:
                    continue                      # (TIDY_HARD: two planned ends, both stay)
                i, j = j, i                       # (TIDY_HARD: the unplanned end moves onto the planned one)
            if audit is not None:
                n_audit += _snap_audit_pair(audit, L[i], L[j], log)
            t, which, _p = L[i]
            e = L[j][2]
            nq = pcbnew.VECTOR2I(int(e[0]), int(e[1]))
            if which == 0:
                t.SetStart(nq)
            else:
                t.SetEnd(nq)
            used |= {i, j}
            moved += 1
        # then a loose end within tol of a joined end of its net (fin8's SQ_P: 0.1 mm off a corner two tracks share),
        # unless the move would leave its track shorter than 0.05 mm
        for i, (t, which, p) in enumerate(L):
            if i in used or _id(t) in _HARD:
                continue
            other = t.GetEnd() if which == 0 else t.GetStart()
            c = [e for e in ends[key] if 1000 <= math.hypot(e[0] - p[0], e[1] - p[1]) <= T
                 and math.hypot(e[0] - other.x, e[1] - other.y) >= 50000]
            if not c:
                continue
            e = min(c, key=lambda e: math.hypot(e[0] - p[0], e[1] - p[1]))
            nq = pcbnew.VECTOR2I(int(e[0]), int(e[1]))
            if audit is not None:
                bl = audit.blockers(t, which, nq)
                if bl:
                    n_audit += 1
                    log("   tidy: snap_ends audit: %s %s end at (%.2f, %.2f) onto a joined end at (%.2f, %.2f): moved;"
                        " geometry would refuse (%s)" % (_snap_net(t), t.GetLayerName(), *_xy(p), *_xy(e), _snap_who(bl)))
            if which == 0:
                t.SetStart(nq)
            else:
                t.SetEnd(nq)
            used.add(i)
            moved += 1
    if moved:
        log("tidy: %d track ends moved onto a neighbouring end of their net (within %.2f mm)" % (moved, tol))
    if audit is not None:
        log("tidy: snap_ends audit: %d choices the geometric rule (DRONECHIRP_SNAP_GEOM) would make differently" % n_audit)
    return moved


def _xy(p):
    return (pcbnew.ToMM(p[0]), pcbnew.ToMM(p[1]))


def _snap_net(t):
    return t.GetNetname().split("/")[-1]


def _snap_who(items):
    out = []
    for x in items[:4]:
        if x.GetClass() == "PAD":
            out.append("%s.%s %s" % (x.GetParentFootprint().GetReference(), x.GetNumber(), _snap_net(x)))
        else:
            q = x.GetPosition() if x.GetClass() == "PCB_VIA" else x.GetStart()
            out.append("%s %s at (%.2f, %.2f)" % ("via" if x.GetClass() == "PCB_VIA" else "track", _snap_net(x),
                                                  pcbnew.ToMM(q.x), pcbnew.ToMM(q.y)))
    return ", ".join(out) + (" +%d" % (len(items) - 4) if len(items) > 4 else "")


class _SnapCopper:
    """(SNAP_GEOM) the board's copper by layer, to test a moved track end against other nets' tracks, vias and pads.
    Each item's bounding box is taken once; a box only prefilters (the margin covers the ends snap_ends moves, at most
    its tol), and every test uses the item's shape as it stands."""

    MARGIN = pcbnew.FromMM(1.0)

    def __init__(self, board):
        self.floor = board.GetDesignSettings().m_MinClearance
        self.items = []
        for x in board.GetTracks():
            self.items.append((x, x.GetBoundingBox()))
        for fp in board.GetFootprints():
            for pd in fp.Pads():
                self.items.append((pd, pd.GetBoundingBox()))
        self.items = [(x, (b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom())) for x, b in self.items]

    def blockers(self, t, which, nq):
        """the other-net copper t's track would come inside clearance of with its end `which` at nq, and is clear of
        now: [] when the move keeps every clearance; None when t cannot be tested (not a straight track)"""
        if t.Type() != pcbnew.PCB_TRACE_T:
            return None
        lay = t.GetLayer()
        a, b = (nq, t.GetEnd()) if which == 0 else (t.GetStart(), nq)
        w = t.GetWidth()
        new = pcbnew.SHAPE_SEGMENT(a, b, w)
        old = t.GetEffectiveShape(lay)
        net = t.GetNetCode()
        own = max(t.GetOwnClearance(lay), self.floor)
        r = w // 2 + self.MARGIN
        x0, x1 = min(a.x, b.x) - r, max(a.x, b.x) + r
        y0, y1 = min(a.y, b.y) - r, max(a.y, b.y) + r
        out = []
        for x, (l, tp, rt, bt) in self.items:
            if rt < x0 or l > x1 or bt < y0 or tp > y1:
                continue
            if x.GetNetCode() == net or not x.IsOnLayer(lay):
                continue
            cl = max(own, x.GetOwnClearance(lay))
            sh = x.GetEffectiveShape(lay)
            if new.Collide(sh, cl) and not old.Collide(sh, cl):
                out.append(x)
        return out


def _snap_choose(cu, A, B):
    """(SNAP_GEOM) of loose ends A and B (track, which, point), the one to move onto the other: (mover, target), or
    (None, why) when neither may move"""
    ok, why = [], []
    for m, g in ((A, B), (B, A)):
        if _id(m[0]) in _HARD:
            why.append("the end at (%.2f, %.2f) is planned" % _xy(m[2]))
            continue
        bl = cu.blockers(m[0], m[1], pcbnew.VECTOR2I(int(g[2][0]), int(g[2][1])))
        if bl is None:
            why.append("the end at (%.2f, %.2f) is not on a straight track" % _xy(m[2]))
        elif bl:
            why.append("the end at (%.2f, %.2f) would meet %s" % (*_xy(m[2]), _snap_who(bl)))
        else:
            ok.append((int(round(m[0].GetLength())), m[2], m, g))
    if not ok:
        return None, "; ".join(why)
    ok.sort(key=lambda c: (c[0], c[1]))
    return ok[0][2], ok[0][3]


def _snap_audit_pair(cu, Mv, Tg, log):
    """(SNAP_AUDIT) the order's choice (Mv moves onto Tg) against the geometric rule's: 1 when they differ, logged"""
    m, g = _snap_choose(cu, Mv, Tg)
    t = Mv[0]
    if m is None:
        log("   tidy: snap_ends audit: %s %s: the order moved the end at (%.2f, %.2f) (%.2f mm track) onto (%.2f, %.2f);"
            " geometry would move neither (%s)" % (_snap_net(t), t.GetLayerName(), *_xy(Mv[2]),
                                                   pcbnew.ToMM(t.GetLength()), *_xy(Tg[2]), g))
        return 1
    if m is not Mv:
        log("   tidy: snap_ends audit: %s %s: the order moved the end at (%.2f, %.2f) (%.2f mm track) onto (%.2f, %.2f);"
            " geometry would move the other (%.2f mm track)" % (_snap_net(t), t.GetLayerName(), *_xy(Mv[2]),
                                                                pcbnew.ToMM(t.GetLength()), *_xy(Tg[2]),
                                                                pcbnew.ToMM(Tg[0].GetLength())))
        return 1
    return 0


def _snap_geom(board, loose, ends, T, tol, log):
    """(SNAP_GEOM) snap_ends' two passes with the geometric choice; the track order is read nowhere"""
    cu = _SnapCopper(board)
    moved = refused = other = 0
    names = {}
    for key, L in loose.items():
        names[key] = (L[0][0].GetNetname(), key[1])
    for key in sorted(loose, key=lambda k: names[k]):
        # each end with its place in the track order (only to count the choices the order would have made otherwise)
        L = sorted(((t, which, p, n) for n, (t, which, p) in enumerate(loose[key])), key=lambda e: (e[2], e[1]))
        used = set()
        pairs_ = sorted(((math.hypot(a[2][0] - b[2][0], a[2][1] - b[2][1]), a[2], b[2], i, j) for i, a in enumerate(L)
                         for j, b in enumerate(L) if i < j and _id(a[0]) != _id(b[0])), key=lambda x: x[:3])
        for d, _pa, _pb, i, j in pairs_:
            if d > T or i in used or j in used:
                continue
            if _id(L[i][0]) in _HARD and _id(L[j][0]) in _HARD:
                continue                          # (TIDY_HARD: two planned ends, both stay)
            m, g = _snap_choose(cu, L[i][:3], L[j][:3])
            if m is None:
                refused += 1
                used |= {i, j}
                log("   tidy: snap_ends left %s %s's ends at (%.2f, %.2f) and (%.2f, %.2f) apart: %s" % (
                    _snap_net(L[i][0]), L[i][0].GetLayerName(), *_xy(L[i][2]), *_xy(L[j][2]), g))
                continue
            mi = i if m[2] == L[i][2] else j
            # the order's choice: the end earlier in the track order moved, unless TIDY_HARD swapped them
            first, second = (i, j) if L[i][3] < L[j][3] else (j, i)
            if _id(L[first][0]) in _HARD:
                first = second
            if mi != first:
                other += 1
            t, which, _p = m
            nq = pcbnew.VECTOR2I(int(g[2][0]), int(g[2][1]))
            if which == 0:
                t.SetStart(nq)
            else:
                t.SetEnd(nq)
            used |= {i, j}
            moved += 1
        for i, (t, which, p, _n) in enumerate(L):
            if i in used or _id(t) in _HARD:
                continue
            other_end = t.GetEnd() if which == 0 else t.GetStart()
            c = [e for e in ends[key] if 1000 <= math.hypot(e[0] - p[0], e[1] - p[1]) <= T
                 and math.hypot(e[0] - other_end.x, e[1] - other_end.y) >= 50000]
            if not c:
                continue
            e = min(c, key=lambda e: (math.hypot(e[0] - p[0], e[1] - p[1]), e))
            nq = pcbnew.VECTOR2I(int(e[0]), int(e[1]))
            bl = cu.blockers(t, which, nq)
            if bl is None or bl:
                refused += 1
                log("   tidy: snap_ends left %s %s's end at (%.2f, %.2f) off the joined end at (%.2f, %.2f): %s" % (
                    _snap_net(t), t.GetLayerName(), *_xy(p), *_xy(e),
                    "not a straight track" if bl is None else "it would meet " + _snap_who(bl)))
                continue
            if which == 0:
                t.SetStart(nq)
            else:
                t.SetEnd(nq)
            used.add(i)
            moved += 1
    if moved or refused:
        log("tidy: %d track ends moved onto a neighbouring end of their net (within %.2f mm; by geometry: %d moved the"
            " other end than the track order would, %d refused for clearance)" % (moved, tol, other, refused))
    return moved


def tidy(board, log=print):
    """Joins first, always: a round that joined anything recomputes KiCad's connectivity before
    removing a thing (a via removed before the tracks that nearly reached it were joined took the
    whole path with it, Response 14's first run).  Then dead stubs, then vias touching nothing."""
    joined = removed = 0
    _hard_refresh(board)
    snap_to_vias(board, log)
    guard = os.environ.get("DRONECHIRP_TIDY_GUARD", "1") == "1"
    if guard:
        # (Pod layout agent 18, 2026-12-09) what the router joined by overlap is joined for KiCad first, and from here no
        # removal may leave a net in more pieces than this (it is put back instead)
        joined += join_overlaps(board, log)
        base = pad_pieces(board)
    k0 = len(_KEEP)
    removed += merge_close_vias(board, max_move=0.15, log=log)
    removed += dedupe(board, log)
    joined += join_isolated_pads(board, log)
    removed += drop_covered_stubs(board, log)
    if guard:
        removed -= _undo_splits(board, base, k0, log, "merging vias, removing duplicates and covered stubs")
    for _ in range(8):
        _hard_refresh(board)
        k0 = len(_KEEP)
        trims = []
        board.BuildConnectivity()
        conn = board.GetConnectivity()
        pads, zones = {}, {}
        for fp in board.GetFootprints():
            for pad in fp.Pads():
                pads.setdefault(pad.GetNetCode(), []).append(pad)
        for z in board.Zones():
            zones.setdefault(z.GetNetCode(), []).append(z)
        dangling = [t for t in board.GetTracks() if conn.TestTrackEndpointDangling(t, False)]
        if not dangling:
            break
        tracks = [t for t in dangling if t.GetClass() != "PCB_VIA"]
        vias = [t for t in dangling if t.GetClass() == "PCB_VIA"]
        stubs = []
        joins = 0
        for t in tracks:
            net, layer = t.GetNetCode(), t.GetLayer()
            ends = [_mm(t.GetStart()), _mm(t.GetEnd())]
            hw_ = max(0.0, pcbnew.ToMM(t.GetWidth()) / 2.0 - 0.05)     # (overlap of 0.05 mm or more counts)
            free = [e for e in ends if not _touches(board, t, e, layer, net, pads, zones, hw_)]
            if not free:
                continue
            w = pcbnew.ToMM(t.GetWidth())
            done = False
            for e in free:
                q = _nearest(board, t, e, layer, net, pads)
                if q is not None and _seg_near(q, ends[0], ends[1])[0] <= w / 2.0 + 0.001:
                    q = None                                   # back along the stub itself: nothing new in reach
                if q is not None and math.hypot(q[0] - e[0], q[1] - e[1]) > REACH + 1e-3:
                    raise AssertionError("tidy: a join of %s from (%.2f, %.2f) to (%.2f, %.2f) is longer than REACH" % (
                        t.GetNetname(), e[0], e[1], q[0], q[1]))
                if q is not None and math.hypot(q[0] - e[0], q[1] - e[1]) > 1e-4:
                    s = pcbnew.PCB_TRACK(board)
                    s.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(e[0]), pcbnew.FromMM(e[1])))
                    s.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(q[0]), pcbnew.FromMM(q[1])))
                    s.SetWidth(t.GetWidth())
                    s.SetLayer(layer)
                    s.SetNetCode(net)
                    if not join_clear(board, s, layer, net):
                        log("   tidy: NOT joined %s at (%.2f, %.2f) to (%.2f, %.2f): another net within %.2f mm" % (
                            t.GetNetname(), e[0], e[1], q[0], q[1], CLEAR))
                        continue
                    board.Add(s)
                    joins += 1
                    done = True
                    log("   tidy: joined %s at (%.2f, %.2f) to (%.2f, %.2f)" % (t.GetNetname(), e[0], e[1], q[0], q[1]))
            if not done:
                stubs.append((t, ends, len(free)))
        joined += joins
        if joins:
            continue                                           # recompute before removing anything
        for t, ends, nfree in stubs:
            length = math.hypot(ends[1][0] - ends[0][0], ends[1][1] - ends[0][1])
            if nfree == 1:
                # trim, do not remove: walk in from the free end to the first point where other copper
                # touches the stub (a line may meet it mid-length, Response 14's LOOP_HOLD); remove it
                # only when nothing does short of its anchored end
                net, layer = t.GetNetCode(), t.GetLayer()
                hw_ = max(0.0, pcbnew.ToMM(t.GetWidth()) / 2.0 - 0.05)     # (overlap of 0.05 mm or more counts)
                fe = ends[0] if not _touches(board, t, ends[0], layer, net, pads, zones, hw_) else ends[1]
                ae = ends[1] if fe is ends[0] else ends[0]
                steps = max(2, int(length / 0.025))
                cut = None
                for k in range(1, steps):
                    f = k / float(steps)
                    pt = (fe[0] + (ae[0] - fe[0]) * f, fe[1] + (ae[1] - fe[1]) * f)
                    if _touches(board, t, pt, layer, net, pads, zones, hw_):
                        cut = pt
                        break
                if cut is not None and math.hypot(cut[0] - ae[0], cut[1] - ae[1]) > 0.01 and _id(t) not in _PROTECT \
                        and _id(t) not in _HARD:
                    vp = pcbnew.VECTOR2I(pcbnew.FromMM(cut[0]), pcbnew.FromMM(cut[1]))
                    trims.append((t, t.GetNetCode(), pcbnew.VECTOR2I(t.GetStart()), pcbnew.VECTOR2I(t.GetEnd())))
                    if fe == _mm(t.GetStart()):
                        t.SetStart(vp)
                    else:
                        t.SetEnd(vp)
                    log("   tidy: trimmed a stub of %s back to (%.2f, %.2f)" % (t.GetNetname(), cut[0], cut[1]))
                    removed += 1
                    continue
            if length < STUB or nfree == 2:
                if _remove(board, t):
                    log("   tidy: removed a %.2f mm dead stub of %s" % (length, t.GetNetname()))
                    removed += 1
        if guard and stubs:
            removed -= _undo_splits(board, base, k0, log, "removing and trimming dead stubs", trims)
        if stubs and len(_KEEP) > k0:
            continue                                           # vias only once no stub is left to settle
        k1 = len(_KEEP)
        for v in vias:
            if _remove(board, v):
                log("   tidy: removed a dangling via of %s at (%.2f, %.2f)" % ((v.GetNetname(),) + _mm(v.GetPosition())))
                removed += 1
        if guard and len(_KEEP) > k1:
            removed -= _undo_splits(board, base, k1, log, "removing dangling vias")
        if len(_KEEP) == k0:
            break                                              # nothing more came off (what is left is protected)
    return joined, removed


def stitch_islands(board, net_name="GND", via_d=0.45, drill=0.25, clear=0.2, step=0.2, log=print):
    """A ground via in every island of a ground fill (top, In2 or bottom) that holds a ground pad but no via and no
    plated hole: such an island joins its pads to nothing (2026-11-24, the rev B routes: the op-amp's ground pin, the
    cold end's INA3221 and INA paddles, each in a pocket of fill its neighbours' lines had cut off).  The via goes at
    the first point of a 0.2 mm grid in the island that keeps `clear` from every other net's copper on every layer and
    from every hole, and lies inside the island by its own radius.  Run after a fill; fill again if it added any.
    Returns how many it added."""
    gnd = board.GetNetInfo().GetNetItem(net_name)
    if gnd is None:
        return 0
    code = gnd.GetNetCode()
    cu = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]   # (six layers, round seven)
    vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    pads = [p for fp in board.GetFootprints() for p in fp.Pads()]
    holes = [(v.GetPosition(), v.GetDrillValue()) for v in vias] + \
            [(p.GetPosition(), max(p.GetDrillSize().x, p.GetDrillSize().y)) for p in pads if p.GetDrillSize().x > 0]
    others_t = [t for t in board.GetTracks() if t.GetNetCode() != code]
    others_p = [p for p in pads if p.GetNetCode() != code]
    others_z = [z for z in board.Zones() if z.GetNetCode() != code and not z.GetIsRuleArea()]
    rv = pcbnew.FromMM(via_d / 2)
    acc = pcbnew.FromMM(via_d / 2 + clear)

    def free(pt):
        for t in others_t:
            if t.HitTest(pt, acc):
                return False
        for p in others_p:
            if p.HitTest(pt, acc):
                return False
        for z in others_z:
            for L in z.GetLayerSet().Seq():
                if L in cu and z.HitTestFilledArea(L, pt, acc):
                    return False
        for h, d in holes:
            if (h - pt).EuclideanNorm() < pcbnew.FromMM(drill / 2 + 0.25) + d / 2:
                return False
        return True

    added = 0
    for z in list(board.Zones()):
        if z.GetNetCode() != code or z.GetIsRuleArea():
            continue
        for L in z.GetLayerSet().Seq():
            if L not in (pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.B_Cu):
                continue
            fill = z.GetFilledPolysList(L)
            for i in range(fill.OutlineCount()):
                if any(fill.Contains(v.GetPosition(), i) for v in vias if v.GetNetCode() == code):
                    continue
                mine = [p for p in pads if p.GetNetCode() == code and p.IsOnLayer(L) and fill.Contains(p.GetPosition(), i)]
                if not mine or any(p.GetDrillSize().x > 0 for p in mine):
                    continue                                   # no pad to serve, or a plated hole joins it already
                bb = fill.Outline(i).BBox()
                spot = None
                n = pcbnew.FromMM(step)
                y = bb.GetY() + rv
                while y < bb.GetBottom() - rv and spot is None:
                    x = bb.GetX() + rv
                    while x < bb.GetRight() - rv:
                        pt = pcbnew.VECTOR2I(int(x), int(y))
                        if fill.Contains(pt, i) and all(fill.Contains(pt + pcbnew.VECTOR2I(dx, dy), i)
                                                        for dx, dy in ((rv, 0), (-rv, 0), (0, rv), (0, -rv))) and free(pt):
                            spot = pt
                            break
                        x += n
                    y += n
                if spot is None:
                    log("   tidy: no room for a stitching via in the %s island at %s (pads %s)" % (
                        board.GetLayerName(L), _mm(bb.Centre()), " ".join(p.GetParentFootprint().GetReference() + "." + p.GetNumber() for p in mine[:4])))
                    continue
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(spot)
                v.SetWidth(pcbnew.FromMM(via_d))
                v.SetDrill(pcbnew.FromMM(drill))
                v.SetNetCode(code)
                board.Add(v)
                vias.append(v)
                holes.append((spot, pcbnew.FromMM(drill)))
                added += 1
                log("   tidy: a stitching via in the %s island of %s at (%.2f, %.2f)" % (
                    board.GetLayerName(L), " ".join(p.GetParentFootprint().GetReference() + "." + p.GetNumber() for p in mine[:3]),
                    *_mm(spot)))
    return added


def merge_close_vias(board, min_gap=0.25, max_move=0.15, log=print):
    """(Only for vias at most `max_move` apart: a 0.28 mm move of HEAT3_I's track ends made a clearance error.  The
    router keeps a net's new vias off its own, routing.own_via_guard, but one path can still change layer twice a cell
    apart: HEAT1_I's and R509's 0.1 mm via pairs, 2026-11-24.)  Two vias of one net whose holes come nearer than `min_gap` (the rules' hole-to-hole) become one: the tracks that
    end at the second end at the first instead (2026-11-24: two of the router's joins of one net, each dropping its
    via a cell from the other's, left +5V and HEAT3_I via pairs 0.0-0.03 mm apart, hole to hole).  Run after
    snap_to_vias (track ends at via centres).  It removes vias through proxies fetched after the tracks were moved:
    removing through the first list's broke SWIG's type table (GetTracks failed after).  Returns how many it removed."""
    _hard_refresh(board)
    vias = [(t.GetNetCode(), t.GetPosition().x, t.GetPosition().y, t.GetDrillValue(), t)
            for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    hard_ends = set()                             # (TIDY_HARD) (net, x, y) of every hard track's end
    for t in board.GetTracks():
        if t.GetClass() != "PCB_VIA" and _id(t) in _HARD:
            hard_ends |= {(t.GetNetCode(), t.GetStart().x, t.GetStart().y), (t.GetNetCode(), t.GetEnd().x, t.GetEnd().y)}
    by_net = {}
    for v in vias:
        if v[0] > 0:
            by_net.setdefault(v[0], []).append(v)
    gap = pcbnew.FromMM(min_gap)
    tol = pcbnew.FromMM(0.01)
    drop, moves = [], []                              # vias to remove; (net, from xy, to xy) for the track ends
    if TIDY_DEDUP:
        twins = set()                                 # uuids of the exact twins to remove
        ttol = pcbnew.FromMM(TWIN_TOL)
    for net, vs in by_net.items():
        gone = set()
        for i, (_, ax, ay, ad, _a) in enumerate(vs):
            if i in gone:
                continue
            if TIDY_DEDUP:
                grp = [_a]                            # _a and its exact twins
            for j in range(i + 1, len(vs)):
                if j in gone:
                    continue
                _, bx, by, bd, bobj = vs[j]
                if TIDY_DEDUP and abs(ax - bx) <= ttol and abs(ay - by) <= ttol and ad == bd \
                        and _a.GetWidth(_a.TopLayer()) == bobj.GetWidth(bobj.TopLayer()) \
                        and (_a.TopLayer(), _a.BottomLayer()) == (bobj.TopLayer(), bobj.BottomLayer()):
                    gone.add(j)
                    grp.append(bobj)
                    continue
                d = math.hypot(ax - bx, ay - by)
                if d >= (ad + bd) / 2 + gap or d > pcbnew.FromMM(max_move):
                    continue
                if TIDY_HARD and (_id(bobj) in _HARD or (net, bx, by) in hard_ends):
                    continue                      # (TIDY_HARD: the second via is planned, or a planned end stands on it)
                gone.add(j)
                drop.append((net, bx, by))
                moves.append((net, (bx, by), (ax, ay)))
                log("   tidy: merged a %s via at (%.2f, %.2f) into the one at (%.2f, %.2f)" % (
                    bobj.GetNetname(), pcbnew.ToMM(bx), pcbnew.ToMM(by), pcbnew.ToMM(ax), pcbnew.ToMM(ay)))
            if TIDY_DEDUP and len(grp) > 1:
                # the one kept: a protected one first, then a hard one (the same via either way, so nothing moves)
                kept = max(grp, key=lambda o: (_id(o) in _PROTECT, _id(o) in _HARD))
                twins |= {_id(o) for o in grp if _id(o) != _id(kept)}
                log("   tidy: a %s via at (%.3f, %.3f) stood on %d exact twin(s): one kept" % (
                    _a.GetNetname(), pcbnew.ToMM(ax), pcbnew.ToMM(ay), len(grp) - 1))
    if TIDY_DEDUP and twins:
        for v in [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA" and _id(t) in twins]:
            _KEEP_NET.append((len(_KEEP), v.GetNetCode()))
            _KEEP.append(v)
            board.Remove(v)                           # (not _remove: a hard twin goes, its hard twin stays)
        if not drop:
            return len(twins)
    if not drop:
        return 0
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            continue
        for net, (bx, by), (ax, ay) in moves:
            if t.GetNetCode() != net:
                continue
            sx, sy, ex, ey = t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y
            if math.hypot(sx - bx, sy - by) < tol:
                t.SetStart(pcbnew.VECTOR2I(int(ax), int(ay)))
            if math.hypot(ex - bx, ey - by) < tol:
                t.SetEnd(pcbnew.VECTOR2I(int(ax), int(ay)))
    # (Pod layout agent 12, 2026-12-02) a count per spot, not a set: two vias of one net at the SAME point (a planned
    # row's via and the rail fan-out's, laid on it again) share one key, and a set removed both of them, which left
    # +2V8_GNSS in 8 pieces on every c1 seed; now only as many as were merged go, and the first stays
    from collections import Counter
    left = Counter(drop)
    for v in [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]:     # fresh proxies: older ones went stale
        k = (v.GetNetCode(), v.GetPosition().x, v.GetPosition().y)
        if left.get(k, 0) > 0:
            left[k] -= 1
            _remove(board, v)
    for t in [t for t in board.GetTracks() if t.GetClass() != "PCB_VIA"]:     # the tracks that joined the pair: no length now
        if t.GetStart().x == t.GetEnd().x and t.GetStart().y == t.GetEnd().y:
            _remove(board, t)
    if TIDY_DEDUP:
        return len(drop) + len(twins)
    return len(drop)
