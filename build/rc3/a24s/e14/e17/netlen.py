"""netlen.py NET PCB... (agent 23f, reads only): NET's track length by layer and via count on each board."""
import sys, math, pcbnew, collections
net = sys.argv[1]
for f in sys.argv[2:]:
    b = pcbnew.LoadBoard(f); L = collections.Counter(); nv = 0; ys = []
    for t in b.GetTracks():
        if t.GetNetname().split("/")[-1] != net: continue
        if t.GetClass() == "PCB_VIA": nv += 1; continue
        a, c = t.GetStart(), t.GetEnd()
        L[b.GetLayerName(t.GetLayer())] += math.hypot(pcbnew.ToMM(a.x - c.x), pcbnew.ToMM(a.y - c.y))
        ys += [pcbnew.ToMM(a.y) - 97, pcbnew.ToMM(c.y) - 97]
    print("%-60s %6.1f mm (%s), %d vias, y %.1f..%.1f" % (f[-60:], sum(L.values()), " ".join("%s %.1f" % kv for kv in sorted(L.items())), nv, min(ys or [0]), max(ys or [0])))
