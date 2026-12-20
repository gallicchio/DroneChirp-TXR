#!/usr/bin/env python3
"""mk_q2v2.py V1.json OUT.json [STAIR_X0=47.9] [EXTRA_MM=0] (E16 v11b, pod agent 24, 2026-12-19; the coordinator's ruling on the Q2 lane
v2): the Q2 path lane redrawn at its start round revb_copper's vias that stay (GND (42.05, 65.26), +3V3_RF (44.71, 67.05)
and (43.70, 69.10)): P's In2 west round +2V5_CML's via (41.46, 65.45) down x 40.95, N's down x 44.2 between the two
+3V3_RF vias; and N's stair in the drawing (zero added skew by design: the pair's own skew is not tune's): a trombone up
into the corridor's U-turn from N's inner U bottom (y 96.83), its height solved so N's In2 gains exactly what the new
start costs it against P's (both on In2, one eps).  Everything else is V1's (lanegeom.py NJOG=44.45)."""
import json, math, sys
v1, out = sys.argv[1], sys.argv[2]
SX = float(sys.argv[3]) if len(sys.argv) > 3 else 47.9
EXTRA = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0   # mm more for N, from pair_skew on a board (the measured skew / 7.0 ps/mm)
src = json.load(open(v1))
lane = json.loads(json.dumps(src["lanes"][0] if "lanes" in src else src))
ln = lambda pts: sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
P_NEW = [[42.38, 64.35], [41.30, 64.35], [40.95, 64.70], [40.95, 68.45], [46.8, 74.3]]
N_NEW = [[42.83, 64.84], [42.9, 65.0], [44.2, 66.3], [44.2, 71.1], [47.2, 74.1]]
YB, C, W = 96.83, 0.2, 0.6          # N's U bottom; chamfer; leg pitch (centre to centre)


def stair(h):
    x0 = SX
    return [[x0, YB], [x0 + C, YB - C], [x0 + C, YB - h + C], [x0 + 2 * C, YB - h], [x0 + W - C, YB - h],
            [x0 + W, YB - h + C], [x0 + W, YB - C], [x0 + W + C, YB]]


dP = dN = None
for t in lane["path"]["tracks"]:
    if t[1] != "In2.Cu":
        continue
    p = t[2]
    if t[0].endswith("Q2)") and p[0] == [42.38, 64.35]:
        i = p.index([46.8, 74.3])
        dP = ln(P_NEW) - ln(p[:i + 1])
        t[2] = P_NEW + p[i + 1:]
    if t[0].endswith("Q2_N)") and p[0] == [42.83, 64.84]:
        i = p.index([47.2, 74.1])
        dN = ln(N_NEW) - ln(p[:i + 1])
        t[2] = N_NEW + p[i + 1:]
        nt = t
need = dP - dN + EXTRA                          # mm of In2 N must gain to keep V1's balance (+ the measured rest)
base = SX + W + C - SX                          # the straight run the stair replaces
lo, hi = 2 * C + 0.01, 5.0
for _ in range(60):
    h = (lo + hi) / 2
    if ln(stair(h)) - base < need:
        lo = h
    else:
        hi = h
st = stair(h)
p = nt[2]
k = next(i for i in range(len(p) - 1) if abs(p[i][1] - YB) < 1e-6 and abs(p[i + 1][1] - YB) < 1e-6
         and min(p[i][0], p[i + 1][0]) < SX and max(p[i][0], p[i + 1][0]) > SX + W + C)
seg = p[k], p[k + 1]
assert seg[0][0] < seg[1][0], seg
nt[2] = p[:k + 1] + [[round(x, 4), round(y, 4)] for x, y in st] + p[k + 1:]
lane["note"] = ("(E16 v11b, the coordinator's ruling on the Q2 lane v2) lanegeom.py NJOG=44.45 redrawn at the start by "
                "mk_q2v2.py round revb_copper's GND (42.05, 65.26) and +3V3_RF (44.71, 67.05), (43.70, 69.10) vias: P "
                "west round +2V5_CML's via down x 40.95, N down x 44.2; N's stair a trombone up into the U-turn at x %.2f, "
                "%.3f mm high (N In2 +%.3f mm, P In2 +%.3f mm against V1)" % (SX, h, need + dN, dP))
json.dump(lane, open(out, "w"), indent=1)
L = {}
for t in lane["path"]["tracks"]:
    L[(t[0].split("/")[-1], t[1])] = L.get((t[0].split("/")[-1], t[1]), 0.0) + ln(t[2])
print("start: P In2 %+.3f mm, N In2 %+.3f mm; N's stair at x %.2f-%.2f, %.3f mm high, +%.3f mm" % (dP, dN, SX, SX + W + C, h,
                                                                                               ln(st) - base))
for k in sorted(L):
    print("  %-18s %-7s %.3f mm" % k + (L[k],) if False else "  %-18s %-7s %.3f mm" % (k[0], k[1], L[k]))
