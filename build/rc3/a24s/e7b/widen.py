"""widen.py BOARD OUT  (E7b; KiCad Python): la12q_v6h with the GND B.Cu track (79.0, 90.7)-(79.5, 90.2) at 0.4 mm in
place of 0.25 mm, so the pour's edge 0.186 mm from its centreline falls inside it (the notch KiCad's connection_width
reads as a 0.079 mm neck closes).  Nothing else changes."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; n = 0
for t in b.GetTracks():
    if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "GND" and t.GetLayerName() == "B.Cu":
        e = {(round(mm(t.GetStart().x), 3), round(mm(t.GetStart().y), 3)), (round(mm(t.GetEnd().x), 3), round(mm(t.GetEnd().y), 3))}
        if e == {(79.0, 90.7), (79.5, 90.2)}:
            t.SetWidth(pcbnew.FromMM(0.4)); n += 1
assert n == 1, n
pcbnew.SaveBoard(sys.argv[2], b); print("widened", n)
