"""relay.py BASE RUN CORRBOX_TXT [R] (E21 pre-check, pod agent 24, 2026-12-19; DECISIONS ~23:xx): what the held corridors
made re-lay.  Every item corrbox found a corridor refusing on BASE (the base plan ff206d00) is looked up in RUN (a plan
built with the corridors held): "kept" (the same net, kind, layer and ends within 0.02 mm: the hold did not move it),
or "gone".  For each net with gone items, the copper RUN has and BASE has not within R mm (default 3.0) of the gone items
(tracks by layer and length, vias), and the copper BASE has and RUN has not there: where the net was laid instead.
Whether the net is whole is not judged here (measure.sh / netcmp: route_kicad_pieces).  KiCad python, reads only.
Board frame (page - (30, 97))."""
import math, re, sys, collections
import pcbnew
base_p, run_p, cb_p = sys.argv[1:4]
R = float(sys.argv[4]) if len(sys.argv) > 4 else 3.0
LAY = {"F.C": "F.Cu", "B.C": "B.Cu", "In1": "In1.Cu", "In2": "In2.Cu", "In3": "In3.Cu", "In4": "In4.Cu", "In5": "In5.Cu",
       "In6": "In6.Cu"}   # corrbox prints a layer's first 3 characters
bm = lambda p: (round(pcbnew.ToMM(p.x) - 30, 3), round(pcbnew.ToMM(p.y) - 97, 3))


def segd(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def items(path):
    b = pcbnew.LoadBoard(path)
    out = []
    for t in b.GetTracks():
        n = t.GetNetname().split("/")[-1]
        if t.GetClass() == "PCB_VIA":
            p = bm(t.GetPosition())
            out.append((n, "via", None, p, p, round(pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)), 3)))
        else:
            out.append((n, "track", b.GetLayerName(t.GetLayer()), bm(t.GetStart()), bm(t.GetEnd()), round(pcbnew.ToMM(t.GetWidth()), 3)))
    return out


def same(i, j, tol=0.02):
    if i[0] != j[0] or i[1] != j[1] or (i[2] and j[2] and i[2] != j[2]):
        return False
    d = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1])
    return (d(i[3], j[3]) <= tol and d(i[4], j[4]) <= tol) or (d(i[3], j[4]) <= tol and d(i[4], j[3]) <= tol)


IT = re.compile(r"\(([-\d.]+),([-\d.]+)\)-\(([-\d.]+),([-\d.]+)\)(?: ([A-Za-z][\w.]*))? (-?[\d.]+)")
refused = collections.OrderedDict()
for line in open(cb_p):
    m = re.match(r"== (.+?) \(held for [^)]*\): refuses (.*)$", line.rstrip("\n"))
    if not m or m.group(2).startswith("nothing"):
        continue
    corr = m.group(1)
    for grp in m.group(2).split("; "):
        g = re.match(r"(\S+) (track|via) x\d+: (.*)$", grp)
        if not g:
            print("UNPARSED in %s: %s" % (corr, grp[:120]))
            continue
        net, kind = g.group(1), g.group(2)
        for x0, y0, x1, y1, lay, _ in IT.findall(g.group(3)):
            k = (net, kind, LAY.get(lay, lay) if lay else None, (float(x0), float(y0)), (float(x1), float(y1)))
            refused.setdefault(k, set()).add(corr)
B, N = items(base_p), items(run_p)
print("relay: %d refused items on the base (%s), looked up in %s" % (len(refused), cb_p.split("/")[-1], run_p))
gone = collections.defaultdict(list)
for k, corrs in refused.items():
    kept = [j for j in N if same(k, j)]
    inb = [j for j in B if same(k, j)]
    st = "kept (the hold did not move it)" if kept else "gone"
    print("   %-10s %-5s %-7s (%.2f,%.2f)-(%.2f,%.2f) [%s]: %s%s" % (k[0], k[1], k[2] or "", k[3][0], k[3][1], k[4][0], k[4][1],
                                                              ", ".join(sorted(corrs)), st, "" if inb else " (NOT FOUND on the base)"))
    if not kept:
        gone[k[0]].append(k)
for net, ks in gone.items():
    pts = [p for k in ks for p in (k[3], k[4])]
    near = lambda i: min(min(segd(p, i[3], i[4]) for p in pts), min(math.hypot(q[0] - p[0], q[1] - p[1]) for p in pts for q in (i[3], i[4]))) <= R
    new = [i for i in N if i[0] == net and near(i) and not any(same(i, j) for j in B)]
    old = [i for i in B if i[0] == net and near(i) and not any(same(i, j) for j in N)]

    def summ(L):
        by = collections.Counter()
        for i in L:
            if i[1] == "track":
                by[i[2]] += math.hypot(i[4][0] - i[3][0], i[4][1] - i[3][1])
        nv = sum(1 for i in L if i[1] == "via")
        return ", ".join("%s %.2f mm" % kv for kv in sorted(by.items())) + ("; " if by else "") + "%d vias" % nv

    print("== %s: %d refused items gone; within %.1f mm of them the run has %d new items (%s), the base %d the run lacks (%s)"
          % (net, len(ks), R, len(new), summ(new), len(old), summ(old)))
    for i in new[:30]:
        print("     new  %s %s (%.2f,%.2f)-(%.2f,%.2f) w%.2f" % (i[1], i[2] or "", i[3][0], i[3][1], i[4][0], i[4][1], i[5]))
