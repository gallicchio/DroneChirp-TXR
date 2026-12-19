"""geodump.py BOARD X0 Y0 X1 Y1 OUT.json (E12, agent 23f; KiCad Python, reads only; page mm): pads, tracks, vias and
zone outlines meeting the box, for plotgeo.py."""
import sys, json, pcbnew
mm = pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1]); x0, y0, x1, y1 = map(float, sys.argv[2:6])
inb = lambda x, y, m=1.0: x0 - m <= x <= x1 + m and y0 - m <= y <= y1 + m
out = {"pads": [], "trk": [], "via": [], "zones": []}
for f in b.GetFootprints():
    for p in f.Pads():
        x, y = mm(p.GetPosition().x), mm(p.GetPosition().y)
        if not inb(x, y):
            continue
        poly = p.GetEffectivePolygon(pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu, pcbnew.ERROR_INSIDE)
        o = poly.Outline(0); pts = [(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]
        out["pads"].append({"ref": "%s.%s" % (f.GetReference(), p.GetNumber()), "net": p.GetNetname().split("/")[-1],
                            "side": "B" if f.IsFlipped() else "F", "pts": pts, "th": p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH})
for t in b.GetTracks():
    s, e = t.GetStart(), t.GetEnd(); a = (mm(s.x), mm(s.y)); c = (mm(e.x), mm(e.y))
    if not (inb(*a) or inb(*c)):
        continue
    if t.Type() == pcbnew.PCB_VIA_T:
        out["via"].append({"net": t.GetNetname().split("/")[-1], "at": a, "d": mm(t.GetWidth(pcbnew.F_Cu))})
    else:
        out["trk"].append({"net": t.GetNetname().split("/")[-1], "layer": t.GetLayerName(), "a": a, "b": c, "w": mm(t.GetWidth())})
for z in b.Zones():
    if z.GetIsRuleArea():
        continue
    ol = z.Outline()
    for i in range(ol.OutlineCount()):
        o = ol.Outline(i); pts = [(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]
        if any(inb(x, y, 3) for x, y in pts) and z.GetNetname() != "GND":
            out["zones"].append({"net": z.GetNetname().split("/")[-1], "name": z.GetZoneName(), "layer": b.GetLayerName(z.GetLayer()), "pts": pts})
json.dump(out, open(sys.argv[6], "w"))
print({k: len(v) for k, v in out.items()})
