"""kpoly.py BOARD OUT.json NET LAYER X0 Y0 X1 Y1 [--maxerr MM] [--nofill] [--skip DESC]  (E7b; KiCad Python; reads only)
NET's copper on LAYER as KiCad's connection_width test builds it (drc_test_provider_connection_width.cpp, as far as it
can be followed from outside): every track, via and pad of the net turned to polygons with TransformShapeToPolygon
(clearance 0, the board's max error, ERROR_OUTSIDE), the zones' saved fills added, the union fractured.  Items whose
box misses the window (plus 1 mm) are left out, and the fill is clipped to the window plus 1 mm, so only that corner
of the polygon is exact; the chains are written with their vertex indices (page mm)."""
import sys, json, pcbnew
a = sys.argv[1:]
b = pcbnew.LoadBoard(a[0]); out, net, lname = a[1], a[2], a[3]
x0, y0, x1, y1 = (float(v) for v in a[4:8])
L = b.GetLayerID(lname); mm = pcbnew.ToMM; F = pcbnew.FromMM
maxerr = F(float(a[a.index("--maxerr") + 1])) if "--maxerr" in a else b.GetDesignSettings().m_MaxError
skip = a[a.index("--skip") + 1] if "--skip" in a else None
m = 1.0
win = pcbnew.BOX2I(pcbnew.VECTOR2I(F(x0 - m), F(y0 - m)), pcbnew.VECTOR2L(F(x1 - x0 + 2 * m), F(y1 - y0 + 2 * m)))
P = pcbnew.SHAPE_POLY_SET()
used = []
def take(it, desc):
    if skip and skip in desc:
        return
    it.TransformShapeToPolygon(P, L, 0, maxerr, pcbnew.ERROR_OUTSIDE); used.append(desc)
for t in b.GetTracks():
    if t.GetNetname() != net or not t.GetBoundingBox().Intersects(win):
        continue
    if t.GetClass() == "PCB_VIA":
        if t.FlashLayer(L):
            take(t, "via (%.3f,%.3f)" % (mm(t.GetPosition().x), mm(t.GetPosition().y)))
    elif t.IsOnLayer(L):
        take(t, "track (%.3f,%.3f)-(%.3f,%.3f) w%.3f" % (mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth())))
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname() == net and p.FlashLayer(L) and p.GetBoundingBox().Intersects(win):
            take(p, "pad %s.%s" % (f.GetReference(), p.GetNumber()))
if "--nofill" not in a:
    w = pcbnew.SHAPE_POLY_SET(); w.NewOutline()
    for (x, y) in ((x0 - m, y0 - m), (x1 + m, y0 - m), (x1 + m, y1 + m), (x0 - m, y1 + m)):
        w.Append(F(x), F(y))
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.GetNetname() == net and z.IsOnLayer(L):
            c = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(L)); c.BooleanIntersection(w)
            P.Append(c); used.append("fill " + z.GetZoneName())
P.Simplify()
P.Fracture()
chains = []
for i in range(P.OutlineCount()):
    o = P.COutline(i)
    chains.append([(o.CPoint(k).x, o.CPoint(k).y) for k in range(o.PointCount())])
json.dump({"window": [x0, y0, x1, y1], "maxerr_nm": int(maxerr), "used": used, "chains": chains}, open(out, "w"))
print("max error %.4f mm; items %d (%s); chains %d, vertices %d" % (mm(maxerr), len(used), "; ".join(used[:12]), len(chains), sum(len(c) for c in chains)))
