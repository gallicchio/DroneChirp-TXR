#!/usr/bin/env python3
"""plan_ends.py BOARD [--rules DIR] [--near 0.1] [--json OUT] -- (Pod layout agent 22, 2026-12-10; the coordinator's
ruling after +5V_HEAT's feed) planned track ends that meet their own net's pour or via only edge to edge.

+5V_HEAT's 1.0 mm F.Cu feed ended with its edge on the top edge of the 'entry' pour that holds its two trunk vias: KiCad
counted the net in pieces on every g9 board (and on pb13's own refilled plan board), and tidy trimmed the feed as a stub.
This finds that class of defect on a plan test's board (BOARD: build/rc3/runs/TAG/rails.kicad_pcb).

The board is filled first with the run's own rules (the .kicad_pro / .kicad_dru of DIR, default BOARD's run tree's
hardware/, staged beside a scratch copy).  For every track end E (half width h, layer L, net N):
  - joined: E lies inside other copper of N on L: another track's copper, a pad, a via's land, or N's fill (the end's
    centre inside it, so the overlap is at least h, half the track's width);
  - otherwise, if a via of N (not the one the track's other end sits on), a pad of N or N's fill on L lies within --near
    mm (default 0.1) of the end's copper edge (distance from E less h), the end is listed: an edge-to-edge or near-miss
    joint (the gap, negative for a shallow overlap).
Free ends with nothing of their net near (a planned row's end left for the router) are counted, not listed.
KiCad's Python (re-execs itself).  Exit 1 if any end is listed."""
import json, math, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
if __name__ == "__main__" and "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:], cwd=os.getcwd()))
CELL = 1.0


def main(a):
    a = [x for x in a if x != "--inside"]
    if not a or a[0].startswith("-"):
        print(__doc__)
        return 2
    import pcbnew
    near = float(a[a.index("--near") + 1]) if "--near" in a else 0.1
    board = os.path.abspath(a[0])
    rules = os.path.abspath(a[a.index("--rules") + 1]) if "--rules" in a else os.path.join(os.path.dirname(board), "hardware")
    d = tempfile.mkdtemp(prefix="plan_ends_")
    try:
        name = "DroneChirp-TXR"
        shutil.copy(board, os.path.join(d, name + ".kicad_pcb"))
        staged = []
        for ext in (".kicad_pro", ".kicad_dru"):
            src = [f for f in os.listdir(rules) if f.endswith(ext)] if os.path.isdir(rules) else []
            if src:
                shutil.copy(os.path.join(rules, src[0]), os.path.join(d, name + ext))
                staged.append(ext)
        b = pcbnew.LoadBoard(os.path.join(d, name + ".kicad_pcb"))
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    finally:
        shutil.rmtree(d, ignore_errors=True)
    import board_frame as BF
    mm = pcbnew.ToMM
    OX, OY = BF.corner(board)                 # board mm = page less the outline's top-left corner
    grid = {}

    def put(key, item):
        grid.setdefault(key, []).append(item)
    tracks, vias = [], []
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            p = (mm(t.GetPosition().x), mm(t.GetPosition().y))
            v = ("via", t.GetNetCode(), p, mm(t.GetWidth(pcbnew.F_Cu)) / 2, t)
            vias.append(v)
            put((int(p[0] // CELL), int(p[1] // CELL)), v)
        elif t.GetClass() == "PCB_TRACK":
            s = (mm(t.GetStart().x), mm(t.GetStart().y))
            e = (mm(t.GetEnd().x), mm(t.GetEnd().y))
            tr = ("trk", t.GetNetCode(), s, e, mm(t.GetWidth()) / 2, t.GetLayer(), t)
            tracks.append(tr)
            n = max(1, int(math.hypot(e[0] - s[0], e[1] - s[1]) / (CELL / 2)))
            keys = {(int((s[0] + (e[0] - s[0]) * k / n) // CELL), int((s[1] + (e[1] - s[1]) * k / n) // CELL)) for k in range(n + 1)}
            for key in keys:
                put(key, tr)
    pads = {}
    for fp in b.GetFootprints():
        for p in fp.Pads():
            pads.setdefault(p.GetNetCode(), []).append(p)
    zones = {}
    for z in b.Zones():
        if not z.GetIsRuleArea():
            zones.setdefault(z.GetNetCode(), []).append(z)

    def segd(p, s, e):
        dx, dy = e[0] - s[0], e[1] - s[1]
        L2 = dx * dx + dy * dy or 1e-12
        u = max(0.0, min(1.0, ((p[0] - s[0]) * dx + (p[1] - s[1]) * dy) / L2))
        return math.hypot(s[0] + u * dx - p[0], s[1] + u * dy - p[1])
    listed, free, ends = [], 0, 0
    for tr in tracks:
        _, net, s, e, h, L, t = tr
        if net <= 0:
            continue
        for E in (s, e):
            ends += 1
            vp = pcbnew.VECTOR2I(pcbnew.FromMM(E[0]), pcbnew.FromMM(E[1]))
            cell = (int(E[0] // CELL), int(E[1] // CELL))
            near_items = [it for dx in (-1, 0, 1) for dy in (-1, 0, 1) for it in grid.get((cell[0] + dx, cell[1] + dy), ())
                          if it[1] == net]
            joined = False
            for it in near_items:
                if it[0] == "trk" and it[6] is not t and it[5] == L and segd(E, it[2], it[3]) <= it[4] + 1e-4:
                    joined = True
                    break
                if it[0] == "via" and math.hypot(E[0] - it[2][0], E[1] - it[2][1]) <= it[3] + 1e-4:
                    joined = True
                    break
            if not joined:
                joined = any(p.IsOnLayer(L) and p.HitTest(vp, 0) for p in pads.get(net, ()))
            if not joined:
                joined = any(z.IsOnLayer(L) and z.HitTestFilledArea(L, vp, 0) for z in zones.get(net, ()))
            if joined:
                continue
            hits = []
            O = e if E is s else s                      # the track's other end: a via it sits on is its anchor, not a joint
            for it in near_items:
                if it[0] == "via" and math.hypot(O[0] - it[2][0], O[1] - it[2][1]) > it[3] + 1e-4:
                    gap = math.hypot(E[0] - it[2][0], E[1] - it[2][1]) - it[3] - h
                    if gap <= near:
                        hits.append(("via at (%.2f, %.2f) d %.2f" % (it[2][0] - OX, it[2][1] - OY, 2 * it[3]), round(gap, 3)))
            for pad in pads.get(net, ()):
                if pad.IsOnLayer(L) and pad.HitTest(vp, pcbnew.FromMM(h + near)):
                    g = h + near
                    while g > 0 and pad.HitTest(vp, pcbnew.FromMM(g - 0.01)):
                        g -= 0.01
                    hits.append(("pad %s.%s" % (pad.GetParentFootprint().GetReference(), pad.GetNumber()), round(g - h, 3)))
            for z in zones.get(net, ()):
                if not z.IsOnLayer(L):
                    continue
                if z.HitTestFilledArea(L, vp, pcbnew.FromMM(h + near)):
                    # the gap to the fill, found by shrinking the reach in 0.01 mm steps
                    g = h + near
                    while g > 0 and z.HitTestFilledArea(L, vp, pcbnew.FromMM(g - 0.01)):
                        g -= 0.01
                    hits.append(("pour '%s'" % z.GetZoneName(), round(g - h, 3)))
            if hits:
                listed.append(dict(net=t.GetNetname().split("/")[-1], layer=b.GetLayerName(L), end=[round(E[0] - OX, 3), round(E[1] - OY, 3)],
                                   page=[round(E[0], 3), round(E[1], 3)], width=round(2 * h, 3), meets=hits))
            else:
                free += 1
    print("%s: %d track ends; %d edge-to-edge or near-miss joints to their own net's via or pour (within %.2f mm, not "
          "overlapping by half the width); %d free ends (nothing of their net near); filled with %s" % (
              os.path.basename(board), ends, len(listed), near, free, ", ".join(staged) or "the board's own settings"))
    for x in listed:
        print("  %-18s %-6s end (%.2f, %.2f) board, (%.2f, %.2f) page, w %.2f: %s" % (
            x["net"], x["layer"], x["end"][0], x["end"][1], x["page"][0], x["page"][1], x["width"],
            "; ".join("%s gap %+.3f mm" % m for m in x["meets"])))
    if "--json" in a:
        json.dump(dict(board=board, listed=listed, free=free, ends=ends), open(a[a.index("--json") + 1], "w"), indent=1)
    return 1 if listed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
