"""viachk.py BOARD NET X0 Y0 X1 Y1 [STEP] (E12, agent 23f; KiCad Python, reads only; page mm): grid points in the box
where a 0.3/0.15 via of NET clears every other net's copper on every layer by 0.16 mm (pads on their layers, tracks,
vias; another via's drill by 0.25 mm edge to edge), stands in no rule area, and in no other net's non-GND pour outline
(listed, not refused: 'pour').  Prints the clear points with their nearest obstacle."""
import sys, math, pcbnew
mm, MM = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1]); net = sys.argv[2]; x0, y0, x1, y1 = map(float, sys.argv[3:7])
st = float(sys.argv[7]) if len(sys.argv) > 7 else 0.05
R, DR, CL = 0.15, 0.075, 0.16
import os; ALL = os.environ.get("VIACHK_ALL") == "1"
cu = [l for l in b.GetEnabledLayers().CuStack()]
items = []
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname().split("/")[-1] == net:
            continue
        for L in cu:
            if p.IsOnLayer(L):
                items.append(("pad %s.%s" % (f.GetReference(), p.GetNumber()), L, p))
for t in b.GetTracks():
    if t.GetNetname().split("/")[-1] == net:
        continue
    if t.Type() == pcbnew.PCB_VIA_T:
        items.append(("via %s" % t.GetNetname().split("/")[-1][:12], None, t))
    else:
        items.append(("%s %s" % (b.GetLayerName(t.GetLayer())[:3], t.GetNetname().split("/")[-1][:12]), t.GetLayer(), t))
zones = [z for z in b.Zones()]
def check(x, y):
    c = pcbnew.VECTOR2I(MM(x + 0), MM(y + 0))
    worst = (9.0, "")
    for name, L, it in items:
        pos = it.GetPosition() if name.startswith("via") else None
        if pos is not None:
            d = math.hypot(mm(pos.x) - x, mm(pos.y) - y)
            if d > 1.5:
                continue
            gap = d - R - mm(it.GetWidth(pcbnew.F_Cu)) / 2
            hole = d - DR - mm(it.GetDrillValue()) / 2
            g = min(gap - CL, hole - 0.25)
            if g < worst[0]:
                worst = (g, name)
            continue
        bb = it.GetBoundingBox()
        if mm(bb.GetLeft()) > x + 1.5 or mm(bb.GetRight()) < x - 1.5 or mm(bb.GetTop()) > y + 1.5 or mm(bb.GetBottom()) < y - 1.5:
            continue
        sh = it.GetEffectiveShape(L)
        # distance: shrink until collide
        lo, hi = 0.0, 1.5
        if sh.Collide(c, MM(R)):
            g = -1.0
        else:
            for _ in range(14):
                m = (lo + hi) / 2
                if sh.Collide(c, MM(R + m)):
                    hi = m
                else:
                    lo = m
            g = lo - CL
        if g < worst[0]:
            worst = (g, "%s@%s" % (name, b.GetLayerName(L)[:3]))
    notes = []
    for z in zones:
        if z.GetIsRuleArea():
            if z.Outline().Contains(c) and (z.GetDoNotAllowVias() or z.GetDoNotAllowTracks()):
                notes.append("rule area %s" % (z.GetZoneName() or "-"))
        elif z.GetNetname() not in ("GND", "") and z.GetNetname().split("/")[-1] != net and z.Outline().Contains(c):
            notes.append("pour %s %s" % (z.GetNetname().split("/")[-1], b.GetLayerName(z.GetLayer())))
    return worst, notes
n = 0
y = y0
while y <= y1 + 1e-9:
    x = x0
    while x <= x1 + 1e-9:
        (g, who), notes = check(x, y)
        if (g >= 0 or ALL) and not any(s.startswith("rule") for s in notes):
            print("CLEAR (%.2f,%.2f) margin %.3f nearest %s %s" % (x, y, g, who, "; ".join(notes)))
            n += 1
        x += st
    y += st
print("clear points:", n)
