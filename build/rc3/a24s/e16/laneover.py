#!/usr/bin/env python3
"""laneover.py BOARD IN4_PLAN LANES_JSON [LOG] (E16, pod agent 24, 2026-12-19; the coordinator's item for every test
report): which In4 pours (the In4 plan's polygons named) lie over which In5 lanes.  railplan.lane_guard_after keeps the In4 cells within
LANE_GAP (0.5 mm) of each fast lane's In5 track (lanes.json "pair" nets, carve mode) for GND, and counts the cells already
a rail's pour ("already a rail's pour"); this names the polygon each such cell lies in.  Cells: the router's 0.1 mm grid
(board frame = KiCad - (30, 97)), a cell counted once per (polygon, lane net).  With LOG, the build's LANE GUARD lines are
printed too.  Exit 2 if the board has no In5 lane track."""
import json, math, re, sys

PITCH, GAP, OX, OY = 0.1, 0.5, 30.0, 97.0


def pip(x, y, pts):
    ins, n = False, len(pts)
    for i in range(n):
        (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % n]
        if (ya > y) != (yb > y) and x < xa + (y - ya) * (xb - xa) / (yb - ya):
            ins = not ins
    return ins


def seg_d(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = dx * dx + dy * dy
    t = 0.0 if n == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    board, plan, lanes = sys.argv[1:4]
    fast = {n for l in json.load(open(lanes)).get("lanes", []) for n in l.get("pair", [])}
    short = lambda n: n.split("/")[-1]
    fs = {short(n) for n in fast}
    txt = open(board, encoding="utf-8").read()
    segs = []
    for m in re.finditer(r'\t\(segment\s*\(start ([-0-9.]+) ([-0-9.]+)\)\s*\(end ([-0-9.]+) ([-0-9.]+)\)\s*'
                         r'\(width ([-0-9.]+)\)\s*\(layer "In5\.Cu"\)\s*\(net "([^"]*)"\)', txt):
        x0, y0, x1, y1, w, net = m.groups()
        if short(net) in fs:
            segs.append((short(net), (float(x0) - OX, float(y0) - OY), (float(x1) - OX, float(y1) - OY), float(w)))
    if not segs:
        print("no In5 lane track on the board")
        return 2
    plan_p = [(p["name"], p["rail"], [tuple(q) for q in p["pts"]]) for p in json.load(open(plan))["polys"]]
    # every In4 copper pour on the board but GND (a rule area has a keepout block): named by the plan polygon whose
    # first point it starts at, else by its zone name
    polys = []
    for z in re.findall(r'\t\(zone\n.*?\n\t\)\n', txt, re.S):
        if '(layer "In4.Cu")' not in z or "(keepout" in z:
            continue
        net = re.search(r'\(net "([^"]*)"\)', z)
        net = net.group(1) if net else ""
        if net in ("", "GND"):
            continue
        nm = re.search(r'\(name "([^"]*)"\)', z)
        poly = re.search(r'\t\t\(polygon\s*\(pts(.*?)\)\s*\)', z, re.S)
        if not poly:
            continue
        pts = [(float(x) - OX, float(y) - OY) for x, y in re.findall(r'\(xy ([-0-9.]+) ([-0-9.]+)\)', poly.group(1))]
        name = nm.group(1) if nm else "-"
        for pn, rail, pp in plan_p:
            if rail == net and pp and abs(pp[0][0] - pts[0][0]) < 2e-3 and abs(pp[0][1] - pts[0][1]) < 2e-3:
                name = "%s [%s]" % (pn, name)
        polys.append((name, net, pts))
    cells = {}
    for net, a, b, w in segs:
        r = w / 2 + GAP
        i0, i1 = int(math.floor((min(a[0], b[0]) - r) / PITCH)), int(math.ceil((max(a[0], b[0]) + r) / PITCH))
        j0, j1 = int(math.floor((min(a[1], b[1]) - r) / PITCH)), int(math.ceil((max(a[1], b[1]) + r) / PITCH))
        s = cells.setdefault(net, set())
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                if seg_d((i * PITCH, j * PITCH), a, b) <= r:
                    s.add((i, j))
    print("board %s: %d In5 lane tracks of %d fast lane nets; %d In4 pours other than GND (In4 plan %s: %d named)" % (
        board, len(segs), len(cells), len(polys), plan, sum(1 for p in polys if "[" in p[0])))
    tot, rows = 0, []
    for name, rail, pts in polys:
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        for net in sorted(cells):
            n = sum(1 for i, j in cells[net] if min(xs) <= i * PITCH <= max(xs) and min(ys) <= j * PITCH <= max(ys)
                    and pip(i * PITCH, j * PITCH, pts))
            if n:
                rows.append((name, rail, net, n))
                tot += n
    for name, rail, net, n in rows:
        print("  %-34s %-10s over lane %-22s %5d cells (%.2f mm2)" % (name, rail, net, n, n * PITCH * PITCH))
    by = {}
    for name, rail, net, n in rows:
        by[name] = by.get(name, 0) + n
    print("by polygon: %s; total %d cells" % (" ".join("%s:%d" % kv for kv in sorted(by.items())), tot))
    if len(sys.argv) > 4:
        for l in open(sys.argv[4], errors="replace"):
            if "LANE GUARD" in l:
                print("log: " + l.strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
