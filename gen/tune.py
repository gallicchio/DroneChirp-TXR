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
LANE_MID_TOL = float(os.environ.get("DRONECHIRP_LANE_MID_TOL", "0.25"))   # ps: stop this near the midpoint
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


def lane_match(board, out=print):
    """The lanes' data-minus-clock delays brought together (sim/pair_skew.py's lane row): trombones on the early
    lane's data pair, on the outer layer it mostly runs on.  Returns (mismatch before, after) in ps, or None when the
    board lists no lanes.  match() should run after it: it trims what is left on single legs, and the lane row's last
    few ps with equal bumps on both legs."""
    if not LANE_MATCH:
        return None
    first = None
    for rnd in range(LANE_ROUNDS):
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
