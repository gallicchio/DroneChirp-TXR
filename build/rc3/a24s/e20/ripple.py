#!/usr/bin/env python3
"""ripple.py DUMP.json BOARD [MODE] (E20, ECP5 layout agent 25, 2026-12-19; KiCad python, e20/tree/gen on sys.path):
the paddle vias routes._e20_dump found on the plan's state at ep_vias, against BOARD's finished copper (e13i's plan).

1. calibration: mode "four=0 same=0" (as built) against BOARD's vias in the exposed pads: must be the same set.
2. per exposed pad, MODE's vias (default four=1 same=1) that BOARD lacks, each with what it would meet on BOARD:
   - other nets' copper (tracks, vias, pads; not pours) within the router's via clearance (0.225 + 0.16 mm from the
     item's edge) on a routing layer (F, In2, B, In5, In4), or on any layer for a pad;
   - holes within the hole-to-hole rule (0.25 mm between drills), any net;
   - pads whose copper holds the new via's centre (a GND pad other than the exposed pad: a via in its own net's pad);
   - planned lanes (gen/lanes.json) among the nets met.
3. per exposed pad, the E16 box it would need: the pad's bounding box grown by 0.5 mm, merged with the met items' boxes;
   the nets with copper in that box on BOARD (what a local re-plan would hold, cut or re-lay)."""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "tree", "gen"))
import pcbnew
OX, OY = 30.0, 97.0
dump = json.load(open(sys.argv[1])); board = sys.argv[2]
mode = sys.argv[3] if len(sys.argv) > 3 else "four=1 same=1"
b = pcbnew.LoadBoard(board)
mm = lambda v: (pcbnew.ToMM(v.x), pcbnew.ToMM(v.y))
RL = [b.GetLayerID(n) for n in ("F.Cu", "In2.Cu", "B.Cu", "In5.Cu", "In4.Cu")]
lanes = json.load(open(os.path.join(HERE, "tree", "gen", "lanes.json")))
lane_nets = {n.split("/")[-1]: l["name"] for l in lanes["lanes"] for n in (l.get("pair") or [l.get("net")]) if n}
cnt = {}
for ref, sh in dump["eps"]:
    cnt[ref] = cnt.get(ref, 0) + 1
eps, seen = {}, {}
for ref, sh in dump["eps"]:                            # key -> [cx, cy, hw, hh, ang] (board frame); a part with more
    seen[ref] = seen.get(ref, 0) + 1                   # than one (FL2401's three pads) is keyed ref/(x, y)
    eps[ref if cnt[ref] == 1 else "%s/(%.2f,%.2f)" % (ref, sh[0] + OX, sh[1] + OY)] = sh
def in_ep(ref, x, y, m=0.0):
    cx, cy, hw, hh, ang = eps[ref]
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    dx, dy = x - cx, y - cy
    ux, uy = dx * ca + dy * sa, -dx * sa + dy * ca
    return abs(ux) <= hw + m and abs(uy) <= hh + m
def owner(x, y):
    for ref in eps:
        if in_ep(ref, x, y, 1e-3):
            return ref
    return None
# BOARD's vias in exposed pads (board frame)
allvias = [v for v in b.GetTracks() if v.GetClass() == "PCB_VIA"]
built = {}
for v in allvias:
    x, y = mm(v.GetPosition()); x -= OX; y -= OY
    r = owner(x, y)
    if r is not None and v.GetNetname() == "GND":
        built.setdefault(r, []).append((round(x, 3), round(y, 3)))
modes = {k: {} for k in dump["modes"]}
for k, vs in dump["modes"].items():
    for x, y, nv, *_ in vs:
        modes[k].setdefault(owner(x, y), []).append((round(x, 3), round(y, 3), nv))
cal = modes["four=0 same=0"]
# ep_vias' own as built must all be on the board; the board's others in the paddles are buck_ep_vias' (made before
# ep_vias, in no mode) and later stages' vias that happen to stand in a paddle: both kept as they are
bad = [r for r in cal if not set((x, y) for x, y, _ in cal[r]) <= set(built.get(r, []))]
other = {r: [q for q in built[r] if q not in {(x, y) for x, y, _ in cal.get(r, [])}] for r in built}
other = {r: v for r, v in other.items() if v}
print("calibration (four=0 same=0, ep_vias' own on e13i's state): %d paddles; %d of ep_vias' %d vias on the board, "
      "%d paddles differ%s" % (len(set(cal) | set(built)), sum(len(v) for v in cal.values()) - sum(1 for r in bad for _ in cal[r]),
                               sum(len(v) for v in cal.values()), len(bad), (": " + " ".join(sorted(bad))) if bad else ""))
print("   the board's other vias in paddles (kept): %s" % "; ".join("%s %d" % (r, len(v)) for r, v in sorted(other.items())))
# BOARD's items for the conflict tests
tracks = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]
pads = [p for fp in b.GetFootprints() for p in fp.Pads()]
holes = [(mm(v.GetPosition()), pcbnew.ToMM(v.GetDrillValue()), v) for v in allvias] + \
        [(mm(p.GetPosition()), pcbnew.ToMM(min(p.GetDrillSize().x, p.GetDrillSize().y)), p) for p in pads
         if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)]
VR, CLR = 0.225, 0.16
def seg_d(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
def meets(x, y):
    """(KiCad coords) what a GND via here meets on the board"""
    out = []
    P = (x, y)
    V = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
    for t in tracks:
        if t.GetNetname() == "GND" or t.GetLayer() not in RL:
            continue
        d = seg_d(P, mm(t.GetStart()), mm(t.GetEnd())) - pcbnew.ToMM(t.GetWidth()) / 2
        if d < VR + CLR:
            out.append(("track", t.GetNetname(), b.GetLayerName(t.GetLayer()), round(d, 3), t))
    for v in allvias:
        if v.GetNetname() == "GND":
            continue
        d = math.hypot(*(mm(v.GetPosition())[i] - P[i] for i in (0, 1))) - pcbnew.ToMM(v.GetWidth(pcbnew.F_Cu)) / 2
        if d < VR + CLR:
            out.append(("via", v.GetNetname(), "all", round(d, 3), v))
    for p in pads:
        if p.GetNetname() == "GND":
            continue
        q = mm(p.GetPosition())
        if math.hypot(q[0] - x, q[1] - y) > 4:
            continue
        for L in p.GetLayerSet().CuStack():
            sh = p.GetEffectiveShape(L)
            if sh.Collide(pcbnew.SHAPE_CIRCLE(V, pcbnew.FromMM(VR)), pcbnew.FromMM(CLR)):
                out.append(("pad", p.GetNetname(), b.GetLayerName(L), -1.0, p))
                break
    for (q, dr, it) in holes:
        d = math.hypot(q[0] - x, q[1] - y) - dr / 2 - 0.125
        if it.GetClass() == "PCB_VIA" and (round(q[0], 3), round(q[1], 3)) in gone_all:
            continue                                   # an as-built paddle via the mode does not lay
        if d < 0.25 - 1e-6 and not (it.GetClass() == "PCB_VIA" and it.GetNetname() == "GND" and d < -0.1):
            out.append(("hole", it.GetNetname() if it.GetNetname() else "-", "drill", round(d, 3), it))
    inpad = []
    for p in pads:
        q = mm(p.GetPosition())
        if math.hypot(q[0] - x, q[1] - y) < 3 and p.HitTest(V, 0):
            par = p.GetParentFootprint()
            inpad.append("%s.%s %s" % (par.GetReference() if par else "?", p.GetNumber(), p.GetNetname()))
    return out, inpad
print("\nmode %s: new paddle vias against the board's copper" % mode)
tot = {"new": 0, "clear": 0, "tracks": 0, "vias": 0, "pads": 0, "holes": 0}
gone_all = set()
met, newref = {}, set()
for ref in set(modes[mode]) | set(cal):
    have = set((x, y) for x, y, _ in cal.get(ref, []))
    gone_all.update((round(x + OX, 3), round(y + OY, 3)) for x, y in have - {(x, y) for x, y, _ in modes[mode].get(ref, [])})
boxes = []
for ref in sorted(set(modes[mode]) | set(built)):
    want = modes[mode].get(ref, [])
    have = set((x, y) for x, y, _ in cal.get(ref, []))
    new = [(x, y, nv) for x, y, nv in want if (x, y) not in have]
    gone = [q for q in have if q not in {(x, y) for x, y, _ in want}]
    gone_all.update((round(x + OX, 3), round(y + OY, 3)) for x, y in gone)
    line = "%-7s ep_vias %d -> %d (+%d other kept)" % (ref, len(have), len(want), len(other.get(ref, [])))
    if not new and not gone:
        continue
    print(line + ("; as-built ones not laid: %d" % len(gone) if gone else ""))
    cx, cy, hw, hh, ang = eps[ref]
    r = math.hypot(hw, hh)
    box = [cx + OX - r - 0.5, cy + OY - r - 0.5, cx + OX + r + 0.5, cy + OY + r + 0.5]
    for x, y, nv in new:
        tot["new"] += 1
        X, Y = x + OX, y + OY
        hits, inpad = meets(X, Y)
        newref.add(ref)
        met.setdefault(ref, set()).update(h[1].split("/")[-1] for h in hits if h[0] != "hole")
        if not hits:
            tot["clear"] += 1
        for h in hits:
            tot[h[0] + "s"] += 1
            bb = h[4].GetBoundingBox()
            # the item's part near the via: its box clipped to 2 mm round the via
            box = [min(box[0], max(pcbnew.ToMM(bb.GetLeft()), X - 2)), min(box[1], max(pcbnew.ToMM(bb.GetTop()), Y - 2)),
                   max(box[2], min(pcbnew.ToMM(bb.GetRight()), X + 2)), max(box[3], min(pcbnew.ToMM(bb.GetBottom()), Y + 2))]
        print("   new (%.2f, %.2f)%s%s: %s" % (X, Y, " [GND pad's ban only]" if nv == 2 else "",
              (" in pad " + ", ".join(inpad)) if inpad else "",
              "; ".join("%s %s %s %.3f%s" % (h[0], h[1].split("/")[-1], h[2], h[3],
                        " LANE " + lane_nets[h[1].split("/")[-1]] if h[1].split("/")[-1] in lane_nets else "")
                        for h in hits) or "clear"))
    # nets with copper in the box
    B = pcbnew.BOX2I(pcbnew.VECTOR2I(pcbnew.FromMM(box[0]), pcbnew.FromMM(box[1])),
                     pcbnew.VECTOR2I(pcbnew.FromMM(box[2] - box[0]), pcbnew.FromMM(box[3] - box[1])))
    nets = sorted({t.GetNetname().split("/")[-1] for t in tracks + allvias if t.GetBoundingBox().Intersects(B)})
    ln = sorted({lane_nets[n] for n in nets if n in lane_nets})
    boxes.append((ref, box, nets, ln))
    print("   box (%.2f, %.2f)-(%.2f, %.2f) %.1f x %.1f mm: %d nets with copper in it%s" % (
        box[0], box[1], box[2], box[3], box[2] - box[0], box[3] - box[1], len(nets),
        (", lanes " + " ".join(ln)) if ln else ""))
kinds = {}
for ref_, nets_ in met.items():
    for n_ in nets_:
        kd = "lane " + lane_nets[n_] if n_ in lane_nets else ("supply" if n_.startswith("+") else "signal")
        kinds.setdefault(kd, set()).add(ref_)
print("\nnets met (router margin), by kind: " + "; ".join("%s (%s)" % (k_, " ".join(sorted(v_))) for k_, v_ in sorted(kinds.items())))
print("paddles whose new vias meet nothing on the board: %d of %d: %s" % (
    sum(1 for r_ in newref if not met.get(r_)), len(newref), " ".join(sorted(r_ for r_ in newref if not met.get(r_)))))
print("\ntotal: %d new paddle vias, %d clear of the board's copper; meeting %d tracks, %d vias, %d pads, %d holes" % (
    tot["new"], tot["clear"], tot["tracks"], tot["vias"], tot["pads"], tot["holes"]))
print("boxes: %d, %.1f mm2 in all; %d hold a lane" % (len(boxes), sum((x1 - x0) * (y1 - y0) for _, (x0, y0, x1, y1), _, _ in boxes),
      sum(1 for bx in boxes if bx[3])))
# overlapping boxes (E16 merges them)
ov = [(a[0], c[0]) for i, a in enumerate(boxes) for c in boxes[i + 1:]
      if a[1][0] < c[1][2] and c[1][0] < a[1][2] and a[1][1] < c[1][3] and c[1][1] < a[1][3]]
print("overlapping box pairs: %d %s" % (len(ov), " ".join("%s+%s" % p for p in ov)))
json.dump([{"ref": r, "box": bx, "nets": n, "lanes": l} for r, bx, n, l in boxes], open(os.path.join(HERE, "out", "boxes_%s.json" % mode.replace(" ", "_").replace("=", "")), "w"))
