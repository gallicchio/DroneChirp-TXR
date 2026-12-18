"""geo.py BOARD OUT.json X0 Y0 X1 Y1 NET LAYER  (E7b; KiCad Python; reads only): NET's copper on LAYER inside the window
as polygons (page mm): each zone's fill (as saved), each track, via and pad, with their kinds, for the neck search."""
import sys, json, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); out = sys.argv[2]
x0, y0, x1, y1 = (float(v) for v in sys.argv[3:7]); net, lname = sys.argv[7], sys.argv[8]
L = b.GetLayerID(lname); mm = pcbnew.ToMM
win = pcbnew.BOX2I(pcbnew.VECTOR2I(pcbnew.FromMM(x0), pcbnew.FromMM(y0)), pcbnew.VECTOR2L(pcbnew.FromMM(x1 - x0), pcbnew.FromMM(y1 - y0)))
def polys(ps):
    res = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        ring = [(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]
        holes = []
        for h in range(ps.HoleCount(i)):
            hh = ps.Hole(i, h)
            holes.append([(mm(hh.CPoint(k).x), mm(hh.CPoint(k).y)) for k in range(hh.PointCount())])
        res.append({"ring": ring, "holes": holes})
    return res
items = []
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetNetname() != net or not z.IsOnLayer(L):
        continue
    f = z.GetFilledPolysList(L)
    w = pcbnew.SHAPE_POLY_SET(); w.NewOutline()
    for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        w.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
    c = pcbnew.SHAPE_POLY_SET(f); c.BooleanIntersection(w)
    items.append({"kind": "fill", "name": z.GetZoneName(), "polys": polys(c)})
def add(kind, it, desc):
    ps = pcbnew.SHAPE_POLY_SET()
    it.TransformShapeToPolygon(ps, L, 0, pcbnew.FromMM(0.0005), pcbnew.ERROR_INSIDE)
    items.append({"kind": kind, "desc": desc, "polys": polys(ps)})
for t in b.GetTracks():
    if t.GetNetname() != net or not t.IsOnLayer(L) or not t.GetBoundingBox().Intersects(win):
        continue
    if t.GetClass() == "PCB_VIA":
        add("via", t, "via (%.3f,%.3f) d%.3f" % (mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetWidth(L))))
    else:
        add("track", t, "track (%.3f,%.3f)-(%.3f,%.3f) w%.3f" % (mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth())))
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname() == net and p.IsOnLayer(L) and p.GetBoundingBox().Intersects(win):
            add("pad", p, "pad %s.%s (%.3f,%.3f)" % (f.GetReference(), p.GetNumber(), mm(p.GetPosition().x), mm(p.GetPosition().y)))
json.dump({"window": [x0, y0, x1, y1], "net": net, "layer": lname, "items": items}, open(out, "w"))
print(len(items), "items:", [(i["kind"], i.get("desc", i.get("name")), sum(len(p["ring"]) for p in i["polys"])) for i in items])
