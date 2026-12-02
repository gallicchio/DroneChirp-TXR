"""heater_tj_dump.py BOARD OUT.json -- (Pod fix agent 7, 2026-11-27; after the Pod release agent's
build/podrel/heater/q_dump.py) each heater pass transistor Q501-Q504: its position, its pads, and its collector net's
copper on B.Cu as polygons (pads, tracks, arcs, the zone fills), in board mm (KiCad's origin 25,25 removed), for
tools/podfix/heater_tj.py.  KiCad's python."""
import sys, json, pcbnew
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import board_frame as BF        # tools/board_frame.py: BF.load opens a board in the design frame (board + 25), wherever it sits on its page
O = BF.DESIGN_CORNER[0]         # design frame = board + 25, both axes
b = BF.load(sys.argv[1]); mm = pcbnew.ToMM
ERR = pcbnew.FromMM(0.005)


def chain(c):
    return [(round(mm(c.CPoint(i).x) - O, 4), round(mm(c.CPoint(i).y) - O, 4)) for i in range(c.PointCount())]


def polys(ps):
    return [{"outer": chain(ps.Outline(i)), "holes": [chain(ps.Hole(i, h)) for h in range(ps.HoleCount(i))]}
            for i in range(ps.OutlineCount())]


out = {}
for fp in b.GetFootprints():
    r = fp.GetReference()
    if r not in ("Q501", "Q502", "Q503", "Q504"):
        continue
    pads = []
    for p in fp.Pads():
        bb = p.GetBoundingBox()
        pads.append(dict(num=p.GetNumber(), net=p.GetNetname(), x=mm(p.GetPosition().x) - O, y=mm(p.GetPosition().y) - O,
                         x0=mm(bb.GetLeft()) - O, x1=mm(bb.GetRight()) - O, y0=mm(bb.GetTop()) - O, y1=mm(bb.GetBottom()) - O,
                         layer="B.Cu" if p.IsOnLayer(pcbnew.B_Cu) else "F.Cu"))
    cnet = [p["net"] for p in pads if p["num"] == "2"][0]
    cu = []                     # the collector's B.Cu copper: [{"what", "polys"}]
    for f2 in b.GetFootprints():
        for p in f2.Pads():
            if p.GetNetname() == cnet and p.IsOnLayer(pcbnew.B_Cu) and p.FlashLayer(pcbnew.B_Cu):
                ps = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps, pcbnew.B_Cu, 0, ERR, pcbnew.ERROR_OUTSIDE)
                cu.append({"what": "pad %s.%s" % (f2.GetReference(), p.GetNumber()), "polys": polys(ps)})
    vias = []
    for t in b.GetTracks():
        if t.GetNetname() != cnet:
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            vias.append((mm(t.GetPosition().x) - O, mm(t.GetPosition().y) - O))
            ps = pcbnew.SHAPE_POLY_SET(); t.TransformShapeToPolygon(ps, pcbnew.B_Cu, 0, ERR, pcbnew.ERROR_OUTSIDE)
            cu.append({"what": "via", "polys": polys(ps)})
        elif t.GetLayer() == pcbnew.B_Cu:
            ps = pcbnew.SHAPE_POLY_SET(); t.TransformShapeToPolygon(ps, pcbnew.B_Cu, 0, ERR, pcbnew.ERROR_OUTSIDE)
            cu.append({"what": "track", "polys": polys(ps)})
    zones = []
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != cnet or not z.IsOnLayer(pcbnew.B_Cu):
            continue
        fill = polys(z.GetFilledPolysList(pcbnew.B_Cu)) if z.IsFilled() else []
        area = sum(abs(sum(a[0] * c[1] - c[0] * a[1] for a, c in zip(q["outer"], q["outer"][1:] + q["outer"][:1]))) / 2
                   - sum(abs(sum(a[0] * c[1] - c[0] * a[1] for a, c in zip(h, h[1:] + h[:1]))) / 2 for h in q["holes"])
                   for q in fill)
        zones.append({"name": z.GetZoneName(), "priority": z.GetAssignedPriority(), "outline": polys(z.Outline()),
                      "fill_area_mm2": round(area, 2), "pieces": len(fill)})
        cu.append({"what": "zone " + z.GetZoneName(), "polys": fill})
    out[r] = dict(x=mm(fp.GetPosition().x) - O, y=mm(fp.GetPosition().y) - O, rot=fp.GetOrientationDegrees(),
                  side="B" if fp.IsFlipped() else "F", pads=pads, cnet=cnet, copper=cu, vias=vias, zones=zones)
json.dump(out, open(sys.argv[2], "w"))
for r, d in sorted(out.items()):
    print("%s at (%.2f, %.2f) side %s, %s: %d B.Cu collector shapes, %d vias, zones %s" % (
        r, d["x"], d["y"], d["side"], d["cnet"], len(d["copper"]), len(d["vias"]),
        ", ".join("%s %.1f mm2 in %d piece(s)" % (z["name"], z["fill_area_mm2"], z["pieces"]) for z in d["zones"]) or "none"))
