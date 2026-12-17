#!/usr/bin/env python3
"""gap_model.py laid|designed clock_paths|serdes_eye ARGS... -- (agent 23f, 2026-12-16; S6 ruling 4, the 20:20 ruling's
model as written: each stretch at its measured gap, against the same path at the designed gap with at most 1.5 mm
uncoupled at each leg end).

pair_skew counts a leg's copper as coupled where the partner runs parallel (within 5 deg) on the same layer at most
PAIR_GAP_MAX (0.20 mm) edge to edge, and clock_paths models the rest as the leg alone.  Here each piece's copper is
sampled every 0.05 mm and given its measured edge gap g to the partner (same layer, parallel within 5 deg, the foot of
the perpendicular on the partner's segment; none within 2.5 mm: alone).  A stretch at gap g counts as the share c(g)
of coupled copper, c from the 2D field solves in cgap.json (cgap.py: c = (Z_se - Z_odd(g)) / (Z_se - Z_odd(0.15)), the
piece's own layer and width; 1 at or under 0.20 mm as pair_skew counts it, 0 alone), so each piece's coupled_mm becomes
sum(ds * c(g)).  clock_paths keeps its own model of a piece's coupled and uncoupled shares (odd mode at the class's
designed Zdiff / the leg alone, each over its share of the length); for electrically short stretches a share c at the
designed odd mode and 1 - c alone gives about the line impedance at gap g (series L and shunt C add by length).

  laid      every sample at its measured gap
  designed  the same path at the designed gap: every sample more than 1.5 mm (along the copper) from its hop's ends (the
            pads: driver, series part, receiver) at c = 1, the 1.5 mm breakout budget at each end as laid

Nothing in sim/ is edited: pair_skew.couple is wrapped in this process only."""
import bisect
import json
import math
import os
import runpy
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "sim"))
import pair_skew as PS      # noqa: E402
import clock_paths as CP    # noqa: E402

MODE, TOOL = sys.argv[1], sys.argv[2]
assert MODE in ("laid", "designed") and TOOL in ("clock_paths", "serdes_eye")
BUDGET = 1.5
STEP = 0.05
FAR = 2.5
CG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cgap.json")))
CLASS = {"F.Cu": "F_x_In1", "B.Cu": "B_In4_x", "In2.Cu": "In2_In1_In3", "In3.Cu": "In3_In2_In4"}
STATS = {"mm": 0.0, "coupled_rule": 0.0, "coupled_eq": 0.0, "bins": {}}


def cfun(layer, w, g):
    if g <= PS.PAIR_GAP_MAX + 1e-9:
        return 1.0
    if g >= FAR or layer not in CLASS:
        return 0.0
    name = CLASS[layer] + ("_w15" if abs(w - 0.15) < 0.02 else "")
    d = CG[name]
    gs, cs = d["gap"], d["c"]
    i = min(max(bisect.bisect_left(gs, g), 1), len(gs) - 1)
    t = (g - gs[i - 1]) / (gs[i] - gs[i - 1])
    return max(0.0, min(1.0, cs[i - 1] + t * (cs[i] - cs[i - 1])))


def gap_at(p, layer, w, other):
    best = math.inf
    for c, d, w2 in other.get(layer, []):
        M = math.dist(c, d)
        if M < 1e-6:
            continue
        ux, uy = (d[0] - c[0]) / M, (d[1] - c[1]) / M
        s = (p[0] - c[0]) * ux + (p[1] - c[1]) * uy
        if s < -1e-6 or s > M + 1e-6:
            continue
        g = abs((p[0] - c[0]) * -uy + (p[1] - c[1]) * ux) - (w + w2) / 2
        best = min(best, g)
    return best


# (2026-12-17, the coordinator's ruling on row 7) GAP_CORNER (mm, default 0.35; 0 = the model as first written): a sample
# within GAP_CORNER of its segment's end that finds no parallel partner (pair_skew's 5 deg) takes the partner's nearest
# copper at any angle, if that is 0.25 mm or less -- at a mitred bend the inner leg's diagonal is shorter than the outer's,
# the perpendicular's foot falls off it, and the pair, coupled at 0.15-0.17 mm through the bend, was counted alone
# (optb3 lane 1: 1.40 / 1.58 mm of In2).  GAP_CLOSE="x0,y0,x1,y1;...": what-if boxes (clock_paths' frame) whose samples
# more than BUDGET from the hop's ends count as laid at the designed gap.
CORNER = float(os.environ.get("GAP_CORNER", "0.35"))
CLOSE = [tuple(float(v) for v in b.split(",")) for b in os.environ.get("GAP_CLOSE", "").split(";") if b]


def gap_at_any(p, layer, w, other):
    best = math.inf
    for c, d, w2 in other.get(layer, []):
        M = math.dist(c, d)
        if M < 1e-6:
            continue
        ux, uy = (d[0] - c[0]) / M, (d[1] - c[1]) / M
        s = max(0.0, min(M, (p[0] - c[0]) * ux + (p[1] - c[1]) * uy))
        best = min(best, math.dist(p, (c[0] + s * ux, c[1] + s * uy)) - (w + w2) / 2)
    return best


def samples(q, other):
    """[(ds, g, p)] along the piece: ds the length outside the pads, g the edge gap to a parallel partner segment, p the point."""
    out = []
    for a, b, lo in q.get("segs", []):
        L = math.dist(a, b)
        if L < 1e-6 or lo <= 0:
            continue
        n = max(1, int(math.ceil(L / STEP)))
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        par = {}
        for lay, segs in other.items():          # the partner's segments parallel to this one (pair_skew's 5 deg)
            par[lay] = [(c, d, w2) for c, d, w2 in segs if math.dist(c, d) > 1e-6 and
                        abs(ux * (d[0] - c[0]) + uy * (d[1] - c[1])) / math.dist(c, d) >= 0.996]
        for i in range(n):
            t = (i + 0.5) / n
            p = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
            g = gap_at(p, q["layer"], q["w_mm"], par)
            if CORNER and g == math.inf and min(t * L, (1 - t) * L) < CORNER:   # a bend's ends: the partner at any angle
                g2 = gap_at_any(p, q["layer"], q["w_mm"], other)
                if g2 <= 0.25:
                    g = g2
            out.append((lo / n, g, p))
    return out


_couple = PS.couple


def couple(hp, hn):
    _couple(hp, hn)                              # pair_skew's own coupled_mm first (kept for the stats)
    for mine, other in ((hp, hn), (hn, hp)):
        o = PS._segs(other)
        for h in mine:
            pcs = [q for q in h.get("pieces", []) if not q.get("via")]
            if not pcs:
                continue
            per = [samples(q, o) for q in pcs]
            total = sum(ds for sm in per for ds, _, _p in sm)
            s = 0.0
            for q, sm in zip(pcs, per):
                eq = 0.0
                for ds, g, pt in sm:
                    c = cfun(q["layer"], q["w_mm"], g)
                    mid = s + ds / 2
                    if MODE == "designed" and BUDGET < mid < total - BUDGET:
                        c = 1.0
                    if CLOSE and BUDGET < mid < total - BUDGET and any(b[0] <= pt[0] <= b[2] and b[1] <= pt[1] <= b[3] for b in CLOSE):
                        c = 1.0
                    eq += ds * c
                    s += ds
                    k = "<=0.20" if g <= 0.2 else "0.20-0.35" if g <= 0.35 else "0.35-0.6" if g <= 0.6 else "0.6-1.0" if g <= 1.0 else "1.0-2.5" if g < FAR else "alone"
                    STATS["bins"][k] = STATS["bins"].get(k, 0.0) + ds
                STATS["mm"] += q["len_mm"]
                STATS["coupled_rule"] += q.get("coupled_mm", 0.0)
                q["coupled_mm"] = round(min(q["len_mm"], eq), 4)
                STATS["coupled_eq"] += q["coupled_mm"]


PS.couple = couple
sys.argv = [os.path.join(ROOT, "sim", TOOL + ".py")] + sys.argv[3:]
try:
    if TOOL == "clock_paths":
        CP.main()
    else:
        runpy.run_path(sys.argv[0], run_name="__main__")
finally:
    print("gap_model %s %s: %.1f mm of pair copper walked; coupled by pair_skew's rule %.1f mm, as modelled %.1f mm; "
          "samples by gap (mm, both legs): %s" % (MODE, TOOL, STATS["mm"], STATS["coupled_rule"], STATS["coupled_eq"],
                                                  {k: round(v, 1) for k, v in sorted(STATS["bins"].items())}), flush=True)
