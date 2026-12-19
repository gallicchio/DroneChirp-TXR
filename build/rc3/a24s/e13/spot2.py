"""spot2.py BOARD REF X Y ROT [...] (E13, pod agent 24; KiCad Python, reads only; page mm): spot.py's courtyard check plus
copper: for each moved part's pads, every other footprint's pad on the same copper side or through-hole, and every via,
within CL (0.25) mm edge to edge, other nets only (bounding boxes, a via as its square)."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; FM = pcbnew.FromMM; CL = 0.25
args = sys.argv[2:]; moves = [(args[i], float(args[i+1]), float(args[i+2]), float(args[i+3])) for i in range(0, len(args), 4)]
fps = {f.GetReference(): f for f in b.GetFootprints()}
for ref, x, y, r in moves:
    f = fps[ref]; f.SetPosition(pcbnew.VECTOR2I(FM(x), FM(y))); f.SetOrientationDegrees(r)
def box(o):
    bb = o.GetBoundingBox(); return (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
def gap(a, c):
    dx = max(0, max(a[0], c[0]) - min(a[2], c[2])); dy = max(0, max(a[1], c[1]) - min(a[3], c[3]))
    return (dx * dx + dy * dy) ** 0.5 if (max(a[0], c[0]) > min(a[2], c[2]) or max(a[1], c[1]) > min(a[3], c[3])) else 0.0
moved = {m[0] for m in moves}
for ref, x, y, r in moves:
    f = fps[ref]; side = "B" if f.IsFlipped() else "F"
    print("%s %s at (%.3f, %.3f) rot %.0f" % (ref, side, x, y, r))
    for q in f.Pads():
        qb = box(q); qn = q.GetNetname()
        for o in b.GetFootprints():
            if o.GetReference() == ref:
                continue
            os_ = "B" if o.IsFlipped() else "F"
            for p in o.Pads():
                th = p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
                if not th and os_ != side:
                    continue
                if p.GetNetname() == qn and qn:
                    continue
                g = gap(qb, box(p))
                if g < CL:
                    print("    pad %s %s: %s.%s %s%s gap %.3f" % (q.GetNumber(), qn.split('/')[-1], o.GetReference(), p.GetNumber(),
                          p.GetNetname().split('/')[-1], " (TH)" if th else "", g))
        for t in b.GetTracks():
            if t.GetClass() != "PCB_VIA" or t.GetNetname() == qn:
                continue
            g = gap(qb, box(t))
            if g < CL:
                print("    pad %s %s: via %s at (%.3f, %.3f) gap %.3f" % (q.GetNumber(), qn.split('/')[-1], t.GetNetname().split('/')[-1],
                      mm(t.GetPosition().x), mm(t.GetPosition().y), g))
