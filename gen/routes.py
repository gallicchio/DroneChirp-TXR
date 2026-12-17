"""The copper laid by plan before the router, and what the router is told.  Called by gen/board.py.

CostasLink-PYNQ-Z2's gen/routes.py, its tables (RF_PATHS, PAIR_PATHS, THROUGH, RF_PINS, BB_PINS, IN2_POURS, the
launches) rewritten for DroneChirp-TXR; the method is CostasLink's, as below.

In the order CLAUDE_PCB.md section 5 gives (ground and power planes, the critical lines, the
fan-outs, each block's own routing, then the rest):

  1. the supply pours on In2 and the ground fills (supply_pours, ground_fills);
  2. the two RF chains and the switch's three lines as straight grounded-coplanar tracks
     (sim/rf_lines.py) with a fence of ground vias either side (rf_lines_by_plan, fence);
  3. the LO pairs, the demodulator's I/Q pairs into their amplifiers, the slow pairs and the
     couplers' monitor ports as straight 0.2 mm lines on the top layer, pad to pad through the
     series parts the placement put on the line, each segment checked with exact geometry and
     left to the router where it is not clear (pair_lines_by_plan);
  4. a grid of ground vias in every exposed pad and a short tie from each ground pin into it
     (ep_vias, ep_ties);
  5. for every fine-pitch chip: its short local nets first, then a planned fan-out, each
     signal and supply pin a stub, a straight line and a via of its own, the vias of a side
     evenly spaced so the lines spread like a fan (fan, after OWLternating Current); the
     chip's area is then a keep-out for everything else on the top layer;
  6. a via beside every remaining ground pad and every decoupling capacitor's rail pad;
  7. the router: the RF leftovers and baseband on top, the rails on any layer, the slow
     signals underneath, ground last; then rip-up and reroute of what was walled in (repair),
     the unused fan-out vias taken out (prune), and the rails widened where there is room.

Everything is computed from the pads' positions on the board, so it follows gen/placement.py.
"""
import math, os, sys, time
import pcbnew
import board_info as BI
import placement as PL
import routing as RT
import router as RR
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sim"))
import rf_lines
import pairs as PR

# the signal nets' order (see autoroute): 0 is shortest first; the seed the board was last finished with is
# kept here so the build reproduces it; COSTASLINK_ROUTE_SEED overrides it for trials (Response 15)
ROUTE_SEED = int(os.environ.get("COSTASLINK_ROUTE_SEED", "0"))
# Response 15's two fixes for nets walled in near their own pads (CLAUDE_PCB.md section 5): join every short
# connection of a signal net first (NEAR_REACH mm, pad to pad; 0: off), and keep In2 for the signals where
# no supply needs a pour (DIG_POUR_SHRINK) at IN2_SIG_COST a millimetre.  The environment overrides them for trials.
# Trials of the four combinations (Response 15, with the GND fix): nets in pieces after the repair 2 (near
# only), 3 (near + In2 at 3), 1 (all three: only GND, which the fills join), 3 (neither).
NEAR_REACH = float(os.environ.get("COSTASLINK_NEAR", "5"))
DIG_POUR_SHRINK = int(os.environ.get("COSTASLINK_DIG_SHRINK", "1"))
IN2_SIG_COST = float(os.environ.get("COSTASLINK_IN2_COST", "3.0"))

RF_W, RF_GAP = rf_lines.RF_W, rf_lines.RF_GAP
FENCE_PITCH = 1.2                      # ground vias along an RF line, both sides (lambda/10 in the dielectric at 5.8 GHz is 2.5 mm)
FENCE_OFF = RF_W / 2 + RF_GAP + 0.45   # the fence's centre line from the track's: the via's pad clears the coplanar gap
BB_W = 0.2                             # baseband pairs
# the PAIR_PATHS that carry 5.8 GHz: the LO pairs and the couplers' ports, 50 ohm lines like the RF chains
# (they were BB_W, 57-60 ohm: the design review)
RF_PAIRS = ("A Q", "A Qb", "B Q", "B Qb", "CLK +", "CLK -", "B CLK +", "B CLK -")     # 50 ohm lines like the outputs
LO_PAIRS = ()
SIG_W = 0.15
FAN_W = 0.15                           # a fan-out line
PWR_W = 0.2                            # the rails' links to their pours.  Prompt 35 tried 0.3 (measured: most of a 3.3 V rail's length was 0.2 mm):
                                       # it routed, but the widening and the tidy then left a 0.2 mm sliver at the DSA's VDD pin that every refill
                                       # pass removed and the next tidy re-made (builds 40a-f); the widening pass (RAILS_3V3) is where the room is.  A wider
PWR5_W = 0.3                           # track cannot leave a 0.5 mm pad: route at the pad's width, CLAUDE_PCB.md section 5)
RAILS_3V3 = (1.0, 0.8, 0.6, 0.4, 0.3)  # what the rails are widened to afterwards, where there is room (2026-11-26, S3's
RAILS_5V = (1.0, 0.8, 0.6, 0.4, 0.3)   # power-class widths: 1.0 mm up to 1 A; until then 0.4 and 0.8 at most)
# 2026-11-26, S3's DC analysis (docs/SIMULATION_PLAN.md section 5): the precision rails' feeds from the cold end's
# regulators to the zone, and the current-sense nets (ISNS_*: each regulator's output to its shunt, the whole rail
# current), were 0.15-0.4 mm, much of it on 15 um inner copper (2.2-3.1 % drop against 1 %).  They are routed wide now,
# on the 35 um outer layers first, and widened to 1.0 mm where there is room.
PRECISION = ("+3V3_PLL", "+3V3_RF", "+2V5_CML")
PREC_W = (0.8, 0.6, 0.4, 0.2)
ISNS_W = (0.6, 0.4, 0.2)
PREC_FAT = (1.0, 0.8, 0.6, 0.4)
# (Pod layout agent 20, 2026-12-09) +3V3_PLL wider than PREC_FAT's 1.0 mm is not done here: the router's widest width
# class is 1.0 mm (gen/router.CLASSES "huge"), and a 1.2 or 1.6 mm fatten raised ValueError at the widening (a20_z4).
# The PLL feed's extra copper is laid on the finished board instead (DECISIONS.md RC3 "+3V3_PLL's 1 % drop").
OUTER_PWR = {0: 1.0, 2: 1.0, 1: 2.5, 3: 3.0}


class Pads:
    """(ref, pad number) -> (x, y, net, size), net -> [(ref, num)], each part's centre and DNP flag,
    from the board."""

    def __init__(self, board, B):
        self.xy, self.net, self.of, self.size, self.centre, self.dnp, self.layer, self.fp = {}, {}, {}, {}, {}, {}, {}, {}
        for fp in board.GetFootprints():
            ref = fp.GetReference()
            self.fp[ref] = str(fp.GetFPID().GetLibItemName())
            self.centre[ref] = B(fp.GetPosition())
            self.dnp[ref] = bool(fp.IsDNP())
            self.layer[ref] = 2 if fp.GetLayer() == pcbnew.B_Cu else 0
            for p in fp.Pads():
                key = (ref, p.GetNumber())
                if key in self.xy:
                    continue
                self.xy[key] = B(p.GetPosition())
                self.net[key] = p.GetNetname()
                bb = p.GetBoundingBox()
                self.size[key] = (pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight()))
                self.of.setdefault(p.GetNetname(), []).append(key)


# ---------------------------------------------------------------------------------------------
# the RF paths: each a list of (ref, pad) in order; the parts between are found by walking the
# nets through the two-terminal parts that lie on the line
RF_PATHS = [
    ("OUT A", ("T201", "1"), ("J201", "1")),             # balun -> filter -> stubs' node -> attenuator -> pad -> SMA
    ("OUT B", ("T301", "1"), ("J301", "1")),
]
# the pairs and monitor lines laid straight at BB_W on the top layer, pad to pad through the
# series parts on the line (an L where a straight segment is not clear; the router where neither is)
PAIR_PATHS = [
    # each flip-flop's outputs into its balun (Q to pin 3, Q-bar to pin 5: gen/placement), through the DC blocks
    ("A Q", ("U201", "11"), ("T201", "3")), ("A Qb", ("U201", "10"), ("T201", "5")),
    ("B Q", ("U301", "11"), ("T301", "3")), ("B Qb", ("U301", "10"), ("T301", "5")),
    # the bit clock into the fanout, the fanout into flip-flop B (A's crosses lane A on In2: the router's)
    ("CLK +", ("U102", "23"), ("U103", "1")), ("CLK -", ("U102", "22"), ("U103", "4")),
    ("B CLK +", ("U103", "10"), ("U301", "6")), ("B CLK -", ("U103", "9"), ("U301", "7")),
    # the reference into the PLL, the PLL's SYSREF into the buffer
    ("OSC +", ("U101", "11"), ("U102", "8")), ("OSC -", ("U101", "10"), ("U102", "9")),
    ("SYS +", ("U102", "19"), ("U104", "6")), ("SYS -", ("U102", "18"), ("U104", "7")),
]
# (the LO monitor pins, RFOUTB, are fanned out like any signal: a via on a monitor line is fine,
# and their blocks cannot stand beside the LO pair's at 0.5 mm pitch)


def tap_paths(pads):
    """A planned line from every U.FL or MMCX tap's centre pad to the series part on it (a U.FL's
    centre pad has one way out, between its two ground pads; an MMCX's centre pin leaves along an
    axis between two legs, 0.9 mm apart; the router was walled off both)."""
    out = []
    for (ref, num), net in pads.net.items():
        if not (ref.startswith("J") and num == "1" and net and not net.startswith("unconnected")):
            continue
        if not ("U.FL" in pads.fp.get(ref, "") or "MMCX" in pads.fp.get(ref, "")):
            continue                                      # an SMA's centre pin, a header
        others = [k for k in pads.of[net] if k != (ref, num)]
        if len(others) == 1 and others[0][0][0] in "RC":
            out.append((ref + " tap", (ref, num), others[0]))
    return out
# three-pin parts the walk passes straight through: (ref prefix or exact) -> {in pad: out pad}
THROUGH = {"U204": {"5": "14", "14": "5"}, "U304": {"5": "14", "14": "5"}}       # the attenuators, RF1 to RF2


def _to_ground(pads, ref, net):
    """Whether the two-pin part `ref` on `net` has its other pad on ground."""
    nums = [n for (r, n) in pads.xy if r == ref]
    if len(nums) != 2:
        return False
    other = next((n for n in nums if pads.net.get((ref, n)) != net), None)
    return other is not None and pads.net.get((ref, other)) == "GND"


def walk(pads, start, stop):
    """The pads along an RF path from `start` to `stop`: at each net take the two-terminal part
    (or the chip in THROUGH) whose far end gets nearer the stop."""
    out = [start]
    seen = {start}
    cur = start
    sx, sy = pads.xy[stop]
    for _ in range(40):
        net = pads.net[cur]
        best = None
        cands = []
        for ref, num in pads.of[net]:
            if (ref, num) == cur or (ref, num) in seen:
                continue
            if (ref, num) == stop:
                best = [(ref, num)]
                break
            if ref in THROUGH and num in THROUGH[ref]:
                far = (ref, THROUGH[ref][num])
            else:
                nums = [n for (r, n) in pads.xy if r == ref]
                if len(nums) != 2 or ref[0] not in "CRL" or pads.dnp.get(ref):
                    continue
                far = (ref, [n for n in nums if n != num][0])
                fnet = pads.net[far]
                if fnet == "GND" or fnet.startswith("+"):
                    continue                       # a shunt off the line, not the line
                others = {r for r, _ in pads.of[fnet] if r != ref}
                if (ref[0] == "L" and len(others) == 1 and next(iter(others))[0] == "C" and stop not in pads.of[fnet]
                        and _to_ground(pads, next(iter(others)), fnet)):
                    continue                       # a shunt resonator's inductor: its far net is one capacitor to ground
            d = math.hypot(pads.xy[far][0] - sx, pads.xy[far][1] - sy)
            cands.append((d, (ref, num), far))
            if best is None or d < best[0]:
                best = (d, (ref, num), far)
        if best is None:
            raise SystemExit("routes: RF walk from %s stuck at %s" % (start, cur))
        if len(best) == 3:
            # a trap (two parts across the same two nets): the one in line with the pad the walk stands on, not the
            # one beside it whose far end happens to be nearer the stop (the high band's last trap ran the line 15 mm
            # on a slant to the outgoing switch)
            fn = pads.net[best[2]]
            par = [c for c in cands if pads.net[c[2]] == fn]
            if len(par) > 1:
                cx, cy = pads.xy[cur]
                best = min(par, key=lambda c: abs(pads.xy[c[1]][0] - cx) + abs(pads.xy[c[1]][1] - cy))
        # a part whose far end is on the stop's own net beats the nearest (a monitor's series
        # resistor sat nearer the slow stage than the slow stage's own resistor: Response 9)
        for ref, num in pads.of[net]:
            if (ref, num) == cur or (ref, num) in seen or len(best) == 1:
                continue
            nums = [n for (r, n) in pads.xy if r == ref]
            if len(nums) == 2 and ref[0] in "CRL" and not pads.dnp.get(ref):
                far = (ref, [n for n in nums if n != num][0])
                if stop in pads.of.get(pads.net[far], []):
                    best = (0.0, (ref, num), far)
                    break
        if len(best) == 1:
            out.append(best[0])
            return out
        _, near, far = best
        out += [near, far]
        seen.update([near, far])
        cur = far
    raise SystemExit("routes: RF walk from %s did not reach %s" % (start, stop))


NECK_W, NECK_L = 0.25, 0.6             # into a pad narrower than NARROW: the pad's own width for NECK_L along its axis
NARROW = 0.45


PIN_RUN = 1.4                          # a planned line's straight run out of a fine-pitch chip's pin before it may
                                       # turn: a diagonal from the pad's tip seals the pins beside it (Response 9)


def neck(pads, key, run=None):
    """For a narrow pad (a QFN or MSOP pin, the LNA's), the point NECK_L (or `run`) outside it along
    its axis, away from its part's centre; None for a pad wide enough to take the RF track."""
    w, h = pads.size[key]
    if min(w, h) >= NARROW:
        return None
    x, y = pads.xy[key]
    cx, cy = pads.centre[key[0]]
    dx, dy = x - cx, y - cy
    if abs(dx) >= abs(dy):
        d = (1.0 if dx >= 0 else -1.0, 0.0)
    else:
        d = (0.0, 1.0 if dy >= 0 else -1.0)
    L = run if run is not None else NECK_L
    return (x + d[0] * L, y + d[1] * L), min(NECK_W, min(w, h))


def fine_pin(pads, key):
    return key[0].startswith("U") and sum(1 for k in pads.xy if k[0] == key[0]) >= 16


import bank as BK


def switch_paths(pads):
    """The band banks: each ADRF5040 passes the main line between its common port (3) and its high-band throw; the
    other three bands are paths of their own, the incoming switch's throw to the outgoing one's (gen/bank.py)."""
    # rev B: the rows' integrated parts are walked through like the attenuators: a two-port filter IN 1 / OUT 2, the
    # B8666 ANT 1 / CELL 9; the GNSS chains' SAWs IN 1 / OUT 4
    for (ref, num) in list(pads.xy):
        if ref.startswith("FL") and ref not in THROUGH:
            nums = {n for (r, n) in pads.xy if r == ref}
            a, b = ("1", "9") if "9" in nums else (("1", "4") if ref[2] in "78" else ("1", "2"))
            THROUGH[ref] = {a: b, b: a}
    for h, ch in (("2", "A"), ("3", "B")):
        t = BK.CHANNELS[ch]
        r0, rfc = BK.ORDER[0], BK.SW_RFC                 # rev B: PE42540s, RFC pin 13; the main line through row A
        THROUGH["U%s06" % h] = {rfc: t[r0][0], t[r0][0]: rfc}
        THROUGH["U%s07" % h] = {t[r0][1]: rfc, rfc: t[r0][1]}
        for key in BK.ORDER[1:]:
            name = "BAND %s %s" % (key, ch)
            if not any(n == name for n, _, _ in RF_PATHS):
                RF_PATHS.append((name, ("U%s06" % h, t[key][0]), ("U%s07" % h, t[key][1])))


def throw_row_x(key):
    """The row x of a switch throw pad (ref, pin), or None if it is not one."""
    ref, pin = key
    if not (ref.startswith("U") and len(ref) == 4 and ref[1] in "23" and ref[2:] in ("06", "07")):
        return None
    ch = "A" if ref[1] == "2" else "B"
    i = 0 if ref[2:] == "06" else 1
    for band, (p1, p2, dx) in BK.CHANNELS[ch].items():
        if (p1, p2)[i] == pin:
            return PL.LINE_X[ch] + dx
    return None


def rf_points(pads, a, b, pa, pb):
    """The corners of a planned segment from pad a to pad b: an L through the row's x where either end is a switch
    throw (out along the throw's axis, then along the row), else straight."""
    xa, xb = throw_row_x(a), throw_row_x(b)
    pts = [pa]
    if xa is not None and xb is not None:
        pts += [(xa, pa[1]), (xa, pb[1])]
    elif xa is not None:
        pts += [(xa, pa[1])]
    elif xb is not None:
        pts += [(xb, pb[1])]
    pts.append(pb)
    return [p for i, p in enumerate(pts) if i == 0 or math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) > 1e-6]


# The output jacks' feeds (2026-11-26, S2c's output-match analysis, sim/output_match.py): from the ESD diode's node to
# the jack's pin at 0.15 mm (about 70 ohm with the 0.25 mm coplanar gap kept), a series L that cancels the output
# section's own shunt C (the pad's arms, the ESD, the DNP pads, the launch): row C's S22 -15.2 -> -23.4 dB in band.
OUT_FEED = {("J201", "1"): "D201", ("J301", "1"): "D301"}
OUT_FEED_W = 0.15


def _out_feed(pads, a, b, pts):
    """The jack's link split at the point beside its ESD diode's line pad: (points, index of the first narrow
    segment); the whole link at RF_W (index past the end) for any other link."""
    jack = a if a in OUT_FEED else b if b in OUT_FEED else None
    if jack is None:
        return pts, len(pts)
    d = OUT_FEED[jack]
    dk = next((k for k in pads.of.get(pads.net[jack], []) if k[0] == d), None)
    if dk is None:
        return pts, len(pts)
    dx, dy = pads.xy[dk]
    best = None
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        L2 = (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 or 1e-12
        t = max(0.0, min(1.0, ((dx - p[0]) * (q[0] - p[0]) + (dy - p[1]) * (q[1] - p[1])) / L2))
        c = (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))
        dd = math.hypot(c[0] - dx, c[1] - dy)
        if best is None or dd < best[0]:
            best = (dd, i, c)
    _, i, c = best
    out = pts[:i + 1] + [c] + pts[i + 1:]
    out = [p for k, p in enumerate(out) if k == 0 or math.hypot(p[0] - out[k - 1][0], p[1] - out[k - 1][1]) > 1e-6]
    ci = next(k for k, p in enumerate(out) if math.hypot(p[0] - c[0], p[1] - c[1]) < 1e-6)
    if b == jack:                                   # toward the jack (the walk runs balun to jack): after the split
        return out, ci
    print("   OUT FEED: %s.%s is the link's start, not its end: left at RF_W" % jack, flush=True)
    return pts, len(pts)


def rf_lines_by_plan(R, pads):
    """Each RF path: straight tracks between consecutive pads of one net (pad to pad), with a neck
    into every fine-pitch pin (a 0.29 mm track beside 0.25 mm pads at 0.5 mm pitch touches their neighbours), and
    the via fence along every segment longer than a pitch.  Returns the nets laid."""
    switch_paths(pads)
    laid = set()
    fences = []
    for name, start, stop in RF_PATHS:
        chain = walk(pads, start, stop)
        for a, b in zip(chain[0::2], chain[1::2]):
            net = pads.net[a]
            pa, pb = pads.xy[a], pads.xy[b]
            na, nb = neck(pads, a), neck(pads, b)
            if na:
                R.track(net, 0, pa, na[0], na[1]); pa = na[0]
            if nb:
                R.track(net, 0, pb, nb[0], nb[1]); pb = nb[0]
            if math.hypot(pb[0] - pa[0], pb[1] - pa[1]) < 1e-6:
                continue
            pts = rf_points(pads, a, b, pa, pb)
            keep = [pads.xy[k] for k in (a, b) if k[0].startswith("CP")]
            pts, narrow = _out_feed(pads, a, b, pts)
            for k, (p, q) in enumerate(zip(pts, pts[1:])):
                R.track(net, 0, p, q, OUT_FEED_W if k >= narrow else RF_W)
                # no fence via within 1.5 mm of a coupler's end: its coupled-port pad and the stub out of it live there
                fences.append((p, q, keep))
            laid.add(net)
    return laid, fences


def fence(R, segs, avoid):
    """Ground vias either side of each segment at FENCE_PITCH, skipping spots the grid says are
    taken (pads, other vias)."""
    n = 0
    for (x0, y0), (x1, y1), keep in segs:
        L = math.hypot(x1 - x0, y1 - y0)
        if L < FENCE_PITCH:
            continue
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        nx, ny = -uy, ux
        k = int(L / FENCE_PITCH)
        for i in range(k + 1):
            t = (L - k * FENCE_PITCH) / 2 + i * FENCE_PITCH
            for s in (1, -1):
                x, y = x0 + ux * t + s * nx * FENCE_OFF, y0 + uy * t + s * ny * FENCE_OFF
                if avoid(x, y) or any(math.hypot(x - kx, y - ky) < 1.5 for kx, ky in keep):
                    continue
                R.via("GND", x, y)
                n += 1
    return n


def via_free(R):
    """A test the fence uses: may a via go at (x, y)?"""
    vg = [R.g.g[(L, "via")] for L in range(RR.NL)]

    def ok(x, y):
        if not (R.g.x0 + 1.2 < x < PL.BOARD["w"] - 1.2 and 1.2 < y < PL.BOARD["h"] - 1.2):
            return True
        # the via's centre and the cells round it (a position between grid nodes rounds by 0.05 mm)
        return any(R.g.novia[k] or any(v[k] for v in vg) for k in R.g._disc(x, y, 0.11))
    return ok


def rf_stubs(R, pads):
    """A stub straight out of every narrow RF pin of a chip (the LO pins, the synthesizers' four
    outputs) before anything else is laid, so that each keeps its own lane and no line of a
    neighbour can cut in front of it.  Returns the pads stubbed."""
    done = set()
    for key in sorted(RF_PINS):
        if key not in pads.xy or not key[0].startswith("U"):
            continue
        n = neck(pads, key, PIN_RUN if fine_pin(pads, key) else None)
        if n is None:
            continue
        net = pads.net[key]
        if not net or net.startswith("unconnected"):
            continue
        pa = pads.xy[key]
        if any(R.items[i].what == "track" and R.items[i].seg and R.items[i].seg[0] == 0 and
               min(math.hypot(e[0] - pa[0], e[1] - pa[1]) for e in R.items[i].seg[1:3]) < 0.05
               for i in R.by_net.get(net, [])):
            continue                     # a line laid by plan already leaves this pin (gen/revb_plan: the samplers, Q0-Q3)
        copper = local_copper(R, 0, (pa[0] - 3, pa[1] - 3, pa[0] + 3, pa[1] + 3))
        if _clear_of(copper, net, pa, n[0], BB_W / 2 + RR.CLEAR):
            R.track(net, 0, pa, n[0], BB_W)
            done.add(key)
    R.stubbed = done
    return len(done)


def _corners(qa, qb, ua, ub, prefer_b):
    """The two L corners between the stub ends, the one that extends the finer pin's own axis
    first (an L whose first leg runs along a chip's pin row cuts in front of the pins beside it)."""
    c1, c2 = (qa[0], qb[1]), (qb[0], qa[1])
    along_a = c1 if ua and ua[1] else c2                              # extends a's axis
    along_b = c2 if ub and ub[1] else c1                              # extends b's axis
    first = along_b if (prefer_b and ub) or not ua else along_a
    return [first, c2 if first == c1 else c1]                         # both, always


def _plan_joins(R, net, L, pa, pb):
    """Whether tracks of `net` laid by plan on layer L already end at both pa and pb (within 0.05 mm)."""
    ends = [e for i in R.by_net.get(net, []) if R.items[i].what == "track" and R.items[i].seg and R.items[i].seg[0] == L
            for e in R.items[i].seg[1:3]]
    return all(any(math.hypot(e[0] - p[0], e[1] - p[1]) < 0.05 for e in ends) for p in (pa, pb))


def pair_lines_by_plan(R, pads):
    """PAIR_PATHS as straight BB_W tracks on the top layer: out of each fine-pitch pad along its
    axis first (a line that leaves a 0.25 mm pad at an angle grazes the pin beside it), then
    straight to the far end, or an L through either corner when the straight line is not clear;
    each segment checked exactly against the copper already there.  A line that fits no way is
    left to the router and named with what was in its way.  Returns (segments laid, left)."""
    laid, left = 0, []
    for name, start, stop in PAIR_PATHS + tap_paths(pads):
        if start not in pads.xy or stop not in pads.xy:
            left.append("%s: no such pad" % name)
            continue
        try:
            chain = walk(pads, start, stop)
        except SystemExit as e:
            left.append("%s: %s" % (name, e))
            continue
        # the layer: the parts' own side (round seven: the taps and test jacks below lie on B.Cu); parts on both sides
        # are the router's (a through-hole jack takes its partner's side)
        sides = {pads.layer[k[0]] for k in chain if "THT" not in pads.fp.get(k[0], "") and "MMCX" not in pads.fp.get(k[0], "")}
        if len(sides) > 1:
            left.append("%s: its parts are on both sides" % name)
            continue
        L = sides.pop() if sides else 0
        for a, b in zip(chain[0::2], chain[1::2]):
            net = pads.net[a]
            pa, pb = pads.xy[a], pads.xy[b]
            if math.hypot(pb[0] - pa[0], pb[1] - pa[1]) < 1e-6:
                continue
            if _plan_joins(R, net, L, pa, pb):
                continue                 # gen/revb_plan already lays this piece (the squarer's OUT1- to C106)
            box = (min(pa[0], pb[0]) - 3, min(pa[1], pb[1]) - 3, max(pa[0], pb[0]) + 3, max(pa[1], pb[1]) + 3)
            copper = local_copper(R, L, box)
            # a 50 ohm line where 0.29 mm fits, else 0.2 mm (the RX coupler's isolated port had no room: build 18)
            for width in ((RF_W, BB_W) if name in RF_PAIRS else (BB_W,)):
                need = width / 2 + RR.CLEAR
                why = []
                ok = lambda p, q: _clear_of(copper, net, p, q, need, why) and _keep_free(R, L, p, q)
                # the stubs: NECK_L straight out of a narrow pad, along its axis (a coupler's own copper
                # ends inside its pads and is not in the way of a stub out of one)
                stubbed = getattr(R, "stubbed", set())
                own = [c for c in copper if not (c[4].startswith("copper ") and c[4].split()[1] in (a[0], b[0]))]

                def stub_of(key, pk):
                    """The run out of the pad: the fan band's depth at a fine pin if that is clear, else
                    the short neck; None for a wide pad."""
                    for run in ((PIN_RUN, 0.9, NECK_L) if fine_pin(pads, key) else (None,)):
                        n = neck(pads, key, run)
                        if n is None:
                            return None, pk
                        if key in stubbed or (_clear_of(own, net, pk, n[0], need, why) and _keep_free(R, L, pk, n[0])):
                            return n, n[0]
                    return False, pk
                na, qa = stub_of(a, pa)
                nb, qb = stub_of(b, pb)
                stubs = [(pa, qa, a[0])] if na and a not in stubbed else []
                stubs += [(pb, qb, b[0])] if nb and b not in stubbed else []
                if na is False or nb is False:
                    pts = None
                    continue
                pts = None
                if ok(qa, qb):
                    pts = [qa, qb]
                else:
                    ua = (qa[0] - pa[0], qa[1] - pa[1]) if na else None
                    ub = (qb[0] - pb[0], qb[1] - pb[1]) if nb else None
                    nb_pins = sum(1 for k in pads.xy if k[0] == b[0])
                    na_pins = sum(1 for k in pads.xy if k[0] == a[0])
                    for c in _corners(qa, qb, ua, ub, nb_pins >= na_pins):
                        why = []
                        if ok(qa, c) and ok(c, qb):
                            pts = [qa, c, qb]
                            break
                if pts is not None:
                    break
            if pts is None:
                left.append("%s: %s.%s -> %s.%s (%s)" % (name, a[0], a[1], b[0], b[1], ", ".join(sorted(set(why))[:6])))
                continue
            for p, q, _ in stubs:
                R.track(net, L, p, q, min(width, NECK_W) if name in RF_PAIRS else BB_W)   # a pin's own width out of it
            R.polyline(net, L, pts, width)
            laid += 1
        if name in LO_PAIRS:
            laid += choke_stubs(R, pads, chain, left, name)
    return laid, left


def choke_stubs(R, pads, chain, left, name):
    """Each LO leg's pull-up choke (gen/placement.lo_blocks stands it beside its leg's
    synthesizer-side block, outboard): a straight stub from its pad to that block's pad, laid
    with the leg so both legs carry the same stub."""
    n = 0
    for key in chain:
        net = pads.net[key]
        for other in pads.of[net]:
            if other[0][0] != "L" or other in chain:
                continue
            near = min((k for k in chain if pads.net[k] == net), key=lambda k: math.hypot(pads.xy[k][0] - pads.xy[other][0],
                                                                                       pads.xy[k][1] - pads.xy[other][1]))
            if near != key:
                continue
            a, b = pads.xy[other], pads.xy[key]
            box = (min(a[0], b[0]) - 3, min(a[1], b[1]) - 3, max(a[0], b[0]) + 3, max(a[1], b[1]) + 3)
            why = []
            if _clear_of(local_copper(R, 0, box), net, a, b, CHOKE_W / 2 + RR.CLEAR, why) and _keep_free(R, 0, a, b):
                R.track(net, 0, a, b, CHOKE_W)
                n += 1
            else:
                left.append("%s: the choke %s.%s -> %s.%s (%s)" % (name, other[0], other[1], key[0], key[1], ", ".join(sorted(set(why)))))
    return n


CHOKE_W = 0.25                         # an LO pull-up choke's stub to its line


# ---------------------------------------------------------------------------------------------
# the supply pours on In2 (board mm), each a polygon; a via of the net inside it joins it
import outline as _O
_W, _CS, _SS, (_TX0, _TX1, _TY) = _O.W, _O.COLD_SLOT_Y, _O.SMA_SLOT_Y, _O.TONGUE
_ST = _O.STRIP                                                          # rev B: the GNSS strip below the cold slot
_BR = next(br for br in _O.COLD_BRIDGES if br[1] - br[0] > 10)          # the centre bridge
_UX = PL.ANCHORS["U410"][0]                                              # the rail monitor (the +3V3 pour's notch)
IN2_POURS = {
    # The supplies' pours on In2, each where its loads are (one polygon a net: routing.PLANES).  The centre column
    # between the two filter banks is left to the ground fill: the pMCU's lines run north-south there (the first
    # route on the T-shaped board failed about 40 of them with In2 there all pour).
    # +3V3: the tongue and the cold end's strip, with a notch in front of the centre bridge for the nets crossing it
    # rev B (2026-11-24): and a notch round the rail monitor U410's sense pins (B.Cu): a box over its south and east
    # pins (from 0.4 mm left of its centre to 3.4 mm right, from y 16.9) opening into a 2.5 mm channel along the pour's
    # south edge from the centre bridge's notch to 6 mm right of it, past the RF shunt R495.  With In2 all pour there, the sense lines had B.Cu alone
    # under U410, where the LDOs above leave few via spots, and +3V3_RF or +3V3_PLL was walled in at U410's pins in
    # most routes.  The +3V3 vias of U410's VS pins, C490 and the LDOs' inputs stay in the pour.
    "+3V3": [(_TX0 + 0.5, 0.5), (_TX1 - 0.5, 0.5), (_TX1 - 0.5, _TY + 0.5), (_W - 0.5, _TY + 0.5), (_W - 0.5, _CS - 0.5)]
            + ([(_UX + 6.0, _CS - 0.5), (_UX + 6.0, _CS - 3.0), (_UX + 3.4, _CS - 3.0), (_UX + 3.4, _O.gy(16.9)), (_UX - 0.4, _O.gy(16.9)),
                (_UX - 0.4, _CS - 3.0), (_BR[1] + 1.0, _CS - 3.0)] if os.environ.get("DRONECHIRP_U410_NOTCH", "1") == "1" else
               [(_BR[1] + 1.0, _CS - 0.5)])
            + [(_BR[1] + 1.0, _TY + 1.5), (_BR[0] - 1.0, _TY + 1.5), (_BR[0] - 1.0, _CS - 0.5),
               (0.5, _CS - 0.5), (0.5, _TY + 0.5), (_TX0 + 0.5, _TY + 0.5)],
    # +2V5_CML: the flip-flops, their feeds and gates, the fanout: a band under the cold slot, notched at the bridge's exit
    # rev B (2026-11-24): a block under each flip-flop and its legs (y 59.6-67), joined by a bar under the fanout, and a
    # 3 mm stem from the lane-1 bridge (x 62-69) down beside lane 1's cans.  The centre of the row (x 30-50, y < 65.8)
    # and the whole strip are In2 ground: the GNSS chains' exits to the samplers' D pins and the fanout's Q0 and Q2 run
    # there on In2.  (The first rev B pour was a full-width band from y 53.5 with its stem up the strip's middle: every
    # sampler-row In2 crossing and the centre bridge's In2 lanes were shut.)
    "+2V5_CML": [(63.0, _CS + 0.0), (66.0, _CS + 0.0), (66.0, _O.gy(59.6)), (_W - 0.5, _O.gy(59.6)), (_W - 0.5, _O.gy(67.0)), (0.5, _O.gy(67.0)),
                 (0.5, _O.gy(59.6)), (30.0, _O.gy(59.6)), (30.0, _O.gy(65.8)), (50.0, _O.gy(65.8)), (50.0, _O.gy(59.6)), (63.0, _O.gy(59.6))],
    # +3V3_PLL: under the PLL
    "+3V3_PLL": [(_W / 2 - 6.0, _CS + _ST + 17.0), (_W / 2 + 6.0, _CS + _ST + 17.0), (_W / 2 + 6.0, _CS + _ST + 29.0),
                 (_W / 2 - 6.0, _CS + _ST + 29.0)],
    # +3V3_RF: the detectors, attenuators and amplifier options, across the far end of the zone
    "+3V3_RF": [(0.5, _SS - 25.0), (_W - 0.5, _SS - 25.0), (_W - 0.5, _SS - 0.8), (0.5, _SS - 0.8)],
}
if os.environ.get("DRONECHIRP_RF_NOTCH", "1") == "1":
    # rev B (2026-11-24): +3V3_RF's pour stops short of the centre column below the pMCU (x 29-51, to 6 mm above the SMA
    # slot), a U round the notch: its loads there are none, and the pMCU's lines south (the detectors' and attenuators'
    # lines, the SWD header, the ADC dividers) had no In2 to leave by, the pour's edge cutting across the pMCU's pins
    IN2_POURS["+3V3_RF"] = [(0.5, _SS - 25.0), (29.0, _SS - 25.0), (29.0, _SS - 6.0), (51.0, _SS - 6.0),
                            (51.0, _SS - 25.0), (_W - 0.5, _SS - 25.0), (_W - 0.5, _SS - 0.8), (0.5, _SS - 0.8)]
# A second +3V3 pour in the centre column (the heater gates, the op-amp, the pMCU and its parts) was tried on
# 2026-11-24 and is off: side by side on one placement, the first pass left 52 nets in pieces with it and 44 without,
# the pMCU's own lines having no In2 under it to leave by.  DRONECHIRP_3V3_CENTRE=1 brings it back for a trial.
IN2_EXTRA = {"+3V3": [[(32.5, _O.gy(93.0)), (47.5, _O.gy(93.0)), (47.5, _SS - 25.5), (32.5, _SS - 25.5)]]} \
    if os.environ.get("DRONECHIRP_3V3_CENTRE", "0") == "1" else {}
if os.environ.get("DRONECHIRP_3V3_TONGUE", "0") != "1":
    # round seven (2026-11-25, the routing rework): no +3V3 pour under the tongue.  Its In2 is ground fill and J1's pin
    # field's escapes take it: round seven's first campaign left about 40 nets unjoined, the cold end's on F.Cu and B.Cu
    # alone (In2 there all +3V3 pour) with round seven's S lines, buffers and connectors added; the tongue holds seven
    # +3V3 pads (U401, U515 and their capacitors), which tracks reach.  The pour keeps the cold end's two strips, either
    # side of the centre bridge's notch, joined by the router (DRONECHIRP_3V3_TONGUE=1: the pour as it was)
    _p = IN2_POURS["+3V3"]
    _right = [q for q in _p if q[0] >= _BR[1] + 1.0 - 1e-6 and q[1] >= _TY + 0.5 - 1e-6]
    IN2_POURS["+3V3"] = [(_BR[1] + 1.0, _TY + 0.5)] + [q for q in _right if q != (_BR[1] + 1.0, _TY + 0.5)]
    IN2_EXTRA.setdefault("+3V3", []).append([(0.5, _TY + 0.5), (_BR[0] - 1.0, _TY + 0.5), (_BR[0] - 1.0, _CS - 0.5),
                                             (0.5, _CS - 0.5)])
if os.environ.get("DRONECHIRP_NO_BAR", "0") == "1":
    # trial: no +2V5_CML bar under the fanout; the two blocks are separate pours the router joins, and In2 is ground
    # across the middle of the flip-flop row for the north-south lines
    IN2_POURS["+2V5_CML"] = [(63.0, _CS), (66.0, _CS), (66.0, _O.gy(59.6)), (_W - 0.5, _O.gy(59.6)), (_W - 0.5, _O.gy(67.0)), (50.0, _O.gy(67.0)),
                             (50.0, _O.gy(59.6)), (63.0, _O.gy(59.6))]
    IN2_EXTRA["+2V5_CML"] = [[(0.5, _O.gy(59.6)), (30.0, _O.gy(59.6)), (30.0, _O.gy(67.0)), (0.5, _O.gy(67.0))]]


import rev as REV
if REV.RC3:
    # ---- RC3 (docs/RC3_PLAN.md D1, D4; Pod layout agent 9, 2026-12-01): the supplies as planned copper ----------------
    # +2V5_CML: one In2 piece.  The lane-1 bridge's crossing as RC2.1's (x 63-66: no conductance added to the cold slot);
    # the stem 5 mm wide inside the zone (x 61-66, from 0.5 mm under the slot; RC2.1's was 3 mm); a block under each
    # transmit flip-flop as before (y 59.6-67); and across the flip-flop row a piece 5 mm high (y 62-67, x 30-50; RC2.1's
    # bar was 1.2 mm high, 16.7 squares, 26 mV of the rail's 94).  The clock pairs CLK_Q0 and CLK_Q2 keep In2 north of
    # y 61.5 in the row (gen/rc3_lanes.json); no other In2 track may cross the piece (rc3 rails are laid before signals).
    # (Pod layout agent 10) the piece starts 1.7 mm north of the slot, in the +3V3 pour's channel (y 21-23.5), so the
    # F.Cu feed from R496 joins it by three vias there (gen/rc3_supply.py) and not on the bridge (no F.Cu across it)
    # (a23 TX1 helper, 2026-12-10, the coordinator's 22:05 ruling: TX1's in5_split crossings) the stem moved east so that
    # TX1 crosses lane 1's bridge on In2 west of it (x ~63.4, inside P29's window x 62.95-64.85) after an In3 run under
    # ground only: on the bridge x 65.5-67.9 (2.4 mm; it was 63-66, 3 mm: no copper added to the cold slot), the same
    # 2.4 mm down to y 41 (west of it TX1's In2 and its via pair to F.Cu, whose ground vias stand west of x 65.2), then
    # x 61-67.9 to the blocks; east of it on the bridge 1.1 mm for the router's +3V3 feed south (x ~68.4).  North of the
    # slot a finger x 64.3-67.0 from y 22.1 (in U410's notch) lands rc3_supply's F.Cu feed vias (64.95, 22.8) and
    # (65.65, 22.8), 0.65 mm inside (routing.PLANE_MARGIN): since COLD_GROW they had stood in the notch's ground and the
    # router fed the stem by 0.2 mm tracks.  P2C_CLK's via pair (65.7, 26.2) (66.3, 25.6) and its In3 run down x 66-66.8
    # lie under the finger and the stem to its end in the block: no zone edge on its In3 (in5_split)
    IN2_POURS["+2V5_CML"] = [(64.3, 22.1), (67.0, 22.1), (67.0, _CS - 1.7), (67.9, _CS - 1.7), (67.9, _O.gy(59.6)), (_W - 0.5, _O.gy(59.6)),
                             (_W - 0.5, _O.gy(67.0)), (0.5, _O.gy(67.0)), (0.5, _O.gy(59.6)), (30.0, _O.gy(59.6)), (30.0, _O.gy(62.0)),
                             (50.0, _O.gy(62.0)), (50.0, _O.gy(59.6)), (61.0, _O.gy(59.6)), (61.0, 41.0), (65.5, 41.0), (65.5, 27.4), (64.3, 27.4)]


# (pod agent 24, 2026-12-13; the coordinator's ruling on the +2V5_CML find) RC3 netlist revision 10's lane-1 heater link
# Net-(R509-Pad2) (gen/rc3_split.HTR1_ROUTES) crosses the +2V5_CML stem on In2 (its 1.0 mm diagonal (67.5, 38.7) -
# (65.7, 40.5) and its vias at x 67.75): with the stem as the TX1 helper drew it (x 65.5-67.9 down to y 41.0) the pour
# filled as two pieces, the feed (R496.2) and U410.1 cut off from every load (KiCad's GetConnectedItems takes a zone as one
# item and hid it; tools/rc3/zone_pieces.py tests the filled pieces).  On a revision-10 netlist the stem's west edge takes a
# lobe west of the crossing, x CML_LOBE[0]-65.5, y CML_LOBE[1]-41.0, into the block below: the fill passes round the
# diagonal's west end, and P2C_CLK's In3 diagonal lies under the pour whole (it left the stem's edge at x 65.5 before);
# TX1's via pair (y 38.3) and the ground via (64.9, 38.3) stay outside.  A stem without that edge: nothing changes
CML_LOBE = (63.35, 38.85)


def cml_lobe(poly):
    """+2V5_CML's In2 outline with the revision-10 lobe, or the outline as it is when its stem has no west edge from
    (65.5, 41.0) to (65.5, 27.4)"""
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        if abs(a[0] - 65.5) < 1e-6 and abs(b[0] - 65.5) < 1e-6 and abs(a[1] - 41.0) < 1e-6 and b[1] < CML_LOBE[1]:
            x0, y0 = CML_LOBE
            return list(poly[:i]) + [(x0, 41.0), (x0, y0), (65.5, y0)] + list(poly[i + 1:])
    return poly


def supply_pours(R, r10=False):
    for net, poly in IN2_POURS.items():
        if r10 and net == "+2V5_CML":
            lob = cml_lobe(poly)
            print("copper: +2V5_CML's In2 stem %s (revision 10: the lane-1 heater link's crossing)" % (
                "with its lobe x %.2f-65.5, y %.2f-41.0" % CML_LOBE if lob != poly else "as drawn (no stem edge at x 65.5)"),
                flush=True)
            poly = lob
        polys = [poly] + IN2_EXTRA.get(net, [])
        for p in polys:
            R.zone(net, pcbnew.In2_Cu, p, priority=2 if "PLL" in net else 1, clearance=0.2, min_width=0.25, item=True,
                   name=net + " In2", block_vias=False)
        RT.PLANES[net] = [list(p) for p in polys]   # the real outlines: routing.inside_margin keeps off their edges


# The RF launches' voids (Prompt 32: "make sure that all 5-6 GHz connectors have proper capacitance and
# inductance in the gerbers").  Measured in build 36's gerbers: the SMA centre pins' rings were gone from the
# inner layers (Prompt 31) but the planes came to 0.90 mm of the pin, a 1.8 mm antipad, because the DRC rule
# meant to hold them off never matched; and the 2.0 mm top pad sat over In1 at 0.21 mm (about 0.4 pF).  A
# rule area that forbids copper fill is explicit and lands in the gerbers whatever the DRC engine thinks:
#   - each 5.8 GHz SMA: a circle of LAUNCH_R round the centre pin on In1, In2 and B.Cu.  The coax through
#     the board is then 60/sqrt(4.4) ln(4.4/1.3) = 35 ohm over 1.6 mm (0.065 lambda): |Gamma| about 0.15,
#     14-16 dB return loss, 0.1 dB; the ground legs' pads (inner edge 2.5 mm from the centre) cap the radius;
#   - the 5.8 GHz U.FL taps' centre pads and the ADL5611s' 1.3 x 0.9 mm RF pads: In1 relieved under the pad
#     with VOID_MARGIN round it, so the pad sees In2 at 1.3 mm instead of In1 at 0.21 (0.04 pF for 0.2;
#     "ground relief", ADI's own evaluation boards).  Not the 0402 blocks (0.03 pF), the balun or the
#     couplers' 0.29 mm pads.
from rf_launch import LAUNCH_SMAS, LAUNCH_R, LAUNCH_PAD_OD, LAUNCH_CLEAR, RELIEF_PADS, VOID_MARGIN   # shared with tools/launch_check.py


def rf_voids(R, pads):
    """Rule areas (no copper fill) round the SMA launches on the inner and back layers (LAUNCH_R), round the
    centre pad on the top layer (LAUNCH_PAD_OD / 2 + LAUNCH_CLEAR, the pour's clearance to the pad, which the
    launch's capacitance is mostly made of), and under the RF pads on In1 (above).  Returns the count."""
    import math
    n = 0
    for ref in LAUNCH_SMAS:
        if (ref, "1") not in pads.xy:
            continue
        cx, cy = pads.xy[(ref, "1")]
        pts = [(cx + LAUNCH_R * math.cos(2 * math.pi * k / 48), cy + LAUNCH_R * math.sin(2 * math.pi * k / 48)) for k in range(48)]
        for layer in (pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu):
            R.void(layer, pts, name="launch %s" % ref)
            n += 1
        if LAUNCH_CLEAR > 0.25:                      # the top pour kept off the centre pad (docs/LAUNCH.md section 5)
            r = LAUNCH_PAD_OD / 2 + LAUNCH_CLEAR
            pts = [(cx + r * math.cos(2 * math.pi * k / 48), cy + r * math.sin(2 * math.pi * k / 48)) for k in range(48)]
            R.void(pcbnew.F_Cu, pts, name="launch %s top" % ref)
            n += 1
    for ref, num in RELIEF_PADS:
        if (ref, num) not in pads.xy:
            continue
        cx, cy = pads.xy[(ref, num)]
        w, h = pads.size[(ref, num)] if hasattr(pads, "size") and (ref, num) in pads.size else (1.3, 1.0)
        hw, hh = w / 2 + VOID_MARGIN, h / 2 + VOID_MARGIN
        R.void(pcbnew.In1_Cu, [(cx - hw, cy - hh), (cx + hw, cy - hh), (cx + hw, cy + hh), (cx - hw, cy + hh)], name="relief %s.%s" % (ref, num))
        n += 1
    print("copper: %d RF launch voids (rule areas without copper fill)" % n, flush=True)
    return n



def ground_fills(R):
    """GND on In1 (solid) and as fills on F.Cu, In2 and B.Cu, filled last by gen/board.py.

    The top, In1 and In2 ground joins every pad SOLIDLY (Prompt 32, from the SyzygyRadioBoard checklist): a
    thermal relief's four spokes are inductors at 5.8 GHz, and the balun's ground pad, the ESD shunts, the
    49.9 ohm loads, the LNA's ground pins and the SMAs' legs all return RF through them.  Reflow does not
    care; the one part soldered at home, the socket on the back, keeps thermal reliefs on every layer by its
    own pads' setting (gen/footprints.rpi_socket), and the back fill stays thermal."""
    W, H = PL.BOARD["w"], PL.BOARD["h"]
    whole = [(0, 0), (W, 0), (W, H), (0, H)]
    if getattr(_O, "X_MIN", 0.0):               # (the west bulge) the planes reach the lobe
        whole = [(_O.X_MIN, 0), (W, 0), (W, H), (_O.X_MIN, H)]
    R.zone("GND", pcbnew.In1_Cu, whole, priority=0, clearance=0.2, min_width=0.2, item=False, name="GND plane", connect="solid")
    R.zone("GND", pcbnew.In2_Cu, whole, priority=0, clearance=0.2, min_width=0.25, item=False, name="GND In2", connect="solid")
    # six layers (round seven): In3 a ground fill round its tracks (the near reference of In2's RF crossings, kept clear
    # under them), In4 a second ground plane, both over the regulated zone only (gen/outline.ZONE, the GNSS strip and the
    # rows): over the whole board the cold end and the SMA end became better fins, and in prop wash at 0 C the four
    # loops needed 7.56 W against the 7.2 W budget (sim/thermal.sheet; the four-layer board 7.09 W).  Outside the zone
    # In3 carries tracks only (the S lines' escape), In4 nothing
    # In4 is held BI.IN4_BELT off each slot (gen/board_info.py has the figures)
    zx0, zx1, zy0, zy1 = _O.ZONE
    zone_rect = [(zx0, zy0), (zx1, zy0), (zx1, zy1), (zx0, zy1)]
    b4 = BI.IN4_BELT
    in4_rect = [(zx0, zy0 + b4), (zx1, zy0 + b4), (zx1, zy1 - b4), (zx0, zy1 - b4)]
    R.zone("GND", pcbnew.In3_Cu, zone_rect, priority=0, clearance=0.2, min_width=0.25, item=False, name="GND In3", connect="solid")
    R.zone("GND", pcbnew.In4_Cu, in4_rect, priority=0, clearance=0.2, min_width=0.2, item=False, name="GND In4", connect="solid")
    zf = R.zone("GND", pcbnew.F_Cu, whole, priority=0, clearance=0.2, min_width=0.25, item=False, name="GND top", connect="solid")
    zb = R.zone("GND", pcbnew.B_Cu, whole, priority=0, clearance=0.2, min_width=0.25, item=False, name="GND bottom")
    if BRIDGE_CUT:
        zi2 = next((z for z in R.board.Zones() if z.GetZoneName() == "GND In2"), None)
        n = 0
        for z, lay in ((zf, "F"), (zi2, "In2"), (zb, "B")):
            if z is None:
                continue
            for (x0, y0, x1, y1) in bridge_cuts(lay):
                ol = z.Outline()
                h = ol.NewHole(0)
                for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
                    q = R.P(x, y)
                    ol.Append(q.x, q.y, 0, h)
                n += 1
        print("copper: %d ground-fill cut-outs over the slots' bridges (pod power helper, pw5d)" % n, flush=True)


# (pod power helper, pw5d, the coordinator, 2026-11-27) The slots' inner bridges (gen/outline's COLD_BRIDGES and
# SMA_BRIDGES away from the board's edges, across each slot's own y span) carry no ground fill on F.Cu, In2 or B.Cu:
# pw5b's fills covered 50-85 % of them (tools/podfix/bridge_copper.py) where sim/thermal.py's tables have 0-40 %
# (P2f 10.4 ps as laid against the 4.6 ps gate; 3.8 ps with these cuts).  In1 stays whole (every line's reference),
# In3/In4 are held off the slots already.  Cut-outs in the GND zones, not rule areas: a no-fill rule area would cut
# lane 1's In2 supply pour on the x 62-69 bridge too.  Tracks and vias stay.  On the two RF launch bridges (OUT_A at
# x 14, OUT_B at x 66: CPWG, 0.25 mm gap, fence vias at +-0.845 mm, sim/em_lib/launch_sma) F.Cu keeps its ground within
# CPWG_KEEP of the line's centre; REF IN (x 34) and PPS IN (x 46) are no launches (rf_launch.LAUNCH_SMAS): cut whole.
BRIDGE_CUT = os.environ.get("DRONECHIRP_BRIDGE_CUT", "1") == "1"
CPWG_KEEP = 1.35
CPWG_LINES = {(12.0, 16.0): 14.0, (64.0, 68.0): 66.0}


def bridge_cuts(layer):
    """The ground-fill cut-outs on a layer ("F", "In2", "B"), board mm (x0, y0, x1, y1)."""
    out = []
    for y0, bridges, kind in ((_O.COLD_SLOT_Y, _O.COLD_BRIDGES, "cold"), (_O.SMA_SLOT_Y, _O.SMA_BRIDGES, "sma")):
        y1 = y0 + _O.SLOT_W
        for x0, x1 in bridges:
            if x0 <= 0.0 or x1 >= _O.W:
                continue                          # (the edge bridges: the board's edge keep-back already)
            xc = CPWG_LINES.get((x0, x1)) if kind == "sma" else None
            if layer == "F" and xc is not None:
                out += [(x0, y0, xc - CPWG_KEEP, y1), (xc + CPWG_KEEP, y0, x1, y1)]
            else:
                out.append((x0, y0, x1, y1))
    return out


# ---------------------------------------------------------------------------------------------
# exact geometry for the planned lines (a grid judges a line at any angle only to within its pitch)
def local_copper(R, L_, box, round_pads=False):
    """The copper on grid layer L_ (pads as their bounding boxes, tracks, vias) inside `box`
    (board mm), for exact clearance checks of planned lines: [(net, kind, shape, bbox, what)].
    Zones are left out: a fill backs off round whatever is laid in it.  round_pads (agent 13, for lay_slow only): a
    circular pad as its disc, as the router sees it (its bounding box refused trial copper beside mounting holes and
    SMA legs that the router had laid legally in the same state)."""
    lid = RT.LAYERS[L_]
    bx0, by0, bx1, by1 = box
    out = []

    def bbox(x0, y0, x1, y1):
        return (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))

    def near(b):
        return b[0] <= bx1 and b[2] >= bx0 and b[1] <= by1 and b[3] >= by0

    for fp in R.board.GetFootprints():
        bars = RT.ring_bars(fp, R.B)
        for p in fp.Pads():
            if not p.IsOnLayer(lid):
                continue
            if bars is not None:                       # a shield can's ring: its four bars, not its bounding box
                for b in bars:
                    if near(b):
                        out.append((p.GetNetname(), "rect", b, b, "%s.%s" % (fp.GetReference(), p.GetNumber())))
                continue
            bb = p.GetBoundingBox()
            x0, y0 = R.B(pcbnew.VECTOR2I(bb.GetX(), bb.GetY()))
            x1, y1 = R.B(pcbnew.VECTOR2I(bb.GetRight(), bb.GetBottom()))
            b = bbox(x0, y0, x1, y1)
            if near(b):
                if round_pads and p.GetShape(lid) == pcbnew.PAD_SHAPE_CIRCLE:
                    cx, cy = R.B(p.GetPosition())
                    out.append((p.GetNetname(), "disc", (cx, cy, (b[2] - b[0]) / 2), b,
                                "%s.%s" % (fp.GetReference(), p.GetNumber())))
                else:
                    out.append((p.GetNetname(), "rect", b, b, "%s.%s" % (fp.GetReference(), p.GetNumber())))
        for it in fp.GraphicalItems():
            if it.GetClass() == "PCB_SHAPE" and it.GetLayer() == lid and it.GetShape() == pcbnew.SHAPE_T_SEGMENT:
                a, c = R.B(it.GetStart()), R.B(it.GetEnd())
                hw = pcbnew.ToMM(it.GetWidth()) / 2
                b = (min(a[0], c[0]) - hw, min(a[1], c[1]) - hw, max(a[0], c[0]) + hw, max(a[1], c[1]) + hw)
                if near(b):
                    for net, p0, p1 in RT.copper_split(fp, a, c, R.B):
                        bb2 = (min(p0[0], p1[0]) - hw, min(p0[1], p1[1]) - hw, max(p0[0], p1[0]) + hw, max(p0[1], p1[1]) + hw)
                        out.append((net, "seg", (p0, p1, hw), bb2, "copper " + fp.GetReference()))
    for t in R.board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            x, y = R.B(t.GetPosition())
            r = pcbnew.ToMM(t.GetWidth(lid)) / 2
            b = (x - r, y - r, x + r, y + r)
            if near(b):
                out.append((t.GetNetname(), "disc", (x, y, r), b, "via"))
        elif t.GetLayer() == lid:
            a, c = R.B(t.GetStart()), R.B(t.GetEnd())
            hw = pcbnew.ToMM(t.GetWidth()) / 2
            b = (min(a[0], c[0]) - hw, min(a[1], c[1]) - hw, max(a[0], c[0]) + hw, max(a[1], c[1]) + hw)
            if near(b):
                out.append((t.GetNetname(), "seg", (a, c, hw), b, "track"))
    return out


def _clear_of(copper, net, a, b, need, why=None):
    """Is the segment a-b (its centre line) at least `need` from every copper of another
    net in `copper` (local_copper())?  `why`: a list to collect what is in the way."""
    sx0, sy0 = min(a[0], b[0]) - need, min(a[1], b[1]) - need
    sx1, sy1 = max(a[0], b[0]) + need, max(a[1], b[1]) + need
    for n, kind, sh, bb, what in copper:
        if n == net or bb[0] > sx1 or bb[2] < sx0 or bb[1] > sy1 or bb[3] < sy0:
            continue
        if kind == "disc":
            d = _pt_seg((sh[0], sh[1]), a, b) - sh[2]
        elif kind == "seg":
            d = _seg_seg(a, b, sh[0], sh[1]) - sh[2]
        else:
            pts = [(sh[0], sh[1]), (sh[2], sh[1]), (sh[2], sh[3]), (sh[0], sh[3])]
            if RT.point_in_poly(a[0], a[1], pts) or RT.point_in_poly(b[0], b[1], pts):
                d = 0.0
            else:
                d = min(_seg_seg(a, b, pts[i - 1], pts[i]) for i in range(len(pts)))
        if d < need:
            if why is None:
                return False
            why.append("%s %s" % (what, n.split("/")[-1]))
    return not why


def _keep_free(R, L, a, b):
    kl = R.g.keep[L]
    return not any(kl[k] for k in R.g.shape_cells(("seg", a[0], a[1], b[0], b[1], 0.0), RR.PITCH * 0.51))


FANOUT_FALLBACK = set(os.environ.get("DRONECHIRP_FANOUT_FALLBACK", "U410,U411,U412,U504,U905").split(","))


def _via_free(R, copper, net, x, y):
    """A via of `net` at (x, y): clear of other nets' copper on every layer (exact), and
    where the grid allows a drill (not too near another) inside the board."""
    if not (R.g.x0 + 1.0 <= x < R.g.x0 + R.g.w - 1.0 and 1.0 <= y < R.g.h - 1.0):
        return False
    k = R.g.k(x, y)
    if R.g.novia[k]:
        return False
    need = RT.VIA[0] / 2 + RR.CLEAR
    return all(_clear_of(copper[L], net, (x, y), (x, y), need) for L in range(RR.NL))


def _pt_seg(p, a, b):
    return RT.pt_seg(p, a, b)


def _seg_seg(p, q, a, b):
    def side(o, x, y):
        return (x[0] - o[0]) * (y[1] - o[1]) - (x[1] - o[1]) * (y[0] - o[0])
    if side(p, q, a) * side(p, q, b) < 0 and side(a, b, p) * side(a, b, q) < 0:
        return 0.0
    return min(_pt_seg(p, a, b), _pt_seg(q, a, b), _pt_seg(a, p, q), _pt_seg(b, p, q))


# ---------------------------------------------------------------------------------------------
# exposed pads: the ground pins tied into the paddle
def ep_ties(R, pads, width=0.2):
    """From every ground pin of a chip with an exposed pad, a short tie into the paddle: straight
    in past the pad's tip, then to the nearest point 0.3 mm inside the paddle (a corner pin is not
    opposite the paddle, and a straight diagonal from it would graze the pin beside it).  Each tie
    is checked exactly against the other nets' pads; one that does not fit is left to the router
    and named.  Returns (ties, left)."""
    n, left = 0, []
    for ref, shape in R.ep_shape.items():
        _, cx, cy, hw, hh, ang = shape
        copper = local_copper(R, 0, (cx - 5, cy - 5, cx + 5, cy + 5))
        need = width / 2 + RR.CLEAR
        for (r, num), xy in pads.xy.items():
            if r != ref or pads.net[(r, num)] != "GND":
                continue
            w, h = pads.size[(r, num)]
            if min(w, h) >= 1.5:
                continue                              # the paddle itself
            px, py = xy
            dx, dy = px - cx, py - cy
            if abs(dx) >= abs(dy):
                u = (-1.0 if dx > 0 else 1.0, 0.0)    # inward
                tip = w / 2
            else:
                u = (0.0, -1.0 if dy > 0 else 1.0)
                tip = h / 2
            a = (px + u[0] * (tip + 0.1), py + u[1] * (tip + 0.1))
            tx = min(max(px, cx - hw + 0.3), cx + hw - 0.3)      # a corner pin: clamped to the paddle
            ty = min(max(py, cy - hh + 0.3), cy + hh - 0.3)
            if u[0]:
                tx = cx - hw + 0.3 if u[0] > 0 else cx + hw - 0.3   # the paddle's near edge, 0.3 inside
            else:
                ty = cy - hh + 0.3 if u[1] > 0 else cy + hh - 0.3
            b = (tx, ty)
            if _clear_of(copper, "GND", (px, py), a, need) and _clear_of(copper, "GND", a, b, need):
                R.polyline("GND", 0, [(px, py), a, b], width)
                n += 1
            else:
                left.append("%s.%s" % (r, num))
    return n, left


# ---------------------------------------------------------------------------------------------
# the fan-outs (OWLternating Current's gen/routes.py, 2026-10-09)
def is_rail(net):
    return net == "GND" or net.startswith("+") or net.endswith("VBUS")


def span(R, net):
    pts = [R.pads.xy[k] for k in R.pads.of.get(net, [])]
    if len(pts) < 2:
        return 0.0
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (max(xs) - min(xs)) + (max(ys) - min(ys))


POP_CAP = int(os.environ.get("DRONECHIRP_POP_CAP", "1500000"))   # (agent 14) the last width's search cap (a closure step's
#                                                                  larger budget: SIG_POP alone stops at this cap)


# (agent 17) tools/rc3/checks.py drain_guard: no supply copper within this of a heater drain pour on B.Cu
DRAIN_GUARD = 0.5
DRAIN_GUARD_NETS = ("+3V3_HEAT", "+3V3_HTR", "+3V3_SZG", "+5V", "+5V_HEAT")

def route_power(R, net, widths, **kw):
    """Join a net's pieces at the first width that fits each, then narrower; the last
    try searches four times as far.  hug_of=NET: the second leg of a pair, drawn along NET's copper (pair_hug)."""
    if REV.RC3 and net.split("/")[-1] in DRAIN_GUARD_NETS and not kw.get("_guarded"):
        # (Pod layout agent 17, 2026-12-09; the coordinator: a keep-out the rail router respects) the supply nets kept
        # off B.Cu within DRAIN_GUARD mm of each heater pass device's drain pour (tools/rc3/checks.py drain_guard, T2's
        # and the coordinator's ruling): a16_w1's +5V heater link ran 0.2 mm beside Q501's pour.  The pours are
        # gen/rc3_supply.POURS (the old frame, moved by outline.gy); the margin adds the widest supply track's half width
        import rc3_supply as _S3
        saved, saved_v = bytearray(R.g.keep[2]), bytearray(R.g.novia)
        try:
            m = DRAIN_GUARD + 0.7
            for pts in _S3.POURS.values():
                xs = [p[0] for p in pts]
                ys = [_O.gy(p[1]) for p in pts]
                R.keepout(min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m, [2], via=True)
            return route_power(R, net, widths, _guarded=True, **kw)
        finally:
            R.g.keep[2][:] = saved
            R.g.novia[:] = saved_v
    kw.pop("_guarded", None)
    ok = False
    coupled = kw.pop("coupled", None)
    if coupled and COUPLED and R.unrouted(net) and R.unrouted(coupled) and not R.routed_copper(net) \
            and not R.routed_copper(coupled):
        # (the repair: a coupled pair ripped whole is laid coupled again, both legs at once)
        res = PR.route_coupled(R, net, coupled, layers=kw.get("layers", PAIR_LAYERS),
                               layer_cost=kw.get("layer_cost"), max_pop=4 * kw.get("max_pop", 400000))
        if res["ok"]:
            grid_return_vias(R, net)
            grid_return_vias(R, coupled)
            R.failed = [f for f in R.failed if f[0] not in (net, coupled)]
            return True
    hug_of = kw.pop("hug_of", None)
    hug_free = kw.pop("hug_free", False)          # (the first pass only: a leg that cannot follow its partner still
    if hug_of and INNER_ALONE > 1.0:
        # an inner layer its first leg does not use costs the second leg INNER_ALONE times as much: the legs' share of
        # each eps class is what the eps range parts (round A: TX1's and RX1's N legs 15-18 mm of In3 their P legs
        # lacked, 7-9 ps at the corners); F and B are one class
        used = {R.items[i].seg[0] for i in R.by_net.get(hug_of, [])
                if R.items[i].what != "dead" and R.items[i].seg and R.items[i].seg[0] != "via"}
        lc = dict(kw.get("layer_cost") or {})
        for L in (1, 3):
            if L not in used:
                lc[L] = lc.get(L, 1.0) * INNER_ALONE
        kw = dict(kw, layer_cost=lc)
    if hug_of:                                    # joins; in the repair it must follow or the attempt is undone)
        # the second leg of a pair: first kept to its first leg's corridor (the cells at the pair's pitch beside it,
        # and 1.5 mm round its own pads and copper), so both take the same layers and vias; then, if that cannot
        # join it, free (the hug only).  (The second rework round: with the hug alone, an N leg whose P had dived
        # to B.Cu stayed on F.Cu, 11.8 mm against P's 6 + 13 mm and two vias.)
        for w in widths:
            n0 = len(R.failed)
            m = pair_mask(R, hug_of, net, w)
            if R.route_net(net, w, mask=m, **dict(kw, hug=pair_hug(R, hug_of, w))):
                R.failed = [f for f in R.failed if f[0] != net]
                return True
            if PAIR_DEBUG:
                print("      pair debug %s along %s, %.2f mm: masked route failed (%d states): %s" % (
                    net.split("/")[-1], hug_of.split("/")[-1], w, len(m),
                    "; ".join(f[1][:90] for f in R.failed[n0:])), flush=True)
            R.failed = R.failed[:n0]
        if not hug_free:
            R.failed.append((net, "could not follow %s as a pair" % hug_of.split("/")[-1]))
            return False
    for k, w in enumerate(widths):
        if hug_of:
            kw["hug"] = pair_hug(R, hug_of, w)
            kw["hug_factor"] = 0.12               # (held loosely: a step beside the first leg costs an eighth)
        if k == len(widths) - 1:
            kw = dict(kw, max_pop=min(POP_CAP, 3 * kw.get("max_pop", 500000)))
            kw.pop("bbox_margin", None)
        n0 = len(R.failed)
        ok = R.route_net(net, w, **kw)
        if ok:
            R.failed = [f for f in R.failed if f[0] != net]
            break
        if k < len(widths) - 1:
            R.failed = R.failed[:n0]
    return ok


def local_first(R, ref, reach=8.0):
    """A chip's short local nets (a feedback resistor, a loop-filter capacitor), routed before
    its fan-out, on the top layer without a via when they can: the fan's vias would otherwise
    wall them in.  Returns how many it joined."""
    n = 0
    nets = {R.pads.net[k] for k in R.pads.xy if k[0] == ref}
    for net in sorted((m for m in nets if m), key=lambda m: span(R, m)):
        if is_rail(net) or net.startswith("unconnected") or not R.unrouted(net) or span(R, net) > reach:
            continue
        n0 = len(R.failed)
        ok = R.route_net(net, BB_W, layers=(0,), allow_via=False, max_pop=200000) or \
            R.route_net(net, SIG_W, layers=(0,), allow_via=False, max_pop=200000)
        if not ok:
            R.failed = R.failed[:n0]
            ok = route_power(R, net, (BB_W, SIG_W), layer_cost=TOP, bbox_margin=10.0)
        if ok:
            n += 1
        else:
            print("   %s: local net %s left in pieces before the fan-out" % (ref, net.split("/")[-1]))
    return n


# a fan's own clearances, exact: track to track, track to via, via to via (0.15 mm
# rule plus 0.02 mm), for a 0.15 mm track and a 0.45 mm via
FAN_TT, FAN_TV, FAN_VV = 0.32, 0.47, 0.62


# (Pod layout agent 18, 2026-12-09) a pin whose planned copper already joins it to a via of its own net gets no fan-out
# via of its own: U516.4 (+5V, VBIAS) has the heater bus's via, and its fan-out took a second one at (40.125, 37.638)
# old frame, beside R553, the via spot HEAT_EN's router used on c12 (walled in every c13 seed; tidy then removed the
# fan via as dangling on every finished board).  Only a via within FAN_VIA_NEAR of the pin counts (trial a18_t1 with any
# via of the pin's piece skipped some 40 pins' fan-outs, supply pins' pour vias among them).  DRONECHIRP_FAN_HAS_VIA=0
# for the old behaviour.
FAN_HAS_VIA = os.environ.get("DRONECHIRP_FAN_HAS_VIA", "0") == "1"
# (off: with it on, trials a18_t1 and a18_n1 changed some 20 chips' fan patterns and 6-9 planned items were refused,
# THERM_N's own rows among them, walled by a HEAT_EN fan via U516.3 then found room for; U516 is in NO_FAN instead)
# (pod agent 24, 2026-12-16; fr5f/fr5g's 3 refused rows) DRONECHIRP_FANOUT_SKIP=REF.PIN,...: those pads get no via from
# the plane fan-out (Router.fanout, the rails' "rail vias beside the passives"): the plan lays their own.  R435.1: its
# planned early fan-out (+2V5_CML R435.1 fan-out r11, the via 10f9's fan-out took, on the rail's end) is not on a pour
# when the fan-out runs, so the fan-out added a second via at (44.7, 129.2) on 10f10, where it refused MON_2V5_CML's F
# row and HEAT_ARM's two In3 rows.  Unset: as before.
FANOUT_SKIP = tuple(p for p in os.environ.get("DRONECHIRP_FANOUT_SKIP", "").split(",") if p)


FAN_VIA_NEAR = float(os.environ.get("DRONECHIRP_FAN_VIA_NEAR", "1.0"))    # mm, pin centre to that via's centre


def _pin_has_via(R, net, what):
    """Is the pad item `what` ("REF.NUM") in a piece of `net` that holds a via within FAN_VIA_NEAR of the pin?  (Only
    a via that is the pin's own: a decoupling capacitor's via a few mm off still leaves the pin its fan-out via.)"""
    ref, num = what.rsplit(".", 1)
    xy = R.pads.xy.get((ref, num)) if getattr(R, "pads", None) else None
    if xy is None:
        return False
    for g in R.groups(net):
        if any(R.items[i].what == what for i in g):
            return any(R.items[i].what == "via" and R.items[i].seg and
                       (R.items[i].seg[1] - xy[0]) ** 2 + (R.items[i].seg[2] - xy[1]) ** 2 <= FAN_VIA_NEAR ** 2
                       for i in g)
    return False


def fan(R, ref, width=FAN_W, no_fan=()):
    """A planned fan-out for a fine-pitch chip: each signal and supply pin a short straight stub,
    then a straight line out to a via of its own, the vias of a side evenly spaced in one
    row or two staggered rows (_fan_pattern), so the lines spread like a fan and none
    crosses another.  The pattern's own clearances are exact; against everything else
    the copper already there decides (exact too: a planned line is at any angle, which a
    grid can only judge to within its pitch); the pattern that serves the most pins is
    drawn, then one for each run of pins it left out.  The router then starts each net
    from its via, with every layer to choose from.  Pins in `no_fan` (the RF ones, which
    must not see a via), ground pins of a chip with a paddle, no-connects and pins whose
    net is already whole are left out.  Returns how many pins it fanned out."""
    fp = next(f for f in R.board.GetFootprints() if f.GetReference() == ref)
    L_ = 2 if fp.GetLayer() == pcbnew.B_Cu else 0
    xs = [xy for (r, num), xy in R.pads.xy.items() if r == ref]
    cx, cy = sum(p[0] for p in xs) / len(xs), sum(p[1] for p in xs) / len(xs)
    has_ep = ref in R.ep_refs
    sides = {}
    had_via = []
    for p in fp.Pads():
        net = p.GetNetname()
        num = p.GetNumber()
        if not net or net.startswith("unconnected") or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
            continue
        if (ref, num) in no_fan or (net == "GND" and has_ep):
            continue
        if not R.unrouted(net):
            continue                                  # whole already (local_first, or laid by plan)
        if FAN_HAS_VIA and _pin_has_via(R, net, "%s.%s" % (ref, num)):
            had_via.append(num)                       # (agent 18) its planned copper already reaches a via of its own
            continue
        bb = p.GetBoundingBox()
        x0, y0 = R.B(pcbnew.VECTOR2I(bb.GetX(), bb.GetY()))
        x1, y1 = R.B(pcbnew.VECTOR2I(bb.GetRight(), bb.GetBottom()))
        x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
        if (x1 - x0) >= 1.5 and (y1 - y0) >= 1.5:
            continue                                  # the exposed pad
        px, py = (x0 + x1) / 2, (y0 + y1) / 2
        dx, dy = px - cx, py - cy
        if abs(dx) > abs(dy):
            u, tip = ((1.0 if dx > 0 else -1.0), 0.0), (x1 - x0) / 2
        else:
            u, tip = (0.0, (1.0 if dy > 0 else -1.0)), (y1 - y0) / 2
        t = (-u[1], u[0])                             # along the side
        sides.setdefault(u, []).append(((px - cx) * t[0] + (py - cy) * t[1], (px, py), tip, net, num))
    allpads = sorted(pcbnew.ToMM(p.GetPosition().x) for p in fp.Pads())
    pitch = min((b - a for a, b in zip(allpads, allpads[1:]) if b - a > 0.2), default=0.5)
    copper = {}

    def legal(u, pin, vhs, memo):
        """Is this spot (place along the side, depth, straight run) one where the pin's
        stub, line and via are clear of everything already on the board?  Memoised per pin."""
        if vhs in memo:
            return memo[vhs]
        s0, (px, py), tip, net, num = pin
        t = (-u[1], u[0])
        at = lambda hh, s: (px + u[0] * hh + t[0] * (s - s0), py + u[1] * hh + t[1] * (s - s0))
        a = tip + 0.25
        need = width / 2 + RR.CLEAR
        if "stub" not in memo:
            memo["stub"] = _clear_of(copper[L_], net, at(tip, s0), at(a, s0), need)
        if not memo["stub"]:
            memo[vhs] = False
            return False
        v, h, st = vhs
        if ("st", st) not in memo:
            memo[("st", st)] = _clear_of(copper[L_], net, at(a, s0), at(a + st, s0), need) \
                and _keep_free(R, L_, at(a, s0), at(a + st, s0))
        ok = memo[("st", st)] and _via_free(R, copper, net, *at(h, v)) and _keep_free(R, L_, at(a + st, s0), at(h, v)) \
            and _clear_of(copper[L_], net, at(a + st, s0), at(h, v), need)
        memo[vhs] = ok
        return ok

    def choose(u, pins):
        """The cheapest pattern for these pins that the board allows for the most of
        them: (pins it cannot serve, pattern, which it serves), or None.  Patterns are
        tried cheapest first and a pattern is abandoned as soon as it fails more pins
        than the best so far, so a side that fits takes a few hundred checks, not a
        million."""
        nonlocal copper
        copper = {L: local_copper(R, L, (cx - 12, cy - 12, cx + 12, cy + 12)) for L in range(RR.NL)}
        memos = [{} for _ in pins]
        best = None
        for pat in _fan_patterns(pins):
            geo = _fan_pattern(pins, *pat[1:])
            if geo is None:
                continue
            fails, ok = 0, []
            for i, vhs in enumerate(geo):
                good = legal(u, pins[i], vhs, memos[i])
                ok.append(good)
                if not good:
                    fails += 1
                    if best is not None and fails >= best[0]:
                        break
            if len(ok) < len(geo):
                continue
            if best is None or fails < best[0]:
                best = (fails, geo, ok)
                if not fails:
                    break
        return best

    def group(u, pins):
        """The cheapest pattern for these pins that the board allows for the most of
        them, drawn; returns the pins it left out."""
        nonlocal copper
        best = choose(u, pins)
        if best is None:
            return list(pins)
        _, geo, ok = best
        t = (-u[1], u[0])
        need = width / 2 + RR.CLEAR
        left = []
        dirty = False                                 # a fallback has drawn off the pattern: re-check what follows
        for pin, (v, h, st), fine in zip(pins, geo, ok):
            s0, (px, py), tip, net, num = pin
            at = lambda hh, s: (px + u[0] * hh + t[0] * (s - s0), py + u[1] * hh + t[1] * (s - s0))
            a = tip + 0.25
            if dirty:
                # the copper as it is now: channel B's flip-flop drew R_N's fallback via first, then R's pattern via
                # 0.21 mm from it from the stale snapshot (a short)
                copper = {L: local_copper(R, L, (px - 7, py - 7, px + 7, py + 7)) for L in range(RR.NL)}
                if fine:
                    fine = _via_free(R, copper, net, *at(h, v)) and \
                        _clear_of(copper[L_], net, at(a + st, s0), at(h, v), need)
            if fine:
                # the via on the router's 0.1 mm grid where it is as clear there (2026-11-24): a fan's vias sit at the
                # pins' 0.25/0.75 mm positions, so the gap between two of a row, 1.0 mm apart, was centred between
                # grid lines and no line from the row behind could pass it (the pMCU's inner-row vias)
                vx, vy = at(h, v)
                gx, gy = math.floor(vx / RR.PITCH + 0.5 + 1e-6) * RR.PITCH, math.floor(vy / RR.PITCH + 0.5 + 1e-6) * RR.PITCH
                if (gx, gy) != (vx, vy) and _via_free(R, copper, net, gx, gy) and \
                        _clear_of(copper[L_], net, at(a + st, s0), (gx, gy), need):
                    vx, vy = gx, gy
                R.polyline(net, L_, [(px, py), at(a + st, s0), (vx, vy)], width)
                R.via(net, vx, vy)
                continue
            copper = {L: local_copper(R, L, (px - 7, py - 7, px + 7, py + 7)) for L in range(RR.NL)}
            clear = lambda p, q: _clear_of(copper[L_], net, p, q, need) and _keep_free(R, L_, p, q)
            if not clear(at(tip, s0), at(a, s0)):
                left.append(pin)
                continue
            # no via where the pattern puts it: the empty slot between its neighbours'
            # vias is twice as wide as a via, room for the line to go on through it to
            # a via further out
            on = None
            if clear(at(a, s0), at(a + st, s0)) and clear(at(a + st, s0), at(h, v)):
                on = next(((d, dv) for d in (0.4, 0.8, 1.2, 1.6, 2.0, 2.5, 3.0, 3.5, 4.0) for dv in (0.0, 0.2, -0.2, 0.4, -0.4)
                           if _via_free(R, copper, net, *at(h + d, v + dv)) and clear(at(h, v), at(h + d, v + dv))), None)
            if on:
                d, dv = on
                R.polyline(net, L_, [(px, py), at(a + st, s0), at(h, v), at(h + d, v + dv)], width)
                R.via(net, *at(h + d, v + dv))
                dirty = True
                continue
            # last (2026-11-25, six layers): a via anywhere within 2.4 mm of the line's first bend that a straight line
            # from it reaches.  The pattern above had left the same pins without a via in every seed (the rail monitors'
            # U410.12 and U411.2, the slow ADC's U412.14, the TMP1075's U504.2, the TELEM receiver's U905.1), and the router
            # walled each in.  Not within 0.6 mm of the pin (the pad itself), nearest first
            q0 = at(a, s0)
            spot = None
            # only for those chips (FANOUT_FALLBACK): on every chip, its vias walled in 28-31 nets in the first pass,
            # the transceiver's RX1 pair among them, against 22-24 without it
            for rr in ([k * 0.15 for k in range(2, 17)] if ref in FANOUT_FALLBACK else []):
                for ang in range(0, 360, 15):
                    c = (q0[0] + rr * math.cos(math.radians(ang)), q0[1] + rr * math.sin(math.radians(ang)))
                    if math.hypot(c[0] - px, c[1] - py) >= 0.6 and _via_free(R, copper, net, *c) and clear(q0, c):
                        spot = c
                        break
                if spot:
                    break
            if spot:
                R.polyline(net, L_, [(px, py), q0, spot], width)
                R.via(net, *spot)
                dirty = True
                continue
            if os.environ.get("FAN_WHY"):
                why = []
                for p_, q_ in ((at(a, s0), at(a + st, s0)), (at(a + st, s0), at(h, v)), (at(h, v), at(h, v))):
                    _clear_of(copper[L_], net, p_, q_, need, why)
                for L in range(RR.NL):
                    _clear_of(copper[L], net, at(h, v), at(h, v), RT.VIA[0] / 2 + RR.CLEAR, why)
                print("   why %s.%s (%s): %s" % (ref, num, net.split("/")[-1], ", ".join(sorted(set(why))) or "the grid (keep, edge or drill)"))
            # else the line still holds the pin's place in the fan as far as it is clear
            # (its neighbours lean over a gap), and the router takes the net on from its end
            pts = [(px, py), at(a, s0)]
            f = next((f for f in (1.0, 0.75, 0.5, 0.25) if clear(at(a, s0), at(a + st * f, s0))), 0.0) if st else 0.0
            if f:
                pts.append(at(a + st * f, s0))
            if f == 1.0:
                g = next((g for g in (1.0, 0.8, 0.6, 0.4, 0.2)
                          if clear(at(a + st, s0), at(a + st + (h - a - st) * g, s0 + (v - s0) * g))), 0.0)
                if g:
                    pts.append(at(a + st + (h - a - st) * g, s0 + (v - s0) * g))
            R.polyline(net, L_, pts, width)
            dirty = True
            R.__dict__.setdefault("partial", []).append("%s.%s" % (ref, num))
        return left

    def runs(pins, gap):
        """The pins in runs of neighbours (no gap wider than `gap` along the side)."""
        out = [[pins[0]]]
        for p0, p1 in zip(pins, pins[1:]):
            if p1[0] - p0[0] > gap:
                out.append([])
            out[-1].append(p1)
        return out

    def fan_part(u, pins):
        """A pattern for these pins; those it leaves out, a pattern for each run of them
        between the pins it served, until a run gets nothing."""
        left = group(u, pins)
        if not left or len(left) == len(pins):
            return left
        return [p for run in runs(left, 1.5 * pitch) for p in fan_part(u, run)]

    done, missed = 0, []
    for u, pins in sorted(sides.items()):
        pins.sort()
        # a side's pins in groups wherever two or more pins between them take no part
        # (ground, no-connects): each group its own fan, the gap kept clear
        left = [p for run in runs(pins, 2.5 * pitch) for p in fan_part(u, run)]
        missed += left
        done += len(pins) - len(left)
    for s0, xy, tip, net, num in missed:
        R.__dict__.setdefault("unfanned", []).append(net)
    part = [w for w in R.__dict__.pop("partial", []) if w.startswith(ref + ".")]
    if part:
        print("   %s: fan-out lines without a via for %s" % (ref, " ".join(part)))
    if missed:
        print("   %s: no fan-out for %s" % (ref, " ".join("%s.%s" % (ref, p[4]) for p in missed)))
    if had_via:
        print("   %s: no fan-out via for %s (a via of its own net already on its planned copper)" % (
            ref, " ".join("%s.%s" % (ref, n) for n in had_via)))
    return done - len(part)


def plane_copper_check(R, gnd_vias):
    """GND and the poured rails before the router: each pad its own stub and via, so on the signal
    layers only short stubs.  Prints each one's track length per layer and flags a long run (more
    than 3 mm) or no ground vias at all: Response 15 found 875 mm of top-layer GND, laid by a
    helper that routed GND whole before the vias existed (CLAUDE_PCB.md section 5)."""
    for net in ["GND"] + list(IN2_POURS):
        per, longest = {}, (0.0, None)
        for i in R.by_net.get(net, []):
            it = R.items[i]
            if it.what != "track" or not it.seg:
                continue
            L, a, b, w = it.seg
            d = math.hypot(b[0] - a[0], b[1] - a[1])
            per[L] = per.get(L, 0.0) + d
            if d > longest[0]:
                longest = (d, (L, a, b))
        if not per:
            continue
        flag = "  LONG RUN %.1f mm on %s from (%.1f, %.1f)" % (longest[0], RR.LAYERS[longest[1][0]], *longest[1][1]) \
            if longest[0] > 3.0 else ""
        print("   plane copper %-12s %s%s" % (net.split("/")[-1], "  ".join("%s %.0f mm" % (RR.LAYERS[L], v)
                                                                       for L, v in sorted(per.items())), flag), flush=True)
    if not gnd_vias:
        print("   plane copper: NO ground vias beside the passives: something joined the ground pads first", flush=True)


UNFANNED_SPAN = 12.0    # rev B: the first planned build routed the sensor bus and THERM_N whole here, on the top layer,
                        # before the router ran: a ring of track round the GNSS cans and down the zone (2026-11-24)


def route_unfanned(R):
    """The few pins the fan-outs left out (a capacitor straight in front of them), routed
    whole at once while the board round them is still empty.  Not ground or a supply: their
    pads get a via of their own into the plane or the pour (Router.fanout, next), and routing
    GND "whole" here, before those vias existed, joined every bare ground pad on the board
    to every other by tracks on the top: 875 mm of them, which walled in the loop block
    (Response 15)."""
    for net in R.__dict__.pop("unfanned", []):
        if is_rail(net):
            continue
        if span(R, net) > UNFANNED_SPAN:
            continue                  # a board-wide net (the sensor bus, THERM_N): the router's, in its order
        if R.unrouted(net) and not route_power(R, net, (SIG_W,), layer_cost=TOP):
            print("   %s left in pieces (its pin has no fan-out)" % net.split("/")[-1])


def _fan_patterns(pins):
    """The fan patterns to try for one side, cheapest (most compact) first: (cost, rows,
    via spacing along the side, depth of the first row past the pads, sideways shift,
    straight run out of the pins before the lines lean).  Besides the shifts round the
    middle, a row with its first or last via straight out of its pin (something beside
    that end of the side)."""
    out = []
    n = len(pins)
    for rows, Ps in ((2, (0.5, 0.55, 0.65)), (1, (0.65, 0.72, 0.8))):
        for P in Ps:
            half = (pins[0][0] + pins[-1][0]) / 2
            ends = tuple(round(e + d, 3) for e in (pins[0][0] - (half - (n - 1) / 2.0 * P), pins[-1][0] - (half + (n - 1) / 2.0 * P))
                         for d in (0.0, 0.1, -0.1, 0.2, -0.2, 0.3, -0.3, 0.4, -0.4))
            for i in range(4, 20):
                h0 = i * 0.2
                for shift in (0.0, 0.4, -0.4, 0.8, -0.8) + ends:
                    for st in (0.0, 0.8, 1.6, 2.4):
                        if st + 0.6 > h0:
                            continue
                        out.append((h0 + (0.3 if rows == 2 else 0.0) + 0.4 * abs(shift) + (P - 0.5) + 0.1 * st,
                                    rows, P, h0, shift, st))
    out.sort()
    return out


def _fan_pattern(pins, rows, P, h0, shift, st, dh=0.55):
    """Each pin's via (place along the side, depth) and straight run for one pattern:
    vias evenly spaced `P` apart, centred on the pins (plus `shift`), in one row `h0`
    past the pads or two staggered rows (lines to the second pass between the first's
    vias); each line straight out of its pin for `st` (through a gap between capacitors
    at the pins' own pitch), then leaning to its via.  None if a line leans more than 35
    degrees or the pattern's own copper is too close anywhere."""
    n = len(pins)
    centre = (pins[0][0] + pins[-1][0]) / 2 + shift
    geo, parts = [], []
    for i, (s0, xy, tip, net, num) in enumerate(pins):
        a = tip + 0.25
        v = centre + (i - (n - 1) / 2.0) * P
        h = tip + h0 + (dh if rows == 2 and i % 2 else 0.0)
        if abs(v - s0) > 0.7 * (h - a - st) + 1e-9:
            return None
        v, h = round(v, 4), round(h, 4)
        geo.append((v, h, st))
        parts.append(([((s0, tip), (s0, a + st)), ((s0, a + st), (v, h))], (v, h)))
    for i in range(n):
        for j in range(i + 1, min(n, i + 3)):
            (si, vi), (sj, vj) = parts[i], parts[j]
            if math.hypot(vi[0] - vj[0], vi[1] - vj[1]) < FAN_VV:
                return None
            if any(_pt_seg(vi, *sg) < FAN_TV for sg in sj) or any(_pt_seg(vj, *sg) < FAN_TV for sg in si):
                return None
            if any(_seg_seg(a[0], a[1], b[0], b[1]) < FAN_TT for a in si for b in sj):
                return None
    return geo


def launch_keepout(R, pads, half=3.1):
    """No routed track of any net, on any layer, and no via inside a 5.8 GHz SMA's legs (the 0.9 mm legs at
    +-2.55 mm): the only copper there is the planned line and the pin.  The router once took the LNA's
    VCC net up and round J101's pin, inside its legs, to get across the line (Prompt 33)."""
    for ref in LAUNCH_SMAS:
        if (ref, "1") in pads.xy:
            cx, cy = pads.xy[(ref, "1")]
            R.keepout(cx - half, cy - half, cx + half, cy + half, list(range(len(R.g.keep))), via=True)
    if REV.RC3:
        # (RC3, Pod layout agent 12; tools/rc3/checks.py sma_legs, audit row 46) nothing of a third net inside the circle
        # through a launch SMA's legs (r 3.61 mm), a via's ring included: three boxes round the circle of 3.9 mm.  (Not
        # REF IN's and PPS IN's jacks, J101 and J402: their own lines are the router's, and a keep-out is every net's)
        for ref in LAUNCH_SMAS:
            if (ref, "1") in pads.xy:
                cx, cy = pads.xy[(ref, "1")]
                for hx, hy in ((3.9, 1.6), (1.6, 3.9), (2.8, 2.8)):
                    R.keepout(cx - hx, cy - hy, cx + hx, cy + hy, list(range(len(R.g.keep))), via=True)


def chip_keepout(R, pads, ref, inset=0.9):
    """No track of any other net on the top layer under a fine-pitch chip (inside its pin ring,
    between the pins and the paddle), and no via: only its own planned stubs and ties go there.
    The pins themselves stay out of it, or a pin with no fan-out is walled in at once."""
    xs = [xy for (r, num), xy in pads.xy.items() if r == ref]
    x0, x1 = min(p[0] for p in xs) + inset, max(p[0] for p in xs) - inset
    y0, y1 = min(p[1] for p in xs) + inset, max(p[1] for p in xs) - inset
    if x1 - x0 > 0.3 and y1 - y0 > 0.3:
        R.keepout(x0, y0, x1, y1, [pads.layer[ref]], via=True)


# ---------------------------------------------------------------------------------------------
# what the router does with each net
RF_PINS = {("J201", "1"), ("J301", "1"), ("J101", "1"),
           ("U201", "2"), ("U201", "3"), ("U201", "6"), ("U201", "7"), ("U201", "10"), ("U201", "11"),
           ("U301", "2"), ("U301", "3"), ("U301", "6"), ("U301", "7"), ("U301", "10"), ("U301", "11"),
           ("U103", "1"), ("U103", "4"), ("U103", "15"), ("U103", "14"), ("U103", "10"), ("U103", "9"),
           ("U102", "22"), ("U102", "23"), ("U102", "18"), ("U102", "19"), ("U102", "8"), ("U102", "9"),
           ("U104", "6"), ("U104", "7"), ("U101", "10"), ("U101", "11"), ("U101", "3")}
# the attenuators' RF pins and the switches' common and throw pins: no fan-out via on a line (sim/PATH_MODEL.md found
# one on U204's RF1, a 0.25 pF barrel stub)
_SWP = (BK.SW_RFC,) + tuple(BK.SW_THROWS.values())
RF_PINS |= {(u % h, n) for h in (2, 3) for u, ns in (("U%d04", ("5", "14")), ("U%d06", _SWP), ("U%d07", _SWP)) for n in ns}
# rev B: the samplers' data, clock and output pins, the fanout's Q1 and Q3, the RX muxes' signal pins
RF_PINS |= {("U103", n) for n in ("12", "11", "7", "6")}
RF_PINS |= {(u, n) for u in ("U710", "U810") for n in ("2", "3", "6", "7", "10", "11")}
# (Pod layout agent 19, 2026-12-09) pins with a planned escape of their own that the fan-out must leave alone (a second
# stub straight out of U102.24 or U102.17 would run beside the PLL's RF output line on the next pin: clk_clear.py)
NO_FAN_PINS = {("U102", "24"), ("U102", "17")} if __import__("rev").RC3 else set()
BB_PINS = {("J1", n) for n in ("5", "7", "9", "11", "13", "15", "6", "8", "10", "12", "33", "35")} | \
          {("U104", n) for n in ("9", "10", "11", "12")}
BB_PINS |= {(u, n) for u in ("U711", "U811") for n in ("3", "4", "19", "18", "15", "14")}
HEAT_FP = ("R_2512", "SOT-223")             # the heaters and their transistors: 0.4 A a group


def net_kind(pads, net):
    keys = pads.of.get(net, [])
    if net == "GND":
        return "gnd"
    if REV.RC3 and net.split("/")[-1] in HEAT_BUS:
        return "heat"
    if net == "+5V" or any(pads.fp.get(r, "").startswith("R_2512") or (pads.fp.get(r, "").startswith("SOT-223") and n != "1")
                           for r, n in keys):
        return "heat"
    if net.startswith("+5V") or net.endswith("VBUS"):
        return "pwr5"
    if net in PRECISION:
        return "prec"
    if net.split("/")[-1].startswith("ISNS_"):
        return "isns"
    if net.startswith("+"):
        return "pwr"
    if any(k in RF_PINS for k in keys):
        return "rf"
    if any(k in BB_PINS for k in keys):
        return "bb"
    return "sig"


WIDTH = {"rf": RF_W, "bb": BB_W, "sig": SIG_W, "pwr": PWR_W, "pwr5": PWR5_W, "gnd": PWR_W, "heat": 0.5}
HEAT_W = (0.6, 0.4, 0.25)                 # the heater currents (0.4 A a group, 1.2 A in +5V): widest where there is room
# trial switches (2026-11-24): the heater strings narrower (DRONECHIRP_HEAT_NARROW: 0.4 A a string needs 0.3 mm on the
# 1 oz outer layers, 0.4 mm on In2's 0.5 oz: about 2.5 ohm/m there, 0.2 ohm and 70 mV over the longest join, heat the
# zone wants anyway), and In2 nearly as cheap as B.Cu for them (DRONECHIRP_HEAT_IN2): the first rev B routes laid ~700 mm
# of 0.6 mm heater track on B.Cu up and down the centre column before any of the pMCU's lines, and fenced it in
HEAT_NARROW = os.environ.get("DRONECHIRP_HEAT_NARROW", "0") == "1"
HEAT_IN2 = os.environ.get("DRONECHIRP_HEAT_IN2", "0") == "1"
HEAT_W_STRING = (0.4, 0.3, 0.25) if HEAT_NARROW else HEAT_W
# (RC3, rc3_4, Pod layout agent 10) the heater bus: +5V to the high-side switch U516 and +5V_HEAT on to the three 5 V
# strings (1.5 A), and the 3.3 V group's own path, +3V3_HEAT from J1.40's net tie to U517 and +3V3_HTR on (0.75 A):
# power class, laid with the rails before any signal (IPC-2152 at 1.5 A: 1.0 mm outer, 10 C)
HEAT_BUS = ("+5V", "+5V_HEAT", "+3V3_HEAT", "+3V3_HTR")
HEAT_BUS_W = (1.0, 0.8, 0.6) if __import__("rev").RC3 else HEAT_W
# (RC3, Pod layout agent 11) +5V's heavy path, R497 to U516, is planned copper (gen/rc3_supply.heater_bus); what the router
# joins is light (the TLV9064's V+, the converters' bias, C407/C408, U517's VBIAS, R429), so it may narrow to the rails'
# widths (r4: U501.4's branch was left unjoined at 0.6 mm)
HEAT_BUS_W_5V = HEAT_BUS_W + ((PWR5_W, PWR_W) if __import__("rev").RC3 else ())
TOP = {0: 1.0, 1: IN2_SIG_COST, 2: 2.0, 3: 2.0}   # layer costs: F.Cu first, B.Cu second, In2 (the supply pours) last;
BOT = {0: 1.6, 1: IN2_SIG_COST, 2: 1.0, 3: 1.1}   # In3 (six layers, round seven) a free signal layer, nearly as cheap
ANY = {0: 1.4, 1: 1.0, 2: 1.2, 3: 1.2}            # the rails: In2 is where their pours are
HEAT_COST = {0: 2.0, 1: 1.2, 2: 1.0, 3: 1.4}      # the heater strings with DRONECHIRP_HEAT_IN2


IDENTITY_STRIP = None


def fine_chips(pads):
    """The chips that get a planned fan-out: every U with five or more pads (the QFNs, the
    FDAs, the MSOPs, the SC-70s and the SOT-23-5 regulators), the RF ones first."""
    count = {}
    for (ref, num) in pads.xy:
        count[ref] = count.get(ref, 0) + 1
    refs = [r for r, n in count.items() if r.startswith("U") and n >= 5
            and not (r[:3] in ("U70", "U80") and r[3] in "2345")]   # the GNSS LNAs: laid whole by plan (revb_copper)
    first = ["U201", "U301", "U103", "U102", "U104", "U101", "U204", "U304", "U203", "U303", "U407"]
    return [r for r in first if r in refs] + sorted(r for r in refs if r not in first)


CLASSES_JSON = os.path.join(BI.ROOT, "build", "netclasses.json")


GNSS_RF = {"G%d_%s" % (lane, n) for lane in (0, 1) for n in ("JACK", "N1", "O1", "P", "O3", "D",
                                                               "SM1", "SM2", "SP", "SU", "UB")}   # (revision 10: the splitter)


def write_classes(pads):
    """The nets of the RF and LO net classes, by name, from the walks this file lays them by
    (gen/project.py binds them exactly: its name patterns had matched none of them, so the CPWG gap
    and the pair rule bound nothing: the design review), and each LO leg's nets in order for the
    skew gate (gen/board.lo_skew)."""
    import json
    switch_paths(pads)
    rf, lo, legs = set(), set(), {}
    for name, start, stop in RF_PATHS + [p for p in PAIR_PATHS if p[0] in RF_PAIRS]:
        chain = walk(pads, start, stop)
        nets = [pads.net[k] for k in chain[0::2]]
        if name in LO_PAIRS:
            lo.update(nets)
            legs[name] = nets
        else:
            rf.update(nets)
    # the GNSS lines' 50 ohm runs (2026-11-26, S1): each input from its SMA to the first SAW, the crossings between the
    # cans and the output to the sampler, so the CPWG gap rule applies to their top-layer pieces
    rf.update(n for n in pads.of if n.split("/")[-1] in GNSS_RF)
    # (2026-11-27, the Pod release agent; for RC3) the DIFF class: the coupled pairs' legs (ROUTE_PAIRS), less any
    # already RF.  gen/project.class_patterns reads "DIFF"; this file had written the pairs only as "LO" (LO_PAIRS, the
    # 5.8 GHz carry-over, empty), so the .kicad_dru's "Pair to pour" rule bound no net up to RC2, whose fills sit 0.2 mm
    # off its pairs (docs/LAYOUT.md, "Pod release agent's state").
    short = {n.split("/")[-1]: n for n in pads.of}
    diff = {short[s] for p, q, _l, _c in ROUTE_PAIRS for s in (p, q) if s in short} - rf
    os.makedirs(os.path.dirname(CLASSES_JSON), exist_ok=True)
    json.dump({"RF": sorted(rf), "DIFF": sorted(diff), "LO": sorted(lo), "lo_legs": legs}, open(CLASSES_JSON, "w"),
              indent=1)


ARM_W = 0.4                            # a filter row's tie from an arm's pad to its node
ARM_IN_W = 0.3                         # the ties inside an arm (a PS's L to its C, a PCT's coupling capacitor to its tank)


def bank_rows(pads, post=False):
    """Each band row as (name, row refs, row nets): the walk between the incoming switch's throw and the outgoing
    one's, the switches left out.  With `post`, the main lines after the outgoing switch instead: the stubs, the
    detector tap, the attenuator, the 10 dB pad and the ESD diode up to the jack (sim/PATH_MODEL.md found the pad's
    shunts and the ESD diode left without copper to the line on the planned board)."""
    switch_paths(pads)
    out = []
    for name, start, stop in RF_PATHS:
        chain = walk(pads, start, stop)
        sw = [i for i, (r, n) in enumerate(chain) if len(r) == 4 and r.startswith("U") and r[2:] in ("06", "07")]
        if not sw:
            continue
        if post:
            if not name.startswith("OUT"):
                continue
            i0 = max(i for i in sw if chain[i][0].endswith("07"))
            part = chain[i0:]
            refs = {r for r, n in part if not (r.startswith("U") and r[2:] == "07")}
            nets = []
            for k in part:
                if pads.net[k] not in nets:
                    nets.append(pads.net[k])
            out.append((name, refs, nets))
            continue
        i0 = max(i for i in sw if chain[i][0].endswith("06"))
        i1 = min(i for i in sw if chain[i][0].endswith("07"))
        part = chain[i0:i1 + 1]
        refs = {r for r, n in part if not (r.startswith("U") and r[2:] in ("06", "07"))}
        nets = []
        for k in part:
            if pads.net[k] not in nets:
                nets.append(pads.net[k])
        out.append((name, refs, nets))
    return out


def _two(pads, ref):
    return sorted(n for (r, n) in pads.xy if r == ref)


def _rect_near(c, p):
    """The nearest point of copper item c (local_copper()) to p, and its distance."""
    kind, sh = c[1], c[2]
    if kind == "seg":
        (ax, ay), (bx, by), hw = sh
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
        q = (ax + t * dx, ay + t * dy)
    elif kind == "rect":
        x0, y0, x1, y1 = sh
        q = (min(max(p[0], x0 + 0.1), x1 - 0.1), min(max(p[1], y0 + 0.1), y1 - 0.1))
    else:
        return None, 1e9
    return q, math.hypot(q[0] - p[0], q[1] - p[1])


def row_ties(R, pads):
    """Every part hanging on a band row, tied to its node by planned copper, with a ground via at each of its ground
    pads (sim/PATH_MODEL.md: the router had joined the GHz rows' arms through 8-11 mm of 0.15 mm track, some by B.Cu,
    and moved the GNSS stop band's zeros to 1.4 GHz).  gen/placement.compact_row stands each arm at its node, so a
    tie is a straight 0.35 mm run across from the arm's pad to the line.  Returns (ties, vias, what was left)."""
    nt = nv = 0
    left = []
    vd = RT.VIA[0]
    for post in (False, True):
      for name, refs, nets in bank_rows(pads, post):
        rowset = set(nets)
        done = set()
        for net in nets:
            for (ref, num) in sorted(pads.of[net]):
                if ref in refs or ref in done or ref[0] in "UJT" or len(_two(pads, ref)) != 2:
                    continue
                if pads.dnp.get(ref) and not post:
                    continue                           # (after the switch, the unfitted amplifier's blocks keep their copper)
                done.add(ref)
                # every pad of this arm's parts: the ones on row nets tied to the line, the inner nets pad to pad, the
                # ground pads to a via each; an arm that leads on to a chip (the detector tap) only has its head tied
                group, inner, todo, chip = {ref}, set(), [ref], False
                while todo:
                    r = todo.pop()
                    for n in _two(pads, r):
                        m = pads.net[(r, n)]
                        if m == "GND" or m in rowset or m in inner:
                            continue
                        inner.add(m)
                        for (r2, n2) in pads.of[m]:
                            if r2[0] in "UJT" or len(_two(pads, r2)) != 2:
                                chip = True
                                continue
                            if r2 not in group:
                                group.add(r2)
                                todo.append(r2)
                if chip:
                    group, inner = {ref}, set()
                done |= group
                for r in sorted(group):
                    for n in _two(pads, r):
                        k, m = (r, n), pads.net[(r, n)]
                        p = pads.xy[k]
                        if m in rowset:
                            nt += _tie_to_line(R, pads, k, m, refs, left)
                        elif m == "GND":
                            nv += _arm_via(R, pads, k, left)
                for m in sorted(inner):
                    ks = sorted(pads.of[m], key=lambda k: (0 if k[0] == ref else 1, k))
                    for k in ks[1:]:
                        nt += _tie_pads(R, pads, ks[0], k, m, left)
    return nt, nv, left


def _lay_cu(R, cu):
    """Planned copper items ("track", NET, L, [points], w) / ("via", NET, (x, y)), full net names, each segment and via
    checked exactly against the copper already there (as revb_copper does): laid if clear, named if not.
    Returns (segments, vias, refused)."""
    ns = nv = 0
    refused = []
    for c in cu:
        net = c[1]
        if c[0] == "via":
            x, y = c[2]
            box = (x - 1.0, y - 1.0, x + 1.0, y + 1.0)
            why = []
            for L in range(RR.NL):
                _clear_of(local_copper(R, L, box), net, (x, y), (x, y), RT.VIA[0] / 2 + RR.CLEAR, why)
            if why:
                refused.append("via %s at (%.2f, %.2f): %s" % (net.split("/")[-1], x, y, ", ".join(sorted(set(why))[:4])))
                continue
            R.via(net, x, y)
            nv += 1
            continue
        _, _, L, pts, w = c
        for p, q in zip(pts, pts[1:]):
            if math.hypot(q[0] - p[0], q[1] - p[1]) < 1e-6:
                continue
            box = (min(p[0], q[0]) - 1.5, min(p[1], q[1]) - 1.5, max(p[0], q[0]) + 1.5, max(p[1], q[1]) + 1.5)
            why = []
            if not _clear_of(local_copper(R, L, box), net, p, q, w / 2 + 0.1499, why):
                refused.append("%s on %s (%.2f, %.2f)-(%.2f, %.2f): %s" % (net.split("/")[-1], RR.LAYERS[L], p[0], p[1],
                                                                          q[0], q[1], ", ".join(sorted(set(why))[:4])))
                continue
            R.track(net, L, p, q, w)
            ns += 1
    return ns, nv, refused


LEG_PIN_W = 0.2                        # P27: the pin's straight run (S2d's model: 1.4 mm at 0.20)
LEG_FEED_W = 0.3                       # the feed's ties (DC)
LEG_SW_W = 0.25                        # P28: the lines into the taps' switch (its 0.25 mm pins at 0.5 mm pitch)


GNSS_VICTIMS = ("JACK", "N1", "S0", "A0",   # each lane's input, jack to its first LNA (G<lane>_...; gen/sch_gnss.lane)
                "SM1", "SM2", "SP", "SU", "UB")   # (RC3 netlist revision 10) the splitter's arms and both outputs
GNSS_JACKS = ("J701", "J801", "J703", "J803")   # (revision 10: the UBLOX jacks too; a ref not on the board is skipped)
GNSS_LINE_KEEP = 3.0                         # P29 (SIMULATION_PLAN.md 5, 2026-11-26): no fast line on F/B within 3 mm
GNSS_JACK_KEEP = 5.0                         # ... nor within 5 mm of a GNSS jack's centre, nor a fast via
FAST_HALF = 0.15                             # a fast line's half width and a little: the keep-outs hold line centres
GNSS_CHANNEL = 0.5                           # mm between the inner layers' crossing channels along an input line (a pair's legs in neighbouring ones)


def gnss_keepouts(R, pads):
    """P29 (the coordinator, 2026-11-26, from S2e's GNSS p5 EM run: TX0 into lane 0's input, 48 dB against 59;
    tools/launch_check.py --gnss-keepout is the gate): every fast net (both legs of each routes.ROUTE_PAIRS pair) gets
    zones of its own (routing.Router.zone_keep, applied only to its own searches):
      - F.Cu and B.Cu: no track within GNSS_LINE_KEEP (edge to edge) of any copper of a GNSS input (G?_JACK, G?_N1,
        G?_S0, G?_A0: the jack to the first LNA), on either outer layer (an outer crossing is one too);
      - In2 and In3: inside that band only straight across, at right angles to the input's segment, along channels one
        cell wide every GNSS_CHANNEL mm (the gate asks 60 degrees or more; In1's solid ground lies over them);
      - no via within the band (by a via's radius more), nor within GNSS_JACK_KEEP of a GNSS jack's centre (J701, J801),
        nor a track on any layer there; the cans keep every via out already.
    Returns a summary."""
    g = R.g
    full = {}
    for name in R.nets:
        full.setdefault(name.split("/")[-1], name)
    victims = {full[n] for n in ("G%d_%s" % (l, v) for l in (0, 1) for v in GNSS_VICTIMS) if n in full}
    band, vband, inner, chan, chan_ext = set(), set(), set(), set(), set()
    VIA_R = RT.VIA[0] / 2 + 0.06
    for net in victims:
        for i in R.by_net.get(net, []):
            it = R.items[i]
            if it.what != "track" or not it.seg:
                continue
            _, a, b, w = it.seg
            r = GNSS_LINE_KEEP + w / 2 + FAST_HALF
            rv = GNSS_LINE_KEEP + w / 2 + VIA_R
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            n = max(1, int(L / 0.25))
            for t in range(n + 1):
                x, y = a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n
                band.update(g._disc(x, y, r))
                vband.update(g._disc(x, y, rv))
            if L < 1e-6:
                continue
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            seg_cells = set()
            for t in range(n + 1):
                seg_cells.update(g._disc(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n, r))
            inner |= seg_cells
            for k in seg_cells:
                x, y = g.pos(k)
                along = (x - a[0]) * ux + (y - a[1]) * uy
                if 0.5 < along < L - 0.5:
                    m = along % GNSS_CHANNEL
                    if min(m, GNSS_CHANNEL - m) < 0.0355:
                        chan.add(k)
            # (gen/pairs.py: a coupled pair's centreline crosses along a channel, its legs beside it; the keep-out it
            # obeys is the band grown by a leg's offset, so the channel runs on 0.35 mm past the band's edge)
            for t in range(n + 1):
                for k in g._disc(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n, r + 0.35):
                    if k in chan_ext:
                        continue
                    x, y = g.pos(k)
                    along = (x - a[0]) * ux + (y - a[1]) * uy
                    if 0.5 < along < L - 0.5:
                        m = along % GNSS_CHANNEL
                        if min(m, GNSS_CHANNEL - m) < 0.0355:
                            chan_ext.add(k)
        for k in pads.of.get(net, []):
            w, h = pads.size[k]
            x, y = pads.xy[k]
            band.update(g._disc(x, y, GNSS_LINE_KEEP + max(w, h) / 2 + FAST_HALF))
            vband.update(g._disc(x, y, GNSS_LINE_KEEP + max(w, h) / 2 + VIA_R))
    jack, vjack = set(), set()
    for ref in GNSS_JACKS:
        if ref in pads.centre:
            x, y = pads.centre[ref]
            jack.update(g._disc(x, y, GNSS_JACK_KEEP + FAST_HALF))
            vjack.update(g._disc(x, y, GNSS_JACK_KEEP + VIA_R))
    inner_keep = (inner - chan) | jack
    keep = {0: band | jack, 2: band | jack, 1: inner_keep, 3: inner_keep}
    novia = vband | vjack
    fast = [n for p, q, _, _ in ROUTE_PAIRS for n in (p, q)]
    R.zone_keep = {}
    R.gnss_parts = dict(band=band, jack=jack, inner=inner, chan_ext=chan_ext)
    for n in fast:
        if n in full:
            R.zone_keep[full[n]] = (keep, novia)
    return "%d victim nets, %d band cells (%d channel cells on In2/In3), %d jack cells" % (
        len(victims), len(band), len(chan), len(jack))


P30_NETS = ("G0_N1", "G0_D", "G1_N1", "G1_D")    # the GNSS chains' In2 legs (S2g's p9 diagnostic, 2026-11-26)
P30_BAND = 1.1                                    # mm each side of a leg's centre: its GND fence vias at 1 mm pitch


P30_PITCH = 1.0                                   # mm along a leg, at most, between one side's fence vias
P30_OFFS = (0.65, 0.75, 0.55, 0.85)               # mm from the leg's centre, tried in order (gen/stitch.P30_OFF)
# (optional since S2g's a+b run, 2026-11-26: with the chain's ends on F.Cu inside the cans, fences on the In2 left
# outside them buy nothing, 100.7 dB against b's 101.5; the tunnels' flanking GND vias, revb_plan, stay required.
# DRONECHIRP_P30_FENCE=0 drops them, e.g. where they wall another net in)
P30_FENCE = os.environ.get("DRONECHIRP_P30_FENCE", "0") == "1"     # (off: fin19's walled G1_VT and +2V5_CML in)


def _p30_free(R, copper, gxy, x, y):
    """A GND fence via at (x, y).  The grid's via bans there are not its own: the cans' ("no other via in them") and the
    In2 crossings' (another net's via would cut In3's reference fill; a ground via joins it).  So: inside the board,
    no router item's via class on any layer (the slots' edges, the pours), clear of every other net's copper on every
    layer, of every pad (its own net's too), and 0.5 mm (hole to hole) from every other via."""
    if not (R.g.x0 + 1.0 <= x < R.g.x0 + R.g.w - 1.0 and 1.0 <= y < R.g.h - 1.0):
        return False
    k = R.g.k(x, y)
    if any(R.g.g[(L, "via")][k] for L in range(RR.NL)):
        return False
    need = RT.VIA[0] / 2 + RR.CLEAR
    if not all(_clear_of(copper[L], "GND", (x, y), (x, y), need) for L in range(RR.NL)):
        return False
    pads_ = [c for L in range(RR.NL) for c in copper[L] if c[4] not in ("via", "track") and not c[4].startswith("copper")]
    if not _clear_of(pads_, "<none>", (x, y), (x, y), need):
        return False                              # (no via in any pad, its own net's either)
    vxy = [c[2][:2] for c in copper[0] if c[4] == "via"] + list(gxy)
    return all(math.hypot(x - a, y - b) >= 0.5 for a, b in vxy)


def p30_fence_vias(R, pitch=P30_PITCH):
    """P30 (Pod fix agent 4, 2026-11-26): the GNSS chains' In2 legs (P30_NETS, planned copper by now) fenced In1 to
    In3 by GND through vias both sides, at most `pitch` apart, laid before the router so its lines go round them (a
    fence added at the refill found room for 14 of 95 spots on fin8: other nets' F, B and In3 copper stood there).
    Returns a summary."""
    full = {}
    for name in R.nets:
        full.setdefault(name.split("/")[-1], name)
    gxy = [(R.items[i].seg[1], R.items[i].seg[2]) for i in R.by_net.get("GND", [])
           if R.items[i].what == "via" and R.items[i].seg and R.items[i].stamp]
    n = gaps = nseg = 0
    where = []
    for short in P30_NETS:
        net = full.get(short)
        for i in list(R.by_net.get(net, [])) if net else []:
            it = R.items[i]
            if it.what != "track" or not it.seg or it.seg[0] != 1:
                continue
            _, a, b, w = it.seg
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 1e-3:
                continue
            nseg += 1
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            box = (min(a[0], b[0]) - 2.0, min(a[1], b[1]) - 2.0, max(a[0], b[0]) + 2.0, max(a[1], b[1]) + 2.0)
            copper = {LL: local_copper(R, LL, box) for LL in range(RR.NL)}
            m = max(1, int(math.ceil(L / pitch)))
            for side in (1, -1):
                nx, ny = -uy * side, ux * side
                for t in range(m + 1):
                    d = L * t / m
                    ix, iy = a[0] + ux * d + nx * P30_OFFS[0], a[1] + uy * d + ny * P30_OFFS[0]
                    if any(math.hypot(ix - gx, iy - gy) <= pitch / 2 for gx, gy in gxy):
                        continue
                    q = None
                    for off in P30_OFFS:
                        for sh in (0.0, 0.15, -0.15, 0.3, -0.3):
                            c = (a[0] + ux * (d + sh) + nx * off, a[1] + uy * (d + sh) + ny * off)
                            if _p30_free(R, copper, gxy, *c):
                                q = c
                                break
                        if q:
                            break
                    if q is None:
                        gaps += 1
                        where.append("%s (%.1f, %.1f)" % (short, ix, iy))
                        if os.environ.get("DRONECHIRP_P30_DEBUG") and gaps <= 8:
                            why = []
                            for LL in range(RR.NL):
                                _clear_of(copper[LL], "GND", (ix, iy), (ix, iy), RT.VIA[0] / 2 + RR.CLEAR, why)
                            print("   P30 DEBUG %s (%.2f, %.2f): novia %d, in the way: %s" % (
                                short, ix, iy, R.g.novia[R.g.k(ix, iy)], ", ".join(sorted(set(why)))[:300]), flush=True)
                        continue
                    R.via("GND", *q)
                    r_ = RT.VIA[0] / 2
                    for LL in range(RR.NL):
                        copper[LL].append(("GND", "disc", (q[0], q[1], r_), (q[0] - r_, q[1] - r_, q[0] + r_, q[1] + r_),
                                           "via"))
                    gxy.append(q)
                    n += 1
    return "%d In2 segments of %s, %d GND fence vias laid, %d fence points with no room%s" % (
        nseg, "/".join(P30_NETS), n, gaps, (": " + ", ".join(where[:10])) if where else "")


def p30_reserve(R):
    """P30, provisional (the coordinator, 2026-11-26, until S2g's reruns give the rule): room along the GNSS chains' In2
    legs (P30_NETS) for GND fence vias at 1 mm pitch both sides: no other net's via within P30_BAND of a leg, nor its
    track on In2 there.  Returns a summary."""
    g = R.g
    full = {}
    for name in R.nets:
        full.setdefault(name.split("/")[-1], name)
    band = set()
    n = 0
    for short in P30_NETS:
        net = full.get(short)
        for i in R.by_net.get(net, []) if net else []:
            it = R.items[i]
            if it.what != "track" or not it.seg or it.seg[0] != 1:
                continue
            _, a, b, w = it.seg
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            m = max(1, int(L / 0.25))
            for t in range(m + 1):
                band.update(g._disc(a[0] + (b[0] - a[0]) * t / m, a[1] + (b[1] - a[1]) * t / m, P30_BAND))
            n += 1
    own = set()
    for short in P30_NETS:
        net = full.get(short)
        for i in R.by_net.get(net, []) if net else []:
            for L, cells in R.items[i].cells.items():
                if L == 1:
                    own.update(cells)
    for k in band:
        g.novia[k] = 1
        if k not in own:
            g.keep[1][k] = 1
    return "%d In2 segments of %s, %d cells kept free of other nets' vias and In2 tracks" % (
        n, "/".join(P30_NETS), len(band))


def leg_ties(R, pads):
    """(P27, pod fix agent 2, 2026-11-26: the ECP5 tap helper's option (a).)  Each flip-flop leg by planned copper, as
    gen/placement.ff_legs placed its parts: the pin's straight run (PIN_RUN at LEG_PIN_W), the 0.29 mm line outward
    to the corner over the loopback tap's centred pad and past the injection tap's pad edge, down into the DC block's
    node pad, and the block's far pad along the balun's pin row to its pin; the injection tap's and the corner choke's
    pads joined to the line inside the pads (no arm); the loopback tap's far pad to its F-B via, the via to its block
    C?08 / C?10 on the bottom; the balun's middle (ground) pin to the ground via between the loop vias
    (gen/decap_plan.tx_flipflop lays it and the loop vias' ground vias); the feed beyond the choke: Q's by a via past
    the choke's far pad to its parts on the bottom, Q-bar's by a via under the choke's far pad to its 330 nH || 680 on
    the bottom and one back up to its 10 uH || 680 on top.  pair_lines_by_plan then finds each leg laid (_plan_joins).
    Returns (pieces laid, what was left)."""
    left, cu = [], []
    net_of = lambda ref, num: pads.net.get((ref, num))
    xy = lambda ref, num: pads.xy[(ref, num)]

    def two(ref, node):
        """(the pad on `node`, the other pad) as keys"""
        ks = sorted(n for (r, n) in pads.xy if r == ref)
        a, b = ks[0], ks[1]
        return ((ref, a), (ref, b)) if pads.net[(ref, a)] == node else ((ref, b), (ref, a))

    def T(net, L, pts, w):
        cu.append(("track", net, L, [tuple(p) for p in pts], w))

    def V(net, p):
        cu.append(("via", net, tuple(p)))
    for h in (2, 3):
        ff, bal = "U%d01" % h, "T%d01" % h
        if (ff, "11") not in pads.xy:
            continue
        for sgn, pin, blk, tap, lblk, inj, l1, l2, r2, l3, r3, bpin in (
                (+1, "11", "C%d09" % h, "R%d05" % h, "C%d08" % h, "R%d84" % h, "L%d86" % h, "L%d87" % h, "R%d87" % h,
                 "L%d88" % h, "R%d88" % h, "3"),
                (-1, "10", "C%d11" % h, "R%d06" % h, "C%d10" % h, "R%d85" % h, "L%d89" % h, "L%d90" % h, "R%d90" % h,
                 "L%d91" % h, "R%d91" % h, "5")):
            node = net_of(ff, pin)
            p0 = xy(ff, pin)
            y1 = p0[1] + PIN_RUN
            nb, fb = two(blk, node)
            xs, yB = pads.xy[nb]
            # the line: pin run, outward, down into the block; the block's far pad to the balun's pin
            T(node, 0, [p0, (p0[0], y1)], LEG_PIN_W)
            T(node, 0, [(p0[0], y1), (xs, y1), (xs, yB)], RF_W)
            T(pads.net[fb], 0, [pads.xy[fb], xy(bal, bpin)], RF_W)
            # the injection tap: from the line into its pad's centre (the pad's edge is on the line)
            ni, fi = two(inj, node)
            T(node, 0, [(pads.xy[ni][0], y1), pads.xy[ni]], RF_W)
            # the corner choke: from the corner into its node pad (against the corner)
            nl, fl = two(l1, node)
            T(node, 0, [(xs, y1), (pads.xy[nl][0], y1)], RF_W)
            # the loopback tap: its pad is centred on the line; far pad -> F-B via -> its block on the bottom
            nt, ft = two(tap, node)
            fnet = pads.net[ft]
            xf_, yf_ = pads.xy[ft]
            yv = yf_ + PL.TAP_VIA_DY
            T(fnet, 0, [(xf_, yf_), (xf_, yv)], RF_W)
            V(fnet, (xf_, yv))
            n8, f8 = two(lblk, fnet)
            T(fnet, 2, [(xf_, yv), pads.xy[n8]], RF_W)
            if sgn > 0:
                # the balun's middle pin (ground) to the ground via between the loop vias (decap_plan lays the via)
                xm = (p0[0] + xy(ff, "10")[0]) / 2
                T("GND", 0, [(xm, yv + PL.TAP_MID_DY), xy(bal, "4")], 0.25)
            # the feed beyond the choke
            n1 = pads.net[fl]
            xc1, yc1 = pads.xy[fl]
            a2, b2 = two(l2, n1)
            ra2, rb2 = two(r2, n1)
            n2 = pads.net[b2]
            a3, b3 = two(l3, n2)
            ra3, rb3 = two(r3, n2)
            if sgn > 0:
                v1 = (xc1 + 0.66, yc1)
                T(n1, 0, [(xc1, yc1), v1], LEG_FEED_W)
                V(n1, v1)
                T(n1, 2, [v1, (v1[0], pads.xy[a2][1]), pads.xy[a2]], LEG_FEED_W)
                T(n1, 2, [pads.xy[a2], pads.xy[ra2]], LEG_FEED_W)
                T(n2, 2, [pads.xy[b2], (pads.xy[rb2][0], pads.xy[b2][1]), pads.xy[rb2]], LEG_FEED_W)
                T(n2, 2, [pads.xy[b2], pads.xy[a3]], LEG_FEED_W)
                T(n2, 2, [pads.xy[a3], (pads.xy[ra3][0], pads.xy[a3][1]), pads.xy[ra3]], LEG_FEED_W)
            else:
                v1 = (xc1, yc1 + PL.TAP_FEED_DY)
                T(n1, 0, [(xc1, yc1), v1], LEG_FEED_W)
                V(n1, v1)
                T(n1, 2, [v1, (pads.xy[a2][0], v1[1]), pads.xy[a2]], LEG_FEED_W)
                T(n1, 2, [pads.xy[a2], pads.xy[ra2]], LEG_FEED_W)
                T(n2, 2, [pads.xy[rb2], (pads.xy[rb2][0], pads.xy[b2][1]), pads.xy[b2]], LEG_FEED_W)
                v2 = (pads.xy[b2][0], pads.xy[b2][1] + 0.65)
                T(n2, 2, [pads.xy[b2], v2], LEG_FEED_W)
                V(n2, v2)
                T(n2, 0, [v2, (pads.xy[ra3][0], v2[1]), pads.xy[ra3]], LEG_FEED_W)
                T(n2, 0, [pads.xy[ra3], (pads.xy[ra3][0], pads.xy[a3][1]), pads.xy[a3]], LEG_FEED_W)
            # the last stage's two parts, their rail ends: pad to pad (the rail itself is the router's / the pours')
            n3 = pads.net[b3]
            L3 = 2 if pads.layer.get(l3) == 2 else 0
            T(n3, L3, [pads.xy[b3], (pads.xy[rb3][0], pads.xy[b3][1]), pads.xy[rb3]], LEG_FEED_W)
        # P28 option Y: the taps' own switch U?12 under the balun (gen/placement.ff_legs): each block's far pad down,
        # 45 degrees in and straight into its A pin (A0n: the P leg, A0p: the N leg; LEG_SW_W, the pins' width); VCC
        # (pin 6) up to its 100 nF, whose ground pad takes a via; C0n / C0p (pins 14 / 15) down into the 49.9 ohm
        # dummies, whose ground pads take a via each.  The B pins (LOOP) and SEL are the router's.
        sw = "U%d12" % (h + 5)
        if (sw, "3") in pads.xy:
            for blk, pin in (("C%d08" % h, "4"), ("C%d10" % h, "3")):
                net = pads.net[(sw, pin)]
                f8 = next(k for k in pads.of[net] if k[0] == blk)
                (xa, ya), (xp, yp) = pads.xy[f8], pads.xy[(sw, pin)]
                d = abs(xa - xp)
                T(net, 2, [(xa, ya), (xa, yp - 0.55 - d), (xp, yp - 0.55), (xp, yp)], LEG_SW_W)
            vnet = pads.net[(sw, "6")]
            cdec = next(k for k in pads.of[vnet] if k[0] == "C%d35" % (h + 5))
            (x6, y6), (xd, yd) = pads.xy[(sw, "6")], pads.xy[cdec]
            T(vnet, 2, [(x6, y6), (x6, y6 - 0.55), (xd, y6 - 0.55 - (xd - x6)), (xd, yd)], LEG_SW_W)
            gk = next(k for k in pads.of["GND"] if k[0] == cdec[0])
            gx, gy = pads.xy[gk]
            T("GND", 2, [(gx, gy), (gx, gy - 0.67)], 0.25)
            V("GND", (gx, gy - 0.67))
            # the loop line's escape, as a pair (2026-11-26: routed from the pins, the first leg walled the second's pin in):
            # B0n (pin 18, P) and B0p (pin 19, N) straight down past the dummies' ground vias, P turning east first and
            # N 0.5 mm below it, east past the dummies; the router goes on from the two ends
            r20 = next(k for k in pads.of["GND"] if k[0] == "R%d20" % (h + 5))
            yP = pads.xy[r20][1] + 0.6 + 0.5
            xE = pads.xy[r20][0] + 1.2
            # (Pod fix agent 4, 2026-11-26: lane 1's mux U811 lies WEST of U812, so an east escape left the coupled pass
            # no centre cell at the pins (fin8-fin12's LOOP1 "coupled" for 1.8 mm, or two legs): there N (pin 19, the
            # west one) turns west first, 0.75 mm below the pins, P 0.5 mm below it, both to 1.3 mm west of pin 19)
            far = [k for k in pads.of[pads.net[(sw, "18")]] if k[0] != sw]
            if far and pads.xy[far[0]][0] < pads.xy[(sw, "18")][0]:
                x19, y19 = pads.xy[(sw, "19")]
                xW = x19 - 1.3
                for pin, dy in (("19", 0.75), ("18", 1.25)):
                    net = pads.net[(sw, pin)]
                    xp, yp = pads.xy[(sw, pin)]
                    T(net, 2, [(xp, yp), (xp, y19 + dy), (xW, y19 + dy)], 0.2)
            else:
                for pin, dy in (("18", 0.0), ("19", 0.5)):
                    net = pads.net[(sw, pin)]
                    xp, yp = pads.xy[(sw, pin)]
                    T(net, 2, [(xp, yp), (xp, yP + dy), (xE, yP + dy)], 0.2)
            for rr, pin in (("R%d20" % (h + 5), "14"), ("R%d21" % (h + 5), "15")):
                net = pads.net[(sw, pin)]
                rk = next(k for k in pads.of[net] if k[0] == rr)
                (xp, yp), (xr, yr) = pads.xy[(sw, pin)], pads.xy[rk]
                T(net, 2, [(xp, yp), (xp, yp + 0.55), (xr, yr)], LEG_SW_W)
                gk = next(k for k in pads.of["GND"] if k[0] == rr)
                gx, gy = pads.xy[gk]
                T("GND", 2, [(gx, gy), (gx, gy + 0.6)], 0.25)
                V("GND", (gx, gy + 0.6))
    ns, nv, refused = _lay_cu(R, cu)
    for r in refused:
        left.append("PLANNED LEG COPPER REFUSED: " + r)
    return ns + nv, left


def _tie_to_line(R, pads, k, net, refs, left):
    p = pads.xy[k]
    box = (p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3)
    copper = local_copper(R, 0, box)
    best = None
    for c in copper:
        if c[0] != net or c[4] == "%s.%s" % k:
            continue
        if c[1] == "rect" and c[4].split(".")[0] not in refs and not c[4].startswith("U"):
            continue                                   # another arm's pad: tie to the line or the series pads only
        q, d = _rect_near(c, p)
        if q is not None and (best is None or d < best[1]):
            best = (q, d)
    if best is None:
        left.append("%s.%s: no line of %s near" % (k[0], k[1], net.split("/")[-1]))
        return 0
    q, d = best
    if d < 0.05:
        return 0                                       # already on it
    if d > 1.6:
        left.append("%s.%s: %.2f mm from its node" % (k[0], k[1], d))
    if not _clear_of(copper, net, p, q, ARM_W / 2 + RR.CLEAR):
        why = []
        _clear_of(copper, net, p, q, ARM_W / 2 + RR.CLEAR, why)
        left.append("%s.%s tie blocked by %s" % (k[0], k[1], ", ".join(why[:3])))
        return 0
    R.track(net, 0, p, q, ARM_W)
    return 1


def _tie_pads(R, pads, a, b, net, left, width=ARM_IN_W):
    """Two pads of an arm's inner net: straight if they line up, else an L, else a diagonal."""
    pa, pb = pads.xy[a], pads.xy[b]
    box = (min(pa[0], pb[0]) - 2, min(pa[1], pb[1]) - 2, max(pa[0], pb[0]) + 2, max(pa[1], pb[1]) + 2)
    copper = local_copper(R, 0, box)
    need = width / 2 + RR.CLEAR
    cands = []
    if abs(pa[0] - pb[0]) < 0.05 or abs(pa[1] - pb[1]) < 0.05:
        cands.append([pa, pb])
    else:
        xm = (pa[0] + pb[0]) / 2
        cands += [[pa, (xm, pa[1]), (xm, pb[1]), pb], [pa, (pa[0], pb[1]), pb], [pa, (pb[0], pa[1]), pb], [pa, pb]]
    for pts in cands:
        if all(_clear_of(copper, net, u, v, need) for u, v in zip(pts, pts[1:])):
            for u, v in zip(pts, pts[1:]):
                if math.hypot(v[0] - u[0], v[1] - u[1]) > 1e-6:
                    R.track(net, 0, u, v, width)
            return 1
    left.append("%s.%s-%s.%s: no clear tie" % (a + b))
    return 0


def _arm_via(R, pads, k, left):
    """A ground via at an arm part's ground pad: along the part's axis beyond the pad, else beside it, else inward;
    its ring just touching the pad, joined by a short track."""
    ref, num = k
    p = pads.xy[k]
    c = pads.centre[ref]
    w, h = pads.size[k]
    ax, ay = p[0] - c[0], p[1] - c[1]
    L = math.hypot(ax, ay) or 1.0
    ux, uy = ax / L, ay / L                            # outward along the part
    vx, vy = -uy, ux
    half_along = abs(ux) * w / 2 + abs(uy) * h / 2
    half_across = abs(vx) * w / 2 + abs(vy) * h / 2
    r = RT.VIA[0] / 2
    box = (p[0] - 2.5, p[1] - 2.5, p[0] + 2.5, p[1] + 2.5)
    copper = {L_: local_copper(R, L_, box) for L_ in range(RR.NL)}
    for dx, dy, d in ((ux, uy, half_along), (vx, vy, half_across), (-vx, -vy, half_across)):
        for extra in (0.05, 0.2, 0.35):
            x, y = p[0] + dx * (d + r + extra), p[1] + dy * (d + r + extra)
            if _via_free(R, copper, "GND", x, y):
                R.via("GND", x, y)
                R.track("GND", 0, p, (x, y), 0.3)
                return 1
    left.append("%s.%s: no room for its ground via" % k)
    return 0


def stub_finger_vias(R, pads):
    """Ground vias down the pour fingers between neighbouring printed stubs: at the line end of each finger and every
    1.2 mm along it, to the shorter neighbour's tip (sim/em_stubs/README.md: without them the fingers couple the stubs
    and the 5.1 GHz notch sits 4.3 % low).  Returns the count."""
    n = 0
    stubs = {}
    for (ref, num), (x, y) in pads.xy.items():
        if ref.startswith("TL"):
            w, h = pads.size[(ref, num)]                       # the custom pad's box: the stub itself
            stubs.setdefault(ref[:3], []).append((y, x, max(w, h)))
    for ch, lst in stubs.items():
        lst.sort()
        side = 1.0 if lst[0][1] < 25 else -1.0                 # channel A's stubs point +x, B's -x
        for (ya, xa, la), (yb, xb, lb) in zip(lst, lst[1:]):
            ym, L = (ya + yb) / 2, min(la, lb)
            d = 0.85                                           # clear of the stub section's inductor pads (0.64 mm wide)
                                                               # and the line's coplanar gap: 0.3 mm copper to copper
            while d < L - 0.4:
                n += _stub_via(R, xa + side * d, ym)
                d += 1.2
    return n


def _stub_via(R, x, y):
    """A ground via of the stub section where it must go: refused, loudly, if another net's copper is there (a heater
    on the bottom), never placed on it."""
    box = (x - 1.0, y - 1.0, x + 1.0, y + 1.0)
    copper = {L_: local_copper(R, L_, box) for L_ in range(RR.NL)}
    need = RT.VIA[0] / 2 + RR.CLEAR
    if all(_clear_of(copper[L_], "GND", (x, y), (x, y), need) for L_ in range(RR.NL)):
        R.via("GND", x, y)
        return 1
    print("   STUB VIA BLOCKED at (%.2f, %.2f): move what is there (gen/placement.BANK_KEEP_BOTTOM)" % (x, y))
    return 0


def stub_section_fence(R, pads):
    """The stub section's outer fence (sim/em_stubs/README.md part 2): its short pad-to-pad segments get no fence from
    fence(), and without one the pour beside it runs unstitched to the board's edge, costing 14 dB at 6.5-8 GHz.  Ground
    vias 1.0 mm out from the line's centre, on the side away from the stubs, every 1.2 mm from the first inductor to
    the last; and one on the stub side at each end (where no stub is).  Returns the count."""
    n = 0
    for h, ch in (("2", "A"), ("3", "B")):
        ls = ["L%s%02d" % (h, 92 + j) for j in range(5)]
        if not all((l, "1") in pads.xy for l in ls):
            continue
        x = PL.LINE_X[ch]
        inward = 1.0 if ch == "A" else -1.0            # the stubs point toward the middle
        ys = sorted(pads.xy[(l, p)][1] for l in ls for p in ("1", "2"))
        y0, y1 = ys[0] - 0.3, ys[-1] + 0.3
        k = 0
        while y0 + 1.2 * k <= y1 + 1e-6:
            n += _stub_via(R, x - inward * 1.0, y0 + 1.2 * k)
            k += 1
        for l in (ls[0], ls[-1]):
            yc = (pads.xy[(l, "1")][1] + pads.xy[(l, "2")][1]) / 2
            n += _stub_via(R, x + inward * 1.0, yc)
    return n


import revb_plan as RVB


RR_LAYER = {0: pcbnew.F_Cu, 1: pcbnew.In2_Cu, 2: pcbnew.B_Cu, 3: pcbnew.In3_Cu}


def revb_copper(R, pads):
    """Rev B's GNSS front ends, the samplers' D feeds and clock legs, and the fanout's Q0/Q2 escapes, as
    gen/revb_plan.py draws them (the same geometry gen/placement.revb_parts placed the parts by).  Each segment and via
    is checked exactly against the copper already there, laid if clear and named if not.  Then the cans' insides are
    closed to every other net on the top layer and to every via, and the top and bottom layers over the chains' In2
    crossings to every track (B.Cu's ground fill is those lines' near reference).  Returns (segments, vias, refused)."""
    full = {}
    for name in R.nets:
        full.setdefault(name.split("/")[-1], name)
    # (agent 15, RC3 phase B) the plan's modules write absolute board mm for the board before the cold end grew: they
    # are run in that frame (every pin moved back by outline.old_xy) and their copper moved forward by outline.gy
    xy0 = lambda r, n: _O.old_xy(pads.xy[(r, n)])
    chips = {r: _O.old_xy(pads.centre[r]) for r in pads.centre if r[:3] in ("FL7", "FL8", "U70", "U80")}
    cu = []
    r10 = ("J703", "1") in pads.xy          # (RC3 netlist revision 10: the on-board splitters, gen/rc3_split)
    import rc3_supply as _S3q
    q9f = REV.RC3 and _S3q.q501_at_9f(xy0)
    for lane in (0, 1):
        parts, c, exit_ = RVB.front_end(lane, chips, r10=r10, q501_9f=q9f)
        cu += c + RVB.sampler_d(lane, exit_, xy0("U%d10" % (7 + lane), "2"))
    cu += RVB.clocks(xy0)[1]
    two = {}
    for (r, n), net in pads.net.items():
        two.setdefault(r, set()).add(net.split("/")[-1])
    between = lambda a, b: next(r for r, ns in two.items() if ns == {a, b})
    cu += RVB.taps(xy0, between)[1]                                # round seven: the fast lines' taps, below
    cu += RVB.escapes(xy0)                                          # the six-layer round's walled-in pins
    cu += RVB.mux_lines(xy0)
    cu += RVB.power_entry(xy0)                                      # 2026-11-26: the 5 V entry's pours and vias
    cu += RVB.gtp_escapes(xy0)                                      # 2026-11-26: the GTP TX pairs out of J1
    try:
        import decap_plan                                          # 2026-11-26: the CML and PLL pins' decoupling
        cu += decap_plan.copper(xy0)
    except ImportError:
        pass
    cu += RVB.u104_supply(xy0)
    if REV.RC3:                                                    # (RC3 D3, D4: gen/rc3_supply.py, the supply plan's
        import rc3_supply                                          # rows laid as planned copper, before any signal)
        cu += rc3_supply.copper(xy0, lambda r, n: pads.net.get((r, n), "").split("/")[-1])
    cu = _O.shift_items(cu)
    if r10:                                 # (revision 10) the splitters' RF copper, board mm from the pads as placed
        import rc3_split
        for lane in (0, 1):
            cu += rc3_split.copper(lane, lambda r, n: pads.xy[(r, n)])
    ns = nv = 0
    refused = []
    for c in cu:
        if c[0] == "keepout":                      # (RC3, agent 11) ("keepout", LAYER, pts): no fill on that layer there
            z = pcbnew.ZONE(R.board)                # (the Kelvin taps' via antipad in the In2 +2V5_CML plane)
            z.SetIsRuleArea(True)
            z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False)
            z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
            z.SetLayer(RR_LAYER[c[1]])
            z.SetZoneName("antipad")
            ol = z.Outline()
            ol.NewOutline()
            for x, y in c[2]:
                ol.Append(R.P(x, y))
            R.board.Add(z)
            continue
        net = full.get(c[1])
        if net is None:
            refused.append("no net %s" % c[1])
            continue
        if c[0] == "zone":                         # a small pour (power_entry): its pads joined solidly
            z = R.zone(net, RR_LAYER[c[2]], c[3], priority=3, clearance=0.2, min_width=0.2, connect="solid",
                       name=c[1] + " entry", item=True, block_vias=True)
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)   # (a sliver cut off by a via is no island)
            continue
        if c[0] == "via":
            x, y = c[2]
            box = (x - 1.0, y - 1.0, x + 1.0, y + 1.0)
            copper = {L: local_copper(R, L, box) for L in range(RR.NL)}
            why = []
            size = c[3] if len(c) > 3 else RT.VIA     # (RC3 rows may name their via's size: the trunk class 0.60/0.30)
            for L in range(RR.NL):
                _clear_of(copper[L], net, (x, y), (x, y), size[0] / 2 + RR.CLEAR, why)
            if why:
                refused.append("via %s at (%.2f, %.2f): %s" % (c[1], x, y, ", ".join(sorted(set(why))[:4])))
                continue
            if FEED_SNAP:
                # (pod agent 24, 2026-12-16; DRONECHIRP_FEED_SNAP=1, Phase 2) a planned via within FEED_SNAP_R of a
                # standing via of its net is one via: the larger drill stands (the trunk class over the router's), the
                # other is not laid or is taken out.  fr5l v7's plan_drc 1: decap_plan.PH_LINKS' pw5b +5V via (R497.2 +
                # (-1.56, 2.9) = (33.90, 5.50), router size) and rc3_supply's TRUNK_VIA at (33.85, 5.45), 0.07 mm apart,
                # two drill hits the finish had to merge.  The stubs that ended on the one taken out end inside the
                # other's pad (0.07 mm off its centre), on the same layers.
                near_ = [i for i in R.by_net.get(net, []) if R.items[i].what == "via" and R.items[i].seg
                         and 0.001 < math.hypot(R.items[i].seg[1] - x, R.items[i].seg[2] - y) <= FEED_SNAP_R]
                if near_:
                    i = min(near_, key=lambda i: math.hypot(R.items[i].seg[1] - x, R.items[i].seg[2] - y))
                    sx, sy, sd = R.items[i].seg[1:4]
                    if size[1] <= sd + 1e-6:
                        print("router: planned via %s (%.3f, %.3f) %.2f/%.2f not laid: on the standing %.2f-drill via "
                              "(%.3f, %.3f), %.3f mm off (FEED_SNAP)" % (c[1], x, y, size[0], size[1], sd, sx, sy,
                                                                        math.hypot(sx - x, sy - y)), flush=True)
                        continue
                    R._kill(i)
                    print("router: planned via %s (%.3f, %.3f) %.2f/%.2f laid in place of the standing %.2f-drill via "
                          "(%.3f, %.3f), %.3f mm off (FEED_SNAP)" % (c[1], x, y, size[0], size[1], sd, sx, sy,
                                                                    math.hypot(sx - x, sy - y)), flush=True)
            R.via(net, x, y, size) if len(c) > 3 else R.via(net, x, y)
            nv += 1
            continue
        _, _, L, pts, w = c
        for p, q in zip(pts, pts[1:]):
            if math.hypot(q[0] - p[0], q[1] - p[1]) < 1e-6:
                continue
            box = (min(p[0], q[0]) - 1.5, min(p[1], q[1]) - 1.5, max(p[0], q[0]) + 1.5, max(p[1], q[1]) + 1.5)
            why = []
            # the rules' 0.15 mm, not the grid's 0.16: a line as wide as the pad it leaves, along the pad's axis, is as
            # far from the neighbouring pins as the pad is (0.15 mm at the LNA's 0.4 mm pitch); the grid's margin
            # refused every LNA pin's line
            if not _clear_of(local_copper(R, L, box), net, p, q, w / 2 + 0.1499, why):
                refused.append("%s on %s (%.2f, %.2f)-(%.2f, %.2f): %s" % (c[1], RR.LAYERS[L], p[0], p[1], q[0], q[1],
                                                                          ", ".join(sorted(set(why))[:4])))
                continue
            R.track(net, L, p, q, w)
            ns += 1
    # each B8666's GNSS port (pad 4) to its 49.9 ohm termination, straight out along the pad's row: the pad sits 0.1025 mm
    # from the part's ground bar, so the grid router (0.16 mm) can never leave it (every route since rev B failed these
    # four nets in 0 steps).  The part's own pads at the rules' 0.10 mm (gen/project.py "B8666 necks"), the rest at 0.15.
    for (ref, num), net in sorted(pads.net.items()):
        if num != "4" or pads.fp.get(ref, "") != "RF360_SMD1713-10P_1.7x1.3mm":
            continue
        others = [k for k in pads.of.get(net, []) if k != (ref, num)]
        if len(others) != 1:
            continue
        p, q = pads.xy[(ref, num)], pads.xy[others[0]]
        box = (min(p[0], q[0]) - 1.5, min(p[1], q[1]) - 1.5, max(p[0], q[0]) + 1.5, max(p[1], q[1]) + 1.5)
        cop = local_copper(R, 0, box)
        own = [c for c in cop if c[4].startswith(ref + ".")]
        rest = [c for c in cop if not c[4].startswith(ref + ".")]
        why = []
        if _clear_of(rest, net, p, q, 0.125 + 0.1499, why) and _clear_of(own, net, p, q, 0.125 + 0.0999, why):
            R.track(net, 0, p, q, 0.25)
            ns += 1
        else:
            refused.append("%s GNSS port tie: %s" % (ref, ", ".join(sorted(set(why))[:4])))
    # (Pod layout agent 17, 2026-12-09) each B8666's ground web: the part has seven ground lands, all numbered 2, 0.1025 mm
    # from each other's rows and from ANT 1, GNSS 4 and CELL 9 (gen/footprints.b8666).  KiCad joins pads of one number
    # only by copper, and neither the router's 0.15 mm grid nor the F.Cu fill (its clearance to pads 1, 4, 9) can enter
    # those gaps, so six of the seven stayed islands in every campaign since c9 (agent 16's diagnosis, docs/LAYOUT.md).
    # Four 0.15 mm F.Cu tracks under the body, in the part's own frame (x right, y down, pad 1 at (-0.675, +0.3375)):
    # the middle line between the two bars, a column through each inner pair of row lands, and pad 6 down into bar 5.
    # Each keeps 0.1975 mm or more from pads 1, 4 and 9 (checked here at the rules' 0.15); every other land it touches
    # is ground.  The frame comes from pads 1, 4 and 9 themselves, so any rotation or face is handled.
    WEB = [((-0.25, 0.0), (0.35, 0.0)), ((-0.225, -0.3375), (-0.225, 0.3375)), ((0.225, -0.3375), (0.225, 0.3375)),
           ((0.675, -0.3375), (0.675, -0.06))]
    for ref in sorted(r for r, f in pads.fp.items() if f == "RF360_SMD1713-10P_1.7x1.3mm"):
        if not all((ref, n) in pads.xy for n in ("1", "2", "4", "9")):
            continue
        p1, p4, p9 = pads.xy[(ref, "1")], pads.xy[(ref, "4")], pads.xy[(ref, "9")]
        ex = ((p4[0] - p1[0]) / 1.35, (p4[1] - p1[1]) / 1.35)          # the part's +x, in board mm
        ey = ((p1[0] - p9[0]) / 0.675, (p1[1] - p9[1]) / 0.675)        # the part's +y (pad 9's row is -y)
        o = (p1[0] + 0.675 * ex[0] - 0.3375 * ey[0], p1[1] + 0.675 * ex[1] - 0.3375 * ey[1])
        gnd = pads.net[(ref, "2")]
        L = pads.layer.get(ref, 0)
        for (u0, v0), (u1, v1) in WEB:
            a = (o[0] + u0 * ex[0] + v0 * ey[0], o[1] + u0 * ex[1] + v0 * ey[1])
            b = (o[0] + u1 * ex[0] + v1 * ey[0], o[1] + u1 * ex[1] + v1 * ey[1])
            box = (min(a[0], b[0]) - 1.0, min(a[1], b[1]) - 1.0, max(a[0], b[0]) + 1.0, max(a[1], b[1]) + 1.0)
            why = []
            if _clear_of(local_copper(R, L, box), gnd, a, b, 0.075 + 0.1499, why):
                R.track(gnd, L, a, b, 0.15)
                ns += 1
            else:
                refused.append("%s ground web (%.3f, %.3f)-(%.3f, %.3f): %s" % (ref, a[0], a[1], b[0], b[1],
                                                                              ", ".join(sorted(set(why))[:4])))
    # the cans: nothing else on their top layer, no other via in them
    import outline as O
    for (x0, y0, x1, y1) in O.FRAMES.values():
        R.keepout(x0 + 0.35, y0 + 0.35, x1 - 0.35, y1 - 0.35, [0], via=True)
    # under each In2 crossing of a chain: In3's ground fill is the line's near reference (six layers, round seven: In3
    # 0.2028 mm below, In1 0.4 mm above; on four layers it was B.Cu's fill at 0.21 mm, and a 0.5 mm keep-out kept B.Cu
    # clear).  The fill must lie under the line and 3 widths beyond each edge (tools/launch_check.py --in2): no In3 track
    # within that reach plus the fill's 0.2 mm clearance and a track's half width, and no other net's via (its In3
    # antipad, 0.225 + 0.2 mm) within the reach plus that
    for c in cu:
        if c[0] == "track" and c[2] == 1 and c[1].startswith("G") and "_MQ" not in c[1]:   # (the sampler outputs'
            # In2 crossings are data lines over their partner's In3 crossing, not the chains' 50 ohm lines)
            reach = c[4] / 2 + 3 * c[4]
            for p, q in zip(c[3], c[3][1:]):
                for m, via in ((reach + 0.2 + 0.1, False), (reach + 0.2 + 0.225, True)):
                    R.keepout(min(p[0], q[0]) - m, min(p[1], q[1]) - m, max(p[0], q[0]) + m, max(p[1], q[1]) + m,
                              [3] if not via else [], via=via)
    return ns, nv, refused


# The slow signals before the heaters and rails (2026-11-24: side by side, 30 nets in pieces after the first pass against
# 38-41 with the heaters first; the heaters' wide lines round the pMCU had shut its lines in).  SIG_POP: a trial switch,
# that many times the search budget and box for them (twice: no change, the failures being walled in, not cut short).
SIG_FIRST = os.environ.get("DRONECHIRP_SIG_FIRST", "0" if __import__("rev").RC3 else "1") == "1"
COLUMN_HEAT_FIRST = os.environ.get("DRONECHIRP_COLUMN_HEAT", "1") == "1"
SIG_POP = float(os.environ.get("DRONECHIRP_SIG_POP", "1"))


# the fanout's Q0 and Q2 cross the sampler row on In2 (gen/revb_plan.clocks lays their escapes to a via each)
IN2_FIRST = ("CLK_Q0P", "Net-(U103-Q0_N)", "CLK_Q2P", "Net-(U103-Q2_N)")
INNER = {0: 4.0, 1: 1.0, 2: 4.0, 3: 4.0}           # Q0 and Q2 stay on In2, over In3's fill


# (RC3, Pod layout agent 12, 2026-12-02; audit item 9, tools/rc3/checks.py ep_vias) each exposed pad's ground vias by
# its part's pattern, before anything is routed (on campaign c1's boards the inner layers ran under the pads and no
# via could be added after): {part value prefix: [(dx, dy), ...] in the pad's own frame, long axis along x}
EP_PATTERNS = {
    "TPS7A94": [(-0.6, 0.0), (0.6, 0.0), (0.0, -0.45), (0.0, 0.45)],           # tps7a94.pdf p. 56: four in a diamond
    "HD3SS3212": [(-1.2, 0.0), (0.0, 0.0), (1.2, 0.0)],                       # hd3ss3212.pdf p. 21: three in a row (1.25)
    "LMK1D1204": [(0.0, 0.0), (-0.44, -0.44), (0.44, -0.44), (-0.44, 0.44), (0.44, 0.44)],   # four round one (p. 33)
    "INA3221": [(0.0, 0.0), (-0.65, 0.0), (0.65, 0.0), (0.0, -0.65), (0.0, 0.65)],          # a cross of five (p. 48)
    "ADCLK944": [(0.0, 0.0), (-0.44, -0.44), (0.44, -0.44), (-0.44, 0.44), (0.44, 0.44)],
    "NB7V52M": [(0.0, 0.0), (-0.44, -0.44), (0.44, -0.44), (-0.44, 0.44), (0.44, 0.44)],
    "ADL5904": [(0.0, 0.0), (-0.4, -0.4), (0.4, -0.4), (-0.4, 0.4), (0.4, 0.4)],
}
# (the coordinator's ruling, 2026-12-09, DECISIONS.md RC3 "Four finish questions"; Pod layout agent 19) the ADS112C04's
# 0.8 x 0.8 mm thermal pad ("Connect to AVSS"): one via in it (filled and capped), preferred over the pour's condition
if os.environ.get("DRONECHIRP_EP_ADS", "1") == "1":
    EP_PATTERNS["ADS112C04"] = [(0.0, 0.0)]
EP_SMALL = ("ADS112C04",)       # paddles under 0.9 mm that still get their pattern (agent 19)


def ep_more(R):
    """The vias of EP_PATTERNS that the grid of Router.ep_vias did not lay: each where no other net's copper is within a
    via's clearance on any layer (GND lifted, so the pad's own copper and its paste windows do not count), the centre
    inside the pad by a via's radius, 0.5 mm or more from every ground via already in the pad.  Returns how many."""
    import pcbnew
    vals = {fp.GetReference(): fp.GetValue() for fp in R.board.GetFootprints()}
    pads = []
    for net, shape, ref in getattr(R, "eps", []):
        pads.append((ref, shape))
    for pad, shape, ref in getattr(R, "tabs", []):
        pads.append((ref, shape))
    # (a part whose ground paddle is split in pieces, as the TPS7A94's: its largest ground pad)
    for fp in R.board.GetFootprints():
        ref = fp.GetReference()
        if any(r == ref for r, _ in pads) or not any(k in fp.GetValue() for k in EP_PATTERNS):
            continue
        big = None
        for pd in fp.Pads():
            if pd.GetNetname() == "GND" and pd.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                sh = RT.Router.pad_shape(pd, R.B)
                if sh[0] == "rect" and (big is None or sh[3] * sh[4] > big[3] * big[4]):
                    big = sh
        if big is not None and (min(big[3], big[4]) * 2 >= 0.9 or any(k in fp.GetValue() for k in EP_SMALL)):
            pads.append((ref, big))
    n = 0
    gxy = [(R.items[i].seg[1], R.items[i].seg[2]) for i in R.by_net.get("GND", []) if R.items[i].what == "via" and R.items[i].seg]
    R.lift("GND")
    lay = []
    try:
        for ref, shape in pads:
            pat = next((v for k, v in EP_PATTERNS.items() if k in vals.get(ref, "")), None)
            if pat is None or shape[0] != "rect":
                continue
            _, cx, cy, hw, hh, ang = shape
            swap = hh > hw                          # (the pattern's long axis along the pad's)
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            for dx, dy in pat:
                if swap:
                    dx, dy = dy, dx
                x, y = cx + dx * ca - dy * sa, cy + dx * sa + dy * ca
                dbg = os.environ.get("DRONECHIRP_EP_DEBUG") == "1"
                if abs(dx) > hw - RT.VIA[0] / 2 - 0.05 + 1e-6 or abs(dy) > hh - RT.VIA[0] / 2 - 0.05 + 1e-6:
                    if dbg:
                        print("   EP %s (%.2f, %.2f): past the pad (%.2f x %.2f)" % (ref, x, y, 2 * hw, 2 * hh))
                    continue
                if any(math.hypot(x - a, y - b) < 0.5 for a, b in gxy + lay):
                    if dbg:
                        print("   EP %s (%.2f, %.2f): a ground via within 0.5 mm" % (ref, x, y))
                    continue
                k = R.g.k(x, y)
                if any(R.g.g[(L, "via")][k] for L in range(RR.NL)):
                    if dbg:
                        print("   EP %s (%.2f, %.2f): copper on %s" % (ref, x, y, [RR.LAYERS[L] for L in range(RR.NL)
                                                                         if R.g.g[(L, "via")][k]]))
                    continue
                lay.append((x, y))
        # (Pod layout agent 17, 2026-12-09) then each pad up to its count (EP_NEED, tools/rc3/checks.py's EP_MIN): where a
        # pattern's spot is taken by another net's copper (a B-side capacitor under the chip, a planned escape), any free
        # spot in the pad, 0.5 mm or more from every ground via, the one farthest from the pad's vias first.  RC3 only;
        # checks.py ep_vias found 9 of 30 pads short on a16_w1 (U404 0 of 4, U406 1 of 4, U517 0 of 2 ...)
        if REV.RC3:
            # the planned early and local slow rows (gen/rc3_slow.json) are laid after this: a fill via must not take
            # their copper's place on any layer (r3: U406's took ISNS_RF's early In3 run under the chip)
            rowcu = []
            if os.path.exists(SLOW_FILE):
                import json as _json
                for name_, rec_ in _json.load(open(SLOW_FILE)).get("nets", {}).items():
                    if name_ == "GND" or (rec_.get("stage") not in ("early", "local") and name_ not in EP_PROTECT):
                        continue                    # (a plan or rails row a fill via takes is re-trialled round it)
                    for r_ in rec_["rows"]:
                        if r_[0] == "via":
                            rowcu.append(("v", tuple(r_[2]), tuple(r_[2]), 0.225))
                        else:
                            rowcu.append(("t", tuple(r_[3][0]), tuple(r_[3][1]), r_[4] / 2))

            def row_free(x, y):
                for _k, a_, b_, hw_ in rowcu:
                    if abs(x - a_[0]) > 3 and abs(x - b_[0]) > 3 and not (min(a_[0], b_[0]) <= x <= max(a_[0], b_[0])):
                        continue
                    if _pt_seg((x, y), a_, b_) < RT.VIA[0] / 2 + 0.17 + hw_:
                        return False
                return True
            for ref, shape in pads:
                if shape[0] != "rect":
                    continue
                _, cx, cy, hw, hh, ang = shape
                val = vals.get(ref, "")
                need = next((v for k, v in EP_NEED.items() if k in val), None)
                if need is None:                    # (only the parts checks.py gates; other paddles keep their grid)
                    continue
                ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                rv = RT.VIA[0] / 2

                def inside(x, y, m=0.0):
                    u, v = (x - cx) * ca + (y - cy) * sa, -(x - cx) * sa + (y - cy) * ca
                    return abs(u) <= hw + m and abs(v) <= hh + m
                have = [p for p in gxy + lay if inside(p[0], p[1], 0.05)]
                added = 0
                lu, lv = hw - rv - 0.05, hh - rv - 0.05
                if len(have) < need and lu >= 0 and lv >= 0:
                    # every free spot first (0.05 mm steps), then the set: from each spot as the first, the spot farthest
                    # from the pad's vias next, and so on; the start that seats the most (then the widest spacing) wins
                    # (r5: greedy from the centre seated three in U404's half pad, where four fit)
                    cand = []
                    nu, nv = int(lu / 0.05), int(lv / 0.05)
                    for i_ in range(-nu, nu + 1):
                        for j_ in range(-nv, nv + 1):
                            du, dv = i_ * 0.05, j_ * 0.05
                            x, y = cx + du * ca - dv * sa, cy + du * sa + dv * ca
                            if min((math.hypot(x - a, y - b) for a, b in gxy + lay), default=9.0) < 0.5:
                                continue
                            k = R.g.k(x, y)
                            if any(R.g.g[(L, "via")][k] for L in range(RR.NL)) or not row_free(x, y):
                                continue
                            cand.append((x, y))
                    best, best_score = [], (0, 0.0)
                    for st in cand:
                        pick = [st]
                        while len(have) + len(pick) < need:
                            nxt = None
                            for c in cand:
                                dm = min(math.hypot(c[0] - a, c[1] - b) for a, b in pick)
                                if dm < 0.5:
                                    continue
                                dh = min([math.hypot(c[0] - a, c[1] - b) for a, b in have] + [dm])
                                if nxt is None or dh > nxt[0]:
                                    nxt = (dh, c)
                            if nxt is None:
                                break
                            pick.append(nxt[1])
                        sp = min((math.hypot(a[0] - b[0], a[1] - b[1]) for a in pick + have for b in pick + have
                                  if a != b), default=9.0)
                        if (len(pick), sp) > best_score:
                            best, best_score = pick, (len(pick), sp)
                        if len(have) + len(best) >= need and len(cand) > 400:
                            break                   # (a big pad: the first full set will do)
                    for c in best:
                        lay.append(c)
                        have.append(c)
                        added += 1
                if len(have) < need:
                    print("   EP %s: %d of %d ground vias (no free spot for more)" % (ref, len(have), need), flush=True)
                elif added:
                    print("   EP %s: %d more ground vias at free spots, %d of %d" % (ref, added, len(have), need), flush=True)
    finally:
        R.drop("GND")
    for x, y in lay:
        R.via("GND", x, y)
        n += 1
    print("copper: %d more ground vias in exposed pads (EP_PATTERNS)" % n, flush=True)
    return n


# (agent 17) plan rows the exposed-pad fill keeps clear of too: the zone four's hardest nets, whose rows took a dozen
# trials (agent 16's G1_VT: one exact via spot); trial r8 re-routing G1_VT round U107's fill via walled DET_CLK_DECL in
EP_PROTECT = ("G1_VT", "G0_VT")
# (agent 17) each exposed pad's ground-via count, as tools/rc3/checks.py EP_MIN asks it (by the part's value); other
# parts' paddles are left to their grid.  The TPS22975s (U516, U517) are EP_POUR's (the coordinator's ruling): no fill,
# since U516's two fill vias closed RX0's planned In2 corridor under it (x 38.15-39.7; trial r6: lane RX0 refused)
# (agent 18) ADL5904 2: the coordinator's ruling, 2026-12-09 (DECISIONS.md RC3; tools/rc3/checks.py EP_MIN)
EP_NEED = {"TPS7A94": 4, "HD3SS3212": 3, "LMK1D1204": 5, "INA3221": 5, "ADCLK944": 4, "NB7V52M": 4, "ADL5904": 2,
           "LMX2572": 9, "STM32G071": 9, "PE42540": 9}
if os.environ.get("DRONECHIRP_EP_ADS", "1") == "1":
    EP_NEED["ADS112C04"] = 1    # (agent 19, the ruling above)


def plan_and_route(R, pads, planned_only=False, rework=None):
    """Everything from the pours to the last widened rail; returns a dict of counts.  rework=(SRC, [nets]): the
    plan, then SRC's router copper put back but for those nets (gen/rework.py), then the router for what is left."""
    out = {}
    _why_snap(R, "pads and drills")
    RR._selftest()                                # a line's last cell clear of the other nets (gen/router.py)
    write_classes(pads)
    for x, y in PL.FIDUCIALS:                     # a fiducial: bare laminate round its dot (RC3, review B12: on both faces)
        R.keepout(x - 1.5, y - 1.5, x + 1.5, y + 1.5, [0, 2] if REV.RC3 else [0], via=True)
    import outline as O
    if REV.RC3 and hasattr(O, "LADDER_BOX"):      # (RC3, review B12) the layer numbers' strip: nothing on any copper layer
        x0, y0, x1, y1 = O.LADDER_BOX
        R.keepout(x0 - 0.3, y0 - 0.3, x1 + 0.3, y1 + 0.3, list(range(RR.NL)), via=True)
    for (x0, y0, x1, y1) in O.CUTAWAY:           # the T's cut-away corners: not board
        R.keepout(x0 - 0.5, y0 - 0.5, x1 + 0.5, y1 + 0.5, list(range(RR.NL)), via=True)
    for (x0, y0, x1, y1) in O.SLOTS:             # the milled slots: nothing crosses them but the bridges.  0.5 mm: the
        # grid tests centres, and a via's 0.225 mm ring or a track's half width must still keep the rules' 0.3 mm
        R.keepout(x0 - 0.5, y0 - 0.5, x1 + 0.5, y1 + 0.5, list(range(RR.NL)), via=True)
    for (x0, y0, x1, y1) in list(O.SLOTS) + list(O.CUTAWAY):
        # and as an obstacle of each width class (2026-11-26: a 0.8 mm rail on the cold slot's edge bridge came 0.2 mm
        # from the slot; the keep-out's 0.5 mm holds a line up to 0.4 mm wide)
        R._item("<edge>", ("rect", (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2, 0.0), list(range(RR.NL)),
                clear=0.3, what="edge")
    _why_snap(R, "fiducials, slots, cut-aways")
    supply_pours(R, r10=REV.RC3 and ("J703", "1") in pads.xy)      # (revision 10: +2V5_CML's lobe, cml_lobe)
    ns, nv, refused = revb_copper(R, pads)
    print("copper: rev B's GNSS chains, D feeds and clock legs: %d segments, %d vias; %d refused" % (ns, nv, len(refused)),
          flush=True)
    for r in refused:
        print("   PLANNED COPPER REFUSED: " + r)
    if os.environ.get("DRONECHIRP_STOP_AFTER_PLAN"):      # (RC3, Pod layout agent 10: a quick look at revb_copper's
        R.board.Save(os.environ["DRONECHIRP_STOP_AFTER_PLAN"])   # rows, gen/rc3_supply.py's among them, and what each refused)
        print("router: stopped after the planned rows -> " + os.environ["DRONECHIRP_STOP_AFTER_PLAN"], flush=True)
        sys.exit(0)
    _why_snap(R, "revb_copper (planned rows, cans, In2 crossings)")
    print("copper: %d heater transistors' collector pins tied to their tabs" % tab_ties(R), flush=True)
    print("copper: %d pins given a via of their own (PIN_VIAS)" % pin_vias(R, pads), flush=True)
    laid, segs = rf_lines_by_plan(R, pads)
    out["rf_nets"] = len(laid)
    nt, nv, left = row_ties(R, pads)
    out["row_ties"], out["arm_vias"] = nt, nv
    print("copper: the filter rows: %d ties, %d arm ground vias" % (nt, nv), flush=True)
    for l in left:
        print("   row tie left: " + l)
    nt, left = leg_ties(R, pads)
    out["leg_ties"] = nt
    print("copper: the flip-flops' legs: %d ties" % nt, flush=True)
    for l in left:
        print("   leg tie left: " + l)
    # no fence via within 1.1 mm of an attenuator's LE, CLK or DATA pin (2026-11-24): channel B's RF2 line runs straight
    # down beside them, and its fence via 1.0 mm below LE walled ATTB_LE in at the pin in nearly every rev B route
    busy = via_free(R)
    keep_pins = [pads.xy[(u % h, n)] for h in (2, 3) for u in ("U%d04",) for n in ("16", "17", "18") if (u % h, n) in pads.xy]
    out["fence_vias"] = fence(R, segs, lambda x, y: busy(x, y) or any(math.hypot(x - px, y - py) < 1.1
                                                                         for px, py in keep_pins))
    out["rf_stubs"] = rf_stubs(R, pads)
    out["finger_vias"] = stub_finger_vias(R, pads)
    out["stub_fence"] = stub_section_fence(R, pads)
    npair, left = pair_lines_by_plan(R, pads)
    out["pair_segments"] = npair
    for l in left:
        print("   pair line left to the router: " + l)
    out["ep_vias"] = R.ep_vias()
    if REV.RC3:
        out["ep_vias"] += ep_more(R)
    nt, left = ep_ties(R, pads)
    out["ep_ties"] = nt
    if left:
        print("   paddle ties left to the router: " + " ".join(left))
    # (gen/rework.py: the items laid so far are the plan's own; an item of the plan's that SRC lacks is new copper, kept;
    # the fan-outs and local nets from here on are the old flow's, whose unused pieces SRC's prune had taken out)
    _why_snap(R, "tab ties, pin vias, rf lines, row and leg ties, fences, stubs, pair lines, ep vias")
    power_trunks(R, pads)                        # (pod power helper) planned, so what they meet is routed round them
    R.plan_end = len(R.items)
    nz = gnss_keepouts(R, pads)
    if P30_FENCE:
        print("copper: P30 fence: %s" % p30_fence_vias(R), flush=True)
        if os.environ.get("DRONECHIRP_P30_STOP"):
            R.board.Save(os.environ["DRONECHIRP_P30_STOP"])
            sys.exit(0)
    print("copper: P30 (provisional) fence room: %s" % p30_reserve(R), flush=True)
    print("copper: P29 keep-outs for %d fast nets: %s" % (len(R.zone_keep), nz), flush=True)
    _why_snap(R, "power trunks, gnss_keepouts, P30 reserve")
    fine = fine_chips(pads)
    nf = nl = 0
    t0 = time.time()
    # every chip's fan-out before any chip's local nets: a local net routed first ran along the
    # next chip's pin row and walled its pins in (Response 9); from its via a local net has every
    # layer to choose from and goes round
    launch_keepout(R, pads)                      # after the fence vias (planned), before any routed net
    # (pod agent 24, 2026-12-12; the coordinator's f9 / e9 swap) DRONECHIRP_ROUTER_KEEPOUT="x0,y0,x1,y1[;...]" (board mm):
    # no routed track or via of any net inside, on every layer: the grid's keep (as launch_keepout), the box grown by a
    # track's half width for tracks and by a via's radius for vias.  What the plan or the rework's import already laid there
    # (GND's fence and stitch vias, J801's posts) stays, and gen/stitch.py's later ground vias read only the board's rule
    # areas, so GND's stitching is not touched.  (A KiCad board rule area would be every net's, GND's stitch vias
    # included, and the router reads rule areas only inside footprints.)  Off unless set.
    for _b in [b for b in os.environ.get("DRONECHIRP_ROUTER_KEEPOUT", "").split(";") if b.strip()]:
        _x0, _y0, _x1, _y1 = (float(v) for v in _b.split(","))
        _mt, _mv = 0.15, RT.VIA[0] / 2 + 0.05
        R.keepout(_x0 - _mt, _y0 - _mt, _x1 + _mt, _y1 + _mt, list(range(RR.NL)), via=False)
        R.keepout(_x0 - _mv, _y0 - _mv, _x1 + _mv, _y1 + _mv, [], via=True)
        print("copper: DRONECHIRP_ROUTER_KEEPOUT (%.2f, %.2f)-(%.2f, %.2f): no routed track or via, every layer"
              % (_x0, _y0, _x1, _y1), flush=True)
    lay_slow(R, pads, stage="early")             # (agent 13: rails copper a good build routed, before the lanes go round it)
    if os.environ.get("DRONECHIRP_TRIAL_EARLY"):  # (agent 13: a trial at this point, before the lanes; then the run goes on)
        _t = os.environ.get("DRONECHIRP_TRIAL")
        os.environ["DRONECHIRP_TRIAL"] = os.environ["DRONECHIRP_TRIAL_EARLY"]
        print("router: trial before the lanes (DRONECHIRP_TRIAL_EARLY)", flush=True)
        trial(R, pads)
        if _t is None:
            os.environ.pop("DRONECHIRP_TRIAL")
        else:
            os.environ["DRONECHIRP_TRIAL"] = _t
    import lanes                                 # (RC3_PLAN D5) the planned lanes of gen/rc3_lanes.json, before every
    out["lanes"] = lanes.planned_lanes(R, pads)  # fan-out; RC3 only (gen/rev.py), nothing without a table
    if REV.RC3 and ZONE_VIAS:                    # (agent 16) the zone pads' vias, round the lanes
        print("copper: %d zone pads given a via after the lanes (DRONECHIRP_ZONE_VIAS)" % pin_vias(R, pads, ZONE_VIAS),
              flush=True)
        g1 = pads.xy.get(("U810", "4"))
        if g1 and R.unrouted(pads.net.get(("U810", "4"), "")) and math.hypot(g1[0] - 45.54, g1[1] - 65.35) < 0.3:
            # (agent 16) G1_VT's via at U810.4 laid by the exact test (_lay_cu), not the grid's via bans: half on the
            # pad's outer end, 0.2 mm or more from G1_DB's leg, CLK_Q2's In2 corner, G1_D's In2 run and C146 on B
            net = pads.net[("U810", "4")]
            v_ = (round(g1[0] - 0.51, 3), round(g1[1] + 0.05, 3))
            ns_, nv_, ref_ = _lay_cu(R, [("via", net, v_)])
            if nv_:
                _lay_cu(R, [("track", net, 0, [g1, v_], 0.2)])
            print("copper: G1_VT's via at U810.4 (%.2f, %.2f): %s" % (v_[0], v_[1], "laid" if nv_ else
                  "refused: " + "; ".join(ref_)), flush=True)
    if REV.RC3:                                  # (plan g7 helper, 2026-12-09: DECISIONS.md RC3, the finish's bar, item 3)
        import edge_plan                         # the edge stitching's GND vias, the SMA legs' circles and TX1's return
        edge_plan.run(R, pads)                   # vias, planned here: what is laid after them goes round (gen/edge_plan.py)
    _why_snap(R, "launch keep-outs and the planned lanes (in3_clear, reserve)")
    for ref in fine:
        if ref in NO_FAN:
            continue
        t = time.time()
        b = fan(R, ref, no_fan=RF_PINS | NO_FAN_PINS)
        nf += b
        print("   %-5s %2d pins fanned %.0f s" % (ref, b, time.time() - t), flush=True)
        if ref in ESCAPE_CHIPS and (not planned_only or os.environ.get("DRONECHIRP_TRIAL")):
            escapes(R, pads, ref)                 # at once: the next chips' fan-outs and the ground vias took the
            #                                       pMCU's way out north (the op-amp's +3V3 via, the passives' ground vias)
    # the filter banks' rows, top layer: nothing routed through them after their own copper and the switches' fan-outs
    # (the first planned build ran SNS_SCL, THERM_N and a heater gate's line between the rows)
    _why_snap(R, "fan-outs and escapes")
    keep0, novia0 = bytearray(R.g.keep[0]), bytearray(R.g.novia)
    for (x0, y0, x1, y1) in PL.BANK_KEEP:
        R.keepout(x0, y0, x1, y1, [0], via=True)
    bank_windows(R, pads, keep0, novia0)
    plus_vias(R, pads)
    row_pad_vias(R, pads)
    # (agent 14) slow rows with "stage": "local", laid before the chips' local nets (F9PA_SCL_C: walled at U903 by
    # F9PA_EN's local route when trialled after it), and a trial point there (DRONECHIRP_TRIAL_LOCAL); both inert
    # without such rows or the switch
    lay_slow(R, pads, stage="local")
    if os.environ.get("DRONECHIRP_TRIAL_LOCAL"):
        _t = os.environ.get("DRONECHIRP_TRIAL")
        os.environ["DRONECHIRP_TRIAL"] = os.environ["DRONECHIRP_TRIAL_LOCAL"]
        print("router: trial before the local nets (DRONECHIRP_TRIAL_LOCAL)", flush=True)
        trial(R, pads)
        if _t is None:
            os.environ.pop("DRONECHIRP_TRIAL")
        else:
            os.environ["DRONECHIRP_TRIAL"] = _t
    for ref in fine:
        nl += local_first(R, ref)
    _why_snap(R, "BANK_KEEP, bank windows, plus/row vias, local nets")
    route_unfanned(R)
    for ref in fine:
        chip_keepout(R, pads, ref)
    _why_snap(R, "route_unfanned, chip keep-outs")
    out["local_nets"], out["fanned_pins"] = nl, nf
    print("copper: %d RF nets by plan, %d fence vias, %d pair segments, %d paddle vias, %d paddle ties, %d local nets, %d pins fanned out (%.0f s)"
          % (out["rf_nets"], out["fence_vias"], npair, out["ep_vias"], nt, nl, nf, time.time() - t0), flush=True)
    out["gnd_vias"] = R.fanout("GND", reach=2.0, skip_refs=R.ep_refs)
    nr = 0
    for net in IN2_POURS:
        if rework and POWER_STAGE and net in POWER_AUGMENT:
            continue                              # (pod power helper) SRC's own rail vias come in with its copper
        # (RC3, agent 11) the Kelvin taps' resistors join +2V5_CML only by their via in pin 12's pad (gen/rc3_supply)
        nr += R.fanout(net, reach=2.5, skip=("TP",) + FANOUT_SKIP, skip_refs=("R295", "R395") if REV.RC3 and net == "+2V5_CML" else ())
    out["rail_vias"] = nr
    print("copper: %d ground vias and %d rail vias beside the passives" % (out["gnd_vias"], nr), flush=True)
    plane_copper_check(R, out["gnd_vias"])
    _why_snap(R, "ground and rail vias beside the passives")
    if planned_only:
        if os.environ.get("DRONECHIRP_TRIAL"):
            lay_slow(R, pads)                     # (agent 12: a trial runs on the whole plan, the frozen slow nets in)
        trial(R, pads)
        return out
    if rework:
        import rework as RW
        if os.environ.get("DRONECHIRP_REWORK_ROWS"):   # (agent 13) some slow nets' planned rows laid before SRC's copper
            n0_ = len(R.items)                            # comes back: what meets them goes (gen/rework.py keeps them
            lay_slow(R, pads, only=os.environ["DRONECHIRP_REWORK_ROWS"].split(","))   # as new copper)
            R.rework_keep = set(range(n0_, len(R.items)))
        if POWER_STAGE:
            RW.AUGMENT |= set(POWER_AUGMENT)      # (pod power helper) new parts on these rails: SRC's copper kept, added to
        RW.run(R, pads, rework[0], rework[1])
        # (pod agent 24, 2026-12-12; revision 10's closure rows) DRONECHIRP_R10_CLOSE_AT=import: rc3_split.close_rows()
        # laid here, just after SRC's copper came back (RW.run; its snapshot DRONECHIRP_REWORK_SNAPSHOT is this board,
        # the board the recipe planned the table on), by the exact test (_lay_cu); gen/rc3_split.copper then skips them in
        # revb_copper, before the lanes, where a table 2 mm off a lane still moved the lane's search (f9's first gates:
        # LOOP0's via pair) and KEEP_RAILS took a kept rail's rows out at the import (274 of f8's table items).  Laid after
        # the import, nothing planned or imported moves for them and the import does not judge them.  Off unless set.
        if os.environ.get("DRONECHIRP_R10_CLOSE_AT") == "import":
            import rc3_split
            full_ = {}
            for name in R.nets:
                full_.setdefault(name.split("/")[-1], name)
            cu_ = [(c[0], full_.get(c[1], c[1])) + tuple(c[2:]) for c in rc3_split.close_rows()]
            ns_, nv_, ref_ = _lay_cu(R, cu_)
            print("copper: revision 10's closure rows at the import (DRONECHIRP_R10_CLOSE_AT=import): %d segments, %d vias "
                  "laid, %d refused" % (ns_, nv_, len(ref_)), flush=True)
            for r_ in ref_:
                print("   CLOSURE ROW REFUSED: " + r_, flush=True)
        if POWER_STAGE:
            power_dedupe_vias(R)                  # (pod power helper) AUGMENT's planned via beside SRC's own
        sense_lines(R, pads)                      # (pod power helper) the remote-sense lines first, kept out of the EM regions
        if os.environ.get("DRONECHIRP_TRIAL") and os.environ.get("DRONECHIRP_TRIAL_REWORK") == "1":
            # (agent 14) a trial on the imported board (SRC's copper less the ripped and boxed nets'): each named net as
            # the router would route it, and with DRONECHIRP_TRIAL_WHY whose copper walls it in; then stop
            trial(R, pads)
            R.board.Save(os.path.join(os.getcwd(), "trial_rework.kicad_pcb"))
            sys.exit(0)
        if os.environ.get("DRONECHIRP_POWER_TEST"):
            # (pod power helper) a quick check of the power stage on the imported board: the second feeds at once, the
            # board saved to that path, no routing
            _keep_corridors(R)
            second_feeds(R, pads)
            full_ = {n.split("/")[-1]: n for n in R.by_net}
            for name_ in [x for x in os.environ.get("DRONECHIRP_POWER_TEST_ROUTE", "").split(",") if x]:
                net_ = full_.get(name_)              # (pw5: whether the ripped local nets join again, before a full run)
                if net_ and R.unrouted(net_):
                    ok_ = route_power(R, net_, (0.3, 0.2, 0.15), layer_cost=OUTER_PWR, max_pop=1200000)
                    print("router: power test route %s: %s" % (name_, "whole" if ok_ else "IN PIECES"), flush=True)
            R.board.Save(os.environ["DRONECHIRP_POWER_TEST"])
            print("router: power test board -> %s" % os.environ["DRONECHIRP_POWER_TEST"], flush=True)
            sys.exit(0)
        autoroute(R, pads, rework=True)
        return out
    if os.environ.get("DRONECHIRP_BANDUMP"):      # (agent 23: the bans as they stand before the plan's main stage)
        R._ban_pre = (bytes(R.g.novia), _via_novia(R))
    lay_slow(R, pads)                             # (RC3: the stubborn nets' planned routes, gen/rc3_slow.json)
    if os.environ.get("DRONECHIRP_TRIAL_PLAN"):  # (agent 13: a trial at this point of the full flow, before the sense lines
        _t = os.environ.get("DRONECHIRP_TRIAL")   # and the router, then the after-the-rails trial in the same run)
        os.environ["DRONECHIRP_TRIAL"] = os.environ["DRONECHIRP_TRIAL_PLAN"]
        print("router: trial on the plan (DRONECHIRP_TRIAL_PLAN)", flush=True)
        trial(R, pads)
        if _t is None:
            os.environ.pop("DRONECHIRP_TRIAL")
        else:
            os.environ["DRONECHIRP_TRIAL"] = _t
    if REV.RC3:                                  # (plan g7 helper: agent 18's GND islands, laid on the whole plan, so
        import edge_plan                         # no fan-out or planned row moves for them; e18_t6, with them laid
        edge_plan.late(R, pads)                  # with the edge vias: DET_CLK_DECL's and U104-OUT1_N's rows refused)
    sense_lines(R, pads)
    autoroute(R, pads)
    return out


# (Pod layout agent 12, 2026-12-02) DRONECHIRP_TRIAL_WHY=1: why a trial net is walled in.  plan_and_route keeps the via
# ban (novia) and the track bans (keep) after each stage, and trial() names, for each pocket, the stage that banned its
# cells' vias and the items whose via-class copper covers them (a pocket escapes only through a via spot free on every
# layer); DRONECHIRP_TRIAL_RIP=1 takes each trial net out again, so each one meets the plan alone.  Inert otherwise.
TRIAL_WHY = os.environ.get("DRONECHIRP_TRIAL_WHY") == "1"


def _why_snap(R, tag):
    if TRIAL_WHY:
        if not hasattr(R, "_why_snaps"):
            R._why_snaps = []
        R._why_snaps.append((tag, bytearray(R.g.novia), [bytearray(R.g.keep[L]) for L in range(RR.NL)]))


def _why(R, net, cls, cells):
    from collections import Counter
    g = R.g
    n = g.n
    ks = {st % n for st in cells}
    snaps = getattr(R, "_why_snaps", [])
    novia_by = Counter()
    sole = Counter()
    item_by = Counter()
    per = {k: set() for k in ks}
    for k in ks:
        if g.novia[k]:
            tag = "after the last snapshot"
            for t, nv, _ in snaps:
                if nv[k]:
                    tag = t
                    break
            novia_by[tag] += 1
            per[k].add("novia: " + tag)
    xs = [g.pos(k) for k in ks]
    bx = (min(x for x, _ in xs) - 1.0, min(y for _, y in xs) - 1.0, max(x for x, _ in xs) + 1.0, max(y for _, y in xs) + 1.0)
    for other, ids in R.by_net.items():
        if other == net:
            continue
        for i in ids:
            it = R.items[i]
            if it.what == "dead" or not it.stamp:
                continue
            sh = it.shape
            if sh is not None and sh[0] in ("disc", "rect") and not (bx[0] - 2 < sh[1] < bx[2] + 2 and bx[1] - 2 < sh[2] < bx[3] + 2):
                continue
            for (L, c), cs in it.stamp.items():
                if c != "via":
                    continue
                hit = ks.intersection(cs)
                if not hit:
                    continue
                w = it.what if "." not in it.what or it.what in ("track", "via") else "pad " + it.what
                key = "%s %s on %s%s" % (other.split("/")[-1], w, RR.LAYERS[L], "" if it.routed else " (planned)")
                item_by[key] += len(hit)
                for k in hit:
                    per[k].add(key)
    free = sum(1 for k in ks if not per[k])
    for k, why in per.items():
        if len(why) == 1:
            sole[next(iter(why))] += 1
    print("      via spots in the pocket: %d cells, %d free on every layer; via bans by stage: %s" % (
        len(ks), free, "; ".join("%s %d" % (t, c) for t, c in novia_by.most_common(6)) or "none"), flush=True)
    print("      via-class copper over the pocket: %s" % ("; ".join("%s %d" % kc for kc in item_by.most_common(10)) or "none"))
    print("      the only ban on a cell: %s" % ("; ".join("%s %d" % kc for kc in sole.most_common(8)) or "none"))
    ws = R.walls(net, cls, cells, planned=True)
    wc = Counter(w.split(":")[0].split("/")[-1] + ":" + w.split(":", 1)[1] if ":" in w and not w.startswith("keep") else w
                 for w in ws)
    print("      walls: %s" % "; ".join("%s x%d" % kc for kc in wc.most_common(14)), flush=True)



SLOW_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rc3_slow.json")


def _via_novia(R):
    """the no-via cells the vias themselves mark (routing.via: drill/2 + 0.125 + 0.25, the hole-to-hole rule)"""
    g = R.g
    out = bytearray(g.n)
    for it in R.items:
        if it.what == "via" and it.seg:
            dr = it.seg[3] if len(it.seg) > 3 and it.seg[3] else RT.VIA[1]
            for k in g._disc(it.seg[1], it.seg[2], dr / 2 + RT.VIA[1] / 2 + 0.25):
                out[k] = 1
    return bytes(out)


def _npz_write(path, arrays):
    """a .npz that numpy.load reads, written without numpy (the router's Python runs without it: a23f_bchk2 stopped on
    'No module named numpy').  arrays: name -> (descr, shape, bytes), little-endian descr ('|u1', '<i2', '<i8', '<f8', '<Un')."""
    import struct, zipfile
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, (descr, shape, data) in arrays.items():
            hdr = "{'descr': '%s', 'fortran_order': False, 'shape': %r, }" % (descr, tuple(shape))
            hdr += " " * ((-(10 + len(hdr) + 1)) % 64) + "\n"
            z.writestr(name + ".npy", b"\x93NUMPY\x01\x00" + struct.pack("<H", len(hdr)) + hdr.encode("latin1") + bytes(data))


def _npz_strs(xs):
    m = max([1] + [len(x) for x in xs])
    return ("<U%d" % m, (len(xs),), b"".join(x.encode("utf-32-le").ljust(4 * m, b"\0") for x in xs))


def _npz_i2(rows):
    out = bytearray()
    for r in rows:
        if sys.byteorder != "little":
            r = type(r)("h", r)
            r.byteswap()
        out += r.tobytes()
    return out


def ban_dump(R, path):
    """(Pod layout agent 23, 2026-12-12; the coordinator, 23:3x: the sealed gate, laycheck and replan were blind to the
    router's keep-outs and zones) DRONECHIRP_BANDUMP=PATH (a plan test, after its board is saved): the router's own bans
    and pours, for tools/rc3/sealed_pads.py --bans and build/rc3/a23/replan.py --bans: keep[L] (no track of any net),
    novia (no via), the cells the vias themselves mark (vianovia; the hole-to-hole rule, which the strict model covers
    exactly), the same two before the plan's main stage (novia_pre, vianovia_pre: to test the plan's own vias against
    the bans they met), and the zone items' cells per layer (zone_net: index into zone_nets, 0 none: the In2 pours the
    router stamps, which a board extract without zones does not show).  Grid: pitch, nx, ny, board mm."""
    import struct
    from array import array
    g = R.g
    zn = [""]
    zone = [array("h", bytes(2 * g.n)) for L in range(RR.NL)]
    for it in R.items:
        if it.what == "zone":
            if it.net not in zn:
                zn.append(it.net)
            for L, cells in it.cells.items():
                for k in cells:
                    zone[L][k] = zn.index(it.net)
    pre = getattr(R, "_ban_pre", None) or (bytes(g.novia), _via_novia(R))
    u1 = lambda b: ("|u1", (g.n,), b)
    # (2026-12-13) the pours that ban other nets' vias (routing._poly_item stamps the via class only with block_vias:
    # the supply pours let vias through, the small entry pours do not), and the keep-out cells open to one net
    # (Router.keep_except: an SMA's circle on F.Cu, open to the jack's own net and GND; J402.1 read as sealed without it)
    bv = [bytearray(g.n) for L in range(RR.NL)]
    for it in R.items:
        if it.what == "zone" and any(c_ == "via" for (L_, c_) in (it.stamp or {})):
            for L, cells in it.cells.items():
                for k in cells:
                    bv[L][k] = 1
    kxn, kx_net, kx_l, kx_c = [], array("h"), array("h"), array("i")
    for n_, per in sorted(getattr(R, "keep_except", {}).items()):
        kxn.append(n_)
        for L, cells in sorted(per.items()):
            for k in cells:
                kx_net.append(len(kxn) - 1); kx_l.append(L); kx_c.append(k)
    if sys.byteorder != "little":
        for a_ in (kx_net, kx_l, kx_c):
            a_.byteswap()
    _npz_write(path, dict(pitch=("<f8", (), struct.pack("<d", RR.PITCH)), nx=("<i8", (), struct.pack("<q", g.nx)),
                          ny=("<i8", (), struct.pack("<q", g.ny)), layers=_npz_strs(RR.LAYERS),
                          keep=("|u1", (RR.NL, g.n), b"".join(bytes(g.keep[L]) for L in range(RR.NL))),
                          novia=u1(bytes(g.novia)), vianovia=u1(_via_novia(R)), novia_pre=u1(pre[0]), vianovia_pre=u1(pre[1]),
                          zone_net=("<i2", (RR.NL, g.n), _npz_i2(zone)), zone_nets=_npz_strs(zn),
                          zone_bv=("|u1", (RR.NL, g.n), b"".join(bytes(b_) for b_ in bv)),
                          kx_nets=_npz_strs(kxn), kx_net=("<i2", (len(kx_net),), kx_net.tobytes()),
                          kx_layer=("<i2", (len(kx_l),), kx_l.tobytes()), kx_cell=("<i%d" % kx_c.itemsize, (len(kx_c),), kx_c.tobytes())))
    print("router: DRONECHIRP_BANDUMP -> %s (%d zone nets: %s)" % (path, len(zn) - 1, ", ".join(n.split("/")[-1] for n in zn[1:])),
          flush=True)




def lay_slow(R, pads, stage=None, only=None):
    """(RC3, Pod layout agent 12, 2026-12-02; RC3_PLAN section 5 step 5, the coordinator's "plan the stubborn nets")
    gen/rc3_slow.json: each net's route as the router laid it alone on the plan (a trial, gen/routes.trial with
    DRONECHIRP_TRIAL_KEEP and _DUMP), laid here as planned copper, in the same state the trial had (after the plan's
    fan-outs, local nets and ground vias, before the sense lines and the router).  Each segment and via is checked
    against the copper already there and refused (and named) if anything is too near.  Returns (laid, refused).
    stage="rails" (Pod layout agent 13): the nets whose "stage" is "rails", from a trial run after the rails
    (DRONECHIRP_TRIAL_AFTER_RAILS=1), laid at that point of autoroute; stage="early": rails copper from a build whose
    rails were whole (c5_s2), laid before the planned lanes so they and the slow nets go round it (rt1: the lanes and slow
    rows planned without the rails had walled ISNS_PLL, ISNS_RF, +3V3 and R521's link in).  DRONECHIRP_SLOW_SKIP=NET,...:
    those left out.  only=[NET,...] (agent 13, a rework's DRONECHIRP_REWORK_ROWS): just those nets' rows, any stage."""
    import json as _json
    if not (REV.RC3 and os.path.exists(SLOW_FILE)):
        return 0, []
    rows = _json.load(open(SLOW_FILE))
    full = {n.split("/")[-1]: n for n in R.by_net}
    laid, refused = 0, []
    skip = [n for n in os.environ.get("DRONECHIRP_SLOW_SKIP", "").split(",") if n]   # (agent 13: a re-trial's nets left out)
    for name, rec in rows.get("nets", {}).items():
        nm = rec.get("net", name)                 # (agent 23: an entry may name its net, a rail's rows at two stages)
        if nm in skip or (only is None and rec.get("stage") != stage) or (only is not None and nm not in only):
            continue
        net = full.get(nm)
        if net is None:
            refused.append("no net " + name)
            continue
        for r in rec["rows"]:
            if r[0] == "via":
                x, y = r[2]
                box = (x - 1.0, y - 1.0, x + 1.0, y + 1.0)
                why = []
                for L in range(RR.NL):
                    _clear_of(local_copper(R, L, box, round_pads=True), net, (x, y), (x, y), RT.VIA[0] / 2 + RR.CLEAR, why)
                if why:
                    refused.append("via %s at (%.2f, %.2f): %s" % (name, x, y, ", ".join(sorted(set(why))[:3])))
                    continue
                R.via(net, x, y)
                laid += 1
            else:
                _, _, L, (p, q), w = r
                box = (min(p[0], q[0]) - 1.5, min(p[1], q[1]) - 1.5, max(p[0], q[0]) + 1.5, max(p[1], q[1]) + 1.5)
                why = []
                if not _clear_of(local_copper(R, L, box, round_pads=True), net, tuple(p), tuple(q), w / 2 + 0.1499, why):
                    refused.append("%s on %s (%.2f, %.2f)-(%.2f, %.2f): %s" % (name, RR.LAYERS[L], p[0], p[1], q[0], q[1],
                                                                              ", ".join(sorted(set(why))[:3])))
                    continue
                R.track(net, L, tuple(p), tuple(q), w)
                laid += 1
    if stage and not laid and not refused:
        return 0, []
    print("copper: %d planned slow-net items laid (gen/rc3_slow.json%s), %d refused" % (
        laid, ", stage %s" % stage if stage else "", len(refused)), flush=True)
    for r_ in refused:
        print("   SLOW ROW REFUSED: " + r_, flush=True)
    return laid, refused


def _trial_dump(R, name, net, ok):
    """(agent 12) a kept net's router copper as planned-row tuples (gen/rc3_supply's form), for freezing a route"""
    import json as _json
    rows = []
    for i in R.by_net[net]:
        it = R.items[i]
        if not it.routed or not it.seg or it.what == "dead":
            continue
        if it.seg[0] == "via":
            rows.append(["via", name, [round(it.seg[1], 3), round(it.seg[2], 3)], [0.45, 0.25]])
        else:
            L, a_, b_, w_ = it.seg
            rows.append(["line", name, L, [[round(a_[0], 3), round(a_[1], 3)], [round(b_[0], 3), round(b_[1], 3)]], w_])
    dump = os.environ["DRONECHIRP_TRIAL_DUMP"]
    have = _json.load(open(dump)) if os.path.exists(dump) else {}
    have[name] = dict(whole=bool(ok), rows=rows)
    _json.dump(have, open(dump, "w"), indent=0)


def trial(R, pads):
    """(Pod layout agent 23, 2026-12-13; the coordinator 00:1x: every 9f trial keeps out of revision 10's two block boxes,
    so that 9f's plan rows stay valid on the revision-10 build) DRONECHIRP_TRIAL_KEEPOUT="x0,y0,x1,y1[;...]" (board mm):
    no track or via of the trial's nets inside the boxes grown by DRONECHIRP_TRIAL_KEEPOUT_GROW (0.3 mm: a 0.15 mm line's
    half width and more, a via's radius and more; a 0.8 mm rail's edge may come 0.1 mm inside), every layer, while the
    trial and its negotiation run (the grid's keep: no via either, the via's cell must be free on its layers); the keep
    restored after, so the rest of the build (sense lines, rails) is the plan's own.  (DRONECHIRP_ROUTER_KEEPOUT marks its
    boxes before the fan-outs: on 9f that would shut the fan-outs of the 39 parts inside them and 10 rail pads (+3V3,
    +2V5_CML), leaving rails in pieces whatever the trial does.)  Off unless set."""
    boxes = [b for b in os.environ.get("DRONECHIRP_TRIAL_KEEPOUT", "").split(";") if b.strip()]
    if not boxes:
        return _trial(R, pads)
    gr = float(os.environ.get("DRONECHIRP_TRIAL_KEEPOUT_GROW", "0.3"))
    saved = [bytearray(R.g.keep[L]) for L in range(RR.NL)]
    for b in boxes:
        x0, y0, x1, y1 = (float(v) for v in b.split(","))
        R.keepout(x0 - gr, y0 - gr, x1 + gr, y1 + gr, list(range(RR.NL)), via=False)
        print("router: trial keep-out (%.2f, %.2f)-(%.2f, %.2f) + %.2f mm, every layer" % (x0, y0, x1, y1, gr), flush=True)
    try:
        return _trial(R, pads)
    finally:
        for L in range(RR.NL):
            R.g.keep[L][:] = saved[L]
        print("router: trial keep-out lifted", flush=True)


def _trial(R, pads):
    """DRONECHIRP_TRIAL=NET,NET...: in a planned build, route just these nets on the planned copper, as the router
    would (their kind's widths and layer costs), and say whether each ends whole and, if not, where it was walled in."""
    names = [n for n in os.environ.get("DRONECHIRP_TRIAL", "").split(",") if n]
    full = {n.split("/")[-1]: n for n in R.by_net}
    neg = {}                                      # (agent 18) net -> how it was routed, for DRONECHIRP_TRIAL_NEGOTIATE
    if os.environ.get("DRONECHIRP_TRIAL_NEGOTIATE") == "1" and getattr(R, "_vcount", None) is None:
        R.freeze_vias()                           # so the vias laid here, before the negotiation rips them, leave no ban
    for name in names:
        net = full.get(name)
        if net is None:
            print("   TRIAL %s: no such net" % name)
            continue
        kind = net_kind(pads, net)
        widths, cost = {"pwr": ((PWR_W, SIG_W), ANY), "pwr5": ((PWR5_W, PWR_W), ANY), "heat": (HEAT_W_STRING, BOT),
                        "bb": ((BB_W, SIG_W), TOP), "rf": ((BB_W, SIG_W), TOP),
                        "isns": (ISNS_W, OUTER_PWR),               # (agent 13: isns as sense_lines routes it)
                        "prec": (PREC_W, OUTER_PWR)}.get(kind, ((SIG_W,), BOT))   # (agent 16: as heat_and_rails)
        if REV.RC3 and kind == "heat" and name in HEAT_BUS:
            # (agent 15: a heater-bus net as autoroute's heat_and_rails routes it, the bus widths first)
            widths = HEAT_BUS_W_5V if name == "+5V" else HEAT_BUS_W
            cost = HEAT_COST if HEAT_IN2 else BOT
        if name in os.environ.get("DRONECHIRP_TRIAL_OUTER", "").split(","):
            cost = {0: 1.0, 2: 1.0, 1: 60.0, 3: 60.0}   # (agent 12: outer layers only, over In1/In4's ground: cp_ground)
        if name in os.environ.get("DRONECHIRP_TRIAL_INNER", "").split(","):
            # (agent 15: a long north-south slow net's planned lane: In3 for the run, the outer faces only to leave its
            # pins, so it walls no other part's escapes on F or B; In2, the supply pours' layer, dearer still)
            cost = {0: 4.0, 1: 6.0, 2: 4.0, 3: 1.0}
        n0 = len(R.failed)
        i0 = len(R.items)                         # (agent 14: what the trial lays; a rework trial's net has imported copper)
        saved = None
        if name in os.environ.get("DRONECHIRP_TRIAL_NOEDGE", "").split(","):
            # (agent 15) this net kept off the board's long edges on the inner layers for its trial (a band of
            # DRONECHIRP_TRIAL_EDGE_MM, default 3): p1's R_GA took the west edge's 1.5 mm bridge and ran 29 mm along
            # x 0.9 on In3, where the edge stitching's ground vias must stand; restored after the net
            e_ = float(os.environ.get("DRONECHIRP_TRIAL_EDGE_MM", "3.0"))
            saved = [bytearray(R.g.keep[L]) for L in range(RR.NL)]
            for x0_, x1_ in ((0.0, e_), (_W - e_, _W)):
                R.keepout(x0_, 0.0, x1_, _O.L, [1, 3], via=False)
        ok = route_power(R, net, widths, layer_cost=cost, max_pop=int(os.environ.get("DRONECHIRP_TRIAL_POP", "1500000")))
        neg[net] = (widths, cost)
        if saved is not None:
            for L in range(RR.NL):
                R.g.keep[L][:] = saved[L]
        laid = [R.items[i] for i in R.by_net[net] if R.items[i].routed and R.items[i].seg]
        layers = sorted({RR.LAYERS[it.seg[0]] for it in laid if it.seg[0] != "via"})
        print("   TRIAL %s (%s): %s; %d tracks and vias laid, on %s" % (name, kind, "whole" if ok else
              "%d pieces left" % (R.unrouted(net) + 1), len(laid), ", ".join(layers) or "no layer"), flush=True)
        for f in R.failed[n0:]:
            print("      %s" % f[1][:140])
        if net in R.region:
            cls, cells = R.region[net]
            box = {}
            for st in cells or ():
                L, k = divmod(st, R.g.n)
                x, y = R.g.pos(k)
                b = box.setdefault(L, [1e9, 1e9, -1e9, -1e9, 0])
                b[0], b[1], b[2], b[3], b[4] = min(b[0], x), min(b[1], y), max(b[2], x), max(b[3], y), b[4] + 1
            print("      pocket: %s" % "  ".join("%s %d cells (%.1f,%.1f)-(%.1f,%.1f)" % (RR.LAYERS[L], b[4], b[0], b[1],
                                                 b[2], b[3]) for L, b in sorted(box.items())))
            if TRIAL_WHY:
                _why(R, net, cls, cells)
        if os.environ.get("DRONECHIRP_TRIAL_DUMP") and name in os.environ.get("DRONECHIRP_TRIAL_KEEP", "").split(","):
            _trial_dump(R, name, net, ok)
        if os.environ.get("DRONECHIRP_TRIAL_RIP") == "1" and name not in os.environ.get("DRONECHIRP_TRIAL_KEEP", "").split(","):
            for i_ in R.by_net.get(net, []):      # (DRONECHIRP_TRIAL_KEEP=NET,...: those stay laid, to be read off the board)
                if i_ >= i0 and R.items[i_].routed and R.items[i_].what != "dead":
                    R._kill(i_)                   # (agent 14: only the trial's own copper, not a rework's imported copper)
            R.region.pop(net, None)
    if os.environ.get("DRONECHIRP_TRIAL_NEGOTIATE") == "1" and any(R.unrouted(n) for n in neg):
        # (Pod layout agent 18, 2026-12-09) the trialled nets negotiated together (gen/negotiate.py): each routed again
        # with the others' copper as a cost that grows, until none walls another
        import negotiate as NG
        pop_ = int(os.environ.get("DRONECHIRP_TRIAL_POP", "1500000"))
        NG.negotiate(R, list(neg), lambda n: route_power(R, n, neg[n][0], layer_cost=neg[n][1], max_pop=pop_),
                     tag="TRIAL negotiate")
        keep_ = os.environ.get("DRONECHIRP_TRIAL_KEEP", "").split(",")
        for net in neg:
            print("   TRIAL-NEG %s: %s" % (net.split("/")[-1], "whole" if not R.unrouted(net) else
                                          "%d pieces left" % (R.unrouted(net) + 1)), flush=True)
            if os.environ.get("DRONECHIRP_TRIAL_DUMP") and net.split("/")[-1] in keep_:
                _trial_dump(R, net.split("/")[-1], net, not R.unrouted(net))       # (the negotiated copper)


def tab_ties(R, widths=(0.6, 0.4)):
    """Each heater transistor (SOT-223) with two pads numbered alike (its collector pin and its tab): a straight bar
    between them on their layer, laid first, where exactly clear (2026-11-24: Q501's, under the lane 1 mux, was cut by
    the P2C clock's line on B.Cu, routed before any heater link, and left unjoined in most routes).  Returns how many."""
    n = 0
    for fp in R.board.GetFootprints():
        if not fp.GetFPID().GetLibItemName().wx_str().startswith("SOT-223"):
            continue
        L = 2 if fp.GetLayer() == pcbnew.B_Cu else 0
        byn = {}
        for p in fp.Pads():
            byn.setdefault(p.GetNumber(), []).append(p)
        for num, ps in byn.items():
            if len(ps) != 2 or not ps[0].GetNetname():
                continue
            net = ps[0].GetNetname()
            a, b = R.B(ps[0].GetPosition()), R.B(ps[1].GetPosition())
            box = (min(a[0], b[0]) - 1.5, min(a[1], b[1]) - 1.5, max(a[0], b[0]) + 1.5, max(a[1], b[1]) + 1.5)
            cop = local_copper(R, L, box)
            for w in widths:
                if _clear_of(cop, net, a, b, w / 2 + 0.1499):
                    R.track(net, L, a, b, w)
                    n += 1
                    break
    return n


# pins that get a short stub and a via of their own by plan, (ref, pin, dx, dy) to the via (2026-11-24): the CML LDO's
# NR/SS pin (U406.7), whose sense line's way to the rail monitor U410 then ran across its front (unjoined in every seed
# after U410 moved).  (The PPS buffer's input, U902.2, was tried too: the grid bans a via 0.8 mm west of it.)
PIN_VIAS = [("U406", "7", 0.8, 0.0)]
# Pod fix agent 4 (2026-11-26): the pins left walled in by the coupled pairs' reworks (fin8: POCKET lines in its
# route.log), each with its spots in order of preference (the first clear one is taken; a pin on B.Cu gets its stub on
# B.Cu): INJ1_P at C825.1, F9PB_SCL_C at J902.3, S_RX_SEL at the dummy muxes' pin 9 (U712/U812, on B under the baluns).
PIN_VIAS += [("C825", "1", 0.0, 0.8), ("C825", "1", 0.0, -0.8), ("C825", "1", 0.8, 0.0),
             ("C825", "1", 0.0, 1.1), ("C825", "1", 0.0, -1.1), ("C825", "1", 0.45, 1.0), ("C825", "1", -0.45, 1.0),
             ("C825", "1", 0.45, -1.0), ("C825", "1", -0.45, -1.0), ("C825", "1", 0.0, 1.45), ("C825", "1", 0.0, -1.45),
             ("J902", "3", 0.0, 1.45), ("J902", "3", 0.0, -1.45),
             ("U712", "9", 0.0, -0.8), ("U712", "9", 0.6, -0.6), ("U812", "9", 0.0, -0.8), ("U812", "9", -0.6, -0.6),
             # (fin12/fin19: PPS_3V3 walled in at the PPS buffer's output U403.4, TX_EN_3V3 at U202.1)
             ("U403", "4", 1.0, 0.0), ("U403", "4", 0.0, 0.75), ("U403", "4", 0.9, 0.6),
             ("U202", "1", -1.0, 0.0), ("U202", "1", 0.0, -0.75), ("U202", "1", -0.9, -0.6)]


# (RC3, Pod layout agent 12, trial f5 on placement 8f) J1's S_RX_SEL (17) and S_REF_MON (19) sit between REFCLK's rev B
# escape (P south to its via, N round north and east to its via) and its planned lane's fan-out: each gets a B.Cu stub and
# a via in the escape's mouth, laid before the lanes (to F.Cu, past R405 and U401's pads); VIO at R919.1, walled in on B.Cu
# by U903's row with P2C_CLK's In2 lane over its via spots
# S_TX_EN (R405.1 to U401.3, f7: walled in by those two) gets its via in the gap between R405.1 and U401.3 first, and
# S_REF_MON's via stands south of it, beside C407.2
PIN_VIAS_RC3 = [("U401", "3", -0.51, 0.9), ("J1", "19", -0.3, 4.405), ("J1", "19", -0.35, 4.6),
                ("J1", "17", -0.25, 3.505), ("J1", "17", -0.25, 3.7),
                ("R919", "1", 0.0, 0.75), ("R919", "1", 0.0, -0.75), ("R919", "1", 0.75, 0.0),
                # S_RX_SEL at the lane 1 mux U811.9: its via spot north-west of the pin, kept from REFCLK's lane (its
                # In3 to B.Cu via pair had taken it, f6)
                ("U811", "9", 0.0, -0.8), ("U811", "9", -0.35, -0.8), ("U811", "9", -0.7, -0.55)]
# (Pod layout agent 16, 2026-12-08) DRONECHIRP_ZONE_VIAS=1: the pads every campaign left walled in by planned copper (the
# "zone four": TX_EN_3V3 at U202.1, G0_VT at C722.1, G1_VT at U810.4/5, INJ1_N at C826.1; trial w1) get their via here,
# before the lanes and the planned rows, so those go round a 0.45 mm via instead of shutting the pad in: rings of
# candidate spots 0.75-2.1 mm out, nearest first, the first clear one on every layer taken (routing it before the lanes
# instead, trial a16_z1, cost two lanes: CLK_Q2 and LOOP1 were refused)
# (laid after the planned lanes: before them, r1's vias at U810.4 and C826.1 cost CLK_Q2's and LOOP1's lanes)
ZONE_PADS = [("U202", "1"), ("C722", "1"), ("U810", "4"), ("U810", "5"), ("C826", "1")]
# (U810.4 first: a via 0.5 mm west of the pad's centre, half on the pad's outer end, fits between G1_DB's F.Cu leg, CLK_Q2's
# In2 corner, G1_D's In2 run and C146 on B; the rings start too far out for it)
ZONE_VIAS = [("U810", "4", dx_, dy_) for dx_ in (-0.5, -0.55, -0.45, -0.6) for dy_ in (0.05, 0.0, 0.1, -0.05)] \
    if os.environ.get("DRONECHIRP_ZONE_VIAS", "1" if __import__("rev").RC3 else "0") == "1" else []
ZONE_VIAS += [(r_, p_, round(rad * math.cos(math.radians(a)), 3), round(rad * math.sin(math.radians(a)), 3))
             for r_, p_ in ZONE_PADS for rad in (0.75, 0.9, 1.05, 1.2, 1.35, 1.5, 1.65, 1.8, 1.95, 2.1)
             for a in range(0, 360, 20)] \
    if os.environ.get("DRONECHIRP_ZONE_VIAS", "1" if __import__("rev").RC3 else "0") == "1" else []
# (Pod layout agent 15, 2026-12-08, phase B) the connector corner: J1's signal pins with no planned route each get a
# stub straight out of the pin row and a via (a dogbone), so their nets start outside the 0.5 mm pin field.  On g1/g2
# the planned B.Cu rows of their neighbours ran along the rows and shut them in (c9: S_ALERT_N, S_FC_CTS, S_FC_TX and
# S_PPS_F9PB walled at J1 in most seeds).  The lower row (y 10.10, pads to 10.825) goes south, the upper row (y 3.92,
# pads from 3.195) north; neighbours 0.5 mm apart take alternate depths (1.5 and 2.3 mm from the pin's centre)
J1_DOGBONES = [(n, dx, dy) for n, dys in (("1", (1.5, 2.3)), ("3", (2.3, 1.5)), ("23", (1.5, 2.3)), ("27", (2.3, 1.5)),
                                          ("31", (1.5, 2.3)), ("16", (-1.6, -2.3)), ("24", (-1.6, -2.3)),
                                          ("26", (-2.3, -1.6)))
               for dy in dys for dx in (0.0, 0.35, -0.35)]
# (b9) DRONECHIRP_J1_DOGBONES=all: every upper-row signal pin from J1.16 east as well (S_GNSS_EN, S_TRIG, S_F9PA_SDA,
# S_PPS, S_F9PB_SCL), the pairs' two pins at alternate depths, their planned rows re-trialled from the vias
if os.environ.get("DRONECHIRP_J1_DOGBONES", "0") == "all":
    J1_DOGBONES += [(n, dx, dy) for n, dys in (("18", (-1.6, -2.3)), ("20", (-2.3, -1.6)), ("22", (-1.6, -2.3)),
                                               ("28", (-1.6, -2.3)), ("30", (-1.6, -2.3)),
                                               # (b10) the lower row's east pins, south (with SZG_RAIL under J1 and
                                               # TX1 kept off In3 there)
                                               ("21", (2.3, 1.5)), ("25", (1.5, 2.3)), ("29", (2.3, 1.5)))
                    for dy in dys for dx in (0.0, 0.35, -0.35)]
# (Pod layout agent 16, 2026-12-08: the J1 plan after the S pins' re-assignment) DRONECHIRP_J1_DOG_PINS=PIN,...: a
# dogbone for exactly those J1 pins, the depths alternating along each row by the connector's pin pairs (an upper-row
# pin 1.6 or 2.3 mm north, a lower-row pin 1.5 or 2.3 mm south; the pair's first pin tries the shallow depth first, its
# second the deep one), each depth straight out and 0.35 mm either side.  A pin whose net leaves J1 on its own layer
# (a B.Cu run along the board's north edge, or the B.Cu channel between REFCLK's column and P2C_CLK) is left out.
# RC3's default (netlist rc3_9's map, plan g3): every upper-row signal pin but 26, 28, 30 (their lines run east along the
# board's north edge on B.Cu) and every lower-row one but 29, 31 (down the B.Cu channel beside REFCLK's column)
J1_DOG_RC3 = "1,3,14,16,18,20,22,24,17,19,21,23,25,27"
_DOG = [p for p in os.environ.get("DRONECHIRP_J1_DOG_PINS", J1_DOG_RC3 if __import__("rev").RC3 else "").split(",") if p]
if _DOG:
    J1_DOGBONES = []
    for _n in _DOG:
        _k = int(_n)
        if _k % 2:                                 # odd: the lower row (y 10.10), pairs (17, 19), (21, 23), ...
            _dys = (1.5, 2.3) if ((_k - 17) // 2) % 2 == 0 else (2.3, 1.5)
        else:                                      # even: the upper row (y 3.92), pairs (14, 16), (18, 20), ...
            _dys = (-1.6, -2.3) if ((_k - 14) // 2) % 2 == 0 else (-2.3, -1.6)
        J1_DOGBONES += [(_n, dx, dy) for dy in _dys for dx in (0.0, 0.35, -0.35)]
if os.environ.get("DRONECHIRP_J1_DOGBONES", "0") in ("1", "all") or _DOG:      # (off by default: trials only)
    PIN_VIAS_RC3 += [("J1", n, dx, dy) for n, dx, dy in J1_DOGBONES]


def pin_vias(R, pads, entries=None):
    n = 0
    done = set()
    for ref, num, dx, dy in (entries if entries is not None else PIN_VIAS + (PIN_VIAS_RC3 if REV.RC3 else [])):
        if (ref, num) not in pads.xy or (ref, num) in done:
            continue
        x, y = pads.xy[(ref, num)]
        if (ref, num) == ("U401", "3") and math.hypot(x - 40.21, y - 12.70) > 1.0:
            continue                              # (agent 16: drawn for U401 where placement 8f has it; 9c moves it)
        net = pads.net.get((ref, num))
        if not net or not R.unrouted(net):
            continue
        L0 = pads.layer.get(ref, 0)
        q = (x + dx, y + dy)
        box = (min(x, q[0]) - 1.5, min(y, q[1]) - 1.5, max(x, q[0]) + 1.5, max(y, q[1]) + 1.5)
        copper = {L: local_copper(R, L, box) for L in range(RR.NL)}
        why = []
        line_ok = _clear_of(copper[L0], net, (x, y), q, 0.1 + 0.1499, why)
        via_ok = _via_free(R, copper, net, *q)
        if line_ok and via_ok:
            R.track(net, L0, (x, y), q, 0.2)
            R.via(net, *q)
            done.add((ref, num))
            print("   PIN VIA: %s.%s %s at (%.2f, %.2f)" % (ref, num, net.split("/")[-1], q[0], q[1]))
            n += 1
        else:
            print("   PIN VIA REFUSED: %s.%s at (%.2f, %.2f): %s" % (ref, num, q[0], q[1],
                  ", ".join(sorted(set(why))) or ("the via spot" if line_ok else "?")))
    return n


def row_pad_vias(R, pads, chip="U501", reach=6.5):
    """The heater op-amp's two rows of top-side passives (gen/placement.opamp_parts): each part's pad on a signal net
    still in pieces, on the row's far side from the chip (both pads of a part lying along the row), gets a 0.75 mm stub
    straight away from the chip and a via, before the rows' own short lines are routed (2026-11-24: those had walled in
    the lower pads, and U501A--, C501-Pad1 and C506-Pad2 were unjoined in every route).  Parts within `reach` of the
    chip's centre across the rows and over its pins along them; laid where exactly clear; returns how many."""
    cx, cy = pads.centre.get(chip, (0, 0))
    nets = {n for k, n in pads.net.items() if k[0] == chip and n and net_kind(pads, n) == "sig"}
    refs = sorted({r for n in nets for r, _ in pads.of.get(n, []) if r != chip and r[0] in "RC"
                   and len([k for k in pads.xy if k[0] == r]) == 2 and pads.layer.get(r, 0) == 0})
    n = 0
    for ref in refs:
        keys = [k for k in pads.xy if k[0] == ref]
        if any(abs(pads.xy[k][0] - cx) > 5.0 or abs(pads.xy[k][1] - cy) > reach for k in keys):
            continue
        ys = [pads.xy[k][1] for k in keys]
        flat = abs(ys[0] - ys[1]) < 0.05
        side = 1.0 if sum(ys) / 2 > cy else -1.0
        far = keys if flat else [max(keys, key=lambda k: side * pads.xy[k][1])]
        for k in far:
            x, y = pads.xy[k]
            net = pads.net.get(k)
            if not net or net_kind(pads, net) != "sig" or not R.unrouted(net):
                continue
            q = (x, y + side * 0.75)
            box = (x - 1.5, min(y, q[1]) - 1.5, x + 1.5, max(y, q[1]) + 1.5)
            copper = {L: local_copper(R, L, box) for L in range(RR.NL)}
            why = []
            line_ok = _clear_of(copper[0], net, (x, y), q, 0.1 + 0.1499, why)
            if line_ok and _via_free(R, copper, net, *q):
                R.track(net, 0, (x, y), q, 0.2)
                R.via(net, *q)
                n += 1
            else:
                print("   ROW VIA REFUSED: %s.%s at (%.2f, %.2f): %s" % (k[0], k[1], q[0], q[1],
                      ", ".join(sorted(set(why))) or "the via spot"))
    print("   %s's rows: %d far pads given a via" % (chip, n), flush=True)
    return n


# the heater op-amp's + inputs (TLV9064 pins 3, 5, 10, 12: each section's innermost pin) take their parts on the bottom,
# under the chip (gen/placement.opamp_parts): a stub from the pin inward and a via under the body this far from its
# centre, then a bottom-layer stub to the 4.7 k straight below
OPAMP_PLUS = ("U501", ("3", "5", "10", "12"), 0.9)
# chips left out of the planned fan-out: the heater op-amp's pins all lead by plan (2026-11-25: its + inputs by
# plus_vias, its outputs and inverting inputs straight onto the 1 nF under them, whose far pads row_pad_vias gives
# vias, its +3V3 onto C514); fanned out, its vias landed on those parts' far side and left them none
NO_FAN = ("U501",) + (("U516",) if __import__("rev").RC3 else ())
# (Pod layout agent 18, 2026-12-09) U516 (the 5 V heater switch): the heater bus plans every pin it has (rc3_supply:
# VIN 1-2 and VOUT 7-8 in their F.Cu pours, VBIAS 4 its own via, ON 3 HEAT_EN's line; 5 and the pad GND, 6 open), so
# its fan-out only doubled them: U516.4's second +5V via at (40.125, 37.638) old frame walled HEAT_EN's escape from
# R553.2 in every c13 seed, and tidy removed it as dangling on every finished board.  U517.4 (+5V) is not planned and
# keeps its fan-out.


def plus_vias(R, pads):
    chip, pins, dy = OPAMP_PLUS
    cx, cy = pads.centre.get(chip, (0, 0))
    n = 0
    for p in pins:
        if (chip, p) not in pads.xy:
            continue
        x, y = pads.xy[(chip, p)]
        net = pads.net.get((chip, p))
        if not net or not R.unrouted(net):
            continue
        q = (x, cy + (dy if y > cy else -dy))
        below = [xy for k, xy in pads.xy.items() if pads.net.get(k) == net and k[0] != chip and pads.layer.get(k[0], 0)]
        t = min(below, key=lambda xy: math.hypot(xy[0] - q[0], xy[1] - q[1])) if below else None
        box = (x - 2.0, min(y, q[1], t[1] if t else y) - 1.5, x + 2.0, max(y, q[1], t[1] if t else y) + 1.5)
        copper = {L: local_copper(R, L, box) for L in range(RR.NL)}
        why = []
        ok = _clear_of(copper[0], net, (x, y), q, 0.1 + 0.1499, why) and _via_free(R, copper, net, *q)
        if ok and t and abs(t[0] - q[0]) < 0.05:
            ok = _clear_of(copper[2], net, q, t, 0.1 + 0.1499, why)          # B.Cu (index 2)
        if ok:
            R.track(net, 0, (x, y), q, 0.2)
            R.via(net, *q)
            if t and abs(t[0] - q[0]) < 0.05:
                R.track(net, 2, q, t, 0.2)
            n += 1
        else:
            print("   PLUS VIA REFUSED: %s.%s at (%.2f, %.2f): %s" % (chip, p, q[0], q[1], ", ".join(sorted(set(why))) or "the via spot"))
    print("   %s's + inputs: %d taken under the body to the bottom" % (chip, n), flush=True)
    return n


def bank_windows(R, pads, keep0, novia0):
    """Rev B: the longer rows took in parts that are not the rows' own (the TMP1075s and their capacitors, the band
    drivers U208/U308 and their resistors and capacitors, U206/U306 in SW1's jogs: three-digit references, the rows'
    own having four).  PL.BANK_KEEP walled each one's pins in: no top-layer track and no via within the rows, so
    their +3V3, SNS_SDA/SCL and BAND_* lines failed in every rev B route.  Each gets a window 1.2 mm round its pads
    where the keepout does not apply (keep0, novia0: layer 0's keepout and the via ban as they were before it).  A
    window is a pocket that leads nowhere but down, so no other net is let through a row on the top layer."""
    import re
    refs = {}
    for (ref, num), (x, y) in pads.xy.items():
        m = re.match(r"[A-Z]+(\d+)$", ref)
        if not m or len(m.group(1)) > 3 or (ref[0] == "U" and ref[2:] in ("06", "07")):
            continue                                  # the rows' own (four digits) and their switches (U?06, U?07)
        if any(x0 <= x <= x1 and y0 <= y <= y1 for (x0, y0, x1, y1) in PL.BANK_KEEP):
            refs.setdefault(ref, []).append((x, y))
    g = R.g
    for ref, pts in sorted(refs.items()):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        i0, j0 = g.cell(min(xs) - 1.2, min(ys) - 1.2)
        i1, j1 = g.cell(max(xs) + 1.2, max(ys) + 1.2)
        for j in range(max(0, j0), min(g.ny - 1, j1) + 1):
            for i in range(max(0, i0), min(g.nx - 1, i1) + 1):
                k = j * g.nx + i
                g.keep[0][k] = keep0[k]
                g.novia[k] = novia0[k]
    print("   row keepout windows: %s" % " ".join(sorted(refs)), flush=True)


ESCAPE_CHIPS = ("U407",) if os.environ.get("DRONECHIRP_ESCAPE", "1") == "1" else ()


def escapes(R, pads, ref, out=3.0, width=SIG_W):
    """Rev B (2026-11-24): each signal pin's fan-out via of the pMCU gets a short line of its own on In2 or B.Cu,
    straight out past the via rows to a line `out` mm beyond the pins on its side, before any net is routed: the inner
    via row's first, so the outer row's vias do not box them in.  In the first rev B routes the pMCU's own early lines
    (and the rails past it) ran between and beside its two staggered via rows, and a dozen of its pins were walled in
    at their vias (100 to 300 cells each), every route.  The router then starts each net from its line's end."""
    xs = [xy for (r, num), xy in pads.xy.items() if r == ref]
    x0, x1 = min(p[0] for p in xs), max(p[0] for p in xs)
    y0, y1 = min(p[1] for p in xs), max(p[1] for p in xs)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    X0, X1, Y0, Y1 = x0 - out, x1 + out, y0 - out, y1 + out
    g = R.g
    i0, j0 = g.cell(X0, Y0)
    i1, j1 = g.cell(X1, Y1)
    i0, j0, i1, j1 = max(0, i0), max(0, j0), min(g.nx - 1, i1), min(g.ny - 1, j1)
    goals = {"E": [(i1, j) for j in range(j0, j1 + 1)], "W": [(i0, j) for j in range(j0, j1 + 1)],
             "S": [(i, j1) for i in range(i0, i1 + 1)], "N": [(i, j0) for i in range(i0, i1 + 1)]}
    jobs = []
    for (r, num), (px, py) in sorted(pads.xy.items()):
        if r != ref:
            continue
        net = pads.net.get((r, num))
        if not net or net not in R.by_net or net_kind(pads, net) != "sig" or not R.unrouted(net):
            continue
        dx, dy = px - cx, py - cy
        side = ("E" if dx > 0 else "W") if abs(dx) > abs(dy) else ("S" if dy > 0 else "N")
        tag = "%s.%s" % (r, num)
        grp = next((gr for gr in R.groups(net) if any(R.items[i].what == tag for i in gr)), None)
        if grp is None:
            continue
        if not R.cells_of(grp, (1, 2), inner=True):
            continue                                  # not fanned out
        starts = R.cells_of(grp, (1, 2), inner=True)
        depth = min(abs(g.pos(k)[0] - px) if side in "EW" else abs(g.pos(k)[1] - py) for _, k in starts)
        jobs.append((depth, net, side, grp))
    n = 0
    cls = RR.width_class(width)
    # not under the chip: the first try ran some lines under it to the far side, across the others' way out
    ci0, cj0 = g.cell(x0 + 0.6, y0 + 0.6)
    ci1, cj1 = g.cell(x1 - 0.6, y1 - 0.6)
    under = [j * g.nx + i for j in range(cj0, cj1 + 1) for i in range(ci0, ci1 + 1)]
    saved = {L: [g.keep[L][k] for k in under] for L in (1, 2)}
    for L in (1, 2):
        for k in under:
            g.keep[L][k] = 1
    for depth, net, side, grp in sorted(jobs, key=lambda j: j[0]):
        # In2 first: on B.Cu the lines fenced in the heater resistor under the pMCU's west side (R521) and the heater
        # lines to it (the second try with escapes); B.Cu only where In2 has no way out
        path = None
        R.lift(net)
        try:
            # the start in the via's own copper and the goal line's cells clear of every other net (the search may
            # enter any goal cell: routing.fit_cells)
            starts = R.fit_cells(grp, (1, 2), cls)
            goal = {(L, j * g.nx + i) for (i, j) in goals[side] for L in (1, 2) if not g.g[(L, cls)][j * g.nx + i]}
            for layers in ((1,), (1, 2)):
                path = g.route({s for s in starts if s[0] in layers}, goal, cls, layers=layers, allow_via=False,
                               max_pop=40000, bbox=(i0, j0, i1, j1), layer_cost={1: 1.0, 2: 1.5})
                if path:
                    break
        finally:
            R.drop(net)
        if path and len(path) > 1:
            R.lay(net, path, width)
            n += 1
    for L in (1, 2):
        for k, v in zip(under, saved[L]):
            g.keep[L][k] = v
    print("   %s: %d of %d fan-out vias given an escape line" % (ref, n, len(jobs)), flush=True)
    return n


# Differential pairs routed as pairs (2026-11-26, the pair-skew fix; docs/SIMULATION_PLAN.md section 5): the P leg
# first, on the pair's layers, then the N leg drawn along it (each step at the pair's pitch beside P's copper costs
# router.HUG of its usual), so both legs share their layers and run side by side where there is room; gen/tune.py
# then matches their delays.  (P net, N net, layers, layer costs); the router's layers: 0 F, 1 In2, 2 B, 3 In3.
PAIR_OUTER = {0: 1.0, 2: 1.15, 3: 1.6}            # the GTP lanes and the loopbacks: F.Cu and B.Cu first, In3 where
#   the outer layers are shut (the loopbacks leave U711 between heater R533's bottom pad and the sampler outputs'
#   crossing vias: only In3 passes there); the N leg follows P, so both legs share the layer
# the GTP and loopback pairs: F.Cu, B.Cu and In3, the second leg paying INNER_ALONE times for an inner layer its first
# leg does not use (route_power).  F and B alone (DRONECHIRP_PAIR_IN3=0) left TX1 and RX1 in pieces: RX1_P cannot
# leave the mux's pin 3 without In3, TX1_N its DC block
PAIR_LAYERS = (0, 2) if os.environ.get("DRONECHIRP_PAIR_IN3", "1") == "0" else (0, 2, 3)
# loopback 1's DC blocks stand 9.2 mm apart (C308 east of U301, C310 west), so its N leg needs 9 mm of meanders: on
# B.Cu, where there is room, with DRONECHIRP_LOOP1_B=1 (round A's N ran on F.Cu by U811 and tune found 4.5 mm)
LOOP1_COST = {0: 2.0, 2: 1.0, 3: 3.0} if os.environ.get("DRONECHIRP_LOOP1_B", "0") == "1" else None
PAIR_IN2 = {0: 4.0, 1: 1.0}                       # the 3.75 GHz TX clocks: across the sampler row on In2, F at the ends
LOOP1_COST = LOOP1_COST or PAIR_OUTER
# the reference clocks (a 170 ps limit): In2 too, dearer (round B: P2C_CLK_P's via at J1's channel foot was boxed in
# on F, B and In3 by its N leg and the PLL regulator U404, with In2 free under it)
REF_COST = {0: 1.0, 1: 2.5, 2: 1.15, 3: 1.6}
ROUTE_PAIRS = [
    # loopback 0 first: it leaves U711 between heater R533's bottom pad and the sampler crossing's vias, and the pairs
    # routed before it had shut that way (the second rework round: in pieces when last, whole when first)
    ("LOOP0_P", "LOOP0_N", PAIR_LAYERS, PAIR_OUTER),
    ("CLK_Q0P", "Net-(U103-Q0_N)", (0, 1), PAIR_IN2),
    ("CLK_Q2P", "Net-(U103-Q2_N)", (0, 1), PAIR_IN2),
    ("TX0_P", "TX0_N", PAIR_LAYERS, PAIR_OUTER),
    ("TX1_P", "TX1_N", PAIR_LAYERS, PAIR_OUTER),
    ("RX0_P", "RX0_N", PAIR_LAYERS, PAIR_OUTER),
    ("RX1_P", "RX1_N", PAIR_LAYERS, PAIR_OUTER),
    ("LOOP1_P", "LOOP1_N", PAIR_LAYERS, LOOP1_COST),
    # the FPGA's reference clocks (117 MHz): routed as pairs too, so their vias take return vias with them (S3's
    # cavity modes at 3.6-3.7 GHz were driven by REFCLK's lone vias) and they leave J1 beside the GTP lanes in order
    ("REFCLK_P", "REFCLK_N", (0, 1, 2, 3), REF_COST),
    ("P2C_CLK_P", "P2C_CLK_N", (0, 1, 2, 3), REF_COST),
]
PAIR_BAND = 0.3                                   # mm: the N leg's band, from the closest the rules allow out (0.13
#   until round A: too narrow for the N leg's own via beside P's track or via, so the held route failed and fell back)


PAIR_DEBUG = os.environ.get("DRONECHIRP_PAIR_DEBUG", "0") == "1"
# gen/pairs.py (pod fix agent 3, 2026-11-26): each pair laid as one coupled corridor first; the legs one at a time
# (below) only where that fails.  DRONECHIRP_COUPLED=0 turns it off.
COUPLED = os.environ.get("DRONECHIRP_COUPLED", "1") == "1"
INNER_ALONE = float(os.environ.get("DRONECHIRP_INNER_ALONE", "6"))


def pair_hug(R, p_net, w):
    """The grid states beside p_net's tracks and vias where a w-wide second leg runs at the pair's pitch."""
    g = R.g
    out = set()
    for i in R.by_net.get(p_net, []):
        it = R.items[i]
        if it.what == "dead" or not it.seg:
            continue
        if it.seg[0] == "via":
            _, x, y, _d = it.seg
            r0 = RT.VIA[0] / 2 + RR.CLEAR + w / 2
            # (out to where N's own via may stand beside P's: 0.61 mm centre to centre, and a little more)
            ring = set(g._disc(x, y, max(r0 + PAIR_BAND, RT.VIA[0] + RR.CLEAR + 0.15))) - set(g._disc(x, y, r0 - 0.01))
            for L in range(RR.NL):
                out.update(L * g.n + k for k in ring)
            continue
        L, a, b, wp = it.seg
        r0 = wp / 2 + RR.CLEAR + w / 2
        sh = ("seg", a[0], a[1], b[0], b[1], 0.0)
        ring = set(g.shape_cells(sh, r0 + PAIR_BAND)) - set(g.shape_cells(sh, r0 - 0.01))
        out.update(L * g.n + k for k in ring)
    return out


# a ground via within RETURN_REACH of every via of a fast net (S3's cavity analysis, 2026-11-26: modes at 3.6-11.4 GHz
# driven by fast vias with no ground via within 3.7-5.7 mm), placed right after the net is routed so the room is
# still there; gen/stitch.py adds them after the route where a net kept its old copper
RETURN_REACH = 1.0
FAST_NAMES = ("INJ", "LOOP", "REFCLK", "P2C_CLK", "TX0_", "TX1_", "RX0_", "RX1_", "CLK_Q", "U103-Q", "U201-CLK",
              "U301-CLK", "_MQ", "G0_Q", "G1_Q",
              # (Pod fix agent 4, 2026-11-26: the rest of launch_check --return-vias' list, sim/pair_skew.py's legs; fin8's
              # SQ, REF_OUT2 and OSCin vias got their ground vias only from the refill's stitch, and 29 found no room)
              "CLK_S", "FFQ", "G0_CK", "G1_CK", "C208-Pad2", "C210-Pad2", "C308-Pad2", "C310-Pad2", "T201-Secondary",
              "T301-Secondary", "U102-OSCin", "U102-RFout", "U103-CLK", "U104-IN", "U104-OUT", "U201-D", "U301-D",
              "REF_OUT", "SQ_")


def is_fast(net):
    return any(s in net for s in FAST_NAMES)


def _pad_buckets(R):
    if getattr(R, "_padb", None) is None:
        R._padb = {}
        for k, xy in R.pads.xy.items():
            n = R.pads.net.get(k, "")
            if n and n != "GND":
                w, h = R.pads.size.get(k, (0.5, 0.5))
                R._padb.setdefault((int(xy[0]), int(xy[1])), []).append((xy, w / 2, h / 2, n))
    return R._padb


def grid_return_vias(R, net, reach=RETURN_REACH, pad_keep=0.75):
    """For each via of `net` with no ground via within `reach`: one at the nearest free grid cell of a ring round it
    (the via class free on every routing layer, no via ban), its centre at least pad_keep from every other net's pad
    (its bounding box): a return via beside a chip's pins had walled the next pair's pins in (LOOP0 at U711's pins 18
    and 19, the first reworks).  Returns how many were laid."""
    g = R.g
    padb = _pad_buckets(R)

    def near_pad(px, py):
        for i in range(int(px) - 2, int(px) + 3):
            for j in range(int(py) - 2, int(py) + 3):
                for (x, y), hw, hh, n in padb.get((i, j), ()):
                    if n != net and math.hypot(max(0.0, abs(px - x) - hw), max(0.0, abs(py - y) - hh)) < pad_keep:
                        return True
        return False
    gnd = [R.items[i].seg for i in R.by_net.get("GND", []) if R.items[i].what == "via" and R.items[i].seg]
    gxy = [(s[1], s[2]) for s in gnd]
    n = 0
    for i in list(R.by_net.get(net, [])):
        it = R.items[i]
        if it.what != "via" or not it.seg:
            continue
        _, x, y, _d = it.seg
        if any(math.hypot(x - a, y - b) <= reach for a, b in gxy):
            continue
        done = False
        # (0.85-1.0 mm out first: a nearer ground via sits inside the fast via's 0.8/0.9 mm antipads, gen/stitch.py,
        # and KiCad joins it to no fill there; nearer only when nothing farther fits)
        for r in (0.95, 0.98, 0.91, 0.86, 0.83, 0.75, 0.68, 0.62):
            for k in range(36):
                kk = g.k(x + r * math.cos(k * math.pi / 18), y + r * math.sin(k * math.pi / 18))
                px, py = g.pos(kk)
                if math.hypot(px - x, py - y) > reach or g.novia[kk] or any(g.g[(L, "via")][kk] for L in range(RR.NL)) \
                        or any(g.keep[L][kk] for L in range(RR.NL)) or near_pad(px, py):
                    continue
                R.via("GND", px, py)
                gxy.append((px, py))
                n += 1
                done = True
                break
            if done:
                break
    return n


def pair_return_vias(R, net, rip_ok, reach=RETURN_REACH, pad_keep=0.75, reroute=None):
    """grid_return_vias, then (Pod fix agent 4, 2026-11-26) for each of `net`'s vias still without a ground via within
    `reach`: rip up the soft-wall copper (rip_ok: the rework's imported nets, routed again by the passes after the pair
    pass) at the best spot of the ring and lay the ground via there.  fin8: the coupled pass had found the room for
    P2C_CLK's five via pairs' ground vias (pairs.rv_room counts soft copper as room) but laid one, so 29 fast vias
    ended with no room.  Returns (vias laid, nets ripped)."""
    n = grid_return_vias(R, net, reach, pad_keep)
    if rip_ok is None:
        return n, []
    g = R.g
    padb = _pad_buckets(R)

    def near_pad(px, py):
        for i in range(int(px) - 2, int(px) + 3):
            for j in range(int(py) - 2, int(py) + 3):
                for (x, y), hw, hh, nn in padb.get((i, j), ()):
                    if nn != net and math.hypot(max(0.0, abs(px - x) - hw), max(0.0, abs(py - y) - hh)) < pad_keep:
                        return True
        return False

    def free(kk):
        return not g.novia[kk] and not any(g.g[(L, "via")][kk] for L in range(RR.NL)) and \
            not any(g.keep[L][kk] for L in range(RR.NL))

    nbase = getattr(R, "_nbase", None)
    ripped = []
    for i in list(R.by_net.get(net, [])):
        it = R.items[i]
        if it.what != "via" or not it.seg:
            continue
        _, x, y, _d = it.seg
        gxy = [(R.items[j].seg[1], R.items[j].seg[2]) for j in R.by_net.get("GND", [])
               if R.items[j].what == "via" and R.items[j].seg and R.items[j].stamp]
        if any(math.hypot(x - a, y - b) <= reach for a, b in gxy):
            continue
        soft = {}                                   # soft nets' items near the via: net -> its copper's segs
        for nn, ids in R.by_net.items():
            if nn in (net, "GND") or not rip_ok(nn):
                continue
            for j in ids:
                jt = R.items[j]
                if not jt.routed or not jt.stamp or not jt.seg:
                    continue
                sg = jt.seg
                d = math.hypot(sg[1] - x, sg[2] - y) - sg[3] / 2 if sg[0] == "via" else \
                    _pt_seg((x, y), sg[1], sg[2]) - sg[3] / 2
                if d < reach + 0.6:
                    soft.setdefault(nn, []).append(sg)
        if not soft:
            continue
        done = False
        for r in (0.95, 0.91, 0.98, 0.86, 0.8, 0.72):
            for k in range(36):
                px, py = x + r * math.cos(k * math.pi / 18), y + r * math.sin(k * math.pi / 18)
                kk = g.k(px, py)
                qx, qy = g.pos(kk)
                if math.hypot(qx - x, qy - y) > reach or near_pad(qx, qy) or \
                        any(g.keep[L][kk] for L in range(RR.NL)) or (nbase is not None and nbase[kk]):
                    continue
                need = [nn for nn, sgs in soft.items() if any(
                    (math.hypot(sg[1] - qx, sg[2] - qy) - sg[3] / 2 if sg[0] == "via" else
                     _pt_seg((qx, qy), sg[1], sg[2]) - sg[3] / 2) < RT.VIA[0] / 2 + 0.45 for sg in sgs)]
                if not need or len(need) > 3:
                    continue
                saved = {nn: R.routed_copper(nn) for nn in need}
                for nn in need:
                    R.rip(nn)
                if free(kk):
                    R.via("GND", qx, qy)
                    gi = len(R.items) - 1
                    # (after the repair nothing routes a ripped net again: reroute does it here, all whole or undone)
                    if reroute is None or reroute(need):
                        n += 1
                        ripped += [nn for nn in need if nn not in ripped]
                        done = True
                        break
                    R._kill(gi)
                    for nn in need:
                        R.rip(nn)
                for nn in need:
                    R.restore(nn, saved[nn])
            if done:
                break
    return n, ripped


# the nets whose every layer change gets MULTI_VIA vias (S3: at most 1.0 A a 0.25 mm via; 3 or more at 2 A): the 5 V
# feed after its entry pours (gen/revb_plan.power_entry)
MULTI_VIA_NETS = ("+5V", "ISNS_5V", "+5V_SZG")
MULTI_VIA = 3


def multi_vias(R, net, want=MULTI_VIA, step=0.62, skip_boxes=()):
    """Each via of `net` where its tracks change layer gets up to want - 1 more beside it: on one layer's track out of
    it, step and 2 * step along, joined to the first via by a stub on the other layer, each spot and stub checked
    against the grid with the net's own copper lifted.  Returns how many were added.  (pod power helper) skip_boxes:
    board-mm boxes (x0, y0, x1, y1) where no via is added."""
    g = R.g
    vias = [R.items[i] for i in R.by_net.get(net, []) if R.items[i].what == "via" and R.items[i].seg]
    tracks = [R.items[i] for i in R.by_net.get(net, []) if R.items[i].what == "track" and R.items[i].seg]
    added = 0
    for v in vias:
        _, x, y, _d = v.seg
        if any(b[0] - 1.0 <= x <= b[2] + 1.0 and b[1] - 1.0 <= y <= b[3] + 1.0 for b in skip_boxes):
            continue
        if sum(1 for u in vias if math.hypot(u.seg[1] - x, u.seg[2] - y) < 1.5) >= want:
            continue
        ends = []
        for t in tracks:
            L, a, b, w = t.seg
            for p, q in ((a, b), (b, a)):
                if math.hypot(p[0] - x, p[1] - y) < 0.05:
                    ends.append((L, q, w))
        if len({L for L, _, _ in ends}) < 2:
            continue
        placed = []
        for L, q, w in ends:
            n = math.hypot(q[0] - x, q[1] - y)
            if n < step + 0.1:
                continue
            ux, uy = (q[0] - x) / n, (q[1] - y) / n
            others = [(L2, w2) for L2, _, w2 in ends if L2 != L]
            for k in (1, 2):
                if len(placed) >= want - 1 or k * step > n - 0.1:
                    break
                px, py = x + ux * k * step, y + uy * k * step
                L2, w2 = others[0]
                cls = RR.width_class(w2)
                R.lift(net)
                try:
                    kk = g.k(px, py)
                    ok = not g.novia[kk] and not any(g.g[(LL, "via")][kk] for LL in range(RR.NL))
                    stub = g.shape_cells(("seg", x, y, px, py, 0.0), RR.PITCH * 1.01)
                    ok = ok and not any(g.g[(L2, cls)][c] or g.keep[L2][c] for c in stub)
                finally:
                    R.drop(net)
                if not ok:
                    continue
                R.via(net, px, py)
                R.items[-1].routed = True
                R.track(net, L2, (x, y), (px, py), w2)
                R.items[-1].routed = True
                placed.append((px, py))
                added += 1
            if len(placed) >= want - 1:
                break
    return added


# ---------------------------------------------------------------------------------------------------------------------
# (pod power helper, 2026-11-26) The power stage's fixes for sim/pi's DC, IPC-2152 and PDN results on the frozen fix board
# (build/podfix/freeze; build/pi/*_pod_fix.log; SIMULATION_PLAN.md section 5's limits):
#   - +5V: the heater feed R497 -> the centre bridge ran on In3 at 0.6/0.8 mm with single vias at 1.6 A (57-79 C at
#     F401's 3.5 A trip).  Now planned: R497 to three vias under J1's top row, 2.0 mm on In3 and on In2 side by side
#     past J1 (its pin rows and centre ground pads leave B.Cu no room, its buffers F.Cu none), four vias, 2.0 mm on
#     B.Cu to the bridge's via cluster.  The old run stays beside it and carries the small rest.
#   - +3V3: R498 -> the right-hand In2 pour was 0.2 mm on In2 at 0.71 A (48 mV, 17 C).  Now planned at 1.0 mm on In2,
#     west of +3V3_SZG's via (a +3V3_SZG re-route would come back at the router's 0.2 mm).
#   - second feeds searched at width (route_between: no other net's copper moved) for +2V5_CML (R496 -> its In2 stem;
#     the 0.2 mm B.Cu/In3 run at 0.62 A), the three ISNS_* runs, +3V3_RF toward its central loads, +3V3 toward the op-amp
#     and the pMCU (the 7 kHz PDN peaks ride on that 0.2 mm feed's resistance);
#   - remote sense on U404 (+3V3_PLL) and U406 (+2V5_CML): SNS_PLL / SNS_CML routed first, as 0.15 mm lines on the
#     inner layers where they can, kept out of PROTECT_BOXES and 0.35 mm further from every fast net's copper;
#   - MULTI_VIA_WANT vias at every rail's layer changes (outside PROTECT_BOXES);
#   - in a rework, new parts on +2V5_CML and +3V3_PLL (gen/decap_plan) do not rip those rails: SRC's copper is kept and
#     the new planned copper added (gen/rework.AUGMENT), and their rail fan-out is SRC's.
# None of it touches the GNSS chains (P30), the flip-flop legs (P27), the tap switches (P28) or channel B's bank: the
# searches are kept out of PROTECT_BOXES, and the planned trunks lie in the cold end.
# pw5 (2026-11-27): pw4's planned trunks were laid before the import, blind to SRC's copper, and walled in ten nets
# SRC had joined (R_GA, SZG_SCL/SDA, S_PPS, S_FC_RTS, TX_EN_3V3, S_F9PA_SCL, ISNS_3V3, ...: build/podpower's dropped
# list).  Now nothing is planned across SRC's copper: the +5V and +3V3 capacity is added after the import in free cells
# only (SECOND_FEEDS, the wider +5V fatten, MULTI_VIA_WANT), and U406's SNS and NR/SS escapes are planned clear of
# everything but U406's own nets (ripped).  SNS_CML's long line is left to the post-pass (LEAVE_NETS).
# On by default since RC2 (Pod fix agent 6, the coordinator's call, 2026-11-27): RC2's board carries the stage, so a
# clean-tree rebuild must not drop it; DRONECHIRP_POWER_STAGE=0 turns it off (the pre-RC2 boards' builds)
POWER_STAGE = os.environ.get("DRONECHIRP_POWER_STAGE", "1") == "1"
PROTECT_BOXES = [(18.0, _O.gy(26.0), 62.0, _O.gy(60.0)),        # board mm: both GNSS lanes and the J1 corridor between them (P29, P30)
                 (48.4, _O.gy(68.5), 79.0, _O.gy(108.3))]       # channel B's bank region (S2-1, S2-3)
BANK_A_BOX = (1.0, _O.gy(68.5), 31.6, _O.gy(108.3))            # channel A's bank (placement.BANK_KEEP's left boxes)
# the sense lines' tiers: the protected boxes and bank A, 0.35 mm off the fast nets; then on them; then bank A allowed
# (pwt, the first try: SNS_PLL went 170 mm round through bank A's inner layers with bank A open)
# each tier as (boxes kept out, extra gap from fast nets, search box margin mm or None): bounded first, so a line
# that can cross the flip-flop row does not go round a bank (pwt2: SNS_CML 245 mm round bank B with no bound)
SENSE_TIERS = [(PROTECT_BOXES + [BANK_A_BOX], 0.35, 25.0), (PROTECT_BOXES + [BANK_A_BOX], 0.0, 25.0),
               (PROTECT_BOXES + [BANK_A_BOX], 0.35, None), (PROTECT_BOXES + [BANK_A_BOX], 0.0, None),
               (PROTECT_BOXES, 0.0, None)]
FEED_KEEP = PROTECT_BOXES + [BANK_A_BOX]
# (pw5: +3V3_PLL out: its only new part, R483, went with SNS_PLL, and as an AUGMENT rail the plan's own +3V3_PLL copper
# that SRC lacks came in as new and dropped VTUNE_MON's and SPI_SCK's)
POWER_AUGMENT = ("+2V5_CML",)
PLANNED_TRUNKS = os.environ.get("DRONECHIRP_PLANNED_TRUNKS", "0") == "1"     # pw4's trunks (walled nets in): off
# nets the router leaves alone (the post-pass lays them): SNS_CML's line runs 55 mm under heater 1 on In2, walled by
# the GNSS boxes, the banks and the jacks, which the router's search does not know (tools/podfix/close4.py's variant A)
LEAVE_NETS = tuple(x for x in os.environ.get("DRONECHIRP_LEAVE", "SNS_CML").split(",") if x) if POWER_STAGE else ()
RAILS_5V_WIDE = ()     # (the router's widest class is 1.0 mm: +5V's 1.6 A heater leg takes two paths, not one wide one)
SENSE_NETS = ("SNS_CML", "SNS_PLL")            # (pod power helper) a net absent from the netlist is skipped:
                                                # SNS_PLL went on 2026-11-27 (U404 senses locally)
SENSE_W = 0.15
SENSE_FAST_GAP = 0.35                             # mm more than the rules' clearance from any fast net's copper
SENSE_COST = {0: 3.0, 1: 1.3, 2: 3.0, 3: 1.0}     # In3 first (ground fill both sides in the zone), In2 next
MULTI_VIA_WANT = {"+5V": 3, "ISNS_5V": 3, "+5V_SZG": 3, "+3V3": 2, "+3V3_SZG": 2, "ISNS_3V3": 2, "+2V5_CML": 2,
                  "ISNS_CML": 2, "+3V3_RF": 2, "ISNS_RF": 2, "+3V3_PLL": 2, "ISNS_PLL": 2}


def _power_trunk_cu(pads):
    """The planned trunks, board mm: ("track", NET, L, [points], w) and ("via", NET, (x, y)).  A via that SRC already has
    (the old route's) is drawn at its exact spot, so the rework matches it."""
    if not PLANNED_TRUNKS:
        return []                                  # (pw5: none; see the note above POWER_STAGE)
    r497, r498 = pads.xy[("R497", "2")], pads.xy[("R498", "2")]
    cu = []
    # +5V: R497 down to the vias under J1's top row (between its pin row and the VIO buffers' parts)
    cu.append(("track", "+5V", 0, [r497, (r497[0], r497[1] + 0.8), (34.1, 4.75)], 1.2))
    for p in ((33.70, 4.90), (33.70, 5.55), (34.35, 5.55)):
        cu.append(("via", "+5V", p))
    cu.append(("track", "+5V", 0, [(34.1, 4.75), (34.0, 5.55)], 1.0))     # (on F.Cu over all three: pwt2's stub reached one)
    leg = [(33.70, 4.90), (32.6, 6.0), (32.6, 11.0), (31.6, _O.gy(12.0))]
    cu.append(("track", "+5V", 3, leg, 2.0))                     # past J1 on In3 ...
    cu.append(("track", "+5V", 1, leg, 2.0))                     # ... and on In2 (the tongue's In2 is ground fill)
    for p in ((31.6, 11.6), (31.6, _O.gy(12.3)), (31.0, 11.9), (30.9, _O.gy(12.6))):
        cu.append(("via", "+5V", p))
    cu.append(("track", "+5V", 2, [(31.6, _O.gy(12.3)), (31.0, _O.gy(12.9)), (31.0, _O.gy(18.0)), (32.4, _O.gy(21.4)), (32.4, _O.gy(23.2))], 2.0))
    # +3V3: from R498's via (SRC's: its 0.4 mm F.Cu link to the pad stays; a planned 0.6 mm one met ISNS_3V3's F.Cu in
    # pw3 and broke the rail's 0.71 A path), on In2 to inside the right-hand pour
    cu.append(("via", "+3V3", (46.6, 1.6)))
    cu.append(("track", "+3V3", 1, [(46.6, 1.6), (46.6, 2.2), (46.0, 2.8), (46.0, 7.9), (47.6, 9.5), (52.0, _O.gy(13.9))], 1.0))
    return cu


def power_dedupe_vias(R, nets=POWER_AUGMENT, near=0.5):
    """(pod power helper) With a rail in rework.AUGMENT, a planned via SRC no longer had (an old-flow fan-out via the
    route had pruned or moved) comes back as new copper beside SRC's own via of the net: two holes 0.1-0.2 mm apart
    (pwt: +2V5_CML at (61.2, 18.0), +3V3_PLL at (44.4, 75.4)).  The imported via of each such pair goes; the planned
    one overlaps the imported tracks' ends, so the join stands.  Returns how many were removed."""
    full = {n.split("/")[-1]: n for n in R.by_net}
    n = 0
    for name in nets:
        net = full.get(name)
        if not net:
            continue
        vias = [i for i in R.by_net.get(net, []) if R.items[i].what == "via" and R.items[i].seg]
        planned = [i for i in vias if not R.items[i].routed]
        for i in vias:
            it = R.items[i]
            if not it.routed or it.what == "dead":
                continue
            x, y = it.seg[1], it.seg[2]
            if any(math.hypot(R.items[j].seg[1] - x, R.items[j].seg[2] - y) < near for j in planned
                   if R.items[j].what != "dead"):
                R._kill(i)
                n += 1
    print("router: %d imported rail vias beside a planned one removed (pod power helper)" % n, flush=True)
    return n


def power_trunks(R, pads):
    """Lay _power_trunk_cu, each segment checked exactly against the copper already there (the plan's; in a rework
    SRC's router copper comes in after and whatever meets these is routed again round them).  A segment that does not
    fit at its width is tried at 3/4 and 1/2 of it.  Returns (segments, vias, refused)."""
    if not POWER_STAGE:
        return 0, 0, []
    full = {}
    for name in R.nets:
        full.setdefault(name.split("/")[-1], name)
    ns = nv = 0
    refused = []
    for c in _power_trunk_cu(pads):
        net = full.get(c[1])
        if net is None:
            refused.append("no net %s" % c[1])
            continue
        if c[0] == "via":
            x, y = c[2]
            box = (x - 1.0, y - 1.0, x + 1.0, y + 1.0)
            why = []
            for L in range(RR.NL):
                _clear_of(local_copper(R, L, box), net, (x, y), (x, y), RT.VIA[0] / 2 + RR.CLEAR, why)
            if why:
                refused.append("via %s at (%.2f, %.2f): %s" % (c[1], x, y, ", ".join(sorted(set(why))[:4])))
                continue
            R.via(net, x, y)
            nv += 1
            continue
        _, _, L, pts, w0 = c
        for p, q in zip(pts, pts[1:]):
            if math.hypot(q[0] - p[0], q[1] - p[1]) < 1e-6:
                continue
            box = (min(p[0], q[0]) - 2.0, min(p[1], q[1]) - 2.0, max(p[0], q[0]) + 2.0, max(p[1], q[1]) + 2.0)
            cop = local_copper(R, L, box)
            why = []
            for w in (w0, 0.75 * w0, 0.5 * w0):
                why = []
                if _clear_of(cop, net, p, q, w / 2 + 0.1499, why) and _keep_free(R, L, p, q):
                    R.track(net, L, p, q, w)
                    ns += 1
                    if w < w0:
                        refused.append("%s on %s (%.2f, %.2f)-(%.2f, %.2f) laid at %.2f mm, not %.2f" % (
                            c[1], RR.LAYERS[L], p[0], p[1], q[0], q[1], w, w0))
                    break
            else:
                refused.append("%s on %s (%.2f, %.2f)-(%.2f, %.2f): %s" % (c[1], RR.LAYERS[L], p[0], p[1], q[0], q[1],
                                                                          ", ".join(sorted(set(why))[:4])))
    print("copper: power trunks (pod power helper): %d segments, %d vias" % (ns, nv), flush=True)
    for r in refused:
        print("   POWER TRUNK: " + r, flush=True)
    return ns, nv, refused


def _guard_keep(R, boxes, fast_gap=0.0, clear_nets=()):
    """Mark the grid's keep (no track of any net, no via) inside `boxes` and, with fast_gap, within that many mm of
    every fast net's copper; the clear_nets' own copper and 0.3 mm round it stay open.  Returns the saved state for
    _guard_restore."""
    g = R.g
    saved = ([bytearray(g.keep[L]) for L in range(RR.NL)], bytearray(g.novia))
    for (x0, y0, x1, y1) in boxes:
        g.keepout(x0, y0, x1, y1, list(range(RR.NL)), via=True)
    nx, ny = g.nx, g.ny

    def disc(r):
        n = int(math.ceil(r / RR.PITCH))
        return [(di, dj) for di in range(-n, n + 1) for dj in range(-n, n + 1) if (di * di + dj * dj) * RR.PITCH ** 2 <= r * r]
    if fast_gap > 0:
        offs = disc(fast_gap)
        for it in R.items:
            if it.what == "dead" or not is_fast(it.net) or not it.cells:
                continue
            for L, cells in it.cells.items():
                kl = g.keep[L]
                for k in cells:
                    i, j = k % nx, k // nx
                    for di, dj in offs:
                        ii, jj = i + di, j + dj
                        if 0 <= ii < nx and 0 <= jj < ny:
                            kl[jj * nx + ii] = 1
    offs = disc(0.3)
    for net in clear_nets:
        for idx in R.by_net.get(net, []):
            it = R.items[idx]
            if it.what in ("dead", "zone") or not it.cells:
                continue                          # (a pour's own cells stay as they are: its goal cells lie outside)
            for L, cells in it.cells.items():
                for k in cells:
                    i, j = k % nx, k // nx
                    for di, dj in offs:
                        ii, jj = i + di, j + dj
                        if 0 <= ii < nx and 0 <= jj < ny:
                            kk = jj * nx + ii
                            g.keep[L][kk] = saved[0][L][kk]
                            g.novia[kk] = saved[1][kk]
    return saved


def _guard_restore(R, saved):
    for L in range(RR.NL):
        R.g.keep[L][:] = saved[0][L]
    R.g.novia[:] = saved[1]


def sense_lines(R, pads):
    """The remote-sense lines (gen/sch_control.ldo sense=...): each SNS net from its regulator's pin to its load-end
    0 ohm (gen/decap_plan.sense_parts), 0.15 mm, inner layers first, outside PROTECT_BOXES and SENSE_FAST_GAP from the
    fast nets; then, if that fails, outside PROTECT_BOXES only.  Routed before anything else is, so they find room."""
    if not POWER_STAGE:
        return
    full = {n.split("/")[-1]: n for n in R.by_net}
    # the regulators' OUT -> shunt nets first (ripped in the power rework: their regulator's SNS pin changed net), so
    # the sense lines go round them (pw2: SNS_CML, first, walled ISNS_CML in between U406's OUT pins and C418/R496)
    for name in ("ISNS_CML", "ISNS_PLL", "ISNS_RF"):
        net = full.get(name)
        if net and R.unrouted(net):
            n0 = len(R.failed)
            ok = route_power(R, net, ISNS_W, layer_cost=OUTER_PWR, max_pop=1200000)
            print("router: %s ahead of the sense lines: %s" % (name, "whole" if ok else "IN PIECES"), flush=True)
            if not ok:
                R.failed = R.failed[:n0]
    for name in SENSE_NETS:
        net = full.get(name)
        if not net or not R.unrouted(net) or name in LEAVE_NETS:
            continue
        for boxes, gap, margin in SENSE_TIERS:
            saved = _guard_keep(R, boxes, fast_gap=gap, clear_nets=(net,))
            n0 = len(R.failed)
            try:
                ok = R.route_net(net, SENSE_W, layer_cost=SENSE_COST, max_pop=1500000, bbox_margin=margin)
            finally:
                _guard_restore(R, saved)
            print("router: sense line %s %s (%.2f mm from fast nets, %d boxes kept out, search margin %s)" % (
                name, "laid" if ok else "FAILED", gap, len(boxes), "%g mm" % margin if margin else "none"), flush=True)
            if not ok:
                for f_ in R.failed[n0:][:3]:
                    print("      why: %s" % f_[1][:160], flush=True)
                if net in R.region:
                    cls_, cells_ = R.region[net]
                    lays = {}
                    for st in cells_ or ():
                        L_, k_ = divmod(st, R.g.n)
                        x_, y_ = R.g.pos(k_)
                        b_ = lays.setdefault(L_, [1e9, 1e9, -1e9, -1e9, 0])
                        b_[:] = [min(b_[0], x_), min(b_[1], y_), max(b_[2], x_), max(b_[3], y_), b_[4] + 1]
                    print("      pocket: %s" % "  ".join("%s %d cells (%.1f,%.1f)-(%.1f,%.1f)" % (
                        RR.LAYERS[L_], b_[4], b_[0], b_[1], b_[2], b_[3]) for L_, b_ in sorted(lays.items())), flush=True)
            if ok:
                L = sum(math.hypot(R.items[i].seg[2][0] - R.items[i].seg[1][0], R.items[i].seg[2][1] - R.items[i].seg[1][1])
                        for i in R.by_net.get(net, []) if R.items[i].what == "track" and R.items[i].seg and R.items[i].routed)
                print("   %s: %.1f mm of track, %d vias" % (name, L, sum(1 for i in R.by_net.get(net, [])
                                                                       if R.items[i].what == "via" and R.items[i].routed)))
                break
            R.failed = R.failed[:n0]


# (net, from: [(ref, pin)] or "zone", to: likewise, widths, search margin mm, why).  A pin's end of a feed is the net's
# copper within FEED_NEAR mm of it (a 0.28 mm regulator pin holds no wide track's end: pwt found no start cell at all)
FEED_NEAR = 2.5
SECOND_FEEDS = [
    ("+2V5_CML", [("R496", "2")], "zone", (1.0, 0.8, 0.6, 0.4, 0.3), 6.0,
     "the shunt to the In2 stem: 0.2 mm B.Cu and In3 at 0.62 A"),
    ("ISNS_CML", [("U406", "9"), ("U406", "10")], [("R496", "1")], (0.8, 0.6, 0.4), 4.0, "U406's OUT to its shunt"),
    ("ISNS_PLL", [("U404", "9"), ("U404", "10")], [("R494", "1")], (0.8, 0.6, 0.4), 4.0, "U404's OUT to its shunt"),
    ("ISNS_RF", [("U405", "9"), ("U405", "10")], [("R495", "1")], (0.8, 0.6, 0.4), 4.0, "U405's OUT to its shunt"),
    ("+3V3_RF", [("R495", "2")], [("U104", "5"), ("U107", "5")], (0.6, 0.4, 0.3), 18.0,
     "toward the squarer, the buffer and the detector by the fanout, past bank B's box"),
    ("+3V3", "zone", [("U501", "4")], (0.4, 0.3), 18.0, "toward the op-amp and the pMCU (the 7 kHz PDN peaks)"),
    # (pw5) in place of pw4's planned trunks, in free cells after the import: the heater feed's second path, R497 to the
    # via cluster at the centre bridge (SRC's: F.Cu and In3 legs at 0.6/0.8 mm, single vias, 1.6 A), and +3V3's from R498
    # beside its 0.2 mm In2 run (0.71 A)
    ("+5V", [("R497", "2")], ("at", 32.4, _O.gy(23.2)), (1.0, 0.8, 0.6, 0.4, 0.3), 8.0, "R497 to the centre bridge's vias"),
    # each In3 leg's twin between its own end vias (a 0.4 mm twin of equal length takes a third of the current: the
    # 0.8 mm leg then carries 1.07 A, under its 1.21 A at 10 C)
    ("+5V", ("at", 33.7, 4.9), ("at", 32.5, 8.9), (0.8, 0.6, 0.4, 0.3), 3.0, "the first In3 leg's twin"),
    ("+5V", ("at", 32.2, 10.4), ("at", 27.7, _O.gy(18.6)), (0.8, 0.6, 0.4, 0.3), 3.0, "the second In3 leg's twin"),
    ("+3V3", [("R498", "2")], ("at", 52.0, _O.gy(13.9), 2.5), (1.0, 0.8, 0.6, 0.4), 8.0, "R498 into the right-hand In2 pour"),
    # (pw5b) on pw5: the In3 legs' vias at (33.7, 4.9), (32.5, 8.9), (32.2, 10.4) carried 1.035 A (rule (c): 1.0 A a via)
    # and the last two have no room for a second via beside them: a second feed past them takes the excess.  And
    # +2V5_CML's 0.2 mm In3 run (66.8, 15.4)-(70.2, 17.3) at 0.615 A (12.7 C, IPC), with no room to widen in place:
    # a twin between its two vias
    ("+5V", [("R497", "2")], ("at", 32.4, _O.gy(23.2)), (0.6, 0.4, 0.3), 8.0, "a second R497-to-bridge feed, past the legs' vias"),
    ("+2V5_CML", ("via", 66.8, _O.gy(15.4)), ("via", 70.7, _O.gy(16.8)), (0.4, 0.3, 0.25, 0.2), 3.0, "the 0.2 mm In3 run's twin"),
]


def _near_items(R, net, keys, reach):
    """The net's tracks, vias and pads within `reach` mm of the pads `keys` [(ref, pin)] (and the pads themselves)."""
    pts = [R.pads.xy[k] for k in keys if k in R.pads.xy]
    out = []
    for i in R.by_net.get(net, []):
        it = R.items[i]
        if it.what in ("dead", "zone"):
            continue
        if it.seg and it.seg[0] == "via":
            q = [(it.seg[1], it.seg[2])]
            d = min(math.hypot(x - a, y - b) for x, y in pts for a, b in q)
        elif it.seg:
            _L, a, b, _w = it.seg
            d = min(_pt_seg((x, y), a, b) for x, y in pts)
        elif "." in it.what and tuple(it.what.rsplit(".", 1)) in R.pads.xy:
            a, b = R.pads.xy[tuple(it.what.rsplit(".", 1))]
            d = min(math.hypot(x - a, y - b) for x, y in pts)
        else:
            continue
        if d <= reach:
            out.append(i)
    return out


def _near_point(R, net, xy, reach):
    """(pod power helper, pw5) the net's tracks and vias within `reach` mm of the point xy (board mm), zones too."""
    out = []
    for i in R.by_net.get(net, []):
        it = R.items[i]
        if it.what == "dead" or not it.seg:
            continue
        if it.seg[0] == "via":
            d = math.hypot(it.seg[1] - xy[0], it.seg[2] - xy[1])
        else:
            _L, a, b, _w = it.seg
            d = _pt_seg(xy, a, b)
        if d <= reach:
            out.append(i)
    return out


# (pw5d, Pod fix agent 6's geometry) slow nets' only ways that the power stage's added copper must leave open: S_RX_SEL's
# F.Cu run west from the J1.17 waypoint (y 21.05-21.15, x 30.5-33.6), which pw5 left free and pw5b's second +5V feed
# took.  (box, F.Cu margin, via margin): no F.Cu centre line within the first margin (a 1.0 mm track's edge and its
# clearance), no via within the second (its 0.45 mm pad and 0.15 mm)
KEEP_CORRIDORS = [((30.0, _O.gy(20.5), 34.0, _O.gy(21.8)), 0.65, 0.375)]
# and the route close4 laid for S_RX_SEL on pw5 (Pod fix agent 6's run, parity_gate_c4full_pw5): (router layer, points),
# its vias at the layer changes; no new copper's centre line within KEEP_PATH_TRACK of it on that layer (a 1.0 mm
# track's half width, 0.15 mm clearance, the line's own half width) and no new via within KEEP_PATH_VIA of it
KEEP_PATHS = [(0, [(36.12, _O.gy(21.17)), (34.3, _O.gy(21.17)), (33.6, _O.gy(21.15)), (33.5, _O.gy(21.05)), (32.35, _O.gy(21.05)), (30.1, _O.gy(18.8))]),
              (2, [(30.1, _O.gy(18.8)), (26.35, _O.gy(22.55)), (17.3, _O.gy(22.55))])]
KEEP_PATH_TRACK, KEEP_PATH_VIA = 0.75, 0.5


def _keep_corridors(R):
    for (x0, y0, x1, y1), mt, mv in KEEP_CORRIDORS:
        R.g.keepout(x0 - mt, y0 - mt, x1 + mt, y1 + mt, [0], via=False)
        R.g.keepout(x0 - mv, y0 - mv, x1 + mv, y1 + mv, [], via=True)
    g = R.g
    for L, pts in KEEP_PATHS:
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            for k in g.shape_cells(("seg", ax, ay, bx, by, KEEP_PATH_TRACK), 0.0):
                g.keep[L][k] = 1
            for k in g.shape_cells(("seg", ax, ay, bx, by, KEEP_PATH_VIA), 0.0):
                g.novia[k] = 1


def _hide_boxed(R, boxes, nets):
    """(pod power helper, pw5b) Take each track of `nets` (the ones R.fatten widens) that enters a box (board mm) out of
    its net's list in R.by_net, so R.fatten neither splits nor widens it (pw5 widened +2V5_CML, +3V3 and +3V3_RF runs
    in bank B, bank A and lane 1's box); _unhide_boxed puts the lists back in their order.  (pw5b hid every net's and
    appended them back: a later pass in list order then took a neighbour's width for one CLK_S1_P segment, 0.19 to
    0.2 mm, 0.146 mm from CLK_S1_N.)  Returns {net: (the list before, [hidden indices])}."""
    def inside(p):
        return any(b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3] for b in boxes)
    hid = {}
    for net in nets:
        ids = R.by_net.get(net, [])
        keep = []
        for i in ids:
            it = R.items[i]
            if it.what == "track" and it.seg:
                _L, a, b, _w = it.seg
                n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.25))
                if any(inside((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)) for k in range(n + 1)):
                    hid.setdefault(net, (list(ids), []))[1].append(i)
                    continue
            keep.append(i)
        if net in hid:
            R.by_net[net] = keep
    return hid


def _unhide_boxed(R, hid):
    for net, (before, ids) in hid.items():
        now = R.by_net.get(net, [])
        was, seen = set(before), set(now) | set(ids)
        R.by_net[net] = [i for i in before if i in seen] + [i for i in now if i not in was]


FEED_SNAP = os.environ.get("DRONECHIRP_FEED_SNAP") == "1"
FEED_SNAP_R = 0.10          # mm: a planned via this near a standing via of its net is the same via (FEED_SNAP)


def second_feeds(R, pads):
    """Each SECOND_FEEDS entry: a second path between those pieces of the net, at the first width that a search through
    free copper finds (route_between: nothing else moves), kept out of PROTECT_BOXES.  Returns how many were laid."""
    if not POWER_STAGE:
        return 0
    full = {n.split("/")[-1]: n for n in R.by_net}
    n_laid = 0
    for name, a, b, widths, margin, why in SECOND_FEEDS:
        net = full.get(name)
        if not net:
            continue

        def items(spec):
            if spec == "zone":
                return [i for i in R.by_net.get(net, []) if R.items[i].what == "zone"]
            if spec[0] == "via":                  # (pw5b) a via alone: a twin from it is a path its tracks don't share
                return [i for i in R.by_net.get(net, []) if R.items[i].what == "via" and R.items[i].seg
                        and math.hypot(R.items[i].seg[1] - spec[1], R.items[i].seg[2] - spec[2]) < 0.3]
            if spec[0] == "at":                   # (pw5) the net's copper at a point (a via and what touches it), or
                return _near_point(R, net, spec[1:3], spec[3] if len(spec) > 3 else 0.6)    # within a given reach
            return _near_items(R, net, spec, FEED_NEAR)
        ga, gb = items(a), items(b)
        if not ga or not gb:
            print("   SECOND FEED %s: no items (%s / %s)" % (name, a, b), flush=True)
            continue
        saved = _guard_keep(R, FEED_KEEP, clear_nets=(net,))
        laid = None
        t = time.time()
        try:
            for w in widths:
                if R.route_between(net, ga, gb, w, layer_cost=OUTER_PWR, max_pop=1500000, margin=margin):
                    laid = w
                    break
        finally:
            _guard_restore(R, saved)
        if laid:
            n_laid += 1
            print("router: second feed %s at %.2f mm (%s; %.0f s)" % (name, laid, why, time.time() - t), flush=True)
        else:
            print("router: second feed %s: no path at %s mm (%s; %.0f s)" % (name, "/".join("%.2f" % w for w in widths),
                                                                             why, time.time() - t), flush=True)
    return n_laid


PARTNER_KEEP = 0.9          # mm: the first leg of a pair keeps this far from each pad of the second (centre to pad cell)
PARTNER_NEAR = 1.0          # ... except a pad that has one of the first leg's own within this (side-by-side pins: their
#                             escapes are planned)


def _partner_guard(R, first, second, zone=None):
    """(2026-11-26, pod fix agent 2: in the final rework every pair's masked second leg was walled in at its own end pad,
    20-3300 steps, the first leg having passed in front of it.)  The first leg's zones while it is routed: its own
    (gen/routes.gnss_keepouts), and no track or via within PARTNER_KEEP of the second leg's pads, but for a pad
    PARTNER_NEAR from one of the first leg's own and the first leg's own pads' cells."""
    g = R.g
    keep0, novia0 = zone if zone else ({}, set())
    own_pads, own_cells = [], set()
    for i in R.by_net.get(first, []):
        it = R.items[i]
        if it.what != "dead" and "." in it.what and it.what not in ("track", "via"):
            ref, num = it.what.rsplit(".", 1)
            if (ref, num) in R.pads.xy:
                own_pads.append(R.pads.xy[(ref, num)])
            for L, cells in it.cells.items():
                own_cells.update(cells)
    guard = set()
    for i in R.by_net.get(second, []):
        it = R.items[i]
        if it.what == "dead" or "." not in it.what or it.what in ("track", "via"):
            continue
        ref, num = it.what.rsplit(".", 1)
        xy = R.pads.xy.get((ref, num))
        if xy is None or any(math.hypot(xy[0] - p[0], xy[1] - p[1]) < PARTNER_NEAR for p in own_pads):
            continue
        for L, cells in it.cells.items():
            cl = list(cells)
            for k in cl[::max(1, len(cl) // 24)]:
                x, y = g.pos(k)
                guard.update(g._disc(x, y, PARTNER_KEEP))
    guard -= own_cells
    keep = {L: set(keep0.get(L, set())) | guard for L in range(RR.NL)}
    return keep, set(novia0) | guard


def _leg_mismatch(R, p_net, n_net):
    """How far a pair's two legs part ways, in mm: the difference of their router copper on the outer layers, on the
    inner layers, and 1.5 mm a via of difference in their via counts."""
    def tally(net):
        o = i = v = 0.0
        for k in R.by_net.get(net, []):
            it = R.items[k]
            if it.what == "dead" or not it.seg or not it.routed:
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
    po, pi, pv = tally(p_net)
    no, ni, nv = tally(n_net)
    return abs(po - no) + abs(pi - ni) + 1.5 * abs(pv - nv)


def pair_mask(R, p_net, n_net, w, near=2.5, funnel=1.5):     # (2026-11-26: 1.5 / 1.0 until the final rework)
    """The states a pair's second leg may use: its first leg's hug band (pair_hug), every routing layer within `near`
    of its own items (its pads, its planned stubs and vias: where it breaks out to the band), and a funnel `funnel`
    wide from each of its pieces to the nearest point of the first leg's copper (the loopbacks' far ends stand 9 mm
    apart, at the flip-flop's two DC blocks: the second leg must leave the band to reach its own)."""
    g = R.g
    out = set(pair_hug(R, p_net, w))
    pts = []
    for i in R.by_net.get(p_net, []):
        it = R.items[i]
        if it.what != "dead" and it.seg:
            if it.seg[0] == "via":
                pts.append((it.seg[1], it.seg[2]))
            else:
                L, a, b, wp = it.seg
                n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.5))
                pts += [(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n) for t in range(n + 1)]
    for i in R.by_net.get(n_net, []):
        it = R.items[i]
        if it.what == "dead":
            continue
        for L, cells in it.cells.items():
            cl = list(cells)
            for k in cl[::max(1, len(cl) // 40)]:
                x, y = g.pos(k)
                for kk in g._disc(x, y, near):
                    for LL in range(RR.NL):
                        out.add(LL * g.n + kk)
            if pts and cl:                        # the funnel from this piece to the first leg
                x, y = g.pos(cl[len(cl) // 2])
                px, py = min(pts, key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2)
                for kk in g.shape_cells(("seg", x, y, px, py, 0.0), funnel):
                    for LL in range(RR.NL):
                        out.add(LL * g.n + kk)
    return out


def _spec_of(net, kind):
    """The full build's widths and search options for a net of this kind (autoroute's own take() calls), for a net
    the rework imported: so the repair may rip it up as a wall and route it again."""
    POP = 400000
    if net.split("/")[-1] in SENSE_NETS:
        return None                               # (pod power helper) a kelvin line keeps its guarded route
    if net.split("/")[-1] in [n for n in os.environ.get("DRONECHIRP_EARLY", "SPI_SCK").split(",") if n] or kind == "sig":
        return (SIG_W,), dict(layer_cost=BOT, bbox_margin=20.0 * SIG_POP, max_pop=int(3 * POP * SIG_POP))
    if kind == "rf":
        if net in IN2_FIRST:
            return (BB_W, SIG_W), dict(layer_cost=INNER, max_pop=POP)
        return (BB_W, SIG_W), dict(layer_cost=TOP, max_pop=POP)
    if kind == "bb":
        return (BB_W, SIG_W), dict(layer_cost=TOP, max_pop=POP)
    if kind == "heat":
        return (HEAT_W if net == "+5V" else HEAT_W_STRING), dict(layer_cost=HEAT_COST if HEAT_IN2 else BOT, max_pop=3 * POP)
    if kind == "pwr5":
        return (PWR5_W, PWR_W), dict(layer_cost=ANY, max_pop=3 * POP)
    if kind == "pwr":
        return (PWR_W, SIG_W), dict(layer_cost=ANY, max_pop=3 * POP)
    if kind in ("prec", "isns"):
        return (PREC_W if kind == "prec" else ISNS_W), dict(layer_cost=OUTER_PWR, max_pop=3 * POP)
    return None


def _pair_server(R, D, full):
    """DRONECHIRP_PAIR_SERVER=DIR (pod fix agent 3, 2026-11-26): wait at the pair pass for DIR/req_ID.json files
    ({"pairs": ["TX0_P", ...], "env": {...}}); for each, fork, reload gen/pairs.py, lay those pairs coupled on the board
    as it stands, save it as DIR/out_ID.kicad_pcb with the results in DIR/res_ID.json and the log in DIR/log_ID.txt.
    DIR/stop ends the run.  A trial costs seconds instead of the rework's 20 minutes to reach this point."""
    import glob, importlib, json
    os.makedirs(D, exist_ok=True)
    print("router: pair server waiting in %s" % D, flush=True)
    kids = {}                                     # pid -> request (DRONECHIRP_PAIR_SERVER_N trials at once, default 2)
    most = int(os.environ.get("DRONECHIRP_PAIR_SERVER_N", "2"))
    while True:
        for pid in list(kids):
            done, _st = os.waitpid(pid, os.WNOHANG)
            if done:
                req = kids.pop(pid)
                os.rename(req + ".taken", req + ".done")
                print("router: pair trial %s done" % os.path.basename(req)[4:-5], flush=True)
        if os.path.exists(os.path.join(D, "stop")):
            for pid in kids:
                os.waitpid(pid, 0)
            print("router: pair server stopped", flush=True)
            sys.exit(0)
        reqs = sorted(glob.glob(os.path.join(D, "req_*.json")))
        if not reqs or len(kids) >= most:
            time.sleep(1.0)
            continue
        req = reqs[0]
        rid = os.path.basename(req)[4:-5]
        os.rename(req, req + ".taken")
        pid = os.fork()
        if pid == 0:
            try:
                fd = os.open(os.path.join(D, "log_%s.txt" % rid), os.O_WRONLY | os.O_CREAT | os.O_TRUNC)
                os.dup2(fd, 1)
                os.dup2(fd, 2)
                q = json.load(open(req + ".taken"))
                for k, v in q.get("env", {}).items():
                    os.environ[k] = str(v)
                importlib.reload(PR)
                for k, v in q.get("set", {}).items():
                    setattr(PR, k, v)
                out = {}
                for p, n, layers, cost in ROUTE_PAIRS:
                    if p not in q.get("pairs", []) or p not in full or n not in full:
                        continue
                    P_, N_ = full[p], full[n]
                    R.rip(P_)
                    R.rip(N_)
                    t1 = time.time()
                    res = PR.route_coupled(R, P_, N_, layers=layers, layer_cost=cost, max_pop=q.get("pop", 1600000))
                    res["mismatch"] = _leg_mismatch(R, P_, N_)
                    if res["ok"]:
                        res["return_vias"] = grid_return_vias(R, P_) + grid_return_vias(R, N_)
                    res["secs"] = time.time() - t1
                    print("pair %s: %s" % (p, {k: v for k, v in res.items()}), flush=True)
                    out[p] = res
                if q.get("save", True):
                    R.board.Save(os.path.join(D, "out_%s.kicad_pcb" % rid))
                json.dump(out, open(os.path.join(D, "res_%s.json" % rid), "w"), indent=1, default=str)
            except BaseException:
                import traceback
                traceback.print_exc()
            finally:
                sys.stdout.flush()
                os._exit(0)
        kids[pid] = req


PAIR_RETRY = os.environ.get("DRONECHIRP_PAIR_RETRY", "1") == "1"
FINAL_RV_RIP = os.environ.get("DRONECHIRP_FINAL_RV_RIP", "1") == "1"
RETRY_MOST = int(os.environ.get("DRONECHIRP_RETRY_MOST", "5"))   # coupled pairs a failed pair's retry may rip, nearest first


def _pair_retry(R, P_, N_, layers, cost, pop, rip_ok, res, spec, pairs, full, reach=3.0):
    """A pair the coupled pass could not lay (Pod fix agent 4, 2026-11-26: fin8-fin11's RX1, whose J1 end RX0's coupled
    run had walled in): each coupled pair already laid with copper within `reach` of this pair's pads is ripped up,
    this pair laid coupled, then that one again; both kept if both are coupled, else that one put back as it was.
    Returns the result to use (res when no retry helped)."""
    pts = [R.pads.xy[k] for k in R.pads.xy if R.pads.net.get(k) in (P_, N_)]
    # (fin26-fin33: TX1 and RX0 could not both be laid coupled, whichever came first; the one walling the other in
    # lay more than `reach` from its pads.  So every coupled pair is a candidate, nearest first, RETRY_MOST of them)
    dist = {}
    for q in sorted(getattr(R, "coupled_nets", set())):
        if q in (P_, N_):
            continue
        best_d = 1e9
        for i in R.by_net.get(q, []):
            it = R.items[i]
            if not it.routed or not it.stamp or not it.seg:
                continue
            sg = it.seg
            for x, y in pts:
                d = math.hypot(sg[1] - x, sg[2] - y) if sg[0] == "via" else _pt_seg((x, y), sg[1], sg[2])
                best_d = min(best_d, d)
        dist[q] = best_d
    near = sorted(dist, key=lambda q: dist[q])
    done = set()
    tried_pairs = 0
    for q in near:
        if tried_pairs >= RETRY_MOST:
            break
        qp = q if q not in done else None
        partner = R.pair_partner.get(q)
        if not qp or not partner:
            continue
        done |= {q, partner}
        tried_pairs += 1
        QP, QN = (q, partner) if spec.get(q, (0, {}))[1].get("coupled") == partner else (partner, q)
        qrow = next(((lay, cst) for pp, nn, lay, cst in pairs if full.get(pp) == QP), (layers, cost))
        saved = {x: R.routed_copper(x) for x in (QP, QN)}
        R.rip(QP)
        R.rip(QN)
        r1 = PR.route_coupled(R, P_, N_, layers=layers, layer_cost=cost, max_pop=pop, rip_ok=rip_ok)
        r2 = PR.route_coupled(R, QP, QN, layers=qrow[0], layer_cost=qrow[1], max_pop=pop, rip_ok=rip_ok) \
            if r1["ok"] else {"ok": False}
        print("   pair %s/%s: retried with %s ripped up: %s; %s again: %s" % (
            P_.split("/")[-1], N_.split("/")[-1], QP.split("/")[-1], "coupled" if r1["ok"] else "not coupled",
            QP.split("/")[-1], "coupled" if r2["ok"] else "not coupled"), flush=True)
        if r1["ok"] and r2["ok"]:
            for x_ in (QP, QN):
                pair_return_vias(R, x_, rip_ok)
            r1["ripped"] = res.get("ripped", []) + r1.get("ripped", []) + r2.get("ripped", [])
            return r1
        for x_ in (P_, N_, QP, QN):
            R.rip(x_)
        for x_ in (QP, QN):
            R.restore(x_, saved[x_])
    return res


def autoroute(R, pads, rework=False):
    R.freeze_vias()
    kinds = {net: net_kind(pads, net) for net in R.by_net if not net.startswith("<")}
    spec, order = {}, []

    POP = 400000                                  # a routable connection takes far fewer steps; a walled-in one is found sooner
    locked = set()

    def take(net, widths, **kw):
        if net.split("/")[-1] in LEAVE_NETS:     # (pod power helper) laid by the post-pass
            return False
        if net in locked:                         # a pair's leg keeps its pair's spec (its layers, its partner) when a
            widths, kw = spec[net][0], dict(spec[net][1])     # later pass takes it up (round B: TX1 and RX1, left in
            if "hug_of" in kw:                    # pieces as pairs, were re-routed by the rf pass on every layer, In3
                kw["hug_free"] = True             # with them, and failed on the eps range)
        else:
            spec[net] = (widths, dict(kw))
        if net not in order:
            order.append(net)
        t = time.time()
        ok = route_power(R, net, widths, **kw)
        if is_fast(net) and net not in pair_nets:
            grid_return_vias(R, net)
        dt = time.time() - t
        if not ok or dt > 15:
            print("   %-32s %-4s %s  %.1f s" % (net.split("/")[-1][:32], kinds[net], "ok" if ok else "FAILED", dt), flush=True)
        return ok

    t0 = time.time()
    full = {n.split("/")[-1]: n for n in kinds}
    pair_nets = {full[x]: (p, x) for p, n, _, _ in ROUTE_PAIRS for x in (p, n) if p in full and n in full}
    if rework:
        # the imported nets: their kind's spec, so the repair may rip them up and route them again (gen/rework.py)
        for net in sorted(kinds):
            if R.unrouted(net) or net == "GND" or net in pair_nets:
                continue
            sp = _spec_of(net, kinds[net])
            if sp:
                spec[net] = sp
                order.append(net)
    # the differential pairs as pairs, before anything else is routed (ROUTE_PAIRS; DRONECHIRP_PAIR_FIRST=P,P names the
    # pairs, by P net, to take first: a trial of the order)
    lead = [x for x in os.environ.get("DRONECHIRP_PAIR_FIRST", "").split(",") if x]
    if os.environ.get("DRONECHIRP_PAIR_SERVER"):    # (a development loop: pair trials on this board, forked)
        _pair_server(R, os.environ["DRONECHIRP_PAIR_SERVER"], full)
    if rework:
        # (Pod fix agent 4: the imported fast nets' vias their ground vias now, before the pairs and the first pass take
        # the room; the router had laid them only for the nets it routed itself)
        # (fin13: none found room on the grid; so the imported nets' copper at the spot may be ripped, as the pairs'
        # soft walls are, and is routed again by the first pass)
        j1n = {R.pads.net.get(k) for k in R.pads.xy if k[0] == "J1"}
        soft0 = (lambda q: q in spec and q != "GND" and not is_rail(q) and q not in pair_nets and q not in j1n
                 and not is_fast(q))
        # (the coordinator, 2026-12-12) DRONECHIRP_RV_KEEP_PLANNED=1: a net with planned rows in rc3_slow.json is not
        # ripped for a return via. Off, the step ripped Net-(U201-R_N) on zt12b and Net-(U102-CPout) on 9f's g1, and the
        # first pass routed them from scratch, without their rows, and failed.
        if os.environ.get("DRONECHIRP_RV_KEEP_PLANNED") == "1" and os.path.exists(SLOW_FILE):
            import json as _json
            _planned = set(_json.load(open(SLOW_FILE)).get("nets", {}))
            _soft0 = soft0
            soft0 = (lambda q: _soft0(q) and q.split("/")[-1] not in _planned)
        nr0, rr0 = 0, []
        for x in sorted(kinds):
            if is_fast(x) and x not in pair_nets and not R.unrouted(x):
                a_, b_ = pair_return_vias(R, x, soft0)
                nr0 += a_
                rr0 += [q for q in b_ if q not in rr0]
        print("router: %d ground return vias beside the imported fast nets' vias (%d nets ripped up for them: %s)" % (
            nr0, len(rr0), " ".join(q.split("/")[-1] for q in rr0)), flush=True)
    R.pair_partner = {}
    locked.clear()
    for p, n, _, _ in ROUTE_PAIRS:
        if p in full and n in full:
            R.pair_partner[full[p]], R.pair_partner[full[n]] = full[n], full[p]
    for p, n, layers, cost in sorted(ROUTE_PAIRS, key=lambda q: lead.index(q[0]) if q[0] in lead else len(lead)):
        if p not in full or n not in full:
            continue
        P_, N_ = full[p], full[n]
        if not (R.unrouted(P_) or R.unrouted(N_)):
            if rework:                           # imported whole: rip-able as walls with its pair's spec
                spec[P_] = ((BB_W, SIG_W), dict(layers=layers, layer_cost=cost, max_pop=POP))
                spec[N_] = ((BB_W, SIG_W), dict(layers=layers, layer_cost=cost, max_pop=POP, hug_of=P_))
                order += [P_, N_]
            continue
        if COUPLED:
            R.rip(P_)
            R.rip(N_)
            t1 = time.time()
            # (the rework: the imported copper of other nets is a soft wall, ripped up where the pair crosses it and
            # routed again by the passes below; never a rail's, the ground's or another pair's)
            # (fin6: the S lines' escapes from J1, ripped for the lanes, were then shut in round J1: J1's own nets stay)
            j1_nets = {R.pads.net.get(k) for k in R.pads.xy if k[0] == "J1"}
            rip_ok = (lambda q: q in spec and q != "GND" and not is_rail(q) and q not in pair_nets and q not in j1_nets) \
                if rework else None
            res = PR.route_coupled(R, P_, N_, layers=layers, layer_cost=cost, max_pop=4 * POP, rip_ok=rip_ok)
            if rework and not res["ok"] and not res.get("total"):
                # (fin8: RX1's J1 end had 1-50 centre cells with J1's S lines hard; trial 19 laid it ripping a few: a
                # second try lets the pair rip J1's own nets too, never another pair's or a rail)
                print("   pair %s/%s: not coupled with J1's nets kept (%s); again ripping them" % (
                    p, n, res["why"][:120]), flush=True)
                rip_j1 = (lambda q: q in spec and q != "GND" and not is_rail(q) and q not in pair_nets)
                res2 = PR.route_coupled(R, P_, N_, layers=layers, layer_cost=cost, max_pop=4 * POP, rip_ok=rip_j1)
                res2["ripped"] = res.get("ripped", []) + [x for x in res2.get("ripped", []) if x not in
                                                          res.get("ripped", [])]
                res = res2
                if res["ok"]:
                    rip_ok = rip_j1                  # (and its ground vias may rip what the pair could)
            if rework and not res["ok"] and PAIR_RETRY:
                res = _pair_retry(R, P_, N_, layers, cost, 4 * POP, rip_ok, res, spec, ROUTE_PAIRS, full)
            if res.get("ripped"):
                print("   pair %s/%s: ripped up %s to lay it coupled" % (
                    p, n, " ".join(x.split("/")[-1] for x in res["ripped"])), flush=True)
            if res["ok"]:
                spec[P_] = ((BB_W, SIG_W), dict(layers=layers, layer_cost=cost, max_pop=POP, coupled=N_))
                spec[N_] = ((BB_W, SIG_W), dict(layers=layers, layer_cost=cost, max_pop=POP, hug_of=P_))
                order += [x for x in (P_, N_) if x not in order]
                R.coupled_nets = getattr(R, "coupled_nets", set()) | {P_, N_}
                # (fin8: the ground vias' room the coupled search had counted was soft copper: rip it up here)
                nr, rr = 0, []
                for x_ in (P_, N_):
                    a_, b_ = pair_return_vias(R, x_, rip_ok if rework else None)
                    nr += a_
                    rr += [q for q in b_ if q not in rr]
                if rr:
                    print("   pair %s/%s: ripped up %s for its ground return vias" % (
                        p, n, " ".join(x.split("/")[-1] for x in rr)), flush=True)
                print("   pair %s/%s: coupled, centreline %.1f mm, %d via pairs, fan-outs %s; legs' mismatch %.1f mm; "
                      "%d ground return vias (%.0f s)" % (p, n, res["centre"], res["vias"], " ".join(res["fan"]),
                                                          _leg_mismatch(R, P_, N_), nr, time.time() - t1), flush=True)
                continue
            print("   pair %s/%s: not coupled (%s, %.0f s); the legs one at a time" % (
                p, n, res["why"][:300], time.time() - t1), flush=True)
        # P first and N along it; if either is left in pieces (P's escape had walled N's pin in: TX1 at J1, the first
        # rework), both again the other way round; the better of the two stays
        # A pair whose legs part ways (the second leg could not follow its first and went its own way: loopback 1's
        # N on F.Cu alone against P's F.Cu, B.Cu and two vias, 45 ps) is tried the other way round too; the better
        # stays (fewer pieces, then the smaller mismatch of the legs' copper by layer class and vias)
        tries = []
        for a, b in ((P_, N_), (N_, P_)):
            R.rip(P_)
            R.rip(N_)                            # (both legs together: an N leg alone has no P to follow)
            n0 = len(R.failed)
            zk = getattr(R, "zone_keep", {})
            saved_zone = zk.get(a)
            zk[a] = _partner_guard(R, a, b, saved_zone)
            R.zone_keep = zk
            try:
                take(a, (BB_W, SIG_W), layers=layers, layer_cost=cost, max_pop=POP)
            finally:
                if saved_zone is None:
                    zk.pop(a, None)
                else:
                    zk[a] = saved_zone
            take(b, (BB_W, SIG_W), layers=layers, layer_cost=cost, max_pop=POP, hug_of=a, hug_free=True)
            spec[b][1].pop("hug_free", None)      # (the repair re-routes it held to its partner)
            left = R.unrouted(P_) + R.unrouted(N_)
            mis = _leg_mismatch(R, P_, N_)
            tries.append(((left, mis), a, b, R.routed_copper(P_), R.routed_copper(N_), R.failed[n0:]))
            if not left and mis < 2.0:
                break
            R.failed = R.failed[:n0]
        best = min(range(len(tries)), key=lambda i: tries[i][0])
        (left, mis), a, b, cp, cn, fl = tries[best]
        if best != len(tries) - 1:               # an earlier order was better: put it back
            R.rip(P_)
            R.rip(N_)
            R.restore(P_, cp)
            R.restore(N_, cn)
            spec[a] = ((BB_W, SIG_W), dict(layers=layers, layer_cost=cost, max_pop=POP))
            spec[b] = ((BB_W, SIG_W), dict(layers=layers, layer_cost=cost, max_pop=POP, hug_of=a))
        R.failed += fl
        # (a whole pair stays rip-able by the repair, but its second leg is then re-routed held to its first's
        # corridor or the attempt is undone: the second rework round's free re-route had sent lane 1's N leg 88 mm
        # round to free a pin for REFCLK)
        nr = grid_return_vias(R, P_) + grid_return_vias(R, N_)
        print("   pair %s/%s: %s (%s first, legs' mismatch %.1f mm); %d ground return vias" % (
            p, n, "whole" if not left else "IN PIECES", a.split("/")[-1], mis, nr), flush=True)
    locked.update(R.pair_partner)
    if os.environ.get("DRONECHIRP_STOP_AFTER_PAIRS"):    # (a trial of the pairs alone: the board as they left it)
        R.board.Save(os.environ["DRONECHIRP_STOP_AFTER_PAIRS"])
        print("router: stopped after the pairs -> %s" % os.environ["DRONECHIRP_STOP_AFTER_PAIRS"], flush=True)
        sys.exit(0)
    # nets routed whole before any short connection is joined (2026-11-25, DRONECHIRP_EARLY): SPI_SCK leaves the
    # attenuator U204's pin 17 between pins 16 and 18, whose own short hops (join_near) ran across its front; it was
    # walled in at that pin in most routes of three campaigns, even routed first among the signals, though alone on the
    # planned copper it routes whole
    for name in [n for n in os.environ.get("DRONECHIRP_EARLY", "SPI_SCK").split(",") if n]:
        net = next((n for n in kinds if n.split("/")[-1] == name), None)
        if net and R.unrouted(net):
            take(net, (SIG_W,), layer_cost=BOT, bbox_margin=20.0 * SIG_POP, max_pop=int(3 * 400000 * SIG_POP))
    if NEAR_REACH:
        nj, tried = join_near(R, kinds, NEAR_REACH)
        print("router: %d short connections joined first (of %d within %.1f mm)" % (nj, tried, NEAR_REACH), flush=True)
    rf = [n for n, k in kinds.items() if k == "rf" and R.unrouted(n)]
    POP = 400000                                  # a routable connection takes far fewer steps; a walled-in one is found sooner
    for net in rf:
        if net in IN2_FIRST:                     # the fanout's Q0, Q2: from their escape vias along In2 (revb_copper)
            take(net, (BB_W, SIG_W), layer_cost=INNER, max_pop=POP)
            continue
        # the LO pairs and the monitor stubs leave 0.5 mm QFN pads: 0.2 mm, on the top layer if it can
        n0 = len(R.failed)
        if R.route_net(net, BB_W, layers=(0,), allow_via=False, max_pop=POP):
            spec[net] = ((BB_W,), dict(layer_cost=TOP, max_pop=POP)); order.append(net)
            continue
        R.failed = R.failed[:n0]
        take(net, (BB_W, SIG_W), layer_cost=TOP, max_pop=POP)
    for net in [n for n, k in kinds.items() if k == "bb" and R.unrouted(n)]:
        take(net, (BB_W, SIG_W), layer_cost=TOP, max_pop=POP)
    def heat_and_rails():
        for net in [n for n, k in kinds.items() if k == "heat" and R.unrouted(n)]:
            take(net, ((HEAT_BUS_W_5V if net == "+5V" else HEAT_BUS_W) if net.split("/")[-1] in HEAT_BUS else HEAT_W)
                 if net == "+5V" or (
                REV.RC3 and net.split("/")[-1] in HEAT_BUS) else HEAT_W_STRING, layer_cost=HEAT_COST if HEAT_IN2 else BOT,
                 max_pop=3 * POP)
        for net in [n for n, k in kinds.items() if k == "pwr5" and R.unrouted(n)]:
            take(net, (PWR5_W, PWR_W), layer_cost=ANY, max_pop=3 * POP)
        for net in [n for n, k in kinds.items() if k in ("prec", "isns") and R.unrouted(n)]:
            take(net, PREC_W if kinds[net] == "prec" else ISNS_W, layer_cost=OUTER_PWR, max_pop=3 * POP)
        for net in [n for n, k in kinds.items() if k == "pwr" and R.unrouted(n)]:
            take(net, (PWR_W, SIG_W), layer_cost=ANY, max_pop=3 * POP)
    # the heater strings' links in the centre column first (2026-11-24): the drive resistors under the pMCU (R519-R521)
    # had their 0.4 A lines walled in by the slow signals routed before them, one or two of them in every route with the
    # signals first.  Their links in and out of the column go before any signal; the rest of the heaters after.
    # And a heater transistor's collector pin to its own tab (Q501's: the lane 1 mux's ground paddle vias stand between
    # them on B.Cu, and the signals had closed the way round: Net-(Q501-C) unjoined in most routes).
    if COLUMN_HEAT_FIRST:
        def in_col(key):
            return key in pads.xy and 30.0 <= pads.xy[key][0] <= 50.0
        # (and every heater link wholly in the centre column, end to end: R532's to R533, 40 mm up past the PLL, was
        # left unjoined in three seeds of eight)
        col = sorted(n for n, k in kinds.items() if k == "heat" and n != "+5V" and R.unrouted(n) and (any(
            in_col(key) and _O.gy(95.0) <= pads.xy[key][1] <= _O.gy(130.0) for key in pads.of.get(n, []))
            or all(in_col(key) for key in pads.of.get(n, []))
            or len({r for r, _ in pads.of.get(n, [])}) < len(pads.of.get(n, []))))
        for net in col:
            take(net, HEAT_W_STRING, layer_cost=HEAT_COST if HEAT_IN2 else BOT, max_pop=3 * POP)
    if not SIG_FIRST:
        heat_and_rails()
    if REV.RC3 and not rework:
        # (Pod layout agent 13) the lanes and the slow nets whose "stage" is "rails" (gen/rc3_lanes.json,
        # gen/rc3_slow.json): laid here, after the rails, so the rails find the room they had before those lanes were
        # planned (rt1: REFCLK's B.Cu column and P2C_CLK's In2 run walled in ISNS_PLL, ISNS_RF and R521's link); the
        # rails are seed-independent (the seed's jitter starts below), so a trial run here sees what every seed sees
        import lanes
        lanes.planned_lanes(R, pads, stage="rails")
        lay_slow(R, pads, stage="rails")
        if os.environ.get("DRONECHIRP_TRIAL") and os.environ.get("DRONECHIRP_TRIAL_AFTER_RAILS") == "1":
            left_ = sorted(n.split("/")[-1] for n, k in kinds.items()
                           if k in ("heat", "pwr5", "prec", "isns", "pwr") and R.unrouted(n))
            print("router: trial after the rails; rails in pieces: %s" % (", ".join(left_) or "none"), flush=True)
            trial(R, pads)
            R.board.Save(os.path.join(os.getcwd(), "trial_after_rails.kicad_pcb"))
            sys.exit(0)
    if os.environ.get("DRONECHIRP_STOP_AFTER_RAILS"):    # (RC3: the planned board with its rails whole, for the planned-
        left_ = sorted(n.split("/")[-1] for n, k in kinds.items()      # board gates: dc.py, pdn.py, cavity.py, heater_tj)
                       if k in ("heat", "pwr5", "prec", "isns", "pwr") and R.unrouted(n))
        ground_fills(R)                                  # (Pod layout agent 10) the GND fills and launch voids, as build()
        rf_voids(R, pads)                                # lays them after the route: the cavity and PDN gates need them
        R.board.Save(os.environ["DRONECHIRP_STOP_AFTER_RAILS"])
        print("router: stopped after the rails -> %s; rails in pieces: %s" % (
            os.environ["DRONECHIRP_STOP_AFTER_RAILS"], ", ".join(left_) or "none"), flush=True)
        if os.environ.get("DRONECHIRP_BANDUMP"):  # (agent 23: after the board is saved; unset, nothing here runs)
            ban_dump(R, os.environ["DRONECHIRP_BANDUMP"])
        sys.exit(0)
    # the SPI bus first (Response 14): shortest-first left the board-wide lines to the end, after the
    # synthesizers' clock pins were walled in (SPI_SCLK failed in four builds of five).  Routing the
    # synthesizers' latches and MUX lines first too (Response 15) only walled in three other nets.
    # (2026-11-25: the names were CostasLink's, SPI_SCLK and SPI_SDATA, so nothing went first on this board, and SPI_SCK
    # was walled in at the attenuator U204's pin 17 in most routes; G1_INJP, lane 1's injection, at C825 in every one.
    # DRONECHIRP_LEAD names them, in order: "" for none)
    first = tuple("/" + n for n in os.environ.get("DRONECHIRP_LEAD", "SPI_SCK,SPI_MOSI,G1_INJP").split(",") if n)
    # ROUTE_SEED perturbs the shortest-first order by up to 15 % a net (0: none).  The board is near what
    # the router can finish, and which nets get walled in moves with any small change; trying a few orders
    # side by side and keeping the seed that finishes is faster than nudging parts (Response 15)
    import random
    rng = random.Random(ROUTE_SEED)
    jitter = {n: (rng.uniform(0.85, 1.15) if ROUTE_SEED else 1.0) for n in sorted(kinds)}
    for net in sorted([n for n, k in kinds.items() if k == "sig" and R.unrouted(n)],
                      key=lambda n: (first.index("/" + n.split("/")[-1]) if n.endswith(first) else len(first),
                                     span(R, n) * jitter[n])):
        take(net, (SIG_W,), layer_cost=BOT, bbox_margin=20.0 * SIG_POP, max_pop=int(3 * POP * SIG_POP))
    if SIG_FIRST:
        heat_and_rails()
    if R.unrouted("GND"):
        R.route_net("GND", SIG_W, layers=(0,), allow_via=False, max_pop=60000)     # the fill reaches the rest
    def in_pieces():
        return sum(1 for n in R.by_net if not n.startswith("<") and R.unrouted(n))
    print("router: %d nets in %.0f s; %d in pieces before the repair" % (len(order), time.time() - t0, in_pieces()), flush=True)
    for net, why in R.failed:
        print("   FIRST PASS %s: %s" % (net.split("/")[-1], why[:120]), flush=True)
    g = R.g
    for net in sorted(R.region):                  # where each walled-in search was shut in, layer by layer
        if not R.unrouted(net):
            continue
        cls, cells = R.region[net]
        box = {}
        for st in cells or ():
            L, k = divmod(st, g.n)
            x, y = g.pos(k)
            b = box.setdefault(L, [1e9, 1e9, -1e9, -1e9, 0])
            b[0], b[1], b[2], b[3], b[4] = min(b[0], x), min(b[1], y), max(b[2], x), max(b[3], y), b[4] + 1
        print("   POCKET %s: %s" % (net.split("/")[-1], "  ".join("%s %d cells (%.1f,%.1f)-(%.1f,%.1f)" % (
            RR.LAYERS[L], b[4], b[0], b[1], b[2], b[3]) for L, b in sorted(box.items()))), flush=True)
    # (pod fix agent 3, 2026-11-26) a pin shut in a pocket of one layer (fin4/fin5: INJ1_N at C826, TP_FF_B at R139,
    # S_RX_SEL at U811, each a few hundred cells of F.Cu with no via spot the search could use): a via of its own at the
    # nearest spot one fits (Router.fanout, 2.5 mm reach, 0.15 mm stub), then the net again; kept only if it is whole
    # or in fewer pieces
    for net in sorted(R.region):
        if not R.unrouted(net) or net == "GND" or net not in spec or net in pair_nets:
            continue
        cls, cells = R.region[net]
        if not cells:
            continue
        layers_in = {st // g.n for st in cells}
        box = [1e9, 1e9, -1e9, -1e9]
        for st in cells:
            x, y = g.pos(st % g.n)
            box = [min(box[0], x), min(box[1], y), max(box[2], x), max(box[3], y)]
        pads_in = []
        for grp in R.groups(net):
            for i in grp:
                w = R.items[i].what
                if "." in w and w not in ("track", "via") and len(grp) <= 3:
                    xy = R.pads.xy.get(tuple(w.rsplit(".", 1)))
                    if xy and box[0] - 0.5 <= xy[0] <= box[2] + 0.5 and box[1] - 0.5 <= xy[1] <= box[3] + 0.5:
                        pads_in.append(w)
        if len(layers_in) != 1 or not pads_in:
            continue
        before = R.unrouted(net)
        n0 = len(R.items)
        made = R.fanout(net, pad_items=pads_in, reach=2.5, width=0.15)
        if made:
            widths, kw = spec[net]
            route_power(R, net, widths, **dict(kw))
        after = R.unrouted(net)
        if made and after >= before:
            for i in range(n0, len(R.items)):
                if R.items[i].net == net and R.items[i].routed and R.items[i].what != "dead":
                    R._kill(i)
        print("   POCKET ESCAPE %s: %s, %d via(s); %d -> %d pieces%s" % (
            net.split("/")[-1], " ".join(pads_in), made, before + 1, after + 1, "" if made and after < before else
            " (undone)" if made else ""), flush=True)
    if os.environ.get("DRONECHIRP_SNAPSHOT"):     # the board after the first pass, to look at what walled the failures in
        R.board.Save(os.environ["DRONECHIRP_SNAPSHOT"])
        print("router: snapshot after the first pass -> %s" % os.environ["DRONECHIRP_SNAPSHOT"], flush=True)
    repair(R, spec, order)
    if in_pieces():
        # a wider rip-up for what is left (Response 15): twelve walls, two levels down
        print("router: %d in pieces; the wider repair" % in_pieces(), flush=True)
        repair(R, spec, order, rounds=2, most=12, depth=2)
    # DRONECHIRP_REPAIR_MORE=n (2026-11-25, six layers): up to n more passes of the widest repair, each with twenty walls
    # three levels down, while one still joins something (a pass's rip-ups move the walls, so a net tried before may
    # find new ones); default none
    for _ in range(int(os.environ.get("DRONECHIRP_REPAIR_MORE", "0"))):
        before = in_pieces()
        if not before:
            break
        print("router: %d in pieces; a further repair" % before, flush=True)
        repair(R, spec, order, rounds=2, most=20, depth=3)
        if in_pieces() >= before:
            break
    R.failed = [f for f in R.failed if R.unrouted(f[0])]
    print("router: %d in pieces after the repair" % in_pieces(), flush=True)
    if NEGOTIATE and in_pieces():
        negotiate_step(R, spec, order, is_rail, is_fast)
        R.failed = [f for f in R.failed if R.unrouted(f[0])]
        print("router: %d in pieces after the negotiation" % in_pieces(), flush=True)
    # (everything is routed now, so a return via can no longer wall a pin in: no keep-off from other pads)
    nr = sum(grid_return_vias(R, n, pad_keep=0.0) for n in kinds if is_fast(n))
    print("router: %d more ground return vias beside the fast nets' vias" % nr, flush=True)
    if FINAL_RV_RIP:
        # (Pod fix agent 4, 2026-11-26, the coordinator's class (b): a fast via still with no ground via within reach
        # gets one where another net's router copper can be ripped and that net routed again whole; else undone)
        def reroute(nets_):
            for q in nets_:
                if q in spec:
                    take(q, spec[q][0], **spec[q][1])
            return all(not R.unrouted(q) for q in nets_)
        soft_f = (lambda q: q in spec and q != "GND" and not is_rail(q) and not is_fast(q)
                  and q not in R.pair_partner)
        nf, rf = 0, []
        for n_ in sorted(kinds):
            if is_fast(n_):
                a_, b_ = pair_return_vias(R, n_, soft_f, pad_keep=0.0, reroute=reroute)
                nf += a_
                rf += [q for q in b_ if q not in rf]
        print("router: %d ground return vias more where %d nets were ripped up and routed again (%s)" % (
            nf, len(rf), " ".join(q.split("/")[-1] for q in rf)), flush=True)
    nv = nt = 0
    for net in list(R.by_net):
        if net.startswith("<"):
            continue
        v, t = R.prune(net)
        nv += v; nt += t
    print("router: %d in pieces after the pruning" % in_pieces(), flush=True)
    rx_saved = _guard_keep(R, []) if POWER_STAGE else None              # (pw5d) S_RX_SEL's F.Cu way kept open
    if POWER_STAGE:
        _keep_corridors(R)
    second_feeds(R, pads)                         # (pod power helper) the rails' second feeds, searched at width
    wide = 0
    fine = set(fine_chips(pads))
    pins = [xy for (ref, num), xy in pads.xy.items() if ref in fine]
    # (pod power helper) the precision rails and ISNS runs widened down to 0.25 mm too: a 0.3 mm inner run carries
    # +2V5_CML's 0.62 A at 8 C (IPC-2152), where the freeze's 0.2 mm ran at 12.7 C and no 0.4 mm fitted
    PREC_FAT_ = PREC_FAT + ((0.3, 0.25) if POWER_STAGE else ())
    R5_ = (RAILS_5V_WIDE + RAILS_5V) if POWER_STAGE else RAILS_5V     # (pod power helper, pw5) up to 1.6 mm where free
    fat_nets = [n for n, k in kinds.items() if k in ("pwr5", "pwr", "prec", "isns") or n.split("/")[-1] == "+5V"]
    keep_boxes = list(FEED_KEEP)
    if REV.RC3:     # (RC3, Pod layout agent 12) not round the Kelvin taps' vias in U201.12/U301.12: widened to 0.8 mm,
        for u in ("U201", "U301"):              # pin 12's stub covered the tap's via (checks.py kelvin failed on c4)
            if (u, "12") in pads.xy:
                x_, y_ = pads.xy[(u, "12")]
                keep_boxes.append((x_ - 1.0, y_ - 1.0, x_ + 1.0, y_ + 1.0))
    hidden = _hide_boxed(R, keep_boxes, fat_nets) if POWER_STAGE else {}  # (pw5b) the protected regions' copper as it was
    for net, k in kinds.items():
        if net.split("/")[-1] == "+5V" and POWER_STAGE:
            wide += R.fatten(net, R5_, keep_narrow=pins)[0]
        elif k == "pwr5":
            wide += R.fatten(net, RAILS_5V, keep_narrow=pins)[0]
        elif k == "pwr":
            wide += R.fatten(net, RAILS_3V3, keep_narrow=pins)[0]
        elif k in ("prec", "isns"):
            wide += R.fatten(net, PREC_FAT_, keep_narrow=pins)[0]
        elif net == "+5V":                       # (2026-11-26: the 5 V feed at 1.94 A, S3)
            wide += R.fatten(net, RAILS_5V, keep_narrow=pins)[0]
    _unhide_boxed(R, hidden)
    # (pod power helper) every rail's layer changes, not only the 5 V feed's: MULTI_VIA_WANT vias a change, none added
    # inside the EM regions or bank A (FEED_KEEP)
    nm = sum(multi_vias(R, n, want=MULTI_VIA_WANT.get(n.split("/")[-1], MULTI_VIA), skip_boxes=FEED_KEEP)
             for n in kinds if n.split("/")[-1] in MULTI_VIA_WANT) if POWER_STAGE else \
        sum(multi_vias(R, n) for n in kinds if n.split("/")[-1] in MULTI_VIA_NETS)
    print("router: %d vias added beside the rails' layer changes (MULTI_VIA_WANT)" % nm, flush=True)
    if rx_saved is not None:
        _guard_restore(R, rx_saved)
    print("router: %d in pieces after the widening" % in_pieces(), flush=True)
    ns = 0
    for net in list(R.by_net):
        if not net.startswith("<") and net != "GND":
            ns += R.sweep(net)
    print("router: %d unused vias and %d loose tracks removed, %d rail tracks widened, %d loose ends swept; %d in pieces"
          % (nv, nt, wide, ns, in_pieces()), flush=True)


def join_near(R, kinds, reach):
    """Every connection of a signal net whose pads lie within `reach` of each other, shortest first,
    before any net is routed whole (Response 15).  A net is routed whole in the order of its span, so a
    board-wide net's 2 mm hop from a pin to its capacitor waited for the long nets, and they had fenced
    the pad in on the top and filled the layer underneath: VC's U112.7 to C156, the PI node's R126 to
    R127.  Each pair is searched only round itself; the top layer without a via first."""
    cands = []
    for net, k in kinds.items():
        if k not in ("sig", "bb") or not R.unrouted(net):
            continue
        pts = [(rp, xy) for g in R.groups(net) for rp, xy in R.pad_points(g).items()]
        for i, (a, pa) in enumerate(pts):
            for b, pb in pts[i + 1:]:
                d = math.hypot(pa[0] - pb[0], pa[1] - pb[1])
                if d <= reach:
                    cands.append((d, net, a, b))
    cands.sort()
    joined = 0
    for d, net, a, b in cands:
        groups = R.groups(net)
        ga = next((g for g in groups if a in R.pad_points(g)), None)
        gb = next((g for g in groups if b in R.pad_points(g)), None)
        if ga is None or gb is None or ga is gb:
            continue
        w = BB_W if kinds[net] == "bb" else SIG_W
        if R.route_between(net, ga, gb, w, layers=(0,), allow_via=False, max_pop=40000, margin=1.0) or \
                R.route_between(net, ga, gb, w, layer_cost=BOT, max_pop=80000, margin=2.0):
            joined += 1
    return joined, len(cands)


REPAIR_BUDGET = float(os.environ.get("DRONECHIRP_REPAIR_S", "5400"))   # each repair pass's wall-clock budget: the
# first rev B route spent six hours in its two passes and was killed before it saved anything (2026-11-24)


# (Pod layout agent 18, 2026-12-09) DRONECHIRP_NEGOTIATE=1: after the repair, the signal nets still in pieces and the
# signal nets whose router copper walls them are routed together by negotiation (gen/negotiate.py), at most NEG_MOST
# nets; kept only if fewer of them end in pieces.  Off by default (the recipes rebuild as they were)
NEGOTIATE = os.environ.get("DRONECHIRP_NEGOTIATE", "0") == "1"
NEG_MOST = int(os.environ.get("DRONECHIRP_NEG_MOST", "24"))


def negotiate_step(R, spec, order, is_rail, is_fast):
    import negotiate as NG
    keep_ = getattr(R, "coupled_nets", set())
    partner = getattr(R, "pair_partner", {})
    ok_ = lambda q: q in spec and q != "GND" and not is_rail(q) and not is_fast(q) and q not in partner \
        and q not in keep_
    bad = [n for n in order if R.unrouted(n) and ok_(n)]
    contend = list(bad)
    for n in bad:
        widths, kw = spec[n]
        R.region.pop(n, None)
        if route_power(R, n, widths, **kw):
            contend.remove(n)
            continue
        cls, region = R.region.get(n, (None, None))
        for w in (R.walls(n, cls, region) if region else []):
            if ok_(w) and w not in contend:
                contend.append(w)
    contend = contend[:NEG_MOST]
    print("router: negotiating %d nets (%d in pieces): %s" % (len(contend), sum(1 for n in contend if R.unrouted(n)),
          " ".join(n.split("/")[-1] for n in contend)), flush=True)
    NG.negotiate(R, contend, lambda n: route_power(R, n, spec[n][0], **spec[n][1]))


def repair(R, spec, order, rounds=2, most=6, depth=1):
    """Rip-up and reroute.  For each net still in pieces: route it again to see the
    pocket its search was walled into, take out the router's copper of the nets (`most`
    at most) that bound the pocket, route the walled-in net first and then those, in
    their first order; a net that ends in pieces then gets the same, `depth` levels
    down.  Kept if fewer of the nets touched end in pieces than before; otherwise every
    one of them gets its old copper back, exactly."""
    rank = {n: i for i, n in enumerate(order)}
    tried = set()

    def attempt(net, depth, saved, was):
        widths, kw = spec[net]
        R.region.pop(net, None)
        if route_power(R, net, widths, **kw):
            return [net]
        cls, region = R.region.get(net, (None, None))
        # (a pair laid coupled is not ripped for another net: re-laid in the repair it took minutes and could come back
        # as two legs; fin6, 2026-11-26)
        keep_ = getattr(R, "coupled_nets", set())
        walls = [n for n in R.walls(net, cls, region) if n in spec and n not in saved and n not in keep_][:most] \
            if region else []
        # a pair's leg goes with its partner (ROUTE_PAIRS: ripped and re-routed together, so they stay a pair)
        partner = getattr(R, "pair_partner", {})
        walls += [partner[n] for n in list(walls) + [net] if n in partner and partner[n] in spec
                  and partner[n] not in walls and partner[n] != net and partner[n] not in saved]
        if not walls or (net, tuple(walls)) in tried:
            return [net]
        tried.add((net, tuple(walls)))
        for n in walls:
            saved[n] = R.routed_copper(n)
            was[n] = R.unrouted(n) > 0
            R.rip(n)
        group = [net] + sorted(walls, key=lambda n: rank.get(n, len(rank)))
        if partner.get(net) in walls:            # the walled-in leg and its partner first, the leading leg (no hug_of)
            pair = sorted([net, partner[net]], key=lambda n: "hug_of" in spec[n][1])
            group = pair + [n for n in group if n not in pair]
        for n in group:
            widths, kw = spec[n]
            route_power(R, n, widths, **kw)
        touched = list(group)
        if depth > 0:
            for n in group:
                if R.unrouted(n):
                    touched += attempt(n, depth - 1, saved, was)
        return touched

    t_end = time.time() + REPAIR_BUDGET
    for rnd in range(rounds):
        fixed = 0
        for net in [n for n in order if R.unrouted(n)]:
            if not R.unrouted(net):
                continue
            if time.time() > t_end:
                print("   repair: out of its %.0f s budget (DRONECHIRP_REPAIR_S)" % REPAIR_BUDGET, flush=True)
                return
            t = time.time()
            saved, was = {net: R.routed_copper(net)}, {net: True}
            nfail = len(R.failed)
            attempt(net, depth, saved, was)
            before = sum(1 for n in saved if was[n])
            after = sum(1 for n in saved if R.unrouted(n))
            if after < before:
                fixed += before - after
                verdict = "kept"
            else:
                for n in saved:
                    R.rip(n)
                    R.restore(n, saved[n])
                R.failed = R.failed[:nfail]
                verdict = "undone"
            if len(saved) > 1:
                print("   repair %s: ripped %s; %d -> %d in pieces, %s (%.0f s)"
                      % (net.split("/")[-1], " ".join(n.split("/")[-1] for n in saved if n != net), before, after,
                         verdict, time.time() - t), flush=True)
        if not fixed:
            break


# ---------------------------------------------------------------------------------------------
# (the coordinator, 2026-12-10; DECISIONS.md, "in5_split stays a gate on the pod": a transceiver lane or a reference
# clock over a split is fixed) DRONECHIRP_SPLIT_COST=1: a fast net's (FAST_NAMES) step on In3 costs router.DEAR_MULT
# times its usual (gen/pairs.DEAR_SOFT soft cells in a coupled pair's centreline) where In2 above it is not ground: under
# a supply pour (IN2_POURS, IN2_EXTRA, grown SPLIT_GROW) and on the slots' bridges (the ground zones are cut there; only
# In1's ground crosses).  dry_zv93's TX1 ran 15 mm of In3 under +3V3 and crossed lane 1's bridge on In3 under
# +2V5_CML: six crossings no plane edit could clear without a jumper (tools/rc3/split_fix.py); RC2.1's TX1 kept to the
# centre column's ground and left In3 before the slot (0 crossings).  Off by default: what a run routed stays as it was.
SPLIT_COST = os.environ.get("DRONECHIRP_SPLIT_COST", "0") == "1"
SPLIT_GROW = 0.4


def split_dear(R):
    """R.g.dear = {router In3: the cells}; R.g.dear_fast(net): a fast net (FAST_NAMES).  Prints the cell count."""
    import pcbnew as _pn
    g = R.g
    d = bytearray(g.n)
    polys = list(IN2_POURS.values()) + [q for qs in IN2_EXTRA.values() for q in qs]
    for poly in polys:
        sp = _pn.SHAPE_POLY_SET()
        sp.NewOutline()
        for x, y in poly:
            sp.Append(int(x * 1e6), int(y * 1e6))
        sp.Inflate(int(SPLIT_GROW * 1e6), _pn.CORNER_STRATEGY_CHAMFER_ALL_CORNERS, int(0.05 * 1e6)) \
            if hasattr(_pn, "CORNER_STRATEGY_CHAMFER_ALL_CORNERS") else sp.Inflate(int(SPLIT_GROW * 1e6), 8)
        bb = sp.BBox()
        i0, j0 = g.cell(bb.GetX() / 1e6, bb.GetY() / 1e6)
        i1, j1 = g.cell(bb.GetRight() / 1e6, bb.GetBottom() / 1e6)
        for j in range(max(0, j0), min(g.ny - 1, j1) + 1):
            for i in range(max(0, i0), min(g.nx - 1, i1) + 1):
                k = j * g.nx + i
                if not d[k] and sp.Contains(_pn.VECTOR2I(int((i + g.i0) * RR.PITCH * 1e6), int(j * RR.PITCH * 1e6))):
                    d[k] = 1
    for y0, brs in ((_O.COLD_SLOT_Y, _O.COLD_BRIDGES), (_O.SMA_SLOT_Y, getattr(_O, "SMA_BRIDGES", []))):
        for x0, x1 in brs:
            i0, j0 = g.cell(x0, y0 - 0.5)
            i1, j1 = g.cell(x1, y0 + _O.SLOT_W + 0.5)
            for j in range(max(0, j0), min(g.ny - 1, j1) + 1):
                for i in range(max(0, i0), min(g.nx - 1, i1) + 1):
                    d[j * g.nx + i] = 1
    g.dear = {3: d}
    g.dear_fast = lambda net: net.split("/")[-1].startswith(FAST_NAMES)
    print("split cost: %d In3 cells (%.0f mm2) dear for the fast nets, x%.1f a step" % (
        sum(d), sum(d) * RR.PITCH ** 2, RR.DEAR_MULT), flush=True)


def build(board, fps, netinfo, P, B, planned_only=False, rework=None):
    """gen/board.py's copper stage: the router over the placed board, the planned copper, the router's nets,
    the fills and the launch voids.  Returns the Router."""
    R = RT.Router(board, P, B, PL.BOARD["w"], PL.BOARD["h"])
    R.load_pads()
    if SPLIT_COST:
        split_dear(R)
    pads = Pads(board, B)
    R.pads = pads
    out = plan_and_route(R, pads, planned_only=planned_only, rework=rework)
    ground_fills(R)
    rf_voids(R, pads)
    board.BuildConnectivity()
    R.summary = out
    return R
