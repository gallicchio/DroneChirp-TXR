"""fidnear.py BOARD [R]: every fiducial rule area's centre, and the copper on its layers whose nearest edge lies within R
(default 0.5) of its 1.5 mm circle: kind net layer gap (negative: inside).  Page mm.  (E9, agent 23f)"""
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); R = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
mm = pcbnew.ToMM
fids = []
for z in b.Zones():
    if z.GetIsRuleArea() and z.GetZoneName() == "fiducial":
        bb = z.GetBoundingBox(); c = bb.GetCenter()
        fids.append((mm(c.x), mm(c.y), [b.GetLayerName(l) for l in z.GetLayerSet().Seq()]))
def segd(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)
for cx, cy, lays in fids:
    rows = []
    for t in b.GetTracks():
        tl = [b.GetLayerName(l) for l in t.GetLayerSet().Seq()]
        if not set(tl) & set(lays): continue
        if t.GetClass() == "PCB_VIA":
            d = math.hypot(mm(t.GetX()) - cx, mm(t.GetY()) - cy) - mm(t.GetWidth(pcbnew.F_Cu)) / 2
            what = "via d%.2f" % mm(t.GetWidth(pcbnew.F_Cu))
        else:
            s, e = t.GetStart(), t.GetEnd()
            d = segd(cx, cy, mm(s.x), mm(s.y), mm(e.x), mm(e.y)) - mm(t.GetWidth()) / 2
            what = "trk w%.2f (%.2f,%.2f)-(%.2f,%.2f)" % (mm(t.GetWidth()), mm(s.x), mm(s.y), mm(e.x), mm(e.y))
        if d - 1.5 < R: rows.append((d - 1.5, what, t.GetNetname(), ",".join(sorted(set(tl) & set(lays)))))
    for f in b.GetFootprints():
        for p in f.Pads():
            pl = [b.GetLayerName(l) for l in p.GetLayerSet().Seq() if pcbnew.IsCopperLayer(l)]
            if not set(pl) & set(lays): continue
            bb = p.GetBoundingBox()
            qx = min(max(cx, mm(bb.GetLeft())), mm(bb.GetRight())); qy = min(max(cy, mm(bb.GetTop())), mm(bb.GetBottom()))
            d = math.hypot(qx - cx, qy - cy)
            if d - 1.5 < R: rows.append((d - 1.5, "pad %s.%s" % (f.GetReference(), p.GetNumber()), p.GetNetname(), ",".join(sorted(set(pl) & set(lays)))))
    print("fiducial (%.2f,%.2f) %s: %d items within %.2f" % (cx, cy, "+".join(lays), len(rows), R))
    for r in sorted(rows): print("   %+.3f  %-44s %-12s %s" % r)
