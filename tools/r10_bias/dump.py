
import json, sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); x0, y0, x1, y1 = map(float, sys.argv[2:6]); mm = pcbnew.ToMM
ob = b.GetBoardEdgesBoundingBox(); OX, OY = mm(ob.GetLeft()) + 0.05, mm(ob.GetTop()) + 0.05
inb = lambda x, y, m=2.0: x0 - m <= x <= x1 + m and y0 - m <= y <= y1 + m
P = lambda v: (round(mm(v.x) - OX, 3), round(mm(v.y) - OY, 3))
L = {pcbnew.F_Cu: "F.Cu", pcbnew.In1_Cu: "In1.Cu", pcbnew.In2_Cu: "In2.Cu", pcbnew.In3_Cu: "In3.Cu", pcbnew.In4_Cu: "In4.Cu", pcbnew.B_Cu: "B.Cu"}
out = dict(tracks=[], vias=[], pads=[], fps=[], edges=[])
for t in b.GetTracks():
    n = t.GetNetname().split("/")[-1]
    if t.GetClass() == "PCB_VIA":
        x, y = P(t.GetPosition())
        if inb(x, y):
            out["vias"].append((x, y, mm(t.GetWidth(pcbnew.F_Cu)), n))
    elif t.GetLayer() in L:
        a, c = P(t.GetStart()), P(t.GetEnd())
        if inb(*a) or inb(*c):
            out["tracks"].append((L[t.GetLayer()], a, c, mm(t.GetWidth()), n))
for fp in b.GetFootprints():
    x, y = P(fp.GetPosition())
    if not inb(x, y, 4):
        continue
    side = "B" if fp.GetLayer() == pcbnew.B_Cu else "F"
    cy = fp.GetCourtyard(pcbnew.B_CrtYd if side == "B" else pcbnew.F_CrtYd)
    poly = []
    if cy.OutlineCount():
        o = cy.Outline(0); poly = [P(o.CPoint(i)) for i in range(o.PointCount())]
    out["fps"].append((fp.GetReference(), side, x, y, poly))
    for p in fp.Pads():
        lays = [L[l] for l in L if p.IsOnLayer(l)]
        s = p.GetEffectivePolygon(pcbnew.F_Cu if "F.Cu" in lays else pcbnew.B_Cu, pcbnew.ERROR_INSIDE)
        if s.OutlineCount():
            o = s.Outline(0)
            out["pads"].append((lays, [P(o.CPoint(i)) for i in range(o.PointCount())], p.GetNetname().split("/")[-1],
                                "%s.%s" % (fp.GetReference(), p.GetNumber()), mm(p.GetDrillSize().x)))
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts and d.GetClass() == "PCB_SHAPE":
        try:
            out["edges"].append([P(q) for q in d.GetCorners()] if d.GetShape() == pcbnew.SHAPE_T_RECT else [P(d.GetStart()), P(d.GetEnd())])
        except Exception:
            pass
json.dump(out, open(sys.argv[6], "w"))
