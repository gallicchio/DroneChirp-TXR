#!/usr/bin/env python3
"""vip.py BOARD APPLY_LOG (E20b; KiCad python): the top-up's vias (the apply log's EP TOPUP lines) whose hole enters a pad
other than its exposed pad (any part of the 0.25 mm drill on the pad's copper): the order's via-in-pad notes; any such
pad not of GND would be an error"""
import re, sys, math
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
pads = [(fp, p) for fp in b.GetFootprints() for p in fp.Pads()]
n = bad = 0
for line in open(sys.argv[2]):
    m = re.match(r"\s+EP TOPUP (\S+)\.(\S+) \(([\d.]+), ([\d.]+)\): had \d+ of \d+, added \d+ at (.*)", line)
    if not m:
        continue
    ref = m.group(1)
    for x, y in re.findall(r"\(([\d.]+), ([\d.]+)\)", m.group(5)):
        X, Y = float(x), float(y); V = pcbnew.VECTOR2I(pcbnew.FromMM(X), pcbnew.FromMM(Y))
        hits = []
        for fp, p in pads:
            q = p.GetPosition()
            if math.hypot(pcbnew.ToMM(q.x) - X, pcbnew.ToMM(q.y) - Y) > 4 or (fp.GetReference() == ref and p.GetNetname() == "GND"
                                                                              and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD
                                                                              and min(pcbnew.ToMM(p.GetSize(pcbnew.F_Cu).x), pcbnew.ToMM(p.GetSize(pcbnew.F_Cu).y)) >= 0.0
                                                                              and p.HitTest(V, 0)):
                continue
            if not p.GetLayerSet().CuStack():
                continue
            for L in p.GetLayerSet().CuStack():
                if p.GetEffectiveShape(L).Collide(pcbnew.SHAPE_CIRCLE(V, pcbnew.FromMM(0.125)), 0):
                    hits.append("%s.%s %s" % (fp.GetReference(), p.GetNumber(), p.GetNetname().split("/")[-1] or "(no net)"))
                    bad += p.GetNetname() != "GND"
                    break
        if hits:
            n += 1
            print("   %s (%.2f, %.2f): hole in %s" % (ref, X, Y, ", ".join(hits)))
print("vias whose hole enters another pad: %d; of a net not GND: %d" % (n, bad))
