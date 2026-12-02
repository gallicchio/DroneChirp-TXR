"""bridge_copper.py BOARD [OUT.json] -- (Pod fix agent 6, 2026-11-27; the coordinator's RC2 thermal gate) each slot
bridge's real copper, layer by layer: the area fraction of the bridge rectangle (gen/outline's COLD_BRIDGES across the
cold slot, SMA_BRIDGES across the SMA slot; the slot's own y span) covered by any copper on that layer: zone fills,
tracks, vias and pads, merged.  Prints a table against sim/thermal.py's fixed fractions (LANE, CENTRE, SMA_LINE) and
writes OUT.json as {"cold": [{"x0", "x1", "fr": {"fr_l1": .., ..}, "fills": {..}, "no_gnd_fill": {..}, "table"}, ..],
"sma": [..]} in thermal.py's layer names (l1 F.Cu, l2 In1, l3 In2, l4 B.Cu, l5 In3, l6 In4): the copper as laid, the
fills' share, and the copper a no-fill rule area would leave (the coordinator: GND fills spilled onto the bridges).
sim/thermal.py reads OUT.json through $THERMAL_BRIDGES.  KiCad's python."""
import sys, os, json
import pcbnew
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "gen"))
import outline as OL
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import board_frame as BF        # tools/board_frame.py: BF.load opens a board in the design frame (board + 25), wherever it sits on its page
O = BF.DESIGN_CORNER[0]         # design frame = board + 25, both axes
F = pcbnew.FromMM
LN = {"F.Cu": "fr_l1", "In1.Cu": "fr_l2", "In2.Cu": "fr_l3", "B.Cu": "fr_l4", "In3.Cu": "fr_l5", "In4.Cu": "fr_l6"}
TABLE = {"LANE": dict(fr_l1=0.25, fr_l2=1.0, fr_l3=0.1, fr_l4=0.1, fr_l5=0.0, fr_l6=0.0),
         "CENTRE": dict(fr_l1=0.35, fr_l2=1.0, fr_l3=0.4, fr_l4=0.35, fr_l5=0.0, fr_l6=0.0),
         "SMA_LINE": dict(fr_l1=0.2, fr_l2=1.0, fr_l3=0.0, fr_l4=0.0, fr_l5=0.0, fr_l6=0.0)}

b = BF.load(sys.argv[1])
LID = {b.GetLayerName(l): l for l in b.GetEnabledLayers().CuStack()}


def rect(x0, y0, x1, y1):
    ps = pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ps.Append(F(x + O), F(y + O))
    return ps


def area(ps):
    return sum(ps.Outline(i).Area() - sum(ps.Hole(i, k).Area() for k in range(ps.HoleCount(i)))
               for i in range(ps.OutlineCount())) / 1e12


def copper(layer, box):
    """areas on layer within box: all copper, the zone fills alone, the non-GND fills alone, and the copper with no GND
    fill (tracks, vias, pads, other nets' fills: what a no-fill rule area over the bridge would leave)"""
    L = LID[layer]; R = rect(*box)
    allc, fills, other = pcbnew.SHAPE_POLY_SET(), pcbnew.SHAPE_POLY_SET(), pcbnew.SHAPE_POLY_SET()
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(L):
            continue
        fp = z.GetFilledPolysList(L)
        if fp is None or fp.OutlineCount() == 0:
            continue
        fills.Append(fp)
        if z.GetNetname() != "GND":
            other.Append(fp)
    nof = pcbnew.SHAPE_POLY_SET(); nof.Append(other)
    for t in b.GetTracks():
        if t.IsOnLayer(L):
            t.TransformShapeToPolygon(nof, L, 0, F(0.005), pcbnew.ERROR_INSIDE)
    for fpt in b.GetFootprints():
        for pd in fpt.Pads():
            if pd.IsOnLayer(L) and pd.FlashLayer(L):
                pd.TransformShapeToPolygon(nof, L, 0, F(0.005), pcbnew.ERROR_INSIDE)
    allc.Append(fills); allc.Append(nof)
    out = []
    for ps in (allc, fills, other, nof):
        ps.Simplify()
        ps.BooleanIntersection(R)
        out.append(area(ps))
    return out


res = {"cold": [], "sma": []}
rows = [("cold", OL.COLD_SLOT_Y, x) for x in OL.COLD_BRIDGES] + [("sma", OL.SMA_SLOT_Y, x) for x in OL.SMA_BRIDGES]
inner_cold = [x for x in OL.COLD_BRIDGES if x[0] > 0.0 and x[1] < OL.W]
widest = max(inner_cold, key=lambda x: x[1] - x[0])
print("bridge             layer    copper  (fills  non-GND fills)  no GND fill  thermal.py")
for kind, y0, (x0, x1) in rows:
    if not (x0 > 0.0 and x1 < OL.W):
        continue        # the edge bridges are plain board in thermal.py
    box = (x0, y0, x1, y0 + OL.SLOT_W); A = (x1 - x0) * OL.SLOT_W
    tab = TABLE["SMA_LINE"] if kind == "sma" else TABLE["CENTRE"] if (x0, x1) == widest else TABLE["LANE"]
    tname = "SMA_LINE" if kind == "sma" else "CENTRE" if (x0, x1) == widest else "LANE"
    fr, fl, nf = {}, {}, {}
    for layer in LN:
        if layer not in LID:
            continue
        a, f_, o_, n_ = copper(layer, box)
        fr[LN[layer]] = round(min(1.0, a / A), 3); fl[LN[layer]] = round(min(1.0, f_ / A), 3)
        nf[LN[layer]] = round(min(1.0, n_ / A), 3)
        print("%-4s x %5.1f-%5.1f  %-7s  %5.2f   (%5.2f  %5.2f)  %5.2f      %4.2f %s" % (
            kind, x0, x1, layer, a / A, f_ / A, o_ / A, n_ / A, tab[LN[layer]], tname))
    res[kind].append({"x0": x0, "x1": x1, "fr": fr, "fills": fl, "no_gnd_fill": nf, "table": tname})
if len(sys.argv) > 2:
    json.dump(res, open(sys.argv[2], "w"), indent=1)
