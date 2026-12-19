"""at.py BOARD X Y [R] (E12, agent 23f; KiCad Python, reads only; page mm): what stands at (X, Y) within R (default 1.0):
pads, tracks, vias, and every zone (filled area or outline) on each copper layer containing the point."""
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; FM = pcbnew.FromMM
x, y = float(sys.argv[2]), float(sys.argv[3]); R = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
P = pcbnew.VECTOR2I(FM(x), FM(y))
for f in b.GetFootprints():
    for p in f.Pads():
        q = p.GetPosition()
        if math.hypot(mm(q.x) - x, mm(q.y) - y) <= R + 0.6:
            print("pad %s.%s %s (%.3f,%.3f) %s" % (f.GetReference(), p.GetNumber(), "B" if f.IsFlipped() else "F", mm(q.x), mm(q.y), p.GetNetname().split("/")[-1]))
for t in b.GetTracks():
    s, e = t.GetStart(), t.GetEnd()
    ax, ay, bx, by = mm(s.x), mm(s.y), mm(e.x), mm(e.y)
    dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    u = 0 if L2 == 0 else max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L2))
    d = math.hypot(ax + u * dx - x, ay + u * dy - y)
    if d <= R:
        kind = "via" if t.Type() == pcbnew.PCB_VIA_T else "trk " + t.GetLayerName()
        print("%s %s (%.3f,%.3f)-(%.3f,%.3f) w %.3f d %.2f" % (kind, t.GetNetname().split("/")[-1], ax, ay, bx, by, mm(t.GetWidth()), d))
for z in b.Zones():
    for L in z.GetLayerSet().CuStack():
        name = b.GetLayerName(L)
        outl = z.Outline().Contains(P)
        fill = z.HasFilledPolysForLayer(L) and z.GetFilledPolysList(L).Contains(P)
        if outl or fill:
            print("zone %s '%s' %s outline %s filled-here %s rule %s" % (z.GetNetname().split("/")[-1], z.GetZoneName(), name, outl, fill, z.GetIsRuleArea()))
