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
STITCH_REGIONS = [(35.0, 20.0, 50.0, 45.0), (10.0, 25.0, 23.0, 55.0)]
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
        pads = [p for fp in board.GetFootprints() for p in fp.Pads()]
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
        for r in (0.95, 1.0, 0.9, 0.85):           # (0.95 first: In4's 0.9 mm hole then stays whole)
            for k in range(36):
                a = k * math.pi / 18
                px, py = x + r * math.cos(a), y + r * math.sin(a)
                if clear_of_fast(px, py) and F.ok(px, py):
                    spot = (px, py)
                    break
            if spot:
                break
        if spot is None and F.gnd_near(x, y, REACH):
            continue                              # (a nearer one stands: the antipads shrink for it)
        if spot is None:
            for r in (0.66, 0.72, 0.8):
                for k in range(24):
                    a = k * math.pi / 12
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
                    short.append((nm, L, round(r, 2), round(pcbnew.ToMM(p.x) - 25, 2), round(pcbnew.ToMM(p.y) - 25, 2)))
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
