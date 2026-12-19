#!/usr/bin/env python3
"""gatecmp.py BASE_DRC.json VAR_DRC.json [--boxes x0,y0,x1,y1[;...] | --var e15] [--margin 10] (E13/E15/E16, pod agent 24):
the placement gate's items (pcb_check --placement's counting: violations and parity, not unconnected_items or
track_dangling; as e11/gatediff.py) of a variant against the base, split into zone items (every item of the violation a
zone: the fill necks, not counted) and the rest (counted).  Each item keyed by type, its items' descriptions and positions.

Check (b), two matches for a counted item only the variant has, against counted base items that have gone (each gone
base item matches one variant item at most; every pair is printed):
 1. shared-item match, everywhere (DECISIONS 2026-12-19 08:17): "A counted variant item is the same as a counted base
    item that has gone if both are the same type and share at least one identical copper item (description, length and
    position)."  -> MATCHED.
 2. displaced match, outside the change's boxes only (DECISIONS 2026-12-19 ~11:5x): same type, same nets and same layer,
    the same reported actual value to 0.0001 mm (equal at the report's 4 decimals), within 2 mm (the distance between the two items' position centroids).
    Both items must lie wholly outside the boxes (KiCad mm, each grown by --margin, default 10 mm); an item with no
    reported actual value cannot match this way.  -> DISPLACED.  With no boxes given the second match is off.
Anything else is NEW (an unmatched one that is the same item with its positions blanked is labelled "(moved)" for
information; it is still NEW).  Exit 1 if any counted item is new."""
import collections, json, math, re, sys
IGN = {"unconnected_items", "track_dangling"}
PRESET = {"e15": [(88.6, 53.6, 94.6, 54.6), (75.9, 45.4, 76.6, 47.4)]}   # E15 draft b's two keep-outs (KiCad mm)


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
            nets = frozenset(re.findall(r"\[([^\]]*)\]", " ".join(i["description"] for i in its)))
            lay = frozenset(re.findall(r"\bon ([A-Za-z0-9.]+\.Cu)\b", " ".join(i["description"] for i in its)) +
                            re.findall(r"\(([A-Za-z0-9.]+\.Cu)\)\s*$", v["description"]))
            m = re.search(r"actual (-?[\d.]+) mm", v["description"])
            act = float(m.group(1)) if m else None
            pos = [(i["pos"]["x"], i["pos"]["y"]) for i in its]
            out.append((zone, k, dict(t=v["type"], s=subs, nets=nets, lay=lay, act=act, pos=pos)))
    return out


args = sys.argv[1:]; boxes = []; margin = 10.0
if "--margin" in args:
    i = args.index("--margin"); margin = float(args[i + 1]); del args[i:i + 2]
if "--var" in args:
    i = args.index("--var"); boxes = PRESET[args[i + 1]]; del args[i:i + 2]
if "--boxes" in args:
    i = args.index("--boxes"); boxes = [tuple(float(x) for x in b.split(",")) for b in args[i + 1].split(";") if b]; del args[i:i + 2]
grown = [(x0 - margin, y0 - margin, x1 + margin, y1 + margin) for (x0, y0, x1, y1) in boxes]
inside = lambda pos: any(x0 <= x <= x1 and y0 <= y <= y1 for (x, y) in pos for (x0, y0, x1, y1) in grown)
cen = lambda pos: (sum(x for x, y in pos) / len(pos), sum(y for x, y in pos) / len(pos)) if pos else None
A, B = items(args[0]), items(args[1])
a = collections.Counter((z, k) for z, k, d in A); b = collections.Counter((z, k) for z, k, d in B)
info = {}
for z, k, d in A + B:
    info[(z, k)] = d
na = sum(n for (z, k), n in a.items() if not z); nb = sum(n for (z, k), n in b.items() if not z)
za = sum(n for (z, k), n in a.items() if z); zb = sum(n for (z, k), n in b.items() if z)
print("gate items: base %d counted + %d zone; variant %d counted + %d zone" % (na, za, nb, zb))
print("second match (displaced, outside the boxes): %s" % (
    "boxes %s grown by %.0f mm" % (" ".join("(%.2f,%.2f)-(%.2f,%.2f)" % bb for bb in boxes), margin) if boxes else "off (no boxes given)"))
new = b - a; gone = a - b
blank = lambda k: re.sub(r"\(-?[\d.]+,-?[\d.]+\)", "(.)", re.sub(r"actual [\d.]+ mm", "actual . mm", k))
gone_counted = [k for (z, k), n in sorted(gone.items()) if not z for _ in range(n)]
used = [None] * len(gone_counted)
var_counted = [k for (z, k), n in sorted(new.items()) if not z for _ in range(n)]
res = [None] * len(var_counted)
for i, k in enumerate(var_counted):                      # 1. the shared-item match, everywhere
    d = info[(False, k)]
    for j, g in enumerate(gone_counted):
        dg = info[(False, g)]
        if used[j] is None and dg["t"] == d["t"] and set(d["s"]) & set(dg["s"]):
            used[j] = "shared"; res[i] = ("MATCHED", j, sorted(set(d["s"]) & set(dg["s"]))); break
if boxes:                                                # 2. the displaced match, outside the boxes only
    for i, k in enumerate(var_counted):
        if res[i] is not None:
            continue
        d = info[(False, k)]
        if inside(d["pos"]) or d["act"] is None or not d["pos"]:
            continue
        best = None
        for j, g in enumerate(gone_counted):
            dg = info[(False, g)]
            if used[j] is not None or inside(dg["pos"]) or dg["act"] is None or not dg["pos"]:
                continue
            if dg["t"] != d["t"] or dg["nets"] != d["nets"] or dg["lay"] != d["lay"] or round(dg["act"], 4) != round(d["act"], 4):
                continue
            c1, c2 = cen(d["pos"]), cen(dg["pos"]); dist = math.hypot(c1[0] - c2[0], c1[1] - c2[1])
            if dist <= 2.0 and (best is None or dist < best[0]):
                best = (dist, j)
        if best:
            used[best[1]] = "displaced"; res[i] = ("DISPLACED", best[1], best[0])
bad = 0
for (z, k), n in sorted(new.items()):
    if z:
        for _ in range(n):
            print("  only variant [zone, not counted]: %s" % k[:300])
for i, k in enumerate(var_counted):
    r = res[i]
    if r is None:
        moved = any(used[j] is None and blank(g) == blank(k) for j, g in enumerate(gone_counted))
        bad += 1
        print("  only variant [NEW%s%s]: %s" % (" (moved: the same item with its positions blanked)" if moved else "",
                                               ", inside the boxes" if boxes and inside(info[(False, k)]["pos"]) else "", k[:300]))
    elif r[0] == "MATCHED":
        print("  only variant [MATCHED to a gone base item, shared copper item: %s]: %s" % (r[2][0][:90], k[:300]))
    else:
        print("  only variant [DISPLACED from a gone base item %.3f mm away, outside the boxes]: %s" % (r[2], k[:300]))
for j, g in enumerate(gone_counted):
    print("  only base [counted%s]: %s" % (", matched (%s)" % used[j] if used[j] else "", g[:300]))
for (z, k), n in sorted(gone.items()):
    if z:
        print("  only base x%d [zone]: %s" % (n, k[:300]))
pairs = [(var_counted[i], r) for i, r in enumerate(res) if r]
print("matched pairs: %d (shared-item %d, displaced %d)" % (len(pairs), sum(r[0] == "MATCHED" for _, r in pairs), sum(r[0] == "DISPLACED" for _, r in pairs)))
for k, r in pairs:
    g = gone_counted[r[1]]; dk, dg = info[(False, k)], info[(False, g)]
    print("  PAIR %s variant: %s\n       base:    %s" % (r[0], k[:240], g[:240]))
    if r[0] == "MATCHED":
        print("       shared:  %s" % " ; ".join(x[:100] for x in r[2]))
    else:
        print("       same:    type %s, nets %s, layer %s, actual %.4f / %.4f mm; centroids %.3f mm apart" % (
            dk["t"], ",".join(sorted(dk["nets"])), ",".join(sorted(dk["lay"])), dk["act"], dg["act"], r[2]))
print("new counted items: %d -> %s" % (bad, "PASS" if bad == 0 else "FAIL"))
sys.exit(1 if bad else 0)
