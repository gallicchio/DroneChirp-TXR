"""Every differential pair's legs matched in delay, not length (2026-11-26; docs/SIMULATION_PLAN.md section 5, rule S2-4).

The measurement is sim/pair_skew.py's own, run on a saved copy of the board: each leg followed pin to pin through its
series parts with sim/net_path.py, each piece at its layer's eps_eff (sim/rf_lines.EEFF_OUTER on F.Cu and B.Cu,
EEFF_INNER on In2 and In3), each via's barrel at the inner figure.  So tune and the release gate (mfg/make_release.py
runs pair_skew --gate) are one measurement and cannot disagree.  Until 2026-11-26 tune matched lengths (a via counted as
its barrel), and only the clock pairs: LAYOUT.md's 0.00 mm TX clocks were 35 and 17 ps apart in delay (one leg on F.Cu,
the other on In2), and the four GTP lanes and the loopbacks were never in its list.

`report` prints every pair (pair_skew's table); `match` gives the leg that arrives first meanders on its own runs, on
the layer class its partner mostly uses where it can (a bump's added length is converted to delay at that layer's
eps_eff), until the pair is within its target (TARGET_PS on the fast pairs, a quarter of the limit on the slow ones),
then measures again, up to ROUNDS times.  Runs in KiCad's Python (gen/board.py's refill step, after the router); the
measurement runs in a Python with numpy (PY).  It touches no other net, so the route it follows is the same with it or
without it.
"""
import json, math, os, subprocess, sys, tempfile
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "sim"))
import rf_lines as RL                          # noqa: E402  (no numpy: the eps_eff figures only)
import board_info as BI                        # noqa: E402  (the board's name: pair_skew's pair list)

PY = os.environ.get("DRONECHIRP_PY", "/usr/bin/python3")
TARGET_PS = 1.5             # a fast pair's legs (the limit is 5.3 ps at 3.75 GHz or Gb/s; a 0.12 mm bump adds 1.5 ps)
SLOW_FRACTION = 0.25        # a slow pair (117-200 MHz, limit 100-171 ps): within a quarter of its limit
ROUNDS = 4
CLEAR = (0.2, 0.16)         # mm, a meander's copper from any other net's: 0.2 first, then just over the
                            # DIFF and Default classes' 0.15 where 0.2 leaves no room
AMP_MAX = 0.45              # mm, a meander bump's height
PARTNER_GAP = 0.14          # mm: a bump's foot from the pair's other leg (Pod fix agent 4, 2026-11-26: a coupled pair's
                            # legs are 0.151 mm apart, so with CLEAR every bump on one was refused: fin8's TX0 and CLK_Q0)
AMP_MIN = 0.12              # mm: at 0.11 or lower net_path joins a bump's corners as one point (ends within half a width)
PITCH = 0.75                # mm along the run a bump takes (its top 0.35, then the gap to the next)
MM = 1e6


def _short(net):
    return net.split("/")[-1]


LAST = {}                    # (RC3 lane match) pair_skew's whole JSON from the last measure(): "pairs" and "lanes"
# (agent 23f, 2026-12-16; the coordinator's DECISIONS 1bee113, item 2) DRONECHIRP_LANE_MID=1: the lane match aims the
# lanes' nominal data-minus-clock difference at the midpoint of its eps_eff corners, not at 0.  checks.py's lane_match
# gates the worst corner too (mismatch_range_ps), and two lanes that mix outer and inner copper differently spread
# unevenly round the nominal: s501 read -0.18 ps nominal and -5.19 / +3.87 ps at its worst corners (a FAIL against 5.0);
# aimed at the midpoint (+0.48 ps) the corners are +/-4.53.  measure() then also reads each lane's data-minus-clock at
# every corner (pair_skew._measure's per-corner means, in a second run of it: LAST["lane_corners"]).  Off (the default),
# nothing here changes: no second run, the same target and stop.
LANE_MID = os.environ.get("DRONECHIRP_LANE_MID", "") == "1"
# (pod agent 24, 2026-12-17; the coordinator's ruling on fr5n2 517's lane_match) DRONECHIRP_LANE_FINE=1, with LANE_MID:
# the smallest step lane_match could take was one equal-legs bump at AMP_MIN on F.Cu, 2 x 0.12 mm = about 1.42 ps, so a
# gap under that ping-ponged round the aim (fr5n2 517: +1.41 -> -0.07 -> +1.45 -> -0.03 ps against an aim of +0.52) and
# landed wherever the last step left it (worst corner 5.4 against 5.0, where the aim gives 4.9).  Under the flag, a gap
# under one such step, or one left by a step that crossed the aim, is closed by a pair of bumps planned from one measure:
# a bump on BOTH lanes' data pairs (each leg alike), on one outer layer, the lane to lengthen at AMP_MIN + gap / (2 ps/mm)
# and the other at AMP_MIN, so the lanes differ by the gap to the length measure's precision, their outer/inner mix is
# kept, and the clock pairs are not touched (_fine_pair).  Then LANE_MID_TOL is 0.05 ps (unless set) and the lane match
# has one more round to check it.  Off (the default): nothing here changes.
LANE_FINE = os.environ.get("DRONECHIRP_LANE_FINE", "") == "1"
LANE_MID_TOL = float(os.environ.get("DRONECHIRP_LANE_MID_TOL", "0.05" if LANE_FINE else "0.25"))   # ps: stop this near the midpoint
_CORNERS_PY = r"""
import json, os, sys
sys.path.insert(0, os.path.join(os.getcwd(), "sim"))
import pair_skew as P
rows, by = P._measure(sys.argv[1], board_name=sys.argv[2], out=lambda *a, **k: None)
cfg = P.LANES.get(sys.argv[2]) or {}
lanes = cfg.get("lanes") or []
out = []
if lanes and all(d in by and c in by for _, d, c in lanes):
    for k in sorted(by[lanes[0][1]][2]):
        out.append([k[0], k[1], [by[d][2][k] - by[c][2][k] for _, d, c in lanes]])
print(json.dumps(out))
"""


def measure(board, out=None):
    """pair_skew's rows for the board as it stands (saved to a scratch file first)."""
    d = tempfile.mkdtemp(prefix="tune_")
    pcb, js = os.path.join(d, "board.kicad_pcb"), os.path.join(d, "pair_skew.json")
    pcbnew.SaveBoard(pcb, board)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "LD_LIBRARY", "APPDIR", "APPIMAGE"))}
    r = subprocess.run([PY, os.path.join(ROOT, "sim", "pair_skew.py"), "--board", pcb, "--out", js,
                        "--name", BI.NAME], cwd=ROOT, env=env, capture_output=True, text=True)
    if not os.path.exists(js):
        raise SystemExit("tune: sim/pair_skew.py failed:\n" + r.stdout[-2000:] + r.stderr[-2000:])
    LAST.clear()
    LAST.update(json.load(open(js)))
    rows = LAST["pairs"]
    if LANE_MID and LAST.get("lanes"):
        rc = subprocess.run([PY, "-c", _CORNERS_PY, pcb, BI.NAME], cwd=ROOT, env=env, capture_output=True, text=True)
        try:
            LAST["lane_corners"] = json.loads(rc.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            LAST["lane_corners"] = []
            if out:
                out("   lane match: no corner delays (%s)" % (rc.stderr or rc.stdout)[-300:].replace("\n", " | "))
    if out:
        for line in r.stdout.splitlines():
            if not line.startswith("wrote"):
                out("   " + line)
    for f in os.listdir(d):
        os.remove(os.path.join(d, f))
    os.rmdir(d)
    return rows


def target(row):
    lim = row.get("limit_ps") or 5.3
    return TARGET_PS if lim <= 10 else SLOW_FRACTION * lim


def report(board, out=print):
    return measure(board, out)


def _mm(v):
    return pcbnew.FromMM(v)


GNSS_VICTIMS = ("JACK", "N1", "S0", "A0",     # P29 (gen/routes.gnss_keepouts): each lane's input, jack to first LNA
                "SM1", "SM2", "SP", "SU", "UB")   # (RC3 netlist revision 10) the splitter's arms and outputs
GNSS_LINE_KEEP, GNSS_JACK_KEEP = 3.0, 5.0      # mm: no meander on F/B within 3 mm of their copper, none within 5 mm of a jack
_GNSS = {}


def _gnss(board):
    """The GNSS inputs' copper as (a, b, half width) segments in mm (tracks; pads as their centre with half their
    larger side) and the jacks' centres: P29's keep-outs, which a meander must not enter either."""
    key = id(board)
    if key not in _GNSS:
        names = {"G%d_%s" % (l, v) for l in (0, 1) for v in GNSS_VICTIMS}
        segs = []
        for t in board.GetTracks():
            if t.GetClass() == "PCB_TRACK" and _short(t.GetNetname()) in names:
                segs.append(((t.GetStart().x / MM, t.GetStart().y / MM), (t.GetEnd().x / MM, t.GetEnd().y / MM),
                             t.GetWidth() / MM / 2))
        jacks = []
        for fp in board.GetFootprints():
            for p in fp.Pads():
                if _short(p.GetNetname()) in names:
                    c = p.GetPosition()
                    segs.append(((c.x / MM, c.y / MM), (c.x / MM, c.y / MM), max(p.GetSize().x, p.GetSize().y) / MM / 2))
            if fp.GetReference() in ("J701", "J801", "J703", "J803"):     # (J?03: revision 10's UBLOX jacks)
                jacks.append((fp.GetPosition().x / MM, fp.GetPosition().y / MM))
        _GNSS[key] = (segs, jacks)
    return _GNSS[key]


def _gnss_clear(board, layer, a, b, width):
    """A meander segment (VECTOR2I ends, width in nm) clear of P29's keep-outs?"""
    segs, jacks = _gnss(board)
    pts = [(a.x / MM, a.y / MM), (b.x / MM, b.y / MM), ((a.x + b.x) / 2 / MM, (a.y + b.y) / 2 / MM)]
    hw = width / MM / 2
    for p in pts:
        for j in jacks:
            if math.hypot(p[0] - j[0], p[1] - j[1]) < GNSS_JACK_KEEP + hw:
                return False
        if layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            for s0, s1, vh in segs:
                dx, dy = s1[0] - s0[0], s1[1] - s0[1]
                l2 = dx * dx + dy * dy
                u = 0.0 if l2 == 0 else max(0.0, min(1.0, ((p[0] - s0[0]) * dx + (p[1] - s0[1]) * dy) / l2))
                if math.hypot(s0[0] + u * dx - p[0], s0[1] + u * dy - p[1]) < GNSS_LINE_KEEP + hw + vh:
                    return False
    return True


class _Obstacles:
    """Every other net's copper on one layer (tracks, vias, pads), the board's edge and the track keep-outs there, in
    a 2 mm grid of buckets, for exact pcbnew collision tests."""

    def __init__(self, board, layer, nets, partner=()):
        self.layer = layer
        self.board = board
        self.partner = set(partner)               # the pair's other leg: kept PARTNER_GAP off, not `clearance`
        self.cells = {}
        self.rules = [z for z in board.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowTracks() and z.IsOnLayer(layer)]
        items = [t for t in board.GetTracks() if _short(t.GetNetname()) not in nets and t.IsOnLayer(layer)]
        items += [p for fp in board.GetFootprints() for p in fp.Pads()
                  if p.IsOnLayer(layer) and _short(p.GetNetname()) not in nets]
        self.edges = [d for d in board.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
        for it in items:
            bb = it.GetBoundingBox()
            for cx in range(int(bb.GetX() // 2000000), int(bb.GetRight() // 2000000) + 1):
                for cy in range(int(bb.GetY() // 2000000), int(bb.GetBottom() // 2000000) + 1):
                    self.cells.setdefault((cx, cy), []).append(it)

    def clear(self, segs, width, clearance):
        """segs [(VECTOR2I, VECTOR2I)] of one width: clear of every obstacle by `clearance` (mm)?"""
        cl = _mm(clearance)
        for a, b in segs:
            if not _gnss_clear(self.board, self.layer, a, b, width):
                return False                      # P29: off the GNSS inputs and jacks, as the router keeps the lines
            shp = pcbnew.SHAPE_SEGMENT(a, b, int(width))
            x0, x1 = sorted((a.x, b.x))
            y0, y1 = sorted((a.y, b.y))
            r = int(width / 2) + cl
            seen = set()
            for cx in range(int((x0 - r) // 2000000), int((x1 + r) // 2000000) + 1):
                for cy in range(int((y0 - r) // 2000000), int((y1 + r) // 2000000) + 1):
                    for it in self.cells.get((cx, cy), []):
                        if id(it) in seen:
                            continue
                        seen.add(id(it))
                        c_ = min(cl, _mm(PARTNER_GAP)) if _short(it.GetNetname()) in self.partner else cl
                        if shp.Collide(it.GetEffectiveShape(self.layer), c_):
                            return False
            for d in self.edges:
                if shp.Collide(d.GetEffectiveShape(), _mm(0.3)):
                    return False
            for z in self.rules:
                for p in (a, b, pcbnew.VECTOR2I((a.x + b.x) // 2, (a.y + b.y) // 2)):
                    if z.Outline().Contains(p):
                        return False
        return True


def _meander(board, net_tracks, layer_name, need, partner_nets, log, clear=0.2):
    """Bumps on the given leg's straight runs on `layer_name`, longest run first, until `need` mm is added.  Returns
    the length added."""
    layer = board.GetLayerID(layer_name)
    runs = sorted([t for t in net_tracks if t.GetClass() != "PCB_VIA" and t.GetLayer() == layer],
                  key=lambda t: -t.GetLength())
    obsts = {}                                     # per net: only the run's own net is not an obstacle (the leg's
    added = 0.0                                    # other net, past its DC block, is)
    for t in runs:
        own = _short(t.GetNetname())
        if own not in obsts:
            obsts[own] = _Obstacles(board, layer, {own}, partner_nets or ())
        obst = obsts[own]
        if need - added < 0.02:
            break
        s, e = t.GetStart(), t.GetEnd()
        L = t.GetLength() / MM
        if L < 0.65 + 0.6:
            continue
        ux, uy = (e.x - s.x) / (L * MM), (e.y - s.y) / (L * MM)
        w = t.GetWidth()
        pitch = PITCH if L >= 8 else 0.65             # a short run's bumps a little closer (0.3 mm of run between)
        top = 0.35
        nb = int((L - 0.6) // pitch)                  # bumps that fit, 0.3 mm of plain run kept at each end
        off0 = (L - nb * pitch) / 2 + (pitch - top) / 2
        pts = [s]
        kept, run_added = 0, 0.0
        # from the run's middle outward, so a few bumps stay off its ends (a chip's pins, its DC blocks)
        order = sorted(range(nb), key=lambda k: abs(k - (nb - 1) / 2.0))
        chosen = []
        for k in order:
            left = need - added
            if left < 0.02:
                break
            top_amp = max(AMP_MIN, min(AMP_MAX, left / 2.0))  # the last bump no lower than AMP_MIN
            amps = [top_amp] + [x for x in (0.35, 0.25, 0.2, AMP_MIN) if x < top_amp - 1e-9]
            base = off0 + k * pitch
            done = False
            for amp in amps:                          # as high as it needs, else lower where the room is
                for side in (1, -1):
                    nx, ny = -uy * side, ux * side
                    def P(d, h):
                        return pcbnew.VECTOR2I(int(s.x + (ux * d + nx * h) * MM), int(s.y + (uy * d + ny * h) * MM))
                    b0, b1, b2, b3 = P(base, 0), P(base, amp), P(base + top, amp), P(base + top, 0)
                    if obst.clear([(b0, b1), (b1, b2), (b2, b3)], w, clear):
                        chosen.append((base, [b0, b1, b2, b3]))
                        added += 2 * amp
                        run_added += 2 * amp
                        kept += 1
                        done = True
                        break
                if done:
                    break
        if not kept:
            continue
        for base, four in sorted(chosen, key=lambda c: c[0]):
            pts += four
        pts.append(e)
        net, lay = t.GetNet(), t.GetLayer()
        board.Remove(t)
        _KEEP.append(t)
        for a, b in zip(pts, pts[1:]):
            if a.x == b.x and a.y == b.y:
                continue
            nt = pcbnew.PCB_TRACK(board)
            nt.SetStart(a); nt.SetEnd(b); nt.SetWidth(w); nt.SetLayer(lay); nt.SetNet(net)
            board.Add(nt)
        log("      %s: %d bumps on a %.1f mm run of %s, +%.2f mm" % (layer_name, kept, L, _short(net.GetNetname()), run_added))
    return added


_KEEP = []                                          # removed tracks stay referenced (KiCad 10's SWIG: gen/tidy.py)


def _layer_order(row, short):
    """The layers to meander the short leg on: its partner's main layer class first (so the pair's copper stays in one
    class), then the short leg's own layers by length."""
    mine = row["p_layers" if short == "p" else "n_layers"]
    other = row["n_layers" if short == "p" else "p_layers"]
    outer = sum(v for k, v in other.items() if k in RL.OUTER_LAYERS) >= sum(v for k, v in other.items() if k not in RL.OUTER_LAYERS)
    own = sorted(mine, key=lambda k: -mine[k])
    first = [k for k in own if (k in RL.OUTER_LAYERS) == outer]
    return first + [k for k in own if k not in first]


def match(board, out=print):
    if __import__("rev").RC3:                     # (RC3_PLAN D6) the lane match first; then each pair's own legs below
        lane_match(board, out)
    """Each pair over its target: meanders on the leg that arrives first.  Returns [(pair, skew before, after)].
    The caller fills the zones after (the connectivity is rebuilt here, so the fill sees the new copper)."""
    rows = [r for r in measure(board) if "through" not in r and "error" not in r]
    first = {r["pair"]: r["skew_ps"] for r in rows}
    # a net on two pairs' legs (the flip-flops' outputs: the balun legs and the loopback taps) is not meandered: a bump
    # for one pair would unmatch the other
    count = {}
    for r in rows:
        for n in set(r["p_nets"] + r["n_nets"]):
            count[n] = count.get(n, 0) + 1
    shared = {n for n, c in count.items() if c > 1}
    for rnd in range(ROUNDS):
        todo = [r for r in rows if abs(r["skew_ps"]) > target(r)]
        if not todo:
            break
        tracks = {}
        for t in board.GetTracks():
            tracks.setdefault(_short(t.GetNetname()), []).append(t)
        for r in todo:
            short = "p" if r["skew_ps"] < 0 else "n"
            nets = [n for n in r[short + "_nets"] if n and n not in shared]
            need_ps = abs(r["skew_ps"])
            for clear in CLEAR:
                for lname in _layer_order(r, short):
                    if need_ps < 0.05:
                        break
                    ppm = RL.ps_per_mm(lname)
                    legs = [t for n in nets for t in tracks.get(n, [])]
                    other = "n" if short == "p" else "p"
                    got = _meander(board, legs, lname, need_ps / ppm, [n for n in r[other + "_nets"] if n], out,
                                   clear)
                    need_ps -= got * ppm
                    if got:
                        tracks = {}
                        for t in board.GetTracks():
                            tracks.setdefault(_short(t.GetNetname()), []).append(t)
            if need_ps >= 0.05:
                out("   %-48s %.1f ps still to add: no room for meanders on its leg" % (r["pair"], need_ps))
        board.BuildConnectivity()
        rows = [r for r in measure(board) if "through" not in r and "error" not in r]
    res = []
    for r in rows:
        if abs(first.get(r["pair"], 0)) > target(r) or abs(r["skew_ps"]) > target(r):
            out("   %-48s skew %+.1f -> %+.1f ps (target %.1f)" % (r["pair"], first.get(r["pair"], float("nan")),
                                                                    r["skew_ps"], target(r)))
        res.append((r["pair"], first.get(r["pair"]), r["skew_ps"]))
    return res


def _seg_mm(t):
    return ((t.GetStart().x / MM, t.GetStart().y / MM), (t.GetEnd().x / MM, t.GetEnd().y / MM))


# ---- the lane match (RC3 only: match() calls it under gen/rev.py's RC3; RC3_PLAN D6, item 2) ---------------------------
# Ported by RC3 lanes helper 2 (2026-12-01) from DroneChirp-ECP5's gen/tune.py (Layout agent 11; strategy review A,
# finding A1); the pod's _Obstacles has no list of the leg's own copper, so _stretch makes it (obst.own).
# sim/pair_skew.py's lane row: each transmit lane's data delay less its clock delay at its flip-flop must agree from
# lane to lane (5 ps), because one delay setting serves both flip-flops.  The lane that arrives early gets its DATA
# pair lengthened on an outer layer, as a pair: a trombone, both legs turning out together, running up, across and back
# at the pair's own gap, so the 0.20 / 0.15 pair stays a coupled 98 ohm line through it (bumps on single legs part the
# legs).  Both legs gain exactly the same length (each takes two inside and two outside corners, and every corner the
# same mitre), so the pair's own skew is untouched.  What a trombone cannot add (under about 0.9 mm, 5 ps) is left to
# match()'s bumps, laid equally on both legs.  Nothing here knows the placement: it finds the pair's straight coupled
# runs on the board as routed and tests every shape exactly, so it serves any floorplan.
LANE_TARGET_PS = float(os.environ.get("DRONECHIRP_LANE_TARGET", "1.5"))   # stop when the lanes agree within this
LANE_ROUNDS = 3
LANE_MATCH = os.environ.get("DRONECHIRP_LANE_MATCH", "1") == "1"
TROM_D = 1.2                 # mm: a trombone's two runs, centreline to centreline (0.65 mm between their nearest legs)
TROM_M = 0.15                # mm: each corner's 45 degree mitre
TROM_END = 1.0               # mm of the straight run kept clear at each of its ends
TROM_HMIN = 0.6              # mm: the shallowest trombone
TROM_HMAX = float(os.environ.get("DRONECHIRP_TROM_HMAX", "6.3"))   # (agent 23, placement 9f: the coordinator's ruling,
# 2026-12-10 23:09: 6.3 mm keeps TX0's trombone in its reserve F x 8.5-15, y 45-56.5 with TX1 v2: 10 mm reached x 5.12)
TROM_CLEAR = (0.3, 0.2)      # mm from other nets' copper: generous first (the fill needs 0.2 between), then the rule's
TROM_STEP = 0.25             # mm along the run between the positions tried
_SQ = 4 * (2 - math.sqrt(2)) * TROM_M        # what a trombone's four mitres take off each leg's 2 h
# (agent 23f, 2026-12-16; the coordinator's fr5m costing of TX0's west lobe on s511/s514) DRONECHIRP_TROM_RESERVE=1: a
# pair whose planned lane keeps a reserve on the trombone's layer (gen/rc3_lanes.json "reserve", with the variant rows
# gen/lanes.py takes: q501_9f, r10, pin) lays its trombones inside that reserve; the run's own band stays allowed.  Without
# it the search took the deepest spot on either side, and s511/s514's third TX0 trombone went west, out of the reserve,
# 4.52 mm deep against G0_BP's pad and toward the UBLOX branch (the east room was 3.4-4.1 mm: SH725's ground pad, the
# +3V3_RF via at (49.80, 71.00), R545-Pad2's via).  Off by default: as before.
TROM_RESERVE = os.environ.get("DRONECHIRP_TROM_RESERVE", "0") == "1"
_RES = {}


def _reserves(board):
    """{(short net, layer id): [(x0, y0, x1, y1) board mm]}: the planned lanes' reserves, both legs' nets."""
    key = id(board)
    if key in _RES:
        return _RES[key]
    out = {}
    _RES[key] = out
    try:
        if not __import__("rev").RC3:
            return out
        spec = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rc3_lanes.json")))
    except (ImportError, OSError, ValueError):
        return out
    import board_info as BI
    ox, oy = BI.ORIGIN                            # the table's frame: the board's top-left corner
    pads = {}
    for fp in board.GetFootprints():
        for p in fp.Pads():
            pads[(fp.GetReference(), p.GetNumber())] = (p.GetPosition().x / MM - ox, p.GetPosition().y / MM - oy)
    for k, on in (("q501_9f", pads.get(("Q501", "2"), (99.0, 0.0))[0] < 65.0), ("r10", ("J703", "1") in pads),
                  ("pin", os.environ.get("DRONECHIRP_LANE_PIN", "") == "1")):
        var = spec.get(k)
        if var and on:
            spec["lanes"] = [var.get(l["name"], l) for l in spec["lanes"]]
    lid = {0: pcbnew.F_Cu, 1: pcbnew.In2_Cu, 2: pcbnew.B_Cu, 3: pcbnew.In3_Cu}
    for lane in spec.get("lanes", []):
        for L, bxs in lane.get("reserve", {}).items():
            for nm in lane["pair"]:
                out.setdefault((_short(nm), lid[int(L)]), []).extend(
                    (x0 + ox, y0 + oy, x1 + ox, y1 + oy) for x0, y0, x1, y1 in bxs)
    return out


def _in_reserve(board, run, s0, side, h, layer):
    """TROM_RESERVE: every corner of the trombone inside the lane's reserve on `layer` (reached across to the run when it
    lies beside it), or on the run's own band (True when the pair has no reserve there)."""
    tp = run[0]
    boxes = _reserves(board).get((_short(tp.GetNetname()), layer))
    if not boxes:
        return True
    (ax, ay), _b = _seg_mm(tp)
    nx, ny = run[3]
    o_p = run[4]
    cx, cy = ax - o_p * nx, ay - o_p * ny         # the centreline at the P track's start
    r_ = abs(o_p) + 0.01
    grown = []                                    # (a reserve is drawn beside the run: reach it across to the legs)
    for x0, y0, x1, y1 in boxes:
        if abs(nx) > 0.99:
            x0, x1 = min(x0, cx - r_), max(x1, cx + r_)
        elif abs(ny) > 0.99:
            y0, y1 = min(y0, cy - r_), max(y1, cy + r_)
        grown.append((x0, y0, x1, y1))
    boxes = grown
    for t, o in ((tp, o_p), (run[1], -o_p)):
        segs, _ = _trom_segs(run, o, s0, side, h)
        for a, b in segs:
            for q in (a, b):
                x, y = q.x / MM, q.y / MM
                if any(x0 - 1e-3 <= x <= x1 + 1e-3 and y0 - 1e-3 <= y <= y1 + 1e-3 for x0, y0, x1, y1 in boxes):
                    continue
                if abs((x - cx) * nx + (y - cy) * ny) <= abs(o_p) + 0.01:
                    continue                      # on the run itself
                return False
    return True


def _coupled_runs(board, p_nets, n_nets, layer):
    """The pair's straight runs laid side by side on `layer`: [(P track, N track, u, n, o_p, s0, s1)]: the run's unit
    direction u, its left normal n, the P leg's offset from the centreline along n (the N leg's is its negative) and
    the span along u (from the P track's start) where both legs run, longest first."""
    by = {}
    for t in board.GetTracks():
        if t.GetClass() != "PCB_VIA" and t.GetLayer() == layer:
            by.setdefault(_short(t.GetNetname()), []).append(t)
    out = []
    for pn, nn in zip(p_nets, n_nets):
        for tp in by.get(pn, []):
            (ax, ay), (bx, by_) = _seg_mm(tp)
            L = math.hypot(bx - ax, by_ - ay)
            if L < TROM_D + 2 * TROM_END:
                continue
            ux, uy = (bx - ax) / L, (by_ - ay) / L
            nx, ny = -uy, ux
            for tn in by.get(nn, []):
                (cx, cy), (dx, dy) = _seg_mm(tn)
                Ln = math.hypot(dx - cx, dy - cy)
                if Ln < 1e-6 or abs((dx - cx) * uy - (dy - cy) * ux) / Ln > 1e-3:
                    continue                                     # not parallel
                off = (cx - ax) * nx + (cy - ay) * ny            # N's line from P's, along n
                pitch = (tp.GetWidth() + tn.GetWidth()) / 2 / MM + 0.151
                if abs(abs(off) - pitch) > 0.02:
                    continue                                     # not at the pair's gap
                sc, sd = sorted(((cx - ax) * ux + (cy - ay) * uy, (dx - ax) * ux + (dy - ay) * uy))
                s0, s1 = max(0.0, sc), min(L, sd)
                if s1 - s0 >= TROM_D + 2 * TROM_END + 0.1:
                    out.append((tp, tn, (ux, uy), (nx, ny), -off / 2.0, s0, s1))
    out.sort(key=lambda r: -(r[6] - r[5]))
    return out


def _trom_pts(o, s0, side, h):
    """One leg's trombone in run coordinates (s along the run, y across it from the centreline): the leg at offset o,
    the trombone starting at s0, on `side` (+1 left of the run, -1 right), h deep; mitred.  [(s, y)], run to run."""
    a, b = s0 - side * o, s0 + TROM_D + side * o
    y0, y1 = o, side * h + o
    m, sg = TROM_M, (1 if y1 > y0 else -1)
    return [(a - m, y0), (a, y0 + sg * m), (a, y1 - sg * m), (a + m, y1), (b - m, y1), (b, y1 - sg * m), (b, y0 + sg * m),
            (b + m, y0)]


def _trom_segs(run, leg_o, s0, side, h):
    """A leg's trombone as [(VECTOR2I, VECTOR2I)] on the board, and its points."""
    tp, tn, (ux, uy), (nx, ny), o_p, _, _ = run
    (ax, ay), _b = _seg_mm(tp)
    cx, cy = ax - nx * o_p, ay - ny * o_p                    # the centreline's point abreast of the P track's start
    pts = [pcbnew.VECTOR2I(int(round((cx + ux * s + nx * y) * MM)), int(round((cy + uy * s + ny * y) * MM)))
           for s, y in _trom_pts(leg_o, s0, side, h)]
    return list(zip(pts, pts[1:])), pts


def _trom_clear(board, obst, run, s0, side, h, clear, layer):
    if TROM_RESERVE and not _in_reserve(board, run, s0, side, h, layer):
        return False
    tp, tn = run[0], run[1]
    o_p = run[4]
    # (two wrappers of one track are not one Python object: the run's two tracks are told by their ends)
    k = lambda t: (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)
    runs2 = (k(tp), k(tn))
    mine = [it for it in obst.own if not (it.GetClass() == "PCB_TRACK" and k(it) in runs2)]
    for t, o in ((tp, o_p), (tn, -o_p)):
        segs, _ = _trom_segs(run, o, s0, side, h)
        if not obst.clear(segs, t.GetWidth(), clear):
            return False
        for a, b in segs:                                    # and off the pair's own copper elsewhere (a fold back)
            shp = pcbnew.SHAPE_SEGMENT(a, b, int(t.GetWidth()))
            if any(shp.Collide(it.GetEffectiveShape(layer), _mm(0.45)) for it in mine):
                return False
    return True


def _stretch(board, row, need_mm, layer_name, out):
    """Trombones on the pair's coupled runs on `layer_name` until each leg has gained need_mm (or no room is left).
    Returns the length added to each leg."""
    layer = board.GetLayerID(layer_name)
    nets = set(n for n in row["p_nets"] + row["n_nets"] if n)
    obst = _Obstacles(board, layer, nets)
    obst.own = [t for t in board.GetTracks() if _short(t.GetNetname()) in nets and t.IsOnLayer(layer)]
    obst.own += [p for fp in board.GetFootprints() for p in fp.Pads() if p.IsOnLayer(layer) and _short(p.GetNetname()) in nets]
    added = 0.0
    for run in _coupled_runs(board, row["p_nets"], row["n_nets"], layer):
        tp, tn, (ux, uy), (nx, ny), o_p, a0, a1 = run
        taken, chosen = [], []                               # (s0, s1) spans used on this run; (s0, side, h)
        while need_mm - added > 0.9 - 1e-6:                  # under that a trombone at TROM_HMIN adds too much
            want = min(TROM_HMAX, (need_mm - added + _SQ) / 2.0)
            best = None
            s = a0 + TROM_END
            while s <= a1 - TROM_END - TROM_D + 1e-9:
                if all(s + TROM_D + 1.0 <= q0 or s >= q1 + 1.0 for q0, q1 in taken):
                    for side in (1, -1):
                        for clear in TROM_CLEAR:
                            if best and best[0] >= want - 1e-6 and best[3] >= clear:
                                continue
                            if not _trom_clear(board, obst, run, s, side, TROM_HMIN, clear, layer):
                                continue
                            lo, hi = TROM_HMIN, want
                            if _trom_clear(board, obst, run, s, side, hi, clear, layer):
                                lo = hi
                            else:
                                for _ in range(7):           # the deepest that is clear, to about 0.07 mm
                                    mid = (lo + hi) / 2
                                    if _trom_clear(board, obst, run, s, side, mid, clear, layer):
                                        lo = mid
                                    else:
                                        hi = mid
                            if best is None or (lo, clear) > (best[0], best[3]):
                                best = (lo, s, side, clear)
                            break                            # the generous clearance held here: the tight one adds nothing
                s += TROM_STEP
            if best is None:
                break
            h, s0, side, clear = best
            chosen.append((s0, side, h))
            taken.append((s0, s0 + TROM_D))
            added += 2 * h - _SQ
            out("      %s: a trombone %.2f mm deep (+%.2f mm a leg, %.2f mm clear) on a %.1f mm coupled run of %s / %s" % (
                layer_name, h, 2 * h - _SQ, clear, a1 - a0, _short(tp.GetNetname()), _short(tn.GetNetname())))
        if not chosen:
            continue
        chosen.sort()
        for t, o in ((tp, o_p), (tn, -o_p)):
            s_, e_ = t.GetStart(), t.GetEnd()
            (ax, ay), _b = _seg_mm(tp)
            fwd = ((s_.x - e_.x) * ux + (s_.y - e_.y) * uy) < 0      # does this track run along u?
            pts = [s_ if fwd else e_]
            for s0, side, h in chosen:
                pts += _trom_segs(run, o, s0, side, h)[1]
            pts.append(e_ if fwd else s_)
            net, lay, w = t.GetNet(), t.GetLayer(), t.GetWidth()
            board.Remove(t)
            _KEEP.append(t)
            for a, b in zip(pts, pts[1:]):
                if a.x == b.x and a.y == b.y:
                    continue
                nt = pcbnew.PCB_TRACK(board)
                nt.SetStart(a); nt.SetEnd(b); nt.SetWidth(w); nt.SetLayer(lay); nt.SetNet(net)
                board.Add(nt)
                obst.own.append(nt)
        if need_mm - added <= 0.9 - 1e-6:
            break
    return added


def _bump_once(board, nets, layer_name, amp, partner_nets):
    """(DRONECHIRP_LANE_FINE) one bump exactly `amp` high on one of the leg's runs on `layer_name` (the leg's nets),
    _meander's shape and tests (longest run first, then the bump positions from the run's middle outward, either side,
    CLEAR's clearances in turn), ties broken by position, not by the board's item order.  Returns (the run it replaced,
    its new tracks), or None where no bump of that height fits."""
    layer = board.GetLayerID(layer_name)
    runs = sorted([t for t in board.GetTracks() if t.GetClass() != "PCB_VIA" and t.GetLayer() == layer
                   and _short(t.GetNetname()) in nets],
                  key=lambda t: (-t.GetLength(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y))
    for clear in CLEAR:
        obsts = {}
        for t in runs:
            own = _short(t.GetNetname())
            if own not in obsts:
                obsts[own] = _Obstacles(board, layer, {own}, partner_nets)
            obst = obsts[own]
            s, e = t.GetStart(), t.GetEnd()
            L = t.GetLength() / MM
            if L < 0.65 + 0.6:
                continue
            ux, uy = (e.x - s.x) / (L * MM), (e.y - s.y) / (L * MM)
            w = t.GetWidth()
            pitch = PITCH if L >= 8 else 0.65
            top = 0.35
            nb = int((L - 0.6) // pitch)
            off0 = (L - nb * pitch) / 2 + (pitch - top) / 2
            for k in sorted(range(nb), key=lambda k: (abs(k - (nb - 1) / 2.0), k)):
                base = off0 + k * pitch
                for side in (1, -1):
                    nx, ny = -uy * side, ux * side
                    def P(d, h):
                        return pcbnew.VECTOR2I(int(s.x + (ux * d + nx * h) * MM), int(s.y + (uy * d + ny * h) * MM))
                    b0, b1, b2, b3 = P(base, 0), P(base, amp), P(base + top, amp), P(base + top, 0)
                    if not obst.clear([(b0, b1), (b1, b2), (b2, b3)], w, clear):
                        continue
                    net, lay = t.GetNet(), t.GetLayer()
                    board.Remove(t)
                    _KEEP.append(t)
                    new = []
                    pts = [s, b0, b1, b2, b3, e]
                    for a, b in zip(pts, pts[1:]):
                        if a.x == b.x and a.y == b.y:
                            continue
                        nt = pcbnew.PCB_TRACK(board)
                        nt.SetStart(a); nt.SetEnd(b); nt.SetWidth(w); nt.SetLayer(lay); nt.SetNet(net)
                        board.Add(nt)
                        new.append(nt)
                    return t, new, L, clear
    return None


def _fine_pair(board, L, gap, out):
    """(DRONECHIRP_LANE_FINE) the lanes' gap (ps, lane 0 - lane 1 to add) closed by one bump on each leg of BOTH lanes'
    data pairs, all on one outer layer: the lane to lengthen at AMP_MIN + |gap| / (2 ps/mm), the other at AMP_MIN.
    Planned from one measure; the clock pairs untouched.  True when all four went in (else none is left on the board)."""
    up, dn = (L["lanes"][0], L["lanes"][1]) if gap > 0 else (L["lanes"][1], L["lanes"][0])
    rows = {r["pair"]: r for r in LAST["pairs"] if "error" not in r}
    ru, rd = rows.get(up["data"]), rows.get(dn["data"])
    if ru is None or rd is None:
        out("   lane match (fine): %s was not followed" % (up["data"] if ru is None else dn["data"]))
        return False
    ou = {k: v for k, v in ru["p_layers"].items() if k in RL.OUTER_LAYERS}
    od = {k: v for k, v in rd["p_layers"].items() if k in RL.OUTER_LAYERS}
    layers = sorted(set(ou) & set(od), key=lambda k: (-(ou[k] + od[k]), k)) or ["F.Cu"]
    for lname in layers:
        ppm = RL.ps_per_mm(lname)
        a_up = AMP_MIN + abs(gap) / (2 * ppm)
        if a_up > AMP_MAX:
            out("   lane match (fine): %.2f ps needs a %.3f mm bump, over AMP_MAX" % (abs(gap), a_up))
            return False
        done, ok = [], True
        for row, amp in ((ru, a_up), (rd, AMP_MIN)):
            both = [n for n in row["p_nets"] + row["n_nets"] if n]
            for leg in ("p_nets", "n_nets"):
                r = _bump_once(board, set(n for n in row[leg] if n), lname, amp, both)
                if r is None:
                    ok = False
                    break
                done.append((row["pair"], leg, amp) + r)
            if not ok:
                break
        if ok:
            for pair, leg, amp, _t, _new, run, clear in done:
                out("      %s: a %.3f mm bump on a %.1f mm run of %s's %s leg (+%.3f mm, %.2f mm clear)" % (
                    lname, amp, run, pair.split(" (")[0], leg[0].upper(), 2 * amp, clear))
            out("   lane match (fine): %s +%.3f mm a leg, %s +%.3f mm a leg on %s: %+.2f ps between them" % (
                up["lane"], 2 * a_up, dn["lane"], 2 * AMP_MIN, lname, (2 * a_up - 2 * AMP_MIN) * ppm))
            return True
        for _p, _l, _a, t, new, _r, _c in reversed(done):          # all four or none
            for nt in new:
                board.Remove(nt)
                _KEEP.append(nt)
            board.Add(t)
        out("   lane match (fine): no room for the four bumps on %s" % lname)
    return False


# ---- (DRONECHIRP_LANE_IN2_MM; pod agent 24, 2026-12-17: the coordinator's T2, from agent 23f's study of the lanes'
# layer mix, build/rc3/a23/lanemix/README_lanemix.txt) -------------------------------------------------------------------
# The lane that carries the trombone runs much more outer copper than the other (n2s517: TX0 +16 mm outer, -12 mm inner),
# and outer and inner eps_eff part at the corners, so the lanes' corner spread round the nominal is that mix.  With the
# flag (mm a leg) part of the lane length goes onto that pair's own In2 run as coupled stripline bumps instead.  First
# the pair's trombones on its outer layers are recognised (each leg leaves a straight, at least TROM_HMIN deep, and
# comes back onto its line; P's and N's paired) and taken out, each leg's straight restored.  Then the bumps go in: both
# legs turning out together at the pair's gap, a 1.0 mm top on the centreline (the legs' 0.7 and 1.3), square corners,
# so each leg gains 2a a bump; a up to 1.0 mm, 1.0 mm between neighbouring tops; clear of every other net's In2 copper by
# 0.15 (tracks, vias with the ground fences, pads; the bump's inside swept too), of the layer's other pours' fill by
# 0.35 (the DIFF pair-to-pour rule), of the pair's own copper elsewhere by 0.25; each on the side with the least other-net
# In3 copper under it.  Then lane_match's rounds lay what the aim still needs.  All or nothing: an excursion unpaired,
# the legs' removed lengths apart, a restored straight not clear, or room under IN2_FLOOR mm a leg leaves the board as
# it was (and says why).  Unset or 0: nothing here runs.
LANE_IN2_MM = float(os.environ.get("DRONECHIRP_LANE_IN2_MM", "") or 0)
IN2_FLOOR = 2.5              # mm a leg: less room than this and nothing is changed (half-spread 4.0 on n2s517)
IN2_LAYER = "In2.Cu"
IN2_D = 1.0                  # mm: a bump's top, centreline to centreline
IN2_GAP = 1.0                # mm between neighbouring bumps' tops (centreline): the legs' own runs 0.55 apart (3.7 w)
IN2_AMIN, IN2_AMAX = 0.3, 1.0
IN2_END = 0.3                # mm of the coupled run left plain at each end (0.7 mm or more from a via at a 45 degree stub)
IN2_CLEAR, IN2_POUR, IN2_OWN = 0.15, 0.35, 0.25
_IN2_RAN = []


def _leg_chains(board, net, layer):
    """The leg's tracks on `layer` as chains: [(points [(x, y) nm], tracks)], split where other than two tracks meet."""
    ts = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetLayer() == layer
          and _short(t.GetNetname()) == net]
    adj = {}
    for k, t in enumerate(ts):
        a, b = (t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)
        if a != b:
            adj.setdefault(a, []).append((b, k))
            adj.setdefault(b, []).append((a, k))
    used, chains = set(), []
    for s in sorted(p for p, e in adj.items() if len(e) != 2):
        for nb, k in sorted(adj[s]):
            if k in used:
                continue
            pts, trs, cur = [s, nb], [ts[k]], nb
            used.add(k)
            while len(adj[cur]) == 2:
                nxt = [(p, j) for p, j in adj[cur] if j not in used]
                if not nxt:
                    break
                p, j = nxt[0]
                used.add(j)
                pts.append(p)
                trs.append(ts[j])
                cur = p
            chains.append((pts, trs))
    return chains


def _excursions(pts):
    """Where a chain leaves a straight and comes back onto its line further along, on one side all the way:
    [(i, j, side, depth mm, u, n)]: pts[i] the leaving point, pts[j] the return, depth the farthest point off the line."""
    out, i, n = [], 1, len(pts) - 1
    while i < n:
        (ax, ay), (bx, by) = pts[i - 1], pts[i]
        L = math.hypot(bx - ax, by - ay)
        u, nv = ((bx - ax) / L, (by - ay) / L), (-(by - ay) / L, (bx - ax) / L)
        off = lambda p: ((p[0] - ax) * nv[0] + (p[1] - ay) * nv[1]) / MM
        along = lambda p: ((p[0] - ax) * u[0] + (p[1] - ay) * u[1]) / MM
        if abs(off(pts[i + 1])) > 0.002:
            j = next((k for k in range(i + 2, n + 1) if abs(off(pts[k])) <= 0.002), None)
            if j is not None:
                mid = [off(p) for p in pts[i + 1:j]]
                if ((all(v > 0.002 for v in mid) or all(v < -0.002 for v in mid)) and along(pts[j]) > along(pts[i]) + 0.01
                        and (j == n or (abs(off(pts[j + 1])) <= 0.002 and along(pts[j + 1]) > along(pts[j])))):
                    out.append((i, j, 1 if mid[0] > 0 else -1, max(abs(v) for v in mid), u, nv))
                    i = j + 1
                    continue
        i += 1
    return out


def _trombones(board, row):
    """The pair's trombones on its outer layers, as edits: ([(layer, removed tracks, new (a, b, width) segments)], the
    length each leg loses {"p": mm, "n": mm}, the count, problems [str])."""
    edits, lost, count, probs = [], {"p": 0.0, "n": 0.0}, 0, []
    for lname in sorted(RL.OUTER_LAYERS):
        layer = board.GetLayerID(lname)
        nets = set(n for n in row["p_nets"] + row["n_nets"] if n)
        obst = _Obstacles(board, layer, nets)
        for pn, nn in zip(row["p_nets"], row["n_nets"]):
            deep = {}
            for leg, net in (("p", pn), ("n", nn)):
                deep[leg] = []
                for pts, trs in _leg_chains(board, net, layer):
                    for e in _excursions(pts):
                        if e[3] >= TROM_HMIN - 0.01:
                            deep[leg].append((pts, trs, e))
            if not deep["p"] and not deep["n"]:
                continue
            # P's and N's excursions pair up: the same side, at the pair's gap, overlapping along the run
            pairs, left = [], list(deep["n"])
            for pts, trs, e in deep["p"]:
                i, j, side, _d, u, nv = e
                a, b = pts[i], pts[j]
                sp = (0.0, ((b[0] - a[0]) * u[0] + (b[1] - a[1]) * u[1]) / MM)
                hit = None
                for q in left:
                    qp, qe = q[0], q[2]
                    c, d = qp[qe[0]], qp[qe[1]]
                    gap = abs((c[0] - a[0]) * nv[0] + (c[1] - a[1]) * nv[1]) / MM
                    sq = sorted(((c[0] - a[0]) * u[0] + (c[1] - a[1]) * u[1], (d[0] - a[0]) * u[0] + (d[1] - a[1]) * u[1]))
                    same = side * (qe[5][0] * nv[0] + qe[5][1] * nv[1]) * qe[2] > 0.99
                    if same and gap < 0.6 and sq[0] / MM < sp[1] and sq[1] / MM > sp[0]:
                        hit = q
                        break
                if hit is None:
                    probs.append("%s %s: %s's excursion at (%.2f, %.2f) has no partner on %s" % (
                        lname, _short(pn), _short(pn), a[0] / MM, a[1] / MM, _short(nn)))
                    continue
                left.remove(hit)
                pairs.append(((pts, trs, e), hit))
            for q in left:
                c = q[0][q[2][0]]
                probs.append("%s %s: %s's excursion at (%.2f, %.2f) has no partner on %s" % (
                    lname, _short(nn), _short(nn), c[0] / MM, c[1] / MM, _short(pn)))
            # each leg's chain rebuilt: the excursions' points dropped (their leaving and return points too, so the
            # straight is one track again), the run joined straight
            for leg, items in (("p", [x[0] for x in pairs]), ("n", [x[1] for x in pairs])):
                by = {}
                for pts, trs, e in items:
                    by.setdefault(id(trs[0]), (pts, trs, []))[2].append(e)
                for pts, trs, es in by.values():
                    n = len(pts) - 1
                    drop = set()
                    for i, j, *_r in es:
                        drop |= set(range(i, j + 1 if j < n else j))
                    widths = set(trs[k].GetWidth() for k in range(len(trs)) if k in drop or k + 1 in drop)
                    if len(widths) != 1:
                        probs.append("%s %s: the trombone's tracks are not one width" % (lname, _short(trs[0].GetNetname())))
                        continue
                    w = widths.pop()
                    gone = [trs[k] for k in range(len(trs)) if k in drop or k + 1 in drop]
                    keep = [k for k in range(n + 1) if k not in drop]
                    new = [(pcbnew.VECTOR2I(*pts[x]), pcbnew.VECTOR2I(*pts[y]), w) for x, y in zip(keep, keep[1:]) if y - x > 1]
                    if not obst.clear([(a, b) for a, b, _w in new], w, CLEAR[-1]):
                        probs.append("%s %s: the restored straight is not clear of other nets" % (lname, _short(trs[0].GetNetname())))
                        continue
                    lost[leg] += sum(t.GetLength() for t in gone) / MM - sum(math.hypot(b.x - a.x, b.y - a.y) for a, b, _w in new) / MM
                    edits.append((layer, gone, new, trs[0]))
            count += len(pairs)
    if count and abs(lost["p"] - lost["n"]) > 0.05:
        probs.append("the legs would lose %.3f / %.3f mm: apart by more than 0.05" % (lost["p"], lost["n"]))
    return edits, lost, count, probs


def _run_pts(run, sy):
    tp, (ux, uy), (nx, ny), o_p = run[0], run[2], run[3], run[4]
    (ax, ay), _b = _seg_mm(tp)
    cx, cy = ax - nx * o_p, ay - ny * o_p
    return [pcbnew.VECTOR2I(int(round((cx + ux * s + nx * y) * MM)), int(round((cy + uy * s + ny * y) * MM))) for s, y in sy]


def _in2_pts(o, s0, side, h):
    a, b = s0 - side * o, s0 + IN2_D + side * o
    return [(a, o), (a, side * h + o), (b, side * h + o), (b, o)]


def _in2_clear(ctx, run, s0, side, h):
    obst, own, pours, layer = ctx["obst"], ctx["own"], ctx["pours"], ctx["layer"]
    k = lambda t: (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)
    runs2 = (k(run[0]), k(run[1]))
    mine = [it for it in own if not (it.GetClass() == "PCB_TRACK" and k(it) in runs2)]
    for t, o in ((run[0], run[4]), (run[1], -run[4])):
        w = t.GetWidth()
        pts = _run_pts(run, _in2_pts(o, s0, side, h))
        segs = list(zip(pts, pts[1:]))
        if side * o < 0:                                     # the inner leg: its top swept up from the run as well,
            m = int(math.ceil(h / 0.2))                      # so nothing is left inside the bump
            for q in range(1, m):
                sw = _run_pts(run, _in2_pts(o, s0, side, h * q / m))
                segs.append((sw[1], sw[2]))
        if not obst.clear(segs, w, IN2_CLEAR):
            return False
        for a, b in segs:
            shp = pcbnew.SHAPE_SEGMENT(a, b, int(w))
            if any(ps.Collide(shp, _mm(IN2_POUR)) for ps in pours):
                return False
            if any(shp.Collide(it.GetEffectiveShape(layer), _mm(IN2_OWN)) for it in mine):
                return False
    return True


def _clip_len(p, q, s_lo, s_hi, y_lo, y_hi):
    t0, t1 = 0.0, 1.0
    dx, dy = q[0] - p[0], q[1] - p[1]
    for pp, qq in ((-dx, p[0] - s_lo), (dx, s_hi - p[0]), (-dy, p[1] - y_lo), (dy, y_hi - p[1])):
        if pp == 0:
            if qq < 0:
                return 0.0
        elif pp < 0:
            t0 = max(t0, qq / pp)
        else:
            t1 = min(t1, qq / pp)
    return max(0.0, t1 - t0) * math.hypot(dx, dy)


def _in3_under(ctx, run, s0, side, h):
    """{net: mm} of other nets' In3 tracks under the bump's band (the pair's edge to the bump's outer top, its span)."""
    tp, (ux, uy), (nx, ny), o_p = run[0], run[2], run[3], run[4]
    (ax, ay), _b = _seg_mm(tp)
    cx, cy = ax - nx * o_p, ay - ny * o_p
    hw = tp.GetWidth() / MM / 2
    e0 = abs(o_p) + hw
    s_lo, s_hi = s0 - abs(o_p) - hw, s0 + IN2_D + abs(o_p) + hw
    y_lo, y_hi = sorted((side * e0, side * (e0 + h)))
    res = {}
    for net, ((x0, y0), (x1, y1)) in ctx["in3"]:
        p = ((x0 - cx) * ux + (y0 - cy) * uy, (x0 - cx) * nx + (y0 - cy) * ny)
        q = ((x1 - cx) * ux + (y1 - cy) * uy, (x1 - cx) * nx + (y1 - cy) * ny)
        v = _clip_len(p, q, s_lo, s_hi, y_lo, y_hi)
        if v > 1e-6:
            res[net] = res.get(net, 0.0) + v
    return res


def _in2_plan(board, row, need, out):
    """The bumps for the pair's In2 runs: [(run, s0, side, a, {net: In3 mm})], the length a leg gains."""
    layer = board.GetLayerID(IN2_LAYER)
    nets = set(n for n in row["p_nets"] + row["n_nets"] if n)
    ctx = {"layer": layer, "obst": _Obstacles(board, layer, nets)}
    ctx["own"] = [t for t in board.GetTracks() if _short(t.GetNetname()) in nets and t.IsOnLayer(layer)]
    ctx["own"] += [p for fp in board.GetFootprints() for p in fp.Pads() if p.IsOnLayer(layer) and _short(p.GetNetname()) in nets]
    ctx["pours"] = [z.GetFilledPolysList(layer) for z in board.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(layer)
                    and _short(z.GetNetname()) not in nets | {"GND"} and z.HasFilledPolysForLayer(layer)]
    i3 = board.GetLayerID("In3.Cu")
    ctx["in3"] = [(_short(t.GetNetname()), _seg_mm(t)) for t in board.GetTracks() if t.GetClass() == "PCB_TRACK"
                  and t.GetLayer() == i3 and _short(t.GetNetname()) not in nets | {"GND"}]
    runs = _coupled_runs(board, row["p_nets"], row["n_nets"], layer)
    runs.sort(key=lambda r: (-(r[6] - r[5]), _seg_mm(r[0])))
    chosen = []
    for run in runs:
        o, a0, a1 = abs(run[4]), run[5], run[6]
        cands = []
        s = a0 + IN2_END + o
        while s <= a1 - IN2_END - o - IN2_D + 1e-9:
            opts = []
            for side in (1, -1):
                if not _in2_clear(ctx, run, s, side, IN2_AMIN):
                    continue
                lo, hi = IN2_AMIN, IN2_AMAX
                if _in2_clear(ctx, run, s, side, hi):
                    lo = hi
                else:
                    for _ in range(7):
                        mid = (lo + hi) / 2
                        if _in2_clear(ctx, run, s, side, mid):
                            lo = mid
                        else:
                            hi = mid
                lo = math.floor(lo * 100 + 1e-6) / 100
                if lo < IN2_AMIN or not _in2_clear(ctx, run, s, side, lo):
                    continue
                under = _in3_under(ctx, run, s, side, lo)
                opts.append((round(sum(under.values()) / (2 * lo), 2), -lo, side, under))
            if opts:
                rate, na, side, under = min(opts, key=lambda x: (x[0], x[1], -x[2]))   # the least In3 copper, then height
                cands.append((round(s, 4), side, -na, under))
            s += TROM_STEP
        # the most height on this run, the tops at least IN2_D + IN2_GAP apart (then the least In3 copper, then the first)
        best = {}
        for k, c in enumerate(cands):
            prev = [best[q] for q in range(k) if cands[q][0] <= c[0] - IN2_D - IN2_GAP + 1e-9]
            base = max(prev, key=lambda b: (round(b[0], 4), -round(b[1], 4))) if prev else (0.0, 0.0, [])
            best[k] = (base[0] + c[2], base[1] + sum(c[3].values()), base[2] + [k])
        if best:
            tot, _ov, ks = max(best.values(), key=lambda b: (round(b[0], 4), -round(b[1], 4), [-x for x in b[2]]))
            chosen += [(run, cands[k][0], cands[k][1], cands[k][2], cands[k][3]) for k in ks]
    room = 2 * sum(c[3] for c in chosen)
    if room > need:                                          # scaled down to the length asked, the lowest dropped first
        while chosen:
            f = need / (2 * sum(c[3] for c in chosen))
            if min(c[3] for c in chosen) * f >= IN2_AMIN - 1e-9:
                break
            chosen.remove(min(chosen, key=lambda c: (c[3], c[1])))
        f = min(1.0, need / (2 * sum(c[3] for c in chosen))) if chosen else 1.0
        chosen = [(r, s, side, round(a * f, 4), u) for r, s, side, a, u in chosen]
        for c in list(chosen):
            if not _in2_clear(ctx, c[0], c[1], c[2], c[3]):
                out("   lane match (In2): the %.3f mm bump at s %.2f is not clear once scaled: left out" % (c[3], c[1]))
                chosen.remove(c)
        chosen = [(r, s, side, a, _in3_under(ctx, r, s, side, a)) for r, s, side, a, _u in chosen]
    return chosen, 2 * sum(c[3] for c in chosen), room


def _compass(nv, side):
    x, y = nv[0] * side, nv[1] * side
    return ("east" if x > 0 else "west") if abs(x) >= abs(y) else ("south" if y > 0 else "north")


def _lane_in2(board, need, out):
    """DRONECHIRP_LANE_IN2_MM: the trombone lane's outer trombones out, coupled In2 bumps in (need mm a leg)."""
    measure(board)
    lanes = LAST.get("lanes") or []
    if not lanes or "error" in lanes[0] or len(lanes[0].get("lanes", [])) != 2:
        out("   lane match (In2): no two lanes measured: nothing changed")
        return False
    rows = {r["pair"]: r for r in LAST["pairs"] if "error" not in r}
    found = []
    for ln in lanes[0]["lanes"]:
        row = rows.get(ln["data"])
        if row is None:
            continue
        edits, lost, count, probs = _trombones(board, row)
        if count or probs:
            found.append((ln, row, edits, lost, count, probs))
    if len(found) != 1:
        out("   lane match (In2): %s: nothing changed" % (
            "no lane's data pair has a trombone" if not found else "both lanes' data pairs have trombones (%s)" % ", ".join(
                f[0]["data"].split(" (")[0] for f in found)))
        return False
    ln, row, edits, lost, count, probs = found[0]
    name = ln["data"].split(" (")[0]
    for p in probs:
        out("   lane match (In2): %s: %s" % (name, p))
    if probs or not count:
        out("   lane match (In2): %s's trombone not recognised cleanly: nothing changed" % name)
        return False
    plan, got, room = _in2_plan(board, row, need, out)
    if got < IN2_FLOOR - 1e-6:
        out("   lane match (In2): %s: room for %.2f mm a leg of In2 bumps, under %.1f: nothing changed" % (name, got, IN2_FLOOR))
        return False
    for layer, gone, new, ref in edits:
        net, lay = ref.GetNet(), ref.GetLayer()
        for t in gone:
            board.Remove(t)
            _KEEP.append(t)
        for a, b, w in new:
            nt = pcbnew.PCB_TRACK(board)
            nt.SetStart(a); nt.SetEnd(b); nt.SetWidth(w); nt.SetLayer(lay); nt.SetNet(net)
            board.Add(nt)
    out("   lane match (In2): %s (%s's data): %d trombone%s on its outer layers taken out, the straights restored: "
        "P -%.3f mm, N -%.3f mm" % (name, ln["lane"], count, "" if count == 1 else "s", lost["p"], lost["n"]))
    by = {}
    for c in plan:
        by.setdefault(id(c[0]), (c[0], []))[1].append(c)
    tot = {}
    for run, cs in by.values():
        tp, tn, (ux, uy), _n, o_p = run[0], run[1], run[2], run[3], run[4]
        cs.sort(key=lambda c: c[1])
        for t, o in ((tp, o_p), (tn, -o_p)):
            s_, e_ = t.GetStart(), t.GetEnd()
            fwd = ((s_.x - e_.x) * ux + (s_.y - e_.y) * uy) < 0
            pts = [s_ if fwd else e_]
            for _r, s0, side, a, _u in cs:
                pts += _run_pts(run, _in2_pts(o, s0, side, a))
            pts.append(e_ if fwd else s_)
            net, lay, w = t.GetNet(), t.GetLayer(), t.GetWidth()
            board.Remove(t)
            _KEEP.append(t)
            for a, b in zip(pts, pts[1:]):
                if a.x == b.x and a.y == b.y:
                    continue
                nt = pcbnew.PCB_TRACK(board)
                nt.SetStart(a); nt.SetEnd(b); nt.SetWidth(w); nt.SetLayer(lay); nt.SetNet(net)
                board.Add(nt)
        for _r, s0, side, a, under in cs:
            c = _run_pts(run, [(s0 + IN2_D / 2, 0.0)])[0]
            out("      %s: a coupled bump %.3f mm out to the %s at (%.2f, %.2f) on a %.1f mm run of %s / %s (+%.3f mm a leg)%s" % (
                IN2_LAYER, a, _compass(run[3], side), c.x / MM, c.y / MM, run[6] - run[5], _short(tp.GetNetname()),
                _short(tn.GetNetname()), 2 * a, (", In3 under it: " + ", ".join("%s %.2f" % kv for kv in sorted(under.items()))) if under else ""))
            for k, v in under.items():
                tot[k] = tot.get(k, 0.0) + v
    board.BuildConnectivity()
    out("   lane match (In2): %s: %d coupled bumps on %s, +%.3f mm a leg (asked %.2f, room %.2f); other nets' In3 copper "
        "under them: %s" % (name, len(plan), IN2_LAYER, got, need, room,
                            ", ".join("%s %.2f mm" % kv for kv in sorted(tot.items(), key=lambda kv: -kv[1])) or "none"))
    return True


def lane_match(board, out=print):
    """The lanes' data-minus-clock delays brought together (sim/pair_skew.py's lane row): trombones on the early
    lane's data pair, on the outer layer it mostly runs on.  Returns (mismatch before, after) in ps, or None when the
    board lists no lanes.  match() should run after it: it trims what is left on single legs, and the lane row's last
    few ps with equal bumps on both legs."""
    if not LANE_MATCH:
        return None
    in2 = 0
    if LANE_IN2_MM > 0 and not _IN2_RAN:                     # (DRONECHIRP_LANE_IN2_MM) once a run, before the rounds
        _IN2_RAN.append(1)
        in2 = 1 if _lane_in2(board, LANE_IN2_MM, out) else 0
    first = None
    prev_gap = None                                          # (LANE_FINE) the gap the last ordinary step was taken on
    for rnd in range(LANE_ROUNDS + (1 if LANE_FINE and LANE_MID else 0) + in2):
        measure(board)
        lanes = LAST.get("lanes") or []
        if not lanes:
            return None
        L = lanes[0]
        if "error" in L:
            out("   lane match: %s" % L["error"])
            return None
        if first is None:
            first = L["mismatch_ps"]
        cor = LAST.get("lane_corners") or []
        if LANE_MID and len(L["lanes"]) == 2 and cor:
            # two lanes: d = lane 0 - lane 1 (data minus clock); its corner spread round the nominal is dev; the aim is
            # the nominal at which the worst corner is smallest, -(max dev + min dev) / 2
            d = L["lanes"][0]["data_minus_clock_ps"] - L["lanes"][1]["data_minus_clock_ps"]
            dev = [v[0] - v[1] - d for _, _, v in cor]
            aim = -(max(dev) + min(dev)) / 2
            gap = aim - d
            out("   lane match (midpoint): lane 0 - lane 1 %+.2f ps, corners %+.2f to %+.2f round it; aim %+.2f ps "
                "(worst corner %.2f), %+.2f ps to go" % (d, min(dev), max(dev), aim, (max(dev) - min(dev)) / 2, gap))
            if abs(gap) <= LANE_MID_TOL:
                break
            if LANE_FINE:
                quantum = 2 * AMP_MIN * min(RL.ps_per_mm(k) for k in RL.OUTER_LAYERS)
                crossed = prev_gap is not None and prev_gap * gap < 0
                if abs(gap) < quantum or crossed:
                    out("   lane match (fine): %+.2f ps to go (%s)" % (
                        gap, "under one %.2f ps step" % quantum if abs(gap) < quantum else "the last step crossed the aim"))
                    if not _fine_pair(board, L, gap, out):
                        break
                    board.BuildConnectivity()
                    prev_gap = None
                    continue
                prev_gap = gap
            lo = L["lanes"][0] if gap > 0 else L["lanes"][1]
            need_ps = abs(gap)
        else:
            if L["mismatch_ps"] <= LANE_TARGET_PS:
                break
            lo = min(L["lanes"], key=lambda x: x["data_minus_clock_ps"])
            need_ps = max(x["data_minus_clock_ps"] for x in L["lanes"]) - lo["data_minus_clock_ps"]
        row = next((r for r in LAST["pairs"] if r["pair"] == lo["data"] and "error" not in r), None)
        if row is None:
            out("   lane match: %s was not followed" % lo["data"])
            break
        outer = {k: v for k, v in row["p_layers"].items() if k in RL.OUTER_LAYERS}
        got_ps = 0.0
        for lname in sorted(outer, key=lambda k: -outer[k]) or ["F.Cu"]:
            ppm = RL.ps_per_mm(lname)
            got = _stretch(board, row, (need_ps - got_ps) / ppm, lname, out)
            got_ps += got * ppm
            if need_ps - got_ps < 0.9 * ppm:
                break
        if got_ps < 0.05:
            # nothing a trombone can add: equal bumps on both legs for the rest (each leg's own runs)
            tracks = {}
            for t in board.GetTracks():
                tracks.setdefault(_short(t.GetNetname()), []).append(t)
            both = set(row["p_nets"] + row["n_nets"])
            for lname in sorted(outer, key=lambda k: -outer[k]) or ["F.Cu"]:
                ppm = RL.ps_per_mm(lname)
                gp = _meander(board, [t for n in row["p_nets"] for t in tracks.get(n, [])], lname, need_ps / ppm, both, out)
                gn = _meander(board, [t for n in row["n_nets"] for t in tracks.get(n, [])], lname, gp, both, out) if gp else 0.0
                got_ps += min(gp, gn) * ppm
                if got_ps:
                    break
            if got_ps < 0.05:
                out("   lane match: %.1f ps still to add to %s: no room on its outer runs" % (need_ps, lo["data"]))
                break
        board.BuildConnectivity()
    measure(board)
    last = (LAST.get("lanes") or [{}])[0].get("mismatch_ps")
    out("   lane match: %s ps -> %s ps (target %.1f, the gate's limit %s)" % (
        first, last, LANE_TARGET_PS, (LAST.get("lanes") or [{}])[0].get("limit_ps")))
    if LANE_MID:
        out("   lane match (midpoint): corners %s ps" % ((LAST.get("lanes") or [{}])[0].get("mismatch_range_ps"),))
    return first, last
