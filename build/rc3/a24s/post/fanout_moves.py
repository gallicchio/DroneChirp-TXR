#!/usr/bin/env python3
"""fanout_moves.py BOARD_A BOARD_B [--move MM] [--refs PREFIXES] -- (pod agent 24, 2026-12-15; the coordinator: Y7 is meant
to move no pad GND fan-out) each passive's GND pad and the ground via its fan-out reaches (a via in the pad, or one at
the end of a GND track chain from it, at most 4 hops / 4 mm, through any other GND pad met: a TIED pad, listed but not counted), on two pi extracts (frame plan + 25): A the
reference (pp9's pairs board), B the board under test (fr5's planned board).  Reports every pad whose fan-out via moved
more than MOVE (default 0.3 mm), and every pad with a fan-out on A and none on B (left for the router), decoupling caps
on the low-noise rails (+3V3_PLL, +3V3_RF, +2V5_CML, ISNS_*) marked.  Exit 1 if any."""
import json, math, sys
from collections import defaultdict

O = 25.0
LOWN = ("+3V3_PLL", "+3V3_RF", "+2V5_CML", "ISNS_")


def inside(px, py, poly, m=0.02):
    """In the pad's polygon, or within m of its outline (not its bounding box: an L-shaped or ring pad's box spans
    copper it does not have)."""
    xs = [q[0] for q in poly]; ys = [q[1] for q in poly]
    if not (min(xs) - m <= px <= max(xs) + m and min(ys) - m <= py <= max(ys) + m):
        return False
    n, c = len(poly), False
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
        if (y0 > py) != (y1 > py) and px < x0 + (py - y0) * (x1 - x0) / (y1 - y0):
            c = not c
        dx, dy = x1 - x0, y1 - y0
        t = max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / (dx * dx + dy * dy))) if (dx or dy) else 0.0
        if math.hypot(px - x0 - t * dx, py - y0 - t * dy) <= m:
            return True
    return c


def fanouts(B, prefixes):
    """{pad: (fan-out via or None, its other nets, centre, the GND pads passed on the way)}: a breadth-first walk from the
    pad along GND tracks (at most 4 hops, 4 mm of track), passing through any other GND pad met (a planned tie to a
    neighbour's ground pin, then that pin's own via or exposed pad), to the first GND via (of several at the same depth: the
    one nearest the pad, then the lower (x, y); 2026-12-17)."""
    G = lambda n: n.split("/")[-1] == "GND"
    gt = [t for t in B["tracks"] if G(t[0])]
    gv = [(v[1] - O, v[2] - O) for v in B["vias"] if G(v[0])]
    gpads = [p for p in B["pads"] if G(p["net"])]
    polys = [((p["ref"], p["num"]), [(q[0] - O, q[1] - O) for q in p["poly"]]) for p in gpads]
    ends = defaultdict(list)
    for t in gt:
        a, b = (round(t[2] - O, 3), round(t[3] - O, 3)), (round(t[4] - O, 3), round(t[5] - O, 3))
        ends[a].append(b); ends[b].append(a)
    pts = list(ends)
    refnets = defaultdict(set)
    for p in B["pads"]:
        refnets[p["ref"]].add(p["net"].split("/")[-1])

    def in_pad(key_poly):
        poly = key_poly[1]
        v = [q for q in gv if inside(q[0], q[1], poly)]
        e = [q for q in pts if inside(q[0], q[1], poly)]
        return v, e

    out = {}
    for p in gpads:
        if not p["ref"].startswith(prefixes):
            continue
        me = ((p["ref"], p["num"]), [(q[0] - O, q[1] - O) for q in p["poly"]])
        c0 = (p["x"] - O, p["y"] - O)
        # (pod agent 24, 2026-12-17 14:1x; the coordinator: another order dependency) the walk goes level by level and, of
        # the vias met at the same depth, takes the one nearest the pad, then the lower (x, y): before, the first met in
        # the extract's track order (file order), so two vias one hop apart from a fork swapped from board to board
        pick = lambda cands: min(cands, key=lambda c: (round(math.hypot(c[0][0] - c0[0], c[0][1] - c0[1]), 4),
                                                        round(c[0][0], 4), round(c[0][1], 4), len(c[1]), c[1]))
        v, starts = in_pad(me)
        found, via_pads = pick([(w, []) for w in v]) if v else (None, [])
        seen = set(starts); front = [(s0, 0.0, 0, []) for s0 in starts]; seenpad = {me[0]}
        while front and found is None:
            nxt, cands = [], []
            for (pt, d, k, pads) in front:
                for q in ends[pt]:
                    if q in seen:
                        continue
                    dd = d + math.hypot(q[0] - pt[0], q[1] - pt[1])
                    if dd > 4.0 or k >= 4:
                        continue
                    seen.add(q)
                    hit = [w for w in gv if math.hypot(w[0] - q[0], w[1] - q[1]) < 0.05]
                    if hit:
                        cands += [(w, pads) for w in hit]
                        continue
                    nxt.append((q, dd, k + 1, pads))
                    for kp in polys:                       # a GND pad met: its vias, and its other track ends
                        if kp[0] not in seenpad and inside(q[0], q[1], kp[1]):
                            seenpad.add(kp[0])
                            v2, e2 = in_pad(kp)
                            if v2:
                                cands += [(w, pads + ["%s.%s" % kp[0]]) for w in v2]
                                continue
                            for e in e2:
                                if e not in seen:
                                    seen.add(e); nxt.append((e, dd, k + 1, pads + ["%s.%s" % kp[0]]))
            if cands:
                found, via_pads = pick(cands)
            front = nxt
        other = sorted(refnets[p["ref"]] - {"GND"})
        out["%s.%s" % me[0]] = (found, other, (p["x"] - O, p["y"] - O), via_pads)
    return out


def main():
    a = sys.argv[1:]
    move = 0.3
    pre = ("C", "R", "L", "D", "FB")
    if "--move" in a:
        i = a.index("--move"); move = float(a[i + 1]); del a[i:i + 2]
    if "--refs" in a:
        i = a.index("--refs"); pre = tuple(a[i + 1].split(",")); del a[i:i + 2]
    A = fanouts(json.load(open(a[0])), pre)
    B = fanouts(json.load(open(a[1])), pre)
    moved, lost, n = [], [], 0
    tied, placed = [], []
    for k, (va, nets, xy, pa) in sorted(A.items()):
        if va is None or k not in B:
            continue
        n += 1
        vb, pb = B[k][0], B[k][3]
        low = any(x.startswith(LOWN) for x in nets)
        if math.hypot(xy[0] - B[k][2][0], xy[1] - B[k][2][1]) > 0.05:      # the part itself placed elsewhere
            placed.append((k, xy, B[k][2]))
            continue
        if vb is None:
            lost.append((k, nets, va, low))
        elif math.hypot(va[0] - vb[0], va[1] - vb[1]) <= move:
            pass
        elif pa and pa == pb:                      # tied through the same ground pads on both (an exposed pad's vias)
            pass
        elif pb:                                   # its own via gone, the pad tied through a neighbour's ground pad
            tied.append((k, nets, va, vb, pb))
        else:
            moved.append((k, nets, va, vb, math.hypot(va[0] - vb[0], va[1] - vb[1]), low))
    print("fanout_moves: %s -> %s: %d passive GND pads with a fan-out via on A" % (a[0], a[1], n))
    for k, nets, va, vb, d, low in moved:
        print("  MOVED %-9s %-28s (%.2f,%.2f) -> (%.2f,%.2f) %.2f mm%s" % (k, ",".join(nets), va[0], va[1], vb[0], vb[1], d,
                                                                         "  LOW-NOISE RAIL" if low else ""))
    for k, nets, va, low in lost:
        print("  NONE  %-9s %-28s had (%.2f,%.2f); no ground via on B (left for the router)%s" % (
            k, ",".join(nets), va[0], va[1], "  LOW-NOISE RAIL" if low else ""))
    for k, a_, b_ in placed:
        print("  PLACED %-9s the part sits elsewhere on B: (%.2f,%.2f) -> (%.2f,%.2f) (not counted)" % (k, a_[0], a_[1], b_[0], b_[1]))
    for k, nets, va, vb, pb in tied:
        print("  TIED  %-9s %-28s had (%.2f,%.2f); on B tied through %s to the via at (%.2f,%.2f) (a planned tie: not counted)" % (
            k, ",".join(nets), va[0], va[1], " -> ".join(pb), vb[0], vb[1]))
    print("fanout_moves: %d moved > %.2f mm, %d left without a fan-out via (%d on low-noise rails)" % (
        len(moved), move, len(lost), sum(1 for m in moved if m[-1]) + sum(1 for l in lost if l[-1])))
    sys.exit(1 if (moved or lost) else 0)


if __name__ == "__main__":
    main()
