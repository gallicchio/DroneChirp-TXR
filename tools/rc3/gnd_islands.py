#!/usr/bin/env python3
"""gnd_islands.py IN OUT [--net GND] -- (Pod layout agent 18, 2026-12-09) every piece of the ground net that KiCad's
connectivity finds apart from the main one (the piece holding In1's plane) gets a ground via: first inside the piece's
own copper (a track, the fill island round one of its pads: the via's pad wholly inside it), else beside one of its
pads with a short join (0.25 mm, else 0.15 mm, clear of other nets by 0.2 mm), else in one of its pads.  A via is 0.45/0.25 mm, 0.2 mm from every other net's
copper on every copper layer (fills as filled), 0.25 mm hole to hole and 0.3 mm from any hole, outside rule areas
that ban vias.  It joins In1's solid plane, so the piece joins the main one.  Then every zone is refilled and the
count taken again; a piece with no spot is listed.  tidy.stitch_islands (the refill) serves only fill islands with a
pad and no via; c13's boards kept 5-7 others (stacked F/B pads with no fill round them, islands whose via reaches
only another island).  KiCad's Python (re-execs itself); the .kicad_pro/.kicad_dru beside IN are copied beside OUT."""
import math, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), (os.environ.get("DRONECHIRP_FINISH_GEN") or os.path.join(os.path.dirname(os.path.dirname(HERE)), "gen"))]
if "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:]))
sys.argv.remove("--inside")
import pcbnew
import tidy

F, mm = pcbnew.FromMM, pcbnew.ToMM
CU = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu)
VD, DR, CLR = 0.45, 0.25, 0.2


def uid(i):
    return i.m_Uuid.AsString()


def pieces(b, code):
    b.BuildConnectivity()
    c = b.GetConnectivity()
    its = [t for t in b.GetTracks() if t.GetNetCode() == code]
    its += [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode() == code]
    its += [z for z in b.Zones() if z.GetNetCode() == code and not z.GetIsRuleArea()]
    cid, out = {}, []
    # (Pod layout agent 21, 2026-12-09) never through a zone: GetConnectedItems(zone) returns every item touching any
    # of its islands, so one expansion from 'GND top' merged D404.1's own F.Cu island (no via; KiCad's last GND link on
    # a19_z2 and every board after it) into the main piece.  A pad's or track's call returns its whole KiCad cluster
    # (zone islands included), which is all a piece needs; zones are left out of the pieces.
    for i in its:
        if uid(i) in cid or i.GetClass() == "ZONE":
            continue
        grp, todo = [i], [i]
        cid[uid(i)] = len(out)
        while todo:
            it = todo.pop()
            for q in c.GetConnectedItems(it):
                if uid(q) not in cid and q.GetNetCode() == code and q.GetClass() != "ZONE":
                    cid[uid(q)] = len(out)
                    grp.append(q)
                    todo.append(q)
        out.append(grp)
    return out


def main(a):
    src, dst = a[0], a[1]
    net = a[a.index("--net") + 1] if "--net" in a else "GND"
    b = pcbnew.LoadBoard(src)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    code = b.GetNetInfo().GetNetItem(net).GetNetCode()
    others_t = [t for t in b.GetTracks() if t.GetNetCode() != code]
    others_p = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode() != code]
    others_z = [z for z in b.Zones() if z.GetNetCode() != code and not z.GetIsRuleArea()]
    rules = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
    holes = [(t.GetPosition(), t.GetDrillValue()) for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
    holes += [(p.GetPosition(), max(p.GetDrillSize().x, p.GetDrillSize().y)) for f in b.GetFootprints() for p in f.Pads()
              if p.GetDrillSize().x > 0]
    acc = F(VD / 2 + CLR)

    def free(pt):
        for h, d in holes:
            if (h - pt).EuclideanNorm() < F(DR / 2 + 0.25) + d / 2:
                return False
        for z in rules:
            if z.Outline().Contains(pt):
                return False
        for t in others_t:
            if t.HitTest(pt, acc):
                return False
        for p in others_p:
            if any(p.IsOnLayer(L) for L in CU) and p.HitTest(pt, acc):
                return False
        return True                               # (other nets' pours refill round a via: checked after, by pieces)

    base = tidy.pad_pieces(b)                     # every other net's pieces with a pad: no via may raise one
    KEEP = []
    ps = pieces(b, code)
    main_i = max(range(len(ps)), key=lambda i: len(ps[i]))   # (agent 21: pieces hold no zones now; the largest)
    added, none = 0, []
    for i, grp in enumerate(ps):
        if i == main_i or not any(q.GetClass() == "PAD" for q in grp):
            continue
        spot, join = None, None
        names = " ".join(sorted("%s.%s" % (q.GetParentFootprint().GetReference(), q.GetNumber())
                                for q in grp if q.GetClass() == "PAD"))
        # inside the piece's own copper: sample its items' bounding boxes on a 0.1 mm grid
        for it in grp:
            bb = it.GetBoundingBox()
            x = bb.GetX()
            while x <= bb.GetRight() and spot is None:
                y = bb.GetY()
                while y <= bb.GetBottom():
                    pt = pcbnew.VECTOR2I(x, y)
                    if it.GetClass() == "ZONE":
                        inside = any(it.IsOnLayer(L) and all(it.HitTestFilledArea(L, pt + pcbnew.VECTOR2I(dx, dy), 0)
                                     for dx, dy in ((F(VD / 2), 0), (-F(VD / 2), 0), (0, F(VD / 2)), (0, -F(VD / 2))))
                                     for L in CU)
                    else:
                        inside = it.HitTest(pt, 0) and all(it.HitTest(pt + pcbnew.VECTOR2I(dx, dy), 0)
                                                           for dx, dy in ((F(VD / 2), 0), (-F(VD / 2), 0), (0, F(VD / 2)), (0, -F(VD / 2))))
                    if inside and free(pt) and it.GetClass() != "PAD":
                        spot = pt
                        break
                    y += F(0.1)
                x += F(0.1)
            if spot is not None:
                break
        if spot is None:
            # inside the fill island (on a pad's own layer) that holds one of its pads: the zone item belongs to the main
            # piece, its islands do not
            for pd in [q for q in grp if q.GetClass() == "PAD"]:
                for z in b.Zones():
                    if z.GetNetCode() != code or z.GetIsRuleArea():
                        continue
                    for L in z.GetLayerSet().Seq():
                        if L not in CU or not pd.IsOnLayer(L):
                            continue
                        fill = z.GetFilledPolysList(L)
                        for k in range(fill.OutlineCount()):
                            if not fill.Contains(pd.GetPosition(), k):
                                continue
                            bb = fill.Outline(k).BBox()
                            x = bb.GetX()
                            while x <= bb.GetRight() and spot is None:
                                y = bb.GetY()
                                while y <= bb.GetBottom():
                                    pt = pcbnew.VECTOR2I(x, y)
                                    if all(fill.Contains(pt + pcbnew.VECTOR2I(dx, dy), k) for dx, dy in
                                           ((0, 0), (F(VD / 2), 0), (-F(VD / 2), 0), (0, F(VD / 2)), (0, -F(VD / 2)))) \
                                            and not pd.HitTest(pt, F(0.05)) and free(pt):
                                        spot = pt
                                        break
                                    y += F(0.1)
                                x += F(0.1)
                            if spot is not None:
                                break
                        if spot is not None:
                            break
                    if spot is not None:
                        break
                if spot is not None:
                    break
        if spot is None:
            # beside a pad: a ring of spots 0.6-2.4 mm out, nearest first, joined by a short track on the pad's layer
            for pd in [q for q in grp if q.GetClass() == "PAD"]:
                c = pd.GetPosition()
                L = pcbnew.F_Cu if pd.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
                for r in (0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.4):
                    for k in range(24):
                        ang = 2 * math.pi * k / 24
                        pt = c + pcbnew.VECTOR2I(F(r * math.cos(ang)), F(r * math.sin(ang)))
                        if not free(pt):
                            continue
                        for w in (0.25, 0.15):
                            t = pcbnew.PCB_TRACK(b)
                            t.SetStart(c)
                            t.SetEnd(pt)
                            t.SetWidth(F(w))
                            t.SetLayer(L)
                            t.SetNetCode(code)
                            shp = t.GetEffectiveShape(L)
                            if any(o.IsOnLayer(L) and shp.Collide(o.GetEffectiveShape(L), F(CLR)) for o in others_t) or \
                                    any(o.IsOnLayer(L) and shp.Collide(o.GetEffectiveShape(L), F(CLR)) for o in others_p) or \
                                    any(z.IsOnLayer(L) and z.GetFilledPolysList(L).Collide(shp, F(CLR)) for z in others_z):
                                continue
                            spot, join = pt, t
                            break
                        if spot is not None:
                            break
                    if spot is not None:
                        break
                if spot is not None:
                    break
        if spot is None:
            # last: a via in one of its pads (filled and capped: JLC's default on six layers; listed by checks.py
            # via_in_pad for the order, as gen/rc3_supply.pad_vias' are), at the pad's centre or on a 0.05 mm grid
            # inside it, the via's pad wholly inside the pad's copper
            for pd in [q for q in grp if q.GetClass() == "PAD" and q.GetDrillSize().x == 0]:
                c = pd.GetPosition()
                for dx in (0, -1, 1, -2, 2):
                    for dy in (0, -1, 1, -2, 2):
                        pt = c + pcbnew.VECTOR2I(F(0.05 * dx), F(0.05 * dy))
                        if all(pd.HitTest(pt + pcbnew.VECTOR2I(ex, ey), 0) for ex, ey in
                               ((F(VD / 2), 0), (-F(VD / 2), 0), (0, F(VD / 2)), (0, -F(VD / 2)))) and free(pt):
                            spot = pt
                            break
                    if spot is not None:
                        break
                if spot is not None:
                    print("gnd_islands: %s: a via in its pad" % names)
                    break
        if spot is None:
            none.append(names)
            continue
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(spot)
        v.SetWidth(F(VD))
        v.SetDrill(F(DR))
        v.SetNetCode(code)
        b.Add(v)
        if join is not None:
            b.Add(join)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        now = tidy.pad_pieces(b)
        worse = [n for n, c_ in now.items() if c_ > base.get(n, c_)]
        if worse:
            b.Remove(v)
            KEEP.append(v)
            if join is not None:
                b.Remove(join)
                KEEP.append(join)
            pcbnew.ZONE_FILLER(b).Fill(b.Zones())
            none.append(names + " (its via at (%.2f, %.2f) split %s)" % (mm(spot.x), mm(spot.y), " ".join(
                b.GetNetInfo().GetNetItem(n).GetNetname().split("/")[-1] for n in worse)))
            continue
        holes.append((spot, F(DR)))
        added += 1
        print("gnd_islands: %s joined by a via at (%.2f, %.2f)%s" % (names, mm(spot.x), mm(spot.y),
                                                                     " and a %.2f mm join" % mm(join.GetWidth()) if join else ""))
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    left = len([g for g in pieces(b, code) if any(q.GetClass() == "PAD" for q in g)]) - 1
    print("gnd_islands: %d vias added; %d pieces with pads still apart from the main one%s" % (
        added, left, ("; no spot for: " + "; ".join(none)) if none else ""))
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    b.Save(dst)
    for ext in (".kicad_pro", ".kicad_dru"):
        p = os.path.splitext(src)[0] + ext
        if os.path.exists(p):
            shutil.copy(p, os.path.splitext(dst)[0] + ext)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
