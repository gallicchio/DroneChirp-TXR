"""(Plan g7 helper, 2026-12-09; docs/review/DECISIONS.md RC3, "The bar RC3's finish must reach", item 3) planned ground
copper at the board's edges and three smaller fixes.  run() is called by gen/routes.plan_and_route right after the planned
lanes (the rev B copper, the early rows and the lanes stay as they are), so every fan-out, planned row, rail and router
line laid after it goes round; late() after the plan's rows, before the sense lines and the rails:
  edge_vias     (run) GND through vias (0.45/0.25, the board's via) along the outline and every slot, centres EDGE_IN mm
                in from the edge (0.8 first), one at least every EDGE_STEP mm along it (tools/rc3/checks.py edge_stitch:
                centres within EDGE_BAND 1.5 mm, gaps over EDGE_PITCH 4.0 mm fail), clear of the later planned rows
                where the budget allows; a spot that is taken is tried further back along the edge; every stretch left
                over 4 mm is printed with what fills it ("EDGE GAP").  The SMA slot's edge bridges keep a routing channel
                (bridge_channels);
  lane_returns  (run) a GND via within 1.0 mm (centre to centre; checks.py fast_return) of each via of the RETURN_NETS
                lanes that has none, 0.85-0.98 mm out where it fits, else down to 0.66 mm, clear of every fast via;
  sma_keep      (run) each through-hole SMA's legs' circle (centre pin to its nearest ground leg; checks.py sma_legs):
                no track of any net on any routing layer inside it (cells within the radius + SMA_HALF), and no new
                via; on F.Cu the circle stays open to the jack's own net and the ground (Router.keep_except);
  gnd_islands   (late) agent 18's GND islands (ground pads KiCad's DRC finds apart from the main GND in every c13/c14
                seed): a ground via joined to each (rc3_supply.GND_ISLAND_VIAS, GND_ISLAND_SEARCH).
A spot is free (_free) when the router allows a via there (no via ban: pads, holes, slots, cut-aways, fiducials, the
layer numbers' strip, planned vias; no keep-out on any layer), it is clear of every other net's pad, track and via and of
the ground's own pads on every routing layer by the via's radius + router.CLEAR (exact, as gen/routes.lay_slow tests a
via; not the grid's via class, which holds the supply pours: their fill backs off round a via), outside the GNSS cans and
the filter banks' keep-outs (gen/stitch.Free's) and the SMA launches' voids, and (edges) 0.85 mm or more from every fast
net's via.  One exception: an edge via may stand wholly inside a connector's ground mounting tab ("MP"; filled and
capped, JLC's default on six layers; hole to hole checked exactly).
DRONECHIRP_EDGE_PLAN=0 turns it off; DRONECHIRP_EDGE_STOP=PATH saves the board after run() and stops (a quick look)."""
import math, os, sys, collections
import pcbnew
import router as RR
import routing as RT
import placement as PL
import outline as O

EDGE_BAND, EDGE_PITCH = 1.5, 4.0
EDGE_STEP = float(os.environ.get("DRONECHIRP_EDGE_STEP", "3.6"))     # mm along the edge, at most, between stitches
EDGE_SOFT = 3.9                                                       # ... where that keeps a later planned row whole
EDGE_IN = (0.8, 0.7, 0.9, 1.0, 1.1, 1.2, 1.3)                         # centre to edge, mm, in the order tried
EDGE_RES = 0.2                                                        # mm along the edge between spots tried
# (the edge bridges, the board's own 1.5 mm at each end of both slots, are the only ways into the SMA strip besides the
# jacks' own lines once the legs' circles are kept (c13_s13: SNS_SCL, SNS_SDA, +3V3, S_TRIG; pb8: SZG_SCL, SNS_CML, VIO,
# S_TRIG, +3V3 through the cold slot's); trial e18_t1/t2 with them stitched: +3V3 and five rails-stage nets in pieces.
# So no edge via nearer the outline than EDGE_BRIDGE_IN along each, BRIDGE_REACH past its ends: a 0.4 mm channel left.
# The cold slot's edge bridges are stitched (DRONECHIRP_EDGE_BRIDGES=sma, the default; =1 opens them too): trial
# e18_t8b with them stitched routed all nine rails-stage nets whole in the ordinary pass, e18_t8a with them open did not)
EDGE_BRIDGE_IN = 1.25
BRIDGE_REACH = 2.0


def bridge_channels(which="1"):
    """which: "1" both slots' edge bridges, "sma" the SMA slot's alone (DRONECHIRP_EDGE_BRIDGES), "0" none."""
    out = []
    for y0, bridges in ((O.COLD_SLOT_Y, O.COLD_BRIDGES if which == "1" else []), (O.SMA_SLOT_Y, O.SMA_BRIDGES)):
        for x0, x1 in bridges:
            if x0 <= 0.0:
                out.append((-1.0, y0 - BRIDGE_REACH, EDGE_BRIDGE_IN, y0 + O.SLOT_W + BRIDGE_REACH))
            elif x1 >= O.W:
                out.append((O.W - EDGE_BRIDGE_IN, y0 - BRIDGE_REACH, O.W + 1.0, y0 + O.SLOT_W + BRIDGE_REACH))
    return out


FAST_AWAY = 0.85                                                      # an edge via from any fast via (the antipads)
SMA_HALF = 0.45                                                       # a track's half width the SMA keep-out allows
RETURN_NETS = tuple(n for n in os.environ.get("DRONECHIRP_RETURN_NETS", "TX1_P,TX1_N").split(",") if n)
RETURN_REACH = 0.98
CELL = 2.0


def short(n):
    return n.split("/")[-1]


class Copper:
    """Every routing layer's copper of every net (gen/routes.local_copper's items, round pads as discs), bucketed."""

    def __init__(self, R):
        import routes as RS
        W, H = R.g.w, R.g.h
        self.b = {}
        for L in range(RR.NL):
            for it in RS.local_copper(R, L, (R.g.x0 - 1.0, -1.0, R.g.x0 + W + 1.0, H + 1.0), round_pads=True):
                bb = it[3]
                for cx in range(int(bb[0] // CELL) - 1, int(bb[2] // CELL) + 2):
                    for cy in range(int(bb[1] // CELL) - 1, int(bb[3] // CELL) + 2):
                        self.b.setdefault((L, cx, cy), []).append(it)

        # (a connector's ground mounting tab, "MP": an edge via may stand wholly inside one, filled and capped, JLC's
        # default on six layers; the router's via ban round every pad is lifted there for it alone)
        self.mp = [p for fp in R.board.GetFootprints() for p in fp.Pads()
                   if p.GetNumber() == "MP" and p.GetNetname() == "GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]

    def in_mp(self, R, x, y):
        r = RT.VIA[0] / 2 + 0.05
        for p in self.mp:
            if all(p.HitTest(R.P(x + r * math.cos(a), y + r * math.sin(a))) for a in [i * math.pi / 4 for i in range(8)]) \
                    and p.HitTest(R.P(x, y)):
                return p
        return None

    def holes_ok(self, R, x, y):
        """Hole to hole (0.25 mm) from every via and drilled pad on the board."""
        for t in R.board.GetTracks():
            if t.GetClass() == "PCB_VIA":
                vx, vy = R.B(t.GetPosition())
                if math.hypot(vx - x, vy - y) < RT.VIA[1] / 2 + 0.25 + pcbnew.ToMM(t.GetDrillValue()) / 2 + 0.02:
                    return False
        for fp in R.board.GetFootprints():
            for p in fp.Pads():
                if p.GetDrillSize().x > 0:
                    px, py = R.B(p.GetPosition())
                    if math.hypot(px - x, py - y) < RT.VIA[1] / 2 + 0.25 + pcbnew.ToMM(max(p.GetDrillSize().x,
                                                                                            p.GetDrillSize().y)) / 2 + 0.02:
                        return False
        return True

    def near(self, L, x, y):
        return self.b.get((L, int(x // CELL), int(y // CELL)), [])


def _free(R, C, x, y, why=None, fast=(), away=FAST_AWAY, extra=()):
    """May a GND via stand at (x, y)?  `why`: a list to collect what is in the way (else the first reason stops it)."""
    import routes as RS
    bad = []

    def no(w):
        bad.append(w)
        return why is None

    if not (R.g.x0 + 0.5 <= x <= R.g.x0 + R.g.w - 0.5 and 0.5 <= y <= R.g.h - 0.5):
        return False if why is None else (why.append("off the board") or False)
    for (x0, y0, x1, y1) in [(a - 0.2, b - 0.2, c + 0.2, d + 0.2) for (a, b, c, d) in O.FRAMES.values()]:
        if x0 <= x <= x1 and y0 <= y <= y1 and no("a GNSS can"):
            return False
    for (x0, y0, x1, y1) in PL.BANK_KEEP:
        if x0 <= x <= x1 and y0 <= y <= y1 and no("a filter bank's keep-out"):
            return False
    for (cx, cy, r, what) in extra:
        if math.hypot(x - cx, y - cy) < r and no(what):
            return False
    for fx, fy, fn in fast:
        if math.hypot(x - fx, y - fy) < away - 1e-6 and no("fast via %s" % short(fn)):
            return False
    k = R.g.k(x, y)
    mp = C.in_mp(R, x, y) if R.g.novia[k] else None
    if R.g.novia[k] and not (mp and C.holes_ok(R, x, y)) and \
            no("via ban (a pad, hole, slot, cut-away, fiducial, layer numbers or a planned via)"):
        return False
    for L in range(RR.NL):
        if R.g.keep[L][k] and no("keep-out on %s" % RR.LAYERS[L]):
            return False
    # exact: every other net's pad, track and via, and the ground's own pads (no via in a pad), by the via's radius +
    # router.CLEAR on each routing layer.  Not the grid's via class: it holds the supply pours ("entry" pours, In2's),
    # whose fill backs off round a via, and the ground's own tracks
    need = RT.VIA[0] / 2 + RR.CLEAR
    for L in range(RR.NL):
        w_ = []
        RS._clear_of([c for c in C.near(L, x, y) if c[0] != "GND" or c[4] not in ("track", "via") and
                      not c[4].startswith("copper") and not (mp and c[4].endswith(".MP"))], "<edge via>", (x, y), (x, y),
                     need, w_)
        if w_:
            if why is None:
                return False
            bad += ["%s on %s" % (w, RR.LAYERS[L]) if w.startswith(("track", "copper")) else w for w in w_]
    if why is not None:
        why += bad
    return not bad


def _loops(R):
    """The outline and each slot as closed point lists, board mm."""
    pol = pcbnew.SHAPE_POLY_SET()
    R.board.GetBoardPolygonOutlines(pol, True)
    out = []

    def pts(ch):
        p = [R.B(ch.CPoint(k)) for k in range(ch.PointCount())]
        if math.hypot(p[0][0] - p[-1][0], p[0][1] - p[-1][1]) > 1e-6:
            p.append(p[0])
        return p
    for i in range(pol.OutlineCount()):
        out.append(("the outline", pts(pol.Outline(i))))
        for h in range(pol.HoleCount(i)):
            p = pts(pol.Hole(i, h))
            xs, ys = [q[0] for q in p], [q[1] for q in p]
            out.append(("the slot at x %.1f-%.1f, y %.1f-%.1f" % (min(xs), max(xs), min(ys), max(ys)), p))
    return pol, out


class Loop:
    def __init__(self, R, pol, name, pts):
        self.name, self.pts = name, pts
        self.cum = [0.0]
        for a, e in zip(pts, pts[1:]):
            self.cum.append(self.cum[-1] + math.hypot(e[0] - a[0], e[1] - a[1]))
        self.L = self.cum[-1]
        self.R, self.pol = R, pol

    def at(self, s):
        """(x, y, inward normal) at s along the loop."""
        s %= self.L
        for i in range(len(self.cum) - 1):
            if self.cum[i + 1] >= s and self.cum[i + 1] > self.cum[i]:
                a, e = self.pts[i], self.pts[i + 1]
                d = self.cum[i + 1] - self.cum[i]
                t = (s - self.cum[i]) / d
                ux, uy = (e[0] - a[0]) / d, (e[1] - a[1]) / d
                x, y = a[0] + t * (e[0] - a[0]), a[1] + t * (e[1] - a[1])
                nx, ny = -uy, ux
                if not self.inside(x + nx * 0.4, y + ny * 0.4):
                    nx, ny = uy, -ux
                return x, y, nx, ny
        return self.pts[-1][0], self.pts[-1][1], 0.0, 0.0

    def inside(self, x, y):
        return self.pol.Contains(self.R.P(x, y))

    def proj(self, x, y):
        """(distance to the loop, s of the nearest point): tools/rc3/checks.py edge_stitch's measure."""
        best = None
        for i, (a, e) in enumerate(zip(self.pts, self.pts[1:])):
            dx, dy = e[0] - a[0], e[1] - a[1]
            L2 = dx * dx + dy * dy
            t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / L2))
            qx, qy = a[0] + t * dx, a[1] + t * dy
            d = math.hypot(qx - x, qy - y)
            if best is None or d < best[0]:
                best = (d, self.cum[i] + math.hypot(qx - a[0], qy - a[1]))
        return best


def _edge_dist(loops, x, y):
    return min(lp.proj(x, y)[0] for lp in loops)


def _fast_vias(R):
    import routes as RS
    out = []
    for net, ids in R.by_net.items():
        if net.startswith("<") or not RS.is_fast(net):
            continue
        for i in ids:
            it = R.items[i]
            if it.what == "via" and it.seg and it.obj is not None:
                out.append((it.seg[1], it.seg[2], net))
    return out


def _launch_voids(R, pads):
    from rf_launch import LAUNCH_SMAS, LAUNCH_R
    out = []
    for ref in LAUNCH_SMAS:
        if (ref, "1") in pads.xy:
            x, y = pads.xy[(ref, "1")]
            out.append((x, y, LAUNCH_R + RT.VIA[0] / 2 + 0.05, "%s's launch void" % ref))
    return out


def _gnd_marks(R, lp):
    """s of every GND via and plated GND hole on the board whose centre is within EDGE_BAND of this loop."""
    out = []
    for t in R.board.GetTracks():
        if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND":
            x, y = R.B(t.GetPosition())
            d, s = lp.proj(x, y)
            if d <= EDGE_BAND - 0.02:
                out.append(s)
    for fp in R.board.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() == "GND" and p.GetDrillSize().x > 0 and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                x, y = R.B(p.GetPosition())
                d, s = lp.proj(x, y)
                if d <= EDGE_BAND - 0.02:
                    out.append(s)
    return sorted(out)


def _later_rows():
    """The planned rows laid after this point (gen/rc3_slow.json's local, plan and rails stages, less
    DRONECHIRP_SLOW_SKIP's nets): [(L or None for a via, a, b, half width, net)].  An edge via keeps off them where the
    4 mm budget allows (a row it meets is refused and must be trialled again)."""
    import json, routes as RS
    if not os.path.exists(RS.SLOW_FILE):
        return []
    skip = set(n for n in os.environ.get("DRONECHIRP_SLOW_SKIP", "").split(",") if n)
    out = []
    for name, rec in json.load(open(RS.SLOW_FILE)).get("nets", {}).items():
        if name in skip or rec.get("stage") == "early":
            continue
        for r in rec["rows"]:
            if r[0] == "via":
                out.append((None, tuple(r[2]), tuple(r[2]), r[3][0] / 2 if len(r) > 3 else RT.VIA[0] / 2, name))
            else:
                out.append((r[2], tuple(r[3][0]), tuple(r[3][1]), r[4] / 2, name))
    return out


def _soft_clear(rows, x, y):
    for L, a, b, hw, name in rows:
        if min(a[0], b[0]) - 2.0 > x or max(a[0], b[0]) + 2.0 < x or min(a[1], b[1]) - 2.0 > y or max(a[1], b[1]) + 2.0 < y:
            continue
        d = RT.pt_seg((x, y), a, b)
        need = RT.VIA[0] / 2 + hw + (RR.CLEAR if L is None else 0.15) + 0.01
        if L is None:
            need = max(need, 0.55)                # (hole to hole, 0.25 mm)
        if d < need:
            return False
    return True


def edge_vias(R, pads, C, out=print):
    pol, raw = _loops(R)
    loops = [Loop(R, pol, n, p) for n, p in raw]
    fast = _fast_vias(R)
    extra = _launch_voids(R, pads)
    placed, gaps = [], []
    t0 = __import__("time").time()

    rows = _later_rows()
    met = collections.Counter()
    which = os.environ.get("DRONECHIRP_EDGE_BRIDGES", "sma")  # (e18_t8b: the cold slot's need no channel)
    chan = bridge_channels(which) if which != "0" else []

    def try_at(lp, s, soft=False):
        x, y, nx, ny = lp.at(s)
        if nx == 0.0 and ny == 0.0:
            return None
        for d in EDGE_IN:
            px, py = x + nx * d, y + ny * d
            if not lp.inside(px, py):
                continue
            ed = _edge_dist(loops, px, py)
            if ed < 0.6 or ed > EDGE_BAND - 0.15:
                continue
            if any(b[0] <= px <= b[2] and b[1] <= py <= b[3] for b in chan):
                continue                              # (an edge bridge's routing channel)
            if soft and not _soft_clear(rows, px, py):
                continue
            if _free(R, C, px, py, fast=fast, extra=extra):
                return px, py
        return None

    def lay(q):
        R.via("GND", *q)
        for L, a, b, hw, name in rows:
            if not _soft_clear([(L, a, b, hw, name)], *q):
                met[name] += 1

    def blockers(lp, s0, s1):
        cnt = collections.Counter()
        s = s0 + 0.25
        while s < s1:
            x, y, nx, ny = lp.at(s)
            w = []
            if any(b[0] <= x + nx * 0.8 <= b[2] and b[1] <= y + ny * 0.8 <= b[3] for b in chan):
                w.append("an edge bridge's routing channel")
            _free(R, C, x + nx * 0.8, y + ny * 0.8, why=w, fast=fast, extra=extra)
            for k in set(w):
                cnt[k] += 1
            s += 0.5
        return cnt

    for lp in loops:
        marks = _gnd_marks(R, lp)
        n0 = len(placed)
        if marks:
            s0 = marks[0]
        else:
            s0 = None
            s = 0.0
            while s < lp.L:
                q = try_at(lp, s, soft=True)
                if q:
                    lay(q)
                    placed.append((lp.name, q))
                    s0 = lp.proj(*q)[1]
                    break
                s += EDGE_RES
            if s0 is None:
                gaps.append((lp.name, lp.L, lp.at(0)[:2], blockers(lp, 0.0, lp.L)))
                continue
            marks = [s0]
        ext = sorted(marks + [m + lp.L for m in marks])
        cur, end = s0, s0 + lp.L
        while cur + EDGE_STEP < end - 1e-6:
            ex = [m for m in ext if cur + 1e-6 < m <= cur + EDGE_STEP]
            if ex:
                cur = max(ex)
                continue
            got = None
            # clear of the later planned rows first, within EDGE_STEP, then within EDGE_SOFT (the budget less 0.1 mm,
            # each spot's own place along the edge measured as checks.py does); else the nearest free spot
            for soft, win in ((True, EDGE_STEP), (True, EDGE_SOFT), (False, EDGE_STEP)):
                s = min(cur + win, end - 0.6)
                while s > cur + 0.5:
                    q = try_at(lp, s, soft)
                    if q:
                        sq = lp.proj(*q)[1]
                        while sq < cur - 1e-6:
                            sq += lp.L
                        if sq - cur <= win + 0.02 and sq <= end - 0.3:
                            got = q
                            break
                    s -= EDGE_RES
                if got:
                    break
            if got:
                lay(got)
                placed.append((lp.name, got))
                sg = lp.proj(*got)[1]
                while sg < cur - 1e-6:
                    sg += lp.L
                cur = max(sg, cur + 0.01)
                continue
            # nothing within the step: the next spot further on, and the stretch named with what fills it
            nxt = min([m for m in ext if m > cur + 1e-6] + [end])
            s = cur + EDGE_STEP + EDGE_RES
            while s < nxt - 0.3:
                q = try_at(lp, s)
                if q:
                    got = q
                    break
                s += EDGE_RES
            stop = nxt
            if got:
                lay(got)
                placed.append((lp.name, got))
                sg = lp.proj(*got)[1]
                while sg < cur - 1e-6:
                    sg += lp.L
                stop = sg
            if stop - cur > EDGE_PITCH:
                mid = lp.at((cur + stop) / 2)
                gaps.append((lp.name, stop - cur, (mid[0], mid[1]), blockers(lp, cur, stop),
                             lp.at(cur)[:2], lp.at(stop)[:2]))
            cur = stop
        out("   edge stitching: %s, %.1f mm: %d GND vias planned, %d there already" % (
            lp.name, lp.L, len(placed) - n0, len(marks)), flush=True)
    out("   edge stitching: later planned rows met (to trial again): %s" % (
        ", ".join("%s x%d" % kv for kv in sorted(met.items())) or "none"), flush=True)
    tot = sum(g[1] for g in gaps)
    out("copper: edge stitching (plan g7): %d GND vias planned along the outline and the slots (%.0f s); %d stretches "
        "over %.1f mm left, %.1f mm in all" % (len(placed), __import__("time").time() - t0, len(gaps), EDGE_PITCH, tot),
        flush=True)
    for g in sorted(gaps, key=lambda g: -g[1]):
        frm = (" from (%.1f, %.1f) to (%.1f, %.1f)" % (g[4][0], g[4][1], g[5][0], g[5][1])) if len(g) > 4 else ""
        out("   EDGE GAP %.1f mm on %s at (%.1f, %.1f)%s: %s" % (g[1], g[0], g[2][0], g[2][1], frm,
            ", ".join("%s x%d" % kv for kv in g[3].most_common(8)) or "?"), flush=True)
    return placed, gaps


def sma_keep(R, out=print):
    """Each through-hole SMA's legs' circle: no track on any routing layer (keep-out cells within r + SMA_HALF of the
    centre pin), no via of another net (via ban within r + the via's radius + router.CLEAR); the F.Cu cells this sets
    stay open to the jack's own net and the ground (routing.Router.keep_except, in own_via_guard): J101's and J402's own
    lines are the router's (pb8 / e18_p1: +3V3 took In2, then F.Cu, through J402's circle)."""
    n = 0
    rows = []
    R.keep_except = getattr(R, "keep_except", {})
    for fp in R.board.GetFootprints():
        if "SMA" not in str(fp.GetFPID().GetLibItemName()).upper():
            continue
        th = [p for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
        sig = [p for p in th if p.GetNetname() != "GND"]
        legs = [p for p in th if p.GetNetname() == "GND"]
        if not sig or not legs:
            continue
        sx, sy = R.B(sig[0].GetPosition())
        r = min(math.hypot(R.B(p.GetPosition())[0] - sx, R.B(p.GetPosition())[1] - sy) for p in legs)
        cells = R.g._disc(sx, sy, r + SMA_HALF)
        for L in (1, 2, 3):
            kl = R.g.keep[L]
            for k in cells:
                kl[k] = 1
        k0 = R.g.keep[0]
        fresh = [k for k in cells if not k0[k]]
        for k in fresh:
            k0[k] = 1
        for net in (sig[0].GetNetname(), "GND"):
            R.keep_except.setdefault(net, {}).setdefault(0, []).extend(fresh)
        for k in R.g._disc(sx, sy, r + RT.VIA[0] / 2 + RR.CLEAR):
            R.g.novia[k] = 1
        n += 1
        rows.append("%s r %.2f" % (fp.GetReference(), r))
    out("copper: SMA legs' circles kept clear on every layer (F.Cu open to the jack's own net and GND) for %d jacks (%s)" % (n, ", ".join(rows)), flush=True)
    return n


def lane_returns(R, C, out=print):
    fast = _fast_vias(R)
    gnd = [R.B(t.GetPosition()) for t in R.board.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"]
    added, left = [], []
    for x, y, net in fast:
        if short(net) not in RETURN_NETS:
            continue
        if any(math.hypot(gx - x, gy - y) <= RETURN_REACH for gx, gy in gnd):
            continue
        spot = None
        for away, radii in ((0.85, (0.95, 0.975, 0.925, 0.9, 0.875, 0.85)), (0.66, (0.8, 0.76, 0.72, 0.69, 0.66))):
            others = [f for f in fast if math.hypot(f[0] - x, f[1] - y) > 1e-6 or f[2] != net]
            for r in radii:
                for k in range(72):
                    a = k * math.pi / 36
                    px, py = x + r * math.cos(a), y + r * math.sin(a)
                    if _free(R, C, px, py, fast=others + [(x, y, net)], away=min(away, r - 1e-3)):
                        spot = (px, py)
                        break
                if spot:
                    break
            if spot:
                break
        if spot:
            R.via("GND", *spot)
            gnd.append(spot)
            added.append("%s at (%.2f, %.2f): (%.2f, %.2f), %.2f mm" % (short(net), x, y, spot[0], spot[1],
                                                                       math.hypot(spot[0] - x, spot[1] - y)))
        else:
            cnt = collections.Counter()
            for k in range(0, 72, 3):
                a = k * math.pi / 36
                w = []
                _free(R, C, x + 0.9 * math.cos(a), y + 0.9 * math.sin(a), why=w, fast=[], away=0.0)
                for q in set(w):
                    cnt[q] += 1
            left.append("%s at (%.2f, %.2f): every spot 0.66-0.98 mm out taken (at 0.9 mm: %s)" % (
                short(net), x, y, ", ".join("%s x%d" % kv for kv in cnt.most_common(8))))
    out("copper: lane return vias (plan g7, %s): %d planned%s" % (",".join(RETURN_NETS), len(added),
        "".join("\n   lane return via: " + a for a in added)), flush=True)
    for l in left:
        out("   LANE RETURN LEFT: " + l, flush=True)
    return added, left


def _same_pad(a, b):
    """(agent 19) two pad wrappers for one pad (each _pad call makes a new SWIG object, so `is` never matched)."""
    return a.GetParentFootprint().GetReference() == b.GetParentFootprint().GetReference() and \
        a.GetNumber() == b.GetNumber() and a.GetPosition() == b.GetPosition()


def _pad(R, ref, pin, near=None):
    fp = R.board.FindFootprintByReference(ref)
    if fp is None:
        return None
    ps = [p for p in fp.Pads() if p.GetNumber() == pin]
    if not ps:
        return None
    if near is None:
        return ps[0]
    return min(ps, key=lambda p: math.hypot(R.B(p.GetPosition())[0] - near[0], R.B(p.GetPosition())[1] - near[1]))


def gnd_islands(R, C, out=print):
    """(agent 18's GND islands) rc3_supply.GND_ISLAND_VIAS: a ground via at each listed spot, joined to its pad on the pad's
    layer (gen/routes._lay_cu: each item checked exactly, refused and named if anything is in the way); then for each of
    GND_ISLAND_SEARCH a spot searched 0.45-2.6 mm round the pad, free as an edge via is (_free) and clear of the planned
    rows laid after this point, its 0.25 mm join clear of every other net's copper and of those rows on the pad's layer."""
    import routes as RS
    import rc3_supply as SUP
    laid, left, vias, done = [], [], [], []
    # (Pod layout agent 19) the pads with no via spot: a ground track on the pad's layer to an existing ground via
    joins = getattr(SUP, "GND_ISLAND_TRACKS", []) if os.environ.get("DRONECHIRP_GND_JOINS", "1") == "1" else []
    for ref, pin, near, pts, w in joins:
        p = _pad(R, ref, pin, near)
        if p is None or p.GetNetname() != "GND":
            left.append("%s.%s: no such ground pad" % (ref, pin))
            continue
        L = 0 if p.IsOnLayer(pcbnew.F_Cu) else 2
        ns, nv, ref_ = RS._lay_cu(R, [("track", "GND", L, [tuple(q) for q in pts], w)])
        if ref_:
            left.append("%s.%s: its ground track (%d of %d segments laid): %s" % (ref, pin, ns, len(pts) - 1,
                                                                                 "; ".join(ref_)))
        else:
            done.append(p)
            laid.append("%s.%s ground track %s, %.2f mm wide, to (%.2f, %.2f)" % (ref, pin, RR.LAYERS[L], w, pts[-1][0],
                                                                                 pts[-1][1]))
    for ref, pin, near, pts, w in getattr(SUP, "PAD_JOIN_TRACKS", []) if joins else []:
        p = _pad(R, ref, pin, near)                   # (agent 19: a moved part's pads, joined on their own layer)
        if p is None:
            continue
        px, py = R.B(p.GetPosition())
        if math.hypot(px - pts[0][0], py - pts[0][1]) > 0.05:
            continue                                  # (the part is not where these were drawn: another placement)
        L = 0 if p.IsOnLayer(pcbnew.F_Cu) else 2
        ns, nv, ref_ = RS._lay_cu(R, [("track", p.GetNetname(), L, [tuple(q) for q in pts], w)])
        if ref_:
            left.append("%s.%s: its join (%d of %d segments laid): %s" % (ref, pin, ns, len(pts) - 1, "; ".join(ref_)))
        else:
            if p.GetNetname() == "GND":
                done.append(p)
            laid.append("%s.%s join on %s, %.2f mm wide, to (%.2f, %.2f)" % (ref, pin, RR.LAYERS[L], w, pts[-1][0],
                                                                             pts[-1][1]))
    for ref, pin, dx, dy, near in getattr(SUP, "GND_ISLAND_VIAS", []):
        p = _pad(R, ref, pin, near)
        if p is None or p.GetNetname() != "GND":
            left.append("%s.%s: no such ground pad" % (ref, pin))
            continue
        if any(_same_pad(q, p) for q in done):
            continue                              # (an earlier entry gave this pad its via)
        px, py = R.B(p.GetPosition())
        L = 0 if p.IsOnLayer(pcbnew.F_Cu) else 2
        v = (round(px + dx, 3), round(py + dy, 3))
        if any(t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND" and math.hypot(R.B(t.GetPosition())[0] - v[0],
               R.B(t.GetPosition())[1] - v[1]) <= 0.3 for t in R.board.GetTracks()) and not any(
               math.hypot(q[0] - v[0], q[1] - v[1]) <= 0.15 for q in vias):
            done.append(p)                        # (a ground via there already: rc3_supply.gnd_pad_vias's, agent 18)
            laid.append("%s.%s: a ground via within 0.3 mm of (%.2f, %.2f) already" % (ref, pin, v[0], v[1]))
            continue
        old = next((q for q in vias if math.hypot(q[0] - v[0], q[1] - v[1]) <= 0.15), None)
        cu = [] if old else [("via", "GND", v)]
        v = old or v
        cu.append(("track", "GND", L, [(px, py), v], 0.25))
        ns, nv, ref_ = RS._lay_cu(R, cu)
        if nv:
            vias.append(v)
        if ref_:
            left.append("%s.%s: %s" % (ref, pin, "; ".join(ref_)))
            if nv:                                # (the via stands, its join refused: take it out again)
                left[-1] += " (its via taken out again)"
                i_ = R.by_net["GND"][-1]
                R._kill(i_)
                vias.pop()
        else:
            done.append(p)
            laid.append("%s.%s via (%.2f, %.2f)%s, %s join" % (ref, pin, v[0], v[1], " (shared)" if old else "",
                                                               RR.LAYERS[L]))
    rows = _later_rows()
    fast = _fast_vias(R)
    for ref, pin, near in getattr(SUP, "GND_ISLAND_SEARCH", []):
        p = _pad(R, ref, pin, near)
        if p is None or p.GetNetname() != "GND":
            left.append("%s.%s: no such ground pad" % (ref, pin))
            continue
        if any(_same_pad(q, p) for q in done):
            continue
        px, py = R.B(p.GetPosition())
        L = 0 if p.IsOnLayer(pcbnew.F_Cu) else 2
        spot, why = None, collections.Counter()
        for r in [0.45 + 0.05 * i for i in range(44)]:
            for k in range(36):
                a = k * math.pi / 18
                x, y = px + r * math.cos(a), py + r * math.sin(a)
                if not _soft_clear(rows, x, y):
                    why["a later planned row"] += 1
                    continue
                w = []
                if not _free(R, C, x, y, why=w, fast=fast):
                    for q in set(w):
                        if not q.startswith(("%s.%s" % (ref, pin), "via ban")):
                            why[q] += 1
                    # (the via ban round the pad itself is expected near it; a ground via may not stand in the pad)
                    continue
                jw = []
                RS._clear_of([c for c in C.near(L, (x + px) / 2, (y + py) / 2) + C.near(L, x, y) + C.near(L, px, py)
                              if c[0] != "GND"], "GND", (px, py), (x, y), 0.125 + 0.15, jw)
                if jw or any(not _soft_clear([rw], (x + px) / 2, (y + py) / 2) for rw in rows if rw[0] == L):
                    why["the join: " + (jw[0] if jw else "a later planned row")] += 1
                    continue
                spot = (round(x, 3), round(y, 3))
                break
            if spot:
                break
        if spot:
            ns, nv, ref_ = RS._lay_cu(R, [("via", "GND", spot), ("track", "GND", L, [(px, py), spot], 0.25)])
            if ref_:
                left.append("%s.%s: %s" % (ref, pin, "; ".join(ref_)))
            else:
                laid.append("%s.%s via (%.2f, %.2f) found %.2f mm out, %s join" % (ref, pin, spot[0], spot[1],
                            math.hypot(spot[0] - px, spot[1] - py), RR.LAYERS[L]))
        else:
            left.append("%s.%s at (%.2f, %.2f): no spot within 2.6 mm (%s)" % (ref, pin, px, py, ", ".join(
                "%s x%d" % kv for kv in why.most_common(6))))
    out("copper: GND islands (agent 18's list): %d pads given a ground via%s" % (len(laid), "".join(
        "\n   GND island via: " + l for l in laid)), flush=True)
    for l in left:
        out("   GND ISLAND LEFT: " + l, flush=True)
    return laid, left


# (the coordinator's ruling, 2026-12-09, DECISIONS.md RC3 "Four finish questions": "J701/J801 edge gaps: add the ground
# vias at (74.6, 33.8) and (5.4, 33.8)"; inside the EM-verified GNSS launches, so both launch boxes go on S6's list.
# Pod layout agent 19: laid as planned copper with the edge vias, so every seed has them)
RULED_VIAS = (("J801's slot-side gap", (74.6, 33.8)), ("J701's slot-side gap", O.bp((5.4, 33.8))))


def ruled_vias(R, out=print):
    import routes as RS
    if os.environ.get("DRONECHIRP_RULED_VIAS", "1") != "1":
        return
    for why, v in RULED_VIAS:
        ns, nv, ref_ = RS._lay_cu(R, [("via", "GND", v)])
        out("copper: ruled edge via %s at (%.2f, %.2f): %s" % (why, v[0], v[1], "laid" if nv else "REFUSED: " +
                                                                  "; ".join(ref_)), flush=True)


def run(R, pads):
    if os.environ.get("DRONECHIRP_EDGE_PLAN", "1") != "1":
        return
    C = Copper(R)
    ruled_vias(R)                               # (agent 19: the coordinator's two, before the edge walk sees the gaps)
    C = Copper(R)
    edge_vias(R, pads, C)                       # (first: a ground via may stand inside an SMA's legs' circle)
    lane_returns(R, C)
    sma_keep(R)
    if os.environ.get("DRONECHIRP_EDGE_STOP"):
        R.board.Save(os.environ["DRONECHIRP_EDGE_STOP"])
        print("router: DRONECHIRP_EDGE_STOP: board saved after the edge plan -> %s" % os.environ["DRONECHIRP_EDGE_STOP"],
              flush=True)
        sys.exit(0)


def late(R, pads):
    """After the plan's rows (and a DRONECHIRP_TRIAL_PLAN trial), before the sense lines and the rails: agent 18's GND
    islands, on the whole plan (their spots were found on pb8's planned board)."""
    if os.environ.get("DRONECHIRP_EDGE_PLAN", "1") != "1":
        return
    gnd_islands(R, Copper(R))
