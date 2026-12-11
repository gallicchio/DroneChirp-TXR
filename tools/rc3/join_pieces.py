"""join_pieces.py BOARD OUT NET [--layers F.Cu,B.Cu] [--w 0.3] [--reach 6] [--avoid NET,NET]: a net KiCad has in pieces
joined again by one straight track per link on an outer layer (the coordinator, 2026-12-10).  KiCad's Python.

Made for split_fix's plane edits: a GND corridor cut along a fast In3 lane through a supply's In2 zone can leave a part
of that zone, and what hangs off it, joined to the rest only across the lane (dry_zv93: +3V3's south-west part under
TX1, the only In2 link between J1's +3V3 cluster and the east zone).  A track on F.Cu or B.Cu may cross over the lane:
In1 or In4, both ground planes, lie between, and the lane's In2 reference stays whole.

The pieces are KiCad's own clusters of NET (zones refilled).  For the smallest piece against the rest: every pair of
points within --reach mm, one on each, that can take a track end on the layer (a track's ends and every 0.25 mm along
it, a pad on the layer, a via, or a new 0.45/0.25 via on a 0.4 mm grid inside one piece's inner-layer zone fill that
keeps the clearances on every layer, 0.3 mm more from the fast nets), shortest first; the first straight track of width --w that keeps the board's
clearance (0.20 mm, + 0.02) from every other net's copper on that layer, 0.25 mm from every hole, 0.30 mm from the
board's edge and slots, out of every no-track keep-out, and --avoid's nets' copper on the facing plane layers
(In1 for F.Cu, In4 for B.Cu) not counted (they are planes) is added.  Then refill, and again, until the net is whole
or no pair passes.  kicad-cli's DRC before and after: a new violation undoes the run (exit 2).  Exit 0 when NET is
whole, 1 when pieces are left.
"""
import collections
import json
import math
import os
import subprocess
import sys
import tempfile

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(M, "tools"))
import kienv  # noqa: E402

CLR, HCLR, EDGE, MARGIN, H2H = 0.20, 0.25, 0.30, 0.02, 0.25
VIA = (0.45, 0.25)                    # a new via: pad, drill
FAST = ("INJ", "LOOP", "REFCLK", "P2C_CLK", "TX0_", "TX1_", "RX0_", "RX1_", "CLK_Q")   # gen/routes.FAST_NAMES: +0.3 mm
mm, FM = pcbnew.ToMM, pcbnew.FromMM


def opt(a, k, d):
    if k in a:
        i = a.index(k)
        v = a[i + 1]
        del a[i:i + 2]
        return v
    return d


def drc(path):
    with tempfile.TemporaryDirectory(dir=os.path.dirname(path)) as t:
        j = os.path.join(t, "drc.json")
        subprocess.run(kienv.cli() + ["pcb", "drc", "--refill-zones", "--format", "json", "--severity-all", "--units",
                                      "mm", "-o", j, path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        d = json.load(open(j))
    v = collections.Counter(x["type"] for x in d.get("violations", []))
    return v, len(d.get("unconnected_items", []))


def clusters(b, net):
    b.BuildConnectivity()
    c = b.GetConnectivity()
    items = [t for t in b.GetTracks() if t.GetNetname() == net]
    items += [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == net]
    items += [z for z in b.Zones() if z.GetNetname() == net and not z.GetIsRuleArea()]
    seen, out = set(), []
    for it in items:
        k = it.m_Uuid.AsString()
        if k in seen:
            continue
        cl = [it] + [x for x in c.GetConnectedItems(it) if x.GetNetname() == net]
        ks = {x.m_Uuid.AsString() for x in cl}
        seen |= ks
        out.append([x for x in items if x.m_Uuid.AsString() in ks])
    return out


def ends_on(items, L):
    """points (VECTOR2I) where a track on L can end and join the item"""
    pts = []
    for it in items:
        cls = it.GetClass()
        if cls == "PCB_VIA":
            pts.append(it.GetPosition())
        elif cls == "PCB_TRACK" and it.GetLayer() == L:
            a, e = it.GetStart(), it.GetEnd()
            n = max(1, int(mm((e - a).EuclideanNorm()) / 0.25))
            for k in range(n + 1):
                pts.append(pcbnew.VECTOR2I(int(a.x + (e.x - a.x) * k / n), int(a.y + (e.y - a.y) * k / n)))
        elif cls == "PAD" and it.IsOnLayer(L):
            pts.append(it.GetPosition())
    return pts


def blocked(b, net, a, e, w, L, obstacles, edges, keep):
    sh = pcbnew.SHAPE_SEGMENT(a, e, FM(w))
    seg = pcbnew.SEG(a, e)
    for it, sh2, hole in obstacles:
        if sh2 is not None and sh2.Collide(sh, FM(CLR + MARGIN)):
            return it
        if hole is not None and hole.Collide(seg, FM(HCLR + MARGIN + w / 2)):
            return it
    for g in edges:
        if g.GetEffectiveShape().Collide(sh, FM(EDGE + MARGIN)):
            return "edge"
    for z in keep:
        if z.IsOnLayer(L) and z.Outline().Collide(sh, 0):
            return "keep-out"
    return None


def main(a):
    layers = opt(a, "--layers", "F.Cu,B.Cu").split(",")
    w = float(opt(a, "--w", "0.3"))
    reach = float(opt(a, "--reach", "6"))
    src, out, net = a[0], a[1], a[2]
    b = pcbnew.LoadBoard(src)
    for ext in ("kicad_pro", "kicad_dru"):
        s = src[:-len("kicad_pcb")] + ext
        if os.path.exists(s):
            subprocess.run(["cp", s, out[:-len("kicad_pcb")] + ext])
    v0, u0 = drc(src)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    ni = b.FindNet(net)
    edges = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
    for f in b.GetFootprints():
        edges += [g for g in f.GraphicalItems() if g.GetLayer() == pcbnew.Edge_Cuts]
    keep = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowTracks()]
    added = 0
    for rnd in range(8):
        cl = clusters(b, net)
        print("join_pieces: %s in %d piece(s)%s" % (net, len(cl), "" if len(cl) < 2 else ": " + ", ".join(
            str(len(c)) for c in sorted(cl, key=len))))
        if len(cl) < 2:
            break
        cl.sort(key=len)
        small = cl[0]
        rest = [x for c in cl[1:] for x in c]
        best = None
        CU = list(b.GetEnabledLayers().CuStack())
        obst = {}                                   # layer: [(item, shape on the layer or None, hole or None)]
        for Lc in CU:
            ob = []
            for t in b.GetTracks():
                if t.GetNetname() == net:
                    continue
                if t.GetClass() == "PCB_VIA":
                    ob.append((t, t.GetEffectiveShape(Lc) if t.FlashLayer(Lc) else None,
                               pcbnew.SHAPE_CIRCLE(t.GetPosition(), t.GetDrillValue() // 2)))
                elif t.GetLayer() == Lc:
                    ob.append((t, t.GetEffectiveShape(), None))
            for f in b.GetFootprints():
                for p in f.Pads():
                    hole = p.GetEffectiveHoleShape() if p.HasHole() else None
                    if p.GetNetname() == net:
                        if hole is not None:
                            ob.append((p, None, hole))
                        continue
                    ob.append((p, p.GetEffectiveShape(Lc) if p.IsOnLayer(Lc) else None, hole))
            obst[Lc] = ob
        keep_v = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]

        def via_ok(pt, zl):
            sp = pcbnew.SEG(pt, pt)
            flash = {pcbnew.F_Cu, pcbnew.B_Cu, zl}
            for Lc in CU:
                for it, sh2, hole in obst[Lc]:
                    fast = any(it.GetNetname().split("/")[-1].startswith(k) for k in FAST)
                    c = (VIA[0] / 2 + CLR) if Lc in flash else (VIA[1] / 2 + HCLR)
                    if sh2 is not None and sh2.Collide(sp, FM(c + MARGIN + (0.3 if fast else 0))):
                        return False
                    if hole is not None and Lc == CU[0] and hole.Collide(sp, FM(VIA[1] / 2 + H2H + MARGIN)):
                        return False
            for g in edges:
                if g.GetEffectiveShape().Collide(sp, FM(VIA[0] / 2 + EDGE + MARGIN)):
                    return False
            return not any(z.Outline().Contains(pt) for z in keep_v)

        def fill_spots(piece, others):
            """points inside the net's inner-layer fill islands that hold one of the piece's items, within reach of
            `others`, where a new via fits"""
            out = []
            for z in b.Zones():
                if z.GetNetname() != net or z.GetIsRuleArea():
                    continue
                for zl in z.GetLayerSet().Seq():
                    if zl in (pcbnew.F_Cu, pcbnew.B_Cu) or not pcbnew.IsCopperLayer(zl):
                        continue
                    fpl = z.GetFilledPolysList(zl)
                    here = [it.GetPosition() for it in piece if it.GetClass() == "PCB_VIA"]
                    here += [q for it in piece if it.GetClass() == "PCB_TRACK" and it.GetLayer() == zl
                             for q in (it.GetStart(), it.GetEnd())]
                    for k in range(fpl.OutlineCount()):
                        isl = pcbnew.SHAPE_POLY_SET()
                        isl.AddOutline(fpl.Outline(k))
                        for h in range(fpl.HoleCount(k)):
                            isl.AddHole(fpl.Hole(k, h))
                        if not any(isl.Contains(q) for q in here):
                            continue
                        bb = isl.BBox()
                        st = FM(0.4)
                        for x in range(bb.GetX(), bb.GetRight(), st):
                            for y in range(bb.GetY(), bb.GetBottom(), st):
                                pt = pcbnew.VECTOR2I(x, y)
                                if not all(isl.Contains(pcbnew.VECTOR2I(x + dx, y + dy)) for dx, dy in
                                           ((0, 0), (FM(0.32), 0), (-FM(0.32), 0), (0, FM(0.32)), (0, -FM(0.32)))):
                                    continue
                                if min((mm((q - pt).EuclideanNorm()) for q in others), default=1e9) > reach:
                                    continue
                                out.append((pt, zl))
            return out

        for ln in layers:
            L = b.GetLayerID(ln)
            pa, pb = ends_on(small, L), ends_on(rest, L)
            pairs = [(mm((q - p).EuclideanNorm()), p, q, None) for p in pa for q in pb]
            for (v, zl) in fill_spots(small, pb):
                pairs += [(mm((q - v).EuclideanNorm()), v, q, zl) for q in pb]
            for (v, zl) in fill_spots(rest, pa):
                pairs += [(mm((v - p).EuclideanNorm()), p, v, zl) for p in pa]
            pairs = [r for r in pairs if 0.05 < r[0] <= reach]
            pairs.sort(key=lambda r: r[0])
            print("  %s: %d and %d track-end points, %d pairs within %.1f mm (with new vias in fills)" % (
                ln, len(pa), len(pb), len(pairs), reach))
            tried = 0
            vcache = {}
            for d, p, q, zl in pairs:
                if best is not None and d >= best[0]:
                    break
                tried += 1
                if tried > 20000:
                    break
                if zl is not None:
                    v = p if any(p == x for x in ()) else None
                    key = (p.x, p.y, q.x, q.y)
                    vp = p if not any(p.x == e.x and p.y == e.y for e in pa) else q
                    k2 = (vp.x, vp.y)
                    if k2 not in vcache:
                        vcache[k2] = via_ok(vp, zl)
                    if not vcache[k2]:
                        continue
                else:
                    vp = None
                if blocked(b, net, p, q, w, L, obst[L], edges, keep) is None:
                    best = (d, p, q, L, ln, vp)
                    break
        if best is None:
            print("join_pieces: no track within %.1f mm on %s (from the pieces' copper or a new via in a fill) joins "
                  "the piece of %d items" % (reach, "/".join(layers), len(small)))
            break
        d, p, q, L, ln, vp = best
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(p); t.SetEnd(q); t.SetLayer(L); t.SetWidth(FM(w)); t.SetNet(ni)
        b.Add(t)
        if vp is not None:
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(vp); v.SetWidth(FM(VIA[0])); v.SetDrill(FM(VIA[1]))
            v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(ni)
            v.Padstack().SetUnconnectedLayerMode(pcbnew.UNCONNECTED_LAYER_MODE_REMOVE_EXCEPT_START_AND_END)
            b.Add(v)
        added += 1
        print("join_pieces: %s %.2f mm on %s from (%.2f, %.2f) to (%.2f, %.2f) (page mm)%s" % (
            net, d, ln, mm(p.x), mm(p.y), mm(q.x), mm(q.y),
            "" if vp is None else ", a new via %.2f/%.2f at (%.2f, %.2f) into the fill" % (VIA[0], VIA[1], mm(vp.x), mm(vp.y))))
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(out)
    v1, u1 = drc(out)
    new = {k: v1[k] - v0.get(k, 0) for k in v1 if v1[k] > v0.get(k, 0)}
    print("join_pieces: %d track(s) added; KiCad's unconnected %d -> %d; DRC %s -> %s%s" % (
        added, u0, u1, sum(v0.values()), sum(v1.values()), (" NEW: %s" % new) if new else ""))
    if new:
        b = pcbnew.LoadBoard(src)
        b.Save(out)
        print("join_pieces: new DRC items: the board is written as it came")
        return 2
    return 0 if len(clusters(b, net)) < 2 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
