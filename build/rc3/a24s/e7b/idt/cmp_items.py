#!/usr/bin/env python3
"""cmp_items.py A B: compare two .kicad_pcb files as multisets of their top-level items (footprints, segments, arcs,
vias, zones, graphics...), each item's text with every (uuid ...)/(tstamp ...) and (date ...) blanked, so that the
order the build wrote them in does not count.  Prints the item counts by kind on each side and every item only one
side has (its kind, name or net, and first lines).  Exit 0 when equal, 1 when not, 2 on an error."""
import collections, re, sys

U = re.compile(r'\((uuid|tstamp) "?[0-9a-fA-F-]{8,}"?\)')
D = re.compile(r'\(date "[^"]*"\)')


def items(p):
    """the board's top-level items: each a block that starts with a line at depth 1 ("\t(")"""
    out, cur = [], None
    for l in open(p, encoding="utf-8"):
        if l.startswith("\t(") and not l.startswith("\t\t"):
            if cur is not None:
                out.append("".join(cur))
            cur = [l]
        elif cur is not None:
            cur.append(l)
    if cur is not None:
        out.append("".join(cur))
    if out and out[-1].rstrip().endswith(")\n)") is False:
        pass
    return [D.sub('(date "-")', U.sub(r'(\1 -)', b)) for b in out]


def kind(b):
    return b.lstrip("\t(").split(None, 1)[0].rstrip(")")


def label(b):
    m = re.search(r'\(name "([^"]*)"\)', b) or re.search(r'\(net "([^"]*)"\)', b) or \
        re.search(r'\(property "Reference" "([^"]*)"', b)
    return m.group(1) if m else "-"


if len(sys.argv) != 3:
    print(__doc__)
    sys.exit(2)
A, B = items(sys.argv[1]), items(sys.argv[2])
ca, cb = collections.Counter(A), collections.Counter(B)
ka, kb = collections.Counter(map(kind, A)), collections.Counter(map(kind, B))
print("items: A %d, B %d" % (len(A), len(B)))
for k in sorted(set(ka) | set(kb)):
    if ka[k] != kb[k]:
        print("  %-14s A %6d  B %6d" % (k, ka[k], kb[k]))
oa, ob = ca - cb, cb - ca
print("only in A: %d items; only in B: %d items" % (sum(oa.values()), sum(ob.values())))
for tag, o in (("A", oa), ("B", ob)):
    by = collections.Counter((kind(b), label(b)) for b in o.elements())
    for (k, lab), n in sorted(by.items())[:40]:
        print("  only %s: %-10s %-40s x%d" % (tag, k, lab[:40], n))
sys.exit(0 if not oa and not ob else 1)
