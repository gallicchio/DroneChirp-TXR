"""padsof.py BOARD NET... (E12, agent 23f; KiCad Python, reads only; page mm): the pads of each net (short-name match) and the
net's tracks and vias in the board."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
for want in sys.argv[2:]:
    print("==", want)
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname().split("/")[-1] == want:
                q = p.GetPosition(); s = p.GetSize()
                print("  pad %s.%s %s (%.3f,%.3f) size %.2fx%.2f" % (f.GetReference(), p.GetNumber(), "B" if f.IsFlipped() else "F", mm(q.x), mm(q.y), mm(s.x), mm(s.y)))
    for t in b.GetTracks():
        if t.GetNetname().split("/")[-1] == want:
            s, e = t.GetStart(), t.GetEnd()
            kind = "via" if t.Type() == pcbnew.PCB_VIA_T else "trk " + t.GetLayerName()
            print("  %s (%.3f,%.3f)-(%.3f,%.3f) w %.3f" % (kind, mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth())))
