"""stitch_rc3.py IN OUT [--only ep,lanes,ret,shunt,edge,fast,grid,cavity,pads,pour,tp] -- (Pod layout agent 12, 2026-12-02; RC3_PLAN section 5 step 8,
the coordinator's stitch step) ground stitching vias ADDED to a routed, filled RC3 board, then every zone refilled with the
board's own rules (its .kicad_pro/.kicad_dru beside IN are copied beside OUT).  KiCad's Python, DRONECHIRP_REV=rc3.

Each via is gen/stitch.Free's: 0.45/0.25 mm, 0.17 mm from every other net's track and pad on every layer, 0.25 mm hole to
hole, inside In1's ground fill by its radius, outside the GNSS cans, the filter banks' keep-outs and every rule area that
bans vias; a supply pour fills round it.  No other net's copper is touched.  In this order:
  lanes  S6's P30 rule 2 (2026-12-02) for G0_MQ, G0_MQB, G1_MQ, G1_MQB, RX0_P/N, RX1_P/N: a ground via within LANE_REACH
         (0.85 mm) of each of their vias, AWAY_MIN (0.66) or more off every fast via, the spot that balances a P/N via
         pair first (the point on the far side of the pair's axis from the other leg, mirrored);
  shunt  each RF shunt part's ground pad (two pads, one GND, the other in the RF class): a via whose centre is within
         SHUNT_TO (0.3 mm) of the pad's edge (tools/rc3/checks.py shunt_gnd, audit row 67);
  edge   along the outline and every slot: a ground via within EDGE_BAND (1.5 mm) of the edge at least every
         EDGE_PITCH (4.0 mm) (checks.py edge_stitch, audit row 63);
  fast   every point of every RF and DIFF class track within FAST_MM (3.0 mm, lambda/10 at 5 GHz) of a ground via
         (tools/rules_check.py stitch: JLCPCB's multilayer guide);
  grid   every point 1.5 mm or more inside the outline within GRID_MM (6.0 mm) of a ground via (the same rule, at large).
Prints what each step added and what found no room (listed, with the spot).

(agent 23, 2026-12-11, the coordinator's ruling on finish rehearsal f1) The guard: KiCad's nets in pieces are counted
before and after (tools/rc3/kicad_pieces.py, refilled, as tools/rc3/fence_vias.py does).  If a net has more links after,
the new vias that lie in that net's copper on the input board (its fill on any layer, or its track or pad, within the
via's pad radius + REACH) are taken out and the board refilled, round by round with REACH growing, until no net has more
links than before; then they go back in halves (a half is kept when the count stays no worse), so only the vias that
split a net stay out, and those are printed.  (f1: a P2C_CLK_N return via at (61.04, 22.63) cut +2V5_CML's F.Cu
fill by R496.2.)  Exit 1 if a net still has more links (do not use the board), else 0."""
import fnmatch, json, math, os, shutil, sys

M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [(os.environ.get("DRONECHIRP_FINISH_GEN") or M + "/gen"), M + "/tools", M + "/tools/rc3"]
import pcbnew                       # noqa: E402
import board_frame                  # noqa: E402
import board_info as BI             # noqa: E402
import stitch as ST                 # noqa: E402
import kicad_pieces as KP           # noqa: E402

LANE_NETS = ("G0_MQ", "G0_MQB", "G1_MQ", "G1_MQB", "RX0_P", "RX0_N", "RX1_P", "RX1_N")
LANE_REACH, LANE_AWAY = 0.85, 0.66
RET_REACH = 1.0
GND_PAD_MAX = 3.0          # (agent 17) tools/rc3/checks.py GND_PAD_MAX
POUR_VIAS, POUR_REACH = 2, 1.5   # (agent 17) checks.py EP_POUR's TPS22975 row
TP_LEG = 1.5               # (agent 17) checks.py tp_ground: an MMCX leg's ground via within this
SHUNT_TO = 0.3
EDGE_BAND, EDGE_PITCH = 1.5, 4.0
FAST_MM, GRID_MM = 3.0, 6.0
GUARD_REACH = (0.0, 0.3, 0.8, 1.5)   # mm past a new via's pad to a split net's copper, round by round (the guard)
mm, FM = pcbnew.ToMM, pcbnew.FromMM
OX, OY = BI.ORIGIN


def classes(pro):
    d = json.load(open(pro))
    pats = d["net_settings"].get("netclass_patterns", [])
    assign = d["net_settings"].get("netclass_assignments") or {}

    def of(net):
        if net in assign:
            v = assign[net]
            return v[0] if isinstance(v, list) else v
        for p in pats:
            if fnmatch.fnmatchcase(net, p["pattern"]) or fnmatch.fnmatchcase(net.split("/")[-1], p["pattern"]):
                return p["netclass"]
        return "Default"
    return of


def main():
    a = sys.argv[1:]
    only = None
    if "--only" in a:
        k = a.index("--only"); only = set(a[k + 1].split(",")); del a[k:k + 2]
    src, dst = os.path.abspath(a[0]), os.path.abspath(a[1])
    board_frame.need_generator_frame(src, BI, "stitch_rc3")
    for ext in (".kicad_pro", ".kicad_dru"):
        p = os.path.splitext(src)[0] + ext
        if os.path.exists(p):
            shutil.copy(p, os.path.splitext(dst)[0] + ext)
    of = classes(os.path.splitext(src)[0] + ".kicad_pro")
    pieces0 = KP.pieces(src, refill=True)
    b = pcbnew.LoadBoard(src)
    pcbnew.KIID.SeedGenerator(5041)
    old_vias = set(v.m_Uuid.AsString() for v in b.GetTracks() if v.GetClass() == "PCB_VIA")
    F = ST.Free(b)
    gxy = lambda: [(mm(v.GetPosition().x), mm(v.GetPosition().y)) for v in F.vias if v.GetNetCode() == F.code]
    fast_v = [(mm(v.GetPosition().x), mm(v.GetPosition().y), v.GetNetname()) for v in F.vias
              if v.GetNetCode() != F.code and (of(v.GetNetname()) in ("RF", "DIFF") or
                                               v.GetNetname().split("/")[-1] in LANE_NETS)]
    report = {}

    def away(px, py, d=LANE_AWAY):
        return all(math.hypot(px - x, py - y) >= d - 1e-6 for x, y, _ in fast_v)

    def try_ring(x, y, radii, n=72, cond=None):
        for r in radii:
            for k in range(n):
                t = 2 * math.pi * k / n
                px, py = x + r * math.cos(t), y + r * math.sin(t)
                if (cond is None or cond(px, py)) and F.ok(px, py):
                    return px, py
        return None

    def near_gnd(x, y, r):
        return any(math.hypot(x - gx, y - gy) <= r + 1e-6 for gx, gy in gxy())

    # ---- exposed pads: the via count tools/rc3/checks.py's EP_MIN asks (audit item 9: the TPS7A94s and HD3SS3212s had
    # none; the 3 x 3 mm QFNs one), inside the pad, 0.65 mm apart or more, each 0.1 mm inside the pad's edge
    if only is None or "ep" in only:
        # (agent 19: ADL5904 2, the coordinator's EP ruling of 2026-12-09 (checks.py EP_MIN); the stitch only adds)
        need_of = dict(TPS7A94=4, HD3SS3212=3, LMK1D1204=5, INA3221=5, ADCLK944=4, NB7V52M=4, ADL5904=2)
        add, short_ = 0, []
        for fp in b.GetFootprints():
            val = fp.GetValue()
            need = next((n for k, n in need_of.items() if k in val), None)
            if need is None or not fp.GetReference()[:1] in "UQ":
                continue
            for pd in fp.Pads():
                if pd.GetNetname() != "GND" or pd.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                    continue
                bb = pd.GetBoundingBox()
                w, h = mm(bb.GetWidth()), mm(bb.GetHeight())
                if min(w, h) < 0.9:
                    continue
                L = pcbnew.B_Cu if pd.IsOnLayer(pcbnew.B_Cu) and not pd.IsOnLayer(pcbnew.F_Cu) else pcbnew.F_Cu
                poly = pd.GetEffectivePolygon(L)
                r_ = ST.VIA_D / 2 + 0.1

                def inside(px, py):
                    return all(poly.Contains(pcbnew.VECTOR2I(FM(px + r_ * math.cos(k * math.pi / 4)),
                                                             FM(py + r_ * math.sin(k * math.pi / 4)))) for k in range(8)) \
                        and poly.Contains(pcbnew.VECTOR2I(FM(px), FM(py)))
                have = [v for v in F.vias if v.GetNetCode() == F.code and pd.HitTest(v.GetPosition())]
                got = len(have)
                cx, cy = mm(bb.GetCenter().x), mm(bb.GetCenter().y)
                pts = sorted({(round(cx + i * 0.05, 3), round(cy + j * 0.05, 3)) for i in range(-int(w / 0.1) - 1, int(w / 0.1) + 2)
                              for j in range(-int(h / 0.1) - 1, int(h / 0.1) + 2)},
                             key=lambda q: (round(math.hypot(q[0] - cx, q[1] - cy), 1), q))
                placed = [(mm(v.GetPosition().x), mm(v.GetPosition().y)) for v in have]
                # spread: each new via the farthest-from-the-others spot that is inside and free
                while got < need:
                    best = None
                    for px, py in pts:
                        if not inside(px, py):
                            continue
                        dmin = min([math.hypot(px - a_, py - b_) for a_, b_ in placed] or [9.0])
                        if dmin < 0.65:
                            continue
                        if best is not None and dmin <= best[0]:
                            continue
                        if F.ok(px, py):
                            best = (dmin, px, py)
                    if best is None:
                        break
                    F.place(best[1], best[2])
                    placed.append((best[1], best[2]))
                    got += 1
                    add += 1
                if got < need:
                    short_.append("%s %s %d of %d" % (fp.GetReference(), val, got, need))
                break
        report["ep"] = (add, short_)
        print("stitch_rc3: exposed pads: %d ground vias added; %d pads short%s" % (
            add, len(short_), (": " + ", ".join(short_)) if short_ else ""), flush=True)

    # ---- lanes: S6's rule 2
    if only is None or "lanes" in only:
        add, left = 0, []
        lv = [(mm(v.GetPosition().x), mm(v.GetPosition().y), v.GetNetname()) for v in F.vias
              if v.GetNetname().split("/")[-1] in LANE_NETS]
        for x, y, n in lv:
            if near_gnd(x, y, LANE_REACH):
                continue
            short = n.split("/")[-1]
            mate = short[:-1] + ("N" if short.endswith("P") else "P") if short.startswith("RX") else \
                (short[:-1] if short.endswith("B") else short + "B")
            mates = [(u, w) for u, w, m in lv if m.split("/")[-1] == mate and math.hypot(u - x, w - y) < 1.5]
            spot = None
            if mates:                               # the far side of the pair's axis from the mate: the pair symmetric
                u, w = min(mates, key=lambda q: math.hypot(q[0] - x, q[1] - y))
                d = math.hypot(x - u, y - w) or 1.0
                ux, uy = (x - u) / d, (y - w) / d
                for r in (0.75, 0.7, 0.8, 0.85, 0.68):
                    for s in (0.0, 0.25, -0.25, 0.5, -0.5):
                        px, py = x + ux * r - uy * s * r, y + uy * r + ux * s * r
                        if math.hypot(px - x, py - y) <= LANE_REACH and away(px, py) and F.ok(px, py):
                            spot = (px, py)
                            break
                    if spot:
                        break
            if spot is None:
                spot = try_ring(x, y, (0.75, 0.7, 0.8, 0.85, 0.68), cond=lambda px, py: away(px, py))
            if spot is None:
                left.append("%s (%.2f, %.2f)" % (short, x - OX, y - OY))
                continue
            F.place(*spot)
            add += 1
        report["lanes"] = (add, left)
        print("stitch_rc3: lanes: %d of %d vias given a ground via within %.2f mm; %d with no room%s" % (
            add, len(lv), LANE_REACH, len(left), (": " + ", ".join(left)) if left else ""), flush=True)

    # ---- ret (Pod layout agent 16, 2026-12-08): every via of a net sim/pi/cavity.py counts as fast (its FAST pattern:
    # the clocks, lanes, injection and loop lines, the reference's SQ_ nets) that has no ground via within RET_REACH
    # gets one, LANE_AWAY or more off every other fast via: the return path where the signal changes planes, and the
    # short that pins a ground cavity's mode down at the via (pb2: In1-In2 at 11.19 GHz driven by SQ_N's and SQ_P's
    # vias, In1-In3 by CLK_Q2P's)
    if only is None or "ret" in only:
        import re as _re
        FASTRX = _re.compile(r"(CLK_Q|U103-Q|U1401-Q|TX\d_|RX\d_|REFCLK|P2C_CLK|G\d_N1|INJ\d|LOOP\d|CLK_FO|CLK_SM|SQ_|"
                             r"RFOUT|DCU|HDOUT|HDIN|SD_|CLK_5G|LMX)", _re.I)
        allf = [(mm(v.GetPosition().x), mm(v.GetPosition().y), v.GetNetname()) for v in F.vias
                if v.GetNetCode() != F.code and FASTRX.search(v.GetNetname())]
        add, left = 0, []
        for x, y, n in allf:
            if near_gnd(x, y, RET_REACH):
                continue
            spot = try_ring(x, y, (0.7, 0.75, 0.8, 0.85, 0.9, 1.0), cond=lambda px, py: all(
                math.hypot(px - u, py - w) >= LANE_AWAY - 1e-6 for u, w, _ in allf))
            if spot is None:
                left.append("%s (%.2f, %.2f)" % (n.split("/")[-1], x - OX, y - OY))
                continue
            F.place(*spot)
            add += 1
        report["ret"] = (add, left)
        print("stitch_rc3: ret: %d of %d fast vias given a ground via within %.2f mm; %d with no room%s" % (
            add, len(allf), RET_REACH, len(left), (": " + ", ".join(left)) if left else ""), flush=True)

    # ---- shunt parts' ground pads
    if only is None or "shunt" in only:
        add, left = 0, []
        for fp in b.GetFootprints():
            pads = [p for p in fp.Pads() if p.IsOnCopperLayer()]
            if len(pads) != 2:
                continue
            for g, o in ((pads[0], pads[1]), (pads[1], pads[0])):
                if g.GetNetname() != "GND" or of(o.GetNetname()) != "RF":
                    continue
                L = pcbnew.B_Cu if g.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu
                poly = g.GetEffectivePolygon(L)
                ol = poly.Outline(0)
                pts = [(mm(ol.CPoint(j).x), mm(ol.CPoint(j).y)) for j in range(ol.PointCount())]

                def dpad(px, py):
                    q = pcbnew.VECTOR2I(FM(px), FM(py))
                    if poly.Contains(q):
                        return 0.0
                    return min(math.hypot(px - (ax + (bx - ax) * t), py - (ay + (by - ay) * t))
                               for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1])
                               for t in [max(0.0, min(1.0, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) /
                                                      (((bx - ax) ** 2 + (by - ay) ** 2) or 1e-12)))])
                have = [v for v in gxy() if dpad(*v) <= SHUNT_TO]
                if have:
                    continue
                cx, cy = mm(g.GetPosition().x), mm(g.GetPosition().y)
                spot = None
                for r in (0.45, 0.55, 0.65, 0.75, 0.35):
                    for k in range(48):
                        t = 2 * math.pi * k / 48
                        px, py = cx + r * math.cos(t), cy + r * math.sin(t)
                        if dpad(px, py) <= SHUNT_TO and away(px, py, 0.6) and F.ok(px, py):
                            spot = (px, py)
                            break
                    if spot:
                        break
                if spot is None:
                    left.append("%s.%s" % (fp.GetReference(), g.GetNumber()))
                    continue
                F.place(*spot)
                add += 1
        report["shunt"] = (add, left)
        print("stitch_rc3: shunt parts: %d ground vias at their ground pads (within %.1f mm of the edge); %d with no room%s" % (
            add, SHUNT_TO, len(left), (": " + ", ".join(left)) if left else ""), flush=True)

    # ---- the edges
    if only is None or "edge" in only:
        segs = []
        for d in b.GetDrawings():
            if d.GetLayer() == pcbnew.Edge_Cuts and d.GetClass() == "PCB_SHAPE":
                if d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
                    segs.append(((mm(d.GetStart().x), mm(d.GetStart().y)), (mm(d.GetEnd().x), mm(d.GetEnd().y))))
                elif d.GetShape() == pcbnew.SHAPE_T_RECT:
                    x0, y0, x1, y1 = mm(d.GetStart().x), mm(d.GetStart().y), mm(d.GetEnd().x), mm(d.GetEnd().y)
                    segs += [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
        add, gaps = 0, []
        for (ax, ay), (bx, by) in segs:
            L = math.hypot(bx - ax, by - ay)
            if L < 1e-6:
                continue
            ux, uy = (bx - ax) / L, (by - ay) / L
            n = max(1, int(L / 0.5))
            for k in range(n + 1):
                x, y = ax + ux * L * k / n, ay + uy * L * k / n
                if near_gnd_edge(gxy(), x, y, (ax, ay), (bx, by)):
                    continue
                spot = None
                for off in (0.8, 1.0, 0.65, 1.2, 1.4):
                    for sgn in (1, -1):
                        for s in (0.0, 0.5, -0.5, 1.0, -1.0, 1.5, -1.5):
                            px, py = x - uy * off * sgn + ux * s, y + ux * off * sgn + uy * s
                            if away(px, py, 0.85) and F.ok(px, py):
                                spot = (px, py)
                                break
                        if spot:
                            break
                    if spot:
                        break
                if spot:
                    F.place(*spot)
                    add += 1
                else:
                    gaps.append((round(x - OX, 1), round(y - OY, 1)))
        report["edge"] = (add, gaps)
        print("stitch_rc3: edges: %d ground vias added within %.1f mm of the outline and slots; %d edge points with no "
              "room within %.1f mm (%s)" % (add, EDGE_BAND, len(gaps), EDGE_PITCH / 2,
                                            ", ".join("(%.1f, %.1f)" % g for g in gaps[:12])), flush=True)

    # ---- fast and RF tracks
    if only is None or "fast" in only:
        add, miss = 0, []
        for t in b.GetTracks():
            if t.GetClass() != "PCB_TRACK" or of(t.GetNetname()) not in ("RF", "DIFF"):
                continue
            ax, ay, bx, by = mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y)
            L = math.hypot(bx - ax, by - ay)
            n = max(1, int(L / 0.5))
            for k in range(n + 1):
                x, y = ax + (bx - ax) * k / n, ay + (by - ay) * k / n
                if near_gnd(x, y, FAST_MM):
                    continue
                spot = try_ring(x, y, (0.8, 1.2, 1.6, 2.0, 2.4), n=36, cond=lambda px, py: away(px, py, 0.85))
                if spot:
                    F.place(*spot)
                    add += 1
                else:
                    miss.append((t.GetNetname().split("/")[-1], round(x - OX, 1), round(y - OY, 1)))
        report["fast"] = (add, miss)
        print("stitch_rc3: fast and RF tracks: %d ground vias added (every point within %.1f mm); %d points with no room%s"
              % (add, FAST_MM, len(miss), (": " + ", ".join("%s (%.1f, %.1f)" % m for m in miss[:15])) if miss else ""),
              flush=True)

    # ---- the board at large
    if only is None or "grid" in only:
        outline = pcbnew.SHAPE_POLY_SET()
        b.GetBoardPolygonOutlines(outline, True)
        bb = outline.BBox()
        x0, y0, x1, y1 = mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom())
        add, miss = 0, []
        y = y0 + 1.5
        while y <= y1 - 1.5:
            x = x0 + 1.5
            while x <= x1 - 1.5:
                inside = all(outline.Contains(pcbnew.VECTOR2I(FM(x + 1.5 * math.cos(k * math.pi / 4) * (k < 8)),
                                                          FM(y + 1.5 * math.sin(k * math.pi / 4) * (k < 8))))
                             for k in range(9))
                if inside and not near_gnd(x, y, GRID_MM):
                    spot = None
                    for r in (0.0, 1.0, 2.0, 3.0):
                        spot = try_ring(x, y, (r,), n=24 if r else 1, cond=lambda px, py: away(px, py, 0.85))
                        if spot:
                            break
                    if spot:
                        F.place(*spot)
                        add += 1
                    else:
                        miss.append((round(x - OX, 1), round(y - OY, 1)))
                x += 2.0
            y += 2.0
        report["grid"] = (add, miss)
        print("stitch_rc3: the board: %d ground vias added (every point within %.0f mm); %d grid points with no room%s" % (
            add, GRID_MM, len(miss), (": " + ", ".join("(%.1f, %.1f)" % m for m in miss[:15])) if miss else ""), flush=True)

    # ---- cavity boxes (the coordinator, 2026-12-11): sim/pi/cavity.py flags a plane pair's patch that resonates near a
    # clock harmonic.  The grid step's 6 mm is half a wavelength at 11.25 GHz in the stack's FR-4, so a patch can ring
    # between its vias (dry3/dry5: In1-In2 at 11.3 GHz under 9e's Q501, board x 65-79, y 38-65).  In each box
    # DRONECHIRP_CAVITY_BOXES names ("x0,y0,x1,y1;..." in board mm), every point within CAVITY_MM (env
    # DRONECHIRP_CAVITY_MM, default 2.5) of a ground via.  A via here stays 0.5 mm off every other net's zone on F.Cu
    # and B.Cu (a drain pour keeps its copper for the heat; a supply pour inside keeps its area).  Only with the env set.
    boxes = [tuple(float(v) for v in t.split(",")) for t in os.environ.get("DRONECHIRP_CAVITY_BOXES", "").split(";")
             if t.strip()]
    if boxes and (only is None or "cavity" in only):
        cav_mm = float(os.environ.get("DRONECHIRP_CAVITY_MM", "2.5"))
        outer = [z.Outline() for z in b.Zones() if z.GetNetCode() != F.code and not z.GetIsRuleArea()
                 and (z.IsOnLayer(pcbnew.F_Cu) or z.IsOnLayer(pcbnew.B_Cu))]

        def off_pours(px, py):
            q = pcbnew.VECTOR2I(FM(px), FM(py))
            return away(px, py, 0.85) and not any(o.Collide(q, FM(0.5)) for o in outer)
        add, miss = 0, []
        for bx0, by0, bx1, by1 in boxes:
            y = by0 + OY
            while y <= by1 + OY + 1e-6:
                x = bx0 + OX
                while x <= bx1 + OX + 1e-6:
                    if not near_gnd(x, y, cav_mm):
                        spot = None
                        for r in (0.0, 0.5, 1.0):
                            spot = try_ring(x, y, (r,), n=16 if r else 1, cond=off_pours)
                            if spot:
                                break
                        if spot:
                            F.place(*spot)
                            add += 1
                        else:
                            miss.append((round(x - OX, 1), round(y - OY, 1)))
                    x += 1.0
                y += 1.0
        report["cavity"] = (add, miss)
        print("stitch_rc3: cavity boxes %s: %d ground vias added (every point within %.1f mm); %d points with no room%s" % (
            os.environ["DRONECHIRP_CAVITY_BOXES"], add, cav_mm, len(miss),
            (": " + ", ".join("(%.1f, %.1f)" % m for m in miss[:15])) if miss else ""), flush=True)

    # ---- pads (Pod layout agent 17, 2026-12-09): every SMD ground pad with a ground via under GND_PAD_MAX mm, centre to
    # centre (tools/rc3/checks.py gnd_pad_via, audit rows 56; pb5: 11 pads 3.0 mm or more away)
    if only is None or "pads" in only:
        add, miss = 0, []
        for fp in b.GetFootprints():
            for pd in fp.Pads():
                if pd.GetNetname() != "GND" or pd.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                    continue
                x, y = mm(pd.GetPosition().x), mm(pd.GetPosition().y)
                if near_gnd(x, y, GND_PAD_MAX - 0.1):
                    continue
                spot = try_ring(x, y, (0.6, 0.8, 1.0, 1.3, 1.6, 2.0, 2.4, 2.8), n=36)
                if spot:
                    F.place(*spot)
                    add += 1
                else:
                    miss.append("%s.%s" % (fp.GetReference(), pd.GetNumber()))
        report["pads"] = (add, miss)
        print("stitch_rc3: ground pads: %d ground vias added (each pad within %.1f mm of one); %d with no room%s" % (
            add, GND_PAD_MAX, len(miss), (": " + ", ".join(miss[:15])) if miss else ""), flush=True)

    # ---- pour (agent 17; the coordinator's ruling on U517): a part in checks.py's EP_POUR (the TPS22975s) has no via in
    # its exposed pad, so its pour needs POUR_VIAS ground vias within POUR_REACH mm of the pad's edge
    if only is None or "pour" in only:
        add, miss = 0, []
        for fp in b.GetFootprints():
            # (agent 19: and the ADS112C04s, U416/U417, the coordinator's ruling: 1 via in the 0.8 mm pad, or this
            # condition; U416's pad stands over +3V3_RF's planned In3 trunk, so no via can go in it)
            if not fp.GetValue().startswith(("TPS22975", "ADS112C04")):
                continue
            eps = [pd for pd in fp.Pads() if pd.GetNetname() == "GND" and pd.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
            if not eps:
                continue
            ep = max(eps, key=lambda q: q.GetBoundingBox().GetWidth() * q.GetBoundingBox().GetHeight())
            if fp.GetValue().startswith("ADS112C04") and any(v.GetNetCode() == F.code and ep.HitTest(v.GetPosition())
                                                              for v in F.vias):
                continue                          # (its via in the pad: the preferred way, met)
            bb = ep.GetBoundingBox()
            cx, cy, hw, hh = mm(bb.GetCenter().x), mm(bb.GetCenter().y), mm(bb.GetWidth()) / 2, mm(bb.GetHeight()) / 2

            def d_edge(px, py):
                return math.hypot(max(abs(px - cx) - hw, 0.0), max(abs(py - cy) - hh, 0.0))
            have = sum(1 for gx, gy in gxy() if 0.0 < d_edge(gx, gy) <= POUR_REACH - 0.05)
            while have < POUR_VIAS:
                radii = [round(min(hw, hh) + 0.4 + 0.1 * k, 2) for k in range(int((max(hw, hh) + POUR_REACH) / 0.1))]
                spot = try_ring(cx, cy, radii, n=48, cond=lambda px, py: 0.35 <= d_edge(px, py) <= POUR_REACH - 0.1)
                if not spot:
                    miss.append(fp.GetReference())
                    break
                F.place(*spot)
                add += 1
                have += 1
        report["pour"] = (add, miss)
        print("stitch_rc3: EP_POUR pads: %d ground vias added (%d within %.1f mm of each pad); %d short%s" % (
            add, POUR_VIAS, POUR_REACH, len(miss), (": " + ", ".join(miss)) if miss else ""), flush=True)

    # ---- tp (agent 17): each MMCX test jack's ground legs with a ground via within TP_LEG mm (checks.py tp_ground)
    if only is None or "tp" in only:
        add, miss = 0, []
        for fp in b.GetFootprints():
            if "MMCX" not in str(fp.GetFPID().GetLibItemName()).upper():
                continue
            for pd in fp.Pads():
                if pd.GetNetname() != "GND" or pd.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                    continue                      # (checks.py tp_ground: the SMD legs; a through-hole leg is its own via)
                x, y = mm(pd.GetPosition().x), mm(pd.GetPosition().y)
                if near_gnd(x, y, TP_LEG - 0.05):
                    continue
                spot = try_ring(x, y, tuple(round(0.7 + 0.1 * k, 2) for k in range(int((TP_LEG - 0.7) / 0.1))), n=48)
                if spot:
                    F.place(*spot)
                    add += 1
                else:
                    miss.append("%s.%s" % (fp.GetReference(), pd.GetNumber()))
        report["tp"] = (add, miss)
        print("stitch_rc3: MMCX legs: %d ground vias added (each within %.1f mm); %d with no room%s" % (
            add, TP_LEG, len(miss), (": " + ", ".join(miss)) if miss else ""), flush=True)

    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(dst)
    tot = sum(v[0] for v in report.values())
    rc, dropped = guard(src, dst, b, old_vias, pieces0)
    print("stitch_rc3: %d ground vias added in all%s -> %s" % (
        tot - len(dropped), (" (%d added, %d taken out by the guard)" % (tot, len(dropped))) if dropped else "", dst),
        flush=True)
    return rc


def guard(src, dst, b, old_vias, pieces0):
    """The nets-in-pieces guard: (exit code, the vias taken out).  Each round takes out every new via within REACH of a
    split net's copper; once no net has more links than before, those vias go back in halves (each half kept if the
    count stays no worse), so only the vias that split a net stay out."""
    links = lambda by: dict((n, len(v)) for n, v in by.items())
    l0 = links(pieces0)
    worse = lambda by: sorted(n for n, k in links(by).items() if k > l0.get(n, 0))
    count = lambda: (b.Save(dst), KP.pieces(dst, refill=True))[1]      # kicad-cli refills the saved copy
    pieces1 = KP.pieces(dst, refill=True)
    new = [v for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and v.m_Uuid.AsString() not in old_vias]
    out, why_of, sb = [], {}, None                  # out: (x, y, width, drill, net) of the vias taken out
    for reach in GUARD_REACH:
        bad = worse(pieces1)
        if not bad:
            break
        if sb is None:
            sb = pcbnew.LoadBoard(src)           # the split nets' copper as it stood before this step's vias
        cu = [L for L in sb.GetEnabledLayers().CuStack()]
        mine = {}
        for n in bad:
            code = sb.GetNetcodeFromNetname(n)
            mine[n] = ([z for z in sb.Zones() if z.GetNetCode() == code and not z.GetIsRuleArea()],
                       [t for t in sb.GetTracks() if t.GetNetCode() == code],
                       [(f.GetReference(), pd) for f in sb.GetFootprints() for pd in f.Pads() if pd.GetNetCode() == code])
        hit = []
        for v in new:
            if v.m_Uuid.AsString() in why_of:
                continue
            p, r = v.GetPosition(), v.GetWidth(pcbnew.F_Cu) // 2 + FM(reach)
            why = None
            for n in bad:
                zs, ts, ps = mine[n]
                short = n.split("/")[-1]
                for z in zs:
                    for L in cu:
                        if z.IsOnLayer(L) and z.GetFilledPolysList(L).Collide(p, r):
                            why = "%s fill on %s" % (short, sb.GetLayerName(L)); break
                    if why:
                        break
                for t in ([] if why else ts):
                    if any(t.IsOnLayer(L) and t.GetEffectiveShape(L).Collide(p, r) for L in cu):
                        why = "%s %s" % (short, "via" if t.GetClass() == "PCB_VIA" else "track"); break
                for ref, pd in ([] if why else ps):
                    if any(pd.IsOnLayer(L) and pd.GetEffectiveShape(L).Collide(p, r) for L in cu):
                        why = "%s pad %s.%s" % (short, ref, pd.GetNumber()); break
                if why:
                    break
            if why:
                hit.append((v, "%s (reach %.1f mm)" % (why, reach)))
        for v, why in hit:
            why_of[v.m_Uuid.AsString()] = why
            out.append((v.GetPosition(), v.GetWidth(pcbnew.F_Cu), v.GetDrillValue(), v.GetNet(), why))
            b.Remove(v)
        if hit:
            pieces1 = count()
    if out and not worse(pieces1):
        # put back the innocent ones, in halves
        def put(group):
            vs = []
            for pos, w, d, net, _why in group:
                v = pcbnew.PCB_VIA(b)
                v.SetPosition(pos); v.SetWidth(w); v.SetDrill(d); v.SetViaType(pcbnew.VIATYPE_THROUGH)
                v.Padstack().SetUnconnectedLayerMode(pcbnew.UNCONNECTED_LAYER_MODE_REMOVE_EXCEPT_START_AND_END)
                v.SetNet(net); b.Add(v); vs.append(v)
            return vs
        def culprits(group):
            vs = put(group)
            p = count()
            if not worse(p):
                return []
            for v in vs:
                b.Remove(v)
            if len(group) == 1:
                return group
            h = len(group) // 2
            return culprits(group[:h]) + culprits(group[h:])
        h = len(out) // 2
        guilty = culprits(out[:h]) + culprits(out[h:]) if len(out) > 1 else out
        back = len(out) - len(guilty)
        out = guilty
        if back:
            print("stitch_rc3: guard: %d vias put back (they split nothing)" % back, flush=True)
    for pos, _w, _d, _net, why in out:
        print("stitch_rc3: guard: took out the via at (%.2f, %.2f): %s" % (mm(pos.x) - OX, mm(pos.y) - OY, why), flush=True)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(dst)
    if out:
        pieces1 = KP.pieces(dst, refill=True)
    bad = worse(pieces1)
    name = lambda by: ", ".join(k.split("/")[-1] for k in by) or "none"
    print("stitch_rc3: KiCad's nets in pieces before %d (%s), after %d (%s)%s" % (
        len(pieces0), name(pieces0), len(pieces1), name(pieces1),
        ("  <- MORE: %s; do not use this board" % ", ".join(n.split("/")[-1] for n in bad)) if bad else ""), flush=True)
    return (1 if bad else 0), out


def near_gnd_edge(g, x, y, a, e):
    """A ground via within EDGE_PITCH / 2 along the edge of (x, y) and within EDGE_BAND of the edge's line."""
    ax, ay = a
    bx, by = e
    L = math.hypot(bx - ax, by - ay) or 1.0
    ux, uy = (bx - ax) / L, (by - ay) / L
    for gx, gy in g:
        along = (gx - x) * ux + (gy - y) * uy
        across = abs(-(gx - x) * uy + (gy - y) * ux)
        if abs(along) <= EDGE_PITCH / 2 and across <= EDGE_BAND:
            return True
    return False


if __name__ == "__main__":
    sys.exit(main())
