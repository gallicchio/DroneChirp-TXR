"""fpnear.py BOARD X0 Y0 X1 Y1 [--copper] (E13, pod agent 24; KiCad Python, reads only; page mm): the footprints whose
courtyard meets the window, by side, with position, rotation, courtyard box and pads (number, net, centre, size, layers);
with --copper also the tracks and vias in the window (net, layer, ends, width)."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
x0, y0, x1, y1 = map(float, sys.argv[2:6]); cu = "--copper" in sys.argv
short = lambda n: n.split("/")[-1]
def meets(bx):
    return not (bx[2] < x0 or bx[0] > x1 or bx[3] < y0 or bx[1] > y1)
for f in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
    side = "B" if f.IsFlipped() else "F"
    c = f.GetCourtyard(b.GetLayerID("B.CrtYd" if side == "B" else "F.CrtYd"))
    if c.OutlineCount():
        bb = c.BBox(); cb = (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
    else:
        bb = f.GetBoundingBox(); cb = (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
    if not meets(cb):
        continue
    p = f.GetPosition()
    print("%-6s %s (%.3f, %.3f) rot %3.0f crtyd (%.2f,%.2f)-(%.2f,%.2f) %s" % (
        f.GetReference(), side, mm(p.x), mm(p.y), f.GetOrientationDegrees(), *cb, f.GetFPIDAsString().split(":")[-1]))
    for q in f.Pads():
        c_ = q.GetPosition()
        lay = "TH" if q.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else ("F" if q.IsOnLayer(pcbnew.F_Cu) else "B")
        print("    pad %-3s %-22s (%.3f, %.3f) %.2fx%.2f %s" % (q.GetNumber(), short(q.GetNetname())[:22], mm(c_.x), mm(c_.y),
                                                            mm(q.GetBoundingBox().GetWidth()), mm(q.GetBoundingBox().GetHeight()), lay))
if cu:
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition()
            if x0 <= mm(p.x) <= x1 and y0 <= mm(p.y) <= y1:
                print("via   %-22s (%.3f, %.3f) d%.2f/%.2f" % (short(t.GetNetname())[:22], mm(p.x), mm(p.y),
                                                            mm(t.GetWidth(pcbnew.F_Cu)), mm(t.GetDrillValue())))
        else:
            a, e = t.GetStart(), t.GetEnd()
            if (x0 <= mm(a.x) <= x1 and y0 <= mm(a.y) <= y1) or (x0 <= mm(e.x) <= x1 and y0 <= mm(e.y) <= y1):
                print("track %-22s %-6s (%.3f, %.3f)-(%.3f, %.3f) w%.3f" % (short(t.GetNetname())[:22], t.GetLayerName(),
                                                                          mm(a.x), mm(a.y), mm(e.x), mm(e.y), mm(t.GetWidth())))
if "--rules" in sys.argv:
    for z in b.Zones():
        bb = z.GetBoundingBox(); zb = (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
        if not meets(zb):
            continue
        lays = ",".join(b.GetLayerName(L) for L in z.GetLayerSet().Seq())
        if z.GetIsRuleArea():
            print("rule  %-24s (%.2f,%.2f)-(%.2f,%.2f) %s tracks%s vias%s pads%s pours%s" % (z.GetZoneName()[:24], *zb, lays[:40],
                  "X" if z.GetDoNotAllowTracks() else "ok", "X" if z.GetDoNotAllowVias() else "ok", "X" if z.GetDoNotAllowPads() else "ok",
                  "X" if z.GetDoNotAllowZoneFills() else "ok"))
        else:
            print("zone  %-24s %-14s (%.2f,%.2f)-(%.2f,%.2f) %s" % (z.GetZoneName()[:24], z.GetNetname().split("/")[-1][:14], *zb, lays[:40]))
