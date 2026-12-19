"""viamap.py BOARD X0 Y0 X1 Y1 STEP (E12 U1405 study, agent 23f; KiCad Python, reads only; page mm): an ASCII map of
where a 0.3/0.15 +3V3_RF via clears every fixed copper by 0.16 mm (0.25 mm hole to hole), leaving out what would move
with U1405 (its nets, its own parts, its paddle's vias).  'R': clear and on a +3V3_RF In4 fill; 'o': clear, no
+3V3_RF fill under it; '#': blocked by fixed copper; 'U': U1405's own pads."""
import sys, math, pcbnew
mm, MM = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1]); x0, y0, x1, y1, st = map(float, sys.argv[2:7])
MOVE_NETS = {"DCLK_DECL", "DCLK_CRMS", "DCLK_DECLR", "DCLK_VINM", "DET_CLK", "DCLK_IN", "DCLK_T", "+3V3_RF"}
MOVE_REFS = {"U1405", "C1436", "R1431", "C1435", "C1437", "R1432", "C1434", "R1430"}
EPBOX = (75.9, 159.65, 78.1, 161.85)
R, DR, CL = 0.15, 0.075, 0.16
cu = list(b.GetEnabledLayers().CuStack())
segs, vias, pads, upads = [], [], [], []
short = lambda n: n.split("/")[-1]
for f in b.GetFootprints():
    for p in f.Pads():
        if f.GetReference() == "U1405":
            upads.append(p); continue
        if f.GetReference() in MOVE_REFS or short(p.GetNetname()) in MOVE_NETS:
            continue
        for L in cu:
            if p.IsOnLayer(L):
                pads.append((L, p))
for t in b.GetTracks():
    if short(t.GetNetname()) in MOVE_NETS:
        continue
    if t.Type() == pcbnew.PCB_VIA_T:
        x, y = mm(t.GetPosition().x), mm(t.GetPosition().y)
        if EPBOX[0] <= x <= EPBOX[2] and EPBOX[1] <= y <= EPBOX[3] and short(t.GetNetname()) == "GND":
            continue
        vias.append((x, y, mm(t.GetWidth(pcbnew.F_Cu)) / 2, mm(t.GetDrillValue()) / 2))
    else:
        segs.append((t.GetLayer(), t))
in4 = [(z, z.GetFilledPolysList(pcbnew.In4_Cu)) for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(pcbnew.In4_Cu) and short(z.GetNetname()) != "+3V3_RF"]
fills = [z.GetFilledPolysList(z.GetLayer()) for z in b.Zones() if not z.GetIsRuleArea() and short(z.GetNetname()) == "+3V3_RF"]
def near_box(it, x, y, m=1.0):
    bb = it.GetBoundingBox()
    return not (mm(bb.GetLeft()) > x + m or mm(bb.GetRight()) < x - m or mm(bb.GetTop()) > y + m or mm(bb.GetBottom()) < y - m)
def code(x, y):
    c = pcbnew.VECTOR2I(MM(x), MM(y))
    for p in []:
        if p.GetEffectiveShape(pcbnew.B_Cu).Collide(c, MM(R + CL)):
            return "U"
    for vx, vy, vr, vd in vias:
        d = math.hypot(vx - x, vy - y)
        if d < R + vr + CL or d < DR + vd + 0.25:
            return "#"
    for L, p in pads:
        if near_box(p, x, y) and p.GetEffectiveShape(L).Collide(c, MM(R + CL)):
            return "#"
    for L, t in segs:
        if near_box(t, x, y) and t.GetEffectiveShape(L).Collide(c, MM(R + CL)):
            return "#"
    if any(f.Contains(c) for f in fills):
        return "R"
    for z, f in in4:
        if f.Contains(c):
            return {"GND": "g", "+2V5_SMP": "S"}.get(short(z.GetNetname()), "x")
    return "o"
nx = int(round((x1 - x0) / st)) + 1; ny = int(round((y1 - y0) / st)) + 1
print("      " + "".join(("%-10d" % int(x0 + i * st)) if abs((x0 + i * st) - round(x0 + i * st)) < 1e-6 else "" for i in range(nx))[:nx + 10])
for j in range(ny):
    y = y0 + j * st
    print("%6.1f " % y + "".join(code(x0 + i * st, y) for i in range(nx)))
