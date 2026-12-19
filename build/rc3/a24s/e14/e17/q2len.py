"""q2len.py BOARD (agent 23f, reads only): Q2 lane 1's E11 In2/F/B lengths per leg, whole and inside the corridor's span
(both ends with 46.5 <= x <= 52.5 and y >= 74.45: the west column from (47.2, 74.7), the U-turn, the east column to (52.0,
79.2)), and its vias there."""
import sys, math, collections, pcbnew
mm = lambda p: (pcbnew.ToMM(p.x) - 30, pcbnew.ToMM(p.y) - 97)
b = pcbnew.LoadBoard(sys.argv[1]); tot = collections.Counter(); ins = collections.Counter(); nv = collections.Counter()
inside = lambda p: 46.5 <= p[0] <= 52.5 and p[1] >= 74.45
for t in b.GetTracks():
    n = t.GetNetname().split("/")[-1]
    if n not in ("Net-(U103-Q2)", "Net-(U103-Q2_N)"): continue
    if t.GetClass() == "PCB_VIA":
        if inside(mm(t.GetPosition())): nv[n] += 1
        continue
    a, c = mm(t.GetStart()), mm(t.GetEnd()); L = b.GetLayerName(t.GetLayer()); l = math.hypot(c[0] - a[0], c[1] - a[1])
    tot[(n, L)] += l
    if inside(a) and inside(c): ins[(n, L)] += l
for k in sorted(tot): print("%-18s %-6s whole %6.2f  in span %6.2f" % (k[0], k[1], tot[k], ins[k]))
print("vias in span:", dict(nv))
