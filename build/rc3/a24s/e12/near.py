"""near.py BOARD X0 Y0 X1 Y1 [NETSUBSTR] (E9, agent 23f; KiCad Python, reads only; page mm): the tracks, vias, pads and
zones (with their fill islands' boxes) in a window, optionally only one net's."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
x0, y0, x1, y1 = map(float, sys.argv[2:6]); ns = sys.argv[6] if len(sys.argv) > 6 else None
def inwin(x, y, m=0.0):
    return x0 - m <= x <= x1 + m and y0 - m <= y <= y1 + m
def ok(net):
    return ns is None or ns == net or (ns.startswith("~") and ns[1:] in net)
for t in b.GetTracks():
    if not ok(t.GetNetname()):
        continue
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition()
        if inwin(mm(p.x), mm(p.y)):
            print("via   %-12s (%.3f, %.3f) d%.3f/%.3f %s" % (t.GetNetname()[-12:], mm(p.x), mm(p.y), mm(t.GetWidth(pcbnew.F_Cu)), mm(t.GetDrillValue()), t.m_Uuid.AsString()[:8]))
    else:
        a, c = t.GetStart(), t.GetEnd()
        if inwin(mm(a.x), mm(a.y)) or inwin(mm(c.x), mm(c.y)):
            print("track %-12s %-6s (%.3f, %.3f)-(%.3f, %.3f) w%.3f %s" % (t.GetNetname()[-12:], t.GetLayerName(), mm(a.x), mm(a.y), mm(c.x), mm(c.y), mm(t.GetWidth()), t.m_Uuid.AsString()[:8]))
for f in b.GetFootprints():
    for p in f.Pads():
        q = p.GetPosition()
        if inwin(mm(q.x), mm(q.y)) and ok(p.GetNetname()):
            print("pad   %-12s %s.%s (%.3f, %.3f) %.2fx%.2f %s" % (p.GetNetname()[-12:], f.GetReference(), p.GetNumber(), mm(q.x), mm(q.y), mm(p.GetSizeX()), mm(p.GetSizeY()), f.GetLayerName()))
for z in b.Zones():
    if z.GetIsRuleArea() or not ok(z.GetNetname()):
        continue
    for L in z.GetLayerSet().Seq():
        fp = z.GetFilledPolysList(L)
        for i in range(fp.OutlineCount()):
            bb = fp.Outline(i).BBox()
            bx = (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
            if bx[2] >= x0 and bx[0] <= x1 and bx[3] >= y0 and bx[1] <= y1:
                print("fill  %-12s %-6s %r pri %d island %d box (%.2f, %.2f)-(%.2f, %.2f) area %.3f" % (z.GetNetname()[-12:], b.GetLayerName(L), z.GetZoneName(), z.GetAssignedPriority(), i, *bx, fp.Outline(i).Area() / 1e12))
