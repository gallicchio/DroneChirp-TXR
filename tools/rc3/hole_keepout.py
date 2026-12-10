#!/usr/bin/env python3
"""hole_keepout.py BOARD [--r 3.2] [--json OUT] -- (Pod layout agent 20, 2026-12-09; CLAUDE_PCB.md section 45, CostasLink-FMC
rev B's lesson of 2026-12-09: "A mounting hole's foot is a keep-out for other nets' copper on both outer faces")
Every mounting hole (footprints H*): the copper of any other net than the hole's own pads' within R mm of the hole's
centre on F.Cu and B.Cu (tracks, vias, pads, zone fills), nearest first.  A metal standoff's hex corners and the screw's
head or washer bear on the mask there.  Exit 1 if any hole has other-net copper inside R.  KiCad's Python
(~/.local/kicad10/AppDir/AppRun python3.11); run it on a filled board."""
import json, math, sys
import pcbnew

mm = pcbnew.ToMM


def segd(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy or 1e-12
    u = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(ax + u * dx - px, ay + u * dy - py)


def main(a):
    R = 3.2
    if "--r" in a:
        k = a.index("--r"); R = float(a[k + 1]); del a[k:k + 2]
    out = None
    if "--json" in a:
        k = a.index("--json"); out = a[k + 1]; del a[k:k + 2]
    b = pcbnew.LoadBoard(a[0])
    ob = b.GetBoardEdgesBoundingBox(); OX, OY = mm(ob.GetLeft()) + 0.05, mm(ob.GetTop()) + 0.05
    outer = {pcbnew.F_Cu: "F.Cu", pcbnew.B_Cu: "B.Cu"}
    res, bad = [], 0
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if not (ref.startswith("H") and ref[1:].isdigit()):
            continue
        c = fp.GetPosition(); cx, cy = mm(c.x), mm(c.y)
        own = {p.GetNetname() for p in fp.Pads()}
        hits = []
        for t in b.GetTracks():
            if t.GetNetname() in own:
                continue
            if t.GetClass() == "PCB_VIA":
                p = t.GetPosition()
                d = math.hypot(mm(p.x) - cx, mm(p.y) - cy) - mm(t.GetWidth(pcbnew.F_Cu)) / 2
                L = "via"
            else:
                if t.GetLayer() not in outer:
                    continue
                s, e = t.GetStart(), t.GetEnd()
                d = segd(cx, cy, mm(s.x), mm(s.y), mm(e.x), mm(e.y)) - mm(t.GetWidth()) / 2
                L = outer[t.GetLayer()]
            if d < R:
                hits.append((round(d, 2), L, t.GetNetname().split("/")[-1], "track" if L != "via" else "via"))
        for f2 in b.GetFootprints():
            for p in f2.Pads():
                if p.GetNetname() in own or not any(p.IsOnLayer(l) for l in outer):
                    continue
                sh = p.GetEffectivePolygon(pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu, pcbnew.ERROR_INSIDE)
                pc = p.GetPosition()
                bb = p.GetBoundingBox()
                d = math.hypot(mm(pc.x) - cx, mm(pc.y) - cy) - max(mm(bb.GetWidth()), mm(bb.GetHeight())) / 2
                if d < R + 1.0:     # (a closer look: the pad polygon's nearest point)
                    pt = pcbnew.VECTOR2I(c.x, c.y)
                    d = 0.0 if sh.Contains(pt) else mm(sh.SquaredDistance(pt) ** 0.5)
                if d < R:
                    hits.append((round(d, 2), "pad " + ("F" if p.IsOnLayer(pcbnew.F_Cu) else "B"),
                                 p.GetNetname().split("/")[-1] or "(no net)", "%s.%s" % (f2.GetReference(), p.GetNumber())))
        for z in b.Zones():
            if z.GetIsRuleArea() or z.GetNetname() in own:
                continue
            for l, ln in outer.items():
                if not z.IsOnLayer(l):
                    continue
                fl = z.GetFilledPolysList(l)
                if fl.OutlineCount() == 0:
                    continue
                pt = pcbnew.VECTOR2I(c.x, c.y)
                d = 0.0 if fl.Contains(pt) else mm(fl.SquaredDistance(pt) ** 0.5)
                if d < R:
                    hits.append((round(d, 2), ln, z.GetNetname().split("/")[-1], "fill"))
        hits.sort()
        if hits:
            bad += 1
        res.append(dict(hole=ref, at=(round(cx - OX, 2), round(cy - OY, 2)), own=sorted(n.split("/")[-1] for n in own),
                        hits=hits))
        print("%-4s (%6.2f, %6.2f) own %s: %s" % (ref, cx - OX, cy - OY, ",".join(sorted(n.split("/")[-1] for n in own)),
              "clear" if not hits else "; ".join("%s %s %s %.2f mm" % (h[2], h[1], h[3], h[0]) for h in hits[:8])))
    print("hole_keepout: %d of %d mounting holes with another net's copper within %.1f mm of the centre on F.Cu/B.Cu %s"
          % (bad, len(res), R, "FAIL" if bad else "PASS"))
    if out:
        json.dump(res, open(out, "w"), indent=1)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
