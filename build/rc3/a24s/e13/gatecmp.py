#!/usr/bin/env python3
"""gatecmp.py BASE_DRC.json VAR_DRC.json (E13, pod agent 24): the placement gate's items (pcb_check --placement's
counting: violations and parity, not unconnected_items or track_dangling; as e11/gatediff.py) of a variant against the
base, split into zone items (every item of the violation a zone: the fill necks, not counted) and the rest (counted).
Each item keyed by type, its items' descriptions and positions; a counted item only the variant has is NEW, and is also
shown with its positions blanked, to tell a moved item from a new one.  Exit 1 if any counted item is new."""
import collections, json, re, sys
IGN = {"unconnected_items", "track_dangling"}
def items(p):
    d = json.load(open(p)); out = []
    for key in ("violations", "schematic_parity"):
        for v in d.get(key, []):
            if v.get("type") in IGN:
                continue
            its = v.get("items", [])
            zone = bool(its) and all(i["description"].startswith("Zone") for i in its)
            k = "%s | %s | %s" % (v["type"], v["description"][:90], " ; ".join(sorted("%s (%.2f,%.2f)" % (
                i["description"][:70], i["pos"]["x"], i["pos"]["y"]) for i in its)))
            out.append((zone, k))
    return out
a, b = collections.Counter(items(sys.argv[1])), collections.Counter(items(sys.argv[2]))
na = sum(n for (z, k), n in a.items() if not z); nb = sum(n for (z, k), n in b.items() if not z)
za = sum(n for (z, k), n in a.items() if z); zb = sum(n for (z, k), n in b.items() if z)
print("gate items: base %d counted + %d zone; variant %d counted + %d zone" % (na, za, nb, zb))
new = b - a; gone = a - b
blank = lambda k: re.sub(r"\(-?[\d.]+,-?[\d.]+\)", "(.)", re.sub(r"actual [\d.]+ mm", "actual . mm", k))
gk = collections.Counter(blank(k) for (z, k), n in gone.items() if not z for _ in range(n))
bad = 0
for (z, k), n in sorted(new.items()):
    tag = "zone (not counted)" if z else ("MOVED (same item, other position)" if gk[blank(k)] else "NEW")
    if not z and not gk[blank(k)]:
        bad += n
    print("  only variant x%d [%s]: %s" % (n, tag, k[:300]))
for (z, k), n in sorted(gone.items()):
    print("  only base x%d [%s]: %s" % (n, "zone" if z else "counted", k[:300]))
print("new counted items: %d -> %s" % (bad, "PASS" if bad == 0 else "FAIL"))
sys.exit(1 if bad else 0)
