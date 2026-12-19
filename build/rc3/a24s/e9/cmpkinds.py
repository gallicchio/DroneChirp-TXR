"""cmpkinds.py A B (E9, agent 23f): the coordinator's cmp_items.py item split and blanking (its definitions, lines 1 to
kind(), executed from e7b/idt/cmp_items.py), with every item only one side has counted by kind (cmp_items lists only the
first of them)."""
import sys, os, collections
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "e7b", "idt", "cmp_items.py")).read().split("\n")
end = next(i for i, l in enumerate(src) if l.startswith("def kind(")) + 2
C = {}
exec("\n".join(src[:end]), C)
a, b = collections.Counter(C["items"](sys.argv[1])), collections.Counter(C["items"](sys.argv[2]))
oa, ob = a - b, b - a
ka = collections.Counter(C["kind"](x) for x in oa.elements()); kb = collections.Counter(C["kind"](x) for x in ob.elements())
print("only A %d, only B %d;  by kind (A/B): %s" % (sum(oa.values()), sum(ob.values()),
      ", ".join("%s %d/%d" % (k, ka[k], kb[k]) for k in sorted(set(ka) | set(kb)))))
