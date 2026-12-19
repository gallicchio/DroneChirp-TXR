#!/usr/bin/env python3
"""copper_cmp.py A.kicad_pcb B.kicad_pcb: the two boards' copper (tracks, arcs, vias, zones' outlines and fills,
footprints' positions and pad nets) compared as sorted multisets, uuids and tstamps blanked: equal means the same
copper written in another order or with other uuids (the build seeds no KIIDs)."""
import collections, hashlib, re, sys

def items(path):
    t = open(path).read()
    t = re.sub(r'\(uuid "[^"]*"\)', '(uuid -)', t)
    t = re.sub(r'\(tstamp [^)]*\)', '(tstamp -)', t)
    out = collections.Counter()
    # top-level blocks: a line that starts with one tab and "(" opens one
    blocks = re.split(r'\n\t(?=\()', t)
    kinds = collections.Counter()
    for b in blocks[1:]:
        k = b.split(None, 1)[0].lstrip("(")
        kinds[k] += 1
        out[hashlib.md5(b.strip().encode()).hexdigest()] += 1
    return out, kinds, hashlib.md5("".join(sorted(h * c for h, c in out.items())).encode()).hexdigest()

a, ka, ha = items(sys.argv[1]); b, kb, hb = items(sys.argv[2])
print("A %s: %s" % (ha[:8], dict(ka)))
print("B %s: %s" % (hb[:8], dict(kb)))
print("blocks only in A: %d, only in B: %d -> %s" % (sum((a - b).values()), sum((b - a).values()), "SAME COPPER" if a == b else "DIFFERENT"))
sys.exit(0 if a == b else 1)
