"""dumpwin.py BOARD OUT.json LAYER X0 Y0 X1 Y1 (E9, agent 23f; KiCad Python; reads only; page mm): every copper item
on LAYER touching the window as polygons (TransformShapeToPolygon at the board's max error; zone fills clipped to the
window), with its net and kind, for plotting."""
import sys, json, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); out = sys.argv[2]; L = b.GetLayerID(sys.argv[3])
x0, y0, x1, y1 = (float(v) for v in sys.argv[4:8]); F = pcbnew.FromMM; mm = pcbnew.ToMM
win = pcbnew.BOX2I(pcbnew.VECTOR2I(F(x0), F(y0)), pcbnew.VECTOR2L(F(x1 - x0), F(y1 - y0)))
maxerr = b.GetDesignSettings().m_MaxError
def polys(ps):
    res = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        res.append([[mm(o.CPoint(k).x), mm(o.CPoint(k).y)] for k in range(o.PointCount())])
    return res
items = []
def take(it, kind, net, extra=""):
    ps = pcbnew.SHAPE_POLY_SET()
    it.TransformShapeToPolygon(ps, L, 0, maxerr, pcbnew.ERROR_OUTSIDE)
    items.append(dict(kind=kind, net=net, desc=extra, polys=polys(ps)))
for t in b.GetTracks():
    if not t.GetBoundingBox().Intersects(win) or not t.IsOnLayer(L):
        continue
    take(t, "via" if t.GetClass() == "PCB_VIA" else "track", t.GetNetname(), t.m_Uuid.AsString()[:8])
for f in b.GetFootprints():
    for p in f.Pads():
        if p.IsOnLayer(L) and p.GetBoundingBox().Intersects(win):
            take(p, "pad", p.GetNetname(), "%s.%s" % (f.GetReference(), p.GetNumber()))
clip = pcbnew.SHAPE_POLY_SET(); clip.NewOutline()
for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
    clip.Append(F(x), F(y))
for z in b.Zones():
    if z.GetIsRuleArea() or not z.IsOnLayer(L):
        continue
    fp = z.GetFilledPolysList(L)
    if fp.OutlineCount() == 0:
        continue
    c = pcbnew.SHAPE_POLY_SET(fp); c.BooleanIntersection(clip)
    if c.OutlineCount():
        items.append(dict(kind="fill", net=z.GetNetname(), desc=z.GetZoneName(), polys=polys(c)))
json.dump(dict(layer=sys.argv[3], win=[x0, y0, x1, y1], items=items), open(out, "w"))
print(len(items), "items")
