#!/usr/bin/env python3
"""restore_items.py PLAN_BOARD BOARD OUT NET "x0,y0,x1,y1" [--layers F.Cu,...] [--dry] -- (Pod layout agent 22, 2026-12-10; the coordinator's
ruling on +5V_HEAT: whichever board closes gets g9.1's +5V_HEAT row laid before its finish) puts back onto BOARD the
planned copper of NET that a plan test's board (PLAN_BOARD: build/rc3/runs/pb14/rails.kicad_pcb) has inside the box
(page mm) and BOARD lacks: each track (same layer and width, both ends within 0.012 mm) and via (centre within 0.012 mm)
of PLAN_BOARD's NET wholly inside the box (both ends) that BOARD has no copy of is added as it is (--layers: tracks on
those layers only, no vias).  A track BOARD has in part (trimmed by tidy:
one end matching, the other short) is replaced by the plan's.  Nothing else changes.  The result is saved to OUT (with
BOARD's .kicad_pro/.kicad_dru beside it); check it with KiCad's DRC (refilled) and tools/rc3/kicad_pieces.py.
KiCad's Python (re-execs itself)."""
import math, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
if __name__ == "__main__" and "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:], cwd=os.getcwd()))
TOL = 0.012


def main(a):
    a = [x for x in a if x != "--inside"]
    if len(a) < 5:
        print(__doc__)
        return 2
    import pcbnew
    import board_frame as BF
    layers = a[a.index("--layers") + 1].split(",") if "--layers" in a else None
    plan, src, out, net = a[0], a[1], a[2], a[3]
    x0, y0, x1, y1 = map(float, a[4].split(","))
    mm = pcbnew.ToMM
    P = pcbnew.LoadBoard(plan)
    B = pcbnew.LoadBoard(src)
    # the plan board and BOARD on one page: both are gen/board.py's frame unless moved
    dp = [u - v for u, v in zip(BF.corner(src), BF.corner(plan))]
    inb = lambda p: x0 <= p[0] <= x1 and y0 <= p[1] <= y1
    d = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1])
    code = B.FindNet(net)
    if code is None:
        print("restore_items: no net %s on BOARD" % net)
        return 2

    def items(board, shift=(0.0, 0.0)):
        tr, vi = [], []
        for t in board.GetTracks():
            if t.GetNetname().split("/")[-1] != net:
                continue
            if t.GetClass() == "PCB_VIA":
                vi.append(((mm(t.GetPosition().x) + shift[0], mm(t.GetPosition().y) + shift[1]), t))
            elif t.GetClass() == "PCB_TRACK":
                tr.append(((mm(t.GetStart().x) + shift[0], mm(t.GetStart().y) + shift[1]),
                           (mm(t.GetEnd().x) + shift[0], mm(t.GetEnd().y) + shift[1]), t.GetLayer(), round(mm(t.GetWidth()), 3), t))
        return tr, vi
    ptr, pvi = items(P, dp)
    btr, bvi = items(B)
    added = replaced = 0
    for s, e, L, w, t in ptr:
        if not (inb(s) and inb(e)) or (layers and P.GetLayerName(L) not in layers):
            continue
        same = [b for b in btr if b[2] == L and abs(b[3] - w) < 0.001 and
                (max(d(b[0], s), d(b[1], e)) <= TOL or max(d(b[0], e), d(b[1], s)) <= TOL)]
        if same:
            continue
        part = [b for b in btr if b[2] == L and abs(b[3] - w) < 0.001 and (d(b[0], s) <= TOL or d(b[1], e) <= TOL or
                                                                           d(b[0], e) <= TOL or d(b[1], s) <= TOL)]
        for b in part:      # a stub tidy trimmed: both its ends on the plan's segment, between the segment's ends
            def on_seg(q):
                L = max(d(s, e), 1e-9)
                u = ((q[0] - s[0]) * (e[0] - s[0]) + (q[1] - s[1]) * (e[1] - s[1])) / (L * L)
                return -1e-6 <= u <= 1 + 1e-6 and abs((e[0] - s[0]) * (q[1] - s[1]) - (e[1] - s[1]) * (q[0] - s[0])) / L <= TOL
            if on_seg(b[0]) and on_seg(b[1]):
                print("  replaced the trimmed %s %s (%.3f, %.3f)-(%.3f, %.3f)" % (net, B.GetLayerName(L), b[0][0], b[0][1], b[1][0], b[1][1]))
                if "--dry" not in a:
                    B.Remove(b[4])
                replaced += 1
        n = pcbnew.PCB_TRACK(B)
        n.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(s[0]), pcbnew.FromMM(s[1])))
        n.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(e[0]), pcbnew.FromMM(e[1])))
        n.SetWidth(pcbnew.FromMM(w))
        n.SetLayer(L)
        n.SetNet(code)
        if "--dry" not in a:
            B.Add(n)
        added += 1
        print("  added %s %s w %.2f (%.3f, %.3f)-(%.3f, %.3f)" % (net, B.GetLayerName(L), w, s[0], s[1], e[0], e[1]))
    for p, t in pvi:
        if not inb(p) or layers or any(d(q, p) <= TOL for q, _ in bvi):
            continue
        v = pcbnew.PCB_VIA(B)
        v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(p[0]), pcbnew.FromMM(p[1])))
        v.SetViaType(t.GetViaType())
        v.SetWidth(t.GetWidth(pcbnew.F_Cu))
        v.SetDrill(t.GetDrillValue())
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(code)
        if "--dry" not in a:
            B.Add(v)
        added += 1
        print("  added %s via (%.3f, %.3f) d %.2f / %.2f" % (net, p[0], p[1], mm(t.GetWidth(pcbnew.F_Cu)), mm(t.GetDrillValue())))
    if "--dry" not in a:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        pcbnew.SaveBoard(out, B)
        for ext in (".kicad_pro", ".kicad_dru"):
            f = src[:-len(".kicad_pcb")] + ext
            if os.path.exists(f):
                shutil.copy(f, out[:-len(".kicad_pcb")] + ext)
    print("restore_items: %s in (%s): %d items added, %d trimmed tracks replaced%s" % (net, a[4], added, replaced,
                                                                                     " (dry run)" if "--dry" in a else " -> " + out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
