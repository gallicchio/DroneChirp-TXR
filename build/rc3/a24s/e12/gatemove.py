"""gatemove.py BASE_DRC.json VAR_DRC.json (E13 check (b), agent 23f; the coordinator's ruled refinement, 2026-12-19):
the placement gate's counted items (violations and parity, not unconnected or track_dangling, as gatediff.py) only one
side has.  An item whose copper items are all zones is a zone-fill neck: listed, not counted.  A counted variant item is
MOVED, not new, if it has the same type as a counted base item that has gone and shares at least one identical copper
item (description, which carries the length, and position) with it; zone items are not used for the match (every zone
neck carries the same zone item).  Prints each class and the matched pairs; the last line gives the new count."""
import sys, json, collections
IGN = {"unconnected_items", "track_dangling"}
def items(p):
    d = json.load(open(p)); out = []
    for key in ("violations", "schematic_parity"):
        for v in d.get(key, []):
            if v.get("type") in IGN:
                continue
            its = tuple(sorted((i["description"], round(i["pos"]["x"], 4), round(i["pos"]["y"], 4)) for i in v.get("items", [])))
            out.append((v["type"], v["description"], its))
    return out
def zone_only(it):
    return bool(it[2]) and all(d.startswith("Zone ") for d, x, y in it[2])
def show(it):
    return "%s | %s | %s" % (it[0], it[1][-60:], " ; ".join("%s (%.2f,%.2f)" % (d[:56], x, y) for d, x, y in it[2]))
A, B = collections.Counter(items(sys.argv[1])), collections.Counter(items(sys.argv[2]))
gone, new = list((A - B).elements()), list((B - A).elements())
print("gate: base %d, variant %d" % (sum(A.values()), sum(B.values())))
zg = [i for i in gone if zone_only(i)]; zn = [i for i in new if zone_only(i)]
print("zone necks gone (listed): %d" % len(zg)); [print("   - " + show(i)) for i in zg]
print("zone necks new (listed, not counted): %d" % len(zn)); [print("   + " + show(i)) for i in zn]
cg = [i for i in gone if not zone_only(i)]; cn = [i for i in new if not zone_only(i)]
used = set(); really_new = []
for i in cn:
    cu = {c for c in i[2] if not c[0].startswith("Zone ")}
    m = [k for k, g in enumerate(cg) if k not in used and g[0] == i[0] and cu & {c for c in g[2] if not c[0].startswith("Zone ")}]
    if m:
        used.add(m[0]); g = cg[m[0]]
        shared = cu & set(g[2])
        print("MOVED: + %s\n       from - %s\n       shared: %s" % (show(i), show(g), " ; ".join("%s (%.2f,%.2f)" % s for s in shared)))
    else:
        really_new.append(i)
for k, g in enumerate(cg):
    if k not in used:
        print("counted item gone: - " + show(g))
for i in really_new:
    print("NEW counted item: + " + show(i))
print("(b): %d new non-zone item(s) -> %s" % (len(really_new), "PASS" if not really_new else "FAIL"))
