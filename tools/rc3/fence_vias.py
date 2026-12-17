#!/usr/bin/env python3
"""fence_vias.py IN OUT [--rounds N] [--nets A,B] -- (helper to Pod layout agent 20, 2026-12-09; the coordinator's ruling
"Agent 20's two follow-ups": "The finish adds fence vias along RF runs where they fit, at item 17's 1.2 mm a side")
ground fence vias ADDED along the outer RF runs of a routed, filled RC3 board, for each RF-class net that
tools/rc3/checks.py rule 26 (fence_density) lists under its gate, then every zone refilled.  KiCad's Python,
DRONECHIRP_REV=rc3; the board's own .kicad_pro/.kicad_dru (and checks/) beside IN are copied beside OUT.

Where: each failing net's F.Cu/B.Cu track of checks.FENCE_MIN_W (0.25 mm) or wider, joined into runs (checks._chains);
along each side of a run, a spot every FENCE_PITCH (1.2 mm, RC3_PLAN item 17), FENCE_OFF from the centre line
(gen/routes.py's fence: the track's half width + the coplanar gap RF_GAP 0.25 + 0.45, so the via's pad clears the gap),
and the router's via, 0.45/0.25 (gen/stitch.VIA_D, VIA_DRILL; gen/routes' fences use it).  A spot an existing ground via
(or plated ground hole) within SERVED of serves is skipped.  Each spot has variants (a little farther out, a little
along the run), tried in turn.  A via may go only where:
  - it lands on a GND fill on the run's layer and on the ground plane next to it (In1 under F.Cu, In4 over B.Cu): its
    hole's ring (the centre and 0.125 mm round it) inside the fill as it stands, so the refill joins it;
  - on every layer it passes, no other net's copper is within its pad's radius + CLEAR (0.17 mm): no track, pad or via,
    and no other net's fill (a supply pour is not cut for a fence);
  - its hole is DRILL_GAP (0.25 mm) from every other hole, and no rule area that bans vias covers it.
Then KiCad's DRC (the board's own rules, zones refilled) decides, as tools/rc3/grow_vias.py's: every via a clearance,
hole or short item names is taken out and its next variant tried, round by round; a last sweep takes out any new via DRC
still names.  Nothing of any other net is added, moved or removed.

Prints per net: fence_density before and after (checks.py's own figure), vias added, spots refused and why; the vias
added inside each EM-verified box (RC3_PLAN section 4's kept boxes, tools/rc3/plan_in.py's BOXES, and the four RF
launches), listed for S6; and KiCad's nets in pieces before and after (tools/rc3/kicad_pieces.py, refilled), which
must not grow."""
import collections, json, math, os, shutil, subprocess, sys, tempfile

M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(M, "tools", "rc3")
sys.path[:0] = [(os.environ.get("DRONECHIRP_FINISH_GEN") or M + "/gen"), M + "/tools", HERE]
import pcbnew                       # noqa: E402
import board_frame                  # noqa: E402
import grow_vias as GV              # noqa: E402  (drc(), DRC_KINDS: the same DRC-undo loop)
import kicad_pieces as KP           # noqa: E402
sys.argv.append("--inside")         # (checks.py re-runs itself in KiCad's Python unless it already is)
import checks as C                  # noqa: E402
sys.argv.remove("--inside")

FENCE_PITCH = 1.2                   # mm a side (RC3_PLAN item 17; gen/routes.FENCE_PITCH)
RF_GAP = 0.25                       # mm, the coplanar gap (sim/rf_lines.RF_GAP)
FENCE_EXTRA = 0.45                  # mm past the gap to the via's centre (gen/routes.FENCE_OFF = RF_W/2 + RF_GAP + 0.45)
VIA_D, VIA_DRILL = 0.45, 0.25       # the router's via (gen/stitch.VIA_D, VIA_DRILL)
CLEAR = 0.17                        # mm, the via's pad to other nets' copper (gen/stitch.CLEAR; the rules ask 0.15)
DRILL_GAP = 0.25                    # mm hole to hole (gen/stitch.DRILL_GAP)
SERVED = 0.6                        # mm: an existing ground via or plated ground hole this near a spot serves it
OUT_STEPS = (0.0, 0.1, 0.2, 0.3)    # mm farther out than FENCE_OFF (kept within checks.FENCE_REACH - 0.05)
ALONG = (0.0, 0.3, -0.3, 0.55, -0.55)   # mm along the run (half the pitch at most: the next spot covers the rest)
# RC3_PLAN section 4's kept (EM-verified) boxes, board mm (tools/rc3/plan_in.py BOXES), and the four RF launches (OUT A,
# OUT B, GNSS IN 0 and 1: each jack's centre +-4 mm, from the board)
BOXES = {"bankA": (0.5, 68.0, 33.0, 109.5), "bankB": (47.0, 68.0, 79.5, 109.5), "lineA": (9.0, 109.5, 19.0, 155.5),
         "lineB": (61.0, 109.5, 71.0, 155.5), "legs0": (5.0, 50.0, 26.0, 68.0), "legs1": (54.0, 50.0, 75.0, 68.0),
         "lane0": (18.0, 26.0, 38.0, 60.0), "lane1": (42.0, 26.0, 62.0, 60.0)}
LAUNCHES = ("J201", "J301", "J701", "J801")
LAUNCH_R = 4.0
mm, FM = pcbnew.ToMM, pcbnew.FromMM


def fence_rows(board):
    """checks.py rule 26 on the board: its rows (net, per_mm, ...) and its median."""
    with tempfile.TemporaryDirectory(dir=os.path.dirname(board)) as t:
        j = os.path.join(t, "fd.json")
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONHOME", "PYTHONPATH", "LD_LIBRARY_PATH")}
        subprocess.run(["python3", os.path.join(HERE, "checks.py"), board, "--only", "fence_density", "--report", "--json", j],
                       cwd=M, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
        d = json.load(open(j))
    r = [x for x in d["rules"] if x["name"] == "fence_density"][0]
    return r.get("items", []), r.get("median"), r["status"]


def main():
    a = sys.argv[1:]
    rounds, only = 6, None
    if "--rounds" in a:
        k = a.index("--rounds"); rounds = int(a[k + 1]); del a[k:k + 2]
    if "--nets" in a:
        k = a.index("--nets"); only = set(a[k + 1].split(",")); del a[k:k + 2]
    src, dst = os.path.abspath(a[0]), os.path.abspath(a[1])
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for ext in (".kicad_pro", ".kicad_dru"):
        shutil.copy(os.path.splitext(src)[0] + ext, os.path.splitext(dst)[0] + ext)
    cdir = os.path.join(os.path.dirname(src), "checks")
    if os.path.isdir(cdir):
        shutil.copytree(cdir, os.path.join(os.path.dirname(dst), "checks"), dirs_exist_ok=True)
    shutil.copy(src, dst)
    pieces0 = KP.pieces(dst, refill=True)
    rows0, med0, _st = fence_rows(dst)
    want = [r for r in rows0 if r["fail"] and (only is None or r["net"] in only)]
    print("fence_vias: %d RF nets measured, %d under %.1f a mm (median %.2f); fencing %s" % (
        len(rows0), sum(r["fail"] for r in rows0), C.FENCE_MIN, med0 or 0.0, ", ".join(r["net"] for r in want) or "none"),
        flush=True)
    b = pcbnew.LoadBoard(dst)
    cx, cy = board_frame.corner(dst)
    P = lambda x, y: pcbnew.VECTOR2I(FM(x + cx), FM(y + cy))
    stack = list(b.GetEnabledLayers().CuStack())
    F, B_ = stack[0], stack[-1]
    plane = {F: stack[1], B_: stack[-2]}
    gnd = b.GetNetInfo().GetNetItem("GND")
    code = gnd.GetNetCode()
    # the runs: each wanted net's outer track, FENCE_MIN_W or wider, chained
    names = set(r["net"] for r in want)
    runs = collections.defaultdict(list)          # (net, layer) -> [(a, e, w)]
    for t in b.GetTracks():
        if t.GetClass() not in ("PCB_TRACK", "PCB_ARC") or t.GetLayer() not in (F, B_):
            continue
        n = t.GetNetname().split("/")[-1]
        w = mm(t.GetWidth())
        if n not in names or w < C.FENCE_MIN_W - 1e-6:
            continue
        s, e = t.GetStart(), t.GetEnd()
        pts = [(mm(s.x) - cx, mm(s.y) - cy), (mm(e.x) - cx, mm(e.y) - cy)]
        if t.GetClass() == "PCB_ARC":
            m_ = t.GetMid()
            pts = C.arc_pts(pts[0], (mm(m_.x) - cx, mm(m_.y) - cy), pts[1])
        for p, q in zip(pts, pts[1:]):
            if p != q:
                runs[(n, t.GetLayer())].append((p, q, w))
    # other nets' copper, on every layer (a through via passes them all): tracks, pads, vias in 1 mm cells
    cell = FM(1.0)
    grid = collections.defaultdict(list)
    for it in list(b.GetTracks()) + [p for f in b.GetFootprints() for p in f.Pads() if p.IsOnCopperLayer()]:
        bb = it.GetBoundingBox()
        for i in range(bb.GetLeft() // cell, bb.GetRight() // cell + 1):
            for j in range(bb.GetTop() // cell, bb.GetBottom() // cell + 1):
                grid[(i, j)].append(it)
    holes = [(t.GetPosition(), t.GetDrillValue()) for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
    holes += [(p.GetPosition(), max(p.GetDrillSize().x, p.GetDrillSize().y)) for f in b.GetFootprints() for p in f.Pads()
              if p.GetDrillSize().x > 0]
    gmarks = [(mm(t.GetPosition().x) - cx, mm(t.GetPosition().y) - cy) for t in b.GetTracks()
              if t.GetClass() == "PCB_VIA" and t.GetNetCode() == code]
    gmarks += [(mm(p.GetPosition().x) - cx, mm(p.GetPosition().y) - cy) for f in b.GetFootprints() for p in f.Pads()
               if p.GetNetCode() == code and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    zones = [z for z in b.Zones() if not z.GetIsRuleArea()]
    gzones = [z for z in zones if z.GetNetCode() == code]
    ozones = [z for z in zones if z.GetNetCode() != code]
    rules = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
    r_pad = VIA_D / 2

    def why_not(x, y, layer):
        """None when a via may go at (x, y) board mm, else the reason."""
        pt = P(x, y)
        ring = [pt] + [pt + pcbnew.VECTOR2I(int(FM(VIA_DRILL / 2) * math.cos(k * math.pi / 4)),
                                            int(FM(VIA_DRILL / 2) * math.sin(k * math.pi / 4))) for k in range(8)]
        for L, what in ((layer, "no GND fill under it on %s" % b.GetLayerName(layer)),
                        (plane[layer], "no GND fill on %s" % b.GetLayerName(plane[layer]))):
            if not any(z.IsOnLayer(L) and all(z.GetFilledPolysList(L).Contains(q) for q in ring) for z in gzones):
                return what
        acc = FM(r_pad + CLEAR)
        seen = set()
        for i in range((pt.x - acc) // cell, (pt.x + acc) // cell + 1):
            for j in range((pt.y - acc) // cell, (pt.y + acc) // cell + 1):
                for it in grid.get((i, j), ()):
                    if id(it) in seen or it.GetNetCode() == code:
                        continue
                    seen.add(id(it))
                    if it.HitTest(pt, acc):
                        return "%s's %s" % (it.GetNetname().split("/")[-1], "via" if it.GetClass() == "PCB_VIA" else
                                            "pad" if it.GetClass() == "PAD" else "track on " + it.GetLayerName())
        for z in ozones:
            for L in stack:
                if z.IsOnLayer(L) and z.GetFilledPolysList(L).Collide(pt, acc):
                    return "%s's fill on %s" % (z.GetNetname().split("/")[-1], b.GetLayerName(L))
        for h, d in holes:
            if (h - pt).EuclideanNorm() < FM(VIA_DRILL / 2 + DRILL_GAP) + d // 2:
                return "a hole within %.2f mm" % (VIA_DRILL / 2 + DRILL_GAP)
        for z in rules:
            if z.Outline().Contains(pt) or z.Outline().Collide(pt, FM(r_pad)):
                return "rule area %s" % (z.GetZoneName() or "(no name)")
        return None

    # the spots: along each side of each run, every FENCE_PITCH
    spots = []                                     # [net, layer, (x, y) of the spot, [variants], why refused]
    served = collections.Counter()
    for (n, L), segs in sorted(runs.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        wmax = {}
        for p, q, w in segs:
            wmax[(p, q)] = w
        for pts in C._chains([(p, q) for p, q, _w in segs]):
            cum = [0.0]
            for p, q in zip(pts, pts[1:]):
                cum.append(cum[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
            Ltot = cum[-1]
            if Ltot < 1e-6:
                continue
            k = max(1, int(math.ceil(Ltot / FENCE_PITCH)))
            for i in range(k + 1):
                s0 = Ltot * i / k
                for sd in (1, -1):
                    vs = []
                    for dl in ALONG:
                        s = min(Ltot, max(0.0, s0 + dl))
                        j = max(jj for jj in range(len(cum) - 1) if cum[jj] <= s + 1e-9) if s > 0 else 0
                        j = min(j, len(pts) - 2)
                        p, q = pts[j], pts[j + 1]
                        ln = max(math.hypot(q[0] - p[0], q[1] - p[1]), 1e-9)
                        ux, uy = (q[0] - p[0]) / ln, (q[1] - p[1]) / ln
                        w = wmax.get((p, q), wmax.get((q, p), 0.29))
                        off0 = w / 2 + RF_GAP + FENCE_EXTRA
                        t_ = s - cum[j]
                        bx, by = p[0] + ux * t_, p[1] + uy * t_
                        for o in OUT_STEPS:
                            off = min(off0 + o, C.FENCE_REACH - 0.05)
                            vs.append((bx - uy * off * sd, by + ux * off * sd))
                    x0, y0 = vs[0]
                    if any(math.hypot(x0 - gx, y0 - gy) <= SERVED for gx, gy in gmarks):
                        served[n] += 1
                        continue
                    spots.append([n, L, (x0, y0), vs, []])
    # pre-test the variants; the first that passes is placed
    refused = collections.defaultdict(collections.Counter)

    def first_ok(sp):
        while sp[3]:
            x, y = sp[3].pop(0)
            if any(math.hypot(x - u, y - v) < VIA_D + 0.1 for u, v in placed_xy):
                sp[4].append("another new fence via"); continue
            w_ = why_not(x, y, sp[1])
            if w_ is None:
                return (x, y)
            sp[4].append(w_)
        return None
    placed_xy = []
    live = {}                                      # spot index -> via
    for i, sp in enumerate(spots):
        xy = first_ok(sp)
        if xy:
            live[i] = xy
            placed_xy.append(xy)
    print("fence_vias: %d spots on %d nets (%d served by a ground via already there); %d pass the pre-test" % (
        len(spots), len(names), sum(served.values()), len(live)), flush=True)

    def add(xy):
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(P(*xy)); v.SetWidth(FM(VIA_D)); v.SetDrill(FM(VIA_DRILL))
        v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(gnd)
        v.Padstack().SetUnconnectedLayerMode(pcbnew.UNCONNECTED_LAYER_MODE_REMOVE_EXCEPT_START_AND_END)
        b.Add(v)
        return v
    vias = {i: add(xy) for i, xy in live.items()}
    for rnd in range(rounds):
        b.Save(dst)
        hit = GV.drc(dst)
        bad = [i for i, v in vias.items() if v.m_Uuid.AsString() in hit]
        if not bad:
            break
        nxt = 0
        for i in bad:
            b.Remove(vias.pop(i))
            placed_xy.remove(live.pop(i))
            spots[i][4].append("KiCad's DRC")
            xy = first_ok(spots[i])
            if xy:
                live[i] = xy; placed_xy.append(xy); vias[i] = add(xy); nxt += 1
        print("fence_vias: DRC round %d took out %d, %d tried at their next variant" % (rnd + 1, len(bad), nxt), flush=True)
    for _ in range(4):                             # the last sweep: nothing DRC names stays
        b.Save(dst)
        hit = GV.drc(dst)
        bad = [i for i, v in vias.items() if v.m_Uuid.AsString() in hit]
        if not bad:
            break
        for i in bad:
            b.Remove(vias.pop(i)); live.pop(i); spots[i][4].append("KiCad's DRC (last sweep)")
        print("fence_vias: the last sweep took out %d" % len(bad), flush=True)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(dst)
    for i, sp in enumerate(spots):
        if i not in vias:
            refused[sp[0]][sp[4][-1] if sp[4] else "no variant"] += 1
    rows1, med1, st1 = fence_rows(dst)
    pieces1 = KP.pieces(dst, refill=True)
    before = dict((r["net"], r) for r in rows0)
    after = dict((r["net"], r) for r in rows1)
    added = collections.Counter(spots[i][0] for i in vias)
    print("fence_vias: per net (ground vias a mm within %.1f mm of the outer run, before -> after; gate %.1f)" % (
        C.FENCE_REACH, C.FENCE_MIN))
    for n in sorted(names, key=lambda n: before[n]["per_mm"]):
        r0, r1 = before[n], after.get(n, {})
        why = "; ".join("%s %d" % kv for kv in refused[n].most_common(4))
        print("  %-16s %.2f -> %.2f %-4s  %d added, %d spots refused%s" % (
            n, r0["per_mm"], r1.get("per_mm", float("nan")), "PASS" if r1 and not r1["fail"] else "FAIL", added[n],
            sum(refused[n].values()), (" (last reason: " + why + ")") if why else ""))
    # the EM-verified boxes
    launch = {}
    for f in b.GetFootprints():
        if f.GetReference() in LAUNCHES:
            x, y = mm(f.GetPosition().x) - cx, mm(f.GetPosition().y) - cy
            launch["launch " + f.GetReference()] = (x - LAUNCH_R, y - LAUNCH_R, x + LAUNCH_R, y + LAUNCH_R)
    boxes = dict(BOXES, **launch)
    inbox = collections.defaultdict(list)
    for i in vias:
        x, y = live[i]
        for name, (x0, y0, x1, y1) in boxes.items():
            if x0 <= x <= x1 and y0 <= y <= y1:
                inbox[name].append((spots[i][0], round(x, 2), round(y, 2)))
    print("fence_vias: vias added inside the EM-verified boxes (each box goes to S6): %s" % (
        "; ".join("%s %d" % (k, len(v)) for k, v in sorted(inbox.items())) or "none"))
    for k, v in sorted(inbox.items()):
        print("  %s: %s" % (k, ", ".join("%s (%.2f, %.2f)" % t for t in v)))
    fails0 = sum(r["fail"] for r in rows0)
    fails1 = sum(r["fail"] for r in rows1)
    print("fence_vias: fence_density %d of %d nets under %.1f, median %.2f -> %d of %d, median %.2f (%s); %d vias added" % (
        fails0, len(rows0), C.FENCE_MIN, med0 or 0.0, fails1, len(rows1), med1 or 0.0, st1, len(vias)))
    n0, n1 = len(pieces0), len(pieces1)
    grew = sorted(set(pieces1) - set(pieces0))
    print("fence_vias: KiCad's nets in pieces before %d (%s), after %d (%s)%s" % (
        n0, ", ".join(k.split("/")[-1] for k in pieces0) or "none", n1, ", ".join(k.split("/")[-1] for k in pieces1) or "none",
        ("  <- MORE: %s; do not use this board" % ", ".join(grew)) if n1 > n0 or grew else ""))
    print("fence_vias: -> %s" % dst)
    return 1 if (n1 > n0 or grew) else 0


if __name__ == "__main__":
    sys.exit(main())
