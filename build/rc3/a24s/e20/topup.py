#!/usr/bin/env python3
"""topup.py BOARD [LEVEL] (E20, ECP5 layout agent 25, 2026-12-19; KiCad python): how many of the missing paddle vias a
last pass could add to a finished board with every piece of copper held (no re-lay): per exposed pad under its target
(the four rule; U201 / U301 one; the grid where it is larger), GND vias 0.45 / 0.25 inside the pad (0.05 mm in from its
edge), greedily from the pad's centre outwards on a 0.05 mm grid, each:
  - another net's track or via copper: LEVEL router (default): 0.225 + 0.16 mm from its edge on every routing layer (the
    router's own via class), or drc: 0.225 + 0.15 on F / B (the via's pads) and 0.125 + 0.20 (hole clearance) inside;
  - another net's pad (any layer): 0.225 + 0.16 (router) / 0.15 (drc) from its copper; a GND pad does not count (E20);
  - any hole (vias, plated and bare holes, the ones it adds): 0.25 mm drill to drill (and the router's 0.5 mm ban,
    centre to centre, between vias);
  - no rule area forbidding vias holds it.
Prints per pad: had, target, added, and the total."""
import sys, math
import pcbnew
LEVEL = sys.argv[2] if len(sys.argv) > 2 else "router"
KEEP = ("U201", "U301")
VR, DR = 0.225, 0.125
b = pcbnew.LoadBoard(sys.argv[1])
mm = lambda v: (pcbnew.ToMM(v.x), pcbnew.ToMM(v.y))
FB = (b.GetLayerID("F.Cu"), b.GetLayerID("B.Cu"))
RL = [b.GetLayerID(n) for n in ("F.Cu", "In2.Cu", "B.Cu", "In5.Cu", "In4.Cu")]
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from epaudit import target
tracks = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]
vias = [v for v in b.GetTracks() if v.GetClass() == "PCB_VIA"]
pads = [(fp, p) for fp in b.GetFootprints() for p in fp.Pads()]
holes = [(mm(v.GetPosition()), pcbnew.ToMM(v.GetDrillValue()) / 2, True) for v in vias] + \
        [(mm(p.GetPosition()), pcbnew.ToMM(min(p.GetDrillSize().x, p.GetDrillSize().y)) / 2, False) for fp, p in pads
         if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)]
rules = [z for z in list(b.Zones()) + [z for fp in b.GetFootprints() for z in fp.Zones()]
         if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
def seg_d(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
def ok(x, y, added, near):
    trs, vs, ps, hs = near
    for t, L, a, c, w in trs:
        need = VR + 0.16 if LEVEL == "router" else (VR + 0.15 if L in FB else DR + 0.20)
        if seg_d((x, y), a, c) - w < need:
            return False
    for q, r in vs:
        if math.hypot(q[0] - x, q[1] - y) - r < VR + (0.16 if LEVEL == "router" else 0.15):
            return False
    V = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
    for p in ps:
        for L in p.GetLayerSet().CuStack():
            if p.GetEffectiveShape(L).Collide(pcbnew.SHAPE_CIRCLE(V, pcbnew.FromMM(VR)), pcbnew.FromMM(0.16 if LEVEL == "router" else 0.15)):
                return False
    for q, r, isvia in hs:
        dd = math.hypot(q[0] - x, q[1] - y)
        if dd - r - DR < 0.25 or (isvia and LEVEL == "router" and dd < r + DR + 0.25 + 0.125):
            return False
    for q in added:
        if math.hypot(q[0] - x, q[1] - y) < 0.5:
            return False
    for z in rules:
        if z.GetBoundingBox().Contains(V) and z.Outline().Contains(V):
            return False
    return True
tot_need = tot_add = 0
rows = []
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or p.GetNetname() != "GND":
            continue
        sz = p.GetSize(pcbnew.F_Cu); w, h = pcbnew.ToMM(sz.x), pcbnew.ToMM(sz.y)
        if min(w, h) < 1.5 or p.GetShape(pcbnew.F_Cu) not in (pcbnew.PAD_SHAPE_RECTANGLE, pcbnew.PAD_SHAPE_ROUNDRECT):
            continue
        ref = fp.GetReference()
        t, how = target(ref, str(fp.GetFPID().GetLibItemName()), w / 2, h / 2)
        rule = 1 if ref in KEEP else min(4, t)
        have = sum(1 for v in vias if v.GetNetname() == "GND" and p.HitTest(v.GetPosition(), 0)) + \
               sum(1 for f2, q in pads if q is not p and f2 is fp and q.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
                   and q.GetNetname() == "GND" and p.HitTest(q.GetPosition(), 0))
        if have >= rule:
            continue
        cx, cy = mm(p.GetPosition()); R_ = math.hypot(w, h) / 2 + 1.0
        near = ([(t_, t_.GetLayer(), mm(t_.GetStart()), mm(t_.GetEnd()), pcbnew.ToMM(t_.GetWidth()) / 2) for t_ in tracks
                 if t_.GetNetname() != "GND" and (LEVEL != "router" or t_.GetLayer() in RL)
                 and seg_d((cx, cy), mm(t_.GetStart()), mm(t_.GetEnd())) < R_],
                [(mm(v.GetPosition()), pcbnew.ToMM(v.GetWidth(pcbnew.F_Cu)) / 2) for v in vias if v.GetNetname() != "GND"
                 and math.hypot(*(mm(v.GetPosition())[i] - (cx, cy)[i] for i in (0, 1))) < R_],
                [q for f2, q in pads if q.GetNetname() != "GND" and math.hypot(*(mm(q.GetPosition())[i] - (cx, cy)[i] for i in (0, 1))) < R_ + 2],
                [hh for hh in holes if math.hypot(hh[0][0] - cx, hh[0][1] - cy) < R_])
        cands = []
        n = int(max(w, h) / 0.05) + 2
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                x, y = cx + i * 0.05, cy + j * 0.05
                V = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
                if not p.GetEffectiveShape(pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu).Collide(
                        pcbnew.SHAPE_CIRCLE(V, 1), 0):
                    continue
                # wholly inside, 0.05 mm in: the four compass points and diagonals of the via's ring + 0.05
                rr = VR + 0.05
                if not all(p.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(x + rr * math.cos(a)), pcbnew.FromMM(y + rr * math.sin(a))), 0)
                           for a in [k * math.pi / 4 for k in range(8)]):
                    continue
                cands.append((math.hypot(i, j), x, y))
        cands.sort()
        added = []
        hs0 = near[3]
        for _, x, y in cands:
            if have + len(added) >= rule:
                break
            if ok(x, y, added, near):
                added.append((x, y))
        tot_need += rule - have; tot_add += len(added)
        rows.append((ref, p.GetNumber(), cx, cy, have, rule, len(added), added))
for ref, num, cx, cy, have, rule, n, added in sorted(rows):
    print("  %-7s %-3s (%.2f, %.2f) had %d, rule %d, a last pass adds %d%s" % (ref, num, cx, cy, have, rule, n,
          (": " + " ".join("(%.2f, %.2f)" % q for q in added)) if added else ""))
print("level %s: %d pads under the rule, %d vias missing, a last pass with the copper held adds %d (%d pads reach the rule)" % (
    LEVEL, len(rows), tot_need, tot_add, sum(1 for r in rows if r[4] + r[6] >= r[5])))
