"""corr.py ROUTED OUT.json (E17 design, agent 23f; KiCad Python, reads only): each timing group's routed track segments
(and vias) inside its blocker box grown by GROW mm, from E11 s4 (the E11-style paths): the corridors' geometry.  Board frame."""
import sys, json, pcbnew
mm = lambda p: (round(pcbnew.ToMM(p.x) - 30, 3), round(pcbnew.ToMM(p.y) - 97, 3))
b = pcbnew.LoadBoard(sys.argv[1]); GROW = 1.0
G = {"Q2": (["Net-(U103-Q2)", "Net-(U301-CLK)", "Net-(U103-Q2_N)", "Net-(U301-CLK_N)"], (46.70, 93.50, 48.70, 95.30)),
     "LOOP1": (["LOOP1_P", "LOOP1_N"], (56.26, 58.96, 61.40, 66.40)),
     "SQ": (["SQ_P", "SQ_N", "Net-(U102-OSCinP)", "Net-(U102-OSCinM)"], (41.10, 82.50, 46.20, 89.00)),
     "CLK_SM": (["CLK_SM_P", "SM_CKB", "CLK_SM_N", "SM_CK"], (43.70, 98.70, 45.40, 101.60))}
out = {}
for g, (nets, (x0, y0, x1, y1)) in G.items():
    X0, Y0, X1, Y1 = x0 - GROW, y0 - GROW, x1 + GROW, y1 + GROW
    inb = lambda p: X0 <= p[0] <= X1 and Y0 <= p[1] <= Y1
    segs, vias = [], []
    for t in b.GetTracks():
        n = t.GetNetname().split("/")[-1]
        if n not in nets: continue
        if t.GetClass() == "PCB_VIA":
            p = mm(t.GetPosition())
            if inb(p): vias.append([n, p[0], p[1], round(pcbnew.ToMM(t.GetWidth(t.TopLayer())), 2)])
        else:
            a, c = mm(t.GetStart()), mm(t.GetEnd())
            if inb(a) or inb(c):
                segs.append([n, b.GetLayerName(t.GetLayer()), a[0], a[1], c[0], c[1], round(pcbnew.ToMM(t.GetWidth()), 3)])
    allx = [s[2] for s in segs] + [s[4] for s in segs] + [v[1] for v in vias]
    ally = [s[3] for s in segs] + [s[5] for s in segs] + [v[2] for v in vias]
    out[g] = {"nets": nets, "blocker_box": [x0, y0, x1, y1], "segs": segs, "vias": vias,
              "corridor_bbox": [min(allx), min(ally), max(allx), max(ally)] if allx else None}
    print("%-7s %2d segs (%s), %d vias; corridor bbox %s" % (g, len(segs), ",".join(sorted({s[1] for s in segs})), len(vias), out[g]["corridor_bbox"]))
json.dump(out, open(sys.argv[2], "w"), indent=1)
