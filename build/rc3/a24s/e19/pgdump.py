"""pgdump.py PCB OUT.json (E19 copy, ECP5 layout agent 25, 2026-12-19, of E17's e14/e17/pgdump.py 4cd3603f; KiCad Python,
reads only): every track/arc and pad of the board with its net, layer(s), ends / centre, width / size, in the board frame
(KiCad - (30, 97)); plus the board's net names.  E19 adds "courtyards": {ref: [x0, y0, x1, y1]}, each footprint's
courtyard as drawn (F.CrtYd / B.CrtYd shapes less half their stroke; the box), as gen/routing.Router._fg_courtyard reads
it, for pairgap.py's exempt fields (gen/fastgap_exempt.json)."""
import sys, json, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = lambda p: (round(pcbnew.ToMM(p.x) - 30, 4), round(pcbnew.ToMM(p.y) - 97, 4))
nn = lambda o: o.GetNetname().split("/")[-1]
T, V, P, C = [], [], [], {}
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
    xs, ys = [], []
    for it in f.GraphicalItems():
        if it.GetClass() != "PCB_SHAPE" or it.GetLayer() not in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            continue
        bb, w = it.GetBoundingBox(), it.GetWidth() // 2
        for v in (pcbnew.VECTOR2I(bb.GetX() + w, bb.GetY() + w), pcbnew.VECTOR2I(bb.GetRight() - w, bb.GetBottom() - w)):
            x, y = mm(v); xs.append(x); ys.append(y)
    if xs:
        C[f.GetReference()] = [min(xs), min(ys), max(xs), max(ys)]
json.dump(dict(tracks=T, vias=V, pads=P, courtyards=C, nets=sorted(set(str(n).split("/")[-1] for n in b.GetNetsByName().keys()))),
          open(sys.argv[2], "w"))
print("%s: %d track pieces, %d vias, %d pads, %d courtyards" % (sys.argv[1], len(T), len(V), len(P), len(C)))
