import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); T = pcbnew.ToMM; L = pcbnew.F_Cu
for arg in sys.argv[2:]:
    ref, x, y = arg.split(":"); x, y = float(x), float(y)
    fp = b.FindFootprintByReference(ref)
    p = min(fp.Pads(), key=lambda q: abs(T(q.GetPosition().x) - x) + abs(T(q.GetPosition().y) - y))
    pp = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(pp, L, 0, pcbnew.FromMM(0.0005), pcbnew.ERROR_INSIDE)
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(L) or z.GetNetname() != "GND":
            continue
        fl = z.GetFilledPolysList(L)
        for k in range(fl.OutlineCount()):
            isl = fl.UnitSet(k)
            if not isl.Collide(p.GetEffectiveShape(L), pcbnew.FromMM(0.003)):
                continue
            s = pcbnew.SHAPE_POLY_SET(pp); s.BooleanIntersection(isl)
            bb = isl.BBox()
            print("%s.%s (%.3f,%.3f): island %d of %s: area %.4f mm2, box %.3fx%.3f at (%.3f,%.3f); overlap with the pad %.5f mm2" % (
                ref, p.GetNumber(), T(p.GetPosition().x), T(p.GetPosition().y), k, z.GetZoneName(), isl.Area() / 1e12,
                T(bb.GetWidth()), T(bb.GetHeight()), T(bb.GetCenter().x), T(bb.GetCenter().y), (s.Area() / 1e12) if s.OutlineCount() else 0.0))
