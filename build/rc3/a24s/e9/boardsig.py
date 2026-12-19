"""boardsig.py BOARD OUT.txt (E9, agent 23f; KiCad Python; reads only): the board as sorted lines without UUIDs, for
`comm`: tracks, vias, footprints (position, side, fields), zones (outline and a hash of each layer's fill), drawings.
Page mm to 0.001."""
import sys, hashlib, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
def p(v):
    return "(%.3f,%.3f)" % (mm(v.x), mm(v.y))
out = []
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        out.append("via %s %s d%.3f/%.3f %s-%s" % (t.GetNetname(), p(t.GetPosition()), mm(t.GetWidth(pcbnew.F_Cu)),
                   mm(t.GetDrillValue()), b.GetLayerName(t.TopLayer()), b.GetLayerName(t.BottomLayer())))
    else:
        a, c = sorted([p(t.GetStart()), p(t.GetEnd())])
        out.append("track %s %s %s %s w%.3f" % (t.GetNetname(), t.GetLayerName(), a, c, mm(t.GetWidth())))
for f in b.GetFootprints():
    flds = ";".join("%s=%s" % (fl.GetName(), fl.GetText()) for fl in sorted(f.GetFields(), key=lambda x: x.GetName())
                    if fl.GetName() not in ("Reference",))
    out.append("fp %s %s %s r%.1f %s dnp%d [%s]" % (f.GetReference(), f.GetFPID().GetLibItemName(), p(f.GetPosition()),
               f.GetOrientationDegrees(), f.GetLayerName(), f.IsDNP(), flds))
    for pd in f.Pads():
        out.append("pad %s.%s %s %s" % (f.GetReference(), pd.GetNumber(), pd.GetNetname(), p(pd.GetPosition())))
for z in b.Zones():
    ol = z.Outline()
    pts = " ".join(p(ol.CVertex(k)) for k in range(ol.TotalVertices()))
    out.append("zone %r %s %s pri%d rule%d outline %s" % (z.GetZoneName(), z.GetNetname(), z.LayerMaskDescribe(),
               z.GetAssignedPriority(), z.GetIsRuleArea(), hashlib.md5(pts.encode()).hexdigest()[:12]))
    if not z.GetIsRuleArea():
        for L in z.GetLayerSet().Seq():
            fp = z.GetFilledPolysList(L)
            s = ";".join(" ".join(p(fp.Outline(i).CPoint(k)) for k in range(fp.Outline(i).PointCount())) for i in range(fp.OutlineCount()))
            out.append("fill %r %s %s islands%d %s" % (z.GetZoneName(), z.GetNetname(), b.GetLayerName(L), fp.OutlineCount(),
                       hashlib.md5(s.encode()).hexdigest()[:12]))
for d in b.GetDrawings():
    try:
        out.append("draw %s %s %s %s" % (d.GetClass(), d.GetLayerName(), p(d.GetStart()), p(d.GetEnd())))
    except Exception:
        out.append("draw %s %s" % (d.GetClass(), d.GetLayerName()))
out.sort()
open(sys.argv[2], "w").write("\n".join(out) + "\n")
print(len(out), "lines")
