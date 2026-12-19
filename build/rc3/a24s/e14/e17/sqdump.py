"""sqdump.py OUT.json PLAN X0 Y0 X1 Y1 (E17, agent 23f; KiCad Python, reads only): every track, via, pad and rule-area
keep-out of PLAN meeting the box (grown 2 mm), board frame, for sqpath.py."""
import sys, json, pcbnew
mm = lambda p: (pcbnew.ToMM(p.x) - 30, pcbnew.ToMM(p.y) - 97)
out, f = sys.argv[1], sys.argv[2]; X0, Y0, X1, Y1 = [float(v) for v in sys.argv[3:7]]
X0 -= 2; Y0 -= 2; X1 += 2; Y1 += 2
b = pcbnew.LoadBoard(f); items = []
for t in b.GetTracks():
    n = t.GetNetname().split("/")[-1]
    if t.GetClass() == "PCB_VIA":
        c = mm(t.GetPosition())
        if X0 < c[0] < X1 and Y0 < c[1] < Y1:
            items.append({"k": "via", "net": n, "a": c, "r": pcbnew.ToMM(t.GetWidth(t.TopLayer())) / 2})
    else:
        a, c = mm(t.GetStart()), mm(t.GetEnd())
        if not (max(a[0], c[0]) < X0 or min(a[0], c[0]) > X1 or max(a[1], c[1]) < Y0 or min(a[1], c[1]) > Y1):
            items.append({"k": "track", "net": n, "L": b.GetLayerName(t.GetLayer()), "a": a, "b": c, "r": pcbnew.ToMM(t.GetWidth()) / 2})
for fp in b.GetFootprints():
    for p in fp.Pads():
        bb = p.GetBoundingBox(); x0, y0 = mm(bb.GetOrigin()); x1, y1 = x0 + pcbnew.ToMM(bb.GetWidth()), y0 + pcbnew.ToMM(bb.GetHeight())
        if x1 < X0 or x0 > X1 or y1 < Y0 or y0 > Y1: continue
        items.append({"k": "pad", "net": p.GetNetname().split("/")[-1], "ref": "%s.%s" % (fp.GetReference(), p.GetNumber()),
                      "box": [x0, y0, x1, y1], "lays": [b.GetLayerName(l) for l in p.GetLayerSet().CuStack()], "tht": p.GetDrillSize().x > 0})
for z in b.Zones():
    if not z.GetIsRuleArea(): continue
    bb = z.GetBoundingBox(); x0, y0 = mm(bb.GetOrigin()); x1, y1 = x0 + pcbnew.ToMM(bb.GetWidth()), y0 + pcbnew.ToMM(bb.GetHeight())
    if x1 < X0 or x0 > X1 or y1 < Y0 or y0 > Y1: continue
    o = z.Outline().Outline(0)
    pts = [mm(o.CPoint(i)) for i in range(o.PointCount())]
    items.append({"k": "rule", "pts": pts, "lays": [b.GetLayerName(l) for l in z.GetLayerSet().CuStack()],
                  "notrack": z.GetDoNotAllowTracks(), "novia": z.GetDoNotAllowVias()})
json.dump(items, open(out, "w"))
print(len(items), "items")
