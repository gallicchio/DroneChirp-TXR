import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
for x0, x1 in ((46.3, 49.7), (99.2, 102.6)):
    print("box page x %.1f-%.1f, y 157.8-161.2:" % (x0, x1))
    for t in b.GetTracks():
        if t.GetNetname() != "+3V3_RF": continue
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition(); pts = [p]
        else:
            pts = [t.GetStart(), t.GetEnd()]
        if any(x0 <= pcbnew.ToMM(q.x) <= x1 and 157.8 <= pcbnew.ToMM(q.y) <= 161.2 for q in pts):
            print("  %s %s %s" % (t.GetClass(), b.GetLayerName(t.GetLayer()), " ".join("(%.2f,%.2f)" % (pcbnew.ToMM(q.x) - 30, pcbnew.ToMM(q.y) - 97) for q in pts)))
    for f in b.GetFootprints():
        for p in f.Pads():
            q = p.GetPosition()
            if p.GetNetname() == "+3V3_RF" and x0 <= pcbnew.ToMM(q.x) <= x1 and 157.8 <= pcbnew.ToMM(q.y) <= 161.2:
                print("  pad %s.%s board (%.2f,%.2f) %s" % (f.GetReference(), p.GetNumber(), pcbnew.ToMM(q.x) - 30, pcbnew.ToMM(q.y) - 97, b.GetLayerName(f.GetLayer())))
