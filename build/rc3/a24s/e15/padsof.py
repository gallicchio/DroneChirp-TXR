"""padsof.py BOARD NET... (E13, pod agent 24; KiCad Python, reads only): every pad of each net (short names match), and the footprint it is on."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
want = set(sys.argv[2:])
for f in b.GetFootprints():
    for q in f.Pads():
        n = q.GetNetname().split("/")[-1]
        if n in want or f.GetReference() in want:
            c = q.GetPosition(); p = f.GetPosition()
            print("%-18s %s.%s (%.3f, %.3f) %s | %s at (%.3f, %.3f) rot %.0f %s" % (n[:18], f.GetReference(), q.GetNumber(), mm(c.x), mm(c.y),
                  "B" if f.IsFlipped() else "F", f.GetReference(), mm(p.x), mm(p.y), f.GetOrientationDegrees(), f.GetFPIDAsString().split(":")[-1]))
