"""epv.py BOARD (E14 draft, agent 23f; KiCad Python, reads only; page mm): the local items the coordinator judges the draft
on that a net check does not show: the vias inside U1405's and U104's paddles; DCLK_T's planned via at (75.50, 165.40)
and what lands on it; U1405.5's planned VPOS via at (74.71, 164.05) and its B stubs; the vias in pads (hole edge inside
an SMD pad of its own net), near the detector."""
import sys, math, pcbnew
mm, MM = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1]); short = lambda n: n.split("/")[-1]
F = {f.GetReference(): f for f in b.GetFootprints()}
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
for ref in ("U1405", "U104"):
    ep = next(p for p in F[ref].Pads() if p.GetNumber() == "EP")
    sh = ep.GetEffectiveShape(F[ref].GetLayer() if False else (pcbnew.B_Cu if F[ref].GetLayer() == pcbnew.B_Cu else pcbnew.F_Cu))
    inside = [v for v in vias if ep.HitTest(v.GetPosition())]
    print("%s paddle (%.2f, %.2f): %d via(s) in it: %s" % (ref, mm(ep.GetPosition().x), mm(ep.GetPosition().y), len(inside),
          ", ".join("%s (%.2f, %.2f) %.2f/%.2f" % (short(v.GetNetname()), mm(v.GetPosition().x), mm(v.GetPosition().y), mm(v.GetWidth(pcbnew.F_Cu)), mm(v.GetDrillValue())) for v in inside)))
def near(x, y, r=0.06):
    return [v for v in vias if math.hypot(mm(v.GetPosition().x) - x, mm(v.GetPosition().y) - y) < r]
for what, x, y in (("DCLK_T planned via", 75.50, 165.40), ("U1405.5 VPOS via", 74.71, 164.05)):
    vv = near(x, y)
    print("%s at (%.2f, %.2f): %s" % (what, x, y, ", ".join("%s %.2f/%.2f" % (short(v.GetNetname()), mm(v.GetWidth(pcbnew.F_Cu)), mm(v.GetDrillValue())) for v in vv) or "ABSENT"))
    for v in vv:
        c = v.GetPosition(); on = []
        for f in b.GetFootprints():
            for p in f.Pads():
                if p.GetNetname() == v.GetNetname() and any(p.IsOnLayer(L) and p.GetEffectiveShape(L).Collide(c, MM(mm(v.GetWidth(pcbnew.F_Cu)) / 2)) for L in (pcbnew.F_Cu, pcbnew.B_Cu)):
                    on.append("%s.%s" % (f.GetReference(), p.GetNumber()))
        tr = ["%s (%.2f,%.2f)-(%.2f,%.2f) w %.2f" % (b.GetLayerName(t.GetLayer()), mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth()))
              for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T and t.GetNetname() == v.GetNetname()
              and (math.hypot(mm(t.GetStart().x) - x, mm(t.GetStart().y) - y) < 0.06 or math.hypot(mm(t.GetEnd().x) - x, mm(t.GetEnd().y) - y) < 0.06)]
        print("     pads touching it: %s; tracks ending on it: %s" % (" ".join(on) or "none", "; ".join(tr) or "none"))
print("vias in pads (hole edge inside an SMD pad of the via's net), page x 70-85, y 155-170:")
for v in vias:
    x, y = mm(v.GetPosition().x), mm(v.GetPosition().y)
    if not (70 <= x <= 85 and 155 <= y <= 170): continue
    c, hr = v.GetPosition(), mm(v.GetDrillValue()) / 2
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.GetNumber() != "EP" and p.GetNetname() == v.GetNetname():
                L = pcbnew.B_Cu if p.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu
                if p.GetEffectiveShape(L).Collide(c, MM(hr) - 1):
                    print("   %s.%s %s: via (%.2f, %.2f) %.2f/%.2f" % (f.GetReference(), p.GetNumber(), short(v.GetNetname()), x, y, mm(v.GetWidth(pcbnew.F_Cu)), mm(v.GetDrillValue())))
