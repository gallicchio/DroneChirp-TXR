"""nlfields.py A.net B.net (S1): every component's ref, value, footprint and fields in two KiCad netlists, and every
net's name and nodes; prints each difference.  Exit 0 when the only differences are the LCSC/MPN fields."""
import sys, re
sys.path.insert(0, "tools")
from sexp import parse, kids, kid, val
def read(p):
    doc = parse(open(p, encoding="utf-8").read())[0]
    comps, nets = {}, {}
    for c in kids(kid(doc, "components"), "comp"):
        ref = val(kid(c, "ref"))
        f = {val(kid(x, "name")): (x[-1][1] if isinstance(x[-1], tuple) else "")
             for x in kids(kid(c, "fields"), "field")} if kid(c, "fields") is not None else {}
        comps[ref] = dict(value=val(kid(c, "value")), footprint=val(kid(c, "footprint")) if kid(c, "footprint") is not None else "", **{"F:" + k: v for k, v in f.items()})
    for n in kids(kid(doc, "nets"), "net"):
        nets[val(kid(n, "name"))] = sorted((val(kid(x, "ref")), val(kid(x, "pin"))) for x in kids(n, "node"))
    return comps, nets
(ca, na), (cb, nb) = read(sys.argv[1]), read(sys.argv[2])
other, code = [], []
for r in sorted(set(ca) | set(cb)):
    a, b = ca.get(r), cb.get(r)
    if a is None or b is None:
        other.append("%s only in %s" % (r, "B" if a is None else "A")); continue
    for k in sorted(set(a) | set(b)):
        if a.get(k) != b.get(k):
            (code if k in ("F:LCSC", "F:MPN") else other).append("%s %s: %r -> %r" % (r, k, a.get(k), b.get(k)))
if na != nb:
    other.append("nets differ: %d in A, %d in B, %d names differ, %d node lists differ" % (len(na), len(nb), len(set(na) ^ set(nb)),
                 sum(1 for k in set(na) & set(nb) if na[k] != nb[k])))
print("nlfields: %d components A, %d B; %d nets A, %d B; LCSC/MPN changes %d; other differences %d" % (len(ca), len(cb), len(na), len(nb), len(code), len(other)))
for l in code + other:
    print("  " + l)
sys.exit(1 if other else 0)
