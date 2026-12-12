#!/usr/bin/env python3
"""rows_match.py BOARD PLAN.json [NET ...] -- (agent 23, 2026-12-12; the coordinator's zt14 lesson: a rework relays a
ripped planned net's rows hard, and stale rows displace other nets) for each planned net (all of PLAN's, or those
named): how many of its rows BOARD still carries.  A line row is matched when a track of the net on the same layer
covers it (both row ends within 0.02 mm of that track's centre line: a row tidy split or merged still counts); a via
row when a via of the net stands within 0.02 mm.  Prints net, stage, rows, matched, and the first unmatched rows.
Board mm = KiCad - (30, 15).  KiCad's Python."""
import json, math, sys
import pcbnew

mm = pcbnew.ToMM
LN = {0: "F.Cu", 1: "In2.Cu", 2: "B.Cu", 3: "In3.Cu"}
TOL = 0.02


def seg_d(p, a, b):
    ax, ay = a; bx, by = b; px, py = p
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def main():
    board, plan = sys.argv[1], sys.argv[2]
    want = set(sys.argv[3:])
    nets = json.load(open(plan))["nets"]
    b = pcbnew.LoadBoard(board)
    tr, vi = {}, {}
    for t in b.GetTracks():
        n = t.GetNetname().split("/")[-1]
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition()
            vi.setdefault(n, []).append((mm(p.x) - 30, mm(p.y) - 15))
        else:
            a, e = t.GetStart(), t.GetEnd()
            tr.setdefault((n, b.GetLayerName(t.GetLayer())), []).append(
                ((mm(a.x) - 30, mm(a.y) - 15), (mm(e.x) - 30, mm(e.y) - 15)))
    for net in sorted(nets):
        if want and net not in want:
            continue
        rows = nets[net].get("rows", [])
        miss = []
        for r in rows:
            if r[0] == "via":
                x, y = r[2]
                ok = any(math.hypot(x - vx, y - vy) <= TOL for vx, vy in vi.get(net, ()))
            elif r[0] == "line":
                L, (a, e) = LN.get(r[2]), r[3]
                segs = tr.get((net, L), ())
                ok = any(seg_d(a, s0, s1) <= TOL and seg_d(e, s0, s1) <= TOL for s0, s1 in segs)
                if not ok:      # a row tidy split across two or more tracks: each end on one, the middle on one
                    mid = ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2)
                    ok = all(any(seg_d(p, s0, s1) <= TOL for s0, s1 in segs) for p in (a, e, mid))
            else:
                continue
            if not ok:
                miss.append(r)
        n = sum(1 for r in rows if r[0] in ("via", "line"))
        print("%-26s %-6s rows %4d  matched %4d  (%5.1f %%)%s" % (
            net, nets[net].get("stage", "-") or "-", n, n - len(miss), 100.0 * (n - len(miss)) / max(n, 1),
            "  STALE" if miss else ""))
        for r in miss[:4]:
            print("      missing:", json.dumps(r)[:150])


if __name__ == "__main__":
    main()
