"""pgdump.py PCB OUT.json (E17 pairgap, agent 23f; KiCad Python, reads only): every track/arc and pad of the board with its
net, layer(s), ends / centre, width / size, in the board frame (KiCad - (30, 97)); plus the board's net names."""
import sys, json, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = lambda p: (round(pcbnew.ToMM(p.x) - 30, 4), round(pcbnew.ToMM(p.y) - 97, 4))
nn = lambda o: o.GetNetname().split("/")[-1]
T, V, P = [], [], []
for t in b.GetTracks():
    c = t.GetClass()
    if c == "PCB_VIA":
        V.append((nn(t), mm(t.GetPosition()), pcbnew.ToMM(t.GetWidth(t.TopLayer()))))
    elif c == "PCB_ARC":
        T.append((nn(t), b.GetLayerName(t.GetLayer()), mm(t.GetStart()), mm(t.GetMid()), pcbnew.ToMM(t.GetWidth()) / 2))
        T.append((nn(t), b.GetLayerName(t.GetLayer()), mm(t.GetMid()), mm(t.GetEnd()), pcbnew.ToMM(t.GetWidth()) / 2))
    else:
        T.append((nn(t), b.GetLayerName(t.GetLayer()), mm(t.GetStart()), mm(t.GetEnd()), pcbnew.ToMM(t.GetWidth()) / 2))
for f in b.GetFootprints():
    for p in f.Pads():
        P.append((nn(p), f.GetReference() + "." + p.GetNumber(), mm(p.GetPosition())))
json.dump(dict(tracks=T, vias=V, pads=P, nets=sorted(set(str(n).split("/")[-1] for n in b.GetNetsByName().keys()))), open(sys.argv[2], "w"))
print("%s: %d track pieces, %d vias, %d pads" % (sys.argv[1], len(T), len(V), len(P)))
