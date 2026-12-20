import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
mm = pcbnew.ToMM
vias = [v for v in b.GetTracks() if v.GetClass() in ("PCB_VIA", "VIA")]
rows = []
for fp in b.GetFootprints():
    for ep in fp.Pads():
        if ep.GetNumber() not in ("EP", "0", "33", "17", "PAD") and not (ep.GetNumber().upper().startswith("EP")):
            continue
        if ep.GetNetname() not in ("GND",) and not ep.GetNetname().endswith("GND"):
            continue
        bb = ep.GetBoundingBox()
        x0, y0, x1, y1 = mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())
        if (x1 - x0) * (y1 - y0) < 1.0:
            continue
        n = sum(1 for v in vias if x0 <= mm(v.GetPosition().x) <= x1 and y0 <= mm(v.GetPosition().y) <= y1)
        rows.append((n, fp.GetReference(), fp.GetValue()[:24], x1 - x0, y1 - y0))
for r in sorted(rows):
    print("%2d vias  %-7s %-24s %.2fx%.2f" % r)
