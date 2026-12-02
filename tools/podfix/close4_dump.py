"""close4_dump.py BOARD OUT.json -- (Pod fix agent 5) the routed board's copper for close4.py's grid search, in board mm
(KiCad's origin 25,25 removed): tracks, vias, pad polygons, filled zones per layer (net, outlines, holes), rule areas,
Edge.Cuts, footprints (ref, fp id, x, y, rot) and the net classes.  KiCad's python."""
import sys, json, pcbnew
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import board_frame as BF        # tools/board_frame.py: BF.load opens a board in the design frame (board + 25), wherever it sits on its page
O = BF.DESIGN_CORNER[0]         # design frame = board + 25, both axes
b = BF.load(sys.argv[1]); mm = pcbnew.ToMM
CU = [l for l in b.GetEnabledLayers().CuStack()]
LN = {l: b.GetLayerName(l) for l in CU}


def chain(c):
    return [(round(mm(c.CPoint(i).x) - O, 4), round(mm(c.CPoint(i).y) - O, 4)) for i in range(c.PointCount())]


def polys(ps):
    out = []
    for i in range(ps.OutlineCount()):
        out.append({"outer": chain(ps.Outline(i)), "holes": [chain(ps.Hole(i, h)) for h in range(ps.HoleCount(i))]})
    return out


D = {"layers": [LN[l] for l in CU], "tracks": [], "vias": [], "pads": [], "zones": [], "rules": [], "edge": [], "fps": []}
for t in b.GetTracks():
    n = t.GetNetname()
    if t.Type() == pcbnew.PCB_VIA_T:
        p = t.GetPosition()
        D["vias"].append({"net": n, "x": mm(p.x) - O, "y": mm(p.y) - O, "d": mm(t.GetWidth(pcbnew.F_Cu)),
                          "drill": mm(t.GetDrillValue())})
    elif t.Type() == pcbnew.PCB_TRACE_T:
        s, e = t.GetStart(), t.GetEnd()
        D["tracks"].append({"net": n, "layer": t.GetLayerName(), "a": (mm(s.x) - O, mm(s.y) - O),
                            "b": (mm(e.x) - O, mm(e.y) - O), "w": mm(t.GetWidth())})
    else:       # arcs: as their polygon, one per layer
        ps = pcbnew.SHAPE_POLY_SET(); t.TransformShapeToPolygon(ps, t.GetLayer(), 0, pcbnew.FromMM(0.005), pcbnew.ERROR_OUTSIDE)
        D["pads"].append({"net": n, "ref": "ARC", "num": "", "layer": t.GetLayerName(), "polys": polys(ps)})
for fp in b.GetFootprints():
    p = fp.GetPosition()
    D["fps"].append({"ref": fp.GetReference(), "fp": str(fp.GetFPID().GetLibItemName()), "x": mm(p.x) - O,
                     "y": mm(p.y) - O, "rot": fp.GetOrientationDegrees(), "side": fp.GetLayerName()})
    for pad in fp.Pads():
        c = pad.GetPosition()
        if pad.HasHole() and not any(pad.IsOnLayer(l) and pad.FlashLayer(l) for l in CU):
            # an unplated hole (J1's pegs): no copper, but its hole is a wall (Pod fix agent 6: hole_clearance on pw5)
            D["pads"].append({"net": "", "ref": fp.GetReference(), "num": pad.GetNumber(), "layer": LN[CU[0]],
                              "x": mm(c.x) - O, "y": mm(c.y) - O, "polys": [], "drill": max(mm(pad.GetDrillSizeX()), mm(pad.GetDrillSizeY()))})
        for l in CU:
            if not pad.IsOnLayer(l) or not pad.FlashLayer(l):
                continue
            ps = pcbnew.SHAPE_POLY_SET()
            pad.TransformShapeToPolygon(ps, l, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_OUTSIDE)
            D["pads"].append({"net": pad.GetNetname(), "ref": fp.GetReference(), "num": pad.GetNumber(),
                              "layer": LN[l], "x": mm(c.x) - O, "y": mm(c.y) - O, "polys": polys(ps),
                              "drill": mm(pad.GetDrillSizeX()) if pad.HasHole() else 0.0})
for z in b.Zones():
    if z.GetIsRuleArea():
        D["rules"].append({"name": z.GetZoneName(), "layers": [LN[l] for l in z.GetLayerSet().Seq() if l in LN],
                           "no_tracks": z.GetDoNotAllowTracks(), "no_vias": z.GetDoNotAllowVias(),
                           "no_zones": z.GetDoNotAllowZoneFills(), "polys": polys(z.Outline())})
        continue
    for l in z.GetLayerSet().Seq():
        if l in LN and z.IsFilled():
            D["zones"].append({"net": z.GetNetname(), "layer": LN[l], "polys": polys(z.GetFilledPolysList(l))})
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        ps = pcbnew.SHAPE_POLY_SET(); d.TransformShapeToPolygon(ps, pcbnew.Edge_Cuts, 0, pcbnew.FromMM(0.01), pcbnew.ERROR_OUTSIDE)
        D["edge"] += polys(ps)
nc = {}
for n, net in b.GetNetsByName().items():
    try:
        nc[str(n)] = net.GetNetClassName()
    except Exception:
        pass
D["netclass"] = nc
json.dump(D, open(sys.argv[2], "w"))
print("dump: %d tracks, %d vias, %d pad shapes, %d zone fills, %d rule areas -> %s" % (
    len(D["tracks"]), len(D["vias"]), len(D["pads"]), len(D["zones"]), len(D["rules"]), sys.argv[2]))
