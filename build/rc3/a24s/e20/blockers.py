#!/usr/bin/env python3
"""blockers.py DUMP.json BOARD [MODE] (E20, ECP5 layout agent 25, 2026-12-19; KiCad python): for every exposed pad MODE
(default four=1 same=1) leaves under four (U201 / U301 and the bucks aside), each grid point ep_vias found no via for,
and what bans its nine tries on BOARD (e13i's plan): another net's pad within the via-to-pad distance (0.225 + 0.16 mm
from its copper), a GND pad there (the E20 exemption's), and a hole within the hole ban (drill / 2 + 0.125 + 0.25 mm:
through-hole pads, and the vias that stood before the paddle vias, i.e. not ep_vias' in MODE and not ones laid later -
those are listed apart, as 'later?')."""
import sys, json, math
import pcbnew
OX, OY = 30.0, 97.0
d = json.load(open(sys.argv[1])); b = pcbnew.LoadBoard(sys.argv[2])
mode = sys.argv[3] if len(sys.argv) > 3 else "four=1 same=1"
mm = lambda v: (pcbnew.ToMM(v.x), pcbnew.ToMM(v.y))
TRIES = ((0, 0), (0.1, 0), (-0.1, 0), (0, 0.1), (0, -0.1), (0.15, 0.15), (-0.15, 0.15), (0.15, -0.15), (-0.15, -0.15))
placed = [(x + OX, y + OY) for x, y, *_ in d["modes"][mode]]
base = {(round(x + OX, 3), round(y + OY, 3)) for x, y, *_ in d["modes"]["four=0 same=0"]}
pads = [(fp, p) for fp in b.GetFootprints() for p in fp.Pads()]
vias = [v for v in b.GetTracks() if v.GetClass() == "PCB_VIA"]
def grid(hw, hh, four=True, pitch=0.8, inset=0.45):
    nx = max(1, int((2 * hw - 2 * inset) / pitch) + 1); ny = max(1, int((2 * hh - 2 * inset) / pitch) + 1)
    px = py = pitch
    if four and nx * ny < 4:
        for p_ in (0.8, 0.75, 0.7, 0.65, 0.6, 0.55):
            for ax, ay in ((2, 2), (1, 4), (4, 1), (2, 3), (3, 2)):
                if (ax - 1) * p_ + 0.45 + 0.1 <= 2 * hw + 1e-9 and (ay - 1) * p_ + 0.45 + 0.1 <= 2 * hh + 1e-9:
                    return ax, ay, p_, p_
    return nx, ny, px, py
cnt = {}
for ref, sh in d["eps"]:
    cnt[ref] = cnt.get(ref, 0) + 1
for ref, (cx, cy, hw, hh, ang) in d["eps"]:
    if ref in ("U201", "U301", "U1303", "U1313"):
        continue
    cx += OX; cy += OY
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    def inside(x, y):
        ux, uy = (x - cx) * ca + (y - cy) * sa, -(x - cx) * sa + (y - cy) * ca
        return abs(ux) <= hw + 1e-3 and abs(uy) <= hh + 1e-3
    mine = [q for q in placed if inside(*q)]
    if len(mine) >= 4 or len(mine) >= grid(hw, hh, False)[0] * grid(hw, hh, False)[1] >= 4:
        continue
    nx, ny, px, py = grid(hw, hh)
    key = ref if cnt[ref] == 1 else "%s/(%.2f,%.2f)" % (ref, cx, cy)
    print("%s: %d of %d (%dx%d at %.2f) in its %.2f x %.2f paddle" % (key, len(mine), nx * ny, nx, ny, px, 2 * hw, 2 * hh))
    for i in range(nx):
        for j in range(ny):
            ux, uy = -(nx - 1) * px / 2 + i * px, -(ny - 1) * py / 2 + j * py
            pts = []
            for ex, ey in TRIES:
                vx, vy = ux + ex, uy + ey
                if abs(vx) + 0.225 + 0.05 > hw + 1e-9 or abs(vy) + 0.225 + 0.05 > hh + 1e-9:
                    continue
                pts.append((cx + vx * ca - vy * sa, cy + vx * sa + vy * ca))
            if any(math.hypot(q[0] - x, q[1] - y) < 0.16 for q in mine for x, y in pts):
                continue
            why = {}
            for x, y in pts:
                V = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
                for fp, p in pads:
                    q = mm(p.GetPosition())
                    if math.hypot(q[0] - x, q[1] - y) > 4 or (fp.GetReference() == ref and inside(*q) and p.GetNetname() == "GND"):
                        continue
                    nm = "%s.%s" % (fp.GetReference(), p.GetNumber() or "-")
                    if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                        dr = pcbnew.ToMM(min(p.GetDrillSize().x, p.GetDrillSize().y))
                        if math.hypot(q[0] - x, q[1] - y) < dr / 2 + 0.125 + 0.25:
                            why.setdefault("hole " + nm, 0); why["hole " + nm] += 1
                    for L in p.GetLayerSet().CuStack():
                        if p.GetEffectiveShape(L).Collide(pcbnew.SHAPE_CIRCLE(V, pcbnew.FromMM(0.225)), pcbnew.FromMM(0.16)):
                            k = ("GND pad " if p.GetNetname() == "GND" else "pad ") + nm + ("" if p.GetNetname() == "GND" else " " + p.GetNetname().split("/")[-1])
                            why.setdefault(k, 0); why[k] += 1
                            break
                for v in vias:
                    q = mm(v.GetPosition())
                    if math.hypot(q[0] - x, q[1] - y) < pcbnew.ToMM(v.GetDrillValue()) / 2 + 0.125 + 0.25:
                        rq = (round(q[0] - 0, 3), round(q[1], 3))
                        if any(math.hypot(q[0] - a, q[1] - c) < 1e-3 for a, c in mine):
                            continue
                        tag = "as-built paddle via " if rq in base else ""
                        k = "%svia %s (%.2f, %.2f)" % (tag, v.GetNetname().split("/")[-1], q[0], q[1])
                        why.setdefault(k, 0); why[k] += 1
            print("   point (%.2f, %.2f), %d tries: %s" % (cx + ux * ca - uy * sa, cy + ux * sa + uy * ca, len(pts),
                  "; ".join("%s x%d" % kv for kv in sorted(why.items(), key=lambda kv: -kv[1])) or "nothing on the board (a ban from a stage's band?)"))
