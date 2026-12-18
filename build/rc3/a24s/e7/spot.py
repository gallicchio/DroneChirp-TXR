import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "t", "DroneChirp-ECP5", "tools"))
import pcbnew, route_neck_lib as NL
b = pcbnew.LoadBoard(sys.argv[1]); net = sys.argv[2]; L = b.GetLayerID(sys.argv[3]); x, y = float(sys.argv[4]), float(sys.argv[5])
for arc in ("kicad", 0.1, 0.05):
  for sep in (0.0005,):
    sp = [s for s in NL.union_spots(b, net, L, ARC=arc, sep=sep) if math.dist(s[1], (x, y)) < 0.8]
    print("ARC %s sep %g: %d spot(s) within 0.8 mm of (%.3f,%.3f):" % (arc, sep, len(sp), x, y))
    for d, mid, u, v in sorted(sp)[:12]:
        print("   %.4f mm at (%.3f,%.3f)  u (%.3f,%.3f) v (%.3f,%.3f)" % (d, mid[0], mid[1], u[0], u[1], v[0], v[1]))
NB = NL.Board(b)
for it in NB.by_net[net]:
    if L in it.layers and it.kind != "fill" and it.box[0] - 0.5 <= x <= it.box[2] + 0.5 and it.box[1] - 0.5 <= y <= it.box[3] + 0.5:
        print("  item", it.name(b), "lim", it.lim)
