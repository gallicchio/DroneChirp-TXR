"""Ground return vias beside the fast nets' vias, and ground stitching where the inner fills resonate (2026-11-26, S3's
cavity analysis: docs/images/sim/pi_cavity_pod_*.png, docs/SIMULATION_PLAN.md section 5 (f)).

Ten ground-cavity modes within 5 % of 3.75, 7.5 or 11.25 GHz were driven hard by fast vias with no ground via within
3.7-5.7 mm.  So, on the routed board before its last fill (gen/board.py's refill step, after gen/tune.py):
- `return_vias`: every via of a fast net (each leg of every pair in sim/pair_skew.py's list, and the injection lines)
  gets a ground via within REACH of it, at the nearest free spot of a ring round it, unless one is there already;
- `corridors`: in STITCH_REGIONS a ground via at least every STITCH_PITCH where the copper leaves room, so the In2 and
  In3 fills are tied to In1 and In4 there.
A spot is free when the via keeps CLEAR from every other net's tracks and pads on every layer (a supply pour fills round it),
DRILL_GAP hole to hole, lies inside In1's ground fill by its radius (so not past an edge, a slot or a launch's void),
and is outside the GNSS cans (their vias are the chains' alone) and the filter banks' keep-outs.  tools/launch_check.py
--return-vias checks the result on any board.  Touches no other net's copper.
"""
import math
import pcbnew
import outline as O
import placement as PL
import board_info as BI

REACH = 1.0                     # mm: a ground via this near every fast via (S3)
AWAY_MIN = 0.85                 # mm: and no nearer than this to any fast via where the copper allows (the antipads)
VIA_D, VIA_DRILL = 0.45, 0.25   # the router's via (gen/routing.VIA)
CLEAR = 0.17                    # mm from other nets' copper (the rules: 0.15)
DRILL_GAP = 0.25                # hole to hole (the rules)
STITCH_PITCH = 3.0              # mm, at most, between ground vias in STITCH_REGIONS (S3)
# board mm (x0, y0, x1, y1): the centre corridor through the GNSS strip and the cold slot's centre bridge, and round
# flip-flop A's D input (S3 gave them in KiCad's page frame, 25 mm further on each axis: x 60-75, y 45-70 and x 35-48,
# y 50-80)
import outline as _O_st   # (agent 15, RC3 phase B: the regions' zone ends move with the zone, outline.gy)
STITCH_REGIONS = [(35.0, 20.0, 50.0, _O_st.gy(45.0)), (10.0, _O_st.gy(25.0), 23.0, _O_st.gy(55.0))]
INJ = ("INJ",)                  # the injection lines' nets (name contains)


def _mm(v):
    return pcbnew.FromMM(v)


class Free:
    def __init__(self, board):
        self.board = board
        gnd = board.GetNetInfo().GetNetItem("GND")
        self.code = gnd.GetNetCode()
        self.cu = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu]
        self.vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
        # (paste-only pads, an exposed pad's windows, are no copper: Pod fix agent 4 found them walling U712's EP)
        pads = [p for fp in board.GetFootprints() for p in fp.Pads() if p.IsOnCopperLayer()]
        self.holes = [(v.GetPosition(), v.GetDrillValue()) for v in self.vias] + \
            [(p.GetPosition(), max(p.GetDrillSize().x, p.GetDrillSize().y)) for p in pads if p.GetDrillSize().x > 0]
        self.cells = {}
        for it in [t for t in board.GetTracks() if t.GetNetCode() != self.code] + \
                  [p for p in pads if p.GetNetCode() != self.code]:
            self._put(it)
        self.zones = [z for z in board.Zones() if z.GetNetCode() != self.code and not z.GetIsRuleArea()]
        self.in1 = [z for z in board.Zones() if z.GetNetCode() == self.code and not z.GetIsRuleArea()
                    and z.IsOnLayer(pcbnew.In1_Cu)]
        self.rules = [z for z in board.Zones() if z.GetIsRuleArea() and (z.GetDoNotAllowVias() or z.GetDoNotAllowTracks())]
        self.no = [(x0 - 0.2, y0 - 0.2, x1 + 0.2, y1 + 0.2) for (x0, y0, x1, y1) in O.FRAMES.values()] + list(PL.BANK_KEEP)

    def _put(self, it):
        bb = it.GetBoundingBox()
        for cx in range(int(bb.GetX() // 1000000), int(bb.GetRight() // 1000000) + 1):
            for cy in range(int(bb.GetY() // 1000000), int(bb.GetBottom() // 1000000) + 1):
                self.cells.setdefault((cx, cy), []).append(it)

    def add_via(self, v):
        self.vias.append(v)
        self.holes.append((v.GetPosition(), v.GetDrillValue()))

    def ok(self, x, y):
        """Board mm."""
        bx, by = x - BI.ORIGIN[0], y - BI.ORIGIN[1]
        for (x0, y0, x1, y1) in self.no:
            if x0 <= bx <= x1 and y0 <= by <= y1:
                return False
        pt = pcbnew.VECTOR2I(_mm(x), _mm(y))
        acc = _mm(VIA_D / 2 + CLEAR)
        for cx in range(int((pt.x - acc) // 1000000), int((pt.x + acc) // 1000000) + 1):
            for cy in range(int((pt.y - acc) // 1000000), int((pt.y + acc) // 1000000) + 1):
                for it in self.cells.get((cx, cy), []):
                    if it.HitTest(pt, acc):
                        return False
        # (another net's pour, In2's supplies, is no obstacle: its fill keeps its clearance from the via)
        for h, d in self.holes:
            if (h - pt).EuclideanNorm() < _mm(VIA_DRILL / 2 + DRILL_GAP) + d / 2:
                return False
        r = _mm(VIA_D / 2 + 0.05)
        ring = [pt] + [pt + pcbnew.VECTOR2I(int(r * math.cos(a)), int(r * math.sin(a))) for a in
                       (k * math.pi / 4 for k in range(8))]
        if not any(all(z.HitTestFilledArea(pcbnew.In1_Cu, q, 0) for q in ring) for z in self.in1):
            return False
        for z in self.rules:
            if z.Outline().Contains(pt) or z.Outline().Collide(pt, acc):
                if z.GetDoNotAllowVias():
                    return False
        return True

    def place(self, x, y):
        v = pcbnew.PCB_VIA(self.board)
        v.SetPosition(pcbnew.VECTOR2I(_mm(x), _mm(y)))
        v.SetWidth(_mm(VIA_D))
        v.SetDrill(_mm(VIA_DRILL))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.Padstack().SetUnconnectedLayerMode(pcbnew.UNCONNECTED_LAYER_MODE_REMOVE_EXCEPT_START_AND_END)
        v.SetNet(self.board.GetNetInfo().GetNetItem("GND"))
        self.board.Add(v)
        self.add_via(v)
        return v

    def gnd_near(self, x, y, r):
        pt = pcbnew.VECTOR2I(_mm(x), _mm(y))
        return any(v.GetNetCode() == self.code and (v.GetPosition() - pt).EuclideanNorm() <= _mm(r) for v in self.vias)


def fast_nets(rows):
    """Every net on a leg of a pair (pair_skew's rows: p_nets, n_nets), and the injection lines."""
    out = set()
    for r in rows:
        for k in ("p_nets", "n_nets"):
            out.update(n for n in r.get(k, []) if n)
    return out


def return_vias(board, nets, out=print):
    """A ground via within REACH of every via of these nets (short names).  Returns (added, still without)."""
    F = Free(board)
    names = set(nets)
    fast = [v for v in F.vias if v.GetNetCode() != F.code and
            (v.GetNetname().split("/")[-1] in names or any(s in v.GetNetname() for s in INJ))]
    added, left = 0, []
    fxy = [(pcbnew.ToMM(u.GetPosition().x), pcbnew.ToMM(u.GetPosition().y)) for u in fast]

    def clear_of_fast(px, py):                    # (outside every fast via's antipad, AWAY_MIN)
        return all(math.hypot(px - ux, py - uy) >= AWAY_MIN - 1e-6 for ux, uy in fxy)

    for v in fast:
        x, y = pcbnew.ToMM(v.GetPosition().x), pcbnew.ToMM(v.GetPosition().y)
        # (2026-11-26, the coordinator: a ground via nearer than about 0.9 mm sits inside the 0.8/0.9 mm antipads and
        # joins no fill there; so 0.85-1.0 mm out from every fast via, where the copper allows, and nearer only when
        # there is no such spot, the antipads then shrunk for it (antipads))
        if any(v2.GetNetCode() == F.code and AWAY_MIN - 1e-6 <= math.hypot(
                pcbnew.ToMM(v2.GetPosition().x) - x, pcbnew.ToMM(v2.GetPosition().y) - y) <= REACH + 1e-6
                and clear_of_fast(pcbnew.ToMM(v2.GetPosition().x), pcbnew.ToMM(v2.GetPosition().y)) for v2 in F.vias):
            continue
        spot = None
        # (0.95 first: In4's 0.9 mm hole then stays whole; Pod fix agent 4: every 0.025 mm and 5 degrees, not 0.05 / 10)
        for r in (0.95, 0.975, 1.0, 0.925, 0.9, 0.875, 0.85):
            for k in range(72):
                a = k * math.pi / 36
                px, py = x + r * math.cos(a), y + r * math.sin(a)
                if clear_of_fast(px, py) and F.ok(px, py):
                    spot = (px, py)
                    break
            if spot:
                break
        if spot is None and F.gnd_near(x, y, REACH):
            continue                              # (a nearer one stands: the antipads shrink for it)
        if spot is None:
            for r in (0.66, 0.69, 0.72, 0.76, 0.8, 0.83):
                for k in range(48):
                    a = k * math.pi / 24
                    px, py = x + r * math.cos(a), y + r * math.sin(a)
                    if F.ok(px, py):
                        spot = (px, py)
                        break
                if spot:
                    break
        if spot is None:
            left.append("%s at (%.2f, %.2f)" % (v.GetNetname().split("/")[-1], x - BI.ORIGIN[0], y - BI.ORIGIN[1]))
            continue
        F.place(*spot)
        added += 1
    out("stitch: %d fast vias; %d ground return vias added within %.1f mm; %d with no room%s" % (
        len(fast), added, REACH, len(left), (": " + ", ".join(left)) if left else ""))
    return added, left


SHIFT_MAX = 0.3                 # mm: how far shift_for_return may move a fast via (the coordinator, 2026-11-26)


def shift_for_return(board, nets, pairs=(), out=print, max_shift=SHIFT_MAX):
    """The coordinator's class (b) (2026-11-26): a fast via of a net not laid as a coupled pair (`pairs`: their nets'
    short names) with no ground via within REACH, and no room for one, is moved with its tracks' ends by up to
    max_shift where that opens a spot; the ground via is laid there.  Every move is checked exactly against every other
    net's copper (the ground's tracks, pads and vias too) and every hole.  Returns [(net, (x, y) before, (x, y) after,
    ground via)], and prints them."""
    F = Free(board)
    names = set(nets) - set(pairs)
    mm = pcbnew.ToMM
    gnd_items = [t for t in board.GetTracks() if t.GetNetCode() == F.code] + \
        [p for fp in board.GetFootprints() for p in fp.Pads() if p.GetNetCode() == F.code]
    gcells = {}
    for it in gnd_items:
        bb = it.GetBoundingBox()
        for cx in range(int(bb.GetX() // 1000000), int(bb.GetRight() // 1000000) + 1):
            for cy in range(int(bb.GetY() // 1000000), int(bb.GetBottom() // 1000000) + 1):
                gcells.setdefault((cx, cy), []).append(it)

    def near_items(pt, acc):
        seen = set()
        for cells in (F.cells, gcells):
            for cx in range(int((pt.x - acc) // 1000000), int((pt.x + acc) // 1000000) + 1):
                for cy in range(int((pt.y - acc) // 1000000), int((pt.y + acc) // 1000000) + 1):
                    for it in cells.get((cx, cy), []):
                        if id(it) not in seen:
                            seen.add(id(it))
                            yield it

    def via_ok(v, pt):
        acc = _mm(VIA_D / 2 + CLEAR)
        for it in near_items(pt, acc + _mm(1.0)):
            if it is v or it.GetNetCode() == v.GetNetCode():
                continue
            if it.HitTest(pt, acc):
                return False
        for h, d in F.holes:
            if (h - pt).EuclideanNorm() < _mm(VIA_DRILL / 2 + DRILL_GAP) + d / 2 and (h - v.GetPosition()).EuclideanNorm() > 1000:
                return False
        return True

    def seg_ok(t, a, b):
        shp = pcbnew.SHAPE_SEGMENT(a, b, t.GetWidth())
        mid = pcbnew.VECTOR2I((a.x + b.x) // 2, (a.y + b.y) // 2)
        reach = int((b - a).EuclideanNorm() / 2) + t.GetWidth() + _mm(CLEAR) + _mm(1.0)
        for it in near_items(mid, reach):
            if it.GetNetCode() == t.GetNetCode() or not it.IsOnLayer(t.GetLayer()):
                continue
            if shp.Collide(it.GetEffectiveShape(t.GetLayer()), _mm(CLEAR)):
                return False
        return True

    def spot_near(x, y):
        def clear_of_fast(px, py):
            return all(math.hypot(px - mm(u.GetPosition().x), py - mm(u.GetPosition().y)) >= AWAY_MIN - 1e-6
                       for u in F.vias if u.GetNetCode() != F.code and abs(mm(u.GetPosition().x) - px) < 1.5
                       and abs(mm(u.GetPosition().y) - py) < 1.5)
        for r in (0.95, 0.975, 1.0, 0.925, 0.9, 0.875, 0.85):
            for k in range(72):
                px, py = x + r * math.cos(k * math.pi / 36), y + r * math.sin(k * math.pi / 36)
                if clear_of_fast(px, py) and F.ok(px, py):
                    return (px, py)
        for r in (0.66, 0.72, 0.8):
            for k in range(48):
                px, py = x + r * math.cos(k * math.pi / 24), y + r * math.sin(k * math.pi / 24)
                if F.ok(px, py):
                    return (px, py)
        return None

    fast = [v for v in F.vias if v.GetNetCode() != F.code and
            (v.GetNetname().split("/")[-1] in names or any(sx in v.GetNetname() for sx in INJ))
            and v.GetNetname().split("/")[-1] not in pairs]
    done, left = [], []
    stats = {"via": 0, "seg": 0, "tried": 0}
    for v in fast:
        p0 = v.GetPosition()
        x, y = mm(p0.x), mm(p0.y)
        if F.gnd_near(x, y, REACH):
            continue
        ends = []
        for t in board.GetTracks():
            if t.GetClass() == "PCB_VIA" or t.GetNetCode() != v.GetNetCode():
                continue
            for which, q in ((0, t.GetStart()), (1, t.GetEnd())):
                if (q - p0).EuclideanNorm() < 2000:
                    ends.append((t, which))
        hi = next(i for i, (h, d) in enumerate(F.holes) if (h - p0).EuclideanNorm() < 1000) \
            if any((h - p0).EuclideanNorm() < 1000 for h, d in F.holes) else None
        res = None
        for mag in (0.1, 0.2, 0.3):
            if mag > max_shift + 1e-9:
                break
            for k in range(8):
                np_ = pcbnew.VECTOR2I(int(p0.x + _mm(mag * math.cos(k * math.pi / 4))),
                                      int(p0.y + _mm(mag * math.sin(k * math.pi / 4))))
                if not via_ok(v, np_):
                    stats["via"] += 1
                    continue
                if not all(seg_ok(t, t.GetEnd() if w == 0 else t.GetStart(), np_) for t, w in ends):
                    stats["seg"] += 1
                    continue
                stats["tried"] += 1
                v.SetPosition(np_)
                for t, w in ends:
                    (t.SetStart if w == 0 else t.SetEnd)(np_)
                F._put(v)
                if hi is not None:
                    F.holes[hi] = (np_, F.holes[hi][1])
                sp = spot_near(mm(np_.x), mm(np_.y))
                if sp:
                    F.place(*sp)
                    res = (mm(np_.x), mm(np_.y), sp)
                    break
                v.SetPosition(p0)
                for t, w in ends:
                    (t.SetStart if w == 0 else t.SetEnd)(p0)
                if hi is not None:
                    F.holes[hi] = (p0, F.holes[hi][1])
            if res:
                break
        nm = v.GetNetname().split("/")[-1]
        ox, oy = BI.ORIGIN
        if res:
            done.append((nm, (x - ox, y - oy), (res[0] - ox, res[1] - oy), (res[2][0] - ox, res[2][1] - oy)))
        else:
            left.append("%s at (%.2f, %.2f)" % (nm, x - ox, y - oy))
    out("stitch: %d single-ended fast vias moved (up to %.1f mm) for a ground via within %.1f mm%s; %d still without%s" % (
        len(done), max_shift, REACH, (" [moves refused: %d by the via, %d by its tracks; %d tried for a spot]" % (
            stats["via"], stats["seg"], stats["tried"])) + ((": " + ", ".join("%s (%.2f, %.2f) -> (%.2f, %.2f), ground via (%.2f, %.2f)" % (
            n, a[0], a[1], b[0], b[1], g[0], g[1]) for n, a, b, g in done)) if done else ""), len(left),
        (": " + ", ".join(left)) if left else ""))
    return done


def join_return_vias(board, nets, out=print):
    """After the fill (Pod fix agent 4, 2026-11-26): a fast via whose ground vias within REACH all miss a ground fill
    on some layer (launch_check --return-vias' UNJOINED: In2's supply pours, In4's 0.9 mm antipads) gets one more,
    where every ground layer filled round the spot also fills the spot itself.  Returns how many; the caller fills."""
    F = Free(board)
    names = set(nets)
    mm = pcbnew.ToMM
    gz = [z for z in board.Zones() if z.GetNetCode() == F.code and not z.GetIsRuleArea()]
    layers = [L for L in F.cu]

    def filled(L, px, py):
        q = pcbnew.VECTOR2I(_mm(px), _mm(py))
        return any(z.IsOnLayer(L) and z.HitTestFilledArea(L, q, 0) for z in gz)

    def joins(px, py):
        rr = VIA_D / 2 - JOIN_OVERLAP
        for L in layers:
            ring = [(px + R * math.cos(a), py + R * math.sin(a)) for R in (1.0, 1.3) for a in
                    (k * math.pi / 8 for k in range(16))]
            if not any(filled(L, x, y) for x, y in ring):
                continue
            pts = [(px, py)] + [(px + rr * math.cos(a), py + rr * math.sin(a)) for a in (k * math.pi / 4 for k in range(8))]
            if not any(filled(L, x, y) for x, y in pts):
                return False
        return True
    fast = [v for v in F.vias if v.GetNetCode() != F.code and
            (v.GetNetname().split("/")[-1] in names or any(sx in v.GetNetname() for sx in INJ))]
    added, left = 0, []
    for v in fast:
        x, y = mm(v.GetPosition().x), mm(v.GetPosition().y)
        near = [(mm(u.GetPosition().x), mm(u.GetPosition().y)) for u in F.vias if u.GetNetCode() == F.code and
                math.hypot(mm(u.GetPosition().x) - x, mm(u.GetPosition().y) - y) <= REACH + 1e-6]
        if not near or any(joins(gx, gy) for gx, gy in near):
            continue                                  # (none at all: return_vias' business; or one joined)
        spot = None
        for r in (0.95, 0.975, 1.0, 0.925, 0.9, 0.875, 0.85, 0.8, 0.75):
            for k in range(72):
                px, py = x + r * math.cos(k * math.pi / 36), y + r * math.sin(k * math.pi / 36)
                if F.ok(px, py) and joins(px, py):
                    spot = (px, py)
                    break
            if spot:
                break
        if spot is None:
            left.append("%s at (%.2f, %.2f)" % (v.GetNetname().split("/")[-1], x - BI.ORIGIN[0], y - BI.ORIGIN[1]))
            continue
        F.place(*spot)
        added += 1
    out("stitch: %d ground vias added where a fast via's own ground vias joined no fill on some layer; %d still%s" % (
        added, len(left), (": " + ", ".join(left)) if left else ""))
    return added


EP_REFS = ("U712", "U812")        # the P28 tap switches' exposed pads, under the baluns on B.Cu (no fill reaches them)


def ep_vias(board, refs=EP_REFS, most=2, out=print):
    """GND vias inside each named part's exposed pad (Pod fix agent 4, 2026-11-26: the freeze's U712/U812 EPs joined
    nothing, DRC's unconnected EP-to-pin-5 and EP-to-balun-ground): up to `most`, centre first, then a 0.3 mm grid
    inset 0.25 mm, each clear of every other net on every layer (Free.ok).  Returns how many."""
    F = Free(board)
    n, left = 0, []
    for ref in refs:
        fp = board.FindFootprintByReference(ref)
        if fp is None:
            continue
        for pd in fp.Pads():
            if pd.GetNetCode() != F.code or pd.GetSize(pcbnew.F_Cu).x < pcbnew.FromMM(0.9) or \
                    pd.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            bb = pd.GetBoundingBox()
            x0, y0 = pcbnew.ToMM(bb.GetX()) + 0.25, pcbnew.ToMM(bb.GetY()) + 0.25
            x1, y1 = pcbnew.ToMM(bb.GetRight()) - 0.25, pcbnew.ToMM(bb.GetBottom()) - 0.25
            cx, cy = pcbnew.ToMM(pd.GetPosition().x), pcbnew.ToMM(pd.GetPosition().y)
            have = sum(1 for v in F.vias if v.GetNetCode() == F.code and pd.HitTest(v.GetPosition()))
            pts = [(cx, cy)] + [(x0 + 0.3 * i, y0 + 0.3 * j) for i in range(int((x1 - x0) / 0.3) + 1)
                                for j in range(int((y1 - y0) / 0.3) + 1)]
            k = 0
            for px, py in pts:
                if have + k >= most:
                    break
                if F.ok(px, py):
                    F.place(px, py)
                    k += 1
            n += k
            if have + k == 0:
                left.append("%s.%s" % (ref, pd.GetNumber()))
            # and each ground pin of the part within 1.2 mm of the pad, tied to it straight on its own layer (U712.5:
            # the fill reaches neither)
            for gp in fp.Pads():
                if gp is pd or gp.GetNetCode() != F.code or not gp.IsOnCopperLayer():
                    continue
                gx, gy = gp.GetPosition().x, gp.GetPosition().y
                tx = min(max(gx, bb.GetX() + pcbnew.FromMM(0.15)), bb.GetRight() - pcbnew.FromMM(0.15))
                ty = min(max(gy, bb.GetY() + pcbnew.FromMM(0.15)), bb.GetBottom() - pcbnew.FromMM(0.15))
                if pcbnew.ToMM(((tx - gx) ** 2 + (ty - gy) ** 2) ** 0.5) > 1.2 or (tx == gx and ty == gy):
                    continue
                L = pcbnew.B_Cu if gp.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu     # (a flipped pad's GetLayer() is F)
                if not pd.IsOnLayer(L):
                    continue
                a, c = pcbnew.VECTOR2I(gx, gy), pcbnew.VECTOR2I(int(tx), int(ty))
                shp = pcbnew.SHAPE_SEGMENT(a, c, pcbnew.FromMM(0.2))
                bad = False
                for t in list(board.GetTracks()) + [q for f2 in board.GetFootprints() for q in f2.Pads()]:
                    if t.GetNetCode() == F.code or not t.IsOnLayer(L):
                        continue
                    if (t.GetPosition() - a).EuclideanNorm() > pcbnew.FromMM(4) and t.GetClass() != "PCB_TRACK":
                        continue
                    if shp.Collide(t.GetEffectiveShape(L), pcbnew.FromMM(CLEAR)):
                        bad = True
                        break
                if bad:
                    continue
                tr = pcbnew.PCB_TRACK(board)
                tr.SetStart(a); tr.SetEnd(c); tr.SetWidth(pcbnew.FromMM(0.2)); tr.SetLayer(L)
                tr.SetNet(board.GetNetInfo().GetNetItem("GND"))
                board.Add(tr)
                out("stitch: %s.%s tied to %s.%s on %s" % (ref, gp.GetNumber(), ref, pd.GetNumber(), board.GetLayerName(L)))
    out("stitch: %d GND vias in the exposed pads of %s%s" % (n, "/".join(refs),
                                                            ("; none fits in " + ", ".join(left)) if left else ""))
    return n


def corridors(board, out=print):
    """Ground vias at least every STITCH_PITCH in STITCH_REGIONS where the copper leaves room.  Returns how many."""
    F = Free(board)
    added = 0
    step = STITCH_PITCH / 2.0
    for (x0, y0, x1, y1) in STITCH_REGIONS:
        y = y0
        while y <= y1:
            x = x0
            while x <= x1:
                cx, cy = x + BI.ORIGIN[0], y + BI.ORIGIN[1]
                if not F.gnd_near(cx, cy, STITCH_PITCH / 2.0):
                    for r in (0.0, 0.25, 0.5, 0.75):
                        done = False
                        for k in range(1 if r == 0 else 12):
                            a = k * math.pi / 6
                            px, py = cx + r * math.cos(a), cy + r * math.sin(a)
                            if F.ok(px, py):
                                F.place(px, py)
                                added += 1
                                done = True
                                break
                        if done:
                            break
                x += step
            y += step
    out("stitch: %d ground vias in the stitched regions (%s)" % (added, "; ".join(
        "x %.0f-%.0f, y %.0f-%.0f" % (r[0], r[2], r[1], r[3]) for r in STITCH_REGIONS)))
    return added


# ---- P30 (2026-11-26, S2g's p9 diagnostic): the GNSS chains' In2 legs fenced In1 to In3.  The chain's output-to-input
# isolation leaked through the In1-In3 stripline layer between the chain's own In2 legs (sampler D in, first SAW out);
# GND vias along both sides of every In2 segment of P30_NETS, P30_PITCH apart at most, P30_OFF from the leg's centre
# (the router kept P30_BAND, 1.1 mm, free of other nets' vias and In2 tracks: routes.p30_reserve).
P30_NETS = ("G0_N1", "G0_D", "G1_N1", "G1_D")
P30_PITCH = 1.0                 # mm along a leg, at most, between a side's fence vias
P30_OFF = (0.65, 0.75, 0.55, 0.85)   # mm from the leg's centre line, tried in order (0.55: 0.215 mm from a 0.22 line)


def p30_fence(board, out=print, pitch=P30_PITCH, nets=P30_NETS):
    """GND vias along both sides of each In2 segment of `nets`, at most `pitch` apart.  Returns (added, gaps): a gap
    is a fence point with no ground via within pitch / 2 of it after the search."""
    F = Free(board)
    In2 = pcbnew.In2_Cu
    segs = [t for t in board.GetTracks() if t.GetClass() != "PCB_VIA" and t.GetLayer() == In2
            and t.GetNetname().split("/")[-1] in nets]
    gvias = [(pcbnew.ToMM(v.GetPosition().x), pcbnew.ToMM(v.GetPosition().y)) for v in F.vias if v.GetNetCode() == F.code]
    added, gaps, where = 0, 0, []
    for t in segs:
        ax, ay = pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)
        bx, by = pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y)
        L = math.hypot(bx - ax, by - ay)
        if L < 1e-3:
            continue
        ux, uy = (bx - ax) / L, (by - ay) / L
        n = max(1, int(math.ceil(L / pitch)))
        for side in (1, -1):
            nx, ny = -uy * side, ux * side
            for i in range(n + 1):
                d = L * i / n
                cx, cy = ax + ux * d + nx * P30_OFF[0], ay + uy * d + ny * P30_OFF[0]
                if any(math.hypot(cx - gx, cy - gy) <= pitch / 2 for gx, gy in gvias):
                    continue
                spot = None
                for off in P30_OFF:
                    for sh in (0.0, 0.15, -0.15, 0.3, -0.3):
                        px, py = ax + ux * (d + sh) + nx * off, ay + uy * (d + sh) + ny * off
                        if F.ok(px, py):
                            spot = (px, py)
                            break
                    if spot:
                        break
                if spot is None:
                    gaps += 1
                    where.append("%s (%.1f, %.1f)" % (t.GetNetname().split("/")[-1], cx - BI.ORIGIN[0], cy - BI.ORIGIN[1]))
                    continue
                F.place(*spot)
                gvias.append(spot)
                added += 1
    out("stitch: P30 fence: %d In2 segments of %s; %d ground vias added, %d fence points with no room%s" % (
        len(segs), "/".join(nets), added, gaps, (": " + ", ".join(where[:12])) if where else ""))
    return added, gaps


# ---- antipads round the fast pairs' via stubs (2026-11-26, S1b's 3D model of the F-to-In2 via: S11 -20.1 dB at 3.75 GHz
# as built, at the via spec's limit, from the barrel's stub below In2; -24.7 dB with the planes cleared round the stub,
# 0.6 mm on In3 and B.Cu, 0.7 mm on In4).  On every copper layer past a via's exit layer (the stub's), a rule area that
# keeps the fills ANTIPAD mm from the via's centre; tracks are not affected.  The TX clocks' legs (Q0, Q2) and every
# GTP or loopback pair via that exits on an inner layer.
# S1b's final sizes (2026-11-26: f2in2_ap8, b2in2_ap): 0.8 mm from the via's centre on every stub layer, 0.9 on In4
# (F to In2 with a ground via: -27.8 dB at 3.75 GHz; B to In2: -29.8; as built -21.7 / -23.4).  Shrunk toward the floor
# (0.6, In4 0.7) only where the target would cut under another net's line's reference: an In2 line over In1 or In3, an
# In3 line over In2 or In4, out to ANTIPAD_REF_K of its widths beyond each edge (IN2_REF_K, 3, for the 0.22 mm 50 ohm In2
# lines tools/launch_check.py --in2 gates; one width for the others)
ANTIPAD = {"F.Cu": 0.8, "In1.Cu": 0.8, "In2.Cu": 0.8, "In3.Cu": 0.8, "In4.Cu": 0.9, "B.Cu": 0.8}   # mm, radius
ANTIPAD_FLOOR = {"F.Cu": 0.6, "In1.Cu": 0.6, "In2.Cu": 0.6, "In3.Cu": 0.6, "In4.Cu": 0.7, "B.Cu": 0.6}
ANTIPAD_REF = {"In1.Cu": ("In2.Cu",), "In3.Cu": ("In2.Cu",), "In2.Cu": ("In3.Cu",), "In4.Cu": ("In3.Cu",)}
ANTIPAD_REF_K = (3.0, 0.22, 1.0)          # (k, for lines of this width, k for the rest)
JOIN_OVERLAP = 0.15                       # mm: a fast via's own ground via's pad over the fill beyond its antipads
ANTIPAD_NETS = ("CLK_Q0P", "Net-(U103-Q0_N)", "CLK_Q2P", "Net-(U103-Q2_N)", "TX0_P", "TX0_N", "TX1_P", "TX1_N",
                "RX0_P", "RX0_N", "RX1_P", "RX1_N", "LOOP0_P", "LOOP0_N", "LOOP1_P", "LOOP1_N",
                "REFCLK_P", "REFCLK_N", "P2C_CLK_P", "P2C_CLK_N")    # (the reference clocks: In2 since round B)
STACK = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"]


def antipads(board, out=print, radius=ANTIPAD):
    """Rule areas round the stubs of the fast pairs' vias that exit on an inner layer.  Returns how many."""
    for z in list(board.Zones()):                 # (again on a rebuild: the old ones go)
        if z.GetIsRuleArea() and z.GetZoneName().startswith("ANTIPAD:"):
            board.Remove(z)
            _KEEP.append(z)
    names = set(ANTIPAD_NETS)
    partner = {}
    for a, b in zip(ANTIPAD_NETS[::2], ANTIPAD_NETS[1::2]):
        partner[a], partner[b] = b, a
    lines = {}                                    # the other nets' lines on the inner signal layers, by layer
    for t in board.GetTracks():
        if t.GetClass() != "PCB_VIA":
            L = board.GetLayerName(t.GetLayer())
            if L in ("In2.Cu", "In3.Cu"):
                lines.setdefault(L, []).append((t.GetNetname().split("/")[-1], pcbnew.ToMM(t.GetStart().x),
                                                pcbnew.ToMM(t.GetStart().y), pcbnew.ToMM(t.GetEnd().x),
                                                pcbnew.ToMM(t.GetEnd().y), pcbnew.ToMM(t.GetWidth())))

    def room(net, x, y, L):
        """The largest antipad radius on L that keeps clear of the other nets' lines' references above or below."""
        r = radius[L]
        for RL in ANTIPAD_REF.get(L, ()):
            for nn, ax, ay, bx, by, w in lines.get(RL, ()):
                if nn in (net, partner.get(net)):
                    continue
                k = ANTIPAD_REF_K[0] if abs(w - ANTIPAD_REF_K[1]) < 0.003 else ANTIPAD_REF_K[2]
                dx, dy = bx - ax, by - ay
                l2 = dx * dx + dy * dy
                u = 0.0 if l2 == 0 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / l2))
                d = math.hypot(ax + u * dx - x, ay + u * dy - y)
                r = min(r, d - w / 2 - k * w)
        return r

    shrunk, short = [], []
    # each fast via's own ground via (return_vias): one 0.85-1.0 mm out if it has one, else its farthest within 1.0 mm;
    # every antipad shrinks (to its floor at most) until that via's pad overlaps the fill by JOIN_OVERLAP
    gvias = [(pcbnew.ToMM(g.GetPosition().x), pcbnew.ToMM(g.GetPosition().y), pcbnew.ToMM(g.GetWidth(pcbnew.F_Cu)) / 2)
             for g in board.GetTracks() if g.GetClass() == "PCB_VIA" and g.GetNetname() == "GND"]
    fastv = [(pcbnew.ToMM(v.GetPosition().x), pcbnew.ToMM(v.GetPosition().y)) for v in board.GetTracks()
             if v.GetClass() == "PCB_VIA" and v.GetNetname().split("/")[-1] in names]
    own = set()
    for fx, fy in fastv:
        near = [(math.hypot(gx - fx, gy - fy), (gx, gy, gr)) for gx, gy, gr in gvias
                if math.hypot(gx - fx, gy - fy) <= REACH + 1e-6]
        if near:
            far = [q for q in near if q[0] >= AWAY_MIN - 1e-6]
            own.add(min(far)[1] if far else max(near)[1])

    def room_for_own(x, y, r):
        for gx, gy, gr in own:
            d = math.hypot(gx - x, gy - y)
            # its pad over the fill by JOIN_OVERLAP, and its centre outside the hole: KiCad flashes a ground via's
            # pad on a layer (and so joins it to the fill) only where its centre is clear of the fill keep-out; with
            # the centre inside, the pad is dropped and the fill backs off round the bare hole (round A's trial: 10)
            lim = min(d + gr - JOIN_OVERLAP, d - 0.05)
            if lim < r:
                r = lim
        return r

    ends = {}
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA" or t.GetNetname().split("/")[-1] not in names:
            continue
        for p in (t.GetStart(), t.GetEnd()):
            ends.setdefault((t.GetNetCode(), p.x // 20000, p.y // 20000), set()).add(board.GetLayerName(t.GetLayer()))
    n = 0
    for v in board.GetTracks():
        if v.GetClass() != "PCB_VIA" or v.GetNetname().split("/")[-1] not in names:
            continue
        p = v.GetPosition()
        used = set()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                used |= ends.get((v.GetNetCode(), p.x // 20000 + dx, p.y // 20000 + dy), set())
        for fp in board.GetFootprints():            # a pad the via stands on or beside (a tap's, a pin's) uses its side
            for pad in fp.Pads():
                if pad.GetNetCode() == v.GetNetCode() and pad.HitTest(p, pcbnew.FromMM(0.3)):
                    used |= {L for L in ("F.Cu", "B.Cu") if pad.IsOnLayer(board.GetLayerID(L))}
        idx = sorted(STACK.index(L) for L in used if L in STACK)
        if len(idx) < 2:
            continue
        stub = [L for k, L in enumerate(STACK) if k < idx[0] or k > idx[-1]]
        if not stub or (idx[0] == 0 and idx[-1] == len(STACK) - 1):
            continue                                # F to B: no stub
        nm = v.GetNetname().split("/")[-1]
        for L in stub:
            r = room_for_own(pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), room(nm, pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), L))
            if r < radius[L] - 1e-6:
                shrunk.append((nm, L, round(r, 2)))
                if r < ANTIPAD_FLOOR[L] - 1e-6:
                    short.append((nm, L, round(r, 2), round(pcbnew.ToMM(p.x) - BI.ORIGIN[0], 2), round(pcbnew.ToMM(p.y) - BI.ORIGIN[1], 2)))
                r = max(r, ANTIPAD_FLOOR[L])
            z = pcbnew.ZONE(board)
            z.SetIsRuleArea(True)
            z.SetDoNotAllowZoneFills(True)
            z.SetDoNotAllowTracks(False)
            z.SetDoNotAllowVias(False)
            z.SetDoNotAllowPads(False)
            z.SetDoNotAllowFootprints(False)
            z.SetLayer(board.GetLayerID(L))
            z.SetZoneName("ANTIPAD:%s" % v.GetNetname())
            ol = z.Outline()
            ol.NewOutline()
            for k in range(24):
                a = 2 * math.pi * k / 24
                ol.Append(pcbnew.VECTOR2I(p.x + int(pcbnew.FromMM(r) * math.cos(a)), p.y + int(pcbnew.FromMM(r) * math.sin(a))))
            board.Add(z)
            n += 1
    out("stitch: %d antipad rule areas round the fast pairs' via stubs (%s); %d shrunk below the target for a "
        "neighbouring line's reference or the via's own ground via, %d of them would need less than the floor (kept "
        "at the floor: %s)" % (
            n, ", ".join("%s %.1f" % (L.split(".")[0], radius[L]) for L in STACK), len(shrunk), len(short),
            "; ".join("%s %s %.2f at (%.2f, %.2f)" % q for q in short) or "none"))
    antipads.last = dict(n=n, shrunk=shrunk, short=short)
    return n


_KEEP = []
