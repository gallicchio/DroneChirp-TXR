"""gatemove.py BASE_DRC.json VAR_DRC.json [X0,Y0,X1,Y1 ...] (E13 check (b), agent 23f; the coordinator's ruled
refinements, 2026-12-19): the placement gate's counted items (violations and parity, not unconnected or
track_dangling, as gatediff.py) only one side has.  An item whose copper items are all zones is a zone-fill neck:
listed, not counted.
  1. shared-item match (everywhere): a counted variant item is MOVED, not new, if it has the same type as a counted base
     item that has gone and shares at least one identical copper item (description, which carries the length, and
     position) with it; zone items are not used for the match (every zone neck carries the same zone item).
  2. displaced match (DECISIONS 2026-12-19 ~11:5x; only outside the change's 10 mm boxes, given as page-mm boxes after
     the two files; with no boxes given it is off): a counted variant item left over from 1 is DISPLACED, not new, if a
     gone counted base item left over from 1 has the same type, the same nets, the same layer, the same reported actual
     value to 0.0001 mm, and lies within 2 mm (nearest copper item positions); both items must lie wholly outside every
     box (an item is inside when any of its copper items' positions is).
Prints each class and the matched pairs; the last line gives the new count."""
import sys, json, re, math, collections
IGN = {"unconnected_items", "track_dangling"}
BOXES = [tuple(map(float, a.split(","))) for a in sys.argv[3:]]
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
def nets(it):
    return frozenset(n for d, x, y in it[2] for n in re.findall(r"\[([^\]]*)\]", d))
def layer(it):
    m = re.search(r"\(([A-Za-z0-9_.]+\.Cu)\)\s*$", it[1])
    return m.group(1) if m else frozenset(l for d, x, y in it[2] for l in re.findall(r" on ([A-Za-z0-9_.]+\.Cu)", d))
def actual(it):
    m = re.search(r"actual ([0-9.]+) mm", it[1])
    return round(float(m.group(1)), 4) if m else None
def copper(it):
    return [(x, y) for d, x, y in it[2] if not d.startswith("Zone ")]
def inside(it):
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x, y in copper(it) for x0, y0, x1, y1 in BOXES)
def near(a, b):
    return min((math.hypot(p[0] - q[0], p[1] - q[1]) for p in copper(a) for q in copper(b)), default=1e9)
A, B = collections.Counter(items(sys.argv[1])), collections.Counter(items(sys.argv[2]))
gone, new = list((A - B).elements()), list((B - A).elements())
print("gate: base %d, variant %d; boxes for the displaced match: %s" % (sum(A.values()), sum(B.values()),
      " ".join("%g,%g,%g,%g" % b for b in BOXES) or "none (match 2 off)"))
zg = [i for i in gone if zone_only(i)]; zn = [i for i in new if zone_only(i)]
print("zone necks gone (listed): %d" % len(zg)); [print("   - " + show(i)) for i in zg]
print("zone necks new (listed, not counted): %d" % len(zn)); [print("   + " + show(i)) for i in zn]
cg = [i for i in gone if not zone_only(i)]; cn = [i for i in new if not zone_only(i)]
used = set(); left = []
for i in cn:
    cu = {c for c in i[2] if not c[0].startswith("Zone ")}
    m = [k for k, g in enumerate(cg) if k not in used and g[0] == i[0] and cu & {c for c in g[2] if not c[0].startswith("Zone ")}]
    if m:
        used.add(m[0]); g = cg[m[0]]
        shared = cu & set(g[2])
        print("MOVED: + %s\n       from - %s\n       shared: %s" % (show(i), show(g), " ; ".join("%s (%.2f,%.2f)" % s for s in shared)))
    else:
        left.append(i)
really_new = []
for i in left:
    m = []
    if BOXES and not inside(i) and actual(i) is not None:
        m = sorted((near(i, g), k) for k, g in enumerate(cg) if k not in used and not inside(g) and g[0] == i[0]
                   and nets(g) == nets(i) and layer(g) == layer(i) and actual(g) == actual(i) and near(i, g) <= 2.0)
    if m:
        d, k = m[0]; used.add(k); g = cg[k]
        print("DISPLACED (outside the boxes; same type, nets %s, layer %s, actual %.4f mm; %.2f mm apart):\n"
              "       + %s\n       from - %s" % ("/".join(sorted(nets(i))), layer(i), actual(i), d, show(i), show(g)))
    else:
        really_new.append(i)
for k, g in enumerate(cg):
    if k not in used:
        print("counted item gone: - " + show(g))
for i in really_new:
    print("NEW counted item: + %s%s" % (show(i), " [inside the boxes]" if BOXES and inside(i) else ""))
print("(b): %d new non-zone item(s) -> %s" % (len(really_new), "PASS" if not really_new else "FAIL"))
