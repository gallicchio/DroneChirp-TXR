#!/usr/bin/env python3
"""plan_ends_fix.py BOARD ENDS.json OUT [--only NET,NET] [--dry] -- (Pod layout agent 22, 2026-12-10; the coordinator's
07:32 ruling: plan_ends.py lists 0 on the closed board, each hit fixed by one segment) one same-net segment per end that
tools/rc3/plan_ends.py BOARD --json ENDS.json listed: from the end to the centre of the via or pad it nearly meets (the
nearest such item), on the end's layer at the track's own width.  An end that meets only a pour is left for a hand fix
(carry the track half its width into the fill) and printed.  For each segment: its length, and the area of new copper
outside the end's track and the target's copper (KiCad's own shapes): the coordinator's bar inside an EM box is 0.05
mm2; any segment over it is printed "HOLD" and not added.  BOARD's .kicad_pro/.kicad_dru are copied beside OUT.
Afterwards: KiCad's DRC refilled (no new violation), tools/rc3/kicad_pieces.py (no net worse), plan_ends.py again (0).
KiCad's Python (re-execs itself)."""
import json, math, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
if __name__ == "__main__" and "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:], cwd=os.getcwd()))
HOLD = 0.05


def main(a):
    a = [x for x in a if x != "--inside"]
    if len(a) < 3:
        print(__doc__)
        return 2
    import pcbnew
    import board_frame as BF
    src, ends, out = a[0], json.load(open(a[1])), a[2]
    only = set(a[a.index("--only") + 1].split(",")) if "--only" in a else None
    b = pcbnew.LoadBoard(src)
    mm, FM = pcbnew.ToMM, pcbnew.FromMM
    OX, OY = BF.corner(src)
    ERR = FM(0.001)
    added = held = left = 0
    for x in ends["listed"]:
        net = x["net"]
        if only and net not in only:
            continue
        L = b.GetLayerID(x["layer"])
        E = tuple(x["page"])
        targets = []
        for what, gap in x["meets"]:
            m = re.match(r"via at \(([-\d.]+), ([-\d.]+)\)", what)
            if m:
                targets.append((gap, "via", (float(m.group(1)) + OX, float(m.group(2)) + OY)))
            m = re.match(r"pad (\S+)\.(\S+)", what)
            if m:
                fp = b.FindFootprintByReference(m.group(1))
                pad = [p for p in fp.Pads() if p.GetNumber() == m.group(2)][0] if fp else None
                if pad is not None:
                    targets.append((gap, "pad %s.%s" % (m.group(1), m.group(2)), (mm(pad.GetPosition().x), mm(pad.GetPosition().y))))
        if not targets:
            print("  %-16s %-6s (%.3f, %.3f) page: meets a pour only, left for a hand fix" % (net, x["layer"], E[0], E[1]))
            left += 1
            continue
        gap, kind, T = sorted(targets)[0]
        code = [n for n in b.GetNetsByName().values() if n.GetNetname().split("/")[-1] == net][0]
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(FM(E[0]), FM(E[1])))
        t.SetEnd(pcbnew.VECTOR2I(FM(T[0]), FM(T[1])))
        t.SetWidth(FM(x["width"]))
        t.SetLayer(L)
        t.SetNet(code)
        new = pcbnew.SHAPE_POLY_SET()
        t.TransformShapeToPolygon(new, L, 0, ERR, pcbnew.ERROR_INSIDE)
        old = pcbnew.SHAPE_POLY_SET()
        for it in b.GetTracks():                         # the end's own track and the target via: same net, touching
            if it.GetNetname().split("/")[-1] != net or not it.IsOnLayer(L):
                continue
            if it.GetClass() == "PCB_VIA":
                p = (mm(it.GetPosition().x), mm(it.GetPosition().y))
                if math.hypot(p[0] - T[0], p[1] - T[1]) < 0.01:
                    it.TransformShapeToPolygon(old, L, 0, ERR, pcbnew.ERROR_INSIDE)
            else:
                for q in (it.GetStart(), it.GetEnd()):
                    if math.hypot(mm(q.x) - E[0], mm(q.y) - E[1]) < 0.002:
                        it.TransformShapeToPolygon(old, L, 0, ERR, pcbnew.ERROR_INSIDE)
        if kind.startswith("pad"):
            ref, num = kind[4:].split(".")
            pad = [p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == num][0]
            pad.TransformShapeToPolygon(old, L, 0, ERR, pcbnew.ERROR_INSIDE)
        rest = pcbnew.SHAPE_POLY_SET(new)
        rest.BooleanSubtract(old)
        area = rest.Area() / 1e12
        length = math.hypot(T[0] - E[0], T[1] - E[1])
        verdict = "HOLD" if area > HOLD else "added"
        print("  %-16s %-6s (%.3f, %.3f) -> %s (%.3f, %.3f) page, w %.2f: length %.3f mm, new copper %.4f mm2: %s" % (
            net, x["layer"], E[0], E[1], kind, T[0], T[1], x["width"], length, area, verdict))
        if verdict == "added" and "--dry" not in a:
            b.Add(t)
            added += 1
        elif verdict == "HOLD":
            held += 1
    if "--dry" not in a:
        pcbnew.SaveBoard(out, b)
        for ext in (".kicad_pro", ".kicad_dru"):
            f = src[:-len(".kicad_pcb")] + ext
            if os.path.exists(f):
                shutil.copy(f, out[:-len(".kicad_pcb")] + ext)
    print("plan_ends_fix: %d segments added, %d held (over %.2f mm2 of new copper), %d pour-only ends left%s" % (
        added, held, HOLD, left, " (dry run)" if "--dry" in a else " -> " + out))
    return 1 if held or left else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
