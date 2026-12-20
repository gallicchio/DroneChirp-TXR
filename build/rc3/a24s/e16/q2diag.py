#!/usr/bin/env python3
"""q2diag.py ROUTED PLAN TABLE [REF] (E16, pod agent 24, 2026-12-19; KiCad python, reads only): the coordinator's DECISIONS
~21:xx ruling 2, Q2 offline.  Q2 lane 1's routed legs on ROUTED (a routed seed) laid over the "Q2 lane 1" corridor's lines
(TABLE): per leg and layer, the length on the corridor (within ON mm of a line of the same leg and layer) and off it, the
off stretches inside the corridor's box listed with their ends; the vias with whether a corridor via is there; every
other net's copper on ROUTED within CLEAR of a corridor line of its layer (vias: any layer), each marked "plan" if PLAN
(the build's plan board) has the same item (laid in the plan stage, so after the corridor was lifted only if new) else
"routed" (laid by the autorouter); REF (E11 s4): the reference legs' lengths, for comparison.  Board frame."""
import sys, json, math, collections
import pcbnew
routed_p, plan_p, table_p = sys.argv[1:4]
ref_p = sys.argv[4] if len(sys.argv) > 4 else None
ON, CLEAR = 0.10, 0.16
LEGS = {"P": "Net-(U103-Q2)", "N": "Net-(U103-Q2_N)"}
mm = lambda p: (round(pcbnew.ToMM(p.x) - 30, 3), round(pcbnew.ToMM(p.y) - 97, 3))


def segd(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def ss(a, b, c, d):
    def ccw(p, q, r):
        return (r[1] - p[1]) * (q[0] - p[0]) - (q[1] - p[1]) * (r[0] - p[0])
    if ccw(a, b, c) * ccw(a, b, d) < 0 and ccw(c, d, a) * ccw(c, d, b) < 0:
        return 0.0
    return min(segd(a, c, d), segd(b, c, d), segd(c, a, b), segd(d, a, b))


def items(board):
    out = []
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            out.append((t.GetNetname(), "via", mm(t.GetPosition()), mm(t.GetPosition()), pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2))
        elif t.GetClass() == "PCB_TRACK":
            out.append((t.GetNetname(), board.GetLayerName(t.GetLayer()), mm(t.GetStart()), mm(t.GetEnd()), pcbnew.ToMM(t.GetWidth()) / 2))
    return out


R = items(pcbnew.LoadBoard(routed_p))
P = set((n, L, a, b) for n, L, a, b, r in items(pcbnew.LoadBoard(plan_p)))
tab = json.load(open(table_p))
corr = [c for c in tab["corridors"] if c["name"] == "Q2 lane 1"][0]
box = corr["box"]
inbox = lambda p: box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3]
print("corridor Q2 lane 1: %d lines, box %s" % (len(corr["lines"]), box))
for leg, net in LEGS.items():
    cl = [l for l in corr["lines"] if l["net"] == net]
    segs = [(L, a, b, r) for n, L, a, b, r in R if n == net and L != "via"]
    vias = [a for n, L, a, b, r in R if n == net and L == "via"]
    tot = collections.Counter()
    off = []
    for L, a, b, r in segs:
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        n_ = max(1, int(ln / 0.05))
        on_n = 0
        for k in range(n_ + 1):
            p = (a[0] + (b[0] - a[0]) * k / n_, a[1] + (b[1] - a[1]) * k / n_)
            if any(l["layer"] == L and not l.get("via") and segd(p, tuple(l["a"]), tuple(l["b"])) <= ON for l in cl):
                on_n += 1
        f = on_n / (n_ + 1.0)
        tot[(L, "on")] += ln * f
        tot[(L, "off")] += ln * (1 - f)
        if f < 0.95 and (inbox(a) or inbox(b)):
            off.append("%s (%.2f,%.2f)-(%.2f,%.2f) %.2f mm, %.0f %% on" % (L[:3], a[0], a[1], b[0], b[1], ln, 100 * f))
    print("leg %s %s: %s" % (leg, net, ", ".join("%s %s %.2f" % (k[0], k[1], v) for k, v in sorted(tot.items()))))
    cv = [tuple(l["a"]) for l in cl if l.get("via")]
    print("   vias %d: %s" % (len(vias), " ".join("(%.2f,%.2f)%s%s" % (v[0], v[1], " [corridor via]" if any(math.hypot(v[0] - c[0], v[1] - c[1]) < 0.15 for c in cv) else "",
                                                                     " [in box]" if inbox(v) else "") for v in vias)))
    print("   corridor vias of this leg: %s" % " ".join("(%.2f,%.2f)" % c for c in sorted(set(cv))))
    print("   off-corridor pieces touching the box: %d" % len(off))
    for o in off:
        print("      " + o)
own = set(LEGS.values()) | {"Net-(U301-CLK)", "Net-(U301-CLK_N)"}
hits = collections.defaultdict(list)
for l in corr["lines"]:
    a, b, hw, L = tuple(l["a"]), tuple(l["b"]), l["hw"], l["layer"]
    for n, IL, p, q, r in R:
        if n in own or (IL != "via" and IL != L):
            continue
        d = ss(a, b, p, q) - hw - r
        if d < CLEAR:
            src = "plan" if (n, IL, p, q) in P else "routed"
            hits[(n.split("/")[-1], IL, p, q, src)].append((round(d, 3), l["net"].split("_")[-1][-2:], L))
print("other nets' copper on the corridor's lines in the routed board (within %.2f mm): %d items" % (CLEAR, len(hits)))
for k, v in sorted(hits.items(), key=lambda kv: (kv[0][4], kv[0][0])):
    n, IL, p, q, src = k
    print("   %-7s %-14s %-6s (%.2f,%.2f)-(%.2f,%.2f) on %s line(s), min gap %.3f" % (src, n, IL[:6], p[0], p[1], q[0], q[1],
                                                                                   "/".join(sorted({x[2][:3] for x in v})), min(x[0] for x in v)))
if ref_p:
    RF = items(pcbnew.LoadBoard(ref_p))
    for leg, net in LEGS.items():
        c = collections.Counter()
        for n, L, a, b, r in RF:
            if n == net and L != "via":
                c[L] += math.hypot(b[0] - a[0], b[1] - a[1])
        nv = sum(1 for n, L, a, b, r in RF if n == net and L == "via")
        print("reference leg %s: %s, %d vias" % (leg, ", ".join("%s %.2f" % kv for kv in sorted(c.items())), nv))
