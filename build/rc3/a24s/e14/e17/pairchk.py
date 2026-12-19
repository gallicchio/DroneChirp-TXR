"""pairchk.py GEOM.json DUMP.json... (E17 Q2 pair corridor, agent 23f; system python, reads only).  GEOM: {"tracks": [[net,
layer, [[x,y],...], width], ...], "vias": [[net, x, y, size], ...], "push": ["net@x,y", ...]}.  Every track segment and via
against each dump's copper of other nets (sqdump.py items; the Q2 group's own nets skipped): edge-to-edge gap < CLEAR
(0.16) listed (tracks: same-layer tracks, all vias, pads on that layer; vias: tracks / pads on any signal layer, vias),
the push list's items (an end within 0.3 mm of the point) marked PUSH.  Prints per dump the conflicts, worst first, and
the lengths by net and layer."""
import sys, json, math, collections
CLEAR = 0.16
SIG = {"F.Cu", "In2.Cu", "B.Cu", "In4.Cu", "In5.Cu"}
import os
OWN = set(os.environ["PAIRCHK_OWN"].split(",")) if os.environ.get("PAIRCHK_OWN") else {"Net-(U103-Q2)", "Net-(U103-Q2_N)", "Net-(U301-CLK)", "Net-(U301-CLK_N)"}
def segd(p, a, b):
    ax, ay = a; bx, by = b; px, py = p; dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))
def ss(a, b, c, d):
    def inter(p1, p2, p3, p4):
        d1 = (p2[0]-p1[0])*(p3[1]-p1[1]) - (p2[1]-p1[1])*(p3[0]-p1[0]); d2 = (p2[0]-p1[0])*(p4[1]-p1[1]) - (p2[1]-p1[1])*(p4[0]-p1[0])
        d3 = (p4[0]-p3[0])*(p1[1]-p3[1]) - (p4[1]-p3[1])*(p1[0]-p3[0]); d4 = (p4[0]-p3[0])*(p2[1]-p3[1]) - (p4[1]-p3[1])*(p2[0]-p3[0])
        return d1 * d2 < 0 and d3 * d4 < 0
    if inter(a, b, c, d): return 0.0
    return min(segd(a, c, d), segd(b, c, d), segd(c, a, b), segd(d, a, b))
def segbox(a, b, box):
    x0, y0, x1, y1 = box
    if x0 <= a[0] <= x1 and y0 <= a[1] <= y1: return 0.0
    cs = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return min([ss(a, b, cs[k], cs[(k + 1) % 4]) for k in range(4)])
G = json.load(open(sys.argv[1]))
push = [(kv.split("@")[0], tuple(map(float, kv.split("@")[1].split(",")))) for kv in G.get("push", [])]
segs = [(n, L, tuple(p[k]), tuple(p[k + 1]), w / 2) for n, L, p, w in G["tracks"] for k in range(len(p) - 1)]
vias = [(n, (x, y), s / 2) for n, x, y, s in G.get("vias", [])]
lens = collections.defaultdict(float)
for n, L, a, b, r in segs: lens[(n, L)] += math.hypot(b[0] - a[0], b[1] - a[1])
print("lengths: " + "; ".join("%s %s %.2f" % (n[-6:], L, v) for (n, L), v in sorted(lens.items())))
for f in sys.argv[2:]:
    hits = []
    for it in json.load(open(f)):
        n = it.get("net")
        if it["k"] == "rule" or n in OWN: continue
        ends = [it["a"]] if it["k"] == "via" else ([it["a"], it["b"]] if it["k"] == "track" else [])
        pu = any(pn == n and any(math.hypot(e[0] - x, e[1] - y) <= 0.3 for e in ends) for pn, (x, y) in push)
        for sn, L, a, b, r in segs:
            if it["k"] == "track" and it["L"] == L: d = ss(a, b, it["a"], it["b"]) - r - it["r"]
            elif it["k"] == "via": d = segd(it["a"], a, b) - r - it["r"]
            elif it["k"] == "pad" and L in it["lays"]: d = segbox(a, b, it["box"]) - r
            else: continue
            if d < CLEAR: hits.append((d, "%s%s %s %s near %s %s (%.2f,%.2f)-(%.2f,%.2f)" % ("PUSH " if pu else "", n, it["k"], it.get("ref") or ("(%.2f,%.2f)" % tuple(it["a"])) + (" " + it["L"] if it["k"] == "track" else ""), sn[-6:], L, a[0], a[1], b[0], b[1])))
        for vn, c, r in vias:
            if it["k"] == "track" and it["L"] in SIG: d = segd(c, it["a"], it["b"]) - r - it["r"]
            elif it["k"] == "via": d = math.hypot(c[0] - it["a"][0], c[1] - it["a"][1]) - r - it["r"]
            elif it["k"] == "pad" and (it["tht"] or any(l in SIG for l in it["lays"])): d = segbox(c, c, it["box"]) - r
            else: continue
            if d < CLEAR: hits.append((d, "%s%s %s %s near via %s (%.2f,%.2f)" % ("PUSH " if pu else "", n, it["k"], it.get("ref") or ("(%.2f,%.2f)" % tuple(it["a"])) + (" " + it["L"] if it["k"] == "track" else ""), vn[-6:], c[0], c[1])))
    seen = set(); print("== %s: %d conflicts (%d not pushed)" % (f.split("/")[-1], len({h[1].split(" near ")[0] for h in hits}), len({h[1].split(" near ")[0] for h in hits if not h[1].startswith("PUSH")})))
    for d, h in sorted(hits):
        k = h.split(" near ")[0]
        if k in seen: continue
        seen.add(k); print("   %.3f %s" % (d, h))
