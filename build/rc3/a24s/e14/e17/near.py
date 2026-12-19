"""near.py PCB NET X0 Y0 X1 Y1 (agent 23f, reads only): NET's tracks, vias and pads in a board-frame box."""
import sys, pcbnew
mm = lambda p: (pcbnew.ToMM(p.x) - 30, pcbnew.ToMM(p.y) - 97)
b = pcbnew.LoadBoard(sys.argv[1]); net = sys.argv[2]; x0, y0, x1, y1 = map(float, sys.argv[3:7])
inb = lambda p: x0 <= p[0] <= x1 and y0 <= p[1] <= y1
for t in b.GetTracks():
    if t.GetNetname().split("/")[-1] != net: continue
    if t.GetClass() == "PCB_VIA":
        p = mm(t.GetPosition())
        if inb(p): print("via   (%.2f,%.2f) %.2f" % (p[0], p[1], pcbnew.ToMM(t.GetWidth(t.TopLayer()))))
    else:
        a, c = mm(t.GetStart()), mm(t.GetEnd())
        if inb(a) or inb(c): print("track %-6s (%.2f,%.2f)-(%.2f,%.2f) w %.2f" % (b.GetLayerName(t.GetLayer()), a[0], a[1], c[0], c[1], pcbnew.ToMM(t.GetWidth())))
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname().split("/")[-1] == net and inb(mm(p.GetPosition())):
            q = mm(p.GetPosition()); print("pad   %s.%s (%.2f,%.2f) %s" % (f.GetReference(), p.GetNumber(), q[0], q[1], "B" if f.GetLayer() == b.GetLayerID("B.Cu") else "F"))
