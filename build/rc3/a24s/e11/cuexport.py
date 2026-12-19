"""cuexport.py BOARD X0 Y0 X1 Y1 OUT.json (E11, agent 23f; KiCad Python, reads only; page mm): every copper item touching the
window, by layer: tracks (segment, half width), vias (disc per layer), pads (polygon, with their net), and rule areas
that keep out vias or tracks (polygon, layers, what they keep out).  For spotfind.py."""
import sys, json, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
x0, y0, x1, y1 = map(float, sys.argv[2:6])
def near(bb, m=1.0):
    return mm(bb.GetLeft()) <= x1 + m and mm(bb.GetRight()) >= x0 - m and mm(bb.GetTop()) <= y1 + m and mm(bb.GetBottom()) >= y0 - m
out = {"tracks": [], "vias": [], "pads": [], "areas": []}
cu = [l for l in b.GetEnabledLayers().CuStack()]
names = {l: b.GetLayerName(l) for l in cu}
for t in b.GetTracks():
    if not near(t.GetBoundingBox()):
        continue
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition()
        out["vias"].append({"net": t.GetNetname(), "x": mm(p.x), "y": mm(p.y), "drill": mm(t.GetDrillValue()),
                            "r": {names[l]: mm(t.GetWidth(l)) / 2 for l in cu if t.IsOnLayer(l) and t.FlashLayer(l)}})
    else:
        a, c = t.GetStart(), t.GetEnd()
        out["tracks"].append({"net": t.GetNetname(), "layer": t.GetLayerName(), "a": [mm(a.x), mm(a.y)], "b": [mm(c.x), mm(c.y)], "hw": mm(t.GetWidth()) / 2})
for f in b.GetFootprints():
    for p in f.Pads():
        if not near(p.GetBoundingBox()):
            continue
        for l in cu:
            if not p.IsOnLayer(l) or not p.FlashLayer(l):
                continue
            ps = pcbnew.SHAPE_POLY_SET()
            p.TransformShapeToPolygon(ps, l, 0, pcbnew.FromMM(0.002), pcbnew.ERROR_INSIDE)
            for i in range(ps.OutlineCount()):
                o = ps.Outline(i)
                out["pads"].append({"net": p.GetNetname(), "ref": "%s.%s" % (f.GetReference(), p.GetNumber()), "layer": names[l],
                                    "pts": [[mm(o.CPoint(j).x), mm(o.CPoint(j).y)] for j in range(o.PointCount())],
                                    "hole": mm(p.GetDrillSizeX()) if p.GetDrillSizeX() else 0})
for z in b.Zones():
    if not z.GetIsRuleArea() or not near(z.GetBoundingBox()):
        continue
    o = z.Outline().Outline(0)
    out["areas"].append({"name": z.GetZoneName(), "layers": [b.GetLayerName(l) for l in z.GetLayerSet().Seq()],
                         "no_vias": z.GetDoNotAllowVias(), "no_tracks": z.GetDoNotAllowTracks(), "no_pads": z.GetDoNotAllowPads(),
                         "pts": [[mm(o.CPoint(j).x), mm(o.CPoint(j).y)] for j in range(o.PointCount())]})
json.dump(out, open(sys.argv[6], "w"))
print("tracks %d vias %d pads %d areas %d" % tuple(len(out[k]) for k in ("tracks", "vias", "pads", "areas")))
