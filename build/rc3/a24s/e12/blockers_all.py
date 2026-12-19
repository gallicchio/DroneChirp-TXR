"""blockers.py ROUTED_OLD PLAN_NEW NET... : the plan-new copper on In2 (tracks, vias, In2 zones' outlines skipped) that comes
within the clearance of the old routed path of NET on In2 (edge to edge < 0.16 mm), by net."""
import sys, pcbnew, math, collections
CL = 0.16
def segd(p, a, b):
    ax, ay = a; bx, by = b; px, py = p; dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))
def ss(a, b, c, d):
    return min(segd(a, c, d), segd(b, c, d), segd(c, a, b), segd(d, a, b))
mm = lambda p: (pcbnew.ToMM(p.x) - 30, pcbnew.ToMM(p.y) - 97)
old = pcbnew.LoadBoard(sys.argv[1]); new = pcbnew.LoadBoard(sys.argv[2]); nets = sys.argv[3:]
L2o = old.GetLayerID("In2.Cu"); L2n = new.GetLayerID("In2.Cu")
path = [(t.GetLayer(), mm(t.GetStart()), mm(t.GetEnd()), pcbnew.ToMM(t.GetWidth()) / 2) for t in old.GetTracks()
        if t.GetClass() != "PCB_VIA" and t.GetNetname().split("/")[-1] in nets]
print("old path segments on In2:", len(path))
hit = collections.Counter(); ex = {}
for t in new.GetTracks():
    n = t.GetNetname().split("/")[-1]
    if n in nets: continue
    if t.GetClass() == "PCB_VIA":
        pass
        c = mm(t.GetPosition()); r = pcbnew.ToMM(t.GetWidth(L2n)) / 2
        r = pcbnew.ToMM(t.GetWidth(t.TopLayer())) / 2; d = min(segd(c, a, b) - w for _, a, b, w in path) - r
    elif any(l == t.GetLayer() for l, _, _, _ in path):
        a2, b2 = mm(t.GetStart()), mm(t.GetEnd()); r = pcbnew.ToMM(t.GetWidth()) / 2
        d = min(ss(a, b, a2, b2) - w for l, a, b, w in path if l == t.GetLayer()) - r
    else:
        continue
    if d < CL:
        k = (n, "via" if t.GetClass() == "PCB_VIA" else "track"); hit[k] += 1
        ex.setdefault(k, []).append("(%.2f,%.2f)" % (mm(t.GetPosition()) if t.GetClass() == "PCB_VIA" else mm(t.GetStart())))
for k, v in hit.most_common():
    print("  %-22s %-5s %3d  e.g. %s" % (k[0][:22], k[1], v, " ".join(ex[k][:4])))
