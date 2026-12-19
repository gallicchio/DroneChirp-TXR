"""q2rule.py GEOM.json TABLE.json DUMP.json... [--skip NET,NET] (E17 Q2 under the 0.5 mm rule, agent 23f; system python, reads only).
GEOM (qgeom.py's form) against the coordinator's fast-pair spacing rule (DECISIONS 2026-12-19 ~15:3x): every other fast
group's copper in each dump (sqdump.py items) and every other corridor's lines in TABLE (timing_corridors.json form).
- Tracks are checked on the same layer.
- Vias are checked against tracks on any layer and against each other.
- Fast pads on the track's layer are checked too.
- A dump item within 2 mm of its own net's pads (an escape) is exempt.
For each fast net it prints the smallest edge-to-edge gap and every item under 0.5 mm.  --skip leaves nets out of the
dumps, e.g. RX2's for option (b), where RX2 is re-laid."""
import sys, json, math, collections
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import pairgap as PG
from pairchk_lib import segd, ss, segbox
GAP, ESC = 0.5, 2.0
OWNG = "Q2"
n2g = {n: g for g, ns in PG.G.items() for n in ns}
args, skip, k = [], set(), 1
while k < len(sys.argv):
    if sys.argv[k] == "--skip": skip = set(sys.argv[k + 1].split(",")); k += 2; continue
    args.append(sys.argv[k]); k += 1
geom, table, dumps = args[0], args[1], args[2:]
G = json.load(open(geom))
segs = [(n, L, tuple(p[k]), tuple(p[k + 1]), w / 2) for n, L, p, w in G["tracks"] for k in range(len(p) - 1)]
vias = [(n, (x, y), s / 2) for n, x, y, s in G.get("vias", [])]
def check(items, label):
    best = collections.defaultdict(lambda: (9, ""))
    for it in items:
        n = it["net"]
        for sn, L, a, b, r in segs:
            if it["k"] == "track" and it["L"] == L: d = ss(a, b, it["a"], it["b"]) - r - it["r"]
            elif it["k"] == "via": d = segd(it["a"], a, b) - r - it["r"]
            elif it["k"] == "pad" and L in it["lays"]: d = segbox(a, b, it["box"]) - r
            else: continue
            if d < best[n][0]: best[n] = (d, "%s %s%s vs Q2 %s %s (%.2f,%.2f)-(%.2f,%.2f)" % (it["k"], it.get("ref") or "(%.2f,%.2f)" % tuple(it["a"]), (" " + it["L"]) if it["k"] == "track" else "", sn[-6:], L, a[0], a[1], b[0], b[1]))
        for vn, c, r in vias:
            if it["k"] == "track": d = segd(c, it["a"], it["b"]) - r - it["r"]
            elif it["k"] == "via": d = math.hypot(c[0] - it["a"][0], c[1] - it["a"][1]) - r - it["r"]
            elif it["k"] == "pad": d = segbox(c, c, it["box"]) - r
            else: continue
            if d < best[n][0]: best[n] = (d, "%s %s%s vs Q2 via (%.2f,%.2f)" % (it["k"], it.get("ref") or "(%.2f,%.2f)" % tuple(it["a"]), (" " + it["L"]) if it["k"] == "track" else "", c[0], c[1]))
    bad = sorted((v[0], n, v[1]) for n, v in best.items() if v[0] < GAP)
    near = sorted((v[0], n) for n, v in best.items())[:6]
    print("== %s: %d fast nets under %.1f mm%s" % (label, len(bad), GAP, "" if bad else "; nearest " + ", ".join("%s %.3f" % (n, d) for d, n in near)))
    for d, n, h in bad: print("   %.3f %-18s %s" % (d, n, h))
T = json.load(open(table))
corr = []
for c in T["corridors"]:
    if any(n2g.get(n) == OWNG for n in c["for"]): continue
    for l in c["lines"]:
        if l.get("via"): corr.append(dict(k="via", net=l["net"], a=l["a"], r=0.225))
        else: corr.append(dict(k="track", net=l["net"], L=l["layer"], a=l["a"], b=l["b"], r=l["hw"]))
check(corr, "corridor lines of " + table.split("/")[-1])
for f in dumps:
    D = json.load(open(f))
    pads = collections.defaultdict(list)
    for it in D:
        if it["k"] == "pad": pads[it["net"]].append(((it["box"][0] + it["box"][2]) / 2, (it["box"][1] + it["box"][3]) / 2))
    items = []
    for it in D:
        n = it.get("net")
        if it["k"] == "rule" or n not in n2g or n2g[n] == OWNG or n in skip: continue
        if it["k"] != "pad":
            ends = [it["a"]] + ([it["b"]] if it["k"] == "track" else [])
            if all(any(math.hypot(e[0] - x, e[1] - y) <= ESC for x, y in pads[n]) for e in ends): continue
        items.append(it)
    check(items, f.split("/")[-1] + (" (skipped: %s)" % ",".join(sorted(skip)) if skip else ""))
