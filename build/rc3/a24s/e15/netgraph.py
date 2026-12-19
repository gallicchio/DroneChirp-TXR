"""netgraph.py BOARD NET FROM_PAD TO_PAD [MINW] [--pads] (E15, pod agent 24; KiCad Python, reads only; KiCad mm).

NET's planned copper on BOARD as a graph (tracks, vias and pads; zones left out): track ends join where they meet another
track's copper, a via's land or a pad on that layer; a via joins every layer; a pad joins the layers it is on.
 - the shortest path by length from pad FROM_PAD (REF.NUM) to any pad of TO_PAD's part on NET (REF, or REF.NUM), over
   tracks MINW mm wide or wider (default 0): its segments, layers, widths, vias and length;
 - --pads: every pad of NET and whether the tracks/vias alone join it to FROM_PAD (the component of FROM_PAD), with the
   component count; --zones: the net's filled zones join too (each filled island a node)."""
import heapq, math, sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
net = sys.argv[2]; frm = sys.argv[3]; to = sys.argv[4]
args = [a for a in sys.argv[5:] if not a.startswith("--")]
minw = float(args[0]) if args else 0.0
short = lambda n: n.split("/")[-1]
CU = {b.GetLayerID(n): n for n in ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu", "In6.Cu", "B.Cu")}
tracks, vias, pads = [], [], []
for t in b.GetTracks():
    if short(t.GetNetname()) != net:
        continue
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition()
        vias.append((mm(p.x), mm(p.y), mm(t.GetWidth(pcbnew.F_Cu)) / 2))
    else:
        a, e = t.GetStart(), t.GetEnd()
        tracks.append((t.GetLayer(), (mm(a.x), mm(a.y)), (mm(e.x), mm(e.y)), mm(t.GetWidth())))
        tobj = tracks_obj = globals().setdefault("TOBJ", [])
        tobj.append(t)
for f in b.GetFootprints():
    for q in f.Pads():
        if short(q.GetNetname()) != net:
            continue
        lays = [L for L in CU if q.IsOnLayer(L)]
        pads.append(("%s.%s" % (f.GetReference(), q.GetNumber()), q, lays))


def pseg(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.hypot(p[0] + 0 - (a[0] + t * dx), p[1] - (a[1] + t * dy)), t


# nodes: ("t", i, 0|1) track ends, ("v", j) vias, ("p", k) pads
adj = {}


carrier = {}


def edge(u, v, w, c=None):
    adj.setdefault(u, []).append((v, w)); adj.setdefault(v, []).append((u, w))
    if c is not None:
        carrier[(u, v)] = carrier[(v, u)] = c


use = [i for i, t in enumerate(tracks) if t[3] >= minw - 1e-9]
for i in use:
    L, a, c, w = tracks[i]
    edge(("t", i, 0), ("t", i, 1), math.hypot(c[0] - a[0], c[1] - a[1]), i)
for i in use:
    L, a, c, w = tracks[i]
    for end, p in ((0, a), (1, c)):
        for j in use:
            if j == i or tracks[j][0] != L:
                continue
            L2, a2, c2, w2 = tracks[j]
            d, t = pseg(p, a2, c2)
            if d <= max(w, w2) / 2 + 1e-6:
                ln = math.hypot(c2[0] - a2[0], c2[1] - a2[1])
                edge(("t", i, end), ("t", j, 0), t * ln, j)
                edge(("t", i, end), ("t", j, 1), (1 - t) * ln, j)
        for k, (x, y, r) in enumerate(vias):
            if math.hypot(p[0] - x, p[1] - y) <= r + 1e-6:
                edge(("t", i, end), ("v", k), 0.0)
        for k, (name, q, lays) in enumerate(pads):
            if L in lays and q.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(p[0]), pcbnew.FromMM(p[1]))):
                edge(("t", i, end), ("p", k), 0.0)
# a track whose copper meets a pad anywhere along it (KiCad's own shapes: a 1.0 mm hop over three 0.5 mm pins)
for i in use:
    L, a, c, w = tracks[i]
    ln = math.hypot(c[0] - a[0], c[1] - a[1])
    tb = TOBJ[i].GetBoundingBox()
    ts = None
    for k, (name, q, lays) in enumerate(pads):
        if L not in lays or not tb.Intersects(q.GetBoundingBox()):
            continue
        ts = ts or TOBJ[i].GetEffectiveShape(L)
        if q.GetEffectiveShape(L).Collide(ts, 0):
            p = q.GetPosition()
            d, tt = pseg((mm(p.x), mm(p.y)), a, c)
            edge(("t", i, 0), ("p", k), tt * ln, i)
            edge(("t", i, 1), ("p", k), (1 - tt) * ln, i)
for k, (x, y, r) in enumerate(vias):
    for m, (name, q, lays) in enumerate(pads):
        if q.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))):
            edge(("v", k), ("p", m), 0.0)
# a pin drawn as two pads (one number, overlapping: the DSC0010J's) is one pad here
for k, (name, q, lays) in enumerate(pads):
    for m in range(k):
        if pads[m][0] == name and set(pads[m][2]) & set(lays):
            edge(("p", k), ("p", m), 0.0)
# --zones: the net's filled zones too, each filled island a node, joined to a via, a pad or a track end inside it on its layer
if "--zones" in sys.argv:
    isl = []
    for z in b.Zones():
        if short(z.GetNetname()) != net or z.GetIsRuleArea():
            continue
        for L in z.GetLayerSet().Seq():
            fp = z.GetFilledPolysList(L)
            for oi in range(fp.OutlineCount()):
                isl.append((("z", len(isl)), L, fp, oi, "%s %s" % (z.GetZoneName(), CU.get(L, L))))
    inside = lambda fp, oi, x, y: fp.Contains(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)), oi)
    for node, L, fp, oi, nm in isl:
        for k, (x, y, r) in enumerate(vias):
            if inside(fp, oi, x, y):
                edge(node, ("v", k), 0.0)
        for k, (name, q, lays) in enumerate(pads):
            if L in lays:
                p = q.GetPosition()
                if inside(fp, oi, mm(p.x), mm(p.y)):
                    edge(node, ("p", k), 0.0)
        for i in use:
            if tracks[i][0] == L:
                for end in (0, 1):
                    if inside(fp, oi, *tracks[i][1 + end]):
                        edge(node, ("t", i, end), 0.0)
    print("zones: %d filled islands of %s (%s)" % (len(isl), net, ", ".join(x[4] for x in isl)))
src = [("p", k) for k, (n_, q, l) in enumerate(pads) if n_ == frm]
dst = {("p", k) for k, (n_, q, l) in enumerate(pads) if n_ == to or n_.split(".")[0] == to}
if not src:
    sys.exit("netgraph: no pad %s on %s" % (frm, net))
dist, par = {s: 0.0 for s in src}, {}
pq = [(0.0, s) for s in src]
end = None
while pq:
    d, u = heapq.heappop(pq)
    if d > dist.get(u, 1e18) + 1e-12:
        continue
    if u in dst:
        end = u
        break
    for v, w in adj.get(u, []):
        if d + w < dist.get(v, 1e18) - 1e-12:
            dist[v] = d + w; par[v] = u; heapq.heappush(pq, (d + w, v))
print("%s on %s: %d tracks (%d at %.2f mm or wider), %d vias, %d pads" % (net, sys.argv[1].split("/")[-2], len(tracks),
                                                                          len(use), minw, len(vias), len(pads)))
if end is None:
    print("PATH %s -> %s over tracks >= %.2f mm: NONE" % (frm, to, minw))
else:
    path = [end]
    while path[-1] in par:
        path.append(par[path[-1]])
    path.reverse()
    segs, nv, byw = [], 0, {}
    pos = lambda u: (tracks[u[1]][1 + u[2]] if u[0] == "t" else (vias[u[1]][:2] if u[0] == "v" else (
        (mm(pads[u[1]][1].GetPosition().x), mm(pads[u[1]][1].GetPosition().y)) if u[0] == "p" else (0.0, 0.0))))
    for u, v in zip(path, path[1:]):
        c_ = carrier.get((u, v))
        if c_ is not None:
            L, a, c, w = tracks[c_]
            ln = abs(dist[v] - dist[u])
            if ln > 1e-9:
                segs.append((CU.get(L, L), pos(u), pos(v), w, ln))
                byw[(CU.get(L, L), w)] = byw.get((CU.get(L, L), w), 0.0) + ln
        elif "v" in (u[0], v[0]):
            nv += 1
    tot = sum(s[4] for s in segs)
    print("PATH %s -> %s (%s) over tracks >= %.2f mm: %.2f mm of track, %d via visits; by layer/width: %s" % (
        frm, pads[end[1]][0], to, minw, tot, nv, ", ".join("%s %.2f mm %.1f" % (k[0], k[1], v) for k, v in sorted(byw.items()))))
    for L, a, c, w, ln in segs:
        print("   %-6s (%.3f, %.3f)-(%.3f, %.3f) w%.3f L%.3f" % (L, a[0], a[1], c[0], c[1], w, ln))
if "--pads" in sys.argv:
    comp, seen = {}, set()
    nodes = set(adj) | {("p", k) for k in range(len(pads))}
    c = 0
    for s in nodes:
        if s in seen:
            continue
        c += 1
        st = [s]; seen.add(s)
        while st:
            u = st.pop(); comp[u] = c
            for v, w in adj.get(u, []):
                if v not in seen:
                    seen.add(v); st.append(v)
    home = comp[src[0]]
    pc = {}
    for k, (name, q, lays) in enumerate(pads):
        pc.setdefault(comp[("p", k)], []).append(name)
    print("PADS of %s: %d; %d in %s's component (%s); %d pad components" % (
        net, len(pads), len(pc[home]), frm, "tracks, vias and filled zones" if "--zones" in sys.argv else "tracks and vias only", len(pc)))
    print("HOME " + " ".join(sorted(pc[home])))
    for cc, names in sorted(pc.items(), key=lambda kv: -len(kv[1])):
        if cc != home:
            print("OTHER %d: %s" % (len(names), " ".join(sorted(names))[:300]))
