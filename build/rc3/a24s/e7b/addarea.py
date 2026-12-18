"""addarea.py BOARD OUT MARGIN_MM  (E7b; KiCad Python): BOARD with one more rule area per BGA_FANOUT area, "BGA_EXITS":
the same box grown by MARGIN on every side, every copper layer, nothing kept out (as gen/board.rule_areas makes
BGA_FANOUT) - the band where gen/bga's escape ends and gen/routes.exit_stacks / exit_vias lay their 0.1 mm lines."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); out = sys.argv[2]; M = pcbnew.FromMM(float(sys.argv[3]))
KEEP = []
n = 0
for z in list(b.Zones()):
    if not (z.GetIsRuleArea() and z.GetZoneName() == "BGA_FANOUT"):
        continue
    bb = z.Outline().BBox()
    y = pcbnew.ZONE(b); KEEP.append(y)
    y.SetIsRuleArea(True); y.SetZoneName("BGA_EXITS"); y.SetLayerSet(z.GetLayerSet())
    for s in ("SetDoNotAllowZoneFills", "SetDoNotAllowTracks", "SetDoNotAllowVias", "SetDoNotAllowPads", "SetDoNotAllowFootprints"):
        if hasattr(y, s):
            getattr(y, s)(False)
    ol = y.Outline(); ol.NewOutline()
    for (x_, y_) in ((bb.GetLeft() - M, bb.GetTop() - M), (bb.GetRight() + M, bb.GetTop() - M),
                     (bb.GetRight() + M, bb.GetBottom() + M), (bb.GetLeft() - M, bb.GetBottom() + M)):
        ol.Append(x_, y_)
    b.Add(y); n += 1
    print("BGA_EXITS (%.2f, %.2f)-(%.2f, %.2f)" % tuple(pcbnew.ToMM(v) for v in (bb.GetLeft() - M, bb.GetTop() - M, bb.GetRight() + M, bb.GetBottom() + M)))
pcbnew.SaveBoard(out, b)
print(n, "areas added")
