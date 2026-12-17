#!/usr/bin/env python3
"""move_part.py IN OUT REF --within REF:MM[,REF:MM...] [--near X,Y] [--clear 0.2] -- (Pod layout agent 18, 2026-12-09)
One part moved on a routed RC3 board to a free spot: every pad of it clear of other nets' tracks, vias, pads and
filled zone copper on its layers by --clear (mm), its courtyard clear of every other courtyard on its face and of
every hole, and each condition REF:MM (its pad centre within MM of that part's centre) met; the spot nearest --near
(board frame, mm from the outline's top-left; default: the part's own position) is taken, searched on a 0.1 mm grid
out to 15 mm.  Its tracks are none (a test pad: the face's ground fill joins it at the refill).  KiCad's Python
(re-execs itself), DRONECHIRP_REV=rc3; the .kicad_pro/.kicad_dru beside IN are copied beside OUT.  For tools/rc3/
checks.py tp_ground: TP424 to within 10 mm of TP414 and TP413 (agent 17's plan)."""
import math, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), (os.environ.get("DRONECHIRP_FINISH_GEN") or os.path.join(os.path.dirname(os.path.dirname(HERE)), "gen"))]
if "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:]))
sys.argv.remove("--inside")
import pcbnew
import board_info as BI

F, mm = pcbnew.FromMM, pcbnew.ToMM


def main(a):
    src, dst, ref = a[0], a[1], a[2]
    within = []
    if "--within" in a:
        for w in a[a.index("--within") + 1].split(","):
            r, d = w.split(":")
            within.append((r, float(d)))
    clear = float(a[a.index("--clear") + 1]) if "--clear" in a else 0.2
    b = pcbnew.LoadBoard(src)
    ox, oy = BI.ORIGIN
    fp = next(f for f in b.GetFootprints() if f.GetReference() == ref)
    p0 = fp.GetPosition()
    near = tuple(map(float, a[a.index("--near") + 1].split(","))) if "--near" in a else (mm(p0.x) - ox, mm(p0.y) - oy)
    others = {f.GetReference(): f for f in b.GetFootprints()}
    targets = [(others[r].GetPosition(), d) for r, d in within]
    face = fp.GetLayer()
    cy = pcbnew.F_CrtYd if face == pcbnew.F_Cu else pcbnew.B_CrtYd
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())

    def ok():
        for pos, d in targets:
            q = fp.GetPosition()
            if math.hypot(mm(q.x - pos.x), mm(q.y - pos.y)) > d:
                return False
        cyd = fp.GetCourtyard(cy)
        for f in b.GetFootprints():
            if f.GetReference() == ref:
                continue
            if f.GetLayer() == face and f.GetCourtyard(cy).Collide(cyd):
                return False
            for pd in f.Pads():
                if pd.HasHole() and cyd.Collide(pd.GetEffectiveHoleShape().GetCenter(), F(0.3)):
                    return False
        for pd in fp.Pads():
            for L in (pcbnew.F_Cu, pcbnew.B_Cu):
                if not pd.IsOnLayer(L):
                    continue
                shp = pd.GetEffectiveShape(L)
                for t in b.GetTracks():
                    if t.GetNetCode() != pd.GetNetCode() and t.IsOnLayer(L) and shp.Collide(t.GetEffectiveShape(L), F(clear)):
                        return False
                for f in b.GetFootprints():
                    if f.GetReference() == ref:
                        continue
                    for q in f.Pads():
                        if q.GetNetCode() != pd.GetNetCode() and q.IsOnLayer(L) and shp.Collide(q.GetEffectiveShape(L), F(clear)):
                            return False
                for z in b.Zones():
                    if z.GetIsRuleArea():
                        if z.IsOnLayer(L) and z.Outline().Collide(pd.GetPosition(), F(0.5)):
                            return False
                        continue
                    if z.GetNetCode() != pd.GetNetCode() and z.IsOnLayer(L) and z.GetFilledPolysList(L).Collide(shp, F(clear)):
                        return False
        return True

    cands = []
    for i in range(-150, 151):
        for j in range(-150, 151):
            x, y = near[0] + i * 0.1, near[1] + j * 0.1
            cands.append((math.hypot(x - near[0], y - near[1]), x, y))
    cands.sort()
    for d, x, y in cands:
        if any(math.hypot(mm(pos.x) - ox - x, mm(pos.y) - oy - y) > dd for pos, dd in targets):
            continue
        fp.SetPosition(pcbnew.VECTOR2I(F(x + ox), F(y + oy)))
        if ok():
            print("move_part: %s from (%.2f, %.2f) to (%.2f, %.2f) on %s, %.2f mm from --near" % (
                ref, mm(p0.x) - ox, mm(p0.y) - oy, x, y, b.GetLayerName(face), d))
            pcbnew.ZONE_FILLER(b).Fill(b.Zones())
            os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
            b.Save(dst)
            for ext in (".kicad_pro", ".kicad_dru"):
                p = os.path.splitext(src)[0] + ext
                if os.path.exists(p):
                    shutil.copy(p, os.path.splitext(dst)[0] + ext)
            return 0
    print("move_part: no free spot for %s" % ref)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
