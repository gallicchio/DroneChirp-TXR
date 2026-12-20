#!/usr/bin/env python3
"""lanepre.py LAID.tsv LANE.json [--upto PASS] [--skip-own-in2] (E16 v11b, pod agent 24, 2026-12-19; system python, reads
only): a fixed path lane against what stands at the lanes stage: the code copper a dev run laid before it (the run's
local_plan_laid.tsv rows up to, not including, the first row of PASS, default clu_lines: the first pass after the power
stage; revb_copper, pin_vias, wall_escapes, the ties, fences, rf stubs, pair_lines_by_plan, the paddle vias come before
the lanes).  Per lane piece: every other net's pre-lane track on its layer and via (any layer) closer than CLEAR (0.16) edge
to edge; per lane via the same on every layer.  --skip-own-in2: the lane's own nets' pre-lane In2 tracks are listed apart
(they are what the lane replaces: revb_copper's Q2 In2 start).  Board frame (KiCad - (30, 97))."""
import sys, json, math, re
tsv, lane_p = sys.argv[1], sys.argv[2]
upto = sys.argv[sys.argv.index("--upto") + 1] if "--upto" in sys.argv else "clu_lines"
CLEAR = 0.16
lane = json.load(open(lane_p))
lane = lane["lanes"][0] if "lanes" in lane else lane
short = lambda n: n.split("/")[-1]
own = {short(n) for n in (lane.get("pair") or [lane.get("net")])}


def pseg(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def sseg(a, c, p, q):
    def s(o, x, y):
        return (x[0] - o[0]) * (y[1] - o[1]) - (x[1] - o[1]) * (y[0] - o[0])
    if s(a, c, p) * s(a, c, q) < 0 and s(p, q, a) * s(p, q, c) < 0:
        return 0.0
    return min(pseg(a, p, q), pseg(c, p, q), pseg(p, a, c), pseg(q, a, c))


items, ownin2 = [], []
for r in open(tsv).read().splitlines()[1:]:
    p, what, net, where = r.split("\t")
    if p.replace(" (clipped)", "") == upto:
        break
    pts = [(float(a) - 30, float(b) - 97) for a, b in re.findall(r"\(([-\d.]+), ([-\d.]+)\)", where)]
    if what == "via":
        d = float(re.search(r" d ([\d.]+)", where).group(1))
        it = (short(net), "all", pts[0], pts[0], d / 2, "via", p)
    else:
        w = float(re.search(r" w ([\d.]+)", where).group(1))
        L = where.split()[-1]
        it = (short(net), L, pts[0], pts[1], w / 2, "track", p)
    if it[0] in own:
        if it[1] == "In2.Cu":
            ownin2.append(it)
        continue
    items.append(it)
hits = {}
for n, L, pts, w in lane["path"]["tracks"]:
    for a, c in zip(pts, pts[1:]):
        for m, L2, p, q, h, kind, ps in items:
            if L2 != "all" and L2 != L:
                continue
            d = sseg(tuple(a), tuple(c), p, q) - w / 2 - h
            if d < CLEAR:
                k = (m, kind, p, q, ps)
                if k not in hits or d < hits[k][0]:
                    hits[k] = (d, "%s %s (%.2f, %.2f)-(%.2f, %.2f)" % (short(n)[-4:], L, a[0], a[1], c[0], c[1]))
for n, x, y, sz, dr in lane["path"]["vias"]:
    for m, L2, p, q, h, kind, ps in items:
        d = sseg((x, y), (x, y), p, q) - sz / 2 - h
        if d < CLEAR:
            k = (m, kind, p, q, ps)
            if k not in hits or d < hits[k][0]:
                hits[k] = (d, "%s via (%.2f, %.2f)" % (short(n)[-4:], x, y))
print("%s against %s's pre-lane copper (rows before %s): %d pre-lane items of other nets, %d in the way" % (
    lane["name"], tsv, upto, len(items), len(hits)))
for (m, kind, p, q, ps), (d, at) in sorted(hits.items(), key=lambda kv: kv[1][0]):
    g = "(%.2f, %.2f)" % p if kind == "via" else "(%.2f, %.2f)-(%.2f, %.2f)" % (p[0], p[1], q[0], q[1])
    print("  %-14s %-5s %-28s by %-18s %.3f mm (lane %s)" % (m[:14], kind, g, ps[:18], d, at))
if ownin2:
    print("  the lane's own nets' pre-lane In2 copper (replaced by the lane, or left as stubs): " + "; ".join(
        "%s (%.2f, %.2f)-(%.2f, %.2f) by %s" % (m, p[0], p[1], q[0], q[1], ps) for m, L2, p, q, h, kind, ps in ownin2))
sys.exit(1 if hits else 0)
