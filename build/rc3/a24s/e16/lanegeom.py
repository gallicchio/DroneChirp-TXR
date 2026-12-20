#!/usr/bin/env python3
"""lanegeom.py TABLE OUT.json [--skew P_MM] (E16, pod agent 24, 2026-12-19; system python): Q2 lane 1 as a planned lane
with fixed geometry (the coordinator's DECISIONS ~22:xx: Q2 option (a), a lanes.json lane laid in the lanes stage).
Inside the corridor box the lines are agent 23's option (a) (qgeom.py), read from TABLE's "Q2 lane 1" entry (sde17's
gen/timing_corridors.json c06202ca): the west column P 46.80 / N 47.20 from E11's diagonals, the U-turn south of RX2's
vias, N over P on B.Cu at (51.50, 82.60)-(52.50, 81.60), then the east column P 52.00 / N 52.40 to y 79.4.  Outside
the box, pad to pad, E11 s4's routed legs (e11/camp/build/campaign/e11/s4, which the corridor joins: "each leg starting
where E11's 45-degree diagonal meets it", "then E11's east column ... E11 turns north-east there"): U103's escapes on
F.Cu to the vias (42.38, 64.35) / (42.83, 64.84) (the base plan's own escapes, same places), the B.Cu stubs to R114.1 /
R113.2, In2 to the diagonals; from the east column the diagonals north-east to the vias (62.00, 55.80) / (62.50, 58.10)
and F.Cu into C303.1 / C304.1.  E11's In2 runs are taken as they are, less E11's skew stairs (P's west-column stair
x 46.75-47.20, y 83.55-85.40, is inside the box and replaced by the corridor's straight column; N's In2 jog at
(62.4-63.0, 66.0-67.7) is outside it and kept).  Options (k=v): PSTART=straight (default) | e11: P's In2 from its
via; E11 goes west round N's via to x 40.6 (outside box [0], over U103's other escapes), "straight" goes down x 42.25
(0.27 mm from N's via) to the diagonal's own line (y - x = 27.5), 1.96 mm shorter (the pair's skew, P late).  NJOG=43.5:
the x of N's In2 jog column below its via (E11's 43.5; further out lengthens N: 0.83 mm a mm).  Writes OUT.json: a lanes.json entry with
"path" {tracks: [net, layer, [[x, y], ...], width], vias: [net, x, y, size, drill]} and "anchors" [ref, pad, x, y]
(board frame), and prints each leg's length per layer and its vias."""
import sys, json, math
table_p, out_p = sys.argv[1], sys.argv[2]
OPT = dict(PSTART="straight", NJOG="43.5", EAST="e11")
for kv in sys.argv[3:]:
    k, v = kv.split("=", 1)
    assert k in OPT, k
    OPT[k] = v
NJ = float(OPT["NJOG"])
P_, N_ = "Net-(U103-Q2)", "Net-(U103-Q2_N)"
W, WF, VIA = 0.17, 0.2, (0.45, 0.25)
corr = [c for c in json.load(open(table_p))["corridors"] if c["name"] == "Q2 lane 1"][0]
cl = {(l["net"], l["layer"]): [] for l in corr["lines"] if not l.get("via")}
for l in corr["lines"]:
    if not l.get("via"):
        cl[(l["net"], l["layer"])].append((tuple(l["a"]), tuple(l["b"])))


def chain(segs):
    pts = [segs[0][0], segs[0][1]]
    for a, b in segs[1:]:
        assert math.hypot(a[0] - pts[-1][0], a[1] - pts[-1][1]) < 1e-6, (a, pts[-1])
        pts.append(b)
    return [(round(x, 3), round(y, 3)) for x, y in pts]


cP = chain(cl[(P_, "In2.Cu")])                       # (46.8, 74.3) ... (52.0, 79.4)
cN_in2 = cl[(N_, "In2.Cu")]
cN1 = chain(cN_in2[:6])                               # (47.2, 74.134) ... (51.5, 82.6)
cN2 = chain(cN_in2[6:])                               # (52.5, 81.6) ... (52.4, 79.4)
assert cP[0] == (46.8, 74.3) and cP[-1] == (52.0, 79.4), cP
assert cN1[0][0] == 47.2 and cN1[-1] == (51.5, 82.6) and cN2[0] == (52.5, 81.6) and cN2[-1] == (52.4, 79.4), (cN1, cN2)
# E11 s4, outside the box (board frame; e11 s4's tracks as listed by q2tracks.py)
P_head = [(42.38, 64.35), (42.2, 64.4), (41.3, 64.4), (40.6, 65.1), (40.6, 68.1)] if OPT["PSTART"] == "e11" else \
    [(42.38, 64.35), (42.25, 64.48), (42.25, round(cP[0][1] - (cP[0][0] - 42.25), 3))]
YA = float(OPT["EAST"]) if OPT["EAST"] != "e11" else None     # (dev) the boxes' way: north up the east column to YA
P_tail = [(52.0, 79.2), (61.3, 69.9), (61.3, 66.5), (62.0, 65.8), (62.0, 55.8)] if YA is None else \
    [(52.0, YA), (62.0, YA - 10.0), (62.0, 55.8)]
P_in2 = P_head + cP + P_tail
# N: E11's diagonal (42.9, 69.8)-(47.6, 74.5) meets the corridor's column x 47.2 at y 74.1; the corridor's own start
# (47.2, 74.134) lies on the same column, so the leg runs (42.9, 69.8) -> (47.2, 74.1) -> down the column
N_in2a = [(42.83, 64.84), (42.9, 65.0), (NJ, round(65.0 + NJ - 42.9, 3)), (NJ, round(69.8 - (NJ - 42.9), 3)), (42.9, 69.8),
          (47.2, 74.1)] + cN1[1:]
N_in2b = cN2 + [(59.8, 72.0), (61.1, 72.0), (62.5, 70.6), (62.5, 67.7), (63.0, 67.2), (63.0, 66.4), (62.6, 66.0),
                (62.4, 66.0), (62.4, 58.2), (62.5, 58.1)]
if YA is not None:
    N_in2b = cN2[:-1] + [(52.4, round(YA + 0.6 - 0.4, 3)), (62.4, round(YA + 0.2 - 10.0, 3)), (62.4, 58.2), (62.5, 58.1)]
tracks = [
    [P_, "F.Cu", [(40.25, 65.244), (40.25, 64.35), (42.38, 64.35)], WF],
    [P_, "B.Cu", [(42.38, 64.35), (41.88, 64.35)], WF],
    [P_, "In2.Cu", P_in2, W],
    [P_, "F.Cu", [(62.0, 55.8), (62.5, 55.8)], W],
    [N_, "F.Cu", [(40.75, 65.244), (40.75, 64.84), (42.83, 64.84)], WF],
    [N_, "B.Cu", [(42.83, 64.84), (42.9, 65.0), (42.9, 65.3)], W],
    [N_, "In2.Cu", N_in2a, W],
    [N_, "B.Cu", [(51.5, 82.6), (52.5, 81.6)], W],
    [N_, "In2.Cu", N_in2b, W],
    [N_, "F.Cu", [(62.5, 58.1), (62.5, 57.0)], W],
]
vias = [[P_, 42.38, 64.35], [P_, 62.0, 55.8], [N_, 42.83, 64.84], [N_, 51.5, 82.6], [N_, 52.5, 81.6], [N_, 62.5, 58.1]]
anchors = [["U103", "10", 40.25, 65.244], ["U103", "9", 40.75, 65.244], ["R114", "1", 41.72, 64.4],
           ["R113", "2", 43.09, 65.44], ["C303", "1", 62.684, 55.57], ["C304", "1", 62.684, 56.83]]
lane = {"name": "Q2", "pair": [P_, N_], "layers": [0, 1, 2], "geom": OPT,
        "path": {"tracks": [[n, L, [list(p) for p in pts], w] for n, L, pts, w in tracks],
                 "vias": [[n, x, y, VIA[0], VIA[1]] for n, x, y in vias]},
        "anchors": anchors,
        "note": "Q2 lane 1 (E16 v11, pod agent 24, 2026-12-19; the coordinator's DECISIONS ~22:xx, Q2 option (a)): fixed "
                "geometry, laid exactly or refused (routes.planned_lanes' path lanes).  Inside the corridor box agent "
                "23's option (a) lines (qgeom.py; timing_corridors 'Q2 lane 1' c06202ca, which keep 0.5 mm from RX2's "
                "lane and its vias); outside it E11 s4's routed legs, pad to pad (lanegeom.py)."}
json.dump(lane, open(out_p, "w"), indent=1)
for net in (P_, N_):
    by = {}
    for n, L, pts, w in tracks:
        if n == net:
            by[L] = by.get(L, 0.0) + sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
    print("%s: %s; %d vias" % (net, ", ".join("%s %.2f" % kv for kv in sorted(by.items())), sum(1 for v in vias if v[0] == net)))
