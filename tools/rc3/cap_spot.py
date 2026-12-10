#!/usr/bin/env python3
"""cap_spot.py BOARD REF --pin REF.PIN [--within MM] [--sides B,F] [--clear 0.2] [--top N] -- (Pod layout agent 19,
2026-12-09) free spots for a two-pad part on a planned board, nearest the pin it serves first: on each side asked, every
0.1 mm grid point within --within mm of the pin and each of the four turns, the part's pads --clear mm from every other
net's pad, track and via on their layer, its courtyard clear of every other courtyard on its face and 0.3 mm from every
hole.  Prints the best --top spots (board frame, outline's top-left), with each pad's net and the distance from the pin
to the pad of the pin's net.  The joins are then looked for with tools/rc3/gnd_join.py on a board with the part moved
(--save OUT writes the board with the part at the first spot).  KiCad's Python (re-execs itself)."""
import math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(os.path.dirname(HERE)), "gen")]
if "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:]))
sys.argv.remove("--inside")
import pcbnew                                                           # noqa: E402
import board_info as BI                                                 # noqa: E402

F, mm = pcbnew.FromMM, pcbnew.ToMM


def main(a):
    opt = {}
    for k in ("--pin", "--within", "--sides", "--clear", "--top", "--save"):
        if k in a:
            i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    b = pcbnew.LoadBoard(a[0])
    ref = a[1]
    ox, oy = BI.ORIGIN
    within = float(opt.get("--within", 3.0)); clr = float(opt.get("--clear", 0.2)); top = int(opt.get("--top", 8))
    sides = opt.get("--sides", "B,F").split(",")
    fp = b.FindFootprintByReference(ref)
    pref, ppin = opt["--pin"].split(".")
    pin = next(p for p in b.FindFootprintByReference(pref).Pads() if p.GetNumber() == ppin)
    pnet = pin.GetNetname()
    pc = pin.GetPosition()
    cx, cy = mm(pc.x), mm(pc.y)
    others = [f for f in b.GetFootprints() if f.GetReference() != ref]
    holes = [(p.GetPosition(), max(p.GetDrillSize().x, p.GetDrillSize().y)) for f in others for p in f.Pads()
             if p.GetDrillSize().x > 0] + [(t.GetPosition(), t.GetDrillValue()) for t in b.GetTracks()
                                           if t.GetClass() == "PCB_VIA"]
    tracks = list(b.GetTracks())
    near = lambda q, r: abs(mm(q.x) - cx) <= r and abs(mm(q.y) - cy) <= r
    tracks = [t for t in tracks if near(t.GetPosition(), within + 6) or near(t.GetStart(), within + 6)
              or near(t.GetEnd(), within + 6)]
    opads = [p for f in others for p in f.Pads() if near(p.GetPosition(), within + 4)]
    holes = [h for h in holes if near(h[0], within + 4)]
    out = []
    orig = (fp.GetPosition(), fp.GetOrientationDegrees(), fp.IsFlipped())
    for side in sides:
        if (side == "B") != fp.IsFlipped():
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        L = pcbnew.B_Cu if side == "B" else pcbnew.F_Cu
        cyl = pcbnew.B_CrtYd if side == "B" else pcbnew.F_CrtYd
        ocy = [f.GetCourtyard(cyl) for f in others if (f.IsFlipped() == (side == "B"))
               and near(f.GetPosition(), within + 6)]
        n = int(within / 0.1)
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                x, y = cx + i * 0.1, cy + j * 0.1
                if math.hypot(x - cx, y - cy) > within:
                    continue
                for rot in (0.0, 90.0, 180.0, 270.0):
                    fp.SetPosition(pcbnew.VECTOR2I(F(x), F(y)))
                    fp.SetOrientationDegrees(rot)
                    cyd = fp.GetCourtyard(cyl)
                    if any(c.Collide(cyd) for c in ocy):
                        continue
                    ok = True
                    for p in fp.Pads():
                        sh = p.GetEffectivePolygon(L, pcbnew.ERROR_OUTSIDE)
                        for q in opads:
                            if q.GetNetname() == p.GetNetname() or not q.IsOnLayer(L):
                                continue
                            if sh.Collide(q.GetEffectivePolygon(L, pcbnew.ERROR_OUTSIDE), F(clr)):
                                ok = False; break
                        if not ok:
                            break
                        for t in tracks:
                            if t.GetNetname() == p.GetNetname():
                                continue
                            if t.GetClass() == "PCB_VIA":
                                if sh.Collide(t.GetPosition(), F(clr + mm(t.GetWidth(L)) / 2)):
                                    ok = False; break
                            elif t.GetLayer() == L and sh.Collide(pcbnew.SEG(t.GetStart(), t.GetEnd()),
                                                                  F(clr + mm(t.GetWidth()) / 2)):
                                ok = False; break
                        if not ok:
                            break
                        for hp, hd in holes:
                            if sh.Collide(hp, F(0.2 + mm(hd) / 2)):
                                ok = False; break
                        if not ok:
                            break
                    if not ok:
                        continue
                    mine = [p for p in fp.Pads() if p.GetNetname() == pnet]
                    d = min(math.hypot(mm(p.GetPosition().x) - cx, mm(p.GetPosition().y) - cy) for p in mine) if mine \
                        else 99.0
                    out.append((d, side, round(x - ox, 2), round(y - oy, 2), rot,
                                [(p.GetNumber(), p.GetNetname().split("/")[-1], round(mm(p.GetPosition().x) - ox, 2),
                                  round(mm(p.GetPosition().y) - oy, 2)) for p in fp.Pads()]))
    out.sort()
    for row in out[:top]:
        print("%.2f mm  %s  (%.2f, %.2f) rot %g  pads %s" % row[:5] + (row[5],) if False else
              "%.2f mm  %s  (%.2f, %.2f) rot %g  pads %s" % (row[0], row[1], row[2], row[3], row[4], row[5]))
    print("cap_spot: %s: %d free spots within %.1f mm of %s.%s" % (ref, len(out), within, pref, ppin))
    if "--save" in opt and out:
        d, side, x, y, rot, _ = out[0]
        if (side == "B") != fp.IsFlipped():
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetPosition(pcbnew.VECTOR2I(F(x + ox), F(y + oy)))
        fp.SetOrientationDegrees(rot)
        b.Save(opt["--save"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
