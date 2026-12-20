#!/usr/bin/env python3
"""lanetest.py BOARD LANE.json OUT.kicad_pcb (E16, pod agent 24, 2026-12-19; KiCad python): BOARD with the lane's nets'
tracks and vias replaced by LANE.json's "path" (lanegeom.py), saved as OUT (for sim/pair_skew.py and pairgap offline:
the lane's delays and lane match on a routed seed's board, before any build).  Board frame = KiCad - (30, 97)."""
import sys, json
import pcbnew
src, lane_p, out = sys.argv[1:4]
b = pcbnew.LoadBoard(src)
lane = json.load(open(lane_p))
nets = set(lane["pair"] if "pair" in lane else [lane["net"]])
P = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(x + 30), pcbnew.FromMM(y + 97))
gone = [t for t in b.GetTracks() if t.GetNetname() in nets]
for t in gone:
    b.Remove(t)
ni = {n: b.FindNet(n) for n in nets}
nt = nv = 0
for n, L, pts, w in lane["path"]["tracks"]:
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(pcbnew.FromMM(w)); t.SetLayer(b.GetLayerID(L)); t.SetNet(ni[n])
        b.Add(t); nt += 1
for n, x, y, d, dr in lane["path"]["vias"]:
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(P(x, y)); v.SetWidth(pcbnew.FromMM(d)); v.SetDrill(pcbnew.FromMM(dr)); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetNet(ni[n]); b.Add(v); nv += 1
b.Save(out)
print("%s: %d items of %s removed, %d tracks and %d vias of the lane added -> %s" % (src, len(gone), " ".join(sorted(nets)), nt, nv, out))
