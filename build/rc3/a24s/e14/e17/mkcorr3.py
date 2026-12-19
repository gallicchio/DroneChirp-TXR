"""mkcorr3.py IN.json QGEOM.json OUT.json (E17 draft v3, agent 23f; system python).  The coordinator (~15:2x): Q2 lane 1's
corridor must fit RX2's In2 lane where e13p and e14e lay it.  Replaces the "Q2 lane 1" corridor's lines with qgeom.py's
pair (P and N on In2, N's crossover bridge and its two vias, each via a zero-length line on every router layer) and its box
with the pair's bounds + 1.5 mm joined with HEAT3_S4's run (45.2, 89.4)-(51.2, 102.3); anchors and stages kept."""
import sys, json
tab = json.load(open(sys.argv[1])); g = json.load(open(sys.argv[2]))
ROUTER = ["F.Cu", "In2.Cu", "B.Cu", "In5.Cu", "In4.Cu"]
lines = []
for n, L, pts, w in g["tracks"]:
    for a, b in zip(pts, pts[1:]):
        lines.append({"net": n, "layer": L, "a": list(a), "b": list(b), "hw": round(w / 2, 3)})
for n, x, y, s in g["vias"]:
    for L in ROUTER:
        lines.append({"net": n, "layer": L, "a": [x, y], "b": [x, y], "hw": round(s / 2, 3), "via": True})
xs = [p for l in lines for p in (l["a"][0], l["b"][0])]; ys = [p for l in lines for p in (l["a"][1], l["b"][1])]
for c in tab["corridors"]:
    if c["name"] != "Q2 lane 1": continue
    c["lines"] = lines
    c["box"] = [round(min(min(xs) - 1.5, 45.2), 2), round(min(ys) - 1.5, 2), round(max(max(xs) + 1.5, 51.2), 2), round(max(max(ys) + 1.5, 102.3), 2)]
    p = g["params"]
    c["why"] = ("Q2 lane 1's pair from the west column's top (E11's diagonal joins at (47.2, 74.7)) round a U-turn to the east "
                "column's (52.0, 79.4), fitted to RX2's In2 lane as e13p (x 50.06 / 50.34) and e14e (x 47.86 / 48.14, site D) "
                "lay it: the west column 0.05 mm west of E11's (P %.2f, N %.2f), the U-turn's legs at y %.2f (N, inner) / "
                "%.2f (P) south of RX2's vias in both, N over P on %s at y %.1f-%.1f on the east column (vias (%.2f, %.2f), "
                "(%.2f, %.2f)), then E11's east column (P 52.00, N 52.40); qgeom.py / pairchk.py. Blockers it moves (held "
                "stages): HEAT3_S4's jog and vias (e13p), HEAT4_S3 (e14e), HEAT1_I's In5 run (e14e), +3V3 vias (46.70, 89.60) "
                "and (51.50, 90.40) (e13p), GND vias (46.70, 96.30), (51.25, 94.70) (e13p) and (46.70, 91.90) (e14e)" % (
                    p["XW"] - p["S"] / 2, p["XW"] + p["S"] / 2, p["YB"] - p["S"] / 2, p["YB"] + p["S"] / 2, p.get("BL", "F.Cu"),
                    p["YX"], p["YX"] - 2 * p["DV"], g["vias"][0][1], g["vias"][0][2], g["vias"][1][1], g["vias"][1][2]))
    print("Q2 lane 1: %d lines, box %s" % (len(lines), c["box"]))
json.dump(tab, open(sys.argv[3], "w"), indent=1)
