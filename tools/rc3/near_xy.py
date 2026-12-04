"""near_xy.py BOARD X Y R -- (Pod layout agent 13) every track, via and pad within R mm of board point (X, Y), by layer and
net, nearest first: what stands where a via or a lane would go.  KiCad's Python."""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "gen"))
import pcbnew                # noqa: E402
import board_info as BI      # noqa: E402
b = pcbnew.LoadBoard(sys.argv[1]); X, Y, Rr = map(float, sys.argv[2:5])
OX, OY = BI.ORIGIN; mm = pcbnew.ToMM
def segd(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy or 1e-12
    u = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L2)); return math.hypot(ax + u * dx - px, ay + u * dy - py)
rows = []
for t in b.GetTracks():
    n = t.GetNetname().split("/")[-1]
    if t.GetClass() == "PCB_VIA":
        x, y = mm(t.GetPosition().x) - OX, mm(t.GetPosition().y) - OY
        d = math.hypot(x - X, y - Y) - mm(t.GetWidth(pcbnew.F_Cu)) / 2
        if d < Rr: rows.append((d, "via", n, "(%.2f, %.2f) %.2f" % (x, y, mm(t.GetWidth(pcbnew.F_Cu)))))
    else:
        a, e = t.GetStart(), t.GetEnd()
        ax, ay, ex, ey = mm(a.x) - OX, mm(a.y) - OY, mm(e.x) - OX, mm(e.y) - OY
        d = segd(X, Y, ax, ay, ex, ey) - mm(t.GetWidth()) / 2
        if d < Rr: rows.append((d, b.GetLayerName(t.GetLayer()), n, "(%.2f, %.2f)-(%.2f, %.2f) w %.2f" % (ax, ay, ex, ey, mm(t.GetWidth()))))
for fp in b.GetFootprints():
    for p in fp.Pads():
        x, y = mm(p.GetPosition().x) - OX, mm(p.GetPosition().y) - OY
        bb = p.GetBoundingBox(); hw = max(mm(bb.GetWidth()), mm(bb.GetHeight())) / 2
        d = math.hypot(x - X, y - Y) - hw
        if d < Rr:
            rows.append((d, "pad " + ("B" if fp.IsFlipped() else "F") + ("+th" if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else ""),
                         p.GetNetname().split("/")[-1], "%s.%s (%.2f, %.2f)" % (fp.GetReference(), p.GetNumber(), x, y)))
for z in b.Zones():
    if z.GetIsRuleArea():
        continue
for d, L, n, w in sorted(rows):
    print("%5.2f  %-8s %-24s %s" % (d, L, n[:24], w))
