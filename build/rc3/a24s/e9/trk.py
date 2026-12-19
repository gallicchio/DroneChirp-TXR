import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
want = set(sys.argv[2:])
for t in b.GetTracks():
    if t.m_Uuid.AsString() in want:
        print(t.GetClass(), t.GetNetname()[-12:], t.GetLayerName(), "(%.3f,%.3f)-(%.3f,%.3f) w%.3f" % (mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth())), "locked" if t.IsLocked() else "")
for f in b.GetFootprints():
    p = f.GetPosition()
    if 60 < mm(p.x) < 86 and 60 < mm(p.y) < 73 and (f.GetReference().startswith("FID") or "iducial" in str(f.GetFPID().GetLibItemName())):
        print("fp", f.GetReference(), f.GetFPID().GetLibItemName(), "(%.2f,%.2f)" % (mm(p.x), mm(p.y)), f.GetLayerName())
