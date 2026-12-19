"""zthin.py BOARD ZONE LAYER OUT.json (E12, agent 23f; KiCad Python, reads only; page mm): a zone's filled polygons on
LAYER (refilled here, not saved) as outlines with holes, for thin.py."""
import sys, json, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
L = b.GetLayerID(sys.argv[3])
z = next(z for z in b.Zones() if z.GetZoneName() == sys.argv[2] and z.IsOnLayer(L))
filled = z.HasFilledPolysForLayer(L) and z.GetFilledPolysList(L).OutlineCount() > 0
if not filled:
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
sp = z.GetFilledPolysList(L)
out = []
for i in range(sp.OutlineCount()):
    o = sp.Outline(i)
    ring = [(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())]
    holes = []
    for h in range(sp.HoleCount(i)):
        hh = sp.Hole(i, h)
        holes.append([(mm(hh.CPoint(j).x), mm(hh.CPoint(j).y)) for j in range(hh.PointCount())])
    out.append([ring, holes])
json.dump({"filled_in_file": filled, "polys": out}, open(sys.argv[4], "w"))
print("polys", len(out), "filled in file", filled)
