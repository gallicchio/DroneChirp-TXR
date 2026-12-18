#!/usr/bin/env python3
"""cwdiff.py A.json B.json (E7): KiCad's connection_width items of two DRC reports, keyed by layer, width and the items'
positions (0.01 mm): those only in A, only in B, and the count in both."""
import json, re, sys


def items(p):
    out = {}
    for v in json.load(open(p))["violations"]:
        if v["type"] != "connection_width":
            continue
        w = re.search(r"actual ([0-9.]+)", v["description"]).group(1)
        lay = v["description"].rsplit("(", 1)[-1].rstrip(")")
        pos = tuple(sorted((round(i["pos"]["x"], 2), round(i["pos"]["y"], 2)) for i in v["items"]))
        out[(lay, w, pos)] = " / ".join(i["description"][:70] for i in v["items"])
    return out


a, b = items(sys.argv[1]), items(sys.argv[2])
print("%s: %d, %s: %d, in both %d" % (sys.argv[1], len(a), sys.argv[2], len(b), len(set(a) & set(b))))
for k in sorted(set(a) - set(b), key=lambda k: float(k[1])):
    print("  only in A: %s %s %s  %s" % (k[0], k[1], k[2], a[k][:150]))
for k in sorted(set(b) - set(a), key=lambda k: float(k[1])):
    print("  only in B: %s %s %s  %s" % (k[0], k[1], k[2], b[k][:150]))
