#!/usr/bin/env python3
"""rows_meet.py BOARD ROWS.json -- (agent 23, 2026-12-12) which of BOARD's tracks and vias (other nets, not GND) come
within the 0.15 mm rule of a set of planned rows (a list of rc3_slow rows): an estimate of what a rework leaves out
for them (gen/rework's "meets"), by net, with the first spot.  Board mm = KiCad - (30, 15).  KiCad's Python."""
import json, math, sys
import pcbnew
mm = pcbnew.ToMM
LN = {0: "F.Cu", 1: "In2.Cu", 2: "B.Cu", 3: "In3.Cu"}
CL = 0.15


def sd(p, a, b):
    ax, ay = a; bx, by = b; px, py = p; dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def ss(a, b, c, d):    # segment-segment distance (no crossing test needed beyond endpoints for near-parallel; add one)
    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    if cross(a, b, c) * cross(a, b, d) < 0 and cross(c, d, a) * cross(c, d, b) < 0:
        return 0.0
    return min(sd(a, c, d), sd(b, c, d), sd(c, a, b), sd(d, a, b))


rows = json.load(open(sys.argv[2]))
b = pcbnew.LoadBoard(sys.argv[1])
items = []
for t in b.GetTracks():
    n = t.GetNetname().split("/")[-1]
    if n == "GND":
        continue
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition(); items.append((n, "via", (mm(p.x) - 30, mm(p.y) - 15), None, mm(t.GetWidth(pcbnew.F_Cu)) / 2))
    else:
        a, e = t.GetStart(), t.GetEnd()
        items.append((n, b.GetLayerName(t.GetLayer()), (mm(a.x) - 30, mm(a.y) - 15), (mm(e.x) - 30, mm(e.y) - 15), mm(t.GetWidth()) / 2))
hit = {}
for r in rows:
    rn = r[1]
    if r[0] == "via":
        ra = rb = tuple(r[2]); rw = r[3][0] / 2; rl = None
    else:
        ra, rb = tuple(r[3][0]), tuple(r[3][1]); rw = r[4] / 2; rl = LN[r[2]]
    for n, L, a, e, w in items:
        if n == rn:
            continue
        if rl is not None and L != "via" and L != rl:
            continue
        d = ss(ra, rb, a, e if e else a)
        if d < rw + w + CL - 1e-6:
            hit.setdefault(n, []).append((round(d, 3), L, a))
for n in sorted(hit, key=lambda k: -len(hit[k])):
    print("%-26s %3d items  first %s at (%.1f, %.1f)" % (n, len(hit[n]), hit[n][0][1], hit[n][0][2][0], hit[n][0][2][1]))
print("rows_meet: %d nets, %d items" % (len(hit), sum(len(v) for v in hit.values())))
