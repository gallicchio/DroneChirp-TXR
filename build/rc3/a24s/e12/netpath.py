import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
for net in sys.argv[2:]:
    by = {}
    for t in b.GetTracks():
        if t.GetNetname() != net or t.GetClass() == "PCB_VIA": continue
        L = b.GetLayerName(t.GetLayer()); by.setdefault(L, []).append(t)
    vias = [(round(pcbnew.ToMM(v.GetPosition().x) - 30, 2), round(pcbnew.ToMM(v.GetPosition().y) - 97, 2)) for v in b.GetTracks() if v.GetNetname() == net and v.GetClass() == "PCB_VIA"]
    print(net, "vias (board mm):", vias)
    for L, ts in by.items():
        xs = [pcbnew.ToMM(p.x) - 30 for t in ts for p in (t.GetStart(), t.GetEnd())]; ys = [pcbnew.ToMM(p.y) - 97 for t in ts for p in (t.GetStart(), t.GetEnd())]
        print("  %s: %d tracks, %.1f mm, x %.1f..%.1f, y %.1f..%.1f" % (L, len(ts), sum(pcbnew.ToMM(t.GetLength()) for t in ts), min(xs), max(xs), min(ys), max(ys)))
