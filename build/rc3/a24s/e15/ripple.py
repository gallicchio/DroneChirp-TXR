#!/usr/bin/env python3
"""ripple.py A B [VARIANT] [MARGIN] (E13, pod agent 24): the ripple of a placement change, A the base plan, B the variant
(.kicad_pcb).  Items compared as e7b/idt/cmp_items.py does (top-level blocks, uuid/tstamp/date blanked, multisets).  Each
item only one side has is INSIDE when any of its points (at / start / mid / end / xy of a zone's outline, not its fill)
lies in a moved part's courtyard, old or new place, grown by MARGIN (default 10) mm, else OUTSIDE.  VARIANT b (default):
R440, R442, C1333, C1476; a: without C1476; e15 (E15): no part moves, the keep-out box instead.  Prints counts by side, kind and net, both directions."""
import collections, re, sys
U = re.compile(r'\((uuid|tstamp) "?[0-9a-fA-F-]{8,}"?\)')
D = re.compile(r'\(date "[^"]*"\)')
def items(p):
    out, cur = [], None
    for l in open(p, encoding="utf-8"):
        if l.startswith("\t(") :
            if cur is not None:
                out.append("".join(cur))
            cur = [l]
        elif l.startswith(")"):
            if cur is not None:
                out.append("".join(cur)); cur = None
        elif cur is not None:
            cur.append(l)
    if cur is not None:
        out.append("".join(cur))
    return [D.sub('(date "-")', U.sub(r'(\1 -)', b)) for b in out]
kind = lambda b: b.lstrip("\t(").split(None, 1)[0].rstrip(")")
def label(b):
    m = re.search(r'\(net "([^"]*)"\)', b) or re.search(r'\(property "Reference" "([^"]*)"', b) or re.search(r'\(name "([^"]*)"\)', b)
    return (m.group(1) if m else "-").split("/")[-1]
P = re.compile(r'\((?:at|start|mid|end|xy) (-?[\d.]+) (-?[\d.]+)')
def points(b):
    if kind(b) == "zone":
        b = b.split("(filled_polygon")[0]                 # the outline only
    if kind(b) == "footprint":
        m = re.search(r'\n\t\t\(at (-?[\d.]+) (-?[\d.]+)', b)
        return [(float(m.group(1)), float(m.group(2)))] if m else []
    return [(float(x), float(y)) for x, y in P.findall(b)]
BOXES = {"R440": [(41.98, 158.46, 43.02, 160.41), (40.80, 158.28, 41.83, 160.22)],
         "R442": [(40.80, 158.28, 41.83, 160.22), (41.98, 158.46, 43.02, 160.41), (42.23, 158.46, 43.27, 160.41)],
         "C1333": [(89.88, 54.65, 91.78, 55.66), (93.25, 56.84, 94.25, 58.76)],
         "C1476": [(75.12, 195.41, 77.03, 196.42), (80.44, 201.94, 82.36, 202.96)]}   # v3 / v4 box (v1's was (82.50, 193.44, 83.50, 195.35))
var = sys.argv[3] if len(sys.argv) > 3 else "b"; M = float(sys.argv[4]) if len(sys.argv) > 4 else 10.0
if var == "v6":                                          # v6: R440, R442 (base spot -> by R295), C1476; C1333 not moved
    BOXES = {"R440": BOXES["R440"], "R442": [(40.80, 158.28, 41.83, 160.22), (43.42, 156.59, 45.38, 157.62)], "C1476": BOXES["C1476"]}
if var == "v7":                                          # v7: R442 (base spot -> south-east of R440)
    BOXES = {"R440": BOXES["R440"], "R442": [(40.80, 158.28, 41.83, 160.22), (42.02, 160.09, 43.98, 161.12)], "C1476": BOXES["C1476"]}
if var == "e15":                                         # E15: no part moves; the keep-out box (KiCad mm)
    BOXES = {"keep-out spot2-eth-rx": [(88.6, 53.6, 94.6, 54.6)]}
boxes = [(x0 - M, y0 - M, x1 + M, y1 + M) for r, bb in BOXES.items() if var in ("b", "v6", "v7") or r != "C1476" for (x0, y0, x1, y1) in bb]
def where(b):
    pts = points(b)
    if not pts:
        return "nopos"
    return "INSIDE" if any(x0 <= x <= x1 and y0 <= y <= y1 for (x, y) in pts for (x0, y0, x1, y1) in boxes) else "OUTSIDE"
A, B = items(sys.argv[1]), items(sys.argv[2])
ca, cb = collections.Counter(A), collections.Counter(B)
oa, ob = ca - cb, cb - ca
print("items: base %d, variant %d; only in base %d, only in variant %d (variant %s, margin %.0f mm)" % (
    len(A), len(B), sum(oa.values()), sum(ob.values()), var, M))
for tag, o in (("base", oa), ("variant", ob)):
    tot = collections.Counter(); by = collections.Counter()
    for b in o.elements():
        w = where(b); tot[(w, kind(b))] += 1; by[(w, kind(b), label(b))] += 1
    print("only in %s: %s" % (tag, ", ".join("%s %s %d" % (w, k, n) for (w, k), n in sorted(tot.items()))))
    for w in ("INSIDE", "OUTSIDE", "nopos"):
        rows = sorted(((n, k, lab) for (ww, k, lab), n in by.items() if ww == w), key=lambda r: (-r[0], r[1], r[2]))
        if rows:
            print("  %s: %s" % (w, "; ".join("%s %s x%d" % (k, lab, n) for n, k, lab in rows[:40])) + (" ..." if len(rows) > 40 else ""))
