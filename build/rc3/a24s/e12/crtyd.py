"""crtyd.py BOARD X0 Y0 X1 Y1 (E12, agent 23f; KiCad Python, reads only; page mm): each footprint's courtyard box near
the window by side, its pads, and the fiducials within 6 mm."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
x0, y0, x1, y1 = map(float, sys.argv[2:6])
for f in b.GetFootprints():
    p = f.GetPosition(); px, py = mm(p.x), mm(p.y)
    side = "B" if f.IsFlipped() else "F"
    ref = f.GetReference()
    near = x0 - 6 <= px <= x1 + 6 and y0 - 6 <= py <= y1 + 6
    if ref.startswith("FID") and near:
        print("FIDUCIAL %s %s at (%.3f, %.3f)" % (ref, side, px, py))
    if not (x0 - 1.5 <= px <= x1 + 1.5 and y0 - 1.5 <= py <= y1 + 1.5):
        continue
    L = b.GetLayerID("B.CrtYd" if side == "B" else "F.CrtYd")
    c = f.GetCourtyard(L)
    if c.OutlineCount():
        bb = c.BBox()
        cb = "(%.3f,%.3f)-(%.3f,%.3f)" % (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
    else:
        cb = "none"
    print("%-6s %s at (%.3f, %.3f) rot %.0f crtyd %s %s" % (ref, side, px, py, f.GetOrientationDegrees(), cb, f.GetFPIDAsString()))
