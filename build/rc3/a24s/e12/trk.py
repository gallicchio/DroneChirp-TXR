"""trk.py BOARD X0 Y0 X1 Y1 (E12, agent 23f; KiCad Python, reads only; page mm): tracks and vias in the window with layer and net."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
x0, y0, x1, y1 = map(float, sys.argv[2:6])
for t in b.GetTracks():
    s, e = t.GetStart(), t.GetEnd()
    xs = (mm(s.x), mm(e.x)); ys = (mm(s.y), mm(e.y))
    if max(xs) < x0 or min(xs) > x1 or max(ys) < y0 or min(ys) > y1:
        continue
    kind = "via" if t.Type() == pcbnew.PCB_VIA_T else "trk"
    print(kind, t.GetLayerName() if kind == "trk" else "", t.GetNetname().split("/")[-1], "(%.4f,%.4f)-(%.4f,%.4f) w %.3f" % (xs[0], ys[0], xs[1], ys[1], mm(t.GetWidth())))
