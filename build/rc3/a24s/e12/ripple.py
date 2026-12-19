"""ripple.py A.kicad_pcb B.kicad_pcb (E12, agent 23f; KiCad Python, reads only; page mm): tracks and vias only one board
has (net, layer, ends to 1 um, width), counted by net and by 10 mm cell, so a ripple's spread shows."""
import sys, collections, pcbnew
mm = pcbnew.ToMM
def items(path):
    b = pcbnew.LoadBoard(path); out = set()
    for t in b.GetTracks():
        s, e = t.GetStart(), t.GetEnd()
        a, c = (round(mm(s.x), 3), round(mm(s.y), 3)), (round(mm(e.x), 3), round(mm(e.y), 3))
        if t.Type() == pcbnew.PCB_VIA_T:
            out.add(("via", t.GetNetname().split("/")[-1], "", a, a, round(mm(t.GetWidth(pcbnew.F_Cu)), 3)))
        else:
            out.add(("trk", t.GetNetname().split("/")[-1], t.GetLayerName(), min(a, c), max(a, c), round(mm(t.GetWidth()), 3)))
    return out
A, B = items(sys.argv[1]), items(sys.argv[2])
oa, ob = A - B, B - A
print("only A %d, only B %d" % (len(oa), len(ob)))
for lab, S in (("A", oa), ("B", ob)):
    nets = collections.Counter(i[1] for i in S)
    cells = collections.Counter((int(i[3][0] // 10) * 10, int(i[3][1] // 10) * 10) for i in S)
    print(" only %s by net: %s" % (lab, ", ".join("%s %d" % kv for kv in nets.most_common(25))))
    print(" only %s by 10 mm cell (x, y page): %s" % (lab, ", ".join("(%d,%d) %d" % (k[0], k[1], v) for k, v in cells.most_common(20))))
