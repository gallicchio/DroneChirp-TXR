"""mkb.py (E17 option (b), agent 23f; system python): (1) out/q2_e11span.json, E11 s4's Q2 lane 1 copper in its span
(x 45.5-53, y 74-98) as a qgeom-form GEOM; (2) out/rx2b_dump.json, RX2 for option (b) as dump items: e13p's lane from
y 60 (column x 50.06 / 50.34) with its via row moved north by DY (0.35: vias (49.80 / 50.60, 94.35)) so the vias keep
0.5 mm from E11's U-turn (P at y 95.2), the In2 legs shortened and the B legs lengthened to match; prints RX2's lengths
against e14e's.  Inputs: pgdump.py dumps of e11s4, e13p and e14e."""
import sys, json, math, collections
S = sys.argv[1]; DY = float(sys.argv[2]) if len(sys.argv) > 2 else 0.35
e11 = json.load(open(S + "/pg_e11s4.json")); Q = ("Net-(U103-Q2)", "Net-(U103-Q2_N)")
tr = [[n, l, [a, b], 2 * hw] for n, l, a, b, hw in e11["tracks"] if n in Q and 45.5 <= min(a[0], b[0]) and max(a[0], b[0]) <= 53
      and min(a[1], b[1]) >= 74 and max(a[1], b[1]) <= 98]
vi = [[n, c[0], c[1], s] for n, c, s in e11["vias"] if n in Q and 45 < c[0] < 54 and 73 < c[1] < 98]
json.dump(dict(tracks=tr, vias=vi, push=[]), open("out/q2_e11span.json", "w"))
R = ("RX2_P", "RX2_N")
def mv(p):
    return [p[0], round(p[1] - DY, 4)] if 94.40 <= p[1] <= 94.95 else p
e13 = json.load(open(S + "/pg_e13p.json")); e14 = json.load(open(S + "/pg_e14e.json"))
items = []
for n, l, a, b, hw in e13["tracks"]:
    if n in R and min(a[1], b[1]) >= 60 - 1e-6:
        items.append(dict(k="track", net=n, L=l, a=mv(a), b=mv(b), r=hw))
for n, c, s in e13["vias"]:
    if n in R and c[1] >= 60: items.append(dict(k="via", net=n, a=mv(c), r=s / 2))
json.dump(items, open("out/rx2b_dump.json", "w"))
def lens(tracks, f):
    t = collections.defaultdict(float)
    for n, l, a, b, hw in tracks:
        if n in R and f(a, b): t[(n, l)] += math.hypot(b[0] - a[0], b[1] - a[1])
    return t
north = lambda a, b: min(a[1], b[1]) < 60 - 1e-6
whole14 = lens(e14["tracks"], lambda a, b: True)
nb = lens(e14["tracks"], north)              # e14e's RX2 north of y 60 (the same as e13p's there)
newsouth = collections.defaultdict(float)
for it in items:
    if it["k"] == "track": newsouth[(it["net"], it["L"])] += math.hypot(it["b"][0] - it["a"][0], it["b"][1] - it["a"][1])
ps = {"In2.Cu": 6.997, "F.Cu": 5.920, "B.Cu": 5.920}
for n in R:
    new = {L: nb.get((n, L), 0) + newsouth.get((n, L), 0) for L in ("F.Cu", "In2.Cu", "B.Cu")}
    old = {L: whole14.get((n, L), 0) for L in ("F.Cu", "In2.Cu", "B.Cu")}
    dps = sum(new[L] * ps[L] for L in new) - sum(old[L] * ps[L] for L in old)
    print("%s: (b) %s; e14e %s; %+.2f mm, %+.1f ps" % (n, " ".join("%s %.2f" % (L[:-3], v) for L, v in new.items()),
          " ".join("%s %.2f" % (L[:-3], v) for L, v in old.items()), sum(new.values()) - sum(old.values()), dps))
print("Q2 E11 span: %d segments, %d vias; RX2 (b): %d items" % (len(tr), len(vi), len(items)))
