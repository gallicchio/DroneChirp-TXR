import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        bb = d.GetBoundingBox()
        box = (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
        if box[0] < 80 and box[2] > 60 and box[1] < 246 and box[3] > 234:
            print(d.GetClass(), d.ShowShape() if hasattr(d, "ShowShape") else "", "box (%.3f, %.3f)-(%.3f, %.3f)" % box, d.m_Uuid.AsString()[:8])
for f in b.GetFootprints():
    if f.GetReference() in ("R405", "D401", "R404", "R406"):
        p = f.GetPosition(); bb = f.GetBoundingBox(False)
        print(f.GetReference(), f.GetFPID().GetLibItemName(), "(%.3f, %.3f) rot %.0f %s" % (mm(p.x), mm(p.y), f.GetOrientationDegrees(), f.GetLayerName()),
              "box (%.3f, %.3f)-(%.3f, %.3f)" % (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())),
              [(pd.GetNumber(), round(mm(pd.GetPosition().x), 3), round(mm(pd.GetPosition().y), 3), round(mm(pd.GetSizeX()), 3), round(mm(pd.GetSizeY()), 3)) for pd in f.Pads()])
