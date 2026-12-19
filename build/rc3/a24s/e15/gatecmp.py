#!/usr/bin/env python3
"""gatecmp.py BASE_DRC.json VAR_DRC.json (E13/E15, pod agent 24): the placement gate's items (pcb_check --placement's
counting: violations and parity, not unconnected_items or track_dangling; as e11/gatediff.py) of a variant against the
base, split into zone items (every item of the violation a zone: the fill necks, not counted) and the rest (counted).
Each item keyed by type, its items' descriptions and positions.

Check (b) as ruled (DECISIONS 2026-12-19 08:17): "A counted variant item is the same as a counted base item that has
gone if both are the same type and share at least one identical copper item (description, length and position)."  A
counted item only the variant has is MATCHED when such a base item has gone (each gone base item matches one variant
item at most; the pairs are printed), else NEW.  An unmatched one that is the same item with its positions blanked is
labelled "(moved)" for information; it is still NEW.  Exit 1 if any counted item is new."""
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
            subs = tuple(sorted("%s (%.4f,%.4f)" % (i["description"], i["pos"]["x"], i["pos"]["y"]) for i in its))
            k = "%s | %s | %s" % (v["type"], v["description"][:90], " ; ".join(sorted("%s (%.2f,%.2f)" % (
                i["description"][:70], i["pos"]["x"], i["pos"]["y"]) for i in its)))
            out.append((zone, k, v["type"], subs))
    return out


A, B = items(sys.argv[1]), items(sys.argv[2])
a = collections.Counter((z, k) for z, k, t, s in A); b = collections.Counter((z, k) for z, k, t, s in B)
info = {}
for z, k, t, s in A + B:
    info[(z, k)] = (t, s)
na = sum(n for (z, k), n in a.items() if not z); nb = sum(n for (z, k), n in b.items() if not z)
za = sum(n for (z, k), n in a.items() if z); zb = sum(n for (z, k), n in b.items() if z)
print("gate items: base %d counted + %d zone; variant %d counted + %d zone" % (na, za, nb, zb))
new = b - a; gone = a - b
blank = lambda k: re.sub(r"\(-?[\d.]+,-?[\d.]+\)", "(.)", re.sub(r"actual [\d.]+ mm", "actual . mm", k))
gone_counted = [k for (z, k), n in sorted(gone.items()) if not z for _ in range(n)]
used = [False] * len(gone_counted)
bad = 0
pairs = []
for (z, k), n in sorted(new.items()):
    for _ in range(n):
        if z:
            print("  only variant [zone, not counted]: %s" % k[:300])
            continue
        t, s = info[(z, k)]
        hit = None
        for j, g in enumerate(gone_counted):
            if used[j]:
                continue
            tg, sg = info[(False, g)]
            if tg == t and set(s) & set(sg):
                hit = j
                break
        if hit is not None:
            used[hit] = True
            shared = sorted(set(s) & set(info[(False, gone_counted[hit])][1]))
            pairs.append((k, gone_counted[hit], shared))
            print("  only variant [MATCHED to a gone base item, shared copper item: %s]: %s" % (shared[0][:90], k[:300]))
        else:
            moved = any(not used[j] and blank(g) == blank(k) for j, g in enumerate(gone_counted))
            bad += 1
            print("  only variant [NEW%s]: %s" % (" (moved: the same item with its positions blanked)" if moved else "", k[:300]))
for j, g in enumerate(gone_counted):
    print("  only base [counted%s]: %s" % (", matched" if used[j] else "", g[:300]))
for (z, k), n in sorted(gone.items()):
    if z:
        print("  only base x%d [zone]: %s" % (n, k[:300]))
print("matched pairs: %d" % len(pairs))
for k, g, shared in pairs:
    print("  PAIR variant: %s\n       base:    %s\n       shared:  %s" % (k[:240], g[:240], " ; ".join(x[:100] for x in shared)))
print("new counted items: %d -> %s" % (bad, "PASS" if bad == 0 else "FAIL"))
sys.exit(1 if bad else 0)
