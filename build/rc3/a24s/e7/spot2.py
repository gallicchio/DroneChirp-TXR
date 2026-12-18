import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "t", "DroneChirp-ECP5", "tools"))
import pcbnew, route_neck_lib as NL
b = pcbnew.LoadBoard(sys.argv[1]); net = sys.argv[2]; L = b.GetLayerID(sys.argv[3]); x, y = float(sys.argv[4]), float(sys.argv[5])
U = NL.union_poly(b, net, L)
box = pcbnew.SHAPE_POLY_SET(); ch = pcbnew.SHAPE_LINE_CHAIN()
for px, py in ((x - 1.5, y - 1.5), (x + 1.5, y - 1.5), (x + 1.5, y + 1.5), (x - 1.5, y + 1.5)):
    ch.Append(NL.F(px), NL.F(py))
ch.SetClosed(True); box.AddOutline(ch)
U.BooleanIntersection(box)
print("clipped union: %d outline(s)" % U.OutlineCount())
for arc in ("kicad", NL.UARC, 0.1):
    sp = []
    for k in range(U.OutlineCount()):
        sp += NL.outline_necks(U.UnitSet(k), ARC=arc, sep=0.0005)
    sp = [s for s in sp if math.dist(s[1], (x, y)) < 0.8]
    print("ARC %s: %d spot(s) under %.3f within 0.8 mm:" % (arc, len(sp), NL.MIN_NECK))
    for d, mid, u, v in sorted(sp)[:8]:
        print("   %.4f mm at (%.3f,%.3f)  u (%.3f,%.3f) v (%.3f,%.3f)" % (d, mid[0], mid[1], u[0], u[1], v[0], v[1]))
