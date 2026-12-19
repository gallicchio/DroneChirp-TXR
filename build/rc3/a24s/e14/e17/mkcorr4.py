"""mkcorr4.py IN.json GEOM.json OUT.json OPTION (E17 v4, agent 23f; system python).  The coordinator (~15:3x): fast pairs keep
0.5 mm edge to edge on a layer.  Replaces the "Q2 lane 1" corridor's lines with GEOM's (qgeom.py form: tracks as polylines,
vias as zero-length lines on every router layer) and its box with GEOM's bounds + 1.5 mm joined with HEAT3_S4's run
(45.2, 89.4)-(51.2, 102.3); anchors and stages kept.  OPTION a: the pair 0.4 mm west of E11 (qgeom.py); b: E11's own path
(RX2's lane re-laid by lanes.json)."""
import sys, json
tab = json.load(open(sys.argv[1])); g = json.load(open(sys.argv[2])); opt = sys.argv[4]
ROUTER = ["F.Cu", "In2.Cu", "B.Cu", "In5.Cu", "In4.Cu"]
lines = []
for n, L, pts, w in g["tracks"]:
    for a, b in zip(pts, pts[1:]):
        lines.append({"net": n, "layer": L, "a": list(a), "b": list(b), "hw": round(w / 2, 3)})
for n, x, y, s in g["vias"]:
    for L in ROUTER:
        lines.append({"net": n, "layer": L, "a": [x, y], "b": [x, y], "hw": round(s / 2, 3), "via": True})
xs = [p for l in lines for p in (l["a"][0], l["b"][0])]; ys = [p for l in lines for p in (l["a"][1], l["b"][1])]
WHY = {
 "a": ("Q2 lane 1's pair under the 0.5 mm fast-pair rule (DECISIONS 2026-12-19 ~15:3x), RX2's In2 lane as e14e (site D) "
       "lays it (x 47.86 / 48.14, vias (49.10, 95.20 / 96.00)): the west column 0.4 mm west of E11's (P 46.80, N 47.20; "
       "0.519 mm edge to edge from RX2_P), each leg starting where E11's 45-degree diagonal meets it (P y 74.30, N y 74.13), "
       "the U-turn's legs at y 96.83 (N, inner) / 97.23 (P) south of RX2's vias (0.52 mm), N over P on B.Cu at y 82.6-81.6 on "
       "the east column (vias (51.50, 82.60), (52.50, 81.60)), then E11's east column (P 52.00, N 52.40); qgeom.py, q2rule.py, "
       "pairchk.py. Held-stage copper it moves: e14e GND via (46.70, 91.90), +2V5_SMP vias (46.60, 96.30) and (46.70, 96.80), "
       "HEAT4_S3's In2 run, HEAT1_I's In5 run; e13p HEAT3_S4's jog and vias, +3V3 vias (46.70, 89.60) and (51.50, 90.40), "
       "GND via (46.70, 96.30)"),
 "b": ("Q2 lane 1's E11 path through its span (west column P 47.20 / N 47.60, the U-turn at y 95.2 / 95.6-96.7, N over P "
       "on F.Cu by vias (48.10, 93.00) and (46.70, 94.40), the east column P 52.00 / N 52.40), with RX2's lanes.json In2 "
       "corridor narrowed to x 48.4-51.2 below y 72 so RX2 keeps 0.5 mm from it (option b: RX2 back on e13p's column "
       "x 50.06 / 50.34, its vias at y 94.35)"),
}
for c in tab["corridors"]:
    if c["name"] != "Q2 lane 1": continue
    c["lines"] = lines
    c["box"] = [round(min(min(xs) - 1.5, 45.2), 2), round(min(ys) - 1.5, 2), round(max(max(xs) + 1.5, 51.2), 2), round(max(max(ys) + 1.5, 102.3), 2)]
    c["why"] = WHY[opt]
    print("Q2 lane 1 (%s): %d lines, box %s" % (opt, len(lines), c["box"]))
json.dump(tab, open(sys.argv[3], "w"), indent=1)
