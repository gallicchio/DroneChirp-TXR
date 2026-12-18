#!/usr/bin/env python3
"""summ.py GATE.txt [...] (E7, agent 23f): a neck gate's --all listing summarised: the narrow joins (neck under 0.127 mm)
by class (load-bearing / on a zone fill / cleared by the merged copper / redundant), by kind of join and by net, how
many are a net's only join, and how many are at least as wide as their narrower track (a 0.10 or 0.12 mm track's own
width: no narrower than the copper either side)."""
import collections, re, sys

RX = re.compile(r"^\s+(LOAD-BEARING \(KiCad's measure ([0-9.]+) mm\)|info, on a zone fill:|info, the merged copper is [0-9.]+ mm or more there:|info) "
                r"(\S+)\s+(\S+)\s+neck ([0-9.]+) mm\s+(ONLY JOIN|LOOP [0-9.]+ mm|redundant)\s+(.*)$")


def kind(s):
    s = s.strip()
    return s.split()[0]


def width(s):
    m = re.search(r" w([0-9.]+)$", s.strip())
    return float(m.group(1)) if m else None


for path in sys.argv[1:]:
    rows = []
    for ln in open(path):
        m = RX.match(ln.rstrip("\n"))
        if not m:
            continue
        cls = {"L": "load-bearing", "info, on": "fill", "info, the": "cleared"}
        c = "load-bearing" if m.group(1).startswith("LOAD") else ("fill" if "zone fill" in m.group(1) else (
            "cleared" if "merged" in m.group(1) else "redundant"))
        a, b = m.group(7).split("  /  ")
        ws = [w for w in (width(a), width(b)) if w is not None]
        rows.append(dict(cls=c, kc=m.group(2), net=m.group(3), layer=m.group(4), neck=float(m.group(5)), v=m.group(6),
                         kinds="-".join(sorted((kind(a), kind(b)))), own=bool(ws) and float(m.group(5)) >= min(ws) - 0.0005,
                         minw=min(ws) if ws else None))
    tail = [ln for ln in open(path) if ln.startswith(("PASS", "FAIL"))]
    print("== %s: %d narrow joins listed" % (path, len(rows)))
    print("   " + (tail[-1].strip()[:300] if tail else "no summary line"))
    for name, key in (("class", "cls"), ("verdict", "v"), ("kind", "kinds"), ("layer", "layer")):
        cnt = collections.Counter((r[key] if key != "v" else r[key].split()[0] + (" JOIN" if r[key] == "ONLY JOIN" else "")) for r in rows)
        print("   by %-8s %s" % (name, ", ".join("%s %d" % kv for kv in cnt.most_common())))
    only = [r for r in rows if r["v"] == "ONLY JOIN"]
    print("   a net's only join: %d (%s)" % (len(only), ", ".join("%s %d" % kv for kv in collections.Counter(r["cls"] for r in only).most_common())))
    own = [r for r in rows if r["own"]]
    print("   as wide as their narrower track (0.10/0.12 mm tracks' own width): %d (%s)" % (
        len(own), ", ".join("%s %d" % kv for kv in collections.Counter((r["cls"], r["v"].split()[0], r["minw"]) for r in own).most_common())))
    nets = collections.Counter(r["net"] for r in rows)
    print("   nets: %d; most: %s" % (len(nets), ", ".join("%s %d" % kv for kv in nets.most_common(12))))
    for r in rows:
        if r["cls"] == "load-bearing" or r["v"] == "ONLY JOIN":
            print("     %-13s %-22s %-6s neck %.3f %-12s %-10s KiCad %s%s" % (r["cls"], r["net"][:22], r["layer"], r["neck"], r["v"], r["kinds"],
                                                              r["kc"] or "-", "  (own width %.2f)" % r["minw"] if r["own"] else ""))
