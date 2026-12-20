# (E19, agent 25) the final plan boards less tidy's three P2C_CLK_P joiners (as the as-routed table saw them)
import sys, pcbnew
J = {("B.Cu", (60.1, 80.0), (60.0, 80.1)), ("F.Cu", (59.8, 92.2), (59.9, 92.4)), ("F.Cu", (60.0, 92.6), (59.9, 92.4))}
b = pcbnew.LoadBoard(sys.argv[1]); keep = []; n = 0
r = lambda p: (round(pcbnew.ToMM(p.x), 3), round(pcbnew.ToMM(p.y), 3))
for t in list(b.GetTracks()):
    if t.GetClass() == "PCB_TRACK" and t.GetNetname().endswith("P2C_CLK_P"):
        k = (b.GetLayerName(t.GetLayer()), r(t.GetStart()), r(t.GetEnd())); k2 = (k[0], k[2], k[1])
        if k in J or k2 in J:
            keep.append(t); b.Remove(t); n += 1
b.Save(sys.argv[2]); print("removed", n, "->", sys.argv[2])
