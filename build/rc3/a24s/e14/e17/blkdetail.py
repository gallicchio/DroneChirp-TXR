"""blkdetail.py OLD_ROUTED PLAN NET... (E17 design, agent 23f; KiCad Python, reads only): blockers_all.py's match (plan copper
of other nets within 0.16 mm edge to edge of NET's old routed path: vias on any path layer, tracks on the same layer), every
hit listed with its layer, ends, width / size, the old path segment it hits (layer, ends), and per blocking net the
bounding box of its hits and of the path segments they hit.  Board frame (KiCad - (30, 97))."""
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
LN = lambda b, l: b.GetLayerName(l)
path = [(LN(old, t.GetLayer()), mm(t.GetStart()), mm(t.GetEnd()), pcbnew.ToMM(t.GetWidth()) / 2, t.GetNetname().split("/")[-1])
        for t in old.GetTracks() if t.GetClass() != "PCB_VIA" and t.GetNetname().split("/")[-1] in nets]
ovias = [(mm(t.GetPosition()), t.GetNetname().split("/")[-1]) for t in old.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname().split("/")[-1] in nets]
print("old path: %d segments (%s), %d vias" % (len(path), " ".join("%s:%d" % kv for kv in sorted(collections.Counter(p[0] for p in path).items())), len(ovias)))
byn = collections.defaultdict(list)
for t in new.GetTracks():
    n = t.GetNetname().split("/")[-1]
    if n in nets: continue
    if t.GetClass() == "PCB_VIA":
        c = mm(t.GetPosition()); r = pcbnew.ToMM(t.GetWidth(t.TopLayer())) / 2
        best = min(((segd(c, a, b) - w - r), (l, a, b, pn)) for l, a, b, w, pn in path)
        desc = "via   (%.2f,%.2f) %.2f/%.2f" % (c[0], c[1], 2 * r, pcbnew.ToMM(t.GetDrillValue()))
        pts = [c]
    else:
        l2 = LN(new, t.GetLayer()); a2, b2 = mm(t.GetStart()), mm(t.GetEnd()); r = pcbnew.ToMM(t.GetWidth()) / 2
        cand = [((ss(a, b, a2, b2) - w - r), (l, a, b, pn)) for l, a, b, w, pn in path if l == l2]
        if not cand: continue
        best = min(cand)
        desc = "track %-6s (%.2f,%.2f)-(%.2f,%.2f) w %.2f" % (l2, a2[0], a2[1], b2[0], b2[1], 2 * r)
        pts = [a2, b2]
    if best[0] < CL:
        byn[n].append((desc, best, pts))
for n, hits in sorted(byn.items(), key=lambda kv: -len(kv[1])):
    xs = [p[0] for h in hits for p in h[2]] + [q[0] for h in hits for q in (h[1][1][1], h[1][1][2])]
    ys = [p[1] for h in hits for p in h[2]] + [q[1] for h in hits for q in (h[1][1][1], h[1][1][2])]
    print("== %s: %d hits; box of hits + hit path segments: (%.2f, %.2f)-(%.2f, %.2f)" % (n, len(hits), min(xs), min(ys), max(xs), max(ys)))
    for desc, (d, (l, a, b, pn)), _ in hits:
        print("   %-52s %.3f mm from %s %s (%.2f,%.2f)-(%.2f,%.2f)" % (desc, d, pn[:14], l, a[0], a[1], b[0], b[1]))
