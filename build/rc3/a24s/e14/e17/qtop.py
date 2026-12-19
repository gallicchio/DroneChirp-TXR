"""qtop.py GEOM.json DIAG_P DIAG_N (agent 23f): starts each west-column leg where E11's 45-degree diagonal meets it
(P on y = x + DIAG_P, N on y = x + DIAG_N; E11: 27.5 and 26.934) and prints the span lengths against E11's
(P In2 42.29; N In2 42.72 + F 2.77), counting the diagonal each leg saves or adds against E11's column x (P 47.2, N 47.6)."""
import sys, json, math
g = json.load(open(sys.argv[1])); cP, cN = float(sys.argv[2]), float(sys.argv[3])
E11 = {"P": (47.2, {"In2.Cu": 42.29}), "N": (47.6, {"In2.Cu": 42.72, "F.Cu": 2.77})}
lens = {"P": {}, "N": {}}
for t in g["tracks"]:
    n, L, pts, w = t; leg = "N" if n.endswith("_N)") else "P"
    if L == "In2.Cu" and abs(pts[0][0] - pts[1][0]) < 1e-6 and pts[0][1] < 75.5 and pts[0][0] < 49:
        pts[0][1] = round(pts[0][0] + (cN if leg == "N" else cP), 3)
    lens[leg][L] = lens[leg].get(L, 0) + sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
json.dump(g, open(sys.argv[1], "w"))
ps = {"In2.Cu": 6.997, "F.Cu": 5.920, "B.Cu": 5.920}
dd = {}
for leg in "PN":
    x0, e = E11[leg]; top = [t for t in g["tracks"] if (t[0].endswith("_N)") == (leg == "N")) and t[1] == "In2.Cu"][0][2][0]
    diag = (x0 - top[0]) * math.sqrt(2)            # E11's diagonal length this leg no longer runs (+) or adds (-)
    d_ps = sum(v * ps[L] for L, v in lens[leg].items()) - sum(v * ps[L] for L, v in e.items()) - diag * ps["In2.Cu"]
    dd[leg] = d_ps
    print("%s: %s; diagonal %+.3f mm against E11; %+.2f mm In2 equivalent, %+.1f ps against E11" % (
        leg, ", ".join("%s %.2f" % kv for kv in sorted(lens[leg].items())), -diag, d_ps / ps["In2.Cu"], d_ps))
m = (dd["P"] + dd["N"]) / 2
print("mean %+.1f ps against E11; P-N %+.1f ps against E11's; lane mismatch (E11 s4 16.09 ps before tuning) -> %.1f ps" % (m, dd["P"] - dd["N"], 16.09 - m))
