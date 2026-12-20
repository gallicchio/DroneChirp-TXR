#!/usr/bin/env python3
"""drcsum.py A_DRC.json B_DRC.json: every DRC item by group and type (all of them: violations, unconnected_items,
schematic_parity), A against B, and the items only one side has (type and items' descriptions, positions blanked)."""
import collections, json, re, sys
def load(p):
    d = json.load(open(p)); c = collections.Counter(); ks = collections.Counter()
    for g in ("violations", "unconnected_items", "schematic_parity"):
        for v in d.get(g, []):
            c[(g, v.get("type"))] += 1
            ks[(v.get("type"), " ; ".join(sorted("%s (%.2f,%.2f)" % (i["description"][:80], i["pos"]["x"], i["pos"]["y"]) for i in v.get("items", []))))] += 1
    return c, ks
(ca, ka), (cb, kb) = load(sys.argv[1]), load(sys.argv[2])
for k in sorted(set(ca) | set(cb), key=str):
    print("  %-20s %-28s %5d %5d%s" % (k[0], k[1], ca[k], cb[k], "" if ca[k] == cb[k] else "   <-"))
oa, ob = ka - kb, kb - ka
print("only A: %d, only B: %d" % (sum(oa.values()), sum(ob.values())))
for k in list(oa)[:15]: print("  A only: %s | %s" % (k[0], k[1][:220]))
for k in list(ob)[:15]: print("  B only: %s | %s" % (k[0], k[1][:220]))
# per net: unconnected_items and track_dangling counts (which pads KiCad pairs in a ratsnest line is its choice)
def pernet(p, typ):
    d = json.load(open(p)); c = collections.Counter()
    for g in ("violations", "unconnected_items"):
        for v in d.get(g, []):
            if v.get("type") == typ:
                nets = sorted(set(re.findall(r"\[([^\]]*)\]", " ".join(i["description"] for i in v.get("items", [])))))
                c[" ".join(nets)] += 1
    return c
for typ in ("unconnected_items", "track_dangling"):
    a, b = pernet(sys.argv[1], typ), pernet(sys.argv[2], typ)
    diff = {n: (a[n], b[n]) for n in set(a) | set(b) if a[n] != b[n]}
    print("%s per net: %d nets, %d differ%s" % (typ, len(set(a) | set(b)), len(diff), (": " + ", ".join("%s %d->%d" % (n[:40], x, y) for n, (x, y) in sorted(diff.items()))) if diff else ""))
