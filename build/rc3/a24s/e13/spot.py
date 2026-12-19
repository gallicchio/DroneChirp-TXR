"""spot.py BOARD REF X Y ROT [REF X Y ROT ...] (E13, pod agent 24; KiCad Python, reads only; page mm): move each REF (same
side) to (X, Y, ROT) in memory and list every footprint whose courtyard (same side) overlaps the moved one's, with the
overlap box, and the moved part's courtyard and pads."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; FM = pcbnew.FromMM
args = sys.argv[2:]; moves = [(args[i], float(args[i+1]), float(args[i+2]), float(args[i+3])) for i in range(0, len(args), 4)]
fps = {f.GetReference(): f for f in b.GetFootprints()}
def crt(f):
    side = "B" if f.IsFlipped() else "F"
    c = f.GetCourtyard(b.GetLayerID("B.CrtYd" if side == "B" else "F.CrtYd"))
    bb = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False, False)
    return side, (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
for ref, x, y, r in moves:
    f = fps[ref]; f.SetPosition(pcbnew.VECTOR2I(FM(x), FM(y))); f.SetOrientationDegrees(r)
    try:
        f.BuildCourtyardCaches()
    except Exception:
        pass
for ref, x, y, r in moves:
    f = fps[ref]; s, a = crt(f)
    print("%s %s at (%.3f, %.3f) rot %.0f crtyd (%.2f,%.2f)-(%.2f,%.2f)" % (ref, s, x, y, r, *a))
    for q in f.Pads():
        c = q.GetPosition(); print("    pad %s %s (%.3f, %.3f)" % (q.GetNumber(), q.GetNetname().split("/")[-1], mm(c.x), mm(c.y)))
    for o, g in fps.items():
        if o == ref:
            continue
        s2, c2 = crt(g)
        if s2 != s:
            continue
        ox0, oy0, ox1, oy1 = max(a[0], c2[0]), max(a[1], c2[1]), min(a[2], c2[2]), min(a[3], c2[3])
        if ox0 < ox1 and oy0 < oy1:
            print("    OVERLAP %s (%.2f,%.2f)-(%.2f,%.2f)" % (o, ox0, oy0, ox1, oy1))
