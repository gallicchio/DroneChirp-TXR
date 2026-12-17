#!/usr/bin/env python3
"""anchor_check.py BOARD [PLACEMENT] [--allow REF:WHY,...] [--tol 0.01] -- (Pod layout agent 19, 2026-12-09; the
CostasLink-FMC rev B lesson "anchored parts moved off their anchors must stop the run, not scroll past", the
coordinator's finish checklist item 1)

Every footprint on BOARD against its row in the frozen placement (PLACEMENT, default the board's run tree's
build/placement.json, else tools/rc3/placement_rc3_9e.json): position (board frame, mm), rotation and side.  A part off
by more than --tol mm, turned or flipped, a part with no row, and a row with no part are each printed; exit 1 if any is
found that --allow does not name (a finishing move ruled on, such as TP424's, with its reason).  gen/board.py runs the
same test (check()) after placing the footprints and stops before routing on any drift."""
import json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.dirname(HERE), (os.environ.get("DRONECHIRP_FINISH_GEN") or os.path.join(ROOT, "gen"))]
if __name__ == "__main__" and "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:], cwd=os.getcwd()))


def check(board, place, origin, tol=0.01, allow=()):
    """[(ref, what)] for every drift: board a pcbnew BOARD, place {ref: [x, y, rot, side]}, origin the outline's top-left
    on KiCad's page."""
    import pcbnew
    mm = pcbnew.ToMM
    out, seen = [], set()
    for f in board.GetFootprints():
        ref = f.GetReference()
        seen.add(ref)
        if ref in allow:
            continue
        row = place.get(ref)
        if row is None:
            out.append((ref, "no row in the placement"))
            continue
        p = f.GetPosition()
        x, y = mm(p.x) - origin[0], mm(p.y) - origin[1]
        d = math.hypot(x - row[0], y - row[1])
        side = "B" if f.IsFlipped() else "F"
        rot = f.GetOrientationDegrees() % 360.0
        want = float(row[2]) % 360.0
        dr = min(abs(rot - want), 360.0 - abs(rot - want))
        why = []
        if d > tol:
            why.append("%.3f mm off (at (%.3f, %.3f), row (%.3f, %.3f))" % (d, x, y, row[0], row[1]))
        if dr > 0.01:
            why.append("turned %.1f, row %.1f" % (rot, want))
        if side != row[3]:
            why.append("on %s, row %s" % (side, row[3]))
        if why:
            out.append((ref, "; ".join(why)))
    for ref in place:
        if ref not in seen and ref not in allow:
            out.append((ref, "in the placement, not on the board"))
    return out


def main(a):
    import pcbnew
    import board_info as BI
    opt = {}
    for k in ("--allow", "--tol"):
        if k in a:
            i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    allow = dict(w.split(":", 1) if ":" in w else (w, "") for w in opt.get("--allow", "").split(",") if w)
    brd = a[0]
    if len(a) > 1:
        pl = a[1]
    else:
        run = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(brd))), "build", "placement.json")
        pl = run if os.path.exists(run) else os.path.join(HERE, "placement_rc3_9e.json")
    place = json.load(open(pl))["place"]
    b = pcbnew.LoadBoard(brd)
    bad = check(b, place, BI.ORIGIN, float(opt.get("--tol", 0.01)), allow)
    for ref, why in bad:
        print("DRIFT %-8s %s" % (ref, why))
    for ref, why in allow.items():
        print("allowed %-8s %s" % (ref, why))
    print("anchor_check: %d parts against %s: %d drifted%s" % (len(place), os.path.relpath(pl), len(bad),
                                                              " (%d allowed by name)" % len(allow) if allow else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.argv = [x for x in sys.argv if x != "--inside"]
    sys.exit(main(sys.argv[1:]))
