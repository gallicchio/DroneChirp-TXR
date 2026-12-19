"""ripple_box.py A.kicad_pcb B.kicad_pcb X0,Y0,X1,Y1 [...] (E12, agent 23f; KiCad Python, reads only; page mm): the
tracks and vias only one board has (net, layer, ends to 1 um, width), split inside / outside the boxes (an item is
inside when its extent meets a box), each side by net."""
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
boxes = [tuple(map(float, s.split(","))) for s in sys.argv[3:]]
def inside(i):
    x0, x1 = min(i[3][0], i[4][0]), max(i[3][0], i[4][0]); y0, y1 = min(i[3][1], i[4][1]), max(i[3][1], i[4][1])
    return any(x1 >= b[0] and x0 <= b[2] and y1 >= b[1] and y0 <= b[3] for b in boxes)
A, B = items(sys.argv[1]), items(sys.argv[2])
oa, ob = A - B, B - A
for lab, S in (("only A", oa), ("only B", ob)):
    ins = [i for i in S if inside(i)]; out = [i for i in S if not inside(i)]
    for where, L in (("inside", ins), ("outside", out)):
        k = collections.Counter(i[0] for i in L); n = collections.Counter(i[1] for i in L)
        print("%s %s: %d (tracks %d, vias %d); by net: %s" % (lab, where, len(L), k["trk"], k["via"],
              ", ".join("%s %d" % kv for kv in n.most_common(12))))
