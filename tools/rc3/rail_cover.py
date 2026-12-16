#!/usr/bin/env python3
"""rail_cover.py PLAN BOARD [BOARD ...] [--json OUT] [--move MM] -- (pod agent 24, 2026-12-15; the coordinator's
+3V3_RF ruling: "frozen" rails must stay frozen on a finished board).  Every planned row of a rail net (name starting
"+" or "ISNS_", or a heater net HEAT?_I / Net-(Q50?-D)) checked against a board file (.kicad_pcb, text-parsed):
  via row  -> a via of the net within 0.05 mm of its centre (kept), else within MOVE mm (moved), else missing;
  line row -> sampled every 0.1 mm, each sample within 0.05 mm of a same-net, same-layer segment's centreline
              (a widened or re-split row still counts as kept); a row whose samples all lie within MOVE mm of such
              copper is "moved" (the finish's spread / grow / fix steps shift copper by 0.1-0.3 mm); else missing.
MOVE = 0.5 mm (--move).  Only missing items count toward the exit status.
Plan coordinates = board - (30, 15) (the outline's corner).  Per board: missing vias and line rows (any sample
uncovered) per net, and the totals.  Exit 1 if any planned rail item is missing on the last board, 0 if none."""
import json, math, re, sys
from collections import defaultdict

OX, OY = 30.0, 15.0
LAY = {0: "F.Cu", 1: "In2.Cu", 2: "B.Cu", 3: "In3.Cu"}


def is_rail(n):
    n = n.split("/")[-1]
    return n.startswith("+") or n.startswith("ISNS_") or re.fullmatch(r"HEAT\d_I", n) is not None or \
        re.fullmatch(r"Net-\(Q50\d-D\)", n) is not None


def read_board(path):
    s = open(path).read()
    segs = defaultdict(list)   # (net, layer) -> [(x0,y0,x1,y1)]
    vias = defaultdict(list)   # net -> [(x,y)]
    for m in re.finditer(r"\(segment\s+\(start ([\d.\-]+) ([\d.\-]+)\)\s+\(end ([\d.\-]+) ([\d.\-]+)\)\s+\(width [\d.]+\)"
                         r"\s+\(layer \"([^\"]+)\"\)\s+\(net \"([^\"]*)\"\)", s):
        x0, y0, x1, y1 = (float(m.group(i)) for i in range(1, 5))
        segs[(m.group(6).split("/")[-1], m.group(5))].append((x0 - OX, y0 - OY, x1 - OX, y1 - OY))
    for m in re.finditer(r"\(via\b(.*?)\n\t\)", s, re.S):
        b = m.group(1)
        a = re.search(r"\(at ([\d.\-]+) ([\d.\-]+)\)", b)
        n = re.search(r"\(net \"([^\"]*)\"\)", b)
        if a and n:
            vias[n.group(1).split("/")[-1]].append((float(a.group(1)) - OX, float(a.group(2)) - OY))
    return segs, vias


def segd(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / L))
    return math.hypot(px - x0 - t * dx, py - y0 - t * dy)


def main():
    a = sys.argv[1:]
    out = None
    MOVE = 0.5
    if "--move" in a:
        i = a.index("--move"); MOVE = float(a[i + 1]); del a[i:i + 2]
    if "--json" in a:
        i = a.index("--json"); out = a[i + 1]; del a[i:i + 2]
    plan, boards = a[0], a[1:]
    P = json.load(open(plan))["nets"]
    rows = []
    for e, v in P.items():
        for r in v.get("rows", []):
            if is_rail(r[1]):
                rows.append((e, r))
    res = {}
    rc = 0
    for bpath in boards:
        segs, vias = read_board(bpath)
        miss = defaultdict(lambda: {"vias": [], "lines": []})
        nv = nl = mvv = mvl = 0
        for e, r in rows:
            net = r[1].split("/")[-1]
            if r[0] == "via":
                x, y = r[2]
                dmin = min([math.hypot(x - p[0], y - p[1]) for p in vias.get(net, [])] or [9e9])
                if dmin > MOVE:
                    miss[net]["vias"].append({"entry": e, "at": [x, y]}); nv += 1
                elif dmin > 0.05:
                    mvv += 1
            elif r[0] == "line":
                L = LAY.get(r[2])
                cand = segs.get((net, L), [])
                (x0, y0), (x1, y1) = r[3][0], r[3][-1]
                if len(r[3]) > 2:
                    pts_all = r[3]
                else:
                    pts_all = [r[3][0], r[3][1]]
                bad = 0.0; tot = 0.0; far = 0.0
                for (ax, ay), (bx, by) in zip(pts_all, pts_all[1:]):
                    ln = math.hypot(bx - ax, by - ay); n = max(1, int(ln / 0.1))
                    for k in range(n + 1):
                        px, py = ax + (bx - ax) * k / n, ay + (by - ay) * k / n
                        near = [c for c in cand if min(c[0], c[2]) - MOVE <= px <= max(c[0], c[2]) + MOVE and
                                min(c[1], c[3]) - MOVE <= py <= max(c[1], c[3]) + MOVE]
                        dd = min([segd(px, py, *c) for c in near] or [9e9])
                        if dd > 0.05:
                            bad += ln / (n + 1)
                        if dd > MOVE:
                            far += ln / (n + 1)
                    tot += ln
                if far > 0.05:
                    miss[net]["lines"].append({"entry": e, "layer": L, "pts": r[3], "w": r[4], "mm": round(tot, 2),
                                               "uncovered_mm": round(far, 2)}); nl += 1
                elif bad > 0.05:
                    mvl += 1
        nets = sorted(miss, key=lambda n: -(len(miss[n]["vias"]) + len(miss[n]["lines"])))
        print("== %s: %d planned rail rows; missing %d vias, %d line rows, on %d nets (moved under %.2f mm: %d vias, %d rows)" % (
            bpath, len(rows), nv, nl, len(nets), MOVE, mvv, mvl))
        for n in nets:
            mv, ml = miss[n]["vias"], miss[n]["lines"]
            print("  %-16s vias %3d  lines %3d (%.1f mm uncovered)  e.g. %s" % (
                n, len(mv), len(ml), sum(q["uncovered_mm"] for q in ml),
                "; ".join(["via (%.2f,%.2f) %s" % (q["at"][0], q["at"][1], q["entry"]) for q in mv[:2]] +
                          ["%s (%.2f,%.2f)-(%.2f,%.2f) w%.2f %s" % (q["layer"], q["pts"][0][0], q["pts"][0][1], q["pts"][-1][0],
                                                                    q["pts"][-1][1], q["w"], q["entry"]) for q in ml[:2]])))
        res[bpath] = {"rows": len(rows), "missing_vias": nv, "missing_lines": nl, "moved_vias": mvv, "moved_lines": mvl,
                      "nets": {n: miss[n] for n in nets}}
        rc = 1 if (nv or nl) else 0
    if out:
        json.dump(res, open(out, "w"), indent=1)
    print("rail_cover: %d missing planned rail items on the last board (%s)" % (
        res[boards[-1]]["missing_vias"] + res[boards[-1]]["missing_lines"], boards[-1]))
    sys.exit(rc)


if __name__ == "__main__":
    main()
