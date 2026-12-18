import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
T = pcbnew.ToMM
for ref in sys.argv[2:]:
    fp = b.FindFootprintByReference(ref)
    for p in [q for q in fp.Pads() if q.GetNumber() == "2"]:
        L = pcbnew.F_Cu
        pp = pcbnew.SHAPE_POLY_SET()
        p.TransformShapeToPolygon(pp, L, 0, pcbnew.FromMM(0.0005), pcbnew.ERROR_INSIDE)
        print(ref, fp.GetValue(), "pad2 at (%.3f,%.3f) size %.2fx%.2f zone-conn pad %s fp %s" % (T(p.GetPosition().x), T(p.GetPosition().y), T(p.GetSize(L).x), T(p.GetSize(L).y), p.GetLocalZoneConnection(), fp.GetLocalZoneConnection()))
        for z in b.Zones():
            if z.GetIsRuleArea() or not z.IsOnLayer(L) or z.GetNetname() != "GND":
                continue
            fpoly = z.GetFilledPolysList(L)
            s = pcbnew.SHAPE_POLY_SET(pp)
            s.BooleanIntersection(fpoly)
            area = s.Area() / 1e12 if s.OutlineCount() else 0.0
            bb = s.BBox() if s.OutlineCount() else None
            print("   zone %s conn %s: overlap area %.5f mm2%s; pad collides fill at 0: %s, at 5 um: %s" % (
                z.GetZoneName(), z.GetPadConnection(), area,
                " bbox %.3fx%.3f" % (T(bb.GetWidth()), T(bb.GetHeight())) if bb else "",
                fpoly.Collide(p.GetEffectiveShape(L), 0) if hasattr(fpoly, "Collide") else "?", ""))
        # what else of GND is on the pad?
        others = [t for t in b.GetTracks() if t.GetNetname() == "GND" and t.IsOnLayer(L) and t.HitTest(p.GetPosition(), pcbnew.FromMM(0.4))]
        print("   GND tracks/vias within 0.4 mm of the pad centre:", len(others))
