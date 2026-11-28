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
    rows = json.load(open(js))["pairs"]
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


GNSS_VICTIMS = ("JACK", "N1", "S0", "A0")     # P29 (gen/routes.gnss_keepouts): each lane's input, jack to first LNA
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
            if fp.GetReference() in ("J701", "J801"):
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
