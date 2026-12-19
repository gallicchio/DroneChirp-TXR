"""areas.py BOARD [X0 Y0 X1 Y1]  (E9, agent 23f; KiCad Python; reads only): every keepout rule area (board's and
footprints'), with its name, owner, layers, what it keeps out and its box; with a window, only those touching it."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
win = [float(v) for v in sys.argv[2:6]] if len(sys.argv) > 5 else None
def show(z, owner):
    bb = z.Outline().BBox(); box = (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
    if win and (box[2] < win[0] or box[0] > win[2] or box[3] < win[1] or box[1] > win[3]):
        return
    no = [n for n, f in (("tracks", "GetDoNotAllowTracks"), ("vias", "GetDoNotAllowVias"), ("pads", "GetDoNotAllowPads"),
                         ("fills", "GetDoNotAllowZoneFills"), ("footprints", "GetDoNotAllowFootprints")) if getattr(z, f)()]
    if not no:
        return
    print("%-14s %-10s %-28s no %-30s (%.2f, %.2f)-(%.2f, %.2f)" % (repr(z.GetZoneName()), owner, z.LayerMaskDescribe()[:28], ",".join(no), *box))
for z in b.Zones():
    if z.GetIsRuleArea():
        show(z, "board")
for f in b.GetFootprints():
    for z in f.Zones():
        if z.GetIsRuleArea():
            show(z, f.GetReference())
